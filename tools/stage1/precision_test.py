"""Probe GPU compositor precision in a saved still. Blender only, no frame interpolation."""
import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path('tools').resolve()))
import cuda_setup
dest,precision=sys.argv[sys.argv.index('--')+1:]
s=bpy.context.scene
print('devices',cuda_setup.enable_cuda(s),s.cycles.denoiser,s.cycles.denoising_use_gpu)
r=s.render
print('default compositor precision',r.compositor_precision,'dither',r.dither_intensity)
r.compositor_precision='FULL'
if precision=='NODITHER':r.dither_intensity=0.
if precision=='FIXED':s.cycles.use_adaptive_sampling=False
if precision=='PREFILTER':s.cycles.denoising_prefilter='ACCURATE'
if precision=='FIXEDDITHER':r.dither_intensity=0.;s.cycles.use_adaptive_sampling=False
if precision=='AUTO':r.compositor_precision='AUTO'
path=Path('stage1/checks/precision')/dest
path.mkdir(parents=True,exist_ok=True)
r.filepath=str((path/'peak.png').resolve())
assert 'FINISHED' in bpy.ops.render.render(write_still=True)
r.image_settings.file_format='JPEG'
r.image_settings.quality=88
bpy.data.images['Render Result'].save_render(str(path.resolve()/'peak.jpg'),scene=s)
