"""Kowloon landmarks in HK80 grid metres, offset by (835000,817000).
Stage 1, massing. The owner of the scene supplies lighting, sea and batched meshes.
"""
from pathlib import Path
from math import radians,atan2,cos,sin,hypot,pi,sqrt
import json

ENTRIES=json.loads(Path(__file__).with_name('geometry.json').read_text(encoding='utf8'))['entries']

def align(x,y,a,u,v):
    return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))

def rect(x,y,w,d,a=0,c=.35):
    c=min(c,w*.23,d*.23)
    u=w*.5
    v=d*.5
    return [align(x,y,a,i,j) for i,j in ((-u+c,-v),(u-c,-v),(u,-v+c),(u,v-c),(u-c,v),(-u+c,v),(-u,v-c),(-u,-v+c))]

def edge(xy):
    return zip(xy[-1:]+xy[:-1],xy)

def scale(p,x,y,s):
    return [(x+s*(a-x),y+s*(b-y)) for a,b in p]

def shell(ctx,name,plates,mat):
    # Each plate is a positively wound horizontal contour with the same seam index.
    n=len(plates[0][1])
    v=[(x,y,z) for z,p in plates for x,y in p]
    f=[tuple(range(n-1,-1,-1)),tuple(range(len(v)-n,len(v)))]
    for j in range(len(plates)-1):
        for i in range(n):
            a,b=n*j+i,n*j+(i+1)%n
            f.append((a,b,b+n,a+n))
    ctx.mesh(name,v,f,mat)

def towerskin(ctx,name,p,lo,hi,glass,band,spacing=3.35,trim=.58,pier=0):
    xy=p['xy']
    ctx.poly(name,xy,lo,hi,glass)
    # Independent spandrel surfaces with a tiny outwards reveal.
    count=max(1,int((hi-lo)/spacing+.5))
    step=(hi-lo)/count
    v=[];f=[]
    for (ax,ay),(bx,by) in edge(xy):
        dx,dy=bx-ax,by-ay
        L=hypot(dx,dy)
        if L<1.4: continue
        nx,ny=dy/L,-dx/L
        x,y=ax+nx*.12,ay+ny*.12
        u,w=bx+nx*.12,by+ny*.12
        for i in range(count):
            z=hi-step*i
            h=z-min(trim,step*.69)
            n=len(v)
            v.extend(((x,y,h),(u,w,h),(u,w,z),(x,y,z)))
            f.append((n,n+1,n+2,n+3))
        if pier and L>pier:
            N=max(2,round(L/pier))
            for i in range(1,N):
                ctx.box(name,(ax+dx*i/N+nx*.15,ay+dy*i/N+ny*.15,(lo+hi)/2),(.45,.44,hi-lo),band,atan2(dy,dx))
    ctx.mesh(name,v,f,band)

def ring(ctx,name,p,z0,z1,mat,inset=0):
    points=scale(p['xy'],p['x'],p['y'],1+inset)
    ctx.poly(name,points,z0,z1,mat)

def span(ctx,name,start,end,w,z0,z1,col):
    x,y=start; dx=end[0]-x;dy=end[1]-y
    ctx.box(name,(x+dx/2,y+dy/2,(z0+z1)/2),(hypot(dx,dy)+.1,w,z1-z0),col,atan2(dy,dx))

