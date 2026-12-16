"""Ma Wan Channel at dusk. Units are metres. Models are built once per shot."""
from copy import copy
from math import atan2, cos, sin, pi, hypot, tan, radians
from random import Random
import bpy
import numpy as np
from shots.tsing import model as site
from geometry import link
from look import atmosphere, material, rgb

def camera(ctx):
    h=112.+18.*ctx.u
    yaw=radians(218.)
    return ((-8606.,7245.,h),
            (-8606.+1000.*sin(yaw),7245.+1000.*cos(yaw),h-1000.*tan(radians(4.5))),
            22.5)
terrain = site.terrain
ONE = (1., 1., 1.)


def key(c,ob,fn):
    c.key_object(ob,fn)
    # Blender 4.5 legacy fcurves can leave an unassigned action slot.
    a=ob.animation_data
    if a and a.action and a.action_slot is None and len(a.action.slots)==1:
        a.action_slot=a.action.slots[0]


def finish(c, title, paint, roughness, metal=0., glow=0., cement=False, foliage=False):
    from look import G
    m=bpy.data.materials.new('Ma Wan · '+title)
    m.use_nodes=True
    g=G(m)
    p=m.node_tree.nodes.get('Principled BSDF')
    col=rgb(paint)
    m.diffuse_color=col
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=roughness
    p.inputs['Base Color'].default_value=col
    if glow:
        p.inputs['Emission Color'].default_value=col
        p.inputs['Emission Strength'].default_value=glow
    else:
        coord=g.node('TexCoord').outputs['Object']
        n=g.noise(coord, .38 if cement else 1.5, 4)
        low=.62 if cement else .48 if foliage else .78
        base=g.mix(tuple(t*low for t in col[:3])+(1.,),tuple(t*1.35 for t in col[:3])+(1.,),n)
        if cement:
            # Vertical accumulation and water runoff under crossheads.
            streak=g.node('VectorMath')
            streak.operation='MULTIPLY'
            g.feed(coord,streak.inputs[0])
            streak.inputs[1].default_value=(1.2,1.2,.067)
            runs=g.noise(streak.outputs[0],1.4,4)
            tint=g.ramp(runs,[(.24,'4a463f'),(.48,'efe9df'),(.76,'ffffff')])
            base=g.mix(base,tint,.58,'MULTIPLY')
            base=g.mix(base,rgb('766859'),g.fn('MULTIPLY',g.fn('MAXIMUM',0,g.fn('SUBTRACT',.46,g.noise(coord,.051,4))),1.08))
        g.feed(base,p.inputs['Base Color'])
        g.feed(g.fn('ADD',roughness-.11,g.fn('MULTIPLY',n,.22)),p.inputs['Roughness'])
        bump=g.node('Bump')
        bump.inputs['Strength'].default_value=.32 if cement else .54 if foliage else .12
        bump.inputs['Distance'].default_value=.025 if cement else .82 if foliage else .008
        g.feed(g.noise(coord,5.5 if cement else 1.0,3),bump.inputs['Height'])
        g.feed(bump.outputs[0],p.inputs['Normal'])
    atmosphere(c,g,p)
    return m


def collect(c):
    b=copy(c)
    b.parts={}
    return b


def solid(c,name,b,bevel=0,segments=1):
    verts=[];faces=[];indices=[];mats=[]
    for key,(v,f) in b.parts.items():
        start=len(verts)
        verts.extend(v)
        faces.extend(tuple(i+start for i in face) for face in f)
        indices.extend([len(mats)]*len(f))
        mats.append(key if isinstance(key,bpy.types.Material) else material(c,key))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    for m in mats: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',np.asarray(indices,dtype='i'))
    mesh.update()
    obj=link(name,mesh)
    if bevel:
        mod=obj.modifiers.new('Rolled or cast edge','BEVEL')
        mod.limit_method='ANGLE'
        mod.angle_limit=.54
        mod.width=bevel
        mod.segments=segments
        mod.harden_normals=True
    return obj


