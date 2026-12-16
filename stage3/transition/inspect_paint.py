"""Blender CPU-only scene probes for the two dated repaint jobs. No image I/O."""
from pathlib import Path
import csv,sys,json,math,hashlib
import bpy
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'tools/film'),str(ROOT)]
from geometry import Context
from look import sky
from stage3.landmarks import film
KEYS={'central_mandarin':2006,'kowloon_art':2019}

def color(socket):
    return np.array(socket.default_value[:],dtype=float)

def find_tint(mat):
    ns=mat.node_tree.nodes
    hits=[n for n in ns if n.type=='MIX_RGB' and n.inputs[0].links and
          n.inputs[0].links[0].from_node.type=='TEX_NOISE']
    assert len(hits)==1,(mat.name,len(hits))
    return hits[0]

def connected(out,goal):
    todo=[out]
    seen=set()
    while todo:
        n=todo.pop()
        if n in seen:continue
        if n==goal:return True
        seen.add(n)
        todo.extend(link.from_node for sock in n.inputs for link in sock.links)
    return False

def weight(x):
    # Cubic Hermite with zero derivative at each end, independently evaluated.
    if x<=0:return 0.
    if x>=60:return 1.
    return 0.5+0.75*((x-30)/30)-0.25*((x-30)/30)**3

def body_hash(ob):
    h=hashlib.sha256()
    for collection,attribute,components,dtype in ((ob.data.vertices,'co',3,'f'),
            (ob.data.loops,'vertex_index',1,'i'),(ob.data.polygons,'material_index',1,'i')):
        v=np.empty(len(collection)*components,dtype=dtype)
        collection.foreach_get(attribute,v)
        h.update(v.tobytes())
    return h.hexdigest()

def make(key,f,a,b):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.frame_end=8160
    scene.frame_set(f)
    ctx=Context(a,begin=a,end=b,revision=4)
    sky(ctx)
    buildings=film.build(ctx)
    ob=next(o for o in buildings if o.name==key)
    return scene,ctx,ob

def jump(scene,ctx,t):
    ctx.update(int(t))
    for update in ctx.callbacks:update(ctx)
    scene.frame_set(math.floor(t),subframe=t-math.floor(t))

def read_static(key,f,a,b,slots):
    scene,ctx,ob=make(key,f,a,b)
    jump(scene,ctx,f)
    result={}
    for slot in slots:
        mat=ob.data.materials[slot]
        tint=find_tint(mat)
        assert not tint.inputs[1].links and not tint.inputs[2].links
        result[slot]=(mat.name,np.stack([color(tint.inputs[i]) for i in (1,2)]))
    return body_hash(ob),result,[mat.name for mat in ob.data.materials]