def icc(ctx,e):
    # KPF's re-entrant corners widen into the canopies at plaza level.
    n=e['id'];p,atrium=e['pieces']
    x,y=p['x'],p['y']
    def course(z):
        k=(z-6)/484
        r=34.4-4.3*k+max(0,(68-z)/62)**3*6.8
        notch=3.7-1.3*k
        return [(x+i*cos(a)-j*sin(a),y+i*sin(a)+j*cos(a))
                for a in (0,pi/2,pi,pi*1.5)
                for i,j in ((r-1,-11.4),(r,-3.9),(r-notch,0),(r,3.9),(r-1,11.4))]
    # Keep the diagonal outer arrises at the actual survey corners (roughly 80 m across).
    def ring_at(z): return scale(course(z),x,y,1.165)
    levels=(1,18,23.5,29,37,45,54,66,120,192,284,365,430,469,483)
    shell(ctx,n,[(z,ring_at(z)) for z in levels],"glass")
    for z in (36,110,181,253,326,399,447,470,481):
        shell(ctx,n,[(i,scale(ring_at(i),x,y,1.005)) for i in (z,z+(2.15 if z<451 else 1.35))],"#475f6a")
    for j in (0,5,10,15):
        for i in (j+1,j+3):
            ctx.line(n,[(*ring_at(z)[i],z) for z in levels],.74,"#b9c8cb",6)
        for i in (j+2,):
            ctx.line(n,[(*ring_at(z)[i],z) for z in levels],1.07,"#416272",6)
        # The main facade spans between the chamfered corner panels.
        a,b=j+4,(j+5)%20
        for m in range(1,8):
            seq=[]
            for z in levels[::2]:
                q=ring_at(z)
                seq.append((q[a][0]+(q[b][0]-q[a][0])*m/8,q[a][1]+(q[b][1]-q[a][1])*m/8,z))
            ctx.line(n,seq,.20,'#98b4bd',4)
    cap=ring_at(483)
    shell(ctx,n,[(482.9,cap),(486,scale(cap,x,y,.993)),(490,scale(cap,x,y,.935))],"#a6b8bf")
    ring(ctx,n,atrium,4,56,'#7899a8')
    # Sloping crystal above the north-east side of the base.
    for i in range(9):
        t=i/8
        ctx.line(n,[(-433+17*t,1303-16*t,64),(-407+14*t,1322-12*t,38),(-397+9*t,1333-7*t,28)],.46,"metal")

def peninsula(ctx,e):
    n=e['id'];p=e['pieces'][0]
    a=.0808
    if e['key']=='pentower':
        towerskin(ctx,n,p,2.6,112.4,'#75888b','#e2d1b2',3.7,1.17,4.7)
        x,y=p['x'],p['y']
        ctx.poly(n,rect(x,y,48,22,a,2),112,115.6,'cream')
        ctx.poly(n,rect(x,y,40,19,a,1.5),115.6,118.5,'stone')
        for u in (-11,11):
            u,v=align(x,y,a,u,0)
            ctx.cyl(n,(u,v,118.4),(u,v,120),10.6,'#899084',28)
        return
    ctx.poly(n,p['xy'],2.65,38.9,'#d6bb93')
    for z,c,w in [(8,'stone',.45),(13,'cream',.48),(31,'cream',.7),(35.8,'#b29979',.8),(38.5,'cream',1.05)]:
        ring(ctx,n,p,z,z+w,c,.011)
    # Six floors of punched windows on the two wings and the courtyard.
    for x,y in p['xy']:
        ctx.cyl(n,(x,y,3.5),(x,y,39.7),.72,'cream',8)
    for (x,y),(u,v) in edge(p['xy']):
        if (v+y)/2>389 and ctx.year>=1994: continue
        dx,dy=u-x,v-y
        L=hypot(dx,dy)
        if L<7: continue
        N=int(L/3.8)
        rot=atan2(dy,dx)
        for i in range(N):
            xx=x+dx*(i+.5)/N
            yy=y+dy*(i+.5)/N
            for z in (6.1,10.6,16.3,20.7,25.1,29.35,33.6):
                ctx.box(n,(xx,yy,z),(1.62,.34,3.25 if z<7 else 2.55),'#505b59',rot)
    for u in (-29.4,29.4):
        xx,yy=align(742,362,a,u,-1)
        ctx.poly(n,rect(xx,yy,19,59,a,.65),39,41.4,'#8e7a62')
        for v in (-23,23):
            x,y=align(xx,yy,a,0,v)
            ctx.poly(n,rect(x,y,18,12,a,.8),41,44.3,'#baa483')
    ctx.poly(n,rect(743,347,27,12,a,1.8),7.85,8.8,'#697967')
    for u in (-11,-7,7,11):
        x,y=align(743,347,a,u,-4.5)
        ctx.cyl(n,(x,y,3),(x,y,8),.5,'cream',10)

