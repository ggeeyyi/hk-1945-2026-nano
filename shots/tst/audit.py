"""Independently match projected TST geometry calls against rows.csv for 1945..2026."""
from pathlib import Path
from types import SimpleNamespace
from model import build_harbour
import csv
root=Path(__file__).resolve().parent
timeline={r['id']:r for r in csv.DictReader((root/'rows.csv').open(encoding='utf8'))}

class Report:
    night=False
    sea=1.25
    round=3
    shot='peak'
    def __init__(self,year):
        self.year=year
        self.names=set()
        self.frame=1081+(year-1945)*3600/81
    def visible(self,start,end=None):return self.year>=start and (end is None or self.year<end)
    def record(self,name,*args,**kw):
        self.names.add(name)
    box=mesh=cyl=line=sphere=poly=record

def number(v):
    return int(v.strip().replace('估计','')) if v else 9999

previous=set()
for y in range(1945,2027):
    ctx=Report(y)
    build_harbour(ctx)
    expected={k for k,r in timeline.items() if k!='tst_deck' and number(r['start'])<=y<number(r['end'])}
    assert ctx.names==expected,(y,ctx.names-expected,expected-ctx.names)
    if previous!=ctx.names:print(y,sorted(ctx.names))
    previous=ctx.names
print("PASS all 82 years. Elevated deck is near-detail only, covered by check.py.")
