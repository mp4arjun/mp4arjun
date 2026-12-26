"""Small modelling layer (metres) on top of the openskp .skp writer (inches)."""
import math, os, numpy as np
from shapely.geometry import Polygon, box as sbox
from shapely.geometry.polygon import orient
IN=39.37007874015748
TX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'textures')
class Mats:
    def __init__(s,b): s.b=b; s.h={}; s.size={}
    def col(s,n,rgb,op=None): s.h[n]=s.b.add_material(n,rgb,opacity=op)
    def tex(s,n,f,w,h): s.h[n]=s.b.add_texture_material(n,os.path.join(TX,f+'.jpg'),w*IN,h*IN,filename=f+'.jpg'); s.size[n]=(w,h)
def rz(a):
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a)); m=np.eye(4); m[:2,:2]=[[c,-s],[s,c]]; return m
def rx(a):
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a)); m=np.eye(4); m[1:3,1:3]=[[c,-s],[s,c]]; return m
def tr(x,y,z=0): m=np.eye(4); m[:3,3]=(x,y,z); return m
class Geo:
    """Collects faces in local metres, then writes them into a definition."""
    def __init__(s): s.f=[]; s.st=[np.eye(4)]
    def push(s,*ms):
        m=s.st[-1]
        for k in ms: m=m@k
        s.st.append(m); return s
    def pop(s): s.st.pop()
    def __enter__(s): return s
    def __exit__(s,*a): s.pop()
    def face(s,p,mat,soft=False,holes=(),uv=None,stretch=None):
        P=np.array(p,float); n=np.zeros(3)
        for i in range(len(P)): n+=np.cross(P[i]-P[0],P[(i+1)%len(P)]-P[0])
        L=np.linalg.norm(n)
        if L<1e-9: return
        n/=L
        if uv is None:
            a=np.abs(n)
            if a[2]>.8: U=np.array([1.,0,0])
            else: U=np.array([-n[1],n[0],0.])
            U=U-n*(U@n); U/=np.linalg.norm(U); V=np.cross(n,U)
            if uv is None and a[2]<=.8 and V[2]<0: U,V=-U,-V
            if soft and any(k in mat for k in('Teak','Walnut','Oak','Bark')): U,V=V,-U  # grain runs along turned parts
        else: U,V=[np.array(k,float) for k in uv]
        s.f.append((s.st[-1],P,mat,soft,[np.array(h,float) for h in holes],U,V,stretch))
    def box(s,x0,y0,z0,x1,y1,z1,mat,top=None,front=None,skip=''):
        x0,x1=sorted((x0,x1));y0,y1=sorted((y0,y1));z0,z1=sorted((z0,z1))
        d=dict(x=x1-x0,y=y1-y0,z=z1-z0); e=dict(x=(1,0,0),y=(0,1,0),z=(0,0,1))
        def uv(a,b): return (e[a],e[b]) if d[a]>=d[b] else (e[b],e[a])
        def dn(m,a,b): # tiles keep upright, wood follows the long side
            return uv(a,b) if any(k in m for k in('Teak','Oak','Walnut')) else (e[a],e[b])
        A=lambda c,m,a,b: s.face(c,m,uv=dn(m,a,b))
        if 'b' not in skip: A([(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)],mat,'x','y')
        if 't' not in skip: A([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],top or mat,'x','y')
        A([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],front or mat,'x','z')
        A([(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)],mat,'x','z')
        A([(x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)],mat,'y','z')
        A([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],mat,'y','z')
    def loft(s,rings,mat,capb=True,capt=True,capmat=None):
        if capb: s.face(rings[0][::-1],mat)
        if capt: s.face(rings[-1],capmat or mat)
        n=len(rings[0])
        for a,b in zip(rings,rings[1:]):
            for i in range(n):
                j=(i+1)%n; q=[a[i],a[j],b[j],b[i]]; o=[]
                for p in q:
                    if not o or np.linalg.norm(np.subtract(p,o[-1]))>1e-6: o.append(p)
                if np.linalg.norm(np.subtract(o[0],o[-1]))<1e-6: o.pop()
                if len(o)>2: s.face(o,mat,soft=True)
    def lathe(s,cx,cy,prof,mat,n=20,sx=1,sy=1,capmat=None,capb=True,capt=True):
        R=[[(cx+r*sx*math.cos(2*math.pi*i/n),cy+r*sy*math.sin(2*math.pi*i/n),z) for i in range(n)] for r,z in prof]
        s.loft(R,mat,capb and prof[0][0]>1e-4,capt and prof[-1][0]>1e-4,capmat)
    def cyl(s,cx,cy,z0,z1,r,mat,n=16,**k): s.lathe(cx,cy,[(r,z0),(r,z1)],mat,n,**k)
    def rod(s,p,q,r,mat,n=8):
        p,q=np.array(p,float),np.array(q,float); d=q-p; L=np.linalg.norm(d); d/=L
        u=np.cross(d,(0,0,1) if abs(d[2])<.9 else (1,0,0)); u/=np.linalg.norm(u); v=np.cross(d,u)
        s.loft([[tuple(c+r*(math.cos(2*math.pi*i/n)*u+math.sin(2*math.pi*i/n)*v)) for i in range(n)] for c in(p,q)],mat)
    def rbox(s,x0,y0,z0,x1,y1,z1,r,mat,rzv=None,seg=3):
        rv=min(rzv or r,(z1-z0)/2*.98); r=min(r,(x1-x0)/2*.98,(y1-y0)/2*.98); R=[]
        T=[18,45,90]
        lay=[(t,z0+rv*(1-math.cos(math.radians(90-t)))*1.0) for t in T]
        lay=[(18,z0),(48,z0+rv*.35),(90,z0+rv)]+[(90,z1-rv),(48,z1-rv*.35),(18,z1)]
        for t,z in lay:
            q=r*math.sin(math.radians(t)); ring=[]
            for cx,cy,a0 in((x1-r,y0+r,-90),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)):
                for k in range(seg+1):
                    a=math.radians(a0+90*k/seg); ring.append((cx+q*math.cos(a),cy+q*math.sin(a),z))
            R.append(ring)
        s.loft(R,mat)
    def prism(s,poly,z0,z1,mat,side=None,bottom=None,capt=True,capb=True):
        for p in getattr(poly,'geoms',[poly]):
            p=orient(p.simplify(1e-6)); e=[(x,y) for x,y in p.exterior.coords[:-1]]; H=[[(x,y) for x,y in h.coords[:-1]] for h in p.interiors]
            if capt: s.face([(x,y,z1) for x,y in e],mat,holes=[[(x,y,z1) for x,y in h] for h in H])
            if capb: s.face([(x,y,z0) for x,y in e[::-1]],bottom or mat,holes=[[(x,y,z0) for x,y in h[::-1]] for h in H])
            for ring in[e]+H:
                for i in range(len(ring)):
                    a,b=ring[i],ring[(i+1)%len(ring)]
                    s.face([(*a,z0),(*b,z0),(*b,z1),(*a,z1)],side or mat)
    def text(s,t,x,y,z,h,mat,rot=0,th=.02,plate=None):
        """centred flat 3D lettering, real faces (works in every SketchUp version)"""
        from matplotlib.textpath import TextPath
        from matplotlib.font_manager import FontProperties
        pt=None
        for q in TextPath((0,0),t,size=h,prop=FontProperties(family='DejaVu Sans',weight='bold')).to_polygons():
            if len(q)>3:
                q=Polygon(q).buffer(0); pt=q if pt is None else pt.symmetric_difference(q)
        a,b,c,e=pt.bounds
        if plate:
            with s.push(tr(x,y,z-.03),rz(rot)): s.box(-(c-a)/2-.12,-h*.85,0,(c-a)/2+.12,h*.85,.028,plate)
        with s.push(tr(x,y,z),rz(rot),tr(-(a+c)/2,-(b+e)/2)): s.prism(pt.simplify(h*.012),0,th,mat)
    def write(s,d,M):
        T=lambda m,p: tuple(round(float(v)*IN,7) for v in (m@np.array([*p,1.]))[:3])
        rec=[]; cnt={}
        for m,P,mat,soft,H,U,V,st in s.f:
            pts=[T(m,p) for p in P]; k=frozenset(pts); cnt[k]=cnt.get(k,0)+1; rec.append((k,pts,m,P,mat,soft,H,U,V,st))
        n=0
        for k,pts,m,P,mat,soft,H,U,V,st in rec:
            if cnt[k]>1: continue
            uv=None
            if mat in M.size:
                if st: uv=[(pts[0],(0,0)),(pts[1],(1,0)),(pts[3],(0,1))]
                else:
                    w,h=M.size[mat]; u0,v0=P[0]@U/w,P[0]@V/h
                    q=[P[0],P[0]+U*w,P[0]+V*h]; uv=[(tuple(float(x)*IN for x in (m@np.array([*c,1.]))[:3]),t) for c,t in zip(q,[(u0,v0),(u0+1,v0),(u0,v0+1)])]
            d.add_face(pts,material=M.h[mat],back_material=M.h[mat],front_uv=uv,back_uv=uv,soft_edges=soft,smooth_edges=soft,holes=[[T(m,p) for p in h] for h in H])
            n+=1
        return n
