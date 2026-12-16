"""Admiralty and Wan Chai massing, local metres in HK1980. See SOURCES.md."""
from math import sin,cos,radians,pi,hypot,tau,atan2
from pathlib import Path
import json
D=Path(__file__).parent
FORMS=json.loads((D/'forms.json').read_text())
ROADS=json.loads((D/'roads.json').read_text())
OLD=json.loads((D/'historic.json').read_text())
SLATE='#395666'
BLUE='#406b80'
SILVER='#9aa9b1'
STEEL='#71818a'
FOG='#c2c6c1'
SAND='#cebfa4'
IVORY='#dad4c5'
DEEP='#2d424e'
BRONZE='#b7915c'
ASH='#818b8b'
WATER='#577e8d'

def orient(p):
    p=list(p)
    if p[0]==p[-1]:p.pop()
    if sum(a*d-b*c for (a,b),(c,d) in zip(p,p[1:]+p[:1]))<0:p.reverse()
    return p

def transform(p,x,y,a):
    d=radians(a); c=cos(d); s=sin(d)
    return [(x+c*i-s*j,y+s*i+c*j) for i,j in p]

def rect(x,y,w,d,a=0,b=0):
    u=w/2;v=d/2
    p=[(-u,-v),(u,-v),(u,v),(-u,v)]
    if b>0:
        p=[(-u+b,-v),(u-b,-v),(u,-v+b),(u,v-b),(u-b,v),(-u+b,v),(-u,v-b),(-u,-v+b)]
    return transform(p,x,y,a)

def centre(p):
    return sum(x for x,y in p)/len(p),sum(y for x,y in p)/len(p)

def scale(p,f,xy=None):
    x,y=xy or centre(p)
    return [(x+(u-x)*f,y+(v-y)*f) for u,v in p]

def solid(c,k,tier,m):
    """Join corresponding CCW rings into one manifold shell with closed ends."""
    n=len(tier[0][1])
    v=[(x,y,z) for z,p in tier for x,y in p]
    faces=[tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))]
    for j in range(0,len(v)-n,n):
        for i in range(n):
            a,b=j+i,j+(i+1)%n
            faces.append((a,b,b+n,a+n))
    c.mesh(k,v,faces,m)

def block(c,k,p,z,h,m):
    p=orient(p)
    if h<=z:raise ValueError((k,z,h))
    b=min(.24,(h-z)*.17)
    solid(c,k,[(z,p),(h-b,p),(h,scale(p,.992))],m)

def support(c,p,z):
    return min(z,min(c.z(x,y) for x,y in p))-.65

def trim(c,k,p,z,h,m,step=3.8,d=.67,spacing=None,lit=True):
    """Recess bands, mullion runs and a stable subset of illuminated windows."""
    p=orient(p)
    for i,((x,y),(u,v)) in enumerate(zip(p,p[1:]+p[:1])):
        length=hypot(u-x,v-y)
        if length<1.4:continue
        a,b=(u-x)/length,(v-y)/length
        def strip(x1,x2,z1,z2,mat,off=.1):
            q=[(x+a*t+b*off,y+b*t-a*off,lvl) for t,lvl in ((x1,z1),(x2,z1),(x2,z2),(x1,z2))]
            c.mesh(k,q,[(0,1,2,3)],mat)
        if spacing:
            count=max(1,round(length/spacing))
            for j in range(count):
                t=j*length/count
                strip(t,t+.23,z,h,m,.155)
        count=max(1,round(length/3.6))
        for j in range(1,int((h-z)/step)+1):
            l=z+j*step
            strip(0,length,l-d,l,m)
            if lit and c.night and length>6 and step>=2.7:
                for t in range(count):
                    if (int(17*x+41*y)+j*517+t*139+j*t*37)%53<16:
                        strip((t+.12)*length/count,(t+.88)*length/count,l-step+.6,l-d-.38,'window',.13)

def podium(c,k,f,m=FOG):
    for i,r in enumerate(f['parts'][1:]):
        p=r['p']; z=r['top']
        base=support(c,p,f['z'])
        block(c,k,p,base,z,m if i==0 else SAND)
        trim(c,k,p,f['z']+2,z-.5,STEEL,5.2,1.25,lit=False)

