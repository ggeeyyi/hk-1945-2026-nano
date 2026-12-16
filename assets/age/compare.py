"""Report OSM/GovHK coverage without changing the independent government table."""
import json
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow as pa
import shapely as sh
from fetch import HERE

pa.set_cpu_count(1)
pa.set_io_thread_count(1)

def urban(a):
    c=a.centroid
    return c.x.between(830000,844000)&c.y.between(813000,823000)

def coverage(a,b):
    return {"records":len(a),"named":int(a.name.ne("").sum()),
            "positive_height":int(a.height.gt(0).sum()),
            "dated":int(a.year.notna().sum()),"over40m":int(a.height.gt(40).sum()),
            "over40m_dated":int((a.height.gt(40)&a.year.notna()).sum()),
            "point_inside_other":int(len(np.unique(b.sindex.query(
                a.representative_point(),predicate="within")[0])))}

def main():
    g=gpd.read_parquet(HERE/"buildings.parquet")
    o=gpd.read_parquet(Path("assets/osm/buildings.parquet"))
    assert g.crs.to_epsg()==o.crs.to_epsg()==2326
    o["year"]=pd.to_numeric(o.start_date.str.extract(
        r"^(\d{4})(?:-(?:0[1-9]|1[0-2])(?:-(?:0[1-9]|[12][0-9]|3[01]))?)?$",expand=False))
    o.loc[~o.year.between(1800,2026),"year"]=np.nan
    uc=urban(o)
    ug=urban(g)
    # Actual intersections per OSM polygon. Avoid adding overlaps across
    # different heights. Max of individual fractions is a conservative measure.
    i,j=g.sindex.query(o.geometry,predicate="intersects")
    io=sh.area(sh.intersection(o.geometry.to_numpy()[i],g.geometry.to_numpy()[j]))
    ofrac=io/o.area.to_numpy()[i]
    gfrac=io/g.area.to_numpy()[j]
    eligible=~o.building.isin(["construction","roof","ruins","demolished","no"])
    o["max_cover"]=0.
    maximum=np.zeros(len(o))
    np.maximum.at(maximum,i,ofrac)
    o["max_cover"]=maximum
    o["near"]=False
    o.loc[g.sindex.query(o.geometry,predicate="dwithin",distance=1.5)[0],"near"]=True
    reciprocal=(ofrac>=.7)&(gfrac>=.7)
    pairs=pd.DataFrame({"oi":i[reciprocal],"gi":j[reciprocal]})
    pairs=pairs[~pairs.oi.duplicated(False)&~pairs.gi.duplicated(False)]
    pairs["oy"]=o.year.to_numpy()[pairs.oi]
    pairs["gy"]=g.year.to_numpy()[pairs.gi]
    pairs["urban"]=uc.to_numpy()[pairs.oi]
    pairs["ok"]=eligible.to_numpy()[pairs.oi]
    pairs["hdiff"]=np.abs(o.height.to_numpy()[pairs.oi]-g.height.to_numpy()[pairs.gi])
    def check(region_o,region_g,paired):
        x=region_o[eligible.loc[region_o.index]]
        narrow=paired[paired.ok]
        both=narrow.dropna(subset=["oy","gy"])
        dh=narrow.hdiff.dropna()
        return {"government":coverage(region_g,o),"osm":coverage(region_o,g),
                "osm_after_exclusions":len(x),
                "osm_50pct_or_more_inside_one_gov":int((x.max_cover>=.5).sum()),
                "osm_no_positive_area_overlap":int((x.max_cover==0).sum()),
                "osm_clear_by_1p5m":int((~x.near).sum()),
                "reciprocal70_unique":len(narrow),
                "yrs_comparable":len(both),"yrs_same":int((both.oy==both.gy).sum()),
                "yrs_within_one":int(((both.oy-both.gy).abs()<=1).sum()),
                "year_supplement_candidates":int((narrow.oy.notna()&narrow.gy.isna()).sum()),
                "heights_comparable":len(dh),"height_abs_difference_median_m":round(float(dh.median()),2),
                "height_abs_difference_90pct_m":round(float(dh.quantile(.9)),2)}
    qa={"all":check(o,g,pairs),"urban_box":check(o[uc],g[ug],pairs[pairs.urban])}
    text=json.dumps(qa,ensure_ascii=False,indent=2,default=int)+"\n"
    (HERE/"comparison.json").write_text(text)
    print(text)

if __name__=="__main__":
    main()