def bridge(c,ma):
    # Separate the anchorages and primary towers for large real bevel widths.
    core=collect(c)
    b=collect(c)
    def dispatch(name,v,f,m):
        if name in ('TMB | tapered shaft','TMB | tower crosshead','TMB | caissons',
                    'TMB | saddle plinth','TMB | cable intake','TMB | anchorage',
                    'TMB | side span pier','TMB | saddle housing'):
            core.mesh(name,v,f,ma['cast'] if m==site.CAST else ma['base'])
            return
        if name.endswith('luminaire'): m=ma['road']
        elif name.endswith('beacon'): m=ma['red']
        elif name.endswith(('main cable','hanger','taper fairing','stainless lip','cable band')):
            m=ma['wire'] if 'hanger' in name or 'main cable' in name else ma['steel']
        c.mesh(name,v,f,m)
    b.mesh=dispatch
    site.build(b)
    solid(c,'Tsing Ma | chamfered towers, pylons and anchorages',core,.16,3)
    p=site.Alignment(c,'tmb')
    # Interleave at half the pitch of the existing columns. The optic points down.
    for sign in (-1,1):
        for i in range(60):
            u=-1183.5+27.+36.*i
            z=site.profile(u)
            v=sign*13.35
            c.cyl('TMB | lamp column',p(u,v,z),p(u,v,z+10.4),.119,ma['steel'],n=6,r2=.084)
            c.cyl('TMB | lamp arm',p(u,v,z+10.34),p(u,v-sign*1.9,z+11.2),.089,ma['steel'],n=5)
            p.box('TMB | lamp shade',u,v-sign*2.02,z+11.38,.56,1.19,.10,ma['steel'])
            p.box('TMB | lamp lens',u,v-sign*2.02,z+11.18,.48,1.06,.28,ma['road'])
    for s in (-688.5,688.5):
        for offset in (-20,20):
            for j in range(1,47):
                h=6.25+4.15*j
                length=18-(h-8.5)*9/192.3
                # Dark and light arrises make the lift joint legible at grazing angles.
                p.pier('TMB | lift joint',s,offset,[(h,length+.096,6.072,2.95),
                       (h+.10,length+.096,6.072,2.95)],'#8d877c',6)
            for z in (107.3,151.9,192.):
                p.box('TMB | access hatch',s+(.5*(18-(z-8.5)*9/192.3)),offset,z+.6,.23,1.32,2.34,'#817d75')
                p.box('TMB | crosshead lamp',s+3.2,offset*.72,z+5.1,.46,.49,.35,ma['amber'])
            p.box('TMB | aviation light',s+2.3,offset,208.6,.8,.8,.72,ma['red'])
        for z in (33,107.3,151.9,192):
            for v in (-13,13):
                p.box('TMB | service beacon',s+3.,v,z+4.9,.5,.48,.42,ma['amber'])
        for v in (-13.2,13.2):
            for du in (-12.,12.):
                p.box('TMB | expansion joint',s+du,v*.58,site.profile(s+du)+.026,.36,11.7,.06,'#353638')
    for sign in (-1,1):
        for i in range(-64,54):
            u=i*18.
            if abs(abs(u)-688.5)<8:continue
            z=site.profile(u)
            for j in range(6):
                t=u+3*j
                p.box('TMB | parapet post',t,sign*13.15,site.profile(t)+1.11,.13,.15,.45,ma['steel'])
            if i%2==0:
                p.box('TMB | edge reflector',u,sign*13.26,z+1.3,.28,.18,.23,ma['amber'])
            if -57<=i<38:
                for j in (-1,1):
                    y=18*sign
                    c.cyl('TMB | hanger thimble',p(u+j*.37,y,z-2.22),p(u,y,z+.9),.079,ma['steel'],n=6)
    # Aviation/airfield aids and bridge lights stay at the real surveyed distances.
    for year,ends in site.DATA['strip']:
        if not c.visible(year):continue
        (x,y),(a,d)=ends
        ux,uy=(a-x)/3800,(d-y)/3800
        for n in range(-12,64):
            for v in (-29,29):
                c.sphere('HKIA | edge light',(a-ux*n*60.-uy*v,d-uy*n*60.+ux*v,9.2),
                         (1.25,1.25,.66),ma['air'] if n>=0 else ma['amber'],n=6)
    for road in site.DATA['hzmb'][::2]:
        for (x,y),(a,d) in zip(road,road[1:]):
            for u in np.arange(0,hypot(a-x,d-y),88)/hypot(a-x,d-y):
                tx=x+u*(a-x); ty=y+u*(d-y)
                c.box('HKLR | lamp',(tx,ty,25.+11.*max(0.,1.-abs(tx+29000.)/2200.)),(1.5,1.5,.85),ma['amber'])
    return p