def flag(c,k,f):
    x,y=f['x'],f['y'];z=f['z'];a=-9.7
    for tx,ty,w,d,h in [(x,y,30.8,19.8,12.8),(-210,-1532,18.4,15.4,9.6)]:
        p=rect(tx,ty,w,d,a)
        block(c,k,p,support(c,p,z),z+.9,'stone')
        block(c,k,rect(tx,ty,w-5,d-4,a),z+.9,z+h-2.7,IVORY)
        for j in (-1,1):
            for i in range(9):
                cx,cy=transform([((i-4)*(w-1)/8,j*(d-1)/2)],tx,ty,a)[0]
                c.cyl(k,(cx,cy,z+.8),(cx,cy,z+h-2.4),.36,'white',8)
                for r in range(2):
                    wx,wy=transform([((i-4)*(w-7)/8,j*(d-4)/2)],tx,ty,a)[0]
                    c.box(k,(wx,wy,z+2.6+r*(h-3.7)/2),(1.42,.23,2.3),SLATE,radians(a))
        c.box(k,(tx,ty,z+(h-2)/2),(w,d,.51),'white',radians(a))
        solid(c,k,[(z+h-2.65,rect(tx,ty,w+.9,d+.9,a)),(z+h,rect(tx,ty,w*.51,.45,a))],'roof')
    block(c,k,rect(-211.5,-1510,3.7,29,a),z-.8,z+3.8,'cream')

def lippo(c,k,f):
    x,y,z=f['x'],f['y'],f['z']
    h=z+f['h'];p=f['parts'][0]['p']
    mid=(x,y)
    if k=='lip1':
        r=f['parts'][1]['p']
        block(c,k,r,support(c,r,z),z+3,'stone')
        block(c,k,scale(r,.89),z+3,11.4,SLATE)
        block(c,k,r,11.4,16.5,FOG)
        trim(c,k,r,11.6,16.4,DEEP,2.2,1.2,lit=False)
    # The eight concrete piloti carry the faceted shaft above the common podium.
    for u,v in scale(p,.72,mid):
        c.cyl(k,(u,v,14.4),(u,v,30.2),1.55,IVORY,10)
    shaft=scale(p,.886,mid)
    cap=scale(p,.95,mid)
    block(c,k,scale(p,.52,mid),z-.8,34.4,SLATE)
    block(c,k,shaft,28.5,h-4,'glass')
    trim(c,k,shaft,29,h-4.2,SLATE,3.6,.49,3.8)
    # Offset groups of cantilevered floors wrap alternate corners of the octagon.
    for group in range(3):
        unit=(h-37)/3
        lo=31+unit*group
        for j in range(0,8,2):
            i=(j+group+(k=='lip2'))%8
            A,B,C=[p[(i+r)%8] for r in range(3)]
            def mix(a,b,t):
                return (a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t)
            edges=[mix(A,B,.21),B,mix(B,C,.96)]
            # Thick folded pieces in plan with a return cut into the tower.
            sleeve=orient(edges+scale(edges,.79,mid)[::-1])
            shift=(j%4)*.05*unit
            end=lo+unit*.81+shift
            solid(c,k,[(lo+shift,scale(sleeve,.91,mid)),(lo+shift+2.15,sleeve),(end,sleeve)],BLUE)
            trim(c,k,sleeve,lo+shift+2.1,end,SLATE,3.55,.42,3.45)
            slab=scale(sleeve,1.006,mid)
            c.poly(k,slab,end-.55,end+.15,DEEP)
    block(c,k,cap,h-9,h-4.4,SLATE)
    block(c,k,scale(cap,.876,mid),h-4.4,h,STEEL)
    block(c,k,scale(cap,.64,mid),h-.3,h-.06,'dark')

