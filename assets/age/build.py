"""Rebuild EPSG:2326 footprints using LandsD Building and Buildings Department data."""
from pathlib import Path
import json
import sqlite3
import zipfile
import shutil

import geopandas as gpd
import pandas as pd
import numpy as np
import shapely as sh
import pyarrow as pa
from fetch import RAW, HERE, download

pa.set_cpu_count(1)
pa.set_io_thread_count(1)

# Tall, small-footprint Tower records within bridge corridors, checked by location.
# These are retained in the inventory and flagged so urban extrusions can omit them.
BRIDGE = {
    "3065020425T20061114":"Stonecutters", "2986521074T20061114":"Stonecutters",
    "2634223737T20050430":"Tsing Ma", "2633023775T20050430":"Tsing Ma",
    "2502223342T20050430":"Tsing Ma", "2501123381T20050430":"Tsing Ma",
    "2627024985T20060208":"Ting Kau", "2607225387T20060829":"Ting Kau",
    "2648024558T20060208":"Ting Kau",
    "2360322649T20050430":"Kap Shui Mun", "2357922684T20050430":"Kap Shui Mun",
    "2393122931T20050430":"Kap Shui Mun","2395622896T20050430":"Kap Shui Mun",
}

def unpack():
    with zipfile.ZipFile(RAW / "building.zip") as z:
        member, = [x for x in z.infolist() if x.filename.endswith(".gpkg")]
        dest = RAW / Path(member.filename).name
        if not dest.exists() or dest.stat().st_size != member.file_size:
            temp = dest.with_suffix(".partial")
            with z.open(member) as source, temp.open("wb") as target:
                shutil.copyfileobj(source,target,length=1024**2)
            temp.replace(dest)
        return dest

def read_footprints(path,db,qa):
    qa["raw_count_by_kind"] = dict(db.execute(
        "SELECT BuildingBlockType, COUNT(*) FROM Building GROUP BY BuildingBlockType"))
    columns = {"BuildingCSUID":"csuid", "BuildingBlockType":"kind",
               "BuildingNameTC":"name_tc", "BuildingNameEN":"name_en",
               "BaseHeight":"body_base_mpd", "TopHeight":"top_mpd", "Storeys":"storeys"}
    b = gpd.read_file(path,layer="Building",columns=list(columns),
        where="Status = 'Active' AND BuildingBlockType IN ('Tower','Podium')",
        use_arrow=True).rename(columns=columns)
    assert b.crs.to_epsg()==2326 and b.csuid.is_unique and not b.geometry.isna().any()
    qa["active_polygons_before_split"] = len(b)
    invalid = ~b.geometry.is_valid
    qa["repaired"] = b.loc[invalid,"csuid"].tolist()
    b.loc[invalid,"geometry"] = b.geometry[invalid].make_valid()
    assert b.geom_type.isin(["Polygon","MultiPolygon"]).all()
    b=b.explode(ignore_index=True)
    qa["discarded_sub_dm2_parts"] = int((b.area < .01).sum())
    b=b[b.area>=.01].reset_index(drop=True)
    b["id"]="age_"+b.csuid
    parts=b.groupby("csuid").cumcount()
    b.loc[parts>0,"id"]+="."+parts[parts>0].astype(str)
    b["bridge"]=b.csuid.map(BRIDGE).fillna("")
    names=pd.read_sql("""SELECT BuildingCSUID AS csuid, BuildingNameTC AS tc,
        BuildingNameEN AS en FROM BuildingName WHERE NameStatus='Default'
        ORDER BY CASE WHEN DataProviderID='LandsD' THEN 0 ELSE 1 END, BuildingNameID""",db)
    names=names.groupby("csuid").first()
    b["name"]=(b.name_tc.fillna(b.name_en).fillna(b.csuid.map(names.tc))
                .fillna(b.csuid.map(names.en)).str.normalize("NFKC").str.strip())
    b["storeys"]=b.storeys.astype(float)
    return b

