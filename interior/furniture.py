"""Furniture library. Convention: item centred on x=0, back on y=0, front faces -Y, floor at z=0."""
import math, random
from geo import *
def legs(g,x0,y0,x1,y1,h,m,t=.045,i=.03):
    for x in(x0+i,x1-i-t):
        for y in(y0+i,y1-i-t): g.box(x,y,0,x+t,y+t,h,m)
def pillow(g,x,y,z,w,h,m,t=.14,tilt=68,rot=0):
    with g.push(tr(x,y,z),rz(rot),rx(tilt)): g.rbox(-w/2,0,-t/2,w/2,h,t/2,.09,m,rzv=t/2)
def sofa(g,w,d,n,m,cu,leg='Teak'):
    g.rbox(-w/2+.02,-d+.015,.12,w/2-.02,-.02,.30,.04,m)
    for s in(-1,1): g.rbox(s*w/2 if s<0 else w/2-.16,-d,.125,-w/2+.16 if s<0 else w/2,-.01,.62,.05,m)
    g.rbox(-w/2+.10,-.22,.25,w/2-.10,0,.80,.06,m)
    iw=(w-.34)/n
    for i in range(n):
        x=-w/2+.17+i*iw
        g.rbox(x+.006,-d-.02,.30,x+iw-.006,-.2,.46,.05,m)
        with g.push(tr(0,-.21,.45),rx(-10)): g.rbox(x+.01,-.16,0,x+iw-.01,0,.42,.06,m)
    for i,(x,c) in enumerate(((-w/2+.42,cu[0]),(w/2-.42,cu[-1]))): pillow(g,x,-.50,.47,.44,.44,c,rot=(-12,12)[i])
    legs(g,-w/2,-d,w/2,0,.13,leg,.05,.06)
def armchair(g,m,w=.74):
    d=.78
    g.rbox(-w/2+.07,-d+.04,.28,w/2-.07,-.10,.44,.05,m)
    with g.push(tr(0,-.10,.40),rx(-12)): g.rbox(-w/2+.08,-.13,0,w/2-.08,0,.48,.05,m)
    for s in(-1,1):
        x=s*(w/2-.03)
        for y in(-d+.06,-.08): g.box(x-.022,y-.022,0,x+.022,y+.022,.60,'Teak')
        g.box(x-.03,-d+.02,.60,x+.03,-.02,.635,'Teak'); g.box(x-.015,-d+.08,.24,x+.015,-.10,.28,'Teak')
    pillow(g,0,-.40,.46,.4,.36,'Fabric mustard')
def coffee_rect(g,w,d,top='Marble white',base='Teak'):
    g.box(-w/2,-d/2,.36,w/2,d/2,.40,top); g.box(-w/2+.06,-d/2+.06,.12,w/2-.06,d/2-.06,.15,base)
    for x in(-w/2+.04,w/2-.09):
        for y in(-d/2+.04,d/2-.09): g.box(x,y,0,x+.05,y+.05,.36,base)
    g.box(-.22,-.10,.401,.06,.10,.43,'Fabric rust'); g.box(-.20,-.09,.431,.05,.09,.455,'Fabric white'); g.lathe(w/4,.02,[(.05,.401),(.085,.44),(.05,.52),(.035,.56)],'Ceramic white',16)
def coffee_round(g,r,h=.38):
    g.lathe(0,0,[(r*.55,0),(r*.38,.05),(r*.30,h*.5),(r*.45,h-.04)],'Teak',24); g.cyl(0,0,h-.035,h,r,'Marble white',36)
    g.lathe(.05,.05,[(.06,h),(.11,h+.03),(.13,h+.06)],'Brass',18)
def side_table(g,r=.22,h=.5):
    g.cyl(0,0,0,.02,r*.7,'Brass',24); g.cyl(0,0,.02,h-.02,.018,'Brass',10); g.cyl(0,0,h-.02,h,r,'Teak',28)
def lamp_table(g,z=0):
    g.lathe(0,0,[(.07,z),(.085,z+.06),(.05,z+.16),(.015,z+.22),(.012,z+.27)],'Ceramic green',18); g.lathe(0,0,[(.15,z+.25),(.11,z+.45)],'Lamp glow',22)
def lamp_floor(g):
    g.cyl(0,0,0,.025,.15,'Brass',24); g.cyl(0,0,.025,1.35,.012,'Brass',8); g.lathe(0,0,[(.21,1.30),(.16,1.62)],'Lamp glow',26)