def hope(c,k,f):
    x,y,z=f['x'],f['y'],f['z'];h=z+f['h']
    podium(c,k,f,SAND)
    def ring(lo,hi,r,m,s=None):
        c.cyl(k,(x,y,lo),(x,y,hi),r,m,48,s)
    ring(53,h-23,22.52,SLATE)
    for i in range(44):
        a=tau*i/44
        c.box(k,(x+22.46*cos(a),y+22.46*sin(a),(h-23+54)/2),(.66,.98,h-23-54),FOG,a)
    for i in range(1,42):
        l=54+(h-77)*i/42
        ring(l-.71,l,22.64,ASH)
    for l in (90,148,h-25):
        ring(l-1.4,l+1.4,23.1,FOG)
    ring(h-23,h-20,22.55,IVORY,18.32)
    ring(h-20,h-17,18.32,STEEL)
    ring(h-17,h-14,20.3,SAND,23.1)
    ring(h-14,h-9,23.1,'glass')
    ring(h-9,h-7.7,23.7,IVORY)
    ring(h-7.7,h-5.8,20.2,BRONZE,17.2)
    ring(h-5.8,h-1.8,14.9,STEEL)
    ring(h-1.8,h,14.9,FOG,12.6)
    ring(h-.14,h-.02,9.2,WATER)
    if c.night:
        for l in (h-20,h-14,h-9,h-7):
            ring(l,l+.51,23.24 if h-14<=l<=h-9 else (18.6 if l<h-14 else 20.05),'light')

def central(c,k,f):
    x,y,z=f['x'],f['y'],f['z'];h=z+f['h']
    p=orient(ROADS['27087018']['pts']);mid=(x,y)
    base=f['parts'][0]['p']
    block(c,k,base,support(c,base,z),z+8.4,IVORY)
    block(c,k,scale(base,.95),z+7.7,z+14.2,STEEL)
    core=scale(p,.74,mid)
    block(c,k,core,z+12,z+32,'glass')
    for u,v in scale(p,.9,mid):
        c.cyl(k,(u,v,z+8.4),(u,v,z+31),1.12,SAND,10)
    block(c,k,p,z+30.5,z+266.2,'#203e54')
    trim(c,k,p,z+30.7,z+265.74,STEEL,3.83,.59,3.76)
    for l in (31.1,61.7,100,145.96,195.75,234.05,265.3):
        c.poly(k,scale(p,1.014,mid),z+l-1.3,z+l+.1,BRONZE)
    for (u,v),(s,t) in zip(p,p[1:]+p[:1]):
        span=hypot(s-u,t-v)
        if span<25:continue
        ang=atan2(t-v,s-u)
        for j in (0,.25,.5,.75,1):
            ox=u+j*(s-u);oy=v+j*(t-v)
            c.box(k,(ox,oy,z+148.1),(1.3,.84,235.8),BRONZE,ang)
    # Mechanical crown and taper to the ~310 m apex. The mast extends a further 64 m.
    solid(c,k,[(z+265.7,p),(z+273,scale(p,.954,mid)),(z+309.9,scale(p,.091,mid))],'#436071')
    for m in range(7):
        l=z+273.1+m*5.1
        c.poly(k,scale(p,.963-.118*m,mid),l-.84,l+.1,BRONZE)
    for (u,v),(s,t) in zip(p,scale(p,.09,mid)):
        c.cyl(k,(u,v,z+266.4),(s,t,z+309.8),.72,'light' if c.night else BRONZE,8,.39)
    c.cyl(k,(x,y,z+307),(x,y,z+326),2.05,BRONZE,10,1.52)
    c.cyl(k,(x,y,z+325),(x,y,h),.84,SILVER,10,.24)
    for j in range(4):
        c.cyl(k,(x,y,z+326+j*8),(x,y,z+333+j*8),.95,'light' if c.night else IVORY,8)

