"""Independent Cycles stills. Use from project root through ./gpu bg -g with run.sh."""
import bpy,sys,os,time,math,json,argparse,traceback
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent),str(D.parents[1])]
from geometry import *
from look import sky,composite
from landscape import make
import cuda_setup
CITY=('peak','lion','tst')
def peak(ctx):
    x,y=ctx.xy(114.14681,22.27817)
    h,beta,pitch,focal=(610,60,12.3,20.4)
    if ctx.round>=2:h,beta,pitch,focal=(444,58.2,12.8,25.4)
    if ctx.round>=4:h,beta,pitch,focal=(417.5,58.2,12.1,25.8)
    return (x,y,h),(x+4300*math.sin(math.radians(beta)),y+4300*math.cos(math.radians(beta)),h-4300*math.tan(math.radians(pitch))),focal
def camera(ctx,mod):
    eye,target,lens=peak(ctx) if not mod else mod.camera(ctx)
    ctx.eye,ctx.target,ctx.lens=eye,target,lens
    cam=link('HK camera',bpy.data.cameras.new('HK camera'))
    cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36.;cam.data.lens=lens
    cam.location=eye;delta=Vector(target)-Vector(eye)
    cam.rotation_euler=delta.to_track_quat('-Z','Y').to_euler()
    cam.data.clip_start=.13;cam.data.clip_end=100000.;cam.data.dof.focus_distance=max(10.,delta.length)
    bpy.context.scene.camera=cam
    return cam
def title(ctx,cam):
    path=str(ROOT/'data/fonts/NotoSansCJKsc-Regular.otf')
    font=bpy.data.fonts.load(path,check_existing=True)
    m=bpy.data.materials.new('Year');m.use_nodes=True
    t=m.node_tree;e=t.nodes.new('ShaderNodeEmission');e.inputs['Strength'].default_value=3.4
    t.links.new(e.outputs[0],t.nodes['Material Output'].inputs[0])
    for i,text in enumerate([str(int(ctx.year)),ctx.label]):
        if not text: continue
        cu=bpy.data.curves.new('year and location',type='FONT');cu.font=font;cu.body=text;cu.align_x='LEFT';cu.align_y='BOTTOM_BASELINE'
        z={'ngong':36,'taio':7,'saikung':10,'tsing':32,'lion':6,'peak':50,'tst':8}[ctx.shot]
        px=36/ctx.lens*z/1280
        cu.size=px*38;cu.space_character=1.07
        ob=link('HK · '+text,cu);ob.parent=cam;ob.location=(px*(-640+50),px*(-360+41+(1-i)*25*bool(ctx.label)),-z)
        cu.materials.append(m)
        for k in ('shadow','diffuse','glossy','transmission','volume_scatter'):setattr(ob,'visible_'+k,False)
def one(f,args):
    start=time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx=Context(f,args.round,args.year)
    tag=args.out/f'{ctx.shot}_r{args.round:02}_f{f:04}'
    print('BEGIN',tag,ctx.year,ctx.u,flush=True)
    sc=bpy.context.scene;sc.name=f'{ctx.shot} · {int(ctx.year)}'
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
    sc.frame_end=8160;sc.frame_set(f);sc['year']=ctx.year
    sc['solar_azimuth']=ctx.az;sc['solar_altitude']=ctx.alt
    r=sc.render;r.resolution_x=1280;r.resolution_y=720;r.resolution_percentage=100
    r.fps=60;r.fps_base=1;r.use_motion_blur=True;r.motion_blur_shutter=.5;r.use_persistent_data=True
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8'
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=0.;sc.view_settings.gamma=1.
    sky(ctx)
    site=None if ctx.shot=='peak' else module(ROOT/'shots'/ctx.shot/'model.py')
    cam=camera(ctx,site)
    mods={}
    if ctx.shot in CITY:
        for key in ('central','east','kowloon','kaitak','tst'):
            p=ROOT/('shots' if key=='tst' else 'assets')/key/'model.py'
            if args.draft:continue
            mods[key]=site if key==ctx.shot else module(p)
    terrainmods=list(mods.values())
    if site and site not in terrainmods:terrainmods.append(site)
    make(ctx,terrainmods)
    from hills import understorey
    understorey(ctx)
    if ctx.shot in CITY:
        if not args.draft or (ROOT/'assets/city/data.npz').exists():
            import urban
            urban.build(ctx)
        for key,mod in mods.items():
            if key==ctx.shot:continue
            if key=='tst':mod.build_harbour(ctx)
            else:mod.build(ctx)
            ctx.flush(key)
    if site:
        site.build(ctx);ctx.flush(ctx.shot)
    title(ctx,cam)
    gpu=cuda_setup.enable_cuda(sc);c=sc.cycles
    c.samples=args.samples;c.seed=1945;c.use_animated_seed=False;c.use_adaptive_sampling=True
    if args.samples>=96:c.adaptive_threshold=.005;c.adaptive_min_samples=32
    c.max_bounces=3;c.diffuse_bounces=1;c.glossy_bounces=2;c.volume_bounces=1
    c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_use_gpu=True
    sc.view_layers[0].cycles.use_denoising=True
    composite(sc)
    assert len(gpu)==1 and c.device=='GPU' and r.engine=='CYCLES'
    r.filepath=str(tag)+'.png'
    print('CUDA',gpu,'AgX',c.denoiser,c.denoising_use_gpu,'Compositor',r.compositor_device,'Eye',ctx.eye,flush=True)
    if args.save and (len(args.frames)==1 or ctx.u==0 or .48<ctx.u<.52 or ctx.shot=='peak'):
        bpy.ops.wm.save_as_mainfile(filepath=str(tag)+'.blend',compress=True,relative_remap=True,copy=True)
    a=time.time()
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    b=time.time()
    r.image_settings.file_format='JPEG';r.image_settings.quality=91
    bpy.data.images['Render Result'].save_render(str(tag)+'.jpg',scene=sc)
    meta=dict(shot=ctx.shot,frame=f,u=ctx.u,year=ctx.year,az=ctx.az,alt=ctx.alt,eye=list(ctx.eye),target=list(ctx.target),lens=ctx.lens,
              samples=c.samples,stats=ctx.stats,build_s=a-start,render_s=b-a,total_s=time.time()-start,gpu=gpu,
              engine=r.engine,oidn_gpu=c.denoising_use_gpu,transform=sc.view_settings.view_transform,composite=r.compositor_device)
    Path(str(tag)+'.json').write_text(json.dumps(meta,indent=2,default=float)+'\n')
    print('DONE',tag,'build/render',a-start,b-a,flush=True)
def main():
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--frames',type=int,nargs='+')
    g.add_argument('--year',type=float,help='Rebuild the fixed Peak view for one year from 1945 to 2026')
    p.add_argument('--round',type=int,default=5)
    p.add_argument('--samples',type=int,default=16)
    p.add_argument('--save',action='store_true')
    p.add_argument('--draft',action='store_true')
    p.add_argument('--out',type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if a.year is not None:
        if not 1945<=a.year<=2026:p.error('year must be in [1945,2026]')
        a.frames=[peakframe(a.year)]
        if not a.out:a.out=ROOT/'stage1'/'by-year'/str(a.year)
    a.out=(a.out or ROOT/'stage1'/f'r{a.round:02}').resolve();a.out.mkdir(parents=True,exist_ok=True)
    for f in a.frames:one(f,a)
if __name__=='__main__':main()
