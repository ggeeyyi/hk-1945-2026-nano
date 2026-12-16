"""Check hilltops, sea samples and the interface contract independently of Blender."""
import csv
from pathlib import Path
import os
for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "GDAL_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np
from pyproj import Transformer

HERE = Path(__file__).resolve().parent
DTM_LINK = 'https://data.gov.hk/en-data/dataset/hk-landsd-openmap-5m-grid-dtm/resource/620c4f4f-eac4-472f-9074-dffa2ad596fd'
HEIGHT_LINK = 'https://www.landsd.gov.hk/doc/en/Pamphlet/hk_geographic_data_sheet.pdf'
CEDD_LINK = 'https://www.cedd.gov.hk/eng/about-us/organisation/geo/pub_info/memoirs/geology/glossaryofplace/index.html'
KAI_KUNG = 'https://www.hiking.gov.hk/console/public/uploads/trail/5db6848b95b4d.pdf#page=5'
SPOT = {'马鞍山':661,'青山':90,'蚺蛇尖':63,'笔架山':73,'紫罗兰山':204}
COORD_SOURCE = {k:f'https://www.geodetic.gov.hk/summarysheet/{v}.pdf' for k,v in SPOT.items()}
COORD_SOURCE['西高山']='https://neihou.app/en/mountains/high-west-492/'
COORD_SOURCE['柏架山']='https://neihou.app/en/mountains/mount-parker-1151/'
PEAKS = [
    # Search seeds are approximate HK80 place names or rounded trig positions.
    # Two place-name seeds for HK Island are rounded from a public gazetteer.
    ("大帽山",830560,830110,957),
    ("凤凰山",810060,812400,934),
    ("大东山",813310,813040,869),
    ("马鞍山",844050,829970,702),
    ("黄岭",839400,839100,639),
    ("飞鹅山",841000,822210,602),
    ("青山",813260,827700,583),
    ("大老山",840480,824390,577),
    ("鸡公岭主峰",827170,836180,585),
    ("大刀屻",830370,834520,566),
    ("太平山",833110,815370,552),
    ("针山",834750,827550,532),
    ("柏架山",840700,814130,532),
    ("狮子山",837340,823650,495),
    ("西高山",832100,814800,493),
    ("蚺蛇尖",856790,832370,468),
    ("笔架山",835450,823400,457),
    ("紫罗兰山",838660,812260,433),
    ("钓鱼翁",847500,817350,344),
]
SEA = [
    ("维港中部",114.167,22.285),
    ("西博寮海峡",114.075,22.205),
    ("东博寮海峡",114.159,22.193),
    ("索罟群岛以西",113.853,22.158),
    ("粮船湾东",114.420,22.355),
    ("大鹏湾",114.390,22.500),
    ("青马大桥桥下",114.074,22.351),
    ("汲水门大桥桥下",114.05550,22.34416),
    ("汀九桥桥下",114.07990,22.36386),
    ("昂船洲大桥桥下",114.11880,22.32553),
]


def highest(z, e, n, step):
    """Find a nearby summit, tie-breaking by distance to the approximate gazetteer location."""
    cx = round((e-800000)/step)
    cy = round((n-800000)/step)
    r = 350//step
    tile = z[cy-r:cy+r+1,cx-r:cx+r+1]
    y, x = np.ogrid[-r:r+1, -r:r+1]
    d2 = x*x + y*y
    valid = d2<=r*r
    best = np.max(tile[valid])
    i,j = np.unravel_index(np.argmin(np.where(valid & (tile == best),d2,r*r+1)),tile.shape)
    return ((cx+j-r)*step+800000,(cy+i-r)*step+800000,float(best),round(np.sqrt(d2[i,j])*step,1))


