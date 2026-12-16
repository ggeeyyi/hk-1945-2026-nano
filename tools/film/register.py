from pathlib import Path
from csv import DictReader,DictWriter
p=Path('assets/east/rows.csv')
rows=list(DictReader(p.open()))
with p.with_suffix('.tmp').open('w',newline='') as o:
    w=DictWriter(o,fieldnames=rows[0].keys());w.writeheader()
    for r in rows:
        extra=[]
        if r['id']=='east_pp2':
            extra=['https://www.swireproperties.com/-/media/images/swireproperties/sustainable-development/sustainabilityreports/sd-strategy-highlights-in-pdf/annual-report/ar2011.ashx#page=153','https://data.gov.hk/en-data/dataset/hk-rvd-tsinfo_rvd-names-of-buildings']
            r['notes']='办公楼依据太古地产年报和招股文件取 1990。差估署电子地名录有办公室 1988、同塔酒店 1990，H37/91 入伙纸、业主酒店竣工资料和高楼中心记 1991。整塔只长一次。地政总署 OBJECTID 264916,235469,235668。'
        if r['id'].startswith('east_lip'):
            extra=['https://www.skyscrapercenter.com/hong-kong/lippo-tower/2114/', 'https://www.mplus.org.hk/en/collection/archives/drawings-and-document-bond-centre-now-lippo-centre-19841988-queensway-admiralty-hong-kong-ca8-7/']
        r['source']=' '.join(dict.fromkeys(r['source'].split()+extra))
        w.writerow(r)
p.with_suffix('.tmp').replace(p)
