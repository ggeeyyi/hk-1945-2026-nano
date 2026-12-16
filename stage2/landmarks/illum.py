import bpy
import numpy as np
from copy import copy
from math import sin,cos,tau
from random import Random
from geometry import ROOT
from assets.central.model import ITEMS, Site, edges, xyrect, SIDES
from look import G,rgb,atmosphere

def build(ctx):
    if ctx.shot!='tst': return []
    c=copy(ctx)
    c.parts={}

    def glow(name,color,power):
        m=bpy.data.materials.new('Harbour · '+name)
        m.use_nodes=True
        g=G(m)
        em=g.node('Emission')
        em.inputs[0].default_value=rgb(color)
        em.inputs[1].default_value=power
        atmosphere(c,g,em)
        m.cycles.emission_sampling='NONE'
        return m

    pearl=glow('Trusses','e4f7ff',22)
    ice=glow('Fin','c5eaff',14)
    gold=glow('Lantern','ffba70',12)
    warm=glow('Concourse','ffdfa9',3.7)
    wheel=glow('Rim','97aeff',19)
    lights=[glow('Apron','ffd698',28),glow('Quartz','e3f9ff',44),
            glow('Dock','ff9853',58),glow('Indigo','517fff',74),
            glow('Jade','5de5ca',51),glow('Rose','ff5279',64)]

    for key,m in (('central_boc',pearl),('central_wheel',wheel)):
        for s in bpy.data.objects[key].material_slots:
            if s.material==c.mats['light']:
                s.link='OBJECT'
                s.material=m

    for item in ITEMS:
        kind=item['kind']
        if kind not in ('ifc1','ifc2','star4','boc','wheel'): continue
        for j in range(len(item['parts'])):
            b=Site(c,item,j)
            w,d=b.w/2,b.d/2
            if kind.startswith('ifc'):
                s,z,h,m=(w*.7923,371,16.5,ice) if kind=='ifc2' else (w*.9544,189,8.4,gold)
                for side in range(4):
                    a=side*tau/4
                    for i in range(-4,5,2):
                        u=i*b.w*.067
                        x,y=cos(a)*u-sin(a)*s,sin(a)*u+cos(a)*s
                        top=b.h-(abs(i)/4)**1.3*h
                        b.bar((x*1.082,y*1.082,z),(x*.9,y*.9,top-.5),.31,m,6,.26)
            elif kind=='boc':
                p=xyrect(52*1.035,52*1.035)
                for (a,t),z in zip(edges(p),(263,211,107,159)):
                    for u in range(3,z-51,52):
                        for v,q in ((a,t),(t,a)):
                            b.bar((*v,u),(*q,u+52),.22,pearl,6)
            elif kind=='wheel':
                for s in SIDES:
                    b.bar((4*s,0,31),(4.2*s,0,31),1.84,ice,14)
                    for i in range(0,42,3):
                        a=tau*i/42
                        b.bar((s*2.1,0,31),(s*1.15,26.25*sin(a),31+26.25*cos(a)),.105,ice,5)
            elif j<2:
                for s in SIDES:
                    for i in range(-4,5):
                        b.box(s*(w-2.52),i*b.d*.09,6,.21,4.85,7.44,warm)
                    for i in range(-2,3):
                        b.box(i*4.2,s*(d-1.94),5,3.42,.24,6.7,warm)
                    b.box(0,s*(d-.51),19.8,21,.24,20.18,gold)
                    for x in (-10,10):
                        b.ell(x,s*(d-.38),4.66,.51,.51,.43,lights[1],8)
            else:
                for i in range(-10,11):
                    b.box(i*5.2,10.95,4.8,3.25,.24,6.5,warm if i%6 else ice)

    # Trace the northern shore except at the ferry piers.
    mask=np.load(ROOT/'assets/city/shore-2026.npy',mmap_mode='r')
    r=Random(1915)
    x=-1270
    while x<1410:
        x+=r.uniform(12,35)
        if -385<x<-224 or r.random()<.12: continue
        edge=np.flatnonzero(mask[:1330,round((x+5500)/4)])
        if not len(edge): continue
        y=int(edge[-1])*4-5504
        z=max(3.7,c.z(x,y))
        if z>14: continue
        tip=x,y,z+r.uniform(3.2,6.8)
        c.cyl('Quay',(x,y,z-4),tip,.115,'metal',6)
        k=int((x+1400)//94)%8
        m=lights[(0,1,4,2,1,5,0,3)[k] if r.random()<.6 else r.randrange(2)]
        a=r.uniform(.46,.86)
        c.sphere('Quay',tip,(a,a,.38),m,8)
        if r.random()<.45:
            c.box('Quay',(x,y+.21,tip[2]-.89),(3.26,.35,.58),m)
    return c.flush('Harbour light')