def run():
    to_ll=Transformer.from_crs(2326,4326,always_xy=True)
    to_xy=Transformer.from_crs(4326,2326,always_xy=True)
    orig=np.load(HERE/"original5.npy",mmap_mode="r")
    with np.load(HERE/"dem.npz",allow_pickle=False) as src:
        assert set(src.files)=={"z","step","x0","y0"}
        x0,y0,step=[int(src[k]) for k in ("x0","y0","step")]
        z=src["z"]
    assert (x0,y0,step)==(-35000,-17000,10)
    assert z.dtype==np.float32 and z.shape==(4801,6376)
    assert orig.shape==(9601,12751) and orig.dtype==np.int16
    assert np.isfinite(z).all()
    assert not np.any(z[[0,-1],:]) and not np.any(z[:,[0,-1]])
    assert np.all(z<=orig[::2,::2])
    assert np.count_nonzero(z!=orig[::2,::2])==10391
    print("range mPD", z.min(), z.max(), "area >1.25m in km²",np.count_nonzero(z>1.25)/10000)
    rows=[]
    errors=[]
    with (HERE/"control.csv").open("w",newline="",encoding="utf-8") as fp:
        out=csv.writer(fp)
        out.writerow(["name","ref_e","ref_n","mPD_ref","e5","n5","z5","offset5_m","e10","n10","z10","offset10_m","lon","lat","z10_error_m"])
        for name,e,n,h in PEAKS:
            a=highest(orig,e,n,5)
            b=highest(z,e,n,10)
            ll=to_ll.transform(*b[:2])
            row=(*[name,e,n,h],*a,*b,*[round(v,7) for v in ll],round(b[2]-h,3))
            print(*row)
            out.writerow(row)
            height_source=KAI_KUNG if name=="鸡公岭主峰" else HEIGHT_LINK
            notes=f"自然山峰，贯穿全片，落成年份不适用。高度为官方约数 mPD，位置取10米网格峰点，高程{b[2]:g} mPD。"
            if name=="鸡公岭主峰":
                notes+="按渔护署主峰，地政署地理资料表另列鸡公岭572米。"
            if name=="柏架山":
                notes+="山顶东北侧局部异常高点按山峰标高限顶，5米原始数据未改。"
            links=' '.join([height_source,DTM_LINK,COORD_SOURCE.get(name,CEDD_LINK)])
            rows.append([f"terrain_{len(rows)+1:02d}",name,"","",h,"B",links,f"{ll[0]:.7f}",f"{ll[1]:.7f}",notes])
            errors.append(abs(b[2]-h))
    print("19 peak checks | MAE, max",np.mean(errors),max(errors))
    assert len(errors)==19 and max(errors)<=5
    with (HERE/"rows.csv").open("w",newline="",encoding="utf-8") as fp:
        out=csv.writer(fp)
        out.writerow("id,name,start,end,height,grade,source,lon,lat,notes".split(","))
        out.writerows(rows)
    with (HERE/"sea.csv").open("w",newline="",encoding="utf-8") as fp:
        out=csv.writer(fp)
        out.writerow(["name","lon","lat","e10","n10","z5","z10","max_100m_square","sea_mPD"])
        for name,lon,lat in SEA:
            e,n=to_xy.transform(lon,lat)
            x=round((e-800000)/10)
            y=round((n-800000)/10)
            row=(name,lon,lat,x*10+800000,y*10+800000,orig[y*2,x*2],z[y,x],z[y-5:y+6,x-5:x+6].max(),1.25)
            print(*row)
            out.writerow(row)
            assert row[-2]==0
    # Check the entire core of the four main harbour channels, not just centre points.
    with (HERE/"bridge_tests.csv").open("w",newline="",encoding="utf-8") as fp:
        out=csv.writer(fp)
        out.writerow(["name","along","start","end","cross_width_m","sample_count","max_5m_before","max_10m_after"])
        for name,lo,hi,u,v,slope,width,flip in [
            ("青马",824750,826270,825700,823565,.301,50,False),
            ("汲水门",823650,823880,824000,822955,.7,50,False),
            ("汀九",824640,825300,825000,826265,-.49,50,True),
            ("昂船洲",830160,830410,830100,820875,-.817,90,False)]:
            a=np.arange(lo,hi+1,10)
            b=v+slope*(a-u)
            x=np.rint((a-800000)/10).astype(int)
            y=np.rint((b-800000)/10).astype(int)+np.arange(-(width//10),width//10+1)[:,None]
            old=(orig.T if flip else orig)[2*y,2*x]
            new=(z.T if flip else z)[y,x]
            out.writerow([name,"N" if flip else "E",lo,hi,width*2,new.size,old.max(),new.max()])
            assert new.max()==0 and old.max()>=55

if __name__=="__main__":
    run()
