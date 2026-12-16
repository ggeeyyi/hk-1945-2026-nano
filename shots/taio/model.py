"""Tai O from Sun Ki Bridge. Local axes are right, forward (325°), mPD."""
import json,math,random
from pathlib import Path
import numpy as np

DATA=json.loads(Path(__file__).with_name('sites.json').read_text())
X,Y = DATA['origin'][0]-835000, DATA['origin'][1]-817000
A=math.radians(35)
C,S=math.cos(A),math.sin(A)
WOOD=('#4c3e37','#695340','#88674e','#675348','#605348')
PAINT=('#dee1d9','#c6c2b5','#adbabf','#8eabb4','#bbc7c5','#899394','#e0ddd0')
ROOF=('metal','#a8adb0','#7f9094','#819598','#6b7b7d','#947363')
TARP=('#527477','#987054','#60859d','#6f856d','#a39b85','#466787','#a34536')
TRIM=('#c0b9a5','#829494','#e5e4da','#968670','#507685')
FOLIAGE=('#354d36','#304835','#4d653b','#44532e','#4f6634','#647b43')

def pt(x,y,z):
    return X+C*x-S*y,Y+S*x+C*y,z

def camera(ctx):
    y=4.2*ctx.u
    return pt(7.8,y,6.2),pt(7.8-55*math.tan(math.radians(1.5)),y+55,6.2-55*math.tan(math.radians(2))),27.04

# Creek banks in local coordinates.
STATIONS=(-40,0,10,24,32,53,61,73,95,116,139,147,178,194,215,244,267,290,315,354,400)
LEFT=(-10,-10,-7,-.9,.1,.4,3,-6,1,1,7,1,-4,-1,1,3,6,9,16,26,50)
RIGHT=(25,23,18,21,22,20,20,19,18,17,16,18,17,16,22,30,38,47,67,79,100)

def terrain(ctx,x,y,z):
    if ctx.shot!='taio' or not ctx.visible(1945):return z
    dx,dy=x-X,y-Y
    a,b=C*dx+S*dy,-S*dx+C*dy
    lo,hi=np.interp(b,STATIONS,LEFT),np.interp(b,STATIONS,RIGHT)
    outside=np.maximum(lo-a,a-hi)
    w=np.clip((21-outside)/13,0.,1.)*np.clip(np.minimum(b+40,400-b)/22,0.,1.)
    bed=np.minimum(z,ctx.sea-1.7+np.clip(outside-2,0.,16.)*.21)
    return z+(bed-z)*w

def box(ctx,p,size,mat,rot=0):
    ctx.box('Tai O',pt(*p),size,mat,A+rot)

def pole(ctx,p,q,r,mat,n=7,r2=None):
    ctx.cyl('Tai O',pt(*p),pt(*q),r,mat,n,r2)

def mesh(ctx,points,faces,mat,reverse=False):
    ctx.mesh('Tai O',[pt(*v) for v in points],[f[::-1] for f in faces] if reverse else faces,mat)

def bead(ctx,p,r,mat,n=7):
    ctx.sphere('Tai O',pt(*p),r,mat,n)

def lamp(ctx,xyz,watts,cool=False):
    import bpy
    from geometry import link
    name='Tai O · gangway'
    data=bpy.data.lights.new(name,'POINT')
    data.color=(.66,.83,1.) if cool else (1.,.56,.266)
    data.energy=watts
    data.shadow_soft_size=.39
    link(name,data).location=pt(*xyz)

def roof(ctx,x0,x1,y0,y1,z,rise,mat,arch):
    count=10 if arch else 2
    section=[(y0,z-.09),(y1,z-.09)]
    for i in range(count,-1,-1):
        t=i/count
        section.append((y0+t*(y1-y0),z+rise*(4*t*(1-t) if arch else 1-abs(2*t-1))))
    n=len(section)
    vs=[(x,y,h) for x in sorted((x0,x1)) for y,h in section]
    fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    fs.extend((j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n))
    mesh(ctx,vs,fs,mat)

