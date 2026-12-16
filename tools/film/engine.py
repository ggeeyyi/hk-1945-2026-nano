import os, sys, json, time, argparse, importlib, hashlib, struct
from geometry import *
from look import sky,composite
from landscape import make
import cuda_setup
CITY=('peak','lion','tst')
QUALITY={'test':(1280,24,.024,8),'preview':(960,4,0,0),'final':(3840,192,.012,12),'hd':(1920,192,.012,12)}
def signature():
    """Hash the executable scene sources and a frozen dependency manifest once per job."""
    names=['tools/film/engine.py','tools/film/look.py','tools/film/geometry.py',
           'tools/film/landscape.py','tools/film/timing.py','tools/cuda_setup.py',
           'render_frames.py','stage3/resources.sha256']
    sha=hashlib.sha256()
    for name in names:
        sha.update((ROOT/name).read_bytes())
    sources=[ROOT/line.split('  ',1)[1] for line in (ROOT/'stage3/resources.sha256').read_text().splitlines()
             if line.endswith('.py')]
    for p in sorted(set(sources)):
        sha.update(str(p.relative_to(ROOT)).encode());sha.update(p.read_bytes())
    return sha.hexdigest()
def seal(m):
    m=json.loads(json.dumps(m,default=float,allow_nan=False))
    return hashlib.sha256(json.dumps(m,sort_keys=True,default=float,allow_nan=False).encode()).hexdigest()
def peak(ctx):
    x,y=ctx.xy(114.14681,22.27817)
    h,beta,pitch,focal=(417.5,58.2,12.1,25.8)
    return (x,y,h),(x+4300*math.sin(math.radians(beta)),y+4300*math.cos(math.radians(beta)),h-4300*math.tan(math.radians(pitch))),focal
def camera(ctx,site):
    cam=link('HK camera',bpy.data.cameras.new('HK camera'))
    cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36.
    cam.data.clip_start=.13;cam.data.clip_end=100000.
    def move(f):
        ctx.update(f)
        ctx.eye,ctx.target,ctx.lens=site.camera(ctx) if site else peak(ctx)
        delta=Vector(ctx.target)-Vector(ctx.eye)
        rot=delta.to_track_quat('-Z','Y').to_euler()
        if ctx.shot=='ngong':
            # The two equivalent XYZ branches swap at 6115.5. Use one
            # horizon-level representation throughout the whole take.
            yaw=math.atan2(-delta.x,delta.y)
            tilt=math.atan2(delta.z,math.hypot(delta.x,delta.y))
            rot=(math.pi/2+tilt,0.,yaw)
        return ctx.eye,rot,(1.,1.,1.)
    ctx.key_object(cam,move);move(ctx.begin)
    cam.data.lens=ctx.lens
    cam.data.dof.focus_distance=max(10.,(Vector(ctx.target)-Vector(ctx.eye)).length)
    bpy.context.scene.camera=cam
    ctx.on_frame(lambda c:move(c.frame))
def soften(ob):
    if ob.type!='MESH' or len(ob.data.polygons)>36000 or any(m.type=='BEVEL' for m in ob.modifiers):return
    if any(s in ob.name.lower() for s in ('leaf','leav','haze','cloud','foam','grass','tree','wake','rock','surf','crown','shrub','plant')):return
    b=ob.modifiers.new('Weathered edges','BEVEL');b.width=.018;b.segments=2;b.angle_limit=.65;b.harden_normals=True