def tv(g,w,z):
    h=w*.5625; g.box(-w/2,-.06,z,w/2,-.02,z+h,'Black gloss')
def tv_console(g,w,d=.42,h=.42,wood='Teak',z=.12):
    g.box(-w/2,-d,z,w/2,0,z+h,wood); n=max(2,round(w/.6)); dw=w/n
    for i in range(n): g.box(-w/2+i*dw+.008,-d-.018,z+.012,-w/2+(i+1)*dw-.008,-d-.0005,z+h-.012,'Laminate cream' if i%2 else wood)
    g.box(-w/2+.05,-d+.06,0,w/2-.05,-.04,z-.0005,'Black matt')
    g.lathe(-w/2+.18,-d/2,[(.05,z+h),(.09,z+h+.08),(.04,z+h+.2),(.05,z+h+.24)],'Ceramic green',18)
def slat_panel(g,w,h,back='Walnut',slat='Teak',pitch=.075):
    g.box(-w/2,-.02,.0,w/2,0,h,back); n=int(w/pitch); p=w/n
    for i in range(n): x=-w/2+(i+.5)*p; g.box(x-.018,-.05,0,x+.018,-.0205,h,slat,skip='b')
def bed(g,w,l,duvet,throw,hb='Teak',hbf='Fabric cream',hbh=1.12):
    g.box(-w/2-.04,-l,.10,w/2+.04,-.08,.32,hb); g.box(-w/2+.06,-l+.10,0,w/2-.06,-.2,.0995,'Black matt')
    g.box(-w/2-.08,-.08,0,w/2+.08,0,hbh,hb)
    n=4; pw=(w+.04)/n
    for i in range(n): g.rbox(-w/2-.02+i*pw+.005,-.135,.42,-w/2-.02+(i+1)*pw-.005,-.081,hbh-.05,.03,hbf,rzv=.03)
    g.rbox(-w/2+.01,-l+.03,.32,w/2-.01,-.10,.52,.06,'Fabric white')
    g.rbox(-w/2-.025,-l-.005,.30,w/2+.025,-.72,.565,.06,duvet); g.rbox(-w/2-.03,-.86,.31,w/2+.03,-.62,.585,.05,'Fabric white')
    g.rbox(-w/2-.035,-l+.12,.29,w/2+.035,-l+.62,.582,.05,throw)
    for s in(-1,1):
        pillow(g,s*w/4,-.42,.56,w/2-.12,.44,'Fabric white',t=.17,tilt=56); pillow(g,s*w/4,-.60,.57,.46,.40,duvet,t=.15,tilt=58)
    pillow(g,0,-.76,.58,.50,.30,throw,t=.13,tilt=56)
def nightstand(g,w=.46,d=.42):
    g.box(-w/2,-d,.12,w/2,0,.50,'Teak'); 
    for z in(.135,.32): g.box(-w/2+.012,-d-.016,z,w/2-.012,-d-.0005,z+.17,'Laminate cream'); g.box(-.05,-d-.03,z+.08,.05,-d-.0165,z+.092,'Brass')
    legs(g,-w/2,-d,w/2,0,.1195,'Black matt',.03,.03)
    lamp_table_at(g,-.05,-d/2,.50); g.box(.09,-d/2-.1,.501,.2,-d/2+.06,.525,'Fabric rust')
def lamp_table_at(g,x,y,z):
    with g.push(tr(x,y,0)): lamp_table(g,z)
def wardrobe(g,w,d,h=2.4,wood='Oak',door='Laminate cream',mirror=True):
    g.box(-w/2,-d,.08,w/2,0,h,wood); g.box(-w/2+.02,-d+.05,0,w/2-.02,-.02,.0795,'Black matt'); n=max(2,round(w/.48)); dw=w/n
    for i in range(n):
        x0=-w/2+i*dw+.004;x1=x0+dw-.008; mid=mirror and i==n//2
        g.box(x0,-d-.02,.09,x1,-d-.0005,h-.42,'Mirror' if mid else door); g.box(x0,-d-.02,h-.41,x1,-d-.0005,h-.008,wood)
        hx=x1-.04 if i%2==0 else x0+.028; g.box(hx,-d-.04,.95,hx+.012,-d-.0205,1.35,'Brass')
