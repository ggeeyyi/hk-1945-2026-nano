"""Single source of frame ranges, normalized camera time, calendar and solar time."""
import math
SHOTS = [
 ('saikung',0,6,'西贡东海岸'), ('lion',6,12,'狮子山'), ('peak',12,84,''),
 ('lion',84,91,'狮子山'), ('saikung',91,99,'西贡万宜水库东坝'),
 ('ngong',99,107,'大屿山昂坪'), ('tsing',107,114,'青马大桥'), ('taio',114,121,'大澳'), ('tst',121,136,'尖沙咀')]
YEARS = [1945,1955,1965,1975,1985,1995,2005,2015,2026]
def frame_year(f):
    return min(2026.,max(1945.,1945.+81*((f-1)/60-18)/60))
def peakframe(y):
    return 901 if y==1945 else 4861 if y==2026 else math.ceil(1081+(y-1945)*3600/81)
def active_parcels(begin,end,year):
    return (begin<=year)&(year<end)
def shot(f):
    for key,a,b,label in SHOTS:
        if a*60+1<=f<=b*60: return key,(f-1-a*60)/(60*(b-a)-1),label
    raise ValueError(f)
def samples():
    for key,a,b,label in SHOTS:
        if key=='peak': continue
        for f in [a*60+1,(a+b)*30+1,b*60]: yield key,f
def pchip(t,values):
    x=(0,12,46,78,107,114,121,136)
    h=[b-a for a,b in zip(x,x[1:])]
    d=[(b-a)/s for a,b,s in zip(values,values[1:],h)]
    m=[d[0]]
    for i in range(1,len(d)):
        a,b=2*h[i]+h[i-1],2*h[i-1]+h[i]
        m.append((a+b)/(a/d[i-1]+b/d[i]) if d[i-1]*d[i]>0 else 0.)
    m.append(d[-1])
    i=sum(t>=v for v in x[1:-1])
    u=(t-x[i])/h[i]
    return ((1+2*u)*(1-u)**2*values[i]+u*(1-u)**2*h[i]*m[i]
            +(3-2*u)*u**2*values[i+1]+(u-1)*u*u*h[i]*m[i+1])
def solar(frame):
    t=(frame-1)/60
    return pchip(t,(85,96,180,257,272,275,278,285)),pchip(t,(2,10,70,19,3,0,-6,-16))
