"""Folk-contemporary feature walls and furniture: scalloped mouldings, turned spindles, veneer panelling.
Same convention as furniture.py: centred on x=0, back on y=0, front faces -Y."""
import math
from shapely.geometry import LineString, LinearRing, Polygon
from geo import *
import furniture as F
RED='Terracotta'
def lobes(p,q,k,b=.30,n=6):
    """k outward-bulging arcs from p (low, outside) to q (high, inside): the multifoil 'jharokha' edge"""
    P=[]; dx,dz=(q[0]-p[0])/k,(q[1]-p[1])/k; s=1 if q[0]<p[0] else -1
    for i in range(k):
        for j in range(n): t=j/n; h=b*4*t*(1-t); P.append((p[0]+dx*(i+t)+s*abs(dz)*h,p[1]+dz*(i+t)+abs(dx)*h))
    return P+[q]
def up(g,x=0,y=0,z=0): return g.push(tr(x,y,z),rx(90))   # draw in x,z and extrude towards the room
def mould(g,pts,w=.05,d=.03,closed=False,m=RED):
    L=(LinearRing if closed else LineString)(pts); k=dict(cap_style=2,join_style=2,mitre_limit=2)
    with up(g): g.prism(L.buffer(w/2,**k),0,d,m,capb=False); g.prism(L.buffer(w/4,**k),d+.0005,d+.014,m,capb=False)
def spindle(g,x,z0,z1,r=.03,y=None,m=RED,n=12):
    """slim turned baluster used as part of a moulding"""
    H=z1-z0; pr=[(.55,0),(.55,.05),(1,.08),(.5,.11),(.95,.20),(1,.26),(.45,.36),(.9,.40),(.45,.44),(1,.55),(.95,.62),(.45,.72),(.9,.76),(.45,.80),(.95,.88),(1,.92),(.55,.95),(.55,1)]
    g.lathe(x,-(r+.004) if y is None else y,[(r*a,z0+H*b) for a,b in pr],m,n)
def totem(g,h=2.7,r=.10,m=RED):
    """floor-to-ceiling turned post"""
    pr=[(.86,0),(1,.06),(.86,.26),(.52,.40),(.46,.425),(.80,.45),(1,.475),(.80,.50),(.42,.522),(.74,.545),(.92,.565),(.74,.585),(.40,.605),(.76,.625),(.86,.64),(.70,.655),(.36,.67),(.42,.70),(.34,.85),(.24,1)]
    g.lathe(0,-r-.022,[(r*a,h*b) for a,b in pr],m,20)
def roundel(g,i,s=.30):
    g.box(-s/2,-.016,-s/2,s/2,0,s/2,RED); a=s/2-.002; g.face([(-a,-.0168,-a),(a,-.0168,-a),(a,-.0168,a),(-a,-.0168,a)],f'Motif {i}',stretch=True)
def panel(g,x0,z0,x1,z1,m,holes=(),d=.008):
    p=sbox(x0,z0,x1,z1)
    for h in holes: p=p.difference(sbox(*h))
    with up(g,x0,0,z0): g.prism(__import__('shapely').affinity.translate(p,-x0,-z0),0,d,m,capb=False)
def veneer_wall(g,x0,x1,h,cols,rows=(.88,2.12),holes=(),peacock=None):
    """grooved veneer: separate boards over a dark backing, so the joints are real gaps"""
    base=sbox(x0,0,x1,h); hs=[sbox(*k) for k in holes]
    for k in hs: base=base.difference(k)
    with up(g): g.prism(base,0,.006,'Black matt',capb=False)
    X=[x0]+[x0+(x1-x0)*c for c in cols]+[x1]; Z=[0,*rows,h]
    for a,b in zip(X,X[1:]):
        for c,e in zip(Z,Z[1:]):
            p=sbox(a+.003,c+.003,b-.003,e-.003)
            for k in hs: p=p.difference(k)
            if p.is_empty or p.area<1e-4: continue
            with up(g): g.prism(p,.0065,.02,'Veneer',capb=False)
    if peacock: 
        x,z,s=peacock; g.face([(x-s/2,-.0206,z-s/2),(x+s/2,-.0206,z-s/2),(x+s/2,-.0206,z+s/2),(x-s/2,-.0206,z+s/2)],'Veneer peacock',stretch=True)
# ---------- master head wall
ARCH=[(.31,.0)]+lobes((.31,1.50),(.075,1.86),2,.28)+[(.03,1.90),(0,1.97)]
def arch_poly(): return ARCH+[(-x,z) for x,z in ARCH[-2::-1]]
def master_paper(g):
    p=Polygon([(0,0),(2.92,0),(2.92,2.41),(.16,2.41),(.05,2.36),(0,2.25)])
    with up(g,-1.80,0,.14): g.prism(p,0,.012,'Wallpaper tropical',capb=False)