def vehicle(c,ma,rng,idx,kind):
    b=collect(c)
    paint=rng.choice(('#9aabb2','#bcb9b0','#dcdad4','#394551','#22343d','#773d34','#626b6a','#7e8483'))
    L,W,H={'car':(4.6,1.83,1.54),'coach':(11.8,2.53,4.15),'truck':(13.1,2.52,4.0)}[kind]
    def box(pos,size,m): b.box('body',pos,size,m)
    box((0,0,.66),(L,W,.77),paint)
    if kind=='car':
        box((-.21,0,1.18),(L*.61,W*.9,.47),ma['glass'])
        box((-.20,0,1.448),(L*.51,W*.84,.13),paint)
        box((.13,0,1.24),(.13,W*.92,.47),paint)
    elif kind=='truck':
        box((L*.41,0,1.9),(L*.18,W,2.56),'#d8d8d2')
        box((L*.43,0,2.56),(L*.146,W+.014,.88),ma['glass'])
        box((-L*.105,0,2.49),(L*.785,W,H-1.02),rng.choice(('#9a5842','#8b9291','#485c70','#576d5d','#cdb589')))
    else:
        box((0,0,2.14),(L,W,3.65),rng.choice(('#b99c67','#c4b592','#a14936')))
        for z in (1.62,3.18):
            box((0,0,z),(L+.02,W+.03,.96),ma['glass'])
        box((0,0,4.06),(L-.16,W-.07,.18),'#d6cfbc')
        box((-2,0,4.23),(2.1,1.6,.28),paint)
    for sign in (-1,1):
        ty=.32 if kind=='car' else .49
        for dx in (-L*.31,L*.31):
            b.cyl('tyre',(dx,.5*sign*W,ty),(dx,sign*(.5*W-.31),ty),ty,'#232529',n=8)
        for dx,m in [(1,ma['head']),(-1,ma['red'])]:
            box((dx*(L/2+.02),.38*sign*W,.68),(.11,.34,.22),m)
    return solid(c,'Route 8 | '+kind+str(idx),b,.055)


def traffic(c,p,ma):
    rng=Random(198004)
    count=0
    for sign in (-1,1):
        for lane in range(3):
            # Left-hand traffic. A constant speed in each lane preserves headways.
            speed=sign*(25.9-3.6*lane+rng.uniform(-.8,.8))
            v=sign*(4.17+3.38*lane)
            x=-1090+rng.uniform(20,110)
            while x<878:
                if not (-1172<x-abs(speed)*3.5 and x+abs(speed)*3.5<963):break
                q=rng.random()
                kind='car' if lane==0 or q<.66 else ('truck' if q<.9 else 'coach')
                ob=vehicle(c,ma,rng,count,kind)
                def path(f,x=x,v=v,speed=speed,sign=sign):
                    u=x+speed*((f-6630.5)/60.)
                    slope=sign*(2.-8.*u/688.5)/688.5
                    return p(u,v,site.profile(u)+.045),(0.,-slope,p.a+(pi if sign<0 else 0.)),ONE
                key(c,ob,path)
                count+=1
                x+=rng.uniform(51.,161.) if lane else rng.uniform(82.,184.)
    c.stats['tsing_vehicles']=count


