import os, sys, json, time, argparse, importlib, hashlib, struct
from geometry import *
from look import sky,composite
from landscape import make
import cuda_setup
CITY=('peak','lion','tst')
QUALITY={'test':(1280,24,.024,8),'preview':(960,4,0,0),'final':(3840,192,.012,12)}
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
        return ctx.eye,delta.to_track_quat('-Z','Y').to_euler(),(1.,1.,1.)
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
    ctx=Context(f,begin=f,end=frames[-1],preview=args.mode=='preview',revision=args.revision)
    print('BUILD',ctx.shot,f,ctx.end,flush=True)
    sc=bpy.context.scene;sc.name='Hong Kong • '+ctx.shot
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
    sc.frame_end=8160;sc.frame_set(f)
    w,samples,threshold,minimum=QUALITY[args.mode]
    r=sc.render;r.resolution_x=w;r.resolution_y=w*9//16;r.resolution_percentage=100
    r.fps=60;r.fps_base=1;r.use_motion_blur=True;r.motion_blur_shutter=.5;r.use_persistent_data=True
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.image_settings.compression=2
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=0.;sc.view_settings.gamma=1.
    site=None if ctx.shot=='peak' else importlib.import_module('stage2.'+ctx.shot+'.film')
    camera(ctx,site);sky(ctx)
    mods=[]
    if ctx.shot in CITY:
        from assets.kaitak import model as kt
        from shots.tst import model as ts
        mods=[kt] if ctx.shot=='tst' else [kt,ts]
    if site:mods.append(site)
    make(ctx,mods)
    if ctx.shot=='peak':
        from stage2.trees.film import understorey
        understorey(ctx)
    if ctx.shot in CITY:
        from stage2.urban import film as urban
        from stage2.landmarks import film as landmarks
        from stage2.fleet import film as fleet
        urban.build(ctx);landmarks.build(ctx)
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
        tag=args.out/f'{f:04}';tmp=args.out/f'.{f:04}-{os.getpid()}'
        r.filepath=str(tmp)+'.png'
        a=time.time()
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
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
        Path(str(tmp)+'.json').write_text(json.dumps(meta,default=float)+'\n')
        os.replace(str(tmp)+'.json',str(tag)+'.json')
        print('DONE',tag,'build/render',meta['build_s'],b-a,'total',meta['total_s'],flush=True)
def valid(args,f):
    tag=args.out/f'{f:04}'
    try:
        m=json.loads(tag.with_suffix('.json').read_text())
        return m['frame']==f and m['revision']==args.revision and m['mode']==args.mode and m['sha256']==hashlib.sha256(tag.with_suffix('.png').read_bytes()).hexdigest()
    except (OSError,KeyError,ValueError):return False
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--frames',type=int,nargs='+')
    p.add_argument('--start',type=int);p.add_argument('--end',type=int)
    p.add_argument('--revision',type=int,default=1)
    p.add_argument('--mode',choices=QUALITY,default='final')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not a.frames:
        if not a.start or not a.end or not 1<=a.start<=a.end<=8160:p.error('require 1 <= start <= end <= 8160')
        a.frames=range(a.start,a.end+1)
    a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=True)
    assert a.out.is_relative_to(ROOT) and all(1<=f<=8160 for f in a.frames)
    for name,x,y,_ in SHOTS:
        frames=[f for f in sorted(set(a.frames)) if x*60<f<=y*60 and not valid(a,f)]
        while frames:
            n=next((i for i,f in enumerate(frames) if name=='peak' and f-frames[0]>=240),len(frames))
            build(frames[:n],a);frames=frames[n:]
    print('COMPLETE',a.out,flush=True)
