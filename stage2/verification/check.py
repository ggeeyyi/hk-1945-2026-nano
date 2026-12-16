"""Independent schedule and source checks. No rendering or original QA imports."""
import ast,csv,hashlib,json,sys,re,itertools
from collections import Counter
from pathlib import Path
import numpy as np
import xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from tools.film import timing

def getrows(path):
    with open(path,encoding="utf-8-sig") as f:return list(csv.DictReader(f))
def write(path,header,rows):
    with (HERE/path).open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(header.split())
        w.writerows(rows)
def year(s,default):
    if not s:return default
    return int(re.search(r"\d{4}",s)[0])

def get_observations(t):
    obs=json.loads((HERE/"survey.json").read_text())
    previous=getrows(HERE/"earlier.csv")
    added=getrows(HERE/"observed.csv")
    records=[]
    for o in previous+added:
        k=o["id"]
        x=t[k]
        src=o["other_sources"].split()
        y=o['year_key']
        details=[]
        if y=="B" or '入伙纸' in x['notes'] or k in ('east_lip1','east_lip2','east_pp2'):
            op=obs['bd'][k]
            if op:
                d,date,num,addr=op[0]
                if y=='B':
                    assert date and (d<25 or num in x['notes']), (k,op[0])
                    y=date[:4]
                details.append(f"BD {num} {date} Δxy {d:g}m")
                src.append("https://data.gov.hk/en-data/dataset/hk-bd-opendata-building-information")
        if k in ('east_lip1','east_lip2','east_pp2','central_gpo','east_pp3','east_jw'):
            src.append("https://data.gov.hk/en-data/dataset/hk-rvd-tsinfo_rvd-names-of-buildings")
        h=o['height_key']
        if h.startswith("L"):
            nums=[int(i) for i in h[1:].split("+")]
            records_by_id={z[4]:z for z in obs['landsd'][k]}
            ztop=records_by_id[nums[0]]
            zbot=records_by_id[nums[-1]]
            h=round(ztop[9]-zbot[8],2)
            details.append(f"OBJECTID {nums[0]} 顶 {ztop[9]} 减 {nums[-1]} 底 {zbot[8]}")
            src.append("https://data.gov.hk/en-data/dataset/hk-landsd-openmap-landsd-building")
        elif h.startswith('O'):
            src.append("https://www.openstreetmap.org/way/"+h[1:])
            h=float(obs['osm'][h[1:]]['height'])
        if h!="": h=float(h)
        a,b=int(y),float(x['height'])
        dy=int(x['start'])-a
        dh=round(b-h,4) if h!="" else ""
        if dh=="":status="height_unknown"
        elif dy!=0:status="year_basis"
        elif dh==0:status="match"
        elif abs(dh)<=0.5:status="rounding_or_datum"
        else:status="disagree"
        records.append([k,x["name"],int(x["start"]),a,dy,b,h,dh,status,1 if o in previous else 2,
                        ' '.join(src),'。'.join(details+[o['review']])])
    assert len({r[0] for r in records})==len(records)==len(t)
    write("review.csv","id name start reference_year delta_year height reference_height delta_m status source_phase source notes",records)
    pair_categories=Counter()
    exception=[]
    for x,y in itertools.combinations(records,2):
        if x[6]=="" or y[6]=="":
            pair_categories["unknown"]+=1;continue
        u,v=round(x[5]-y[5],3),round(x[6]-y[6],3)
        state="flip" if u*v<0 else "changed_tie" if (u==0)!=(v==0) else "tie" if u==0 else "agree"
        pair_categories[state]+=1
        if state in ("flip","changed_tie"):exception.append([x[0],y[0],u,v,state])
    write("rank_differences.csv","first second timeline_delta_m reference_delta_m category",exception)
    # Re-use only the previously captured geometry extrema as a secondary input.
    # Detect ties at one centimetre, below the displayed 0.1 m precision.
    actual=json.loads((ROOT/"stage1/checks/rank-all.json").read_text())["actual_m"]
    pairs=Counter()
    changed=[]
    for x,y in itertools.combinations(records,2):
        u=round(actual[x[0]]-actual[y[0]],2)
        v=round(x[5]-y[5],2)
        state="flip" if u*v<0 else "changed_tie" if (u==0)!=(v==0) else "tie" if u==0 else "agree"
        pairs[state]+=1
        if state in ("flip","changed_tie"): changed.append([x[0],y[0],u,v,state])
    write("mesh_differences.csv","first second logged_delta_m timeline_delta_m category",changed)
    rvd=[]
    for r in ET.parse('data/age/bnb-u.xml').getroot():
        if r.findtext("EnglishBuildingName1") in ("Pacific Place","Three Pacific Place","General Post Office","Lippo Centre"):
            rvd.append([r.findtext(key) for key in ("EnglishBuildingName1","EnglishBuildingName2","YearBuild")])
    write("rvd.csv","name subbuilding year",rvd)
    return {"observations":len(records),"new":len(added),"status":dict(Counter(r[8] for r in records)),
            "year_equal":sum(r[4]==0 for r in records),"rank_pairs":dict(pair_categories),
            "mesh_height_pairs":dict(pairs),"mesh_peak_discrepancy_m":max(abs(actual[r[0]]-r[5]) for r in records)}