def vessel(c,p,ma,idx,station,offset,length,beam,speed,turn,cargo):
    b=collect(c)
    rng=Random(2530+idx)
    L,B=length,beam
    H=4.5 if cargo else 1.62
    def box(pos,size,m):b.box('deck',pos,size,m)
    def pole(a,d,r,m):b.cyl('mast',a,d,r,m,n=7)
    hull=[]
    for x,w,dh in [(-.499,.73,.07),(-.465,.95,0),(-.34,1,0),(.23,1,0),(.34,.84,.06),(.44,.54,.18),(.49,.2,.32),(.5,.028,.38)]:
        hull.append([(x*L,.5*B*w*t,H*(z+dh*max(0,z))) for t,z in [
            (-.69,-.7),(.69,-.7),(.91,-.13),(1,.86),(.96,1),(-.96,1),(-1,.86),(-.91,-.13)]])
    site.sweep(b,'ship | hull',hull,'#263b48' if cargo else '#e3dbcc')
    for side in (-1,1):
        for band,m in ((3,'#985041' if cargo else '#20405b'),(4,'#e6d6b5')):
            b.line('sheer',[r[band if side==1 else 9-band] for r in hull],.14 if cargo else .081,m,n=6)
    if cargo:
        # Three banks of containers. Maintain aisles and a clear aft deck.
        colors=('#a05441','#adada0','#35646a','#516784','#bea461','#7e493c','#8c3c31')
        for k in range(5):
            x=(-.233+k*.126)*L
            for j in range(-2,3):
                y=j*2.58
                for level in range(rng.randint(1,3)):
                    h=H+1.29+level*2.61
                    box((x,y,h),(L*.118,2.42,2.54),rng.choice(colors))
                    if j in (-2,2):
                        for u in (-1,1):
                            box((x+.055*L*u,y+1.19*(1 if j>0 else -1),h),
                                (.13,.14,2.5),'#716963')
        deck_x=-L*.383
        box((deck_x,0,H+3.1),(.102*L,.73*B,6.2),'#e4ddcb')
        box((deck_x,0,H+6.92),(.107*L,.97*B,1.5),ma['glass'])
        box((deck_x,0,H+7.87),(.114*L,B,.46),'#d2c8b0')
        box((-.462*L,0,H+4.8),(3.2,.28*B,9.6),'#a26e45')
        box((-.462*L,0,H+9.94),(3.2,.28*B,.75),'#29363b')
        for y in (-.45*B,.45*B):
            box((deck_x,y,H+5.),(4.9,1.9,1.1),'#c36329')
        for x in (deck_x,.411*L):
            pole((x,0,H),(x,0,H+14),.17,'#aaa393')
            pole((x,-2.3,H+12),(x,2.3,H+12),.12,'#c9c9be')
            box((x,0,H+14),(.42,.42,.51),ma['head'])
    else:
        box((-.04*L,0,H+.75),(.56*L,.75*B,1.5),ma['glass'])
        box((-.04*L,0,H+1.64),(.59*L,.81*B,.32),'#c7c8b9')
        box((.08*L,0,H+2.3),(.24*L,.53*B,1.15),ma['glass'])
        box((.08*L,0,H+2.95),(.27*L,.59*B,.21),'#f1e9db')
        pole((.05*L,0,H+3.),(.05*L,0,H+5.3),.09,'#908a7b')
        for t in range(6):
            box(((-.285+.094*t)*L,0,H+.7),(.12,.77*B,1.5),'#d7d4c7')
        for side in (-1,1):box((.1*L,side*.29*B,H+2.8),(.25,.25,.22),ma['red' if side>0 else 'green'])
    craft=solid(c,'Shipping | '+str(idx),b,.08,2)
    # Narrow, ragged V-wakes attached to sea datum, independent of vessel roll.
    foam=collect(c)
    tail=min(135.,speed*12.)
    for side in (-1,1):
        for lane in range(4):
            v=[]; quads=[]
            for j in range(58):
                t=j/57
                x=L*.37-t*(.95*L+tail)
                amp=(1.-t)**.84
                y=side*(B*.44+(L*.37-x)*(.065+.047*lane)+rng.uniform(-.35,.35))
                dy=amp*rng.uniform(.14,1.2)
                h=rng.uniform(.034,.13)
                v.extend([(x,y-dy,h),(x,y+dy,h)])
                if j and rng.random()>.08+t*.35:quads.append((2*j-2,2*j-1,2*j+1,2*j))
            foam.mesh('wake',v,quads,ma['foam'] if lane==0 else ma['wash'])
    wash=solid(c,'Wake | '+str(idx),foam)
    def motion(f,hull=True):
        t=(f-6630.5)/60.
        x,y,z=p(station+speed*t*cos(turn),offset+speed*t*sin(turn),c.sea)
        wave=.85*t+idx
        return ((x,y,z+.087*sin(wave)),(.012*sin(wave*1.12),.004*cos(wave),p.a+turn),ONE) if hull else ((x,y,z),(0.,0.,p.a+turn),ONE)
    key(c,craft,motion)
    key(c,wash,lambda f:motion(f,False))