def house(ctx,b,span,j):
    side=b['side']
    x,y0,y1,depth=span
    rng=random.Random(b['id']*100+j)
    R,pick,chance=rng.uniform,rng.choice,rng.random
    width=y1-y0-.12
    y=(y1+y0)*.5
    near=y<75
    z=b['base']+R(-.13,.18)
    top=max(b['top']+(R(-.55,.42) if y<140 else 0),z+1.98)
    gap=min(R(1.1,2.7),depth*.39)
    body=depth-gap
    eave=top-min(.4,(top-z)*.12)
    front=-R(.35,1.65)
    wall,trim,tin=pick(PAINT),pick(TRIM),pick(ROOF)

    # Local distances inland, along the channel and above deck.
    def p(d,s,h):return (x+side*d,y+s,z+h)
    def B(d,s,h,a,w,t,m): box(ctx,p(d,s,h),(a,w,t),m)
    def L(a,b,r,m,n=6,r2=None): pole(ctx,p(*a),p(*b),r,m,n,r2)
    def ball(d,s,h,r,m,n=6): bead(ctx,p(d,s,h),r,m,n)
    H=eave-z
    w=width/2
    B((front+depth)*.5,0,-.085,depth-front,width,.17,pick(WOOD))

    # Piles and cross braces
    for col in [front+.19, gap+.27, min(depth-.25,gap+4.1),depth-.27]:
        for k in (-w+.21,R(-.48,.48),w-.21):
            u,v=R(-.15,.15),R(-.1,.1)
            r=R(.087,.157)
            L((col+u,k+v,.2-z),(col,k,-.1),r,pick(WOOD),8,.82*r)
            if near and col<1.5:
                L((col+u*.8,k+v*.8,.88-z),(col+u*.53,k+v*.53,R(1.69,1.91)-z),r+.021,'#332f27',7)
        if near: B(col,0,-.22,.18,width,.18,pick(WOOD))
    if near:
        for k in (-1,1):
            L((front+.16,.2*k,-1.82),(front+.16,(w-.22)*k,-.2),.057,pick(WOOD))
            L((gap,k*w*.82,-1.78),(front+.18,k*w*.82,-.18),.058,pick(WOOD))
    B(gap+body/2,0,H/2,body,width,H,wall)
    roof(ctx,x+side*(gap-.25),x+side*(depth+.17),y-w-.033,y+w+.033,eave,top-eave,tin,chance()<.66)
    if y<112 and depth>7 and (side>0 or j%3==1):
        # Setback room
        l=body*R(.39,.69)
        l2=width*R(.58,.93)
        d=gap+l*.5+R(.65,1.65)
        h=R(.95,1.88)
        B(d,0,H+.21+h*.5,l,l2,h,pick(PAINT))
        B(d,0,H+.23+h,l+.29,l2+.16,.115,tin)
        for k in (-1,1):
            B(d-l*.5-.018,k*l2*.25,H+.21+h*.5,.05,l2*.25,h*.59,pick(('dark','glass')))

    # Windows and door
    glow = chance()<.34
    B(gap-.03,w*.51,min(1.,H*.45),.085,width*.21,min(2.,H*.9),pick(WOOD+('dark',)))
    for k in (-.63,-.21,.12):
        B(gap-.045,k*w,H*.55,.11,w*.3,H*.42,'window' if glow else pick(('glass','dark','#4e6668')))
        if near:
            B(gap-.1,k*w,H*.55,.04,.038,H*.43,trim)
            B(gap-.1,k*w,H*.58,.044,w*.33,.044,trim)
    if y>128:return
    for k in (.2,.45,.7):
        B(gap+k*body,-w-.021,H*.56,min(1.4,body*.19),.052,H*.38,'glass' if k!=.45 or not glow else 'window')
    for k in (-w+.12,.10,w-.11):
        L((front+.14,k,0),(front+.14,k,2.14),.052,pick((trim,)+WOOD))
        L((front+.14,k,2.15),(gap,k,H*.82),.039,trim)
    # Handrails skip the ladder bay.
    for h in (.23,.78,.93):
        B(front+.11,-.43,h,.069,width-1,.063,trim)
        if near:
            for k in (-1,1):B((gap+front)*.5,k*(w-.12),h,gap-front,.066,.071,trim)
    if near:
        for k in range(int((width-1)/.31)+1):
            B(front+.12,-w+.09+k*.31,.47,.043,.043,.93,trim)
        for k in range(int(H/.23)):
            B(gap+body*.5,-w-.011,k*.23,body,.03,.017,trim)
        # Landing ladder
        bo=w-.47
        base=1.07-z
        slope=R(.67,1.49)
        for k in (-.32,.32):
            L((front+.24,bo+k,.47),(front-slope,bo+k,base),.046,pick(WOOD+TRIM))
        for k in range(10):
            t=.17+.082*k
            B(front+.24-(slope+.24)*t,bo,.47+(base-.47)*t,.073,.66,.062,trim)
    if chance()<.92:
        shade=pick(TARP+ROOF)
        drop=R(.12,.57) if chance()<.73 else 1.22
        a=front-.12
        pts=[p(a,-w,2.13),p(gap,-w,H*.84),p(gap,w,H*.84),p(a,w,2.13),
             p(a-.12,w,2.13-drop),p(a-.1,-w,2.13-drop*.54),p(a-.16,.17,2.13-drop*.82)]
        mesh(ctx,pts,[(0,1,2,3),(0,3,4,6,5)],shade,side<0)
        B(a,0,2.125,.08,width,.08,trim)
    if not near:return

    # Pots, baskets and laundry
    for k in range(rng.randint(3,7)):
        d,s=R(front+.33,gap-.25),R(-w+.3,w-.83)
        r=R(.14,.28)
        if k%3:
            L((d,s,.03),(d,s,r*1.82),r*.73,pick(('#695244','#9e664e','#557689','#aeae95')),8,r)
            L((d,s,r*1.81),(d,s,r*1.87),r*.9,'#40342e',8)
            if chance()<.5:
                for m in range(5):
                    ball(d+R(-r,r),s+R(-r,r),r*R(2.1,3.1),(.11,.13,R(.12,.31)),pick(FOLIAGE))
        else:
            B(d,s,r*.64,.45,.58,r*1.28,pick(TARP))
            B(d,s,r*1.28,.48,.61,.04,pick(TRIM))
    if chance()<.74:
        L((front+.26,-w+.13,1.83),(front+.26,w-.16,1.76),.014,'dark')
        for k in range(rng.randint(3,7)):
            s=-w+.61+.53*k
            if s>w-.36:break
            size=R(.33,.76)
            B(front+.27,s,1.79-size*.5,.045,R(.25,.46),size,pick(TARP+PAINT))
    if chance()<.72:
        L((front+.29,-.48,2.29),(front+.29,-.48,1.94),.018,'dark')
        ball(front+.29,-.48,1.87,(.092,.092,.118),'light',8)
    if j in ((1,3,6,9) if side<0 else (0,2,4,7,10)):
        d,s=front-.69,-w+.12
        L((front+.15,s,1.48),(d,s,1.66),.029,'#736553')
        ball(d,s,1.61,(.164,.164,.09),'#718082',8)
        ball(d,s,1.55,(.101,.101,.081),'light',8)
        lamp(ctx,p(d,s,1.39),122 if y<31 else 76,j==(4 if side>0 else 6))
    if chance()<.7:
        d,h=gap+.3,H*.74
        B(d,-w-.22,h,.84,.38,.56,'#c9c5bc')
        L((d,-w-.4,h),(d,-w-.43,h),.22,'#74756d',10)

    if chance()<.62:
        d,s,h=gap+.33,-w+.2,H+R(1.2,3.1)
        L((d,s,H-.13),(d,s,h),.034,'metal')
        for k in range(3): B(d,s,h-.21*k,1.1,.028,.027,'metal')
    if chance()<.43:
        L((front-.2,-w,1.04-z),(front-.5,-w-.19,2.6),.045,pick(WOOD))