def build(frames,args):
    start=time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f=frames[0]
    # Anchor object sets, shutter handles and action curves to the same shot
    # interval regardless of a worker's assigned range or an interrupted run.
    key,a,b,_=next(q for q in SHOTS if q[1]*60<f<=q[2]*60)
    begin=60*a+1
    if key=='peak':begin+=((f-begin)//180)*180
    end=begin+179 if key=='peak' else b*60
    ctx=Context(begin,begin=begin,end=end,preview=args.mode=='preview',revision=args.revision)
    print('BUILD',ctx.shot,f,ctx.end,flush=True)
    sc=bpy.context.scene;sc.name='Hong Kong • '+ctx.shot
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
    sc.frame_end=8160;sc.frame_set(f)
    w,samples,threshold,minimum=QUALITY[args.mode]
    r=sc.render;r.resolution_x=w;r.resolution_y=w*9//16;r.resolution_percentage=100
    r.fps=60;r.fps_base=1;r.use_motion_blur=True;r.motion_blur_shutter=.5;r.use_persistent_data=True
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.image_settings.compression=2
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=0.;sc.view_settings.gamma=1.
    section='stage3' if ctx.revision>=4 and ctx.shot in ('lion','saikung') else 'stage2'
    site=None if ctx.shot=='peak' else importlib.import_module(section+'.'+ctx.shot+'.film')
    camera(ctx,site);sky(ctx)
    mods=[]
    if ctx.shot in CITY:
        from assets.kaitak import model as kt
        from shots.tst import model as ts  # coast.prepare samples its dates
        mods=[kt] if ctx.shot=='tst' else [kt,ts]
    if site:mods.append(site)
    make(ctx,mods)
    if ctx.shot=='peak':
        from stage2.trees.film import understorey
        understorey(ctx)
    if ctx.shot in CITY:
        if ctx.revision>=4 and ctx.shot=='peak':
            from stage3.urban import film as urban
            from stage3.landmarks import film as landmarks
        else:
            from stage2.urban import film as urban
            from stage2.landmarks import film as landmarks
        from stage2.fleet import film as fleet
        urban.build(ctx);landmarks.build(ctx)
        if ctx.shot=="tst":
            from stage2.landmarks import illum
            illum.build(ctx)
        if ctx.shot=="peak":
            from stage2.trees import park
            park.build(ctx)
        if ctx.shot=="lion":
            from stage2.urban import foothills
            foothills.build(ctx)
        fleet.build(ctx);ctx.flush('Fleet')
        if ctx.shot!='tst':
            from stage2.tst import distant
            distant.build(ctx);ctx.flush('Kowloon waterfront')
    if site:
        site.build(ctx)
        for ob in ctx.flush(ctx.shot):soften(ob)
    for mat in bpy.data.materials:
        if mat.use_nodes and not any(x in mat.name.lower() for x in ("light","lamp","window","bulb","headlight","beam","lantern","neon","illum")):
            mat.cycles.emission_sampling="NONE"
    gpu=cuda_setup.enable_cuda(sc);c=sc.cycles
    c.samples=samples;c.seed=1945;c.use_animated_seed=False;c.use_adaptive_sampling=bool(threshold)
    if threshold:c.adaptive_threshold=threshold;c.adaptive_min_samples=minimum
    c.max_bounces=4;c.diffuse_bounces=2;c.glossy_bounces=3;c.volume_bounces=1
    c.use_auto_tile=False
    c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_use_gpu=True
    sc.view_layers[0].cycles.use_denoising=True
    if ctx.preview and ctx.shot not in ('taio','tsing'):
        from stage2.perf.instances import split_static
        allowed={'HK terrain','HK building footprints fixed'}
        if ctx.shot=='lion':
            allowed.update(ob.name for ob in sc.objects if ob.name.startswith('Lion Rock · '))
        if ctx.shot=='saikung':
            allowed.update('Sai Kung | '+s for s in ('Heath mantle','Wind-sheared thickets','Grass fans',
                'Six-sided jointed rhyolite','Tidal shelves and fallen pieces','Interlocking dolosse'))
        split_static(sc,names=None if ctx.shot=='ngong' else allowed)
    title=composite(sc)
    assert len(gpu)==1 and c.device=='GPU' and r.engine=='CYCLES'
    print('CUDA',gpu,'AgX',c.denoiser,c.denoising_use_gpu,'Compositor',r.compositor_device,'Eye',ctx.eye,flush=True)
    built=time.time()
    for i,f in enumerate(frames):
        t=time.time()
        ctx.update(f)
        sc['year']=ctx.year;sc['solar_azimuth']=ctx.az;sc['solar_altitude']=ctx.alt
        for fn in ctx.callbacks:fn(ctx)
        title(ctx);sc.frame_set(f)
        assert (sc.camera.location-Vector(ctx.eye)).length<.006, (sc.camera.location,ctx.eye)
        if args.package:
            r.filepath='//frames/'
            sc['release']=args.signature
            sc['snapshot_frame']=f
            sc['entry']='render_frames.py'
            sc['frame_count']=8160
            note=bpy.data.texts.new('START HERE')
            note.write('Hong Kong 1945–2026 | Cycles CUDA | 60 fps | 3840 x 2160\n'
                       'Evaluated Victoria Peak scene at 4861. Use the project renderer for any frame.\n'
                       'This still scene shows the final lighting, compositor, camera and geometry.\n'
                       'The script rebuilds each shot and evaluates its absolute time from project data.\n'
                       'The timeline alone does not update callbacks, titles or cuts. See stage3/README.md.\n'
                       'blender -b film.blend -t 8 --python-exit-code 1 -P render_frames.py -- --start 1 --end 60 --out frames\n')
            for im in bpy.data.images:
                if im.source=='FILE' and im.filepath and not im.packed_file:im.pack()
            bpy.context.preferences.filepaths.save_version=0
            result=bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'film.blend'),compress=True,relative_remap=True)
            if 'FINISHED' not in result:raise RuntimeError(result)
            print('SAVED film.blend',f,len(sc.objects),args.signature,flush=True)
            return
        tag=args.out/f'{f:04}';tmp=args.out/f'.{f:04}-{os.getpid()}'
        r.filepath=str(tmp)+'.png'
        a=time.time()
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):raise RuntimeError(f'render failed at {f}')
        b=time.time()
        png=Path(r.filepath);digest=hashlib.sha256(png.read_bytes()).hexdigest()
        if w>=1280:
            if w==1280:
                r.image_settings.file_format='JPEG';r.image_settings.quality=91
                bpy.data.images['Render Result'].save_render(str(tmp)+'.jpg',scene=sc)
                r.image_settings.file_format='PNG'
            else:
                im=bpy.data.images.load(str(png));im.scale(1280,720)
                im.file_format='JPEG';im.filepath_raw=str(tmp)+'.jpg';im.save();bpy.data.images.remove(im)
            os.replace(str(tmp)+'.jpg',str(tag)+'.jpg')
        os.replace(png,str(tag)+'.png')
        meta=dict(shot=ctx.shot,frame=f,u=ctx.u,year=ctx.year,az=ctx.az,alt=ctx.alt,eye=list(ctx.eye),target=list(ctx.target),lens=ctx.lens,
                  samples=c.samples,stats=ctx.stats,build_s=built-start if i==0 else 0,render_s=b-a,total_s=time.time()-(start if i==0 else t),gpu=gpu,
                  engine=r.engine,oidn_gpu=c.denoising_use_gpu,transform=sc.view_settings.view_transform,composite=r.compositor_device,
                  begin=a,end=b,sha256=digest,revision=args.revision,mode=args.mode,width=w,pid=os.getpid(),device=os.getenv('CUDA_VISIBLE_DEVICES'))
        meta.update(shutter=r.motion_blur_shutter,fps=r.fps,exposure=sc.view_settings.exposure,denoiser=c.denoiser,
                    look=sc.view_settings.look,depth=r.image_settings.color_depth,seed=c.seed,adaptive_threshold=c.adaptive_threshold,
                    height=r.resolution_y,release=args.signature,version=bpy.app.version_string,
                    label_sha256=hashlib.sha256((ROOT/f'stage2/audit/type/{w}/{ctx.shot}-{int(ctx.year)}.png').read_bytes()).hexdigest())
        meta['record_sha256']=seal(meta)
        Path(str(tmp)+'.json').write_text(json.dumps(meta,default=float)+'\n')
        os.replace(str(tmp)+'.json',str(tag)+'.json')
        print('DONE',tag,'build/render',meta['build_s'],b-a,'total',meta['total_s'],flush=True)
    ctx.callbacks.clear()
