"""High Island camera, terrain and dam surfaces in local HK80 metres."""
import json
from functools import cache
from itertools import pairwise
from math import cos, hypot, radians, sin, tan
from pathlib import Path
from random import Random

import numpy as np

ROOT=Path(__file__).resolve().parent
YEAR=1978
CLOSE=1974


def shoreline():
    # Northernmost exposed cell on each 5 m transect of Po Pin Chau.
    dem=np.load(ROOT.parents[1]/'assets/terrain/original5.npy',mmap_mode='r')
    x=np.arange(21915,22150,5)
    y=np.arange(7200,7600,5)[::-1]
    land=dem[(y[:,None]+17000)//5,(x+35000)//5]>1
    return np.column_stack((x,y[land.argmax(axis=0)])).astype(float)


A=json.loads((ROOT/'axis.json').read_text())
A['shore']=shoreline()


def camera(ctx):
    x,y=22121-29*ctx.u,7369+23*ctx.u
    az=radians(309)
    return (x,y,5.62),(x+620*sin(az),y+620*cos(az),5.62+620*tan(radians(3))),30.


@cache
def sheet(modern):
    with np.load(ROOT/'terrain.npz') as data:
        return data['present' if modern else 'historic'],int(data['x0']),int(data['y0'])


def sample(a,i,j):
    m,n=i.astype('i'),j.astype('i')
    dx,dy=i-m,j-n
    def row(k):
        return (1-dx)*a[k,m]+dx*a[k,m+1]
    return (1-dy)*row(n)+dy*row(n+1)


def terrain(ctx,x,y,z):
    if ctx.shot!='saikung':return z
    a,x0,y0=sheet(ctx.year>=YEAR)
    x,y=np.broadcast_arrays(x,y)
    m=(x>x0)&(y>y0)&(x<22500)&(y<10300)
    if not m.any():return z
    out=z.astype('f')
    out[m]=sample(a,(x[m]-x0)/5,(y[m]-y0)/5)
    return out


def strips(ctx,name,path,faces,profile,colors):
    """Sweep successive profile edges along (x, y, normal x, normal y)."""
    for edge,color in zip(pairwise(profile),colors):
        verts=[(x+nx*u,y+ny*u,z) for x,y,nx,ny in path for u,z in edge]
        ctx.mesh(name,verts,faces,color)


def dam(ctx):
    points=np.asarray(A['crest'][5:-8])
    segments=np.diff(points,axis=0)
    arc=np.r_[0,np.linalg.norm(segments,axis=1).cumsum()]
    unit=np.array([v/np.linalg.norm(v) for v in segments])

    def point(t):
        i=(arc.searchsorted(t)-1).clip(0,len(segments)-1)
        return points[i]+(t-arc[i])[:,None]*unit[i]

    span=np.linspace(-10,arc[-1]+29,187)
    track=point(span+19)-point(span-19)
    track/=np.linalg.norm(track,axis=1)[:,None]
    path=np.c_[point(span),track[:,::-1]*[1,-1]]
    road=[(-7,64.7),(-6.8,66.2),(-5.8,66.2),(-5.8,65.42),(5.8,65.42),
          (5.8,66.15),(6.65,66.15),(6.9,65),(7,64.75),(122,-1)]
    colors=['#a39a8d','#cbbca6','#978975','#726a5c','#928267','#c2b298','#afa083','#97846f','#89735d']
    faces=[(j,j+1,j+3,j+2) for j in range(0,2*len(path)-2,2)]
    strips(ctx,'Main dam rim',path,faces,road,colors)

    # Draw all three offsets even on the fixed first row to keep the rock pattern.
    uniform=Random(80365).uniform
    previous=[]
    for j in range(45):
        row=[]
        for x,y,nx,ny in path:
            t=uniform(-.9,.9)
            u=7+(j+uniform(-.36,.36))*2.58
            h=64.83-(u-7)*.556+uniform(.02,.53)
            if not j:u,h=7,64.88
            row.append((x+nx*u-ny*t,y+ny*u+nx*t,h))
        for (a,b),(c,d) in zip(pairwise(previous),pairwise(row)):
            ctx.mesh('Rockfill',[a,c,d,b],[(0,1,2),(0,2,3)],None)
        previous=row


def breakwater(ctx):
    a,b=np.array(A['breakwater'])
    length=hypot(*(b-a))
    dx,dy=(b-a)/length
    path=[(a[0]+dx*s,a[1]+dy*s,-dy,dx) for s in (-8,length+8)]
    profile=[(-4,-2),(28,14.75),(30,16.95),(32.25,16.95),(33,17.92),(34.8,17.92),
             (35,17.45),(41.6,17.45),(42,17.81),(43,17.81),(43,16.7),(84,1)]
    # The film's Surface assigns rockfill tones and distinguishes only the first slope.
    colors=['#554c42']+['#898073']*(len(profile)-2)
    strips(ctx,'Cofferdam core',path,[(0,2,3,1)],profile,colors)
