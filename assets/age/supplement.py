"""Secondary dates. Match a unique bilingual name to a compact site, never overwrite key-linked dates."""
import json
import sqlite3
import xml.etree.ElementTree as ET
import geopandas as gpd
import numpy as np
import pandas as pd
from fetch import RAW, HERE, download
from build import unpack

RVD="https://data.gov.hk/en-data/dataset/hk-rvd-tsinfo_rvd-names-of-buildings"
BD="https://data.gov.hk/en-data/dataset/hk-bd-opendata-building-information"
AUD="https://www.aud.gov.hk/pdf_e/e51ch08.pdf"
XML={f"bnb-{v}.xml":f"https://www.rvd.gov.hk/datagovhk/bnb-{v}.xml" for v in ("u","nt")}

def clean(v):
    return v.str.normalize("NFKC").str.upper().str.replace(r"[\W_]+","",regex=True)

def get_registry():
    records=[]
    for f in XML:
        for row in ET.parse(RAW/f).getroot():
            # For a multi-level name use only the most specific part.
            for i in (3,2,1):
                en=row.findtext("EnglishBuildingName"+str(i))
                tc=row.findtext("ChineseBuildingName"+str(i))
                if en or tc:
                    if en and tc:
                        records.append([en,tc,row.findtext("YearBuild"),row.findtext("ChineseAddress1")])
                    break
    r=pd.DataFrame(records,columns=["en","tc","rvd","address"])
    r["en"]=clean(r.en)
    r["tc"]=clean(r.tc)
    # Bilingual pair must be unique in both volumes, including undated entries.
    r=r[~r.duplicated(["en","tc"],keep=False)]
    return r[r.en.str.len().ge(5)&r.tc.str.len().ge(2)&r.rvd.str.fullmatch("([0-9]{4}|Pre 1945前)",na=False)]

def manual(b):
    rows=[]
    def add(mask,year,estimated,source,notes):
        selected=b[mask & b.year.isna()]
        assert len(selected)>0,notes
        for row in selected.itertuples():
            rows.append([row.id,row.name,year,estimated,source,notes])
    amo="https://www.amo.gov.hk/en/"
    for csuid,year,url,notes in [
        ("3353216474T20050430",1906,amo+"historic-buildings/monuments/hong-kong-island/monuments_42/index.html","西港城现存北座建成"),
        ("3420215907T20050430",1924,"https://www.aab.gov.hk/filemanager/aab/common/historicbuilding/en/207_Appraisal_En.pdf","毕打行1923至1924年建成"),
        ("3409416156T20050430",1939,"https://www.devb.gov.hk/en/issues_in_focus/conserving_central/central_market/index.html","中环街市现存主体建成"),
        ("3357615912T20050430",1914,amo+"historic-buildings/monuments/hong-kong-island/monuments_98/index.html","甘棠第主体建成，2006年才作为孙中山纪念馆开放"),
        ("3458315777T20050430",1912,amo+"heritage-trails/cw-trails/central/section-a/central-a5/index.html","旧最高法院原建筑建成，2015年改为终审法院"),
        ("3224216127T20050430",1912,amo+"heritage-trails/greater-bay-area-education-trail/theme-b/hku/index.html","香港大学本部大楼原建筑建成，当前轮廓可能含扩建部分"),
        ("3389515586T20050430",1888,amo+"heritage-trails/maritime-silk-road-trail/theme-3/catholic-cathedral-of-the-immaculate-conception/index.html","坚道圣母无原罪主教座堂1881至1888年建成"),
        ("3351716121T20050430",1862,amo+"heritage-trails/cw-trails/sheungwan/section-b/b18/","文武庙建筑群在1847至1862年间建成，单体保守采用最晚年，标估计")]:
        add(b.csuid.eq(csuid),year,year==1862,url,notes)
    add(b.name.eq("金鐘道政府合署"),1987,True,
        "https://www.histsyn.com/2023/01/EYB1987.html https://www.histsyn.com/2023/01/EYB1986.html",
        "高座以1987年香港年报的整项竣工年为准。低座和整体年份有异，标估计")
    add(b.name.eq("香港警察總部")&b.height.gt(180),2004,False,
        "https://www.archsd.gov.hk/en/exhibition/police-headquarters-at-arsenal-street%2C-wan-chai.html",
        "建筑署记录新总部高座竣工年")
    add(b.name.eq("警政大樓西翼"),1996,False,
        "https://www.police.gov.hk/offbeat/782/eng/f01.htm","警队记录第二期西翼竣工年")
    add(b.name.eq("入境事務大樓"),1990,False,
        "https://www.tourism.gov.hk/symphony/english/participating/participating_hk_06.html https://www.immd.gov.hk/publications/a_report_60/eng/158/",
        "旅游事务署记录1990年竣工，入境处同年迁入。审计报告第38号第2章表2列1991")
    add(b.name.eq("稅務大樓"),1991,False,
        "https://www.tourism.gov.hk/symphony/english/participating/participating_hk_07.html https://www.ird.gov.hk/dar/2007-08/eng/chapter12/content.htm",
        "旅游事务署记录1991年竣工，税务局同年迁入。审计报告第38号第2章表2列1992")
    add(b.name.eq("灣仔政府大樓")&b.height.gt(100),1987,False,
        "https://www.aud.gov.hk/pdf_e/e38ch02.pdf#page=14 "+RVD,"审计报告第38号第2章表2与估价署年份相符")
    add(b.name.str.startswith("順利紀律部隊宿舍第"),2001,False,AUD,"审计报告第51号第8章，顺利8座于2001年9月落成")
    add(b.name.str.match("(西九龍|秀茂坪)紀律部隊宿舍第"),2002,False,
        AUD+" https://www.police.gov.hk/offbeat/732/chi/p03.htm","审计报告第51号第8章附录及警声732期，2002年6月落成")
    # These BD records are displaced, belong to another part of the same
    # building, or have the wrong tower/podium class. Check the block explicitly.
    bd=pd.read_csv(RAW/"bd.zip",dtype=str).set_index("NSEARCH1_E")
    for csuid,block,year in [
        ("3445416270T20050430","5241877",2003),("3792520044T20050718","5351626",2006),
        ("3795120032T20050718","5351628",2006),("3277016591T20050430","375248",1983),
        ("3794616181T20050430","5240952",2002),("4056119515T20050430","1022077",1994)]:
        record=bd.loc[block]
        assert record.NSEARCH3_E.startswith(str(year))
        add(b.csuid.eq(csuid),year,True,BD,"依屋宇署地址复核楼座关联，编号 "+block+"，"+record.ADDRESS_C)
    return pd.DataFrame(rows,columns=["id","name","year","estimated","source","notes"])