def exhibition(c,k,f):
    z=f['z'];top=z+f['h']
    if k=='h1':
        p=f['parts'][0]['p']
        block(c,k,p,support(c,p,z),14.9,STEEL)
        block(c,k,scale(p,.986),14.9,top-.95,SLATE)
        trim(c,k,scale(p,.986),15,top-1,SILVER,6.35,1.84,9.6)
        block(c,k,p,top-1.04,top-.53,IVORY)
        # Central garden court separates hotels from office and residential towers.
        c.box(k,(857,-1196,top-.44),(67,62,.24),'green',.078)
        c.box(k,(854,-1187,top-.165),(36,16,.33),WATER,.078)
        return
    if k in ('bridge','link'):
        p=orient([(858,-1150),(891,-1148),(882,-1002),(849,-1004)] if k=='bridge' else [(816,-1149),(933,-1136),(942,-1018),(797,-1025)])
        block(c,k,p,19,top-1.8,WATER)
        trim(c,k,p,19.1,top-2,FOG,6.5,1.37,4.5)
        block(c,k,scale(p,1.018),top-1.8,top,SILVER)
        for x,y in scale(p,.88):
            c.cyl(k,(x,y,2.4),(x,y,20),1.74,IVORY,10)
        return
    # North-pointing gull wing. Sections sweep forward and diminish towards the two flanks.
    # Separate slab, glazed drum, folded lower soffit and uninterrupted upper skin.
    p=orient([(800,-1031),(947,-1022),(960,-976),(949,-894),(916,-866),(863,-836),(815,-869),(799,-909),(791,-963)])
    block(c,k,p,support(c,p,z),13.65,FOG)
    q=scale(p,.958)
    block(c,k,q,13.64,41.2,BLUE)
    trim(c,k,q,14,41,SILVER,7.4,1.35,4.15)
    def point(i,j):
        u=i/24-1;t=j/24;s=abs(u)
        # North and south extremities follow the measured WGS footprint in HK1980 metres.
        x=875-14*t+u*(86-5*t+6*sin(t*pi))
        y=-1042+7*u+t*(226-70*s**1.62)
        zz=top-20*(1-t)**2-15.6*s**1.6-3.7*t+4.3*sin(pi*t)*s
        zz+=1.52-2.8*(t-.83)**2
        return (x,y,min(top,zz))
    surface=[point(i,j) for j in range(25) for i in range(49)]
    peak=max(v[2] for v in surface)
    surface=[(x,y,z+top-peak-.33) for x,y,z in surface]
    n=49*25
    v=surface+[(x,y,z-2.14) for x,y,z in surface]
    faces=[];sides=[]
    for j in range(24):
        for i in range(48):
            u=j*49+i
            faces.append((u,u+1,u+50,u+49))
    c.mesh(k,surface,faces,'metal')
    c.mesh(k,v[n:],[f[::-1] for f in faces],SLATE)
    cuts=[*range(48),*range(48,n-1,49),*range(n-1,n-49,-1),*range(n-49,0,-49)]
    for a,b in zip(cuts,cuts[1:]+cuts[:1]):sides.append((a,a+n,b+n,b))
    c.mesh(k,v,sides,IVORY)
    # Return glazing to the underside. The roof edge overshoots the glazing.
    verts=[]
    for idx in cuts:
        x,y,l=surface[idx]
        x=871+(x-871)*.89;y=-949+(y+949)*.84
        verts.extend([(x,y,32),(x,y,l-1.8)])
    c.mesh(k,verts,[(2*i,2*((i+1)%len(cuts)),2*((i+1)%len(cuts))+1,2*i+1) for i in range(len(cuts))],WATER)
    for i in range(0,49,4):
        c.line(k,[(x,y,l+.12) for x,y,l in surface[i::49]],.23,'white',5)
    c.line(k,[surface[idx] for idx in cuts[48:122:1]],.38,'light' if c.night else IVORY,6)

