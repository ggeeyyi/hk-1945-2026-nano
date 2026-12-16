"""Night accents on the ferry frontage, existing trusses and roof fins."""
import math
import random
import bpy
import numpy as np
from geometry import ROOT, Context
from assets.central import model as central
from look import G, rgb, atmosphere


def build(ctx):
    if ctx.shot != 'tst':
        return []
    c = Context(ctx.frame, begin=ctx.begin, end=ctx.end)
    c.mats = ctx.mats
    c._air_group = ctx._air_group
    rng = random.Random(1915)
    def glow(name, colour, power):
        m = bpy.data.materials.new('Harbour · '+name)
        m.use_nodes = True
        g = G(m)
        em = g.node('Emission')
        em.inputs[0].default_value = rgb(colour)
        em.inputs[1].default_value = power
        atmosphere(ctx,g,em)
        m.cycles.emission_sampling = 'NONE'
        return m
    pearl = glow('Trusses','e4f7ff',22.)
    ice = glow('Fin','c5eaff',14.)
    gold = glow('Lantern','ffba70',12.)
    warm = glow('Concourse','ffdfa9',3.7)
    wheel = glow('Rim','9aafff',26.)
    lights = [glow(k,h,p) for k,h,p in (
        ('Apron','ffd698',28.), ('Quartz','e3f9ff',44.),
        ('Dock','ff9853',58.), ('Indigo','517fff',74.),
        ('Jade','5de5ca',51.), ('Rose','ff5279',64.))]

    # Use the exact source material slots. The IFC also has intermittent
    # window bands sharing 'light', so treat its fin edges separately below.
    native = ctx.mats['light']
    for key,m in (('central_boc',pearl), ('central_wheel',wheel)):
        obj = bpy.data.objects[key]
        for s in obj.material_slots:
            if s.material == native:
                s.link='OBJECT'
                s.material=m

    for item in central.ITEMS:
        kind = item['kind']
        if kind not in ('ifc1','ifc2','star4','boc','wheel'):
            continue
        for j in range(len(item['parts'])):
            b = central.Site(c,item,j)
            if kind.startswith('ifc'):
                big = kind=='ifc2'
                # Match the source loft at z=383 and z=189 respectively.
                s = b.w*.5*(.7923 if big else .9544)
                for side in range(4):
                    a = side*math.pi*.5
                    for i in range(-4,5,2):
                        u = i*b.w*.067
                        x,y = math.cos(a)*u-math.sin(a)*s, math.sin(a)*u+math.cos(a)*s
                        top = b.h-(abs(i)/4)**1.3*(16.5 if big else 8.4)
                        b.bar((x*1.082,y*1.082,371 if big else 189),
                              (x*.90,y*.90,top-.5),.31,ice if big else gold,6,.26)
            elif kind=='boc':
                # Cool lit seams on the exposed triangular faces. Refurbished
                # towers in front still occlude the lower facade from the pier.
                p = central.xyrect(52,52)
                for (a,d),z in zip(central.edges(p),(263,211,107,159)):
                    for u in range(3,z-51,52):
                        for start,end in ((a,d),(d,a)):
                            b.bar((start[0]*1.035,start[1]*1.035,u),
                                  (end[0]*1.035,end[1]*1.035,u+52),.22,pearl,6)
            elif kind=='wheel':
                for sign in (-1,1):
                    b.bar((4*sign,0,31),(4.2*sign,0,31),1.84,ice,14)
                    for i in range(0,42,3):
                        a=math.tau*i/42
                        b.bar((sign*2.1,0,31),(sign*1.15,26.25*math.sin(a),31+26.25*math.cos(a)),.105,ice,5)
            elif j<2:
                for sign in (-1,1):
                    for i in range(-4,5):
                        b.box(sign*(b.w*.5-2.52),i*b.d*.09,6.,.21,4.85,7.44,warm)
                    for i in range(-2,3):
                        b.box(i*4.2,sign*(b.d*.5-1.94),5.,3.42,.24,6.7,warm)
                    b.box(0,sign*(b.d*.5-.51),19.8,21,.24,20.18,gold)
                    for x in (-10.,10.):
                        b.ell(x,sign*(b.d*.5-.38),4.66,.51,.51,.43,lights[1],8)
            else:
                for i in range(-10,11):
                    b.box(i*5.2,10.95,4.8,3.25,.24,6.5,warm if i%6 else ice)

    # 4 m land mask, first row south. Trace the northern bank of the island.
    # Skip the Star Ferry fingers, which have their own entrance lighting.
    mask = np.load(ROOT/'assets/city/shore-2026.npy', mmap_mode='r')
    x = -1270.
    while x < 1410:
        x += rng.uniform(12,35)
        if -385 < x < -224 or rng.random()<.12:
            continue
        col = int(round((x+5500)/4))
        edge = np.flatnonzero(mask[:1330,col])
        if not len(edge):
            continue
        y = float(edge[-1])*4-5504
        z = max(3.7,ctx.z(x,y))
        if z>14:
            continue
        high = z+rng.uniform(3.2,6.8)
        c.cyl('Quay',(x,y,z-4),(x,y,high),.115,'metal',6)
        k = int((x+1400)//94)%8
        pick = (0,1,4,2,1,5,0,3)[k] if rng.random()<.6 else rng.randrange(2)
        rad = rng.uniform(.38,.71)
        c.sphere('Quay',(x,y,high),(rad,rad,.38),lights[pick],8)
        if rng.random()<.28:
            c.box('Quay',(x,y+.21,high-.89),(2.85,.35,.56),lights[pick])
    objects=c.flush('Harbour light')
    ctx.stats.update(c.stats)
    return objects