def terminal(ctx,e):
    n=e['id'];a=.208
    def q(s,t):return align(23.8,295.35,a,s,t)
    def deck(s,t,w,d,z0,z1,m,cham=.55):
        x,y=q(s,t)
        ctx.poly(n,rect(x,y,w,d,a,cham),z0,z1,m)
    if e['key']=='deck':
        for i in range(4):
            s=31-i*1.1
            z=4.3+i*5
            deck(s,0,43+i,43+i*2.2,z,z+4.14,'glass',5)
            deck(s,0,46+i*1.8,45+i*2.55,z+4.14,z+5,'white',6)
        deck(27,0,31,32,24.2,24.3,'green')
        return
    deck(190.5,0,381,67.4,2.82,4.3,'concrete')
    for i in range(38):
        for t in (-30,30):
            x,y=q(4+10*i,t)
            ctx.cyl(n,(x,y,-3),(x,y,2.92),1.36,'stone',8)
    deck(218,0,322,53.8,4.15,21.85,'#697978')
    for z in (8.2,12.8,17.5,21.55): deck(218,0,323,56.8,z,z+.95,'cream')
    for i in range(29):
        for t in (-27,27):deck(58+11.34*i,t,1.1,1.3,4.3,21.87,'concrete')
    for s in (65,109,153,197,241,285,329,373):
        for t in (-29,29):deck(s,t,7.6,4.2,4.3,11.4,'stone')
    # Deck lines and stairs are visible from the Peak, minimal dimensions down to 0.3 m.
    for t in (-18,-5,5,18): deck(217,t,312,.52,21.87,21.98,'white',.08)

def culture(ctx,e):
    n=e['id'];p=e['pieces'];pink='#cea789';wall='#ddb89e'
    for v in p[1:6]:
        if v['id']==1108244358:towerskin(ctx,n,v,8.2,v['top'],'#716564',wall,3.4,1.72)
        else:ring(ctx,n,v,min(v['z']-.16,3.72),v['top'],pink)
    # Two outer auditorium end walls, joined by a curved suspended roof.
    path=[(517.4,218.1),(545,210.7),(558.1,207.2),(566.3,203.2),(573.8,197.9),(580.2,191.7),(585.6,184),(596.3,162.4),(606.1,143.1)]
    back=[(514.9,250),(552,253),(577,255),(598,256.7),(622.1,258.7),(640.6,236.7),(643.0,206.7),(645.7,173.0),(647.8,146.7)]
    shell(ctx,n,[(2.8,p[0]['xy']),(8.7,p[0]['xy'])],"#635451")
    def roof(i,j):
        x0,y0=path[i];x1,y1=back[i]
        x=x0*(1-j)+x1*j
        y=y0*(1-j)+y1*j
        # V-shaped building in plan, high at either end, lower at the bend.
        d=(x-y-359)/141.5
        z=33.5+26.42*d*d+1.2*(1-j)
        return x,y,min(60.10,z)
    layers=6
    v=[roof(i,j/layers) for i in range(9) for j in range(layers+1)]
    f=[]
    for i in range(8):
        for j in range(layers):
            k=i*(layers+1)+j
            f.append((k,k+layers+1,k+layers+2,k+1))
    ctx.mesh(n,v,f,'#9a8474')
    boundary=[roof(i,0) for i in range(9)]+[roof(8,j/layers) for j in range(1,layers)]+[roof(i,1) for i in range(8,-1,-1)]+[roof(0,j/layers) for j in range(layers-1,0,-1)]
    for A,B in edge(boundary):
        x,y,z=A;u,v,w=B
        ctx.mesh(n,[(x,y,8.55),(u,v,8.55),B,A],[(0,1,2,3)],wall)
        ctx.line(n,[A,B],.43,'#c79071',6)
    # Covered promenade and broad diagonal buttresses along the concave glass wall.
    for v in p[6:]:
        ring(ctx,n,v,10.2,11.5,pink)
    rail=[(513,249),(515,215),(555,204),(573,194),(584,180),(603,141)]
    for (x,y),(u,v) in zip(rail,rail[1:]):
        dx,dy=u-x,v-y
        L=hypot(dx,dy)
        m=round(L/9)
        for j in range(m):
            xx,yy=x+dx*(j+.5)/m,y+dy*(j+.5)/m
            a=(xx,yy,3.52)
            for side in (-1,1):
                b=(xx-dy/L*4+side*dx/m*.45,yy+dx/L*4+side*dy/m*.45,13.6)
                ctx.cyl(n,a,b,1.02,'#ebccb2',6,1.54)

