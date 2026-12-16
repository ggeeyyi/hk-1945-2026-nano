"""Registered landmarks and independently timed construction components."""
import csv
import math
import bpy
import numpy as np
from geometry import Context, ROOT, link
from timing import frame_year, peakframe
from look import material
from assets.central import model as central
from assets.kowloon import model as kowloon
from assets.east import model as east


ZONES = dict(central=central, east=east, kowloon=kowloon)
ROWS = {}
for zone in ZONES:
    with (ROOT/'assets'/zone/'rows.csv').open(encoding='utf-8') as fh:
        for row in csv.DictReader(fh):
            ROWS[row['id']] = row


def dates(row):
    return tuple(float((row[k] or '9999').replace('估计', '')) for k in ('start', 'end'))


def fraction(frame, start, end):
    # The calendar is clamped for both holds. Buildings present in 1945
    # already stand at their full height on the first shot of the film.
    u = 1.
    if start > 1945:
        u = min(u, (frame - peakframe(start))/60.)
    if end <= 2026:
        u = min(u, (peakframe(end) - frame)/60.)
    u = max(u, 0.)
    return u*u*(3.-2.*u)


class Collector(Context):
    def __init__(self, ctx):
        self.__dict__.update(vars(ctx))
        self.lo, self.hi = frame_year(ctx.begin), frame_year(ctx.end)
        # Range selects buildings. Old and renovated geometry are sampled
        # separately even when a range starts midway through a renovation.
        self.year = min(self.lo,1990)
        self.parts = {}
        self.blocks = {}
        self.atoms = {}

    def visible(self, start, end=None):
        return (start is None or start <= self.hi) and (not end or self.lo < end)

    def mesh(self, name, verts, faces, mat):
        key = 'east_'+name if self.zone == 'east' else name
        if key in REVISIONS:
            self.atoms.setdefault(key,[]).append((tuple(map(tuple,verts)),tuple(map(tuple,faces)),mat))
            return
        self.parts = self.blocks.setdefault(key, {})
        super().mesh(name, verts, faces, mat)


CHANGES = dict(pen=(1994,), art=(2019,), marine=(2009,), roundhouse=(2009,),
               elements=(2000,2002,2003,2005,2007), water=(2007,), sorrento=(2007,),
               arch=(2007,), harbour=(2007,))
ENTRIES = {e['id']:e for e in kowloon.ENTRIES if e['form'] in CHANGES}
REVISIONS = set(ENTRIES)|{'central_mandarin'}


def regroup(c,atoms):
    c.parts = {}
    for v,f,m in atoms:
        Context.mesh(c,'',v,f,m)
    return c.parts


def components(c,key,base):
    start,end = dates(ROWS[key])
    if key == 'central_mandarin':
        years = (2006,)
        entry = next(x for x in central.ITEMS if x['kind']=='mandarin')
        c.zone = 'central'
    else:
        entry = ENTRIES[key]
        years = CHANGES[entry['form']]
        c.zone = 'kowloon'
    snapshots = [(start,c.atoms.get(key,[]))]
    for year in years:
        c.year = year
        c.atoms[key] = []
        if key == 'central_mandarin':
            for j in range(len(entry['parts'])):
                central.hotel(central.Site(c,entry,j))
        else:
            kowloon._BUILDERS[entry['form']](c,entry)
        snapshots.append((year,c.atoms[key]))
    # One source mesh() call is one complete primitive. Handle coincident
    # primitives by occurrence, and keep material changes off the geometry.
    tracks = {}
    for year,atoms in snapshots:
        seen = {}
        for v,f,m in atoms:
            token=(v,f)
            i=seen.get(token,0)
            seen[token]=i+1
            tracks.setdefault((v,f,i),[]).append((year,m))
    buckets = {}
    for (v,f,_),history in tracks.items():
        a = history[0][0]
        b = next((y for y in years if y>history[-1][0]),end)
        mat = history[0][1]
        if history[-1][1]!=mat:
            mat = (mat,history[-1][1],history[-1][0])
        pivot = base
        if key == 'kowloon_art' and a==2019:
            pivot=6.7
        if key in ('kowloon_marine','kowloon_roundhouse') and (b==2009 or a==2009):
            pivot=2.7 if a==2009 else 2.
        if key in ENTRIES and entry['form'] in ('water','sorrento','arch','harbour'):
            # A change to the *bottom* extent of a support is not a new
            # building. Split its vertical interval at the top of the podium.
            if b==2007:
                v=tuple((x,y,min(z,22.98)) for x,y,z in v)
                # Retain an inset concrete core while the old facing retracts
                # and the wider station podium grows around the tower shafts.
                cx=sum(x for x,y,z in v)/len(v)
                cy=sum(y for x,y,z in v)/len(v)
                core=tuple((cx+.94*(x-cx),cy+.94*(y-cy),23.31 if z>20 else 2.5)
                           for x,y,z in v)
                buckets.setdefault((start,end,base),[]).append((core,f,'concrete'))
            elif a==2007:
                a=start
        buckets.setdefault((a,b,pivot),[]).append((v,f,mat))
    if key in ('kowloon_marine','kowloon_roundhouse'):
        # The old bank is cut back to make way for a terrace. A recessed
        # retaining core supports the unchanged buildings during both moves.
        p = entry['pieces'][-1]
        c.atoms[key]=[]
        kowloon.ring(c,key,p,2.,14.46,'stone',-.008)
        buckets[(start,end,base)].extend(c.atoms[key])
    for (a,b,pivot),atoms in buckets.items():
        if a<=c.hi and c.lo<b:
            yield a,b,pivot,regroup(c,atoms)


