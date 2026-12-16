"""Open selected snapshots and check Cycles, shutter, text and linked data. No renders."""
from pathlib import Path
import bpy,sys,json
sys.path.insert(0,str(Path('tools/stage1').resolve()))
from selection import *
reports=[]
for p in select():
    path=p.with_suffix('.blend')
    if not path.exists():continue
    data=json.loads(p.read_text())
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    sc=bpy.context.scene;r=sc.render;cy=sc.cycles
    assert sc.frame_current==data['frame'] and sc['year']==data['year']
    assert sc.unit_settings.scale_length==1 and r.fps==60 and r.fps_base==1
    assert r.use_motion_blur and r.motion_blur_shutter==.5 and r.use_persistent_data
    assert r.engine=='CYCLES' and cy.use_denoising and cy.denoiser=='OPENIMAGEDENOISE' and cy.device=='GPU' and cy.denoising_use_gpu
    assert r.compositor_device=='GPU' and sc.use_nodes and r.use_compositing
    assert {'DEFOCUS','GLARE','COMPOSITE'}<={n.type for n in sc.node_tree.nodes}
    assert sc.view_settings.view_transform=='AgX' and sc.view_settings.look=='AgX - Medium High Contrast' and sc.view_settings.exposure==0
    assert abs(sc.camera.data.lens-data['lens'])<.0001
    titles=sorted(o.data.body for o in sc.objects if o.type=='FONT')
    assert sorted(filter(bool,[str(int(sc['year'])),shot(sc.frame_current)[2]]))==titles,titles
    paths=[]
    for obj in [*bpy.data.images,*bpy.data.fonts]:
        path=obj.filepath
        if not path or path.startswith('<') or obj.packed_file: continue
        f=Path(bpy.path.abspath(path)).resolve()
        assert f.exists() and f.is_relative_to(Path.cwd()),(p,f)
        assert str(f.relative_to(Path.cwd())).startswith(('assets/city/surface-','data/fonts/')),(p,f)
        paths.append(str(f.relative_to(Path.cwd())))
    reports.append(dict(still=str(p),titles=titles,links=paths,meshes=len(bpy.data.meshes)))
    print('CHECKED',p,titles,paths,flush=True)
assert len(reports)>=17
Path('stage1/checks/snapshots.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2))
print('PASS',len(reports))