def boat(ctx,x,y,angle,length,paint,canopy=None,hero=False):
    """Loft the hull from transverse sections, stern to bow."""
    z=ctx.sea
    ca,sa=math.cos(angle),math.sin(angle)
    scale=length/5.8
    def p(a,b,h):return x+scale*(ca*a-sa*b),y+scale*(sa*a+ca*b),z+scale*h
    def B(a,b,h,d,w,t,m):
        box(ctx,p(a,b,h),(d*scale,w*scale,t*scale),m,angle)
    def L(u,v,r,m,n=7):pole(ctx,p(*u),p(*v),r*scale,m,n)
    def ball(a,b,h,r,m,n=8):bead(ctx,p(a,b,h),tuple(scale*v for v in r),m,n)
    sections=((-2.85,.76,.48),(-2.45,.85,.42),(-1.7,.92,.39),(-.45,.965,.38),(.55,.94,.4),
              (1.52,.81,.48),(2.1,.63,.56),(2.6,.34,.63),(2.95,.073,.71))
    ivory='#e6dec9'
    for side in (-1,1):
        vs=[]
        for b,r,h in sections:
            rise=max(0.,b-1.38)*.37
            for s,t in ((0.,-.34+rise),(.73,-.13+rise),(.94,h-.17),(1.,h-.091),(1.,h),(.89,h),(.72,.08+rise),(0.,.08+rise)):
                vs.append(p(s*r*side,b,t))
        for k,m in enumerate(('dark',paint,ivory,paint,ivory,'#94aeab','#8caaa5')):
            mesh(ctx,vs,[(i,i+8,i+9,i+1) for i in range(k,len(vs)-8,8)],m,side<0)
        mesh(ctx,vs,[tuple(range(8)),tuple(range(len(vs)-1,len(vs)-9,-1))],paint,side<0)
        for (b,r,h),(c,s,k) in zip(sections,sections[1:]):
            L((side*r,b,h),(side*s,c,k),.034,'#c0cabd')
        if hero:
            for b in (-1.45,-.15,.88):
                L((.69*side,b,.1),(.88*side,b,.38),.039,'#5d7573')
            for b in (-1.9,-.6,.63,1.45):
                B(.95*side,b,.17,.12,.13,.32,'#a19e85')
    B(0,-2.93,.43,.52,.42,.43,'#26303b')
    B(0,-3.04,.06,.24,.26,.55,'dark')
    B(0,-2.91,.68,.5,.42,.14,'#4a5660')
    for b in (-1.76,-.7,.29,1.32):B(0,b,.28,1.39,.32,.079,'#809993' if hero else '#8a6544')
    B(0,1.82,.49,.97,.42,.066,ivory)
    L((0,2.65,.63),(0,2.65,.78),.071,'metal')
    if canopy:
        for side in (-1,1):
            for b in (-2.17,.74):
                L((side*.83,b,.36),(side*.88,b,1.89),.035,'metal')
                L((side*.82,b,1.89),(side*.23,b,2.05),.026,'metal')
            L((side*.88,-2.2,1.88),(side*.88,.79,1.88),.032,'metal')
        vs=[p(a,b,2.11-.21*a*a) for b in (-2.33,-1.51,-.73,.21,.98) for a in (-.96,-.65,-.32,0,.32,.65,.96)]
        mesh(ctx,vs,[(i,i+1,i+8,i+7) for i in range(28) if i%7<6],canopy)
        for side in (-1,1):
            B(side*.943,-.67,1.86,.048,3.31,.147,canopy)
            B(side*.947,-.67,1.8,.058,3.31,.035,ivory)
        B(0,.96,1.92,1.87,.073,.097,canopy)
    if hero:
        # Helm and seated operator
        B(.35,-.07,.54,.5,.41,.74,'#d8d4bd')
        L((.32,-.18,.74),(.32,-.35,.87),.076,'#2e3430')
        L((-.22,-1.21,2.04),(-.22,-1.21,1.78),.013,'metal')
        ball(-.22,-1.21,1.76,(.064,.064,.085),'light')
        lamp(ctx,p(-.22,-1.21,1.64),12)
        jacket,navy,skin='#9a5739','#273846','#a57450'
        L((.35,-.75,.41),(.35,-.65,.85),.187,jacket,12)
        ball(.35,-.64,.86,(.238,.166,.155),jacket)
        L((.35,-.64,.94),(.35,-.62,1.1),.081,skin)
        ball(.35,-.61,1.151,(.107,.11,.151),skin,12)
        ball(.35,-.637,1.207,(.117,.103,.119),navy,10)
        ball(.35,-.56,1.251,(.141,.177,.024),'#c2b599',10)
        for side in (-1,1):
            k=.35+side*.196
            elbow=k,-.49,.66
            hand=k-.073*side,-.31,.88
            L((k,-.65,.864),elbow,.069,jacket)
            L(elbow,hand,.048,skin)
            ball(*hand,(.047,.057,.066),skin)
            knee=.35+.118*side,-.33,.4
            L((.35+.089*side,-.73,.41),knee,.096,navy)
            L(knee,(knee[0],-.39,.14),.08,navy)
        B(-.37,.73,.33,.52,.51,.38,'#9da897')
        B(-.37,.73,.54,.56,.55,.077,ivory)
    elif y<80:
        shore=float(np.interp(y,STATIONS,RIGHT if x>10 else LEFT))
        pole(ctx,p(0,2.66,.76),(shore,y,3.44),.017,'#a29980',5)
        ball(-.27,-1.61,.45,(.28,.31,.22),paint)
        B(.23,.68,.39,.47,.56,.38,'#8d7560')