def tamar(c,k,f):
    z=f['z'];h=z+f['h']
    if k=='ce':
        p=f['parts'][0]['p']
        block(c,k,p,support(c,p,z),h-1.4,SLATE)
        trim(c,k,p,9,h-1.4,SILVER,4.3,.83,3.1)
        block(c,k,scale(p,1.03),h-1.4,h,FOG)
        return
    if k.startswith('leg'):
        lower=f['parts'][0]['p']
        block(c,k,lower,support(c,lower,z),17.1,IVORY)
        p=orient([(122,-1216),(189,-1256),(201,-1205),(140,-1182)])
        block(c,k,p,16.7,h-2.15,BLUE)
        trim(c,k,p,18,h-2.16,IVORY,4.06,.74,2.9)
        block(c,k,p,h-2.15,h,SILVER)
        c.cyl(k,(174.5,-1156,15),(174.5,-1156,35.6),28.8,SAND,32,26.4)
        c.cyl(k,(174.5,-1156,35.6),(174.5,-1156,37.7),26.4,FOG,32,25.2)
        c.cyl(k,(174.5,-1156,37.5),(174.5,-1156,38.4),22.7,'green',32)
        c.cyl(k,(174.5,-1156,38.4),(174.5,-1156,42.4),12.5,'glass',32,5.0)
        return
    # Inverted U, with a continuous opening between the inner office façades.
    deck=f['parts'][1]['p']
    block(c,k,deck,support(c,deck,z),15.84,'stone')
    block(c,k,deck,15.84,16.1,'green')
    p=orient([(12,-1245),(23,-1264),(56,-1273),(71,-1213),(25,-1196)])
    q=orient([(95,-1305),(117,-1310),(152,-1241),(116,-1225)])
    for r in (p,q):
        block(c,k,r,support(c,r,z),h-2.2,'glass')
        trim(c,k,r,12,h-2.5,SILVER,4.25,.96,3.5)
        block(c,k,r,h-2.2,h,STEEL)
        for x,y in r:
            c.cyl(k,(x,y,12),(x,y,h-.2),.69,IVORY,8)
    lintel=rect(83,-1250,64.3,48.4,-15.66,1.6)
    block(c,k,lintel,h-21.8,h-2.4,SLATE)
    trim(c,k,lintel,h-21.7,h-2.6,IVORY,4.2,1.1,3.4)
    block(c,k,lintel,h-2.44,h-.35,FOG)
    block(c,k,lintel,h-23.1,h-21.9,IVORY)
    # Rippling dark panels on the two framed elevations.
    for x,y,a in ((37,-1220,-15.6),(118,-1257,-26.7)):
        p=rect(x,y,24.4,25,a)
        block(c,k,p,8.4,h-3.2,SLATE)
        trim(c,k,p,12,h-4,STEEL,4.3,.6,2.5)

def prince(c,k,f):
    x,y=f['x'],f['y'];z=f['z'];h=z+f['h']
    p=f['parts'][0]['p']
    r=f['parts'][1]['p']
    block(c,k,r,support(c,r,z),12.7,'concrete')
    block(c,k,scale(r,.93),12.7,21.6,IVORY)
    block(c,k,scale(p,.61),9,35.8,'stone')
    solid(c,k,[(26.5,scale(p,.62)),(38,p)],FOG)
    block(c,k,p,38,h-12,DEEP)
    trim(c,k,p,38,h-12,SAND,3.48,1.64,5.45)
    block(c,k,scale(p,.99),h-12,h-7,IVORY)
    block(c,k,scale(p,.67),h-7,h-4.5,'roof')
    c.cyl(k,(x,y,h-4.5),(x,y,h),2.15,SILVER,12,1.33)

def qgo(c,k,f):
    z=f['z'];h=z+f['h']
    if k=='qgo_low':
        p=orient([(-67,-1524),(-59,-1514),(-18,-1547),(-38,-1573),(-46,-1567),(-34,-1551)])
    else:
        p=orient([(-102,-1572),(-63,-1601),(-39,-1571),(-81,-1543)])
    block(c,k,p,support(c,p,z),h-3.5,SLATE)
    trim(c,k,p,z+2,h-3.6,FOG,3.71,.88,6.3)
    for x,y in p:
        c.box(k,(x,y,(z+h-4)/2),(2.8,2.24,h-z+1),IVORY,-.656)
    block(c,k,p,h-3.49,h-1.4,IVORY)
    block(c,k,scale(p,.64),h-1.45,h,'roof')