def master_frame(g,mx=1.12):
    mould(g,[(1.84,.60),(1.84,.50),(1.79,.43),(1.72,.40),(1.70,.34),(1.70,.14),(-1.80,.14),(-1.80,2.39),(-1.75,2.50),(-1.64,2.55),(1.24,2.55)]+lobes((1.84,1.80),(1.24,2.55),3,.26)[-2::-1]+[(1.84,1.74)])
    spindle(g,1.84,.60,1.74,.034); mould(g,[(mx,2.55),(mx,2.17)],.035,.024)
    A=[(x+mx,z+.20) for x,z in arch_poly()]
    with up(g): g.prism(Polygon(A).simplify(1e-5),.0125,.024,'Mirror',capb=False)
    with g.push(tr(0,-.012)): mould(g,A,.05,.03,True)
def head_print(g,w=2.0,z0=.22,z1=1.30,r=.26):
    """rounded headboard in printed fabric with beaded edges"""
    c=lambda cx,a0,a1: [(cx+r*math.cos(math.radians(a0+(a1-a0)*i/8)),z1-r+r*math.sin(math.radians(a0+(a1-a0)*i/8))) for i in range(9)]
    p=Polygon([(-w/2,z0),(w/2,z0)]+c(w/2-r,0,90)+c(-w/2+r,90,180)); aff=__import__('shapely').affinity
    with up(g,0,-.026): g.prism(p.buffer(.022,join_style=1),0,.045,RED,capb=False)
    with up(g,-w/2,-.026,z1-.86): g.prism(aff.translate(p,w/2,.86-z1),.0455,.085,'Fabric procession',side='Fabric taupe',capb=False)
    for s in(-1,1):
        for k in range(int((z1-r-z0-.05)/.078)): z=z0+.06+k*.078; g.lathe(s*(w/2+.022),-.06,[(.012,z),(.03,z+.02),(.034,z+.039),(.03,z+.058),(.012,z+.078)],RED,10)
def low_bed(g,w,l,base,quilt,throw,cush,cush2,blank='Fabric white',drape=True,off=.12):
    """platform bed without headboard; starts off metres from the wall"""
    y0=-off; y1=-l-off
    g.box(-w/2-.05,y1-.03,.10,w/2+.05,y0,.34,base); g.box(-w/2+.08,y1+.12,0,w/2-.08,y0-.1,.0995,'Black matt')
    if base=='Teak': g.box(-w/2-.053,y1-.033,.215,w/2+.053,y0+.001,.222,'Walnut')
    g.rbox(-w/2+.01,y1+.02,.34,w/2-.01,y0-.01,.55,.06,blank); g.rbox(-w/2-.02,y1-.005,.33,w/2+.02,y0-.60,.585,.06,quilt)
    if drape: # throw over one foot corner, falling down the side
        x0,x1=-w/2-.035,-w/2+1.02; a,b=y1+.10,y1+.92
        g.rbox(x0,a,.30,x1,b,.605,.05,throw)
        for i in range(9): y=a+.05+i*(b-a-.10)/8; g.box(x0-.012,y-.044,.13+.03*math.sin(i*1.9),x0+.004,y+.044,.56,throw)
    else: g.rbox(-w/2-.03,y1+.10,.31,w/2+.03,y1+.62,.602,.05,throw)
    for s in(-1,1): F.pillow(g,s*w/4,y0-.32,.56,w/2-.14,.44,blank,t=.17,tilt=54); F.pillow(g,s*w/4,y0-.52,.57,.46,.40,cush,t=.15,tilt=56)
    F.pillow(g,.05,y0-.72,.59,.56,.32,cush2,t=.13,tilt=50)
def tub_chair(g,shell='Leather tan',cloth='Fabric boucle'):
    g.lathe(0,-.42,[(.25,0),(.27,.02),(.24,.17)],shell,28); g.lathe(0,-.42,[(.24,.1705),(.37,.22),(.385,.34)],shell,32); g.lathe(0,-.44,[(.30,.33),(.325,.38),(.31,.45),(.25,.475)],cloth,28)
    n=26; R=[]
    for i in range(n+1):
        a=math.radians(-52+284*i/n); t=min(1,abs(a-math.pi/2)/math.radians(142)); h=.60+.20*(math.cos(t*math.pi)+1)/2; lean=.05*(1-t)
        c,s=math.cos(a),math.sin(a); f=lambda r,z:(r*c,-.42+r*s,z)
        R.append([f(.385,.30),f(.43+lean,h-.06),f(.42+lean,h-.01),f(.37+lean,h+.012),f(.325+lean,h-.02),f(.30,.36)])
    for A,B_ in zip(R,R[1:]):
        for k in range(5): m=shell if k==0 else cloth; g.face([A[k],B_[k],B_[k+1]],m,soft=True); g.face([A[k],B_[k+1],A[k+1]],m,soft=True)
    for q in(R[0][::-1],R[-1]):
        for k in range(1,5): g.face([q[0],q[k],q[k+1]],cloth,soft=True)
def stone_table(g,book=True):
    g.lathe(0,0,[(.135,0),(.125,.03),(.085,.22),(.055,.36),(.075,.47)],'Travertine',24); g.cyl(0,0,.4705,.50,.215,'Marble white',32)
    if book:
        g.box(-.11,-.08,.5005,.09,.07,.522,'Fabric blue'); g.box(-.10,-.07,.5225,.08,.06,.542,'Ceramic white')
        for x in(-.05,.04): g.box(x-.007,-.012,.5425,x+.007,.002,.62,'Black matt')
        g.box(-.065,-.014,.6205,.055,.004,.655,'Black matt'); g.box(.035,-.012,.6555,.058,.002,.71,'Black matt'); g.box(.035,-.012,.7105,.085,.002,.732,'Black matt')