def verify(key,y):
    first=next(f for f in range(721,5041) if 9*(f-1081)>=400*(y-1945))
    last=first+60
    a=721+180*((first-721)//180)
    b=a+179
    assert a<first<last<b
    scene,ctx,ob=make(key,a,a,b)
    expected_hash=body_hash(ob)
    facets=[p.material_index for p in ob.data.polygons]
    slots={}
    controls=[]
    for n,m in enumerate(ob.data.materials):
        tree=m.node_tree
        node=tree.nodes.get('Repaint progress')
        if node is None:continue
        assert tree.animation_data and tree.animation_data.action_slot and facets.count(n)>0
        curve,=tree.animation_data.action.fcurves
        assert [p.co.x for p in curve.keyframe_points]==[first,last]
        out=next(z for z in tree.nodes if z.type=='OUTPUT_MATERIAL' and z.is_active_output)
        main=find_tint(m)
        assert connected(out,node) and connected(main,node)
        ends=[]
        for i in (1,2):
            mixer=main.inputs[i].links[0].from_node
            assert mixer.type=='MIX_RGB' and mixer.blend_type=='MIX' and mixer.inputs[0].links[0].from_node==node
            ends.append([color(mixer.inputs[1]),color(mixer.inputs[2])])
        old,new=np.array(ends).transpose(1,0,2)
        assert abs(old-new).max()>0
        checks=[(f/4,curve.evaluate(f/4)) for f in range(4*a-1,4*b+2)]
        err=max(abs(val-weight(at-first)) for at,val in checks)
        delta=np.diff([curve.evaluate(f) for f in range(a,b+1)])
        assert err<.00001 and delta.min()>=-1.e-6 and delta.max()<.026
        controls.append((n,node.outputs[0]))
        slots[n]=(old,new,facets.count(n),err,float(delta.max()))
    assert slots,key
    # Make sure every connected material change is accounted for, including
    # a change that might have been attached to a different named object.
    owners=[(o.name,i) for o in scene.objects if o.type=='MESH'
            for i,m in enumerate(o.data.materials) if m and m.use_nodes and
            m.node_tree.nodes.get('Repaint progress') is not None]
    assert sorted(owners)==sorted((ob.name,n) for n in slots),owners
    frames=[first+30,first-1,first,first+.25,last,last-.25,last+1,first+15,first+45,a-.25,b+.25,first+30]
    sampled=[]
    for t in frames:
        jump(scene,ctx,t)
        assert not ob.hide_render
        for n,ctrl in controls:
            v=float(ctrl.default_value)
            sampled.append([key,n,a,b,t,weight(t-first),v])
            assert abs(v-weight(t-first))<1.e-5,(key,t,v,weight(t-first))
    info=dict(first=first,last=last,begin=a,end=b,body_hash=expected_hash,
              curve_points_per_slot=len(checks),actual_frame_probes=len(frames),changes=[])
    before_hash,before,pre=read_static(key,a-1,a-180,a-1,slots)
    after_hash,after,post=read_static(key,b+1,b+1,b+180,slots)
    assert before_hash==expected_hash==after_hash
    assert len(pre)==len(post) and {j for j,(u,v) in enumerate(zip(pre,post)) if u!=v}==set(slots)
    info['static_slots_compared']=len(pre)
    info['checked_blocks']=[[a-180,a-1],[a,b],[b+1,b+180],[first+30,first+30]]
    info['body_static_hashes']=[before_hash,after_hash]
    for n,(old,new,faces,err,delta) in slots.items():
        old_name,old_values=before[n]
        new_name,new_values=after[n]
        diff=max(abs(old_values-old).max(),abs(new_values-new).max())
        assert diff<1.e-6
        info['changes'].append(dict(slot=n,old=old_name,new=new_name,faces=faces,
                                    endpoint_difference=float(diff),max_error=err,max_frame_delta=delta))
    # Fresh independent build at the middle of the transition. Evaluate the
    # same application frame without playing through from the start.
    mid=first+30
    scene,ctx,ob=make(key,mid,mid,mid)
    jump(scene,ctx,mid)
    assert body_hash(ob)==expected_hash
    for n in slots:
        value=ob.data.materials[n].node_tree.nodes['Repaint progress'].outputs[0].default_value
        assert abs(value-.5)<1.e-6
        sampled.append([key,n,mid,mid,mid,.5,value])
    return info,sampled

def main():
    with (ROOT/'timeline.csv').open(encoding='utf-8-sig') as file:
        rows={r['id']:r for r in csv.DictReader(file) if r['id'] in (*KEYS,'kowloon_artroof')}
    assert rows['central_mandarin']['start']=='1963' and '2006' in rows['central_mandarin']['notes']
    assert rows['kowloon_art']['start']=='1991' and '2019' in rows['kowloon_art']['notes']
    assert rows['kowloon_artroof']['start']=='2019'
    assert all(rows[k]['start']==film.ROWS[k]['start'] and not rows[k]['end'] for k in rows)
    results=dict(engine=bpy.app.version_string,checked_rows=rows,transitions={})
    samples=[]
    for key,y in KEYS.items():
        info,s=verify(key,y)
        samples.extend(s)
        results['transitions'][key]=info
        print('VERIFIED',key,info,flush=True)
    results['input_sha256']={file:hashlib.sha256((ROOT/file).read_bytes()).hexdigest() for file in
        ('stage3/landmarks/film.py','stage2/landmarks/film.py','stage3/cladding/film.py',
         'tools/film/look.py','tools/film/timing.py','timeline.csv')}
    (HERE/'report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    with (HERE/'points.csv').open('w',newline='') as file:
        w=csv.writer(file);w.writerow('id slot begin end time expected observed'.split());w.writerows(samples)
if __name__=='__main__':main()