def valid(args,f):
    tag=args.out/f'{f:04}'
    try:
        m=json.loads(tag.with_suffix('.json').read_text())
        if m.pop('record_sha256')!=seal(m):return False
        w,samples,_,_=QUALITY[args.mode]
        site=shot(f)[0]
        label=ROOT/f'stage2/audit/type/{w}/{site}-{int(frame_year(f))}.png'
        required=dict(frame=f,revision=args.revision,mode=args.mode,width=w,height=w*9//16,samples=samples,
                      engine='CYCLES',oidn_gpu=True,transform='AgX',composite='GPU',fps=60,shutter=.5,
                      exposure=0,denoiser='OPENIMAGEDENOISE',release=args.signature,shot=site,
                      label_sha256=hashlib.sha256(label.read_bytes()).hexdigest())
        if any(m.get(k)!=v for k,v in required.items()):return False
        buf=tag.with_suffix('.png').read_bytes()
        return (buf[:8]==b'\x89PNG\r\n\x1a\n' and buf[12:16]==b'IHDR' and
                buf[16:26]==struct.pack('>IIBB',w,w*9//16,8,2) and buf[-12:]==b'\0\0\0\0IEND\xaeB`\x82'
                and m['sha256']==hashlib.sha256(buf).hexdigest())
    except (OSError,KeyError,ValueError,TypeError,AttributeError):return False
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--frames',type=int,nargs='+')
    p.add_argument('--start',type=int);p.add_argument('--end',type=int)
    p.add_argument('--revision',type=int,default=4)
    p.add_argument('--package',action='store_true',help='Save the evaluated frame 4861 to film.blend, without rendering.')
    p.add_argument('--mode',choices=QUALITY,default='final')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if a.package:
        a.frames=[4861];a.mode='final'
    elif a.frames and (a.start is not None or a.end is not None):p.error('choose a range or an explicit list')
    elif not a.frames:
        if not a.start or not a.end or not 1<=a.start<=a.end<=8160:p.error('require 1 <= start <= end <= 8160')
        a.frames=range(a.start,a.end+1)
    a.out=a.out.resolve()
    if not a.out.is_relative_to(ROOT) or not all(1<=f<=8160 for f in a.frames):p.error('require project path and frames 1 to 8160')
    a.out.mkdir(parents=True,exist_ok=True)
    a.signature=signature()
    if a.package:return build(a.frames,a)
    if bpy.data.filepath and bpy.context.scene.get('entry')=='render_frames.py':
        if bpy.context.scene.get('release')!=a.signature:
            raise RuntimeError('Scene package and renderer differ. Verify the release against stage3/resources.sha256.')
    pending=sorted(set(a.frames))
    todo=[f for f in pending if not valid(a,f)]
    print('RENDER',len(todo),'SKIP',len(pending)-len(todo),a.signature,flush=True)
    for name,x,y,_ in SHOTS:
        frames=[f for f in todo if x*60<f<=y*60]
        while frames:
            n=next((i for i,f in enumerate(frames) if name=='peak' and (f-721)//180!=(frames[0]-721)//180),len(frames))
            build(frames[:n],a);frames=frames[n:]
            if frames:
                import gc
                gc.collect()
    print('COMPLETE',a.out,flush=True)
