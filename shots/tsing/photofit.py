"""Fit a pinhole model to handheld photograph c12. No image content in the scene."""
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from pyproj import Transformer
from shapely.geometry import Polygon,LineString
from scipy.ndimage import map_coordinates
import json

data=json.loads(Path('shots/tsing/geometry.json').read_text())
mw,ty=[np.mean(np.asarray(data['tmb']['pylons'])[k:k+2],axis=0)+[835000,817000] for k in (0,2)]
ax=(ty-mw)/np.linalg.norm(ty-mw)
ori=(ty+mw)/2
mw,ty=ori-688.5*ax,ori+688.5*ax
cross=np.array([-ax[1],ax[0]])
survey=np.array([[826376.8,824300.,80.,215.,-2.,26.]])[0]
geod=Transformer.from_crs(2326,4326,always_xy=True).transform
print("centre/axes",ori,ax,cross,"centroid",geod(*ori))
for name,st in zip(("Ma Wan tower","Tsing Yi tower","Ma Wan anchorage","Tsing Yi anchorage"),(-688.5,688.5,-1143.5,988.5)):
    pos=ori+ax*st
    print(name,'HK80',pos,'WGS84',geod(*pos))
pts=np.array([(*pos,h) for pos in [ty-20*cross,ty+20*cross,mw-20*cross,mw+20*cross] for h in ([206,73.] if pos[0]>826000 else [206,69.])])
ref=np.array([[48,126],[48,269],[66,119],[68,269],[546.5,215],[546,258],[559,215],[559,258]])
def project(params,points=pts,wh=(720,540)):
    x,y,z,b,d,lens=params
    b,d=np.radians([b,d])
    right=np.array([np.cos(b),-np.sin(b),0])
    front=np.array([np.sin(b)*np.cos(d),np.cos(b)*np.cos(d),np.sin(d)])
    up=np.cross(right,front)
    v=points-np.array([x,y,z])
    return np.array(wh)/2+wh[0]*lens/36*(v@np.array([right,-up]).T)/(v@front)[:,None]
def loss(params):
    return np.r_[(project(params)-ref).ravel(),(params-survey)/[8,8,4,9,5,2]]
def sightlines():
    """Coarse view screen before haze. No rendered imagery."""
    dem=np.load('assets/terrain/dem.npz')['z']
    homes=[(t,Polygon(g)) for _,_,t,g,_ in data['houses']]
    sample=[]
    for year,base,top,poly in data['terminals']:
        sample.append(('Terminal'+str(year),[(x,y,top) for x,y in poly]))
    for year,ends in data['strip']:
        sample.append(('Runway'+str(year),[(*p,8.1) for p in np.linspace(*ends,100)]))
    sample.append(('HK link road',[(x,y,16.+11.*max(0.,1.-abs(x+29000.)/2200.)) for poly in data['hzmb'] for x,y in poly]))
    for eye_h in (142.,156.,170.):
        params=[-8606,7245,eye_h,218,-6.8,22.5]
        eye=np.array(params[:3])
        for name,pp in sample:
            uv=project(params,np.array(pp),(1280,720))
            passing=[]
            for (x,y,h),(u,v) in zip(pp,uv):
                if not 0<u<1280:continue
                target=np.array([x,y,h])
                line=eye+(target-eye)*np.linspace(.003,.997,1400)[:,None]
                z=map_coordinates(dem,[(line[:,1]+17000)/10,(line[:,0]+35000)/10],order=1)
                if (z>line[:,2]).any():continue
                seg=LineString([eye[:2],target[:2]])
                if any(g.intersects(seg) and eye[2]+(h-eye[2])*seg.project(g.centroid,normalized=True)<t for t,g in homes):continue
                passing.append((u,v))
            print('screen',eye_h,name,'unblocked terrain and houses',len(passing),'of',len(pp),
                  'xy bounds', (np.round(np.min(passing,axis=0),1),np.round(np.max(passing,axis=0),1)) if passing else '-')
if __name__=='__main__':
    fit=least_squares(loss,survey)
    print('c12 position, heading, pitch, focal on horizontal 36 mm',fit.x)
    print('predicted image xy (px)',project(fit.x).round(1))
    print('2D RMS px',np.sqrt(np.mean(np.sum((project(fit.x)-ref)**2,axis=1))))
    p=np.r_[pts,[[*ty,0],[*mw,0],[811000,819400,24],[808000,817000,15],[809600,821400,7],[812000,820000,40]]]
    for dz in (0,14,28):
        print('rise',dz,project([826394,824245,142+dz,218,-6.8,22.5],p,(1280,720)).round())
    sightlines()
