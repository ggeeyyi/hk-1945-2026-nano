"""All registered Central, East and Kowloon geometry. One local Z pivot per ID."""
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
        self.year = self.lo
        self.parts = {}
        self.blocks = {}

    def visible(self, start, end=None):
        return (start is None or start <= self.hi) and (not end or self.lo < end)

    def mesh(self, name, verts, faces, mat):
        key = 'east_'+name if self.zone == 'east' else name
        self.parts = self.blocks.setdefault(key, {})
        super().mesh(name, verts, faces, mat)


def collect(ctx):
    c = Collector(ctx)
    for c.zone, zone in ZONES.items():
        zone.build(c)
    # The podium has no geometry at all before the first phase, even when
    # visible() requests a range containing it. Seed it at the first opening.
    if c.lo < 2000 <= c.hi:
        entry = next(x for x in kowloon.ENTRIES if x['form']=='elements')
        c.zone = 'kowloon'
        c.year = 2000
        kowloon.estate(c,entry)
    all_parts = {key: [(c.lo, parts)] for key, parts in c.blocks.items()}
    bases = {q['id']:q['parts'][0]['base'] for q in central.ITEMS}
    bases.update({q['id']:q['z'] for q in kowloon.ENTRIES})
    bases.update({'east_'+k:q['z'] for k,q in east.FORMS.items()})
    bases.update({'east_'+k:max(3.6,c.z(q['x'],q['y'])) for k,q in east.OLD.items()})
    bases['east_cwb'] = 3.6

    # The source models also have dated renovations within the same ID.
    # Only cache the affected meshes, never reconstruct a block at frame time.
    c.zone = 'central'
    if c.lo < 2006 <= c.hi:
        entry = next(x for x in central.ITEMS if x['kind']=='mandarin')
        c.year = 2006
        c.blocks = {}
        for j in range(len(entry['parts'])):
            central.hotel(central.Site(c,entry,j))
        all_parts[entry['id']].append((2006, c.blocks[entry['id']]))
    c.zone = 'kowloon'
    changes = dict(pen=(1994,), art=(2019,), marine=(2009,), roundhouse=(2009,),
                   elements=(2002,2003,2005,2007), water=(2007,), sorrento=(2007,),
                   arch=(2007,), harbour=(2007,))
    for entry in kowloon.ENTRIES:
        for year in changes.get(entry['form'], ()):
            if c.lo < year <= c.hi and entry['id'] in all_parts:
                c.year = year
                c.blocks = {}
                kowloon._BUILDERS[entry['form']](c, entry)
                all_parts[entry['id']].append((year, c.blocks[entry['id']]))
    return all_parts, bases


def make_mesh(ctx, key, parts, base, start, end):
    me = bpy.data.meshes.new(key)
    verts, faces, slots = [], [], []
    for mat, (v,f) in parts.items():
        offset = len(verts)
        verts.extend((x,y,z-base) for x,y,z in v)
        faces.extend(tuple(offset+i for i in face) for face in f)
        slots.extend([len(me.materials)]*len(f))
        me.materials.append(material(ctx, mat))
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
    parts, bases = collect(ctx)
    objects, moving = [], []
    faces = bevels = 0
    for key, versions in parts.items():
        base = bases[key]
        row = ROWS[key]
        start, end = dates(row)
        variants = [(year,make_mesh(ctx,key,groups,base,start,end)) for year,groups in versions]
        ob = link(key, variants[0][1])
        objects.append(ob)
        count = max(len(me.polygons) for _,me in variants)
        faces += count
        if row['grade']=='A' and float(row['height']) >= 145 and count <= 6000:
            mod = ob.modifiers.new('Edge highlights', 'BEVEL')
            mod.width = .055
            mod.segments = 1
            mod.limit_method = 'ANGLE'
            mod.angle_limit = math.radians(75)
            mod.use_clamp_overlap = True
            bevels += 1
        ob.location.z = base
        if (fraction(ctx.begin-1,start,end) < 1 or fraction(ctx.end+1,start,end) < 1):
            ctx.key_object(ob,lambda f: ((0,0,base),(0,0,0),(1,1,fraction(f,start,end))))
            moving.append((ob, start, end, variants))
        elif len(variants)>1:
            moving.append((ob, start, end, variants))

    @ctx.on_frame
    def update(c):
        for ob,start,end,variants in moving:
            hide = fraction(c.frame,start,end) <= 0.
            if ob.hide_render != hide:
                ob.hide_render = hide
            if len(variants)>1:
                me = next(me for year,me in reversed(variants) if c.year >= year)
                if ob.data != me:
                    ob.data = me
    update(ctx)
    ctx.stats['Landmarks'] = faces
    print('BUILT Landmarks',len(objects),'IDs',faces,'faces',bevels,'bevels',flush=True)
    return objects