def highrise(c,k,f):
    x,y,z=f['x'],f['y'],f['z']
    body=f['parts'][0]
    h=z+f['h'];p=body['p'];lo=body['base']
    facade,joints,step,depth,lattice,recess={
      'bank':('#466679',STEEL,3.63,.91,2.5,.73),
      'far':('#b38544','#e1b66d',3.43,.61,3.1,.85),
      'pp1':(SLATE,'#b69a83',3.8,1.02,4.3,.77),
      'pp2':('#536878','#ae957e',3.36,.98,3.65,.72),
      'pp3':('#608599',SILVER,4.21,.64,3.4,.86),
      'jw':(SLATE,SAND,3.28,.93,3.54,.78),
      'conrad':('#556473','#bda890',3.19,.92,3.3,.82),
      'grand':('#777768',SAND,3.28,1.07,3.29,.85),
      'ren':(SLATE,FOG,3.36,.93,3.2,.81),
      'apart':('#4f7084',SAND,3.42,1.37,3.9,.81),
      'office':(BLUE,SILVER,3.68,.77,3.9,.76),
      'revenue':(SLATE,FOG,3.66,1.16,5.3,.71),
      'imm':(SLATE,FOG,3.66,1.16,5.3,.71),
      'citic':('#4e7b83',SILVER,3.7,.7,3.3,.74),
      'shk':(BLUE,FOG,3.9,.91,3.3,.71),
      'shk_91':(BLUE,FOG,3.9,.91,3.3,.71),
      'hotel':(STEEL,IVORY,3.47,.85,3.6,.71)
    }[k]
    if len(f['parts'])>1:podium(c,k,f,SAND if k in ('pp1','pp2','jw','conrad') else FOG)
    if lo==z:lo=support(c,p,z)
    elif k not in ('grand','ren','apart','office'):lo-=.66
    # Keep the measured plan, including curved hotels, cut corners and split service cores.
    pivot=(x,y)
    block(c,k,p,lo,h-6.22,facade)
    trim(c,k,p,lo+1,h-6.4,joints,step,depth,lattice)
    block(c,k,p,h-6.22,h-4.2,joints)
    block(c,k,scale(p,recess,pivot),h-4.2,h,STEEL)
    if k in ('pp2','conrad','pp1','jw'):
        for l in (lo+7,(lo+h)*.51,h-14):
            c.poly(k,scale(p,1.005),l-1.3,l+.3,SAND)
    elif k in ('revenue','imm'):
        # Raised blank rooftop screens and paired core fins, with no lettering.
        for dx in (-13.5,13.5):
            c.box(k,(x+dx,y+21.1,(h+lo-7)/2),(2.4,4.5,h-lo-4),IVORY,.078)
        c.box(k,(x-1.25,y+17.7,h-4.1),(29.6,1.65,7.8),DEEP,.08)
    elif k=='far':
        c.box(k,(x-6.34,y-7.44,(lo+h-6.2)*.5),(26,5.4,h-lo-6.2),BRONZE,-.681)
    elif k in ('shk','shk_91'):
        for fz in (lo+42,lo+91,lo+137,h-10):
            c.poly(k,scale(p,1.016),fz-1,fz+1,FOG)
        if k=='shk_91':c.poly(k,scale(p,1.015),192,194.5,'metal')
    elif k=='bank':
        c.box(k,(x,y+4,h-3.02),(27.6,8.7,6.02),SILVER,-.273)
    elif k=='citic':
        for u,v in p[::3]:c.cyl(k,(u,v,lo),(u,v,h-5),.63,SILVER,8)

def cwb(c,k,f):
    p=orient(f['parts'][0]['p']);z=f['z'];h=z+f['h']
    if k=='cwb_shaft':
        x,y=f['x'],f['y']
        c.cyl(k,(x,y,.55),(x,y,z),7.,FOG,24,5.98)
        c.cyl(k,(x,y,z),(x,y,h),4.12,IVORY,24,2.9)
        c.cyl(k,(x,y,h-.9),(x,y,h),3.03,STEEL,24,2.96)
    else:
        block(c,k,p,support(c,p,z),h-1.1,FOG)
        trim(c,k,p,z+.4,h-1.25,DEEP,2.45,1.26,5.3,False)
        block(c,k,scale(p,1.014),h-1.1,h,'green')