def jet(c,ma):
    # Small distant silhouette on extended southern runway centre line.
    b=collect(c)
    (ax,ay),(x,y)=site.DATA['strip'][0][1]
    yaw=atan2(ay-y,ax-x)
    b.sphere('fuselage',(0,0,0),(33,3.3,3.2),'#c9c7bb',n=18)
    for side in (-1,1):
        b.poly('wing',[(5,0),(-8,31*side),(-12,31*side),(-5,0)],-.8,.24,'#bdc3c2')
        b.poly('tail',[(-21,0),(-28,13*side),(-31,13*side),(-26,0)],2.,2.7,'#abb3b3')
        b.cyl('engine',(5,side*10,-2),(-2,side*10,-2),1.7,'#838681',n=12)
        b.sphere('navigation',(-9,31*side,0),(.6,.6,.5),ma['red' if side>0 else 'green'],n=8)
    b.mesh('fin',[(-20,-.3,1),(-28,-.3,12),(-32,-.3,12),(-31,-.3,1),
                  (-20,.3,1),(-28,.3,12),(-32,.3,12),(-31,.3,1)],
            [(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3),(3,7,4,0),(1,5,6,2)],'#435951')
    obj=solid(c,'Chek Lap Kok | approach',b,.16)
    def trajectory(f):
        d=8400.-74.*(f-6630.5)/60.
        return (x-d*cos(yaw),y-d*sin(yaw),25.+d*tan(radians(3.))),(0,-.036,yaw),ONE
    key(c,obj,trajectory)


def vegetation(c):
    rng=Random(7951)
    b=collect(c)
    leaves=[finish(c,'Foliage '+str(i),col,.87,foliage=True) for i,col in enumerate(
            ('#434f34','#66733a','#2c4934','#535b32','#405531','#6f7041'))]
    bark=finish(c,'Bark','#594a37',.87)
    def canopy(x,y,h,r,near):
        n=9 if near else 6
        rot=rng.random()*6.28
        shape=rng.uniform(.65,1.33)
        vv=[(x,y,h-.37*r)]
        ff=[]
        for i,(alt,rad) in enumerate(((.1,.93),(.57,.76))):
            for j in range(n):
                a=j*2*pi/n+rot+i*.25
                u=r*rad*rng.uniform(.73,1.29)
                vv.append((x+u*cos(a),y+u*sin(a)*shape,h+r*(alt+rng.uniform(-.18,.18))))
        vv.append((x+.18*r*cos(rot),y+.15*r*sin(rot),h+.91*r))
        for j in range(n):
            a=j+1; d=(j+1)%n+1
            ff.extend([(0,d,a),(a,d,d+n,a+n),(a+n,d+n,2*n+1)])
        b.mesh('canopy',vv,ff,rng.choice(leaves))
    # Keep the tower yard, service roads, and stone revetment clear.
    sh=np.array(site.DATA['shore'])
    access=[(a,d) for pp in site.DATA['access'] for a,d in zip(pp,pp[1:])]
    def clear(x,y):
        for (ax,ay),(bx,by) in access:
            u=bx-ax; v=by-ay
            t=max(0,min(1,((x-ax)*u+(y-ay)*v)/(u*u+v*v)))
            if hypot(x-ax-u*t,y-ay-v*t)<7.:return False
        return True
    for k in range(420):
        y=rng.uniform(6585,6990)
        x=np.interp(y,sh[:,1],sh[:,0])+rng.uniform(22.,64.)
        if x>-8580 or 6715<y<6810 or not clear(x,y):continue
        r=rng.uniform(.8,3.6)
        if rng.random()<.3:r*=1.32
        h=5.+r*1.1
        b.cyl('trunk',(x,y,4.1),(x+.18,y-.08,h+.26*r),max(.08,r*.076),bark,n=6,r2=.1)
        for j in range(7):
            a=j*2.4
            canopy(x+.58*r*cos(a),y+.58*r*sin(a),h+rng.uniform(-.29,.52)*r,r*rng.uniform(.45,.84),True)
    # Use the bridge-removed terrain and the actual local hill crests.
    from geometry import ROOT
    dem=np.load(ROOT/'assets/terrain/dem.npz')['z']
    for k in range(7600):
        x=rng.uniform(-12700,-10175)
        y=rng.uniform(4820,6410)
        j=round((y+17000)/10)
        i=round((x+35000)/10)
        h=float(dem[j,i])
        if h<12 or h>180 or abs(y-6559.85-(x+9323.5)*.30)<41:continue
        if abs(y-5790.-(x+11232)*.70)<46:continue
        if (sin(x*.037)+cos(y*.065))*1.3+rng.random()<-1.:continue
        r=rng.uniform(3.,7.)
        canopy(x,y,h+.16*r,r,False)
    obj=solid(c,'Ma Wan | exposed broadleaf and scrub',b)
    obj.data.polygons.foreach_set('use_smooth',np.ones(len(obj.data.polygons),dtype=bool))
    c.stats['tsing_canopy_faces']=len(obj.data.polygons)
    # Plant in stands, leaving the access tracks and the tower footing clear.
    b=collect(c)
    rng=Random(71684)
    for gx,gy,radius,N in [(-8615,6863,17,25),(-8595,6898,21,32),
                          (-8641,6926,27,42),(-8615,6982,35,74),
                          (-8673,6962,22,32),(-8623,6821,9,11),
                          (-8593,6850,16,19),(-8647,7040,14,18)]:
        for j in range(N):
            phase=rng.uniform(0,2*pi)
            d=radius*rng.random()**.5
            x=gx+d*cos(phase)
            y=gy+d*sin(phase)
            if x<np.interp(y,sh[:,1],sh[:,0])+20. or not clear(x,y):continue
            if abs(x+8664)<29 and y<6816:continue
            if x>-8565:continue
            r=rng.uniform(1.,3.75) if j%5 else rng.uniform(3.4,5.2)
            h=5.+r*rng.uniform(.85,1.48)
            b.cyl('trunk',(x,y,3.9),(x+.28,y-.24,h+.23*r),r*.072,bark,n=6,r2=.095)
            for k in range(8):
                a=k*2.4+phase
                canopy(x+.58*r*cos(a),y+.55*r*sin(a),h+rng.uniform(-.32,.55)*r,r*rng.uniform(.44,.83),True)
    groves=solid(c,'Tsing Yi | apron shrub groups',b)
    groves.data.polygons.foreach_set('use_smooth',np.ones(len(groves.data.polygons),dtype=bool))
    c.stats['tsing_canopy_faces']+=len(groves.data.polygons)
    # Broken riprap and low masses where road and grass meet.
    for j in range(510):
        y=rng.uniform(6784.,7010.)
        sx=float(np.interp(y,sh[:,1],sh[:,0]))
        d=rng.uniform(-1.15,6.)
        rr=rng.uniform(.35,.90)
        c.sphere('Breakwater | exposed stone',(sx+d,y,1.19+.49*d),
                 (rr,rr*.82,.6*rr),rng.choice(('#645b50','#897869','#827569')),n=6)
    b=collect(c)
    for k in range(9):
        y0=rng.uniform(6790.,7000.)
        for j in range(13):
            y=y0+rng.uniform(-6.,6.)
            x=float(np.interp(y,sh[:,1],sh[:,0]))+rng.uniform(15.5,19.)
            if clear(x,y):canopy(x,y,5.35,rng.uniform(.61,1.46),True)
    if b.parts:
        verge=solid(c,'Tsing Yi | verge',b)
        verge.data.polygons.foreach_set('use_smooth',np.ones(len(verge.data.polygons),dtype=bool))