def artdistrict(ctx,e):
    n=e['id'];kind=e['key'];p=e['pieces'];a=p[0]
    if kind=='space':
        for b in p:
            ring(ctx,n,b,2.7,12.6,'#d2b799')
            ring(ctx,n,b,12.6,13,'cream',.014)
        ctx.sphere(n,(768.1,259.9,9.5),(20.4,21.8,20.5),'#e1ddd1',32)
    if kind=='art':
        ring(ctx,n,a,2.7,31.7,'#cdc5ae' if ctx.year<2019 else '#d5d5cd')
        for z in (9,15.2,21.4):
            ring(ctx,n,a,z,z+.8,'#707779',.004)
        if ctx.year>=2019:
            ctx.poly(n,rect(751,150,82,9,.08,1),7,19,'glass')
            for i in range(9):
                x,y=align(751,150,.08,i*9-36,-4.5)
                ctx.box(n,(x,y,13),(.61,.73,12.6),'white',.08)
    if kind=='artroof':
        ring(ctx,n,a,31.6,37,'glass')
        ring(ctx,n,a,37,37.8,'white',.035)
    if kind=='mplus':
        tower,base,storage,office=p
        # Deep overhanging podium with a thin rectangular tower above.
        ring(ctx,n,base,2.65,14,'#34474c',-.077)
        ring(ctx,n,base,13.8,32.3,'#636c67')
        ring(ctx,n,base,30.8,31.8,'#818c86',.002)
        for side in (-1,1):
            for xx in range(-48,50,8):
                x,y=align(-559,991,.069,xx,side*56)
                ctx.cyl(n,(x,y,4.0),(x,y,14),.66,'metal',8)
        towerskin(ctx,n,tower,32.2,102.7,'#425356','#5c6a67',3.5,1.36,3.8)
        for b,m in [(storage,'stone'),(office,'glass')]:
            towerskin(ctx,n,b,3,b['top'],m,'#828885',4.0,.78)
    if kind=='palace':
        x,y=a['x'],a['y']
        ring(ctx,n,p[1],2.3,11.7,'#c0ae90')
        # Vessel-like body, dark slit and panelized bronze cladding.
        ring(ctx,n,a,9.7,18.8,'#846551',-.21)
        rings=[(17,.815),(22,.876),(30,.93),(42,.98),(49.6,1.0)]
        shell(ctx,n,[(z,scale(a['xy'],x,y,k)) for z,k in rings],'#c3a479')
        ring(ctx,n,a,49.55,50.4,'#c2ae8e')
        for (u,v),(w,h) in edge(a['xy']):
            L=hypot(u-w,h-v)
            if L<8:continue
            for i in range(1,int(L/3.2)):
                q=(u+i*(w-u)/int(L/3.2),v+i*(h-v)/int(L/3.2))
                ctx.line(n,[(*scale([q],x,y,k)[0],z) for z,k in rings],.14,'#dec29b',4)
        ctx.box(n,(-1011,1035.4,39.8),(18,.85,5.3),'dark',-.1)
    if kind=='xiqu':
        x,y=a['x'],a['y']
        ring(ctx,n,a,2.8,20,'dark',-.095)
        cut=[]
        for u,v in a['xy']:
            d=min(1,abs(u-235)/26+abs(v-1157)/27)
            cut.append((u,v,12+24*(1-d)**2))
        m=len(cut)
        ctx.mesh(n,cut+[(u,v,60.2) for u,v in a['xy']],[(i,(i+1)%m,m+(i+1)%m,m+i) for i in range(m)]+[tuple(range(m,2*m))],'#c3c8c6')
        for z in range(26,60,3):
            ring(ctx,n,a,z,z+.28,'#929e9c',.004)
    if kind=='station':
        ring(ctx,n,a,2.9,10,'#58676a')
        # Four parallel curving glass vaults and the planted track along the east edge.
        for j,(x0,y0,x1,y1,w,d,h) in enumerate([(0,1266,82,1393,15,8,16),(38,1238,95,1440,13,10,24),(66,1256,92,1495,13,5.9,27.6),(115,1263,103,1456,35,7.5,19)]):
            steps=26; ribs=6
            def node(i,k):
                t=i/steps
                s=2*k/ribs-1
                wave=sin(pi*t)
                x=x0*(1-t)+x1*t+wave*(10+j*6)
                y=y0*(1-t)+y1*t
                r=(1-t)*w+t*d
                return (x+s*r,y-s*r*.32,10.33+h*(wave**.71)*(1-.13*s*s))
            v=[node(i,k) for i in range(steps+1) for k in range(ribs+1)]
            faces=[]
            for i in range(steps):
                for k in range(ribs):
                    l=i*(ribs+1)+k
                    faces.append((l,l+1,l+ribs+2,l+ribs+1))
            ctx.mesh(n,v,faces,'#83a2a8' if j<3 else '#718968')
            for k in (0,ribs):
                seq=[node(i,k) for i in range(steps+1)]
                ctx.line(n,seq,.91,'white')
                m=len(seq)
                ctx.mesh(n,seq+[(x,y,7) for x,y,z in seq],[(i,m+i,m+i+1,i+1) for i in range(m-1)],'glass')
            for i in range(2,steps,2):ctx.line(n,[node(i,k) for k in range(7)],.24,'cream',5)