def framed_peacock(g,s=1.05):
    g.box(-s/2,-.03,-s/2,s/2,0,s/2,RED); a=s/2-.05; g.face([(-a,-.032,-a),(a,-.032,-a),(a,-.032,a),(-a,-.032,a)],'Veneer peacock',stretch=True)
def wall_mural(g,w=1.0,h=2.2):
    g.box(-w/2,-.03,.0,w/2,0,h,'Teak'); a,b=w/2-.03,h-.03; g.face([(-a,-.032,.03),(a,-.032,.03),(a,-.032,b),(-a,-.032,b)],'Mural gold',stretch=True)
    g.box(-w/2,-.075,h+.0005,w/2,0,h+.06,'Teak'); g.box(-w/2+.03,-.055,h-.012,w/2-.03,-.04,h-.0005,'LED warm')
# ---------- bedroom 1: jharokha arch around the window
def jh_path(W=1.78,T=2.62):
    r=lobes((W,1.90),(W-.62,T),3,.26); return [(W,.12),(W,1.90)]+r[1:]+[(-x,z) for x,z in r[::-1]]+[(-W,.12)]
def arch_paper(g,hole):
    p=Polygon(jh_path()).difference(sbox(*hole))
    with up(g,-1.78,0,.12): g.prism(__import__('shapely').affinity.translate(p,1.78,-.12),0,.008,'Wallpaper tropical',capb=False)
def arch_frame(g,hole):
    P=jh_path(); mould(g,[(-1.78,.72),(-1.78,.12),(1.78,.12),(1.78,.72)]); mould(g,[(1.78,1.80)]+P[1:-1]+[(-1.78,1.80)])
    for s in(-1,1): spindle(g,s*1.78,.72,1.80,.034)
    x0,z0,x1,z1=hole; mould(g,[(x0-.03,z0-.01),(x0-.03,z1+.03),(x1+.03,z1+.03),(x1+.03,z0-.01)],.05,.022)
def soft_head(g,w=2.0,z0=.25,z1=.86,m='Fabric rust'):
    n=5; q=w/n
    g.box(-w/2-.03,-.04,z0-.05,w/2+.03,-.0,z1+.02,RED)
    for i in range(n): g.rbox(-w/2+i*q+.004,-.11,z0,-w/2+(i+1)*q-.004,-.0405,z1,.035,m,rzv=.035)
# ---------- kids' room
def kids_head(g,w=2.9):
    g.box(-w/2,-.07,.40,w/2,0,.80,'Fabric check'); g.box(-w/2,-.07,.8385,w/2,0,.875,'Fabric check')
    g.rod((-w/2-.35,-.075,.819),(w/2+.35,-.075,.819),.013,'Teak',8)
    n=int((w+.7)/.05)
    for i in range(n): x=-w/2-.35+.025+i*.05; g.lathe(x,-.075,[(.010,.797),(.022,.808),(.022,.830),(.010,.841)],'Teak',8)
    for s in(-1,1):
        x=s*(w/2-.24); g.box(x-.22,-.42,.36,x+.22,-.0705,.50,'Teak'); g.box(x-.20,-.436,.375,x+.20,-.4205,.485,'Laminate cream')
def kids_blind(g,w=1.80,z0=1.22,z1=2.16):
    g.box(-w/2,-.035,z0,w/2,-.015,z1,'Fabric cream'); a=w/2; g.face([(-a,-.036,z0),(a,-.036,z0),(a,-.036,z1),(-a,-.036,z1)],'Kids blind',stretch=True)
    for s in(-1,1): g.box(s*(a+.025)-.025,-.045,.88,s*(a+.025)+.025,0,z1+.05,'Teak')
    g.box(-a,-.045,z1+.0005,a,0,z1+.05,'Teak')
def round_rug(g,r=1.15):
    for q,z,m in((r,.008,'Fabric blue'),(r-.07,.0095,'Teal'),(r-.12,.011,'Fabric grey')): g.cyl(0,0,.0005,z,q,m,44,capb=False)
def wall_cab(g):
    """teal arched display niche cabinet"""
    p=sbox(0,0,.62,1.35); n=Polygon([(.12,.12),(.50,.12),(.50,.62)]+lobes((.50,.62),(.31,.90),2,.28)[1:]+[(.62-x,z) for x,z in lobes((.50,.62),(.31,.90),2,.28)[-2::-1]])
    with up(g,-.31,0,1.0): g.prism(p,0,.02,'Teal',capb=False); g.prism(p.difference(n),.0205,.24,'Teal')
    F.lathe_at(g,-.08,-.12,1.13) ; g.box(.02,-.18,1.121,.06,-.05,1.34,'Fabric mustard'); g.box(.063,-.18,1.121,.10,-.05,1.30,'Fabric rust')
