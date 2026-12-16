"""Validate both sets of merged meshes without a render or scene save."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path('tools/stage1').resolve()))
from geometry import Context,module
import bpy
m=module(Path('shots/saikung/model.py').resolve())
for f in (1,5461):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx=Context(f,1)
    ctx.visibility=15000.
    ctx.haze=(.7,.8,.9)
    m.build(ctx)
    ctx.flush('Sai Kung')
    errors=[o.name for o in bpy.context.scene.objects if o.type=='MESH' and o.data.validate()]
    print('CHECK',f,ctx.shot,ctx.year,len(bpy.context.scene.objects),len(errors),errors)
    assert not errors