def check_timeline(rows):
    ids=Counter(x["id"] for x in rows)
    a=[x for x in rows if x['grade']=='A']
    b=[x for x in rows if x['grade']=='B']
    c=[x for x in rows if x['grade']=='C']
    raw=Path("timeline.csv").read_bytes()
    summary={"timeline_sha256":hashlib.sha256(raw).hexdigest(),"counts":dict(Counter(x['grade'] for x in rows)),
             "id_duplicates":sum(n-1 for n in ids.values()),"missing_source":sum(not x["source"] for x in rows),
             "missing_A_year":sum(not x["start"] for x in a),"missing_A_height":sum(not x["height"] for x in a),
             "B_estimated_start":sum("估计" in x['start'] for x in b),
             "C_estimate_any":sum("估计" in (x["start"]+x["end"]+x["notes"]) for x in c),
             "C_dates_conflict":sum("日期冲突" in x["notes"] for x in c)}
    starts=np.array([year(x["start"],-1) for x in rows])
    ends=np.array([year(x["end"],9999) for x in rows])
    summary['inverted_lifetimes']=int(np.sum(starts>=ends))
    obs=get_observations({x["id"]:x for x in a})
    summary.update(obs)
    return summary

def check_frames(rows):
    # The reference clock is in integer 1/400ths of a year. No floating
    # calendar, accumulation or round-to-nearest is used to establish onset.
    F=np.arange(1,8161)
    Y=1945*400+np.clip((F-1081)*9,0,81*400)
    Yf=np.array([timing.frame_year(int(i)) for i in F])
    cuts=[(1,360,'saikung'),(361,720,'lion'),(721,5040,'peak'),(5041,5460,'lion'),
          (5461,5940,'saikung'),(5941,6420,'ngong'),(6421,6840,'tsing'),(6841,7260,'taio'),(7261,8160,'tst')]
    bad_cut=0
    for f,g,shot in cuts:
        for j in range(f,g+1):
            key,u,_=timing.shot(j)
            bad_cut+=key!=shot or abs(u*(g-f)-(j-f))>1e-8
    Yq=(1945*1600+np.clip((F[:,None]*4-4324+np.array([-1,1]))*9,0,81*1600))/1600
    sub=np.array([[timing.frame_year(int(f)+d) for d in (-.25,.25)] for f in F])
    yr=[]
    for y in range(1945,2027):
        hits=F[Y//400==y]
        yr.append([y,int(hits[0]),int(hits[-1]),len(hits),round(len(hits)/60,5)])
    write("calendar.csv","year first_frame last_frame frames seconds",yr)
    # Execute just the pure scheduling function, with no import of Blender or a QA script.
    code=ast.parse((ROOT/"stage2/urban/film.py").read_text())
    func=next(n for n in code.body if isinstance(n,ast.FunctionDef) and n.name=='schedule')
    ns=dict(np=np)
    exec(compile(ast.Module(body=[func],type_ignores=[]),"urban schedule","exec"),ns)
    with np.load(ROOT/"assets/city/data.npz",allow_pickle=False) as d:
        city={k:d[k] for k in ("kind","ix","start","end","land","estimated","x","y","h")}
    times=ns["schedule"](city)
    lo=np.searchsorted(Y,city["start"]*400)+1
    hi=np.searchsorted(Y,city["end"]*400)+1
    badup=(times[:,0]<lo)&(city["start"]>1945)
    baddn=(times[:,3]>=hi)&(city["end"]<=2026)
    # Independent multiset reconciliation avoids assuming the order of CSV records.
    citydates=Counter(zip(city["start"].tolist(),city["end"].tolist()))
    from_csv=Counter((year(x["start"],-1),year(x["end"],9999)) for x in rows if x["grade"]=="C")
    main=[r for r in rows if r['id'].startswith('age_')]
    discrepancies=[]
    for j,r in enumerate(main):
        if (year(r["start"],-1)!=city["start"][j] or year(r["end"],9999)!=city['end'][j]
            or abs(float(r['height'])-float(city['h'][j]))>.051): discrepancies.append(r['id'])
    shorter=(times[:,1]-times[:,0]<45)&(city['start']>1945)
    # Extract phase 2 A timing, evaluate all frames against an independent clock.
    ast2=ast.parse((ROOT/"stage2/landmarks/film.py").read_text())
    ns2=dict(peakframe=timing.peakframe)
    funcs=[n for n in ast2.body if isinstance(n,ast.FunctionDef) and n.name in ('dates','fraction')]
    exec(compile(ast.Module(body=funcs,type_ignores=[]),"landmark timing","exec"),ns2)
    parts={r['id']:r for k in ('central','east','kowloon') for r in getrows(ROOT/'assets'/k/'rows.csv')}
    windows=[]
    for row in rows:
        if row["grade"]!="A" or row["id"] not in parts:continue
        k=row['id']
        a,b=ns2['dates'](parts[k])
        ref=(Y>=400*int(row['start']))&(Y<400*year(row['end'],9999))
        amt=np.array([ns2["fraction"](f,a,b) for f in range(1,8161)])
        on=F[amt>0]
        windows.append([k,int(a),int(b),on[0],on[-1],round(amt.max(),5),np.sum((amt>0)&~ref),
                        np.sum((amt>0)&(amt<1)),int(a!=int(row['start']) or b!=year(row['end'],9999))])
    count_major=len(windows)
    def gain_module(path):
        scene=ast.parse((ROOT/path).read_text())
        pure=[n for n in scene.body if isinstance(n,ast.FunctionDef) and n.name in ('gain','yearframe','ease')]
        local={}
        exec(compile(ast.Module(body=pure,type_ignores=[]),path,'exec'),local)
        return scene,local['gain']
    kt,runway=gain_module("stage2/fleet/film.py")
    tst,rail=gain_module("stage2/tst/distant.py")
    all_a={r['id']:r for r in rows if r['grade']=='A'}
    def append(k,a,b,amt):
        r=all_a[k]
        expected_start=int(r['start'])
        expected_end=year(r['end'],9999)
        ref=(Y>=400*expected_start)&(Y<400*expected_end)
        on=F[amt>0]
        windows.append([k,int(a),int(b),on[0],on[-1],round(amt.max(),5),np.sum((amt>0)&~ref),
                        np.sum((amt>0)&(amt<1)),int(a!=expected_start or min(b,2027)!=min(expected_end,2027))])
    special={'Cruise terminal':'kaitak_cruise','AIRSIDE':'kaitak_airside','Sports Park':'kaitak_stadium'}
    for node in ast.walk(kt):
        if isinstance(node,ast.Call) and getattr(node.func,'id','')=='place' and len(node.args)>3:
            tag=getattr(node.args[2],'value',None)
            if tag not in special:continue
            a=ast.literal_eval(node.args[3]);b=2040
            n=next((ast.literal_eval(kw.value) for kw in node.keywords if kw.arg=='frames'),56)
            append(special[tag],a,b,np.array([runway(f,a,b,n) for f in F]))
    for tup in ast.walk(tst):
        if isinstance(tup,ast.Tuple) and tup.elts and getattr(tup.elts[0],'value',None) in ('tst_clock','tst_station'):
            k,a,b=(ast.literal_eval(t) for t in tup.elts[:3])
            append(k,a,b,np.array([rail(y,a,b) for y in Yf]))
    static=sorted(set(all_a)-{w[0] for w in windows})
    invalid_static=[k for k in static if not (int(all_a[k]['start'])<=2026<year(all_a[k]['end'],9999))]
    write('lifetimes.csv','id start end first_positive last_positive max_scale outside fade_frames dates_mismatch',windows)
    # Exact July 6 cut (186 elapsed days in a 365 day year).
    exact_cut=F[(Y-1998*400)*365>=186*400][0]
    kt_source=ast.parse((ROOT/'assets/kaitak/model.py').read_text())
    close=next(node.value for node in kt_source.body if isinstance(node,ast.Assign) and getattr(node.targets[0],'id','')=='CLOSE')
    closure=eval(compile(ast.Expression(close),'kt.CLOSE','eval'),{'__builtins__':{}})
    first_off=F[np.array([runway(f,1974,closure,30) for f in F])==0]
    outside=Counter(r["id"].split("_")[0] for r in rows if r["grade"]=="C" and not r["id"].startswith("age_"))
    return {"integer_frames":len(F),"frame_year_error":float(np.max(abs(Y/400-Yf))),
            "year_label_errors":int(np.count_nonzero(Y//400!=np.floor(Yf))),
            "shutter_endpoints_checked":sub.size,"shutter_year_error":float(np.max(abs(Yq-sub))),
            "shot_or_u_errors":bad_cut,"shortest_ten_year_s":min(yr[j+10][1]-yr[j][1] for j in range(72))/60,
            "C_urban_rows":len(times),"C_urban_estimated":int(city["estimated"].sum()),
            "A_lifetime_rows":len(windows),"A_major_blocks":count_major,"A_remaining_static":static,
            "A_invalid_static":invalid_static,"A_bad_years":int(sum(w[-1] for w in windows)),
            "closing_frame_target":int(exact_cut),"closing_frame_curve":int(first_off[first_off>3100][0]),
            "A_outside_frames":int(sum(w[-3] for w in windows)),"A_undersized":int(sum(w[5]<1 for w in windows)),
            "C_other_modules":dict(outside),"C_rowwise_date_height_errors":len(discrepancies),
            "C_timeline_not_in_urban_by_date":sum((from_csv-citydates).values()),
            "C_urban_not_in_timeline_by_date":sum((citydates-from_csv).values()),
            "C_rise_early":int(badup.sum()),"C_fall_late":int(baddn.sum()),
            "C_start_before_land_year":int((city['start']<city['land']).sum()),
            "C_start_after_1945_before_land":int(((city['start']>1945)&(city['start']<city['land'])).sum()),
            "C_shorter_than_45_frame_rise":int(shorter.sum()),"C_short_rise_min":int((times[:,1]-times[:,0])[shorter].min()),
            "C_short_lifetimes_yr":dict(Counter((city['end']-city['start'])[shorter].tolist()))}

if __name__=="__main__":
    t=getrows("timeline.csv")
    s=check_timeline(t)
    s.update(check_frames(t))
    print(json.dumps(s,ensure_ascii=False,indent=2))
    (HERE/"result.json").write_text(json.dumps(s,ensure_ascii=False,indent=2)+"\n")