def craft(ctx):
    # The moving launch and its wake are added separately in stage2.
    for berth in [
        (16.42,24.7,2.71,4.9,'#277465'),
        (16.71,33.3,1.39,5.2,'#335885'),
        (16.67,36.35,1.43,5.7,'#40688c'),
        (15.25,42.4,1.34,5.2,'#915442'),
        (15.29,48.24,1.54,6.05,'#c1a469','#3e6089'),
        (3.18,51.9,-1.22,5.42,'#345981'),
        (7.02,61.44,-1.64,5.9,'#435f81','#867157'),
        (16.35,64.62,1.49,5.1,'#34726e'),
        (15.32,73.3,1.56,5.15,'#264268'),
        (14.21,84.25,1.34,5.2,'#533b35'),
        (3.83,97.21,-1.2,5.2,'#39636f'),
        (13.6,115.23,1.3,4.6,'#f7f2dd')]:
        boat(ctx,*berth)

def village(ctx):
    # Block lengths are cm. Rings start at an absolute point, then give edge vectors.
    # Stilt rows share a bank, floor and starting station. Each span gives
    # the frontage x, width along the creek and optional depth (default 16 m).
    for ident,year,height,*row,plan in DATA['blocks']:
        if not ctx.visible(year):continue
        top=height/100
        if row:
            side,base,start=row
            block=dict(id=ident,side=side,base=base/100,top=top)
            for i,(x,width,*depth) in enumerate(plan):
                span=x/100,start/100,(start+width)/100,depth[0]/100 if depth else 16.
                house(ctx,block,span,i)
                start+=width
            continue

        ring=(np.cumsum(plan,axis=0)/100).tolist()
        xy=[pt(x,y,0)[:2] for x,y in ring]
        pick=random.Random(ident).choice
        ctx.poly('Tai O houses',xy,.8,top,pick(PAINT))
        ctx.poly('Tai O houses',xy,top,top+.13,pick(ROOF))
        p,q=max(zip(ring,ring[1:]+ring[:1]),key=lambda edge:math.dist(*edge))
        d=math.dist(p,q)
        if d<2.2:continue
        a=math.atan2(q[1]-p[1],q[0]-p[0])
        n=round(d/2)
        for i in range(n):
            f=(i+.5)/n
            box(ctx,((1-f)*p[0]+f*q[0],(1-f)*p[1]+f*q[1],top-.98),(1.09,.09,.94),'glass',a)

    for side,data in [(-1,LEFT),(1,RIGHT)]:
        previous=None
        R=random.Random(1000+side).uniform
        for y in (13,32,50,68,91,111,135,160):
            x=float(np.interp(y,STATIONS,data))+side*R(2,6)
            top=R(8.13,10.18)
            pole(ctx,(x,y,1),(x,y,top),.064,'#685f55')
            box(ctx,(x,y,top-.17),(1.3,.11,.09),'#524d45')
            if previous:
                x0,y0,z0=previous
                for offset in (-.37,.29):
                    pts=[pt(x0+(x-x0)*f+offset,y0+(y-y0)*f,z0+(top-z0)*f-.16-2.1*f*(1-f))
                         for f in (i/8 for i in range(9))]
                    ctx.line('Tai O service',pts,.018,'#373732',5)
            previous=x,y,top

def bridge(ctx):
    (x0,y0),(x1,y1)=DATA['bridge']
    dx,dy=x1-x0,y1-y0
    a=math.atan2(dy,dx)
    D=math.hypot(dx,dy)
    def base(t,y,z):return x0+dx*t-y*math.sin(a),y0+dy*t+y*math.cos(a),z
    box(ctx,base(.5,0,5.32),(D,3.45,.49),'concrete',a)
    for t in (.04,.315,.67,.96):
        pole(ctx,base(t,0,-1.),base(t,0,5.22),.83,'concrete',9)
    for y in (-1.6,1.6):
        for i in range(28):pole(ctx,base(i/27,y,5.5),base(i/27,y,6.8),.061,'metal')
        for z in (5.8,6.22,6.79):box(ctx,base(.5,y,z),(D,.09,.09),'metal',a)