def collect(ctx):
    c = Collector(ctx)
    for c.zone, zone in ZONES.items():
        zone.build(c)
    bases = {q['id']:q['parts'][0]['base'] for q in central.ITEMS}
    bases.update({q['id']:q['z'] for q in kowloon.ENTRIES})
    bases.update({'east_'+k:q['z'] for k,q in east.FORMS.items()})
    bases.update({'east_'+k:max(3.6,c.z(q['x'],q['y'])) for k,q in east.OLD.items()})
    bases['east_cwb'] = 3.6

    for key,groups in c.blocks.items():
        pivot = 31.6 if key=='kowloon_artroof' else bases[key]
        yield key,*dates(ROWS[key]),pivot,groups
    for key in sorted(REVISIONS):
        if c.visible(*dates(ROWS[key])):
            for part in components(c,key,bases[key]):
                yield key,*part


def make_mesh(ctx, key, parts, base, start, end, coatings):
    me = bpy.data.meshes.new(key)
    verts, faces, slots = [], [], []
    for mat, (v,f) in parts.items():
        offset = len(verts)
        verts.extend((x,y,z-base) for x,y,z in v)
        faces.extend(tuple(offset+i for i in face) for face in f)
        slots.extend([len(me.materials)]*len(f))
        if isinstance(mat,tuple):
            old,new,year=mat
            coatings.append((me,len(me.materials),year,material(ctx,old),material(ctx,new)))
            mat=old
        me.materials.append(material(ctx,mat))
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set('material_index', np.asarray(slots,dtype=np.int32))
    height = float(ROWS[key]['height'] or max(v[2] for v in verts))
    for field, value in dict(start=start,end=end,wallheight=height,wallbase=base).items():
        attr = me.attributes.new(field, 'FLOAT', 'FACE')
        attr.data.foreach_set('value', np.full(len(faces), value, np.float32))
    me.update()
    return me


def build(ctx):
    if ctx.shot not in ('peak','lion','tst'):
        return []
    objects, moving, coatings = [], [], []
    faces = bevels = 0
    for key,start,end,base,groups in collect(ctx):
        row = ROWS[key]
        tag='' if (start,end)==dates(row) else f'_{start:g}_{end:g}'
        me=make_mesh(ctx,key,groups,base,start,end,coatings)
        ob = link(key+tag, me)
        ob['registry_id']=key
        objects.append(ob)
        faces += len(me.polygons)
        if row['grade']=='A':
            mod = ob.modifiers.new('Edge highlights', 'BEVEL')
            mod.width = .045
            mod.segments = 1
            mod.limit_method = 'ANGLE'
            mod.angle_limit = math.radians(38)
            mod.use_clamp_overlap = True
            bevels += 1
        ob.location.z = base
        if (fraction(ctx.begin-1,start,end) < 1 or fraction(ctx.end+1,start,end) < 1):
            ctx.key_object(ob,lambda f: ((0,0,base),(0,0,0),(1,1,fraction(f,start,end))))
            moving.append((ob, start, end))

    @ctx.on_frame
    def update(c):
        for me,slot,year,old,new in coatings:
            m = new if c.year>=year else old
            if me.materials[slot]!=m:
                me.materials[slot]=m
        for ob,start,end in moving:
            hide = fraction(c.frame,start,end) <= 0.
            if ob.hide_render != hide:
                ob.hide_render = hide
    update(ctx)
    ctx.stats['Landmarks'] = faces
    print('BUILT Landmarks',len(objects),'objects',faces,'faces',bevels,'bevels',flush=True)
    return objects