def heritage(ctx,e):
    n=e['id'];kind=e['key'];p=e['pieces'];a=p[0]
    x,y=a['x'],a['y']
    if kind=='signal':
        # The old time ball had stopped operating before the opening shot.
        ctx.poly(n,rect(x,y,6.2,6.2,0,.5),21,33.4,'stone')
        ctx.poly(n,a['xy'],32.9,49.2,'brick')
        for z in (33.6,37.2,41.1,45.0,48.7):
            ctx.poly(n,rect(x,y,6.2,6.2,0,.24),z,z+.5,'cream')
        for side in range(4):
            rot=side*pi*.5
            for z in (35.5,39.5,43.6,47.1):
                u,v=align(x,y,rot,0,-2.86)
                ctx.box(n,(u,v,z),(1.5,.28,2.27),'dark',rot)
            u,v=align(x,y,rot,2.65,-2.65)
            ctx.box(n,(u,v,41.1),(.46,.46,16.2),'cream',rot)
        ctx.sphere(n,(x,y,49.2),(2.85,2.85,2.5),'#809287',20)
        return
    # A stepped earthen bank was adapted to a shopping terrace in 2009.
    pl=p[-1]
    if ctx.year<2009:
        shell(ctx,n,[(2,scale(pl['xy'],pl['x'],pl['y'],1.13)),(14.5,pl['xy'])],'#728260')
    else:
        ring(ctx,n,pl,2.7,14.5,'#bca787')
        ring(ctx,n,pl,9.2,10.1,'cream',.01)
    if kind=='roundhouse':
        ctx.cyl(n,(x,y,14.4),(x,y,22.6),3.0,'#dfa897',20)
        for z in (14.6,18.5,22.5):ctx.cyl(n,(x,y,z),(x,y,z+.5),3.32,'cream',20)
        for i in range(6):
            t=pi*i/3
            u,v=align(x,y,t,0,-2.96)
            ctx.box(n,(u,v,20.65),(1.01,.25,1.81),'dark',t)
        return
    ring(ctx,n,p[1],14.35,21.5,'brick')
    ring(ctx,n,p[1],21.5,22.8,'roof',.05)
    ring(ctx,n,a,14.3,27.3,'#e2ceb2',-.10)
    for z in (14.8,19.2,23.3,26.9):ring(ctx,n,a,z,z+.5,'cream')
    shell(ctx,n,[(27.4,scale(a['xy'],x,y,1.02)),(28.6,scale(a['xy'],x,y,.76))],'#985a46')
    for i in range(12):
        u,v=align(558,382,.091,i*3.69-20.3,0)
        ctx.cyl(n,(u,v,14.45),(u,v,27.1),.35,'cream',8)
        if i==11:break
        for z in (17,21.3,25.1):
            ctx.box(n,(u+1.8,v+2.3,z),(2.15,1.6,2.62),'#536061',.091)

