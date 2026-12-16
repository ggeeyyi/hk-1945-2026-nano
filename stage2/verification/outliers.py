"""Height screen and conservative 3D camera tests independent of renderer culling."""
import numpy as np
from check import ROOT,HERE,getrows,write,year
from collections import Counter
from pathlib import Path
import ast,math,json
import xml.etree.ElementTree as ET
import io,zipfile,csv,pyproj,sqlite3
import shapely as sh

def evidence(vals):
    paths=next((ROOT/'data/age').glob('*.gpkg'))
    conn=sqlite3.connect(f'file:{paths}?mode=ro&immutable=1',uri=True)
    wanted={x[0][4:] for x in vals}
    def read(blob):
        start=8+(0,32,48,48,64)[(blob[3]>>1)&7]
        return sh.make_valid(sh.from_wkb(blob[start:]))
    podiums=[(int(obj),float(base),read(blob)) for obj,base,blob in conn.execute(
        "select OBJECTID,BaseHeight,geom from Building where Status='Active' and BuildingBlockType='Podium' and BaseHeight is not null")]
    tree=sh.STRtree([r[2] for r in podiums])
    actual={}
    for csuid,oid,tc,base,top,blob in conn.execute(
        "select BuildingCSUID,OBJECTID,BuildingNameTC,BaseHeight,TopHeight,geom from Building where Status='Active'"):
        if csuid not in wanted:continue
        tower=read(blob)
        # Independent corroboration of podium base under each tower by
        # maximising intersection area among the original LandsD features.
        choices=[(tower.intersection(podiums[i][2]).area/tower.area,i) for i in tree.query(tower)]
        share,key=max(choices,default=(0,None))
        podium=(podiums[key][0] if share>.50 else '')
        ground=min(base,podiums[key][1]) if podium else base
        actual[csuid]=(oid,tc,round(top-base,1),podium,round(share,3),ground,top,round(top-ground,1))
    candidates=[[] for _ in vals]
    proj=pyproj.Transformer.from_crs(4326,2326,always_xy=True)
    centres=np.array([[x[5],x[6]] for x in vals])
    with zipfile.ZipFile('data/age/bd.zip') as z:
        for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]),encoding='utf-8-sig')):
            try:x,y=proj.transform(float(r['LONGITUDE']),float(r['LATITUDE']))
            except (TypeError,ValueError):continue
            dist=np.hypot(centres[:,0]-(x-835000),centres[:,1]-(y-817000))
            for k in np.flatnonzero(dist<70):
                candidates[k].append((round(dist[k],1),r['NSEARCH2_E'],r['NSEARCH3_E'],r['ADDRESS_E']))
    b=[]
    for j,r in enumerate(vals):
        csuid=r[0][4:]
        for c in sorted(candidates[j])[:3] or [['']*4]:
            b.append([r[0],r[2],r[3],*actual[csuid],*c])
    write('c_dates.csv','id start height_m OBJECTID source_tc tower_only_m podium_id coverage ground_mPD top_mPD landsd_m op_distance_m op_no op_date address',b)
    matches=[]
    for r in ET.parse('data/age/bnb-u.xml').getroot():
        key=r.findtext('EnglishBuildingName1')
        if key in ('Wing On House','Summit Court','Grand Waterfront','Century Tower I','Telecom House'):
            matches.append([key,r.findtext('ChineseBuildingName1'),r.findtext('ChineseAddress1'),r.findtext('YearBuild')])
    write('c_rvd.csv','name source_tc address year',matches)