def dresser(g,w,d=.45,wood='Teak',mirror='round'):
    g.box(-w/2,-d,.42,w/2,0,.78,wood); n=max(2,round(w/.6)); dw=w/n
    for i in range(n):
        for z in(.43,.605): g.box(-w/2+i*dw+.008,-d-.016,z,-w/2+(i+1)*dw-.008,-d-.0005,z+.165,'Laminate cream'); g.box(-w/2+(i+.5)*dw-.05,-d-.03,z+.08,-w/2+(i+.5)*dw+.05,-d-.0165,z+.09,'Brass')
    legs(g,-w/2,-d,w/2,0,.4195,wood,.045,.02)
    if mirror=='round': disc(g,0,-.012,1.42,.40,'Brass'); disc(g,0,-.030,1.42,.375,'Mirror')
    g.lathe(-w/2+.2,-.2,[(.05,.781),(.08,.86),(.03,.98),(.04,1.0)],'Ceramic white',16)
def disc(g,x,y,z,r,m,t=.016,n=36):
    with g.push(tr(x,y,z),rx(90)): g.cyl(0,0,0,t,r,m,n)
def pouf(g,m='Fabric mustard'): g.lathe(0,0,[(.19,0),(.235,.05),(.24,.36),(.20,.43)],m,24)
def desk(g,w=1.4,d=.6):
    g.box(-w/2,-d,.72,w/2,0,.75,'Oak'); g.box(w/2-.42,-d+.04,.10,w/2-.02,-.02,.7195,'Laminate cream')
    for z in(.12,.32,.52): g.box(w/2-.41,-d+.022,z,w/2-.03,-d+.0395,z+.185,'Oak')
    for y in(-d+.03,-.07): g.box(-w/2+.03,y,0,-w/2+.07,y+.04,.7195,'Black matt'); g.box(w/2-.10,y,0,w/2-.06,y+.04,.0995,'Black matt')
    g.box(-.20,-.42,.751,.14,-.18,.765,'Steel'); 
    with g.push(tr(-.03,-.18,.766),rx(75)): g.box(-.17,0,0,.17,.22,.008,'Black gloss')
    lamp_table_at(g,-w/2+.18,-.17,.75)
def chair(g,seat='Fabric cream'):
    w=.46;d=.48
    for x in(-w/2,w/2-.035):
        g.box(x,-d,0,x+.035,-d+.035,.4295,'Teak'); g.box(x,-.035,0,x+.035,0,.86,'Teak')
    g.box(-w/2,-d,.43,w/2,-.0355,.455,'Teak'); g.rbox(-w/2+.015,-d+.01,.455,w/2-.015,-.05,.50,.03,seat,rzv=.02)
    g.rbox(-w/2+.036,-.04,.60,w/2-.036,-.004,.84,.02,seat,rzv=.02)
def dining_table(g,w,d):
    g.box(-w/2,-d/2,.715,w/2,d/2,.75,'Teak')
    for s in(-1,1):
        x=s*(w/2-.42); g.box(x-.04,-d/2+.14,.05,x+.04,d/2-.14,.7145,'Teak'); g.box(x-.06,-d/2+.08,0,x+.06,d/2-.08,.0495,'Teak')
    g.box(-w/2+.05,-.17,.7505,w/2-.05,.17,.754,'Fabric green')
    g.lathe(0,0,[(.07,.754),(.14,.80),(.19,.85)],'Brass',22); 
    for a in range(5): 
        x,y=.08*math.cos(a*1.257),.08*math.sin(a*1.257); g.lathe(x,y,[(.012,.83),(.04,.85),(.042,.88),(.015,.915)],'Fabric mustard' if a%2 else 'Fabric rust',10)
def plate(g):
    g.lathe(0,0,[(.09,0),(.135,.014)],'Ceramic white',22); g.lathe(.18,.12,[(.03,0),(.034,.11)],'Glass',12)
def pendant(g,drop,kind='dome',r=.2):
    g.cyl(0,0,-drop+.2,0,.006,'Black matt',6); g.cyl(0,0,-.03,-.0005,.05,'Brass',16)
    if kind=='dome': g.lathe(0,0,[(r,-drop),(r*.92,-drop+.10),(r*.5,-drop+.2),(.02,-drop+.24)],'Brass',24,capb=False); g.lathe(0,0,[(.03,-drop+.02),(.055,-drop+.06),(.03,-drop+.11)],'Lamp glow',12)
    else:  # cane-style lantern
        g.lathe(0,0,[(r*.55,-drop),(r,-drop+r*.55),(r,-drop+r*.9),(r*.45,-drop+r*1.5)],'Lamp glow',20)
        for k in range(10):
            a=k*math.pi/5; pr=[(r*.56,-drop),(r*1.02,-drop+r*.55),(r*1.02,-drop+r*.9),(r*.46,-drop+r*1.5)]
            for (r0,z0),(r1,z1) in zip(pr,pr[1:]): g.rod((r0*math.cos(a),r0*math.sin(a),z0),(r1*math.cos(a),r1*math.sin(a),z1),.005,'Teak',4)