def main():
    download(XML,"rvd_sources.json")
    b=gpd.read_parquet(HERE/"buildings.parquet")
    c=b.centroid
    b["x"],b["y"]=c.x,c.y
    with sqlite3.connect(f"file:{unpack()}?mode=ro&immutable=1",uri=True) as db:
        n=pd.read_sql("""SELECT BuildingCSUID AS csuid, BuildingNameEN AS en, BuildingNameTC AS tc
            FROM Building WHERE BuildingNameTC IS NOT NULL AND BuildingNameEN IS NOT NULL""",db)
    n["en"],n["tc"]=clean(n.en),clean(n.tc)
    j=b.merge(n,on="csuid").merge(get_registry(),on=["en","tc"])
    # Reject multiple, dispersed sites and signs of later additions.
    g=j.groupby(["en","tc"])
    span=np.hypot(g.x.transform("max")-g.x.transform("min"),g.y.transform("max")-g.y.transform("min"))
    r_year=pd.to_numeric(j.rvd,errors="coerce")
    j["rvd_year"]=r_year
    j["delta"]=(r_year-j.year).abs()
    j=j[(span<=100)&(g.id.transform("size")<=5)].copy()
    checked=j[j.year.notna()&j.rvd_year.notna()]
    dated=j[j.rvd_year.notna()&j.year.isna()&j.groupby(["en","tc"]).delta.transform(
        "max").fillna(0).le(1)&~j.demolition_conflict].copy()
    dated["year"]=dated.rvd_year.astype(int)
    dated["estimated"]=True
    dated["source"]=RVD
    dated["notes"]="估价署中英文名称唯一匹配，楼座关联属估计"
    m=manual(b)
    supplement=pd.concat([m,dated[m.columns]],ignore_index=True).drop_duplicates("id")
    supplement=supplement.sort_values("id")
    assert supplement.id.isin(b.id[b.year.isna()]).all() and supplement.year.between(1800,2026).all()
    supplement.to_csv(HERE/"supplement.csv",index=False)
    pre=j[j.rvd.eq("Pre 1945前")][["id","name","rvd","address","height","year"]]
    pre.to_csv(HERE/"prewar_candidates.csv",index=False)
    review=checked[checked.delta.gt(1)][["id","name","address","height","year","rvd_year"]]
    review.sort_values("height",ascending=False).to_csv(HERE/"rvd_differences.csv",index=False)
    zone=b.x.between(830000,844000)&b.y.between(813000,823000)
    qa={"official_specific_sources_and_manual_bd":len(m),
        "rvd_bilingual_with_both_years":len(checked),"within_one_year":int(checked.delta.le(1).sum()),
        "exact_year":int(checked.delta.eq(0).sum()),"supplement":len(supplement),
        "supplement_estimated":int(supplement.estimated.sum()),
        "supplement_urban":int((zone&b.id.isin(supplement.id)).sum()),
        "supplement_urban_gt100":int((zone&b.height.gt(100)&b.id.isin(supplement.id)).sum()),
        "pre_1945_review":len(pre),"pre_1945_review_with_later_keyed_record":int(pre.year.count())}
    text=json.dumps(qa,indent=2)+"\n"
    (HERE/"supplement_stats.json").write_text(text)
    print(text)

if __name__=="__main__":
    main()