def stack_podium(b,qa):
    b["base_mpd"]=b.body_base_mpd
    b["podium_id"]=""
    t=b.loc[b.kind=="Tower"]
    p=b.loc[b.kind=="Podium"]
    i,j=p.sindex.query(t.geometry,predicate="intersects")
    tower=t.geometry.to_numpy()[i]
    podium=p.geometry.to_numpy()[j]
    frac=sh.area(sh.intersection(tower,podium))/sh.area(tower)
    # Never attribute a taller neighbouring podium or an incidental edge crossing.
    # Require support of at least half of the tower, top below the tower's roof
    # and a base lower than or equal to the recorded tower base (0.5 m tolerance).
    use=((frac>=.5) & (t.top_mpd.to_numpy()[i]>p.top_mpd.to_numpy()[j]) &
         (t.body_base_mpd.to_numpy()[i]+.5>=p.body_base_mpd.to_numpy()[j]))
    matches=pd.DataFrame({"ti":t.index.to_numpy()[i[use]],"pi":p.index.to_numpy()[j[use]],
                          "fraction":frac[use]})
    matches=matches.sort_values(["ti","fraction","pi"],ascending=[True,False,True])
    qa["multiple_podium_candidates"]=int(matches.ti.duplicated().sum())
    matches=matches.drop_duplicates("ti")
    ti,pi=matches.ti.to_numpy(),matches.pi.to_numpy()
    b.loc[ti,"podium_id"]=b.id.to_numpy()[pi]
    b.loc[ti,"base_mpd"]=b.body_base_mpd.to_numpy()[pi]
    qa["podium_links"]=len(matches)
    qa["tower_z_referenced_to_lower_podium_base"]=int((b.base_mpd<b.body_base_mpd).sum())
    qa["raw_missing_height"]=int((b.top_mpd-b.body_base_mpd).isna().sum())
    b["height"]=(b.top_mpd-b.base_mpd).round(3)
    dubious=((b.top_mpd-b.body_base_mpd<1)|(b.height<1)|(b.height>500))
    qa["suspect_heights_masked"]=b.loc[dubious,"csuid"].tolist()
    b.loc[dubious,"height"]=np.nan

def dates(b,db,qa):
    bd=pd.read_csv(RAW/"bd.zip",dtype=str,usecols=[
        "ADDRESS_C","ADDRESS_E","NSEARCH1_E","NSEARCH2_E","NSEARCH3_E",
        "NSEARCH4_E","LONGITUDE","LATITUDE"])
    bd["block"]=pd.to_numeric(bd.NSEARCH1_E,errors="raise")
    bd["bd_year"]=pd.to_datetime(bd.NSEARCH3_E,format="%Y-%m-%d",errors="coerce").dt.year
    bd["addr"]=bd.ADDRESS_C.fillna(bd.ADDRESS_E)
    assert bd.block.is_unique and (bd.bd_year.notna()==bd.NSEARCH3_E.notna()).all()
    qa["bd_rows"]=len(bd)
    qa["bd_dates"]=int(bd.bd_year.count())
    # OPDate in OP is distinct from the misleading WorksHistory 'OP Date'.
    rel=pd.read_sql("""SELECT r.BuildingCSUID AS csuid, r.BuildingStructureID AS block,
        s.OPNo AS permit, substr(o.OPDate,1,4) AS op_year
        FROM BuildingRelateOPStructure r LEFT JOIN OPStructure s USING(BuildingStructureID)
        LEFT JOIN OP o USING(OPNo)""",db)
    rel["op_year"]=pd.to_numeric(rel.op_year)
    m=rel.merge(bd,on="block",how="left",validate="m:1")
    qa["bd_unique_blocks_linked"]=int(m.loc[m.NSEARCH1_E.notna(),"block"].nunique())
    qa["bd_linked_csuid"]=int(m.loc[m.NSEARCH1_E.notna(),"csuid"].nunique())
    m["bd_link"]=m.bd_year.notna() & (m.NSEARCH2_E.str.strip()==m.permit.str.strip())
    m["yr"]=m.bd_year.where(m.bd_link,m.op_year)
    m["src"]=np.where(m.bd_link,"BD_block_OP","LandsD_OP")
    m["rank"]=np.where(m.bd_link,1,2)
    hist=pd.read_sql("SELECT BuildingCSUID AS csuid, DataProviderID AS provider, "
                     "WorksType AS kind, WorksDate AS dt FROM BuildingWorksHistory",db)
    # Prefer declared completion. Keep all dates for review when certificates disagree.
    w=hist[hist.kind=="Completion Date"].copy()
    w["yr"]=pd.to_numeric(w.dt.str[-4:],errors="raise")
    w["src"]=w.provider+"_completion"
    w["rank"]=0
    e=pd.concat([w[["csuid","yr","src","rank"]],m[["csuid","yr","src","rank"]]])
    e=e.dropna(subset=["yr"]).drop_duplicates()
    assert e.yr.between(1800,2026).all()
    chosen=e.sort_values(["rank","yr","src"],ascending=[True,False,True]).drop_duplicates("csuid").set_index("csuid")
    year_ranges=e.groupby("csuid").yr.agg(["min","max"])
    conflicts=year_ranges[year_ranges["min"]!=year_ranges["max"]]
    e[e.csuid.isin(conflicts.index)].sort_values(["csuid","rank","yr"]).to_csv(
        HERE/"year_conflicts.csv",index=False)
    b["year"]=b.csuid.map(chosen.yr).astype(float)
    b["year_source"]=b.csuid.map(chosen.src).fillna("")
    b["year_conflict"]=b.csuid.isin(conflicts.index)
    b["demolition_conflict"]=b.csuid.isin(hist.loc[hist.kind=="Demolition Completion Date","csuid"])
    qa["history_op_date_ignored"]=hist.loc[hist.kind=="OP Date","dt"].str[-4:].value_counts().to_dict()
    qa["year_exact_key"]=int(b.year.count())
    # Use BD points only where no ID link exists, no date is available, exactly
    # one footprint of the same type contains the point, and all years agree.
    addr=m.loc[m.NSEARCH1_E.notna()].sort_values("block").groupby("csuid").addr.first()
    b["name"]=b.name.fillna(b.csuid.map(addr))
    b["bd_block"]=b.csuid.map(m.loc[m.NSEARCH1_E.notna()].groupby("csuid").NSEARCH1_E.min()).fillna("")
    free=bd[~bd.block.isin(rel.block)&bd.bd_year.notna()].copy()
    pts=gpd.GeoDataFrame(free,geometry=gpd.points_from_xy(free.LONGITUDE,free.LATITUDE,crs=4326)).to_crs(2326)
    a,j=b.sindex.query(pts.geometry,predicate="within")
    match=pts.iloc[a].drop(columns="geometry").assign(idx=j)
    match=match[match.NSEARCH4_E==b.kind.to_numpy()[j]]
    match=match[~match.block.duplicated(keep=False)]
    match=match[match.groupby("idx").bd_year.transform("nunique")==1]
    match=match.sort_values("block").drop_duplicates("idx").set_index("idx")
    inp=match.loc[match.index.intersection(b.index[b.year.isna()])]
    b.loc[inp.index,"year"]=inp.bd_year
    b.loc[inp.index,"year_source"]="BD_point"
    b.loc[inp.index,"bd_block"]=inp.NSEARCH1_E
    b.loc[inp.index,"name"]=b.name.loc[inp.index].fillna(inp.addr)
    b["year_estimated"]=b.year_source.eq("BD_point")
    b["name"]=b.name.fillna("").str.strip()
    qa["year_spatial"]=len(inp)
    qa["year_conflicts"]=int(b.year_conflict.sum())
    qa["demolition_conflicts"]=int(b.demolition_conflict.sum())
    qa["year_by_source"]=b.year_source.replace("","Unknown").value_counts().to_dict()

