"""Drive the production build with a single insertion before compositing."""
import sys,os
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path.cwd()
sys.path[:0]=[str(ROOT/'tools/film'),str(ROOT/'tools'),str(ROOT)]
import engine
from stage2.perf.instances import split_static
original=engine.composite

def baseline_camera(ctx,site):
    """Use the exact camera evaluated by the original 5941 preview and shared benchmark.

    Mainline changed Euler representation during the GPU queue to fix frame 6115.
    That frame is outside this short comparison.
    """
    from geometry import Vector,bpy,link
    cam=link('HK camera',bpy.data.cameras.new('HK camera'))
    cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36.
    cam.data.clip_start=.13;cam.data.clip_end=100000.
    def move(f):
        ctx.update(f)
        ctx.eye,ctx.target,ctx.lens=site.camera(ctx)
        delta=Vector(ctx.target)-Vector(ctx.eye)
        return ctx.eye,delta.to_track_quat('-Z','Y').to_euler(),(1.,1.,1.)
    ctx.key_object(cam,move);move(ctx.begin)
    cam.data.lens=ctx.lens
    cam.data.dof.focus_distance=max(10.,(Vector(ctx.target)-Vector(ctx.eye)).length)
    bpy.context.scene.camera=cam
    ctx.on_frame(lambda c:move(c.frame))

def measured(sc):
    method=os.environ['HK_PERF_METHOD']
    print('METHOD',method,flush=True)
    n=split_static(sc,method=method)
    assert n>=980000
    return original(sc)

engine.camera=baseline_camera
engine.composite=measured
engine.main()
