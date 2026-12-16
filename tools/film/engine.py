import argparse,sys
from importlib import import_module
from math import atan2,cos,hypot,pi,radians,sin,tan
import cuda_setup
from pathlib import Path
from geometry import Context,ROOT,Vector,bpy,link
from timing import segments
from landscape import make
from look import sky,composite

def peak(ctx):
    x,y=ctx.xy(114.14681,22.27817)
    a=radians(58.2)
    return (x,y,417.5),(x+4300*sin(a),y+4300*cos(a),417.5-4300*tan(radians(12.1))),25.8

def camera(ctx,pose):
    data=bpy.data.cameras.new('HK camera')
    cam=link(data.name,data)
    data.sensor_fit='HORIZONTAL'
    data.clip_start=.13
    data.clip_end=100000
    def move(f):
        ctx.update(f)
        ctx.eye,ctx.target,ctx.lens=pose(ctx)
        d=Vector(ctx.target)-Vector(ctx.eye)
        if ctx.shot=='ngong':
            # Keep the horizon level across the Euler branch cut at 6115.5.
            rot=(pi/2+atan2(d.z,hypot(d.x,d.y)),0,atan2(-d.x,d.y))
        else:rot=d.to_track_quat('-Z','Y').to_euler()
        return ctx.eye,rot,(1,1,1)
    ctx.key_object(cam,move)
    move(ctx.begin)
    data.lens=ctx.lens
    data.dof.focus_distance=max(10,(Vector(ctx.target)-Vector(ctx.eye)).length)
    bpy.context.scene.camera=cam
    ctx.on_frame(lambda c:move(c.frame))

def matches(ob,words):
    name=ob.name.lower()
    return any(s in name for s in words.split())

def build(ctx):
    shot=ctx.shot
    site=None
    if shot!='peak':
        stage=3 if shot in ('lion','saikung') else 2
        site=import_module(f'stage{stage}.{shot}.film')
    camera(ctx,site.camera if site else peak)
    sky(ctx)
    make(ctx,site)
    if shot in ('peak','lion','tst'):
        if not site:
            from stage2.trees.film import understorey
            understorey(ctx)
        stage=2 if site else 3
        urban=import_module(f'stage{stage}.urban.film')
        landmarks=import_module(f'stage{stage}.landmarks.film')
        from stage2.fleet import film as fleet
        urban.build(ctx)
        landmarks.build(ctx)
        if shot=='tst':from stage2.landmarks import illum as detail
        elif shot=='peak':from stage2.trees import park as detail
        else:from stage2.urban import foothills as detail
        detail.build(ctx)
        fleet.build(ctx)
        ctx.flush('Fleet')
        if shot!='tst':
            from stage2.tst import distant
            distant.build(ctx)
            ctx.flush('Kowloon waterfront')
    if site:
        site.build(ctx)
        for ob in ctx.flush(shot):
            if len(ob.data.polygons)>36000 or matches(ob,'leaf leav haze cloud foam grass tree wake rock surf crown shrub plant'):continue
            b=ob.modifiers.new('Weathered edges','BEVEL')
            b.width=.018
            b.segments=2
            b.angle_limit=.65
            b.harden_normals=True
    for m in bpy.data.materials:
        if m.use_nodes and not matches(m,'light lamp window bulb beam lantern neon illum'):
            m.cycles.emission_sampling='NONE'

def render(ctx,frames,out):
    sc=bpy.context.scene
    sc.name='Hong Kong • '+ctx.shot
    sc.frame_end=8160
    sc.frame_set(frames[0])
    r=sc.render
    r.resolution_x,r.resolution_y=1920,1080
    r.fps=60
    r.use_motion_blur=r.use_persistent_data=True
    r.motion_blur_shutter=.5
    r.image_settings.color_mode='RGB'
    r.image_settings.compression=2
    sc.view_settings.look='AgX - Medium High Contrast'
    build(ctx)
    gpu=cuda_setup.enable_cuda(sc)
    c=sc.cycles
    c.samples=192
    c.seed=1945
    c.adaptive_threshold=.012
    c.adaptive_min_samples=12
    c.max_bounces=4
    c.diffuse_bounces=2
    c.glossy_bounces=3
    c.volume_bounces=1
    c.use_auto_tile=False
    c.denoiser='OPENIMAGEDENOISE'
    c.denoising_use_gpu=True
    title=composite(sc)
    assert len(gpu)==1 and c.device=='GPU' and r.engine=='CYCLES'
    for f in frames:
        ctx.update(f)
        for fn in ctx.callbacks:fn(ctx)
        title(ctx)
        sc.frame_set(f)
        assert (sc.camera.location-Vector(ctx.eye)).length<.006
        r.filepath=str(out/f'{f:04}.png')
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(f'render failed at {f}')
    ctx.callbacks.clear()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mode',choices=['hd'],required=True)
    p.add_argument('--frames',type=int,nargs='+',required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=a.out.resolve()
    frames=sorted(set(a.frames))
    if not out.is_relative_to(ROOT) or not 1<=frames[0]<=frames[-1]<=8160:p.error('invalid path or frames')
    out.mkdir(parents=True,exist_ok=True)
    for segment in segments():
        batch=[f for f in frames if segment[3]<=f<=segment[4]]
        if batch:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            render(Context(*segment),batch,out)