def office(ctx,e):
    kind=e['form'];p=e['pieces'];a=p[0];n=e['id'];t=e['z']+e['height']
    if kind=='star' or kind=='ribbon':
        for b in p[1:]:
            towerskin(ctx,n,b,2,b['top'],'#797973','#bfb5a2',4,1.9)
        z=a['z']-.4 if len(p)>1 and a['z']>12 else 2.5
        wall='#c5ad85' if e['key']=='regent' else '#d8cbb7'
        towerskin(ctx,n,a,z,t-1,'#675f56',wall,3.4,1.42,3.9)
        ring(ctx,n,a,t-1,t,wall,.01)
    elif kind=='arcade':
        ring(ctx,n,p[-1],2,17.4,'#b29d8b')
        for b in p[:-1]:
            towerskin(ctx,n,b,17,b['top'],'#646d6e','#d1c5b0',3.72,1.3,7.6)
    elif kind=='hkcity':
        for b in p:
            towerskin(ctx,n,b,19.05,b['top'],'#97733f','#c7a472',3.65,.62,5.8)
    elif kind=='chinaferry':
        ring(ctx,n,a,1.6,5.8,'concrete')
        ring(ctx,n,a,5.8,18.7,'#816f5f',-.009)
        ring(ctx,n,a,18.7,19.5,'cream')
    elif kind=='harbourfront':
        ring(ctx,n,p[-1],2.2,39,'#c6b59b')
        for j,b in enumerate(p[:3]):
            z=t-j*6.3
            towerskin(ctx,n,b,38.3,z-9,'#5c898a','#d6cfc2',3.32,.89,6.2)
            shell(ctx,n,[(z-9,b['xy']),(z,scale(b['xy'],b['x'],b['y'],.665))],'#a5b6b2')
    elif kind=='gateway':
        towerskin(ctx,n,a,16.5,t-1,'#496670','#91a1a3',4,.65,7)
        ring(ctx,n,a,t-1,t,'metal',.012)
        ring(ctx,n,a,t-11,t-8.3,'#434e52',.008)
    elif kind=='peking':
        ring(ctx,n,p[1],2,19.3,'stone')
        x,y=a['x'],a['y']
        towerskin(ctx,n,a,19.2,t-13,'glass','#8fa4ac',4,.48,6)
        shell(ctx,n,[(t-13,a['xy']),(t,scale(a['xy'],x-5,y-1,.72))],'#7d96a0')
    elif kind=='langham':
        x,y=a['x'],a['y']
        towerskin(ctx,n,a,2,t-26,'glass','#7a929c',4.3,.71,4.3)
        shell(ctx,n,[(t-26,a['xy']),(t-18,scale(a['xy'],x,y,.93)),(t-7,scale(a['xy'],x,y,.6)),(t,scale(a['xy'],x,y,.15))],'#97a8ad')
    elif kind=='master':
        ring(ctx,n,p[1],2,19.6,'#957a60')
        towerskin(ctx,n,a,19.5,t-11,'#567982','#99a8a4',4,.84,5)
        ring(ctx,n,a,t-11,t-3,'#455e67',-.024)
        ring(ctx,n,a,t-3,t,'metal',-.075)
    elif kind=='k11office':
        # Bronze vertical blades and a recessed mechanical crown.
        towerskin(ctx,n,a,2.7,t-16,'#465966','#aa8967',4.1,.52,3.1)
        for z in (55,133,190):ring(ctx,n,a,z,z+2.6,'#544a43',.015)
        ring(ctx,n,a,t-16,t-5,'#514f4c',-.024)
        ring(ctx,n,a,t-5,t,'#856f5b',-.083)
    elif kind=='musea':
        towerskin(ctx,n,p[1],2.1,48.5,'#725c4c','#b6906d',5.8,1.95)
        towerskin(ctx,n,a,48.2,t,'#705c51','#be9873',3.2,1.4,6.6)
    elif kind=='igc':
        ring(ctx,n,p[-1],2.8,21.8,'#848d8b')
        for b in p[:4]:
            z=b['top']
            towerskin(ctx,n,b,21.7,z-10,'glass','#96aaa9',4.4,.61)
            shell(ctx,n,[(z-10,b['xy']),(z,scale(b['xy'],b['x'],b['y'],.894))],'#89a1a9')
    elif kind in ('nw1','nw2'):
        ring(ctx,n,a,2.5,21.3,'#93795e')
        if kind=='nw1':
            wings=[(1148,315,38,85,.074),(1119,276,44,26,.28)]
        else:
            wings=[(1036,244,113,26,.078),(993,302,27,85,.08),(1071,313,27,78,.08)]
        for i,(x,y,w,d,rot) in enumerate(wings):
            b={'xy':rect(x,y,w,d,rot,.75)}
            towerskin(ctx,n,b,21.2,t-i*1.45,'#555757','#bd976c',3.56,1.61,5.2)

