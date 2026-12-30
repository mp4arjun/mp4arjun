"""Path-traced night view: contemporary wall, up/down sconces, stone pavers in lawn, Kerala planting.
usage: python night_garden.py out.png width samples"""
import bpy,sys,math,random,numpy as np
from mathutils import Vector,Matrix,Euler
out,W,SPP=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); r=random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; C=S.collection
# ---------- materials
def mat(n,fn):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); fn(t,b,next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL')); return m
def N(t,k,**v):
    n=t.nodes.new(k)
    for a,b in v.items():
        if a in n.inputs: n.inputs[a].default_value=b
        else: setattr(n,a,b)
    return n
def noise(t,s,d=6,rough=.6,co='Object'):
    c=N(t,'ShaderNodeTexCoord'); n=N(t,'ShaderNodeTexNoise',Scale=s,Detail=d,Roughness=rough); t.links.new(c.outputs[co],n.inputs['Vector']); return n.outputs['Fac']
def ramp(t,f,stops):
    x=N(t,'ShaderNodeValToRGB'); e=x.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for q,(p,c) in zip(e,stops): q.position=p; q.color=(*c,1)
    t.links.new(f,x.inputs['Fac']); return x.outputs['Color']
def bump(t,b,hs):
    prev=None
    for f,st,d in hs:
        x=N(t,'ShaderNodeBump',Strength=st,Distance=d); t.links.new(f,x.inputs['Height'])
        if prev: t.links.new(prev,x.inputs['Normal'])
        prev=x.outputs['Normal']
    t.links.new(prev,b.inputs['Normal'])
def plaster(t,b,o):
    t.links.new(ramp(t,noise(t,1.1,8),[(.3,(.50,.46,.40)),(.7,(.64,.60,.53))]),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.85; bump(t,b,[(noise(t,9,8,.65),.35,.012),(noise(t,170,3),.3,.002)])
def stone(t,b,o):
    i=N(t,'ShaderNodeObjectInfo'); c=N(t,'ShaderNodeTexCoord'); v=N(t,'ShaderNodeVectorMath',operation='SCALE'); 
    cb=N(t,'ShaderNodeCombineXYZ'); mu=N(t,'ShaderNodeMath',operation='MULTIPLY'); mu.inputs[1].default_value=40; t.links.new(i.outputs['Random'],mu.inputs[0]); t.links.new(mu.outputs[0],cb.inputs[0]); t.links.new(mu.outputs[0],cb.inputs[1])
    ad=N(t,'ShaderNodeVectorMath',operation='ADD'); t.links.new(c.outputs['Object'],ad.inputs[0]); t.links.new(cb.outputs[0],ad.inputs[1])
    f=[]
    for s,d in((2.2,9),(14,9),(90,4)): n=N(t,'ShaderNodeTexNoise',Scale=s,Detail=d,Roughness=.65); t.links.new(ad.outputs[0],n.inputs['Vector']); f.append(n.outputs['Fac'])
    base=ramp(t,f[0],[(.3,(.115,.110,.105)),(.5,(.20,.19,.175)),(.72,(.29,.27,.24))]); hs=N(t,'ShaderNodeHueSaturation'); mr=N(t,'ShaderNodeMapRange'); mr.inputs['To Min'].default_value=.75; mr.inputs['To Max'].default_value=1.25; t.links.new(i.outputs['Random'],mr.inputs['Value']); t.links.new(mr.outputs[0],hs.inputs['Value']); t.links.new(base,hs.inputs['Color']); t.links.new(hs.outputs[0],b.inputs['Base Color'])
    m2=N(t,'ShaderNodeMapRange'); m2.inputs['From Min'].default_value=.35; m2.inputs['From Max'].default_value=.65; m2.inputs['To Min'].default_value=.16; m2.inputs['To Max'].default_value=.62; t.links.new(f[0],m2.inputs['Value']); t.links.new(m2.outputs[0],b.inputs['Roughness'])
    bump(t,b,[(f[0],.5,.02),(f[1],.55,.012),(f[2],.3,.003)])
def leaf(a,c,rough=.35):
    def fn(t,b,o):
        i=N(t,'ShaderNodeObjectInfo'); col=ramp(t,i.outputs['Random'],[(0,a),(1,c)]); t.links.new(col,b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough
        tr=N(t,'ShaderNodeBsdfTranslucent'); hs=N(t,'ShaderNodeHueSaturation',Value=1.7,Saturation=1.1); t.links.new(col,hs.inputs['Color']); t.links.new(hs.outputs[0],tr.inputs['Color']); mx=N(t,'ShaderNodeMixShader'); mx.inputs[0].default_value=.38; t.links.new(b.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs['Surface'])
    return fn
def flat(c,ro=.5,me=0): 
    def fn(t,b,o): b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=ro; b.inputs['Metallic'].default_value=me
    return fn
def wood(t,b,o):
    c=N(t,'ShaderNodeTexCoord'); m=N(t,'ShaderNodeMapping'); m.inputs['Scale'].default_value=(14,14,.9); t.links.new(c.outputs['Object'],m.inputs[0]); n=N(t,'ShaderNodeTexNoise',Scale=2.5,Detail=8); t.links.new(m.outputs[0],n.inputs['Vector']); t.links.new(ramp(t,n.outputs['Fac'],[(.3,(.10,.043,.018)),(.7,(.25,.12,.052))]),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.42; bump(t,b,[(n.outputs['Fac'],.25,.004)])
def bark(t,b,o): t.links.new(ramp(t,noise(t,6),[(.3,(.10,.085,.07)),(.7,(.24,.21,.175))]),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.9; bump(t,b,[(noise(t,30),.6,.02)])
def glow(c,s):
    def fn(t,b,o): b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=s
    return fn
WARM=(1,.45,.13)   # about 3000 K
M={k:mat(k,f) for k,f in dict(plaster=plaster,stone=stone,wood=wood,bark=bark,metal=flat((.012,.012,.013),.35,.6),slab=flat((.42,.40,.37),.7),soil=flat((.030,.020,.013),.95),earth=flat((.022,.035,.012),.95),grass=leaf((.06,.17,.02),(.13,.30,.04),.42),palm=leaf((.035,.10,.02),(.075,.16,.03),.38),banana=leaf((.05,.17,.03),(.13,.29,.05),.30),dark=leaf((.018,.075,.02),(.05,.13,.035),.28),stem=flat((.12,.17,.06),.45),nut=flat((.16,.17,.04),.4),lens=glow(WARM,30),window=glow((1,.66,.34),2.2)).items()}
def mesh(n,V,F,m,smooth=False):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V],[],F); me.materials.append(M[m]); me.update()
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(F))
    return me
def obj(me,loc=(0,0,0),rot=(0,0,0),s=1,n=None):
    o=bpy.data.objects.new(n or me.name,me); o.location=loc; o.rotation_euler=rot; o.scale=(s,s,s) if not hasattr(s,'__len__') else s; C.objects.link(o); return o
def box(x0,y0,z0,x1,y1,z1,m,bev=.0,n='box'):
    cx,cy,cz=(x0+x1)/2,(y0+y1)/2,(z0+z1)/2; a,b,c=(x1-x0)/2,(y1-y0)/2,(z1-z0)/2
    V=[(i*a,j*b,k*c) for i in(-1,1) for j in(-1,1) for k in(-1,1)]; F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=obj(mesh(n,V,F,m),(cx,cy,cz))
    if bev: q=o.modifiers.new('b','BEVEL'); q.width=bev; q.segments=3
    return o
def tube(P,R,m,n=10):
    V=[];F=[]
    for i,(p,q) in enumerate(zip(P,R)):
        for k in range(n): a=2*math.pi*k/n; V.append((p[0]+q*math.cos(a),p[1]+q*math.sin(a),p[2]))
        if i:
            for k in range(n): F.append(((i-1)*n+k,(i-1)*n+(k+1)%n,i*n+(k+1)%n,i*n+k))
    return mesh('tube',V,F,m,True)
# ---------- architecture
box(-9,0,0,-1.6,5,4.1,'plaster',.01); box(-9.6,-1.15,4.1,-.9,5.2,4.36,'slab',.012)      # taller block with floating slab
box(-1.6,.12,0,13,.36,2.75,'plaster',.01); box(-1.6,.06,2.75,13.05,.42,2.83,'slab',.006)   # garden wall + coping
for i in range(17): box(-1.55+i*.105,-.02,.02,-1.50+i*.105,.115,2.72,'wood',.004)          # vertical teak screen
box(-7.2,-.03,.35,-5.3,.02,2.9,'metal',.004); box(-7.13,-.036,.42,-6.28,-.031,2.83,'window'); box(-6.22,-.036,.42,-5.37,-.031,2.83,'window')
def spot(x,y,z,up,e,ang=74,col=WARM,rot=None,size=.025,bl=.35):
    d=bpy.data.lights.new('s','SPOT'); d.energy=e; d.color=col; d.spot_size=math.radians(ang); d.spot_blend=bl; d.shadow_soft_size=size; o=bpy.data.objects.new('s',d); o.location=(x,y,z); o.rotation_euler=rot or ((math.pi,0,0) if up else (0,0,0)); C.objects.link(o); return o
for x,y,z in [(-2.35,0,2.05),(-4.55,0,2.05)]+[(1.35+i*2.35,.12,1.62) for i in range(5)]:
    box(x-.075,y-.15,z-.075,x+.075,y-.02,z+.075,'metal',.004); box(x-.03,y-.021,z-.03,x+.03,y,z+.03,'metal')
    for s in(-1,1): box(x-.055,y-.135,z+s*.0752-.001,x+.055,y-.035,z+s*.0752+.001,'lens'); spot(x,y-.085,z+s*.082,s>0,125)
# ---------- ground, bed, pavers
g=box(-14,-14,-.3,22,16,0,'earth')
box(-1.6,-.62,.0,13,.12,.035,'soil'); box(-1.6,-.66,-.02,13,-.62,.07,'metal')
PV=[]
def paver(x,y,s=.92):
    n=14; V=[];F=[]; rr=random.Random(int(x*100+y*977)); h=s/2
    o=box(x-h,y-h,-.05,x+h,y+h,.045+rr.uniform(-.004,.006),'stone',.012,'paver'); o.rotation_euler=(rr.uniform(-.004,.004),rr.uniform(-.004,.004),rr.uniform(-.008,.008)); PV.append((x,y,h+.012))
for i in range(-8,13):
    for j in range(2): paver(i*1.06+.35,-1.75-j*1.06)
for j in range(2,9):
    for i in(0,1): paver(-3.89+i*1.06,-1.75-j*1.06)
# ---------- lawn: instanced tufts, kept off the stones
tufts=[]
for k in range(5):
    V=[];F=[]
    for q in range(46):
        x,y=r.gauss(0,.034),r.gauss(0,.034); a=r.uniform(0,6.28); h=r.uniform(.035,.062); w=.0021; lean=r.uniform(.1,.7)*h; c,s=math.cos(a),math.sin(a); b=len(V)
        for t,ww in((0,1),(.55,.8),(1,.08)):
            X,Y=x+c*lean*t*t,y+s*lean*t*t; V+= [(X-s*w*ww,Y+c*w*ww,h*t),(X+s*w*ww,Y-c*w*ww,h*t)]
        F+=[(b,b+1,b+3,b+2),(b+2,b+3,b+5,b+4)]
    tufts.append(mesh(f'tuft{k}',V,F,'grass'))
cam=Vector((-3.9,-6.7,1.25)); cnt=0
def ok(x,y): return y<-.67 and all(abs(x-a)>h-.004 or abs(y-b)>h-.004 for a,b,h in PV)
by={}
for a,b,h in PV: by.setdefault((round(a),round(b)),[]).append((a,b,h))
def okf(x,y):
    if y>-.68 and x>-1.6 or y>-.02: return False
    for i in(-1,0,1):
        for j in(-1,0,1):
            for a,b,h in by.get((round(x)+i,round(y)+j),()):
                if abs(x-a)<h and abs(y-b)<h: return False
    return True
y=-7.4
while y<0:
    x=-9
    while x<13:
        d=math.hypot(x-cam.x,y-cam.y); st=.034 if d<4.5 else .044 if d<8 else .062
        px,py=x+r.uniform(-.5,.5)*st,y+r.uniform(-.5,.5)*st
        if okf(px,py) and (d>1.2): obj(tufts[cnt%5],(px,py,-.004),(0,0,r.uniform(0,6.28)),r.uniform(.85,1.2)*(1 if d<8 else 1.35)); cnt+=1
        x+=st*(1 if d<8 else 1.0)
    y+=.044
print('tufts',cnt,flush=True)
# ---------- plants
def frond(L=3.6,pairs=74,droop=1.25,wid=.62,seed=0):
    q=random.Random(seed); V=[];F=[]; pts=[]; x=z=0; n=40
    for i in range(n+1): t=i/n; pts.append(Vector((x,0,z))); e=.55-droop*t**1.35*1.5; x+=L/n*math.cos(e); z+=L/n*math.sin(e)
    at=lambda t:(lambda f,i:pts[i].lerp(pts[min(n,i+1)],f-i))(t*n,min(n,int(t*n)))
    for i in range(n):
        w0,w1=.028*(1-i/n)+.004,.028*(1-(i+1)/n)+.004; b=len(V); a,c=pts[i],pts[i+1]; V+=[a+Vector((0,-w0,0)),a+Vector((0,w0,0)),c+Vector((0,w1,0)),c+Vector((0,-w1,0)),a+Vector((0,0,-w0*1.3)),c+Vector((0,0,-w1*1.3))]; F+=[(b,b+1,b+2,b+3),(b+1,b+4,b+5,b+2),(b+4,b,b+3,b+5)]
    for k in range(pairs):
        t=.16+.84*k/pairs; p=at(t); d=(at(min(1,t+.02))-at(t-.02)).normalized(); up=Vector((-d.z,0,d.x)); l=wid*(math.sin(math.pi*(.12+.80*(t-.1))))**.7*q.uniform(.88,1.1)
        for s in(-1,1):
            dr=(d*.62+Vector((0,s*1.0,0))+up*.22).normalized(); b=len(V); w=.021; sd=d*.9-dr*.3; sd.normalize()
            for u,ww in((0,.45),(.35,1),(.7,.75),(1,.05)): c=p+dr*l*u+Vector((0,0,-.62*l*u*u*(1+.4*q.random()))); V+=[c-sd*w*ww,c+sd*w*ww]
            for m in range(3): F.append((b+2*m,b+2*m+1,b+2*m+3,b+2*m+2))
    return mesh('frond',V,F,'palm')
FR=[frond(seed=i,droop=d) for i,d in enumerate((.85,1.1,1.4,1.0))]
FERN=[frond(1.0,40,1.5,.30,9),frond(1.1,44,1.2,.34,10)]
for f in FERN: f.materials.clear(); f.materials.append(M['dark'])
def palm(x,y,h,lean=(0,0),seed=1):
    q=random.Random(seed); P=[];R=[]; n=60
    for i in range(n+1): t=i/n; P.append((lean[0]*t**1.8,lean[1]*t**1.8,h*t)); R.append((.15-.055*t+.10*math.exp(-t*16))*(1+.05*(i%2)))
    obj(tube(P,R,'bark',14),(x,y,0)); top=(x+lean[0],y+lean[1],h-.05)
    for i in range(24): obj(FR[i%4],top,(q.uniform(-.25,.25),-(1.0-1.55*(i/24))+q.uniform(-.1,.1),i*2.399),q.uniform(.85,1.08))
    for i in range(9): a=i*.7; nb=bpy.data.meshes.get('nut') or tube([(0,0,-.15),(0,0,-.11),(0,0,0),(0,0,.1),(0,0,.15)],[.01,.09,.125,.08,.01],'nut',14); nb.name='nut'; obj(nb,(top[0]+.26*math.cos(a),top[1]+.26*math.sin(a),top[2]-.28-.1*(i%3)))
def bleaf(L=2.1,w=.30,droop=1.1,seed=0,m='banana'):
    q=random.Random(seed); V=[];F=[]; n=54; x=z=0; P=[]
    for i in range(n+1): t=i/n; e=.75-droop*1.5*t**1.5; P.append((x,z,e)); x+=L/n*math.cos(e); z+=L/n*math.sin(e)
    for s in(-1,1):
        sag=.2
        for i in range(n):
            if q.random()<.13: sag=q.uniform(.12,.42)
            t0,t1=i/n,(i+1)/n; W0,W1=[w*math.sin(math.pi*min(1,.06+.94*t))**.55 if t<.995 else .01 for t in(t0,t1)]; b=len(V); g=.0 if q.random()>.13 else .012
            for (X,Z,e),WW,sh in((P[i],W0,g),(P[i+1],W1,0)):
                for u in(0,.5,1): V.append((X+sh-math.sin(e)*.10*WW*u,s*WW*u,Z+.16*WW*math.sin(u*2.2)-sag*WW*u*u+.008*math.sin(i*1.7)*u))
            for k in range(2): F.append((b+k,b+k+1,b+k+4,b+k+3) if s>0 else (b+k+3,b+k+4,b+k+1,b+k))
    for i in range(n): a,c=P[i],P[i+1]; ww=.022*(1-i/n)+.004; b=len(V); V+=[(a[0],-ww,a[1]+.004),(a[0],ww,a[1]+.004),(c[0],ww,c[1]+.004),(c[0],-ww,c[1]+.004)]; F.append((b,b+1,b+2,b+3))
    return mesh('bleaf',V,F,m,True)
BL=[bleaf(seed=i,droop=d,w=wd) for i,(d,wd) in enumerate(((.8,.30),(1.1,.34),(1.35,.31),(.95,.28)))]; CL=[bleaf(.85,.25,1.5,20+i,'dark') for i in range(3)]
def banana(x,y,h,seed=1,k=9):
    q=random.Random(seed); obj(tube([(0,0,0),(0,0,h*.5),(0,0,h)],[.12,.095,.05],'stem',12),(x,y,0))
    for i in range(k): obj(BL[i%4],(x,y,h-.12*q.random()),(q.uniform(-.2,.2),-.62+.95*i/k+q.uniform(-.1,.1),i*2.399+seed),q.uniform(.85,1.2))
def clump(x,y,LL,k,s,seed,z=.02):
    q=random.Random(seed)
    for i in range(k): obj(LL[i%len(LL)],(x+q.uniform(-.06,.06),y+q.uniform(-.06,.06),z),(q.uniform(-.2,.2),-1.05+.95*i/k,i*2.399+q.uniform(-.3,.3)),s*q.uniform(.75,1.15))
for i,(x,y,h,l) in enumerate(((.8,3.0,8.0,(.7,-.4)),(3.6,4.6,9.4,(-.8,.2)),(6.2,2.6,7.0,(.9,-.5)),(9.4,4.4,9.0,(-.6,-.3)),(12.2,3.0,7.4,(.5,-.6)),(5.0,8.0,11,(.9,0)),(1.5,8.5,11.5,(-.7,.3)),(11,8.5,11,(.4,.2)),(15,6,8.5,(-.8,0)))): palm(x,y,h,l,i+1)
for i,(x,y,h) in enumerate(((.1,1.5,2.5),(1.9,1.3,2.9),(2.9,2.2,3.3),(4.7,1.4,2.6),(5.6,2.0,3.1),(7.6,1.4,2.8),(8.6,2.3,3.4),(10.3,1.5,2.7),(11.6,1.9,3.0),(13.6,.8,2.6),(14.2,-.8,2.3),(15.2,.6,3.0))): banana(x,y,h,i+3)
for i in range(120): clump(r.uniform(-1,22),r.uniform(3,12),(CL,FERN,BL)[i%3],10,r.uniform(1.6,2.6) if i%3<2 else r.uniform(.9,1.4),i,r.uniform(.6,2.4))
for i in range(34): x=r.uniform(13.4,21); clump(x,r.uniform(-7,4),(CL,FERN,BL)[i%3],12,r.uniform(1.5,2.5) if i%3<2 else r.uniform(.8,1.2),400+i,r.uniform(0,1.2))
for i,(x,y,h,l) in enumerate(((17,-1,7.5,(-.7,-.3)),(19,2.5,9,(.4,0)),(20.5,-4,8,(-.9,.2)))): palm(x,y,h,l,30+i)
for i in range(26): x=-1.25+i*.55; clump(x+r.uniform(-.1,.1),-.27+r.uniform(-.06,.06),FERN if i%3 else CL,13 if i%3 else 9,r.uniform(.50,.70),100+i,.03)
for i in range(16): clump(13.6+r.uniform(0,2.5),r.uniform(-6,0),CL if i%2 else FERN,12,r.uniform(1.0,1.7),200+i)
for i in range(4): banana(14.5+i*.9,-2.2-i*1.2,2.2+.3*(i%2),50+i)
# ---------- garden uplights behind the wall, dusk sky
for x,y in((.9,2.4),(3.4,3.6),(6.0,2.0),(9.1,3.6),(12,2.4)): spot(x,y-.6,.4,True,1500,120,(1,.74,.46),(math.pi-.22,0,0),.06,.8)
spot(12.6,-2.5,.3,True,700,130,(1,.74,.46),(math.pi,.55,0),.05,.9)
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; t=w.node_tree; bg=t.nodes['Background']; c=N(t,'ShaderNodeTexCoord'); sx=N(t,'ShaderNodeSeparateXYZ'); t.links.new(c.outputs['Generated'],sx.inputs[0]); t.links.new(ramp(t,sx.outputs['Z'],[(0,(.17,.13,.15)),(.10,(.085,.105,.19)),(.45,(.016,.034,.095)),(1,(.006,.014,.045))]),bg.inputs['Color']); bg.inputs['Strength'].default_value=1.15
d=bpy.data.lights.new('moon','SUN'); d.energy=.22; d.angle=.05; d.color=(.6,.75,1); o=bpy.data.objects.new('moon',d); o.rotation_euler=(.7,-.5,.3); C.objects.link(o)
NOWALL=bpy.data.collections.new('nowall')   # the spill light skips the plaster so the sconce beams stay crisp
for o in list(C.objects):
    if o.type=='MESH' and o.data.materials[0].name in('plaster','slab'): NOWALL.objects.link(o)
for q in NOWALL.collection_objects: q.light_linking.link_state='EXCLUDE'
def soft(x,y,z,tx,ty,e,size,col):
    d=bpy.data.lights.new('a','AREA'); d.energy=e; d.size=size; d.color=col; o=bpy.data.objects.new('a',d); o.location=(x,y,z); o.rotation_euler=(Vector((tx,ty,0))-Vector((x,y,z))).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.light_linking.receiver_collection=NOWALL; C.objects.link(o)
soft(-5,-10,5,1.5,-3.5,270,3,(1,.72,.42)); soft(9,-9,5.5,7,-3,250,3,(1,.74,.46))   # spill from the veranda, out of frame
for x,y,h,a,b_ in((.8,3,8,.7,-.4),(3.6,4.6,9.4,-.8,.2),(6.2,2.6,7,.9,-.5),(9.4,4.4,9,-.6,-.3),(12.2,3,7.4,.5,-.6),(17,-1,7.5,-.7,-.3)):  # crown uplights
    e=Vector((x+a*.5,y-1.5,3.0)); spot(e.x,e.y,e.z,True,1100,75,(1,.78,.5),(Vector((x+a,y+b_,h))-e).to_track_quat('-Z','Y').to_euler(),.06,.8)
# ---------- camera + render
cd=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cd); C.objects.link(co); co.location=cam; co.rotation_euler=(Vector((2.75,.0,1.62))-cam).to_track_quat('-Z','Y').to_euler(); cd.lens=25; cd.dof.use_dof=True; cd.dof.focus_distance=8; cd.dof.aperture_fstop=5.6; S.camera=co
S.render.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.samples=SPP; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.use_denoising=True; c.max_bounces=7; c.diffuse_bounces=4; c.glossy_bounces=3; c.sample_clamp_indirect=5; c.use_light_tree=True
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Punchy'; S.view_settings.exposure=.8
S.render.resolution_x=W; S.render.resolution_y=W*9//16; S.render.image_settings.file_format='PNG'; S.render.filepath=out; bpy.ops.render.render(write_still=True)