def stats(b):
    def subset(a):
        return {"records":len(a),"year":int(a.year.count()),"no_year":int(a.year.isna().sum()),
                "height":int(a.height.count()),"no_height":int(a.height.isna().sum()),
                "both":int((a.year.notna()&a.height.notna()).sum()),"name":int(a.name.ne("").sum()),
                "bridges":int(a.bridge.ne("").sum()),"over_40m":int(a.height.gt(40).sum()),
                "over_40m_dated":int((a.height.gt(40)&a.year.notna()).sum())}
    x,y=b.centroid.x,b.centroid.y
    urban=b[x.between(830000,844000)&y.between(813000,823000)]
    return {"all":subset(b),"towers":subset(b[b.kind=="Tower"]),
            "podiums":subset(b[b.kind=="Podium"]),"urban_box":subset(urban)}

def main():
    download()
    path=unpack()
    qa={"source_file":path.name}
    with sqlite3.connect(f"file:{path}?mode=ro&immutable=1",uri=True) as db:
        b=read_footprints(path,db,qa)
        stack_podium(b,qa)
        dates(b,db,qa)
    cols=["id","name","height","year","geometry","kind","base_mpd","body_base_mpd",
          "top_mpd","podium_id","year_source","year_estimated","year_conflict",
          "demolition_conflict","csuid","bd_block","storeys","bridge"]
    b=b[cols].sort_values("id").reset_index(drop=True)
    assert b.id.is_unique and b.geometry.is_valid.all() and (b.geom_type=="Polygon").all()
    assert b.height.dropna().between(1,500).all() and b.year.dropna().between(1800,2026).all()
    assert b.loc[b.podium_id.ne(""),"podium_id"].isin(b.id).all()
    assert np.allclose(b.height.dropna(),(b.top_mpd-b.base_mpd)[b.height.notna()])
    qa.update(stats(b))
    qa["extent_epsg_2326"]=b.total_bounds.tolist()
    out=HERE/"buildings.parquet"
    tmp=HERE/"buildings.partial.parquet"
    b.to_parquet(tmp,compression="zstd",index=False)
    chk=gpd.read_parquet(tmp)
    assert chk.crs.to_epsg()==2326 and chk.equals(b)
    tmp.replace(out)
    samp=b.loc[b.height.gt(180)|b.bridge.ne("")|b.demolition_conflict|b.height.isna()].copy()
    ll=samp.centroid.to_crs(4326)
    samp.assign(lon=ll.x,lat=ll.y).drop(columns="geometry").sort_values(
        "height",ascending=False).to_csv(HERE/"review.csv",index=False)
    text=json.dumps(qa,ensure_ascii=False,indent=2,default=int)+"\n"
    (HERE/"quality.json").write_text(text)
    print(text)

if __name__=="__main__":
    main()
