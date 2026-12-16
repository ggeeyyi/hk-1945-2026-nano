"""Decode and catalogue local Blender renders. No reference images in the gallery."""
from selection import *
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import csv,collections,statistics,hashlib
D=Path('stage1')
chosen=list(select())
rows=[];count=collections.Counter(); frames={}
for p in sorted(D.glob('r0?/*_f*.json')):
    d=json.loads(p.read_text())
    f=d['frame']; k,u,lab=shot(f)
    assert d['shot']==k and d['year']==frame_year(f) and d['u']==u and (d['az'],d['alt'])==solar(f),p
    assert d['engine']=='CYCLES' and d['oidn_gpu'] and d['transform']=='AgX' and d['composite']=='GPU' and 'H100' in d['gpu'][0]
    if k in ('peak','lion','tst'):
        s=d['stats']
        assert s['C_max_start']<=d['year']<s['C_min_end'],p
    for ext in ['.png','.jpg']:
        file=p.with_suffix(ext)
        with Image.open(file) as im:im.verify()
        with Image.open(file) as im:
            im.load()
            assert im.size==(1280,720) and im.mode=='RGB'
            luma=np.array(im.convert('L'))
            assert luma.std()>3 and luma.mean()>4 and luma.max()>30
    if p in chosen:frames[f]=d
    count[p.parent.name]+=1
    rows.append([p.parent.name,f,k,int(d['year']),int(p in chosen),d['samples'],round(d['build_s'],4),round(d['render_s'],4),round(d['total_s'],4),str(p.with_suffix('.png')),hashlib.sha256(p.with_suffix('.png').read_bytes()).hexdigest()])
assert len(chosen)==len(frames)==33 and count['r01']==count['r02']==33
assert len({(tuple(d['eye']),tuple(d['target']),d['lens']) for d in frames.values() if d['shot']=='peak'})==1
for a,b in [(1,5461),(360,5940),(361,5041),(720,5460)]:
    for key in ('eye','target','lens'):assert frames[a][key]==frames[b][key]
with open(D/'stills.csv','w') as fp:
    w=csv.writer(fp);w.writerow('round frame shot year selected samples build_s render_s total_s file sha256'.split());w.writerows(rows)
with open(D/'cameras.csv','w') as fp:
    w=csv.writer(fp);w.writerow('frame shot u year x y z tx ty tz lens_mm sun_az sun_el'.split())
    for f,d in sorted(frames.items()):
        w.writerow([f,d['shot'],d['u'],d['year'],*d['eye'],*d['target'],d['lens'],d['az'],d['alt']])
ft=ImageFont.truetype('data/fonts/NotoSansCJKsc-Regular.otf',16)
def makepanel(name,items):
    page=Image.new('RGB',(1280,len(items)//3*276+12),'#10181d')
    draw=ImageDraw.Draw(page)
    for i,p in enumerate(items):
        d=json.loads(p.read_text());k,u,label=shot(d['frame']);y=int(d['year'])
        x=10+422*(i%3);v=10+276*(i//3)
        with Image.open(p.with_suffix('.jpg')) as im:
            page.paste(im.resize((416,234),Image.Resampling.LANCZOS),(x,v))
        draw.text((x+2,v+239),str(y)+'   '+label,font=ft,fill='#e4ebf0')
        draw.text((x+413,v+239),('' if k=='peak' else ['开头','中间','结尾'][i%3]+'   ')+f"F{d['frame']:04d}",font=ft,fill='#a7bcc6',anchor='ra')
    page.save(D/name,quality=92,optimize=True)
makepanel('peak.jpg',[p for p in chosen if p.name.startswith('peak')])
makepanel('locations.jpg',[p for p in chosen if not p.name.startswith('peak')])
def stats(items):
    return {k:{'min':round(min(a),2),'median':round(statistics.median(a),2),'max':round(max(a),2),'sum':round(sum(a),2)} for k in ('build_s','render_s','total_s') for a in [[d[k] for d in items]]}
meta=dict(valid_png_jpg_pairs=dict(count),selected=stats(frames.values()),peak=stats([d for d in frames.values() if d['shot']=='peak']),frame_middle_error_m={str(i):float(np.linalg.norm(np.array(frames[i]['eye'])-frames[j]['eye'])) for i,j in [(181,5701),(541,5251)]})
(D/'checks/stills.json').write_text(json.dumps(meta,indent=2))
print(meta)
index=['# 阶段一静帧','', '推荐先看 [九个年代](peak.jpg) 和 [八个外景镜头](locations.jpg)。联系表只含本项目渲染，表外说明和帧号不进影片。下表每行的粗体轮次为选定稿。点击轮次查看 1280 × 720 原图，同名 JPG 适合快速检查。','', '[对照与局限](COMPARISONS.md) · [重建和核验](REBUILD.md) · [文件哈希和计时](stills.csv) · [相机](cameras.csv) · [年表](../timeline.csv) · [来源与许可](../CREDITS.md) · [报告](../REPORT.md)','', '历史照片仅在工作区内部对照，表内只链接来源页。不同轮次是整组试拍或局部复测，空缺表示该轮没有改这幅画面。保存了每个年代及外景首帧、中帧的选定场景，末帧可由脚本重建。','', '| 地点和年份 | 帧 | 轮次 | 三维快照 | 实景 |','|---|---:|---|---|---|']
for p in chosen:
    d=json.loads(p.read_text());f=d['frame'];k,u,lab=shot(f);year=int(d['year'])
    links=[]
    for q in sorted(D.glob(f'r0?/{k}_r0?_f{f:04d}.png')):
        tag=q.parent.name
        if p.parent==q.parent:tag='**'+tag+'**'
        links.append(f'[{tag}]({q.relative_to(D)})')
    src=Path('assets/peakref' if k=='peak' else 'shots/'+k)/'refs.csv'
    refs=list(csv.DictReader(src.open(encoding='utf-8-sig')))
    ref=next((r for r in refs if r['year']==str(year)),refs[0])
    if k=='tst':ref=refs[{7261:0,7711:1,8160:2}[f]]
    blend=p.with_suffix('.blend')
    scene=f'[BLEND]({blend.relative_to(D)})' if blend.exists() else '—'
    index.append(f"| {lab or '太平山顶'} {year} | {f} | {' · '.join(links)} | {scene} | [照片]({ref['url']}) |")
(D/'README.md').write_text('\n'.join(index)+'\n')