def build(ctx):
    if not ctx.visible(1997):return
    ma={name:finish(ctx,name,col,r,m,g,cement=name in ('cast','base')) for name,col,r,m,g in [
        ('cast','#d2ccbb',.78,0,0),('base','#b8b0a3',.84,0,0),
        ('steel','#b7b9b8',.33,.84,0),('wire','#999991',.46,.39,0),('glass','#273943',.22,.36,0),
        ('head','#ffe1b1',.26,0,5.2),('red','#ff4930',.29,0,4.6),('green','#69c591',.28,0,3.4),
        ('air','#fff0bb',.36,0,16.),('amber','#ffbf69',.26,0,6.),
        ('foam','#b9c7c5',.64,0,0),('wash','#788f8b',.43,0,0)]}
    ma['road']=finish(ctx,'Deck lamps','#ffcf91',.35,0,9.)
    power=ma['road'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    @ctx.on_frame
    def settle(c):
        u=max(0.,min(1.,(3.-c.alt)/3.))
        power.default_value=9.+21.*u*u*(3.-2.*u)
    settle(ctx)
    p=bridge(ctx,ma)
    traffic(ctx,p,ma)
    vessel(ctx,p,ma,1,230.,233.,103.,17.,5.35,1.50,True)
    vessel(ctx,p,ma,2,493.,190.,23.,6.,10.1,-1.48,False)
    vessel(ctx,p,ma,3,15.,-1350.,136.,19.,4.1,1.37,True)
    if ctx.visible(1998):jet(ctx,ma)
    vegetation(ctx)
