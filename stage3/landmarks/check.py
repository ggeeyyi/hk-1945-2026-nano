"""Blender 4.5 CPU build tests for repainting. No render operator."""
import sys, json, hashlib, gc, math
from pathlib import Path
import bpy
import numpy as np
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path('tools/film').resolve()),str(Path.cwd())]
from geometry import Context
from look import sky
from stage2.landmarks import film as old
from stage3.landmarks import film

revision=3 if '--old-finish' in sys.argv else 4
out={'blender':bpy.app.version_string,'cladding_revision':revision,'tests':[]}
def scene(module,begin,end):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    c=Context(begin,begin=begin,end=end,revision=revision)
    sky(c)
    obj=module.build(c)
    return c,obj

def seek(c,f):
    c.update(int(f))
    for fn in c.callbacks:fn(c)
    bpy.context.scene.frame_set(math.floor(f),subframe=f%1)

def digest(obs):
    h=hashlib.sha256()
    for o in obs:
        me=o.data
        h.update(repr((o.name,tuple(o.location),tuple((m.width,m.segments,m.angle_limit) for m in o.modifiers))).encode())
        for collection,key,n,dtype in ((me.vertices,'co',3,'f'),(me.loops,'vertex_index',1,'i'),
                (me.polygons,'loop_start',1,'i'),(me.polygons,'material_index',1,'i')):
            data=np.empty(n*len(collection),dtype=dtype)
            collection.foreach_get(key,data)
            h.update(data.tobytes())
        if o.animation_data:
            for fc in o.animation_data.action.fcurves:
                h.update(repr((fc.data_path,fc.array_index,[(tuple(p.co),p.interpolation) for p in fc.keyframe_points])).encode())
    return h.hexdigest()

def nodes(obj):
    return [(o.name,i,m) for o in obj for i,m in enumerate(o.data.materials)]

def inspect(obj,key,f0,samples,c,record):
    slots=[(name,i,m) for name,i,m in nodes(obj) if m.name.startswith('Repaint ')]
    assert len(slots)==(2 if key=='central_mandarin' else 1)
    assert all(name==key for name,_,_ in slots)
    curves=[]
    for _,i,m in slots:
        tree=m.node_tree
        v=tree.nodes['Repaint progress'].outputs[0]
        fc,=tree.animation_data.action.fcurves
        assert len(v.links)==2
        for j in (1,2):
            mix=tree.nodes[f'Pigment {j}']
            assert mix.inputs[0].links[0].from_socket==v
            assert mix.outputs[0].links[0].to_node.type=='MIX_RGB'
            if 'before' in record:
                for k,side in enumerate(('before','after'),1):
                    assert list(mix.inputs[k].default_value)==record[side][str(i)][j-1]
        curves.append((fc,v))
    maximum=0.
    actual=[]
    for f in samples:
        seek(c,f)
        t=max(0,min(1,(f-f0)/60))
        target=t*t*(3-2*t)
        for fc,v in curves:
            maximum=max(maximum,abs(v.default_value-target),abs(fc.evaluate(f)-target))
        actual.append([f,v.default_value])
    assert maximum<1e-5, maximum
    record.update(max_error=maximum,samples=actual)
    print('PASS',key,'absolute frames',len(samples),'max error',maximum,flush=True)

for key,year,f0 in [('central_mandarin',2006,3793),('kowloon_art',2019,4370)]:
    begin=721+((f0-721)//180)*180
    end=begin+179
    c,obs=scene(old,begin,end)
    seek(c,f0-1)
    before={(k,i):m.name for k,i,m in nodes(obs)}
    seek(c,f0+60)
    after={(k,i):m.name for k,i,m in nodes(obs)}
    changed={s for s in before if before[s]!=after[s]}
    assert all(k==key for k,_ in changed)
    entry={'id':key,'year':year,'range':[begin,end],'old_geometry':digest(obs),
           'changed_slots':[[i,before[k,i],after[k,i]] for k,i in sorted(changed)]}
    for side,table in [('before',before),('after',after)]:
        entry[side]={str(i):[list(film.pigment(bpy.data.materials[table[k,i]]).inputs[j].default_value)
                              for j in (1,2)] for k,i in changed}
    c.callbacks.clear()
    c,obs=scene(film,begin,end)
    seek(c,f0+60)
    entry.update(new_geometry=digest(obs),objects=len(obs),faces=c.stats['Landmarks'])
    assert entry['old_geometry']==entry['new_geometry']
    assert {(k,i) for k,i,m in nodes(obs) if m.name!=before[k,i]}==changed
    frames=[begin,end]+[i+s for i in range(f0-1,f0+62) for s in (-.25,0,.25)]+[f0+30,f0,f0+60]
    inspect(obs,key,f0,frames,c,entry)
    c.callbacks.clear()
    entry['independent']=[]
    for a,b,samples in [(f0+30,f0+30,[f0+29.75,f0+30,f0+30.25]),
                        (f0-150,f0+29,[f0+29,f0+29.25]),
                        (f0+30,f0+209,[f0+29.75,f0+30,f0+30.25,f0+60])]:
        c,obs=scene(film,a,b)
        sub={'range':[a,b]}
        inspect(obs,key,f0,samples,c,sub)
        entry['independent'].append(sub)
        c.callbacks.clear()
    entry['adjacent']=[]
    for a,sample,table in [(begin-180,begin-1,before),(end+1,end+1,after)]:
        c,obs=scene(film,a,a+179)
        seek(c,sample)
        matching=[i for k,i,m in nodes(obs) if (k,i) in changed and m.name==table[k,i]]
        assert len(matching)==len(changed)
        entry['adjacent'].append([sample,matching])
        c.callbacks.clear()
    out['tests'].append(entry)
    print('PASS',key,'base mesh, unaffected slots, adjacent blocks',entry['adjacent'],flush=True)
Path('stage3/landmarks/'+('check.json' if revision==4 else 'old-finish.json')).write_text(json.dumps(out,indent=2)+'\n')
print('PASS F-16',flush=True)