def chandelier(g,drop=.75):
    g.cyl(0,0,-drop,0,.01,'Brass',8); g.cyl(0,0,-.03,-.0005,.07,'Brass',20)
    for k in range(6):
        a=k*math.pi/3; x,y=.36*math.cos(a),.36*math.sin(a); g.rod((0,0,-drop+.03),(x,y,-drop+.03),.008,'Brass',6); g.lathe(x,y,[(.02,-drop+.03),(.06,-drop+.08),(.065,-drop+.13),(.03,-drop+.18)],'Lamp glow',14)
def fan(g,drop=.32):
    g.cyl(0,0,-drop+.08,0,.012,'Walnut',8); g.lathe(0,0,[(.06,-drop-.05),(.10,-drop-.01),(.10,-drop+.05),(.04,-drop+.09)],'Walnut',20)
    for k in range(3):
        with g.push(rz(120*k)): g.box(.09,-.06,-drop+.01,.62,.06,-drop+.02,'Teak')
def rug(g,w,d,m):
    x,y=w/2,d/2; z=.012
    g.face([(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],m,stretch=True)
    for a,b in(((-x,-y),(x,-y)),((x,-y),(x,y)),((x,y),(-x,y)),((-x,y),(-x,-y))): g.face([(*a,.001),(*b,.001),(*b,z),(*a,z)],'Fabric cream')
def curtains(g,w,h,m,part=.24,sheer=False):
    """rod along x, hangs at y=0 (room side -y)"""
    g.rod((-w/2-.2,0,h),(w/2+.2,0,h),.014,'Brass',8); pw=max(.28,w*part)
    for s in(-1,1):
        x0=-w/2-.16 if s<0 else w/2+.16-pw; n=int(pw/.028); P=[(x0+pw*i/n,.035*math.sin(i*math.pi/2.5)) for i in range(n+1)]
        for a,b in zip(P,P[1:]): g.face([(*a,.03),(*b,.03),(*b,h-.015),(*a,h-.015)],m,soft=True)
def blind(g,w,z0,z1,m='Fabric cream'):
    n=4; h=(z1-z0)/n
    for i in range(n): g.box(-w/2,-.03-.012*(n-1-i)*.6,z0+i*h,w/2,-.01,z0+(i+1)*h-.004,m)
def art(g,w,h,m,frame='Teak'):
    g.box(-w/2,-.03,-h/2,w/2,0,h/2,frame); a,b=w/2-.03,h/2-.03
    g.face([(-a,-.032,-b),(a,-.032,-b),(a,-.032,b),(-a,-.032,b)],m,stretch=True)
def leaf(g,az,el,L,W,base,mat,curl=35,n=4):
    """arched leaf from planar strips"""
    x=0;z=0;P=[]
    for i in range(n+1):
        t=i/n; P.append((x,z,W/2*math.sin(math.pi*min(1,.12+.88*t))**.8 if i<n else .002)); e=math.radians(el-curl*t*2.2); x+=L/n*math.cos(e); z+=L/n*math.sin(e)
    with g.push(tr(*base),rz(az)):
        for a,b in zip(P,P[1:]): g.face([(a[0],-a[2],a[1]),(b[0],-b[2],b[1]),(b[0],b[2],b[1]),(a[0],a[2],a[1])],mat,soft=True)
def plant(g,h=1.2,seed=1,pot='Ceramic white',n=16):
    r=random.Random(seed); ph=.34*h/1.2+.06
    g.lathe(0,0,[(.11,0),(.17,ph*.55),(.16,ph)],pot,22,capmat='Soil')
    for i in range(n):
        el=r.uniform(48,86); L=h*r.uniform(.55,.85); az=i*137.5; b=(.05*math.cos(az),.05*math.sin(az),ph)
        leaf(g,az,el,L,.13*h/1.2+.02,b,'Leaf' if i%3 else 'Leaf light',curl=r.uniform(18,38))
def palm(g,h=2.6,seed=3,n=16,L=1.3):
    r=random.Random(seed); g.lathe(0,0,[(.09,0),(.06,h*.4),(.045,h)],'Bark',10)
    for i in range(n):
        el=r.uniform(5,75);az=i*137.5
        leaf(g,az,el,L*r.uniform(.8,1.1),.26,(0,0,h-.02),'Leaf' if i%2 else 'Leaf light',curl=r.uniform(28,45),n=6)
def tree(g,h=3.2,seed=5):
    r=random.Random(seed); g.lathe(0,0,[(.16,0),(.10,.3),(.075,h*.5),(.05,h*.72)],'Bark',12)
    for i in range(6):
        a=i*1.05; e=(.75*math.cos(a),.75*math.sin(a),h*(.72+.05*(i%3))); g.rod((0,0,h*(.42+.04*i)),e,.022,'Bark',6)
    for i in range(170):
        a=r.uniform(0,360); q=r.uniform(.1,1.05); z=h*.62+r.uniform(0,h*.36)*(1.15-q*.6)
        leaf(g,r.uniform(0,360),r.uniform(-10,50),.34,.15,(q*math.cos(a),q*math.sin(a),z),'Leaf' if i%3 else 'Leaf light',curl=25,n=2)
def shrub(g,seed=1,s=.5):
    r=random.Random(seed)
    for i in range(34): leaf(g,i*137.5,r.uniform(15,85),s*r.uniform(.6,1),.12,(.06*math.cos(i),.06*math.sin(i),0),'Leaf' if i%2 else 'Leaf light',curl=22,n=3)
# ---------- kitchen
def base_run(g,w,d=.6,sink=None,hob=None,gap=None,top='Granite',front='Laminate green',ends=True):
    """along x from 0..w, back at y=0"""
    def seg(a,b):
        g.box(a,-d+.03,.10,b,0,.85,'Laminate cream'); g.box(a,-d+.08,0,b,-.02,.0995,'Black matt'); n=max(1,round((b-a)/.5)); q=(b-a)/n
        for i in range(n):
            if i%3==2:
                for z in(.11,.355,.60): g.box(a+i*q+.004,-d+.01,z,a+(i+1)*q-.004,-d+.0295,z+.238,front); g.box(a+(i+.5)*q-.07,-d-.005,z+.20,a+(i+.5)*q+.07,-d+.0095,z+.212,'Brass')
            else: g.box(a+i*q+.004,-d+.01,.11,a+(i+1)*q-.004,-d+.0295,.838,front); g.box(a+(i+.5)*q-.07,-d-.005,.79,a+(i+.5)*q+.07,-d+.0095,.802,'Brass')
    seg(0,w)
    P=sbox(0,-d-.02,w,0)
    if sink: P=P.difference(sbox(sink-.3,-d+.12,sink+.3,-.13))
    g.prism(P,.8505,.89,top)
    if sink:
        for a in((-.3,-d+.12,-.29,-.13),(.29,-d+.12,.3,-.13),(-.29,-d+.12,.29,-d+.13),(-.29,-.14,.29,-.13)): g.box(sink+a[0],a[1],.8506,sink+a[2],a[3],.893,'Steel')
        g.box(sink-.29,-d+.13,.852,sink+.29,-.14,.856,'Steel'); g.cyl(sink,-.07,.89,1.15,.013,'Chrome',10); g.rod((sink,-.07,1.15),(sink,-.27,1.18),.011,'Chrome',8); g.rod((sink,-.27,1.18),(sink,-.27,1.10),.011,'Chrome',8)
    if hob:
        g.box(hob-.37,-d+.06,.8905,hob+.37,-.07,.90,'Black gloss')
        for x in(-.2,.2): g.lathe(hob+x,-d/2,[(.09,.9005),(.07,.918)],'Steel',18); g.cyl(hob+x,-d/2,.918,.924,.04,'Black matt',14)
        g.lathe(hob+.2,-d/2,[(.10,.925),(.115,1.02),(.12,1.03)],'Steel',20,capmat='Black matt')
def upper_run(g,w,d=.33,z0=1.5,z1=2.3,front='Laminate cream'):
    g.box(0,-d,z0,w,0,z1,'Oak'); n=max(1,round(w/.5)); q=w/n
    for i in range(n): g.box(i*q+.004,-d-.018,z0+.004,(i+1)*q-.004,-d-.0005,z1-.004,front if i%3 else 'Oak')
    g.box(.02,-d+.03,z0-.012,w-.02,-d+.06,z0-.0005,'LED warm')
def hood(g): g.box(-.38,-.48,1.62,.38,0,1.70,'Steel'); g.box(-.15,-.30,1.7005,.15,0,2.6,'Steel')
def fridge(g,w=.72,d=.68,h=1.8):
    g.box(-w/2,-d+.04,.03,w/2,0,h,'Steel'); g.box(-w/2+.003,-d,.04,w/2-.003,-d+.0395,.68,'Steel'); g.box(-w/2+.003,-d,.69,w/2-.003,-d+.0395,h,'Steel')
    for a,b in((.45,.66),(.75,1.2)): g.box(-w/2+.05,-d-.03,a,-w/2+.07,-d-.0005,b,'Black matt')
def island(g,w,d):
    g.box(-w/2,-d/2+.12,.08,w/2,d/2,.85,'Oak'); g.box(-w/2-.05,-d/2-.12,.8505,w/2+.05,d/2+.03,.90,'Marble white'); g.box(-w/2+.03,-d/2+.16,0,w/2-.03,d/2-.04,.0795,'Black matt')
    n=22; p=w/n
    for i in range(n): g.box(-w/2+(i+.25)*p,-d/2+.10,.08,-w/2+(i+.75)*p,-d/2+.1195,.85,'Teak')
    g.lathe(-.35,.05,[(.09,.9005),(.16,.95),(.18,.98)],'Teak',22)
    for x,y,c in((-.40,.05,'Fabric rust'),(-.30,.09,'Fabric mustard'),(-.32,0,'Fabric green')): g.lathe(x,y,[(.015,.93),(.045,.95),(.045,.99),(.015,1.02)],c,12)
def stool(g):
    g.cyl(0,0,.62,.66,.18,'Leather tan',22)
    for k in range(4): a=k*math.pi/2+.785; g.rod((.12*math.cos(a),.12*math.sin(a),.62),(.19*math.cos(a),.19*math.sin(a),0),.014,'Black matt',6)
def washer(g):
    g.box(-.3,-.58,.0,.3,0,.85,'Ceramic white'); disc(g,0,-.581,.44,.2,'Chrome',.02,28); disc(g,0,-.602,.44,.165,'Black gloss',.012,28); g.box(-.28,-.586,.74,.28,-.5805,.82,'Fabric grey')
def shelves(g,w,d=.4,h=2.1,n=5,wood='Oak',fill='jars',seed=2):
    r=random.Random(seed)
    for x in(-w/2,w/2-.03): g.box(x,-d,0,x+.03,0,h,wood)
    for i in range(n):
        z=.08+i*(h-.12)/(n-1); g.box(-w/2+.0305,-d,z,w/2-.0305,0,z+.028,wood)
        if i==n-1: break
        x=-w/2+.09
        while x<w/2-.14:
            c=r.choice(['Fabric rust','Fabric green','Fabric blue','Fabric mustard','Ceramic white','Fabric taupe'])
            if fill=='jars': g.cyl(x+.03,-d/2,z+.0285,z+.0285+r.uniform(.14,.26),.055,c,12); x+=.17
            elif r.random()<.72: b=r.uniform(.025,.05); g.box(x,-d+.08,z+.0285,x+b,-.06,z+.0285+r.uniform(.2,.29),c); x+=b+.003
            else: g.lathe(x+.09,-d/2,[(.04,z+.0285),(.075,z+.09),(.03,z+.18)],'Ceramic green',14); x+=.24
# ---------- bath
def wc(g):
    g.rbox(-.19,-.20,.0,.19,0,.80,.03,'Ceramic white',rzv=.02); g.lathe(0,-.40,[(.13,0),(.13,.12),(.20,.36),(.20,.40)],'Ceramic white',24,sy=1.28); g.lathe(0,-.40,[(.205,.4005),(.205,.425),(.19,.435)],'Ceramic white',24,sy=1.28); g.cyl(0,-.10,.8005,.81,.025,'Chrome',14)
def vanity(g,w=.6,d=.46,wood='Teak',mir=True):
    g.box(-w/2,-d,.42,w/2,0,.80,wood); g.box(-w/2+.01,-d-.016,.43,w/2-.01,-d-.0005,.79,'Laminate cream'); g.box(-w/2-.01,-d-.02,.8005,w/2+.01,0,.835,'Marble white')
    g.lathe(0,-d/2-.02,[(.12,.8355),(.19,.90),(.20,.95),(.185,.95),(.15,.88),(.0,.86)],'Ceramic white',26,sy=.85)
    g.cyl(0,-.055,.8355,1.06,.012,'Brass',10); g.rod((0,-.055,1.06),(0,-.17,1.05),.010,'Brass',8)
    if mir: disc(g,0,-.004,1.52,.31,'LED warm',.010); disc(g,0,-.016,1.52,.29,'Mirror',.012)
def shower(g,w,d,panel='front'):
    """w along x, fixtures on back wall y=0, glass on the -y side"""
    g.box(-w/2,-d-.005,.0,w/2,-d+.055,.05,'Granite'); g.box(-w/2+.0,-d+.02,.0505,w/2-min(.62,w*.42),-d+.03,2.05,'Glass')
    g.box(-w/2,-d+.012,2.0505,w/2,-d+.038,2.075,'Brass')
    g.rod((0,-.03,1.0),(0,-.03,2.15),.011,'Brass',8); g.rod((0,-.03,2.15),(0,-.36,2.15),.011,'Brass',8); g.cyl(0,-.36,2.12,2.145,.12,'Brass',22); g.box(-.09,-.05,1.0,.09,-.005,1.05,'Brass')
    g.box(w/2-.42,-.12,1.15,w/2-.12,-.005,1.17,'Marble white'); g.cyl(w/2-.34,-.06,1.171,1.33,.028,'Ceramic green',12); g.cyl(w/2-.24,-.06,1.171,1.30,.028,'Ceramic white',12)
def towel(g): g.rod((-.3,-.06,1.2),(.3,-.06,1.2),.009,'Brass',8); g.box(-.2,-.075,.72,.2,-.045,1.215,'Fabric white')
# ---------- special
def mandir(g,w=1.4,d=.48):
    g.box(-w/2,-d,0,w/2,0,.55,'Teak',top='Marble white')
    for i in range(3): q=w/3; g.box(-w/2+i*q+.015,-d-.016,.06,-w/2+(i+1)*q-.015,-d-.0005,.49,'Walnut'); g.cyl(-w/2+(i+.5)*q,-d-.03,.30,.33,.012,'Brass',10)
    g.box(-w/2,-.03,.5505,w/2,0,2.1,'Marble white')
    for x in(-w/2+.05,w/2-.05): g.lathe(x,-d+.06,[(.045,.5505),(.045,.60),(.028,.65),(.036,1.2),(.028,1.75),(.05,1.82),(.05,1.88)],'Teak',14)
    for i,(o,z) in enumerate(((0,1.88),(.10,1.98),(.22,2.07),(.36,2.15))): g.box(-w/2-.03+o,-d-.02+o*.35,z+.0005,w/2+.03-o,-.0305,z+.09,'Teak')
    g.lathe(0,-d/2,[(.05,2.24),(.07,2.29),(.02,2.36),(.0,2.44)],'Brass',14)
    disc(g,0,-.031,1.32,.34,'LED warm',.006); disc(g,0,-.038,1.32,.31,'Brass',.012); 
    for k in range(16): a=k*math.pi/8; disc(g,.25*math.cos(a),-.051,1.32+.25*math.sin(a),.022,'Teak',.006,10)
    g.box(-.24,-.34,.5505,.24,-.10,.66,'Teak'); g.lathe(0,-.22,[(.10,.661),(.12,.70),(.06,.74),(.09,.84),(.05,.95),(.065,1.02),(.0,1.10)],'Brass',16)
    for x in(-.42,.42):
        with g.push(tr(x,-.26,.55)): vilakku(g,.5)
    for k in range(7): x=-w/2+.14+k*(w-.28)/6; g.rod((x,-d+.05,1.88),(x,-d+.05,1.74),.003,'Brass',4); g.lathe(x,-d+.05,[(.03,1.68),(.022,1.72),(.008,1.74)],'Brass',10)
def vilakku(g,h=1.0):
    """nilavilakku - Kerala brass lamp"""
    g.lathe(0,0,[(.16*h,0),(.17*h,.03*h),(.07*h,.09*h),(.03*h,.16*h),(.045*h,.24*h),(.022*h,.32*h),(.022*h,.62*h),(.045*h,.68*h),(.03*h,.72*h),(.13*h,.78*h),(.145*h,.81*h),(.03*h,.815*h),(.02*h,.9*h),(.035*h,.94*h),(.0,h)],'Brass',18)
    for k in range(5): a=k*1.2566; g.lathe(.125*h*math.cos(a),.125*h*math.sin(a),[(.008*h+.003,.815*h),(.014*h+.003,.84*h),(.0,.90*h)],'LED warm',6)
def uruli(g,r=.34):
    g.lathe(0,0,[(r*.5,0),(r*.9,.08),(r,.16),(r*1.08,.17),(r*.95,.165),(r*.9,.13)],'Brass',28,capmat='Water')
    for k in range(6): a=k*1.05+.3; q=r*.55*(1 if k%2 else .5); g.lathe(q*math.cos(a),q*math.sin(a),[(.01,.132),(.045,.15),(.05,.17),(.02,.19)],('Fabric mustard','Fabric rust','Fabric white')[k%3],10)
def console(g,w,d=.35):
    g.box(-w/2,-d,.78,w/2,0,.82,'Teak'); 
    for x in(-w/2+.05,w/2-.11): g.box(x,-d+.03,0,x+.06,-.03,.7795,'Teak')
    g.box(-w/2+.1105,-d+.05,.18,w/2-.1105,-.05,.21,'Teak'); disc(g,0,-.004,1.55,.42,'Teak',.014); disc(g,0,-.019,1.55,.38,'Mirror',.012)
    lamp_table_at(g,-w/2+.22,-d/2,.82); g.lathe(w/2-.25,-d/2,[(.05,.8205),(.09,.90),(.035,1.05),(.05,1.10)],'Ceramic green',18)
    for k in(-.3,.1): g.box(k-.12,-d+.07,.2105,k+.18,-.07,.40,'Fabric taupe')
def shoe_bench(g,w=1.1,d=.38):
    g.box(-w/2,-d,.0,w/2,0,.42,'Oak'); g.rbox(-w/2+.01,-d+.01,.42,w/2-.01,-.01,.48,.03,'Fabric green',rzv=.025)
    for i in range(2): g.box(-w/2+i*w/2+.01,-d-.016,.03,-w/2+(i+1)*w/2-.01,-d-.0005,.40,'Laminate cream')
def swing(g,w=1.5,ztop=3.14):
    g.box(-w/2,-.28,.42,w/2,.28,.47,'Teak'); g.box(-w/2,.22,.55,w/2,.25,.90,'Teak')
    for x in(-w/2+.08,w/2-.08):
        g.box(x-.025,.2205,.4705,x+.025,.2495,.5495,'Teak')
        for y in(-.24,.2): g.rod((x,y,.47),(x,y*.2,ztop),.011,'Brass',6)
    g.rbox(-w/2+.03,-.26,.4705,w/2-.03,.20,.53,.03,'Fabric cream',rzv=.025); pillow(g,-.45,.0,.53,.42,.40,'Fabric rust',tilt=70); pillow(g,.45,.0,.53,.42,.40,'Fabric green',tilt=70)
def wall_light(g): g.box(-.04,-.03,1.75,.04,0,2.05,'Brass'); g.lathe(0,-.08,[(.045,1.80),(.055,2.0)],'Lamp glow',14)
def ac(g): g.rbox(-.45,-.21,2.40,.45,0,2.69,.04,'Ceramic white',rzv=.04); g.box(-.42,-.214,2.43,.42,-.2105,2.47,'Fabric grey')
def car(g,col):
    """front faces -y, length 4.2, on x centre"""
    L=4.2; prof=[(0,.28),(0,.62),(.12,.74),(1.05,.88),(4.0,.92),(4.2,.80),(4.2,.30)]
    def ext(p,w0,w1,m):
        c=lambda x,q: [(x(z) if callable(x) else x,y,z) for y,z in q]
        g.face(c(-w0,p),m); g.face(c(w0,p)[::-1],m)
        for i in range(len(p)): a,b=p[i],p[(i+1)%len(p)]; g.face([(-w0,*a),(w0,*a),(w0,*b),(-w0,*b)],m)
    ext(prof,.87,0,col); ext([(1.15,.9),(1.75,1.40),(3.35,1.44),(3.95,.93)],.74,0,'Black gloss'); g.box(-.70,1.85,1.43,.70,3.30,1.47,col)
    for y in(.82,3.38):
        for s in(-1,1):
            with g.push(tr(s*.80,y,.33),rz(90),rx(90)): g.cyl(0,0,-.11,.11,.32,'Black matt',22); g.cyl(0,0,-.118,.118,.19,'Steel',14)
    for s in(-1,1): g.box(s*.80-.0,-.01,.60,s*.42,.03,.69,'Lamp glow'); g.box(s*.80,4.18,.70,s*.45,4.21,.79,'Fabric rust')
def lathe_at(g,x,y,z): g.lathe(x,y,[(.04,z),(.07,z+.06),(.03,z+.15),(.04,z+.18)],'Ceramic white',14)