def highway(c,k):
    # The tunnel itself is below grade. Its portals join roads sampled from OSM, not an overwater bridge.
    for _,r in ROADS.items():
        if r.get('tunnel') or not r.get('highway'):continue
        n=int(r.get('lanes','2')); width=n*3.55+1.2
        def zroad(x,y):
            if x<0:
                z=4.7+min(1,max(0,(-x-767)/245))*6.6
            elif x>2600:
                z=4.42+min(1,max(0,(x-2743)/187))*8.3
            else:z=5.8
            return z
        for (x,y),(u,v) in zip(r['pts'],r['pts'][1:]):
            a,b=zroad(x,y),zroad(u,v)
            ang=atan2(v-y,u-x)
            s,t=sin(ang),cos(ang)
            pts=[(x,y,a),(u,v,b)]
            vert=[(i+q*s,j-q*t,h+l) for l in (-1.12,0) for (i,j,h),q in [(pts[0],width/2),(pts[1],width/2),(pts[1],-width/2),(pts[0],-width/2)]]
            c.mesh(k,vert,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'#585d5f')
            for q in (-width/2,width/2):
                c.cyl(k,(x+q*s,y-q*t,a+.18),(u+q*s,v-q*t,b+.18),.36,SILVER,6)
            if max(a,b)>6.25:
                for i in range(1+int(hypot(u-x,v-y)/42)):
                    q=(i+.5)/(1+int(hypot(u-x,v-y)/42))
                    cx,cy=x+(u-x)*q,y+(v-y)*q
                    c.cyl(k,(cx,cy,.8),(cx,cy,a+(b-a)*q-.87),1.1,'concrete',8)
    for x,y,a,w in [(-617,-610,-33,31),(2690,-288,225,30),(707,-1008,-138,9),(886,-1093,4,8),(906,-1052,5,6),(2437,-885,153,6)]:
        for i in (-1,1):
            u,v=transform([(0,i*(w/2+.42))],x,y,a)[0]
            c.box(k,(u,v,7.7),(17,1.34,8.42),FOG,radians(a))
        c.box(k,(x,y,11.65),(17,w+2.5,1.4),FOG,radians(a))
        u,v=transform([(4,0)],x,y,a)[0]
        c.box(k,(u,v,7.62),(.6,w,6.35),DEEP,radians(a))

def build(ctx):
    """Build only completed phases in the requested year, independent of all other frames."""
    if ctx.shot not in ('peak','lion','tst'):return
    for k,b in OLD.items():
        if ctx.visible(b['start'],b['end']):old(ctx,k,b)
    dispatch={'flag':flag,'lip1':lippo,'lip2':lippo,'hope':hope,'cp':central,'pow':prince,
              'qgo':qgo,'qgo_low':qgo,'tamar':tamar,'leg':tamar,'leg_25':tamar,'ce':tamar,
              'h1':exhibition,'h2':exhibition,'bridge':exhibition,'link':exhibition}
    for k,f in FORMS.items():
        if not ctx.visible(f['start'],f['end']):continue
        fn=cwb if k.startswith('cwb_') else dispatch.get(k,highrise)
        fn(ctx,k,f)
    if ctx.visible(2019):highway(ctx,'cwb')

def old(c,k,b):
    x,y,a,w,d,h,j=[b[i] for i in ('x','y','a','w','d','h','j')]
    p=rect(x,y,w,d,a)
    z=max(3.6,c.z(x,y))
    block(c,k,p,support(c,p,z),z+h-2.6,[SAND,IVORY,'cream','#c8ac89'][j%4])
    trim(c,k,p,z+.1,z+h-2.6,'stone',3.27,1.22,4.8,False)
    solid(c,k,[(z+h-2.63,rect(x,y,w+1.2,d+1,a)),(z+h,rect(x,y,w*.72,.48,a))],['#785951','#90675c','#727676','#745c4f','#9e7560'][j%5])
