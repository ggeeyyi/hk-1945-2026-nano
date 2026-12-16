from math import ceil

def segments():
    first=1
    for name,last in [('saikung',360),('lion',720),('peak',5040),('lion',5460),
                      ('saikung',5940),('ngong',6420),('tsing',6840),('taio',7260),('tst',8160)]:
        size=180 if name=='peak' else last-first+1
        for begin in range(first,last+1,size):
            yield name,first,last,begin,begin+size-1
        first=last+1

def frame_year(f):
    return min(2026.,max(1945.,1945+81*((f-1)/60-18)/60))

def peakframe(y):
    return 901 if y==1945 else 4861 if y==2026 else ceil(1081+(y-1945)*3600/81)

def active_parcels(begin,end,year):
    return (begin<=year)&(year<end)

def solar(frame):
    t=(frame-1)/60
    x=0,12,46,78,107,114,121,136
    h=[b-a for a,b in zip(x,x[1:])]
    i=sum(t>=v for v in x[1:-1])
    u=(t-x[i])/h[i]
    def pchip(y):
        d=[(b-a)/s for a,b,s in zip(y,y[1:],h)]
        def slope(j):
            if j==0:return d[0]
            if j==len(d):return d[-1]
            a,b=h[j-1:j+1]
            l,r=d[j-1:j+1]
            return 3*(a+b)/((2*b+a)/l+(2*a+b)/r) if l*r>0 else 0.
        return ((1+2*u)*(1-u)**2*y[i]+u*(1-u)**2*h[i]*slope(i)
                +(3-2*u)*u**2*y[i+1]+(u-1)*u*u*h[i]*slope(i+1))
    return pchip((85,96,180,257,272,275,278,285)),pchip((2,10,70,19,3,0,-6,-16))