def camera(shot,n):
    u=np.linspace(0,1,n)
    if shot=='peak':
        x,y,z,b,e,lens=-1830.42,-1521.283,417.5,58.2,-12.1,25.8
    elif shot=='lion':
        q=u*(1.42-.42*u)
        x,y,z,b,e,lens=2033+28*q,6795-98*q,480+27*q,166.,-8.-5*q,24.5
    else:
        q=np.minimum(1,u/.92)
        p=q**2*(3-2*q)
        x,y,z=489-124*p,269-238*p,25.8+17.2*p**3
        b,e,lens=192.25+13.43*p,2+1.8*p-5*np.sin(np.pi*p)**2,24.
    b,e=np.deg2rad(b+u*0),np.deg2rad(e+u*0)
    eye=np.array([x+u*0,y+u*0,z+u*0]).T
    forward=np.array([np.sin(b)*np.cos(e),np.cos(b)*np.cos(e),np.sin(e)]).T
    right=np.array([np.cos(b),-np.sin(b),u*0]).T
    up=np.cross(right,forward)
    planes=np.stack([forward,forward*(18/lens)+right,forward*(18/lens)-right,
                     forward*(10.125/lens)+up,forward*(10.125/lens)-up],axis=1)
    return eye,planes

def main():
    rows=getrows('timeline.csv')
    c=[r for r in rows if r['id'].startswith('age_')]
    a=[r for r in rows if r['grade']=='A']
    with np.load('assets/city/data.npz') as data:d=dict(data)
    # Look for C records exceeding the tallest catalogued A at first appearance.
    maxA={t:max(float(r['height']) for r in a if int(r['start'])<=t<year(r['end'],9999)) for t in range(1945,2027)}
    ceiling=np.array([maxA.get(max(1945,t),9999) for t in d['start']])
    tall=d['h']-ceiling>.05
    estimate=d['estimated']&(d['h']>=150)
    above=d['h']>=200
    idx=np.flatnonzero(above|tall|estimate)
    bmin,bmax=[],[]
    for j in idx:
        i=d['ix'][j]
        g=d['xy'][d['offset'][i]:d['offset'][i+1]]
        bmin.append([*g.min(0),d['z'][j]])
        bmax.append([*g.max(0),d['z'][j]+d['h'][j]])
    bmin,bmax=np.array(bmin)-5,np.array(bmax)+8
    ctr=(bmin+bmax)/2
    half=(bmax-bmin)/2
    # Compare the conservative geometric result with the scene module's broad phase.
    astree=ast.parse((ROOT/'stage2/urban/film.py').read_text())
    nodes=[n for n in astree.body if (isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
                                      and n.targets[0].id=='VIEWS') or (isinstance(n,ast.FunctionDef) and n.name=='field')]
    ns=dict(math=math,np=np)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'urban field','exec'),ns)
    m=[]
    shots=[('peak',1),('lion',360),('lion',420),('tst',900)]
    for shot,n in shots:
        eye,planes=camera(shot,n)
        diff=ctr[None,:,:]-eye[:,None,:]
        proj=np.einsum('nbi,npi->nbp',diff,planes)
        radii=np.einsum('bi,npi->nbp',half,abs(planes))
        maybe=(proj+radii>=0).all(axis=-1)
        picked=ns['field'](d,shot)[idx]
        m.append([maybe.sum(axis=0),picked])
    vals=[]
    for j,k in enumerate(idx):
        r=c[k]
        vals.append([r['id'],r['name'],int(d['start'][k]),round(float(d['h'][k]),1),r['notes'],
                     round(float(d['x'][k]),1),round(float(d['y'][k]),1),ceiling[k],int(tall[k]),int(estimate[k]),
                     *[int(q[0][j]) for q in m],*[int(m[h][1][j]) for h in [0,1,3]],r['source']])
    write('outliers.csv','id name model_start height_m reason x y tallest_A higher_than_A estimated_150m peak_1 lion_360 lion_420 tst_900 built_peak built_lion built_tst source',vals)
    evidence(vals)
    for r in vals:
        if r[8] or r[9]:print(*r[:-1])
    print('Count screened',len(c),'candidates',len(vals),'taller than A',sum(tall),'estimated 150m+',sum(estimate),'200m+',sum(above))
    print('Max C 1945',d['h'][(d['start']<=1945)&(d['end']>1945)].max())

if __name__=='__main__':main()