def estate(ctx,e):
    n=e['id'];f=e['form'];p=e['pieces'];a=p[0];t=e['z']+e['height']
    if f=='elements':
        if ctx.year>=2007:ring(ctx,n,a,2.4,23.5,'#afa794')
        else:
            for u,v,w,d,r,start in [(-156,1450,91,197,.02,2000),(-204,1583,192,49,-.37,2002),(-297,1237,132,46,-.14,2003),(-164,1272,92,88,.02,2005)]:
                if ctx.year>=start:ctx.poly(n,rect(u,v,w,d,r,4),2.7,23.5,'#afa794')
        return
    if f=='vic':
        ctx.poly(n,rect(408,1147,138,52,.89,6),2,43.7,'stone')
    colors={'water':('#667c7d','#d6cdb9'),'sorrento':('#5f7479','#cac6bb'),'harbour':('#68848e','#c8c2b5'),
            'arch':('#5a727e','#b5855a'),'cullinan':('#446979','#94aaaf'),'vic':('#637878','#bfb8a8')}
    glass,frame=colors[f]
    for j,b in enumerate(p):
        x,y=b['x'],b['y']
        if f=='arch' and j in (0,1):
            # LandsD gives the roof outline over the open sky court. Clip each
            # inner edge at the jamb before adding the elevated clubhouse.
            ang=.7885
            def at(q):
                return (1 if j else -1)*((q[0]+148.6)*cos(ang)+(q[1]-1257)*sin(ang))-15.55
            outline=[]
            for A,B in edge(b['xy']):
                d,k=at(A),at(B)
                if (d>0)!=(k>0):
                    outline.append(tuple(u+(v-u)*d/(d-k) for u,v in zip(A,B)))
                if k>0:outline.append(B)
            x,y=[sum(v)/len(outline) for v in zip(*outline)]
            b=dict(b,xy=outline,x=x,y=y)
        z=t if f!='arch' or j<2 else t-(226-b['top'])
        ground=(43.5 if f=='vic' else (22.98 if ctx.year>=2007 else 2.8))
        if b['z']>ground+1:
            ring(ctx,n,b,ground,b['z'],frame,.01)
        roof=(6 if f=='water' else 9) if f!='cullinan' else 4
        towerskin(ctx,n,b,max(ground,b['z']-.1),z-roof,glass,frame,3.26,.76 if f!='sorrento' else 1.12,6.5)
        # Rooftop plant and short setback crowns follow the real floorplate.
        ring(ctx,n,b,z-roof,z-roof+.96,frame,.014)
        ring(ctx,n,b,z-roof+.96,z,glass if f=='cullinan' else frame,-.09 if f=='cullinan' else -.18)
        if f in ('harbour','sorrento','vic'):
            for edgepoint in b['xy'][::max(1,len(b['xy'])//6)]:
                ctx.cyl(n,(*edgepoint,b['z']),(*edgepoint,z-roof),.66,frame,6)
    if f=='harbour':
        # Twin bridges stitch the three offset wings into a long harbour-facing slab.
        for b,c in zip(p,p[1:]):
            for z in (74,146,208,240):
                span(ctx,n,(b['x'],b['y']),(c['x'],c['y']),12,z,z+8,glass)
    elif f=='arch':
        # The large arch below the sky clubhouse is a true void.
        rot=.7885
        for j in range(19):
            u=(j-9)*1.7
            z=182+12*sqrt(max(0,1-(u/16.2)**2))
            x,y=align(-148.6,1257,rot,u,0)
            ctx.box(n,(x,y,(z+214)/2),(1.74,21,214-z),glass,rot)
        for z in (196,205,213):
            ctx.poly(n,rect(-148.6,1257,40,22,rot,1),z,z+1.3,frame)

_BUILDERS={
    'icc':icc,'pen':peninsula,'pentower':peninsula,'terminal':terminal,'deck':terminal,'culture':culture,
    **dict.fromkeys(('marine','roundhouse','signal'),heritage),
    **dict.fromkeys(('space','art','artroof','mplus','palace','xiqu','station'),artdistrict),
    **dict.fromkeys(('elements','water','harbour','sorrento','arch','cullinan','vic'),estate),
    **dict.fromkeys(('star','ribbon','arcade','gateway','peking','langham','master','k11office','musea','igc','nw1','nw2','hkcity','chinaferry','harbourfront'),office),
}

def build(ctx):
    if ctx.shot not in ('peak','lion','tst'):return
    for e in ENTRIES:
        if ctx.visible(e['start'],e['end']):
            _BUILDERS[e['form']](ctx,e)
