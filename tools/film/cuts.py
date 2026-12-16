"""Show non-overlapping stage two job ranges. Does not submit jobs."""
from timing import SHOTS
import argparse
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--only',choices=('peak','saikung','tst','preview'),default='preview')
a=p.parse_args()
cases={'peak':(3370,3489,10),'saikung':(90,209,12),'tst':(7660,7779,10)}
slices={'saikung':[3,4],'lion':[3,3],'peak':[24],'ngong':[4],'tsing':[3],'taio':[3],'tst':[6]}
def split(start,end,n):
    for i in range(n):
        yield start+int(i*(end-start+1)//n),start-1+int((i+1)*(end-start+1)//n)
jobs=[]
if a.only=='preview':
    for k,s,e,_ in SHOTS:jobs.extend(split(60*s+1,60*e,slices[k].pop(0)))
    assert [f for s,e in jobs for f in range(s,e+1)]==list(range(1,8161))
else:jobs=list(split(*cases[a.only]))
for s,e in jobs:print(s,e)
