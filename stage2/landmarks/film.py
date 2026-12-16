from itertools import pairwise
from collections import Counter, defaultdict
import bpy
import numpy as np
from geometry import Context, ROOT
from timing import frame_year, peakframe
from look import material
from assets.central import model as central
from assets.east import model as east
from assets.kowloon import model as kw

ROWS={r['id']:r for zone in ('central','east','kowloon')
      for r in central.rows(ROOT/'assets'/zone/'rows.csv')}

def dates(row):
    return tuple(float((row[k] or '9999').replace('估计','')) for k in ('start','end'))

def fraction(frame,start,end):
    u=min(60,frame-peakframe(start) if start>1945 else 60,
          peakframe(end)-frame if end<=2026 else 60)
    u=max(u,0)/60
    return u*u*(3-2*u)

towers=('water','sorrento','arch','harbour')
years=dict(pen=[1994],art=[2019],marine=[2009],roundhouse=[2009],
           elements=[2000,2002,2003,2005,2007],
           **dict.fromkeys(towers,[2007]))
revisions={e['id']:e for e in kw.ENTRIES if e['form'] in years}
revisions['central_mandarin']=next(e for e in central.ITEMS if e['kind']=='mandarin')

class Collector(Context):
    def __init__(self,c):
        self.__dict__.update(vars(c))
        self.lo,self.hi=map(frame_year,(c.begin,c.end))
        self.year=min(self.lo,1990)  # Sample the original structures first.
        self.blocks=defaultdict(dict)
        self.atoms=defaultdict(list)

    def visible(self,start,end=None):
        return (start is None or start<=self.hi) and (not end or self.lo<end)

    def mesh(self,k,v,f,m):
        if k in revisions:
            self.atoms[k].append((tuple(map(tuple,v)),tuple(map(tuple,f)),m))
        else:
            self.parts=self.blocks[k if k in ROWS else 'east_'+k]
            super().mesh(k,v,f,m)

def components(c,k,base,start,end):
    e=revisions[k]
    form=e.get('form')
    changes=years[form] if form else [2006]
    tracks=defaultdict(list)
    # Match primitives by geometry and occurrence, independently of paint.
    for a,b in pairwise([None,*changes,end]):
        if a is None:
            a=start
        else:
            c.year=a
            if form:
                kw._BUILDERS[form](c,e)
            else:
                for i in range(len(e['parts'])):
                    central.hotel(central.Site(c,e,i))
        seen=Counter()
        for v,f,m in c.atoms.pop(k,[]):
            seen[v,f]+=1
            tracks[v,f,seen[v,f]].append((a,b,m))

    groups=defaultdict(dict)
    def add(a,b,z,v,f,m):
        c.parts=groups[a,b,z]
        Context.mesh(c,k,v,f,m)

    bank=form in ('marine','roundhouse')
    for (v,f,_),history in tracks.items():
        a,_,m=history[0]
        y,b,n=history[-1]
        if m!=n: m=m,n,y
        z=base
        if form=='art' and a==2019: z=6.7
        if bank:
            if a==2009: z=2.7
            elif b==2009: z=2
        if form in towers:
            # Keep the inset core as the podium replaces the tower foot.
            if b==2007:
                x0,y0,_=(sum(t)/len(v) for t in zip(*v))
                core=[(x0+.94*(x-x0),y0+.94*(y-y0),23.31 if z>20 else 2.5) for x,y,z in v]
                add(start,end,base,core,f,'concrete')
                v=[(x,y,min(z,22.98)) for x,y,z in v]
            elif a==2007: a=start
        add(a,b,z,v,f,m)
    if bank:
        kw.ring(c,k,e['pieces'][-1],2,14.46,'stone',-.008)
        for atom in c.atoms.pop(k):
            add(start,end,base,*atom)
    for (a,b,z),parts in groups.items():
        if c.visible(a,b):
            yield k,a,b,z,parts

def collect(ctx):
    c=Collector(ctx)
    central.build(c)
    east.build(c)
    kw.build(c)
    bases={e['id']:e['parts'][0]['base'] for e in central.ITEMS}
    bases.update((e['id'],e['z']) for e in kw.ENTRIES)
    bases.update(('east_'+k,e['z']) for k,e in east.FORMS.items())
    bases.update(('east_'+k,max(3.6,c.z(e['x'],e['y']))) for k,e in east.OLD.items())
    bases.update(east_cwb=3.6,kowloon_artroof=31.6)
    for k,parts in c.blocks.items():
        yield k,*dates(ROWS[k]),bases[k],parts
    for k in sorted(revisions):
        span=dates(ROWS[k])
        if c.visible(*span):
            yield from components(c,k,bases[k],*span)

def make_mesh(ctx,key,parts,base,start,end,coatings):
    me=bpy.data.meshes.new(key)
    verts,faces,slots=[],[],[]
    for i,(mat,(v,f)) in enumerate(parts.items()):
        offset=len(verts)
        verts.extend((x,y,z-base) for x,y,z in v)
        faces.extend(tuple(offset+j for j in face) for face in f)
        slots.extend([i]*len(f))
        if isinstance(mat,tuple):
            mat,new,year=mat
            coatings.append((me,i,year,material(ctx,mat),material(ctx,new)))
        me.materials.append(material(ctx,mat))
    me.from_pydata(verts,[],faces)
    me.polygons.foreach_set('material_index',np.asarray(slots,'i'))
    height=float(ROWS[key]['height'] or max(z for x,y,z in verts))
    for k,x in dict(start=start,end=end,wallheight=height,wallbase=base).items():
        me.attributes.new(k,'FLOAT','FACE').data.foreach_set('value',np.full(len(faces),x,'f'))
    me.update()
    return me

def build(ctx):
    # Lion and TST hold the calendar fixed, outside both repaint transitions.
    from stage3.landmarks import film
    return film.build(ctx)
