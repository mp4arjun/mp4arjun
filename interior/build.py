"""Builds the interior-designed SketchUp model from the ground-floor plan. All plan dims in metres,
origin = front-left outer corner of the building, +Y = towards the back of the plot."""
import math, json, sys, os, numpy as np
from shapely.geometry import box as B, Polygon
from shapely.ops import unary_union
from openskp import create
from geo import *
import furniture as F, style as Y
OUT=sys.argv[1] if len(sys.argv)>1 else 'Kerala_House_Interior.skp'
b=create(); b.set_document_options(length_unit=2,length_precision=0); M=Mats(b)
# ---- materials
for n,f,w,h in [('Teak','teak',1.6,.4),('Oak','oak',1.6,.4),('Walnut','walnut',1.6,.4),('Floor wood','floor_wood',1.6,.8),('Floor marble','floor_marble',1.2,1.2),
 ('Marble white','marble_white',1.5,1.5),('Granite','granite',.5,.5),('Tile grey','tile_grey',.6,.6),('Tile bath','tile_bath',1.2,1.2),('Tile green','tile_green',.6,.6),('Tile blue','tile_blue',.6,.6),
 ('Tile subway','tile_subway',.6,.6),('Athangudi','athangudi',.4,.4),('Laterite','laterite',.8,.8),('Grass','grass',2,2),('Pebbles','pebbles',.9,.9),('Paver','paver',1.2,1.2),
 ('Fabric cream','fab_cream',.4,.4),('Fabric grey','fab_grey',.4,.4),('Fabric green','fab_green',.4,.4),('Fabric blue','fab_blue',.4,.4),('Fabric rust','fab_rust',.4,.4),('Fabric mustard','fab_mustard',.4,.4),
 ('Fabric white','fab_white',.4,.4),('Fabric taupe','fab_taupe',.4,.4),('Leather tan','leather',.5,.5),('Rug A','rug_a',1,1),('Art 1','art_1',1,1),('Art 2','art_2',1,1),('Art 3','art_3',1,1),
 ('Wallpaper tropical','wallpaper_tropical',2.92,2.55),('Fabric procession','fab_procession',2.0,.84),('Mural gold','mural_gold',1,1),('Motif 1','motif_1',1,1),('Motif 2','motif_2',1,1),('Motif 3','motif_3',1,1),('Motif 4','motif_4',1,1),('Veneer','veneer',1.1,1.1),('Veneer peacock','veneer_peacock',1,1),
 ('Wallcover check','wall_check',.8,.8),('Fabric check','fab_check',.6,.6),('Wall limewash','limewash',2.4,2.4),('Wall linen','wall_linen',.9,.9),('Floor greige','floor_greige',1.2,1.2),('Fabric boucle','fab_boucle',.3,.3),('Fabric olive','fab_olive',.4,.4),('Rug brown','rug_brown',1,1),('Kids blind','kids_blind',1,1),('Travertine','tile_bath',2.5,2.5),('Textile red','textile_red',1,1),('Textile green','textile_green',1,1),('Textile band','textile_band',1,1)]: M.tex(n,f,w,h)
for n,c in dict([('Wall white',(244,240,232)),('Wall ceiling',(250,249,246)),('Wall sage',(190,202,182)),('Wall blue',(184,200,212)),('Wall clay',(222,190,166)),('Wall taupe',(208,194,178)),('Wall gold',(240,222,184)),('Wall exterior',(240,234,222)),
 ('Laminate cream',(236,229,214)),('Laminate green',(112,134,114)),('Black matt',(38,38,40)),('Black gloss',(18,19,22)),('Brass',(196,154,84)),('Steel',(176,178,180)),('Chrome',(208,210,213)),('Mirror',(202,214,218)),
 ('Ceramic white',(247,246,243)),('Ceramic green',(92,122,108)),('Lamp glow',(255,226,170)),('LED warm',(255,214,140)),('Leaf',(62,108,50)),('Leaf light',(104,146,72)),('Bark',(110,84,62)),('Soil',(70,52,40)),
 ('Label',(40,44,48)),('Dimension',(196,40,32)),('Plinth',(120,112,104)),('Car white',(236,237,238)),('Car blue',(58,82,110)),('Roof tile',(150,78,56)),('Terracotta',(142,52,40)),('Teal',(28,92,96))]).items(): M.col(n,c)
M.col('Glass',(190,220,225),.28); M.col('Water',(96,140,140),.7)
# ---- tags
L={n:b.add_layer(n,color=c,hidden=h) for n,c,h in [('01 Walls',(200,200,200),0),('02 Floors',(170,140,110),0),('03 False ceiling + lights',(255,230,160),1),('04 Roof slab',(150,90,70),1),('05 Doors',(140,90,50),0),('06 Windows',(90,150,190),0),
 ('07 Curtains',(200,120,90),0),('08 Furniture',(110,80,60),0),('09 Kitchen + wardrobes',(110,134,114),0),('10 Bath fittings',(90,150,190),0),('11 Decor + plants',(80,140,70),0),('12 Courtyard',(60,140,60),0),('13 Exterior',(90,130,60),0),('14 Room names',(20,20,20),1),('15 Dimensions',(200,30,30),1)]}
W,FL,CE,RO,DO,WI,CU,FU,KI,BA,DE,CO,EX,LB,DM=list(L)
todo=[]; stats={}; cache={}
def make(name,fn,*a,**k):
    g=Geo(); fn(g,*a,**k); d=b.add_component_definition(name)
    with d: n=g.write(d,M)
    stats[name]=n; return d
def put(name,tag,x,y,rot,fn,*a,z=0,**k):
    pre,_,last=name.partition('|'); base=(pre+' '+last if pre in('Door','Window','Portal','Ceiling') else last or pre); base=base[0].upper()+base[1:]
    key=(fn.__name__ if fn.__name__!='<lambda>' else name,repr(a),repr(sorted(k.items())))
    if key not in cache:
        nm=base; i=2
        while nm in stats: nm=f'{base} {i}'; i+=1
        cache[key]=make(nm,fn,*a,**k)
    todo.append((cache[key],name.replace('|',' - '),x,y,z,rot,tag))
H=3.15; DH=2.1
# ---- rooms (clear internal rectangles)
R=dict(living=(11.1,.2,15.8,5.9),foyer=(6.1,3.1,10.9,5.9),bed1=(.2,6.1,4.9,10.9),bath1=(.2,11.1,2.7,12.9),dress1=(2.9,11.1,4.9,12.9),stair=(.2,13.1,4.9,15.5),bath2=(.2,15.7,2.7,17.4),dress2=(2.9,15.7,4.9,17.4),bed2=(.2,17.6,4.9,21.8),
 powder=(14.1,6.1,15.8,7.9),kitchen=(11.1,12.1,15.8,15.9),work=(11.1,16.1,15.8,18.1),store=(11.1,18.3,13.4,19.9),laundry=(13.6,18.3,15.8,19.9),pooja=(9.1,18.1,10.9,19.9),dress3=(11.1,20.1,12.9,21.9),bath3=(13.1,20.1,15.8,21.9),bed3=(11.1,22.1,15.8,26.4),
 master=(6.7,26.6,11.9,30.8),dressM=(12.1,26.6,13.9,30.8),bathM=(14.1,26.6,15.8,30.8))
P={k:B(*v) for k,v in R.items()}
shell=unary_union([B(0,5.9,16,22),B(5.9,2.9,11.1,6.1),B(10.9,0,16,6.1),B(6.5,21.8,16,31)])
CY=B(6.5,12.2,9.5,16.2); CYI=B(6.7,12.4,9.3,16.0)
hall=unary_union([B(5.1,6.1,10.9,21.8),B(6.7,21.7,10.9,26.4),B(10.8,8.1,15.8,11.9),B(10.8,6.1,13.9,8.11)]).difference(B(8.9,17.9,11.2,20.1))
wall2d=shell.difference(unary_union(list(P.values())+[hall]))
# openings: (axis,wall centre,start,end,z0,z1)
windows=dict(bed1W=('y',.1,7.62,9.42,.9,2.1),bath1=('y',.1,11.7,12.3,1.5,2.1),stairW=('y',.1,13.74,14.9,1.2,2.7),bath2=('y',.1,16.23,16.83,1.5,2.1),bed2W=('y',.1,18.8,20.6,.9,2.1),bed2N=('x',21.9,1.6,3.4,.9,2.1),passN=('x',21.9,5.3,6.3,.9,2.1),
 masW=('y',6.6,28.03,29.8,.9,2.1),masN=('x',30.9,8.3,10.3,.6,2.1),dresMN=('x',30.9,12.62,13.4,1.5,2.1),bathM=('y',15.9,28.82,29.42,1.5,2.1),bed3E=('y',15.9,23.3,25.1,.9,2.1),bath3=('y',15.9,20.73,21.3,1.5,2.1),laun=('y',15.9,18.9,19.5,1.5,2.1),
 kitE=('y',15.9,13.04,15.02,1.1,2.1),dinE=('y',15.9,9.03,11.0,.6,2.1),powE=('y',15.9,6.71,7.31,1.5,2.1),livE=('y',15.9,2.0,4.0,.6,2.1),livS=('x',.1,12.3,14.7,.6,2.1),foyS=('x',3.0,9.6,10.6,.6,2.1))
doors=dict(main=('x',3.0,7.92,9.08,'L',1),bed1=('y',5.0,6.41,7.41,'R',1),bath1=('y',2.8,11.4,12.2,'L',1),bath2=('y',2.8,16.3,17.1,'R',1),bed2=('y',5.0,17.9,18.9,'L',1),kitDin=('x',12.0,11.41,12.42,'L',1),kitWork=('x',16.0,11.41,12.3,'L',1),store=('x',18.2,11.5,12.4,'R',1),
 laundry=('x',18.2,13.9,14.8,'L',1),workExt=('y',15.9,16.83,17.73,'R',1),pooja=('y',9.0,18.53,19.5,'L',1),bath3=('y',13.0,20.72,21.52,'L',-1),bed3=('y',11.0,25.22,26.2,'R',-1),master=('x',26.5,7.0,8.0,'L',1),bathM=('y',14.0,27.02,27.8,'R',-1),powder=('y',14.0,6.61,7.41,'R',-1))
opens=dict(foyFam=('x',6.0,7.0,10.0,0,2.4),foyLiv=('y',11.0,3.63,5.03,0,2.4),dress1=('x',11.0,3.39,4.3,0,2.1),dress2=('x',17.5,3.39,4.3,0,2.1),stair=('y',5.0,13.1,15.5,0,2.6),dress3=('x',22.0,11.5,12.4,0,2.1),dressM=('y',12.0,27.02,27.94,0,2.1),slider=('y',6.6,22.82,25.42,0,2.3))
cuts=[(o[0],o[1],o[2],o[3],o[4],o[5]) for o in list(windows.values())+list(opens.values())]+[(d[0],d[1],d[2],d[3],0,DH) for d in doors.values()]
def crect(c): return (c[2],c[1]-.101,c[3],c[1]+.101) if c[0]=='x' else (c[1]-.101,c[2],c[1]+.101,c[3])
# ---- walls: boolean on a cell grid, coplanar cells merged back into clean SketchUp faces
wallmat=dict(living='Wall limewash',hall='Wall limewash',bed1='Wall limewash',bed2='Wall white',bed3='Wall linen',master='Wall linen',pooja='Wall gold',bath1='Tile green',bath2='Tile blue',bath3='Tile bath',bathM='Tile bath',powder='Tile green',kitchen='Tile subway',work='Tile subway',laundry='Tile subway')
def room_at(x,y):
    for k,(a,c,d,e) in R.items():
        if a<x<d and c<y<e: return k
    return 'hall' if hall.contains(Point(x,y)) else None
from shapely.geometry import Point
def build_walls(g):
    xs=sorted({round(v,4) for p in getattr(wall2d,'geoms',[wall2d]) for r in [p.exterior,*p.interiors] for v,_ in r.coords}|{c[k] for c in cuts if c[0]=='x' for k in(2,3)})
    ys=sorted({round(v,4) for p in getattr(wall2d,'geoms',[wall2d]) for r in [p.exterior,*p.interiors] for _,v in r.coords}|{c[k] for c in cuts if c[0]=='y' for k in(2,3)})
    zs=sorted({0,H}|{z for c in cuts for z in c[4:]})
    nx,ny,nz=len(xs)-1,len(ys)-1,len(zs)-1; S=np.zeros((nx+2,ny+2,nz+2),bool); cx=[(p+q)/2 for p,q in zip(xs,xs[1:])]; cy=[(p+q)/2 for p,q in zip(ys,ys[1:])]; cz=[(p+q)/2 for p,q in zip(zs,zs[1:])]
    rc=[(crect(c),c[4],c[5]) for c in cuts]
    for i,x in enumerate(cx):
        for j,y in enumerate(cy):
            if not wall2d.contains(Point(x,y)): continue
            for k,z in enumerate(cz): S[i+1,j+1,k+1]=not any(r[0]<x<r[2] and r[1]<y<r[3] and z0<z<z1 for r,z0,z1 in rc)
    grp={}; C=(cx,cy,cz); E=(xs,ys,zs)
    for i,j,k in zip(*np.nonzero(S)):
        for ax in range(3):
            for s in(-1,1):
                q=[i,j,k]; q[ax]+=s
                if S[tuple(q)]: continue
                idx=[i-1,j-1,k-1]; pl=E[ax][idx[ax]+(s>0)]
                if ax==2: mat='Wall white'
                else:
                    pt=[cx[idx[0]],cy[idx[1]]]; pt[ax]=pl+s*.04; rm=room_at(*pt)
                    if rm is None: mat='Wall exterior' if not wall2d.contains(Point(*pt)) else 'Wall white'
                    else: mat=wallmat.get(rm,'Wall white')
                    if wall2d.contains(Point(*pt)): mat='Wall white'
                o=[a for a in range(3) if a!=ax]
                grp.setdefault((ax,s,pl,mat),[]).append(B(E[o[0]][idx[o[0]]],E[o[1]][idx[o[1]]],E[o[0]][idx[o[0]]+1],E[o[1]][idx[o[1]]+1]))
    for (ax,s,pl,mat),cells in grp.items():
        u=unary_union(cells)
        for p in getattr(u,'geoms',[u]):
            p=orient(p.simplify(1e-7)); flip=(s<0)!=(ax==1)
            def to3(r):
                pts=[(pl,a,c) if ax==0 else (a,pl,c) if ax==1 else (a,c,pl) for a,c in list(r.coords)[:-1]]; return pts[::-1] if flip else pts
            g.face(to3(p.exterior),mat,holes=[to3(h) for h in p.interiors])
put('Walls',W,0,0,0,build_walls)
# ---- floors
fm=dict(living='Floor marble',foyer='Floor marble',stair='Floor marble',kitchen='Tile grey',work='Tile grey',store='Tile grey',laundry='Tile grey',pooja='Marble white',**{k:'Floor greige' for k in('bed1','bed2','bed3','master')},**{k:'Floor wood' for k in('dress1','dress2','dress3','dressM')},**{k:'Tile grey' for k in('bath1','bath2','bath3','bathM','powder')})
def floors(g):
    grp={}
    for k,p in P.items(): grp.setdefault(fm[k],[]).append(p)
    border=CY.buffer(.8,join_style=2).difference(CY); lounge=B(6.7,21.8,10.9,26.4)
    grp['Athangudi']=[border]; grp['Floor wood'].append(lounge); 
    used=unary_union([unary_union(v) for v in grp.values()]); rest=shell.difference(used).difference(CY)
    grp['Floor marble'].append(rest.intersection(hall)); 
    th=rest.difference(hall).intersection(unary_union([B(*crect(c)) for c in cuts if c[4]==0])); grp['Granite']=[th]
    for m,v in grp.items():
        u=unary_union(v)
        for p in getattr(u,'geoms',[u]):
            if p.geom_type!='Polygon' or p.area<1e-3: continue
            p=orient(p.simplify(1e-6)); g.face([(x,y,0) for x,y in p.exterior.coords[:-1]],m,holes=[[(x,y,0) for x,y in h.coords[:-1]] for h in p.interiors])
put('Floor finishes',FL,0,0,0,floors)
def plinth(g):
    g.prism(shell.difference(CY),-.45,-.012,'Plinth'); g.prism(B(5.9,0,10.9,2.9),-.45,0,'Floor marble',side='Plinth')
    for i in range(2): g.box(6.8,-.3*(i+1),-.45,9.8,-.3*i,-.15*(i+1),'Granite')
    g.box(0,0,-.45,5.9,5.9,-.30,'Paver')
put('Plinth, sit-out and steps',FL,0,0,0,plinth)
# ---- doors / windows
def door(g,w,hinge,sw,kind):
    m='Teak'
    for x0,x1 in((0,.05),(w-.05,w)): g.box(x0,-.11,0,x1,.11,DH,m)
    g.box(.0505,-.11,DH-.05,w-.0505,.11,DH-.0005,m); 
    for s in(-1,1): # architrave
        y0,y1=(.1105,.125) if s>0 else (-.125,-.1105)
        g.box(-.07,y0,0,.02,y1,DH+.07,m); g.box(w-.02,y0,0,w+.07,y1,DH+.07,m); g.box(.0205,y0,DH-.02,w-.0205,y1,DH+.07,m)
    lw=w-.11; ang=dict(main=80,pooja=100).get(kind,84); hx=.055 if hinge=='L' else w-.055; a=(ang if hinge=='L' else 180-ang)*sw
    if hinge=='R' and sw<0: a=-(180-ang)
    with g.push(tr(hx,sw*.09),rz(a)):
        lm='Laminate cream' if kind=='bath' else 'Teak'
        g.box(0,-.02,.01,lw,.02,DH-.055,lm)
        for s in(-1,1):
            y=s*.0205
            if kind=='main':
                for i in range(6): g.box(.08,y,.10+i*.325,lw-.16,y+s*.012,.10+i*.325+.29,'Walnut')
                g.rod((lw-.09,s*.07,.7),(lw-.09,s*.07,1.5),.014,'Brass'); 
                for z in(.8,1.4): g.rod((lw-.09,s*.021,z),(lw-.09,s*.07,z),.009,'Brass')
            elif kind=='pooja':
                for i in range(3):
                    for j in range(8): g.box(.07+i*(lw-.14)/3+.012,y,.12+j*.235,.07+(i+1)*(lw-.14)/3-.012,y+s*.01,.12+j*.235+.205,'Walnut')
            else:
                for z0,z1 in((.14,.92),(1.06,1.92)): g.box(.10,y,z0,lw-.10,y+s*.008,z1,lm)
            if kind!='main': g.rod((lw-.06,y,1.0),(lw-.06,y+s*.05,1.0),.009,'Brass'); g.rod((lw-.06,y+s*.05,1.0),(lw-.18,y+s*.05,1.0),.009,'Brass')
for n,(ax,c,a,e,hg,sw) in doors.items():
    k='main' if n=='main' else 'pooja' if n=='pooja' else 'bath' if n.startswith(('bath','powder')) else 'std'
    put('Door|'+n,DO,*((a,c,0) if ax=='x' else (c,a,90)),door,round(e-a,3),hg,sw,k)
def window(g,w,z0,z1):
    t=.055; m='Teak'
    g.box(0,-.05,z0,t,.05,z1,m); g.box(w-t,-.05,z0,w,.05,z1,m); g.box(t+.0005,-.05,z1-t,w-t-.0005,.05,z1,m); g.box(t+.0005,-.05,z0,w-t-.0005,.05,z0+t,m)
    n=max(1,round(w/.62)); q=(w-2*t)/n
    for i in range(1,n): g.box(t+i*q-.022,-.04,z0+t+.0005,t+i*q+.022,.04,z1-t-.0005,m)
    g.box(t,-.004,z0+t,w-t,.004,z1-t,'Glass'); g.box(-.04,-.13,z0-.03,w+.04,.13,z0-.0005,'Granite')
for n,(ax,c,a,e,z0,z1) in windows.items(): put('Window|'+n,WI,*((a,c,0) if ax=='x' else (c,a,90)),window,round(e-a,3),z0,z1)
def portal(g,w,h):
    g.box(-.0,-.112,0,.04,.112,h,'Teak'); g.box(w-.04,-.112,0,w,.112,h,'Teak'); g.box(.0405,-.112,h-.04,w-.0405,.112,h-.0005,'Teak')
for n,(ax,c,a,e,z0,z1) in opens.items():
    if n!='slider': put('Portal|'+n,DO,*((a,c,0) if ax=='x' else (c,a,90)),portal,round(e-a,3),z1)
def slider(g,w,h):
    portal(g,w,h)
    for i,y in enumerate((-.045,.045)):
        x0=.045 if i==0 else w*.36; x1=x0+w/2
        for xa,xb in((x0,x0+.06),(x1-.06,x1)): g.box(xa,y-.025,.01,xb,y+.025,h-.045,'Teak')
        for za,zb in((.01,.09),(h-.11,h-.045)): g.box(x0+.0605,y-.025,za,x1-.0605,y+.025,zb,'Teak')
        g.box(x0+.06,y-.004,.09,x1-.06,y+.004,h-.11,'Glass')
put('Sliding door to garden',DO,6.6,22.82,90,slider,2.6,2.3)
# ---- ceilings
CD=2.78
def ceiling(g,r,style):
    x0,y0,x1,y1=r; room=B(x0+.002,y0+.002,x1-.002,y1-.002)
    if style=='flat':
        g.prism(room,2.85,2.87,'Wall ceiling'); pts=[((x0+x1)/2,(y0+y1)/2)] if (x1-x0)*(y1-y0)<5 else [((x0+x1)/2+i*(x1-x0)*.28,(y0+y1)/2+j*(y1-y0)*.25) for i in(-1,1) for j in(-1,1)]
        for x,y in pts: g.cyl(x,y,2.842,2.8495,.055,'LED warm',18)
        return
    o=.62; inn=B(x0+o,y0+o,x1-o,y1-o)
    g.prism(room.difference(inn),CD,CD+.08,'Wall ceiling')
    cen={'tray':'Wall ceiling','wood':'Teak'}[style]; g.prism(room,H-.045,H-.02,'Wall ceiling')
    if style=='wood':
        n=round((y1-y0-2*o)/.42); q=(y1-y0-2*o)/n
        g.box(x0+o+.12,y0+o+.12,H-.075,x1-o-.12,y1-o-.12,H-.0455,'Walnut')
        for i in range(n): yy=y0+o+(i+.5)*q; g.box(x0+o+.12,yy-.045,H-.17,x1-o-.12,yy+.045,H-.0755,'Oak')
    s=B(x0+o-.10,y0+o-.10,x1-o+.10,y1-o+.10).difference(B(x0+o-.05,y0+o-.05,x1-o+.05,y1-o+.05)); g.prism(s,CD+.0805,CD+.10,'LED warm')
    trim=inn.buffer(.02,join_style=2).difference(inn); g.prism(trim,CD-.012,CD-.0005,'Teak')
    for (ax,ay,bx,by) in((x0+o/2,y0+o/2,x1-o/2,y0+o/2),(x0+o/2,y1-o/2,x1-o/2,y1-o/2)):
        n=max(2,round((bx-ax)/1.1))
        for i in range(n+1): g.cyl(ax+(bx-ax)*i/n,ay+(by-ay)*i/n,CD-.008,CD-.0005,.045,'LED warm',16)
styles=dict(living='wood',master='tray',bed1='tray',bed2='tray',bed3='tray',foyer='tray')
for k,r in R.items():
    if k!='stair': put('Ceiling|'+k,CE,0,0,0,ceiling,r,styles.get(k,'flat'))
put('Ceiling|family',CE,0,0,0,ceiling,(5.1,6.1,10.8,11.3),'tray'); put('Ceiling|dining',CE,0,0,0,ceiling,(11.2,8.1,15.8,11.9),'wood'); put('Ceiling|garden lounge',CE,0,0,0,ceiling,(6.7,22.0,10.9,26.4),'wood')
def hall_ceiling(g):
    p=hall.difference(unary_union([B(5.0,6.0,10.8,11.3),B(11.2,8.1,15.9,12),B(6.6,22.0,11,26.5),CY]))
    p=p.intersection(shell); g.prism(p,H-.05,H-.02,'Wall ceiling')
    for y in(12.2-.12,16.2): g.box(5.1,y,H-.25,10.9,y+.12,H-.0505,'Teak')
    for x in(6.5-.12,9.5): g.box(x,12.2,H-.25,x+.12,16.2,H-.0505,'Teak')
    for x,y in((5.75,12.8),(5.75,14.2),(5.75,15.6),(10.25,12.8),(10.25,14.2),(10.25,15.6),(6.2,17.6),(8,17.2),(6.2,19.2),(7.8,19.2),(6.2,20.8),(8.6,20.9),(12.4,7),): g.cyl(x,y,H-.058,H-.0505,.055,'LED warm',18)
put('Ceiling|courtyard verandah',CE,0,0,0,hall_ceiling)
put('Ceiling|sit-out',CE,0,0,0,lambda g:(g.box(5.95,.0,H-.06,10.88,2.88,H-.03,'Teak'),[g.cyl(x,1.4,H-.07,H-.0605,.06,'LED warm',18) for x in(6.8,10)]))
# ---- roof slab, columns, skylight
def roof(g):
    s=unary_union([shell,B(0,0,11,6)]).buffer(.6,join_style=2); hole=unary_union([CYI,B(.2,13.1,4.9,15.5)]); g.prism(s.difference(hole),H,H+.15,'Roof tile',side='Wall exterior',bottom='Wall ceiling')
    g.prism(CYI.buffer(.15,join_style=2).difference(CYI),H+.1505,H+.55,'Wall exterior')
    g.box(6.6,12.3,H+.60,9.4,16.1,H+.612,'Glass')
    for i in range(7): y=12.4+i*.6; g.box(6.55,y-.03,H+.5505,9.45,y+.03,H+.5995,'Teak')
    st=B(.2,13.1,4.9,15.5); g.prism(st.buffer(.2,join_style=2).difference(st),H+.1505,H+2.3,'Wall exterior'); g.prism(st.buffer(.5,join_style=2),H+2.3005,H+2.42,'Roof tile',side='Wall exterior',bottom='Wall ceiling')
put('Roof slab and skylight',RO,0,0,0,roof)
def cols(g):
    for x,y,z in((.15,.15,-.3),(5.75,.15,-.3),(10.75,.15,0),(5.95,2.95,0)): g.box(x-.15,y-.15,z,x+.15,y+.15,H,'Laterite')
    g.box(10.85,7.85,0,11.15,8.15,H,'Teak')
put('Columns',W,0,0,0,cols)
# ---- courtyard
def court(g):
    g.prism(CY.difference(CYI),-.012,.40,'Laterite',capt=False); g.prism(CY.buffer(.03,join_style=2).difference(CYI.buffer(-.02,join_style=2)),.4005,.45,'Granite'); g.prism(CYI,-.45,-.10,'Pebbles',capb=False)
    for x in(6.6,9.4):
        for y in(12.3,16.1): g.box(x-.13,y-.13,.4505,x+.13,y+.13,.60,'Granite'); g.lathe(x,y,[(.105,.6005),(.115,.70),(.085,.78),(.095,1.6),(.08,2.55),(.11,2.65),(.12,2.80),(.12,2.899)],'Terracotta',20)
    g.lathe(8,15,[(.50,-.0995),(.55,.12),(.52,.14),(.46,.10)],'Laterite',28,capmat='Soil')
    for x,y,r in((7.2,13.0,.16),(7.55,12.8,.11),(8.9,14.1,.13),(8.7,13.8,.09)): g.lathe(x,y,[(r,-.0995),(r*1.05,-.04),(r*.7,.05),(r*.2,.09)],'Granite',10,sy=.8)
    for i in range(3): g.cyl(8.05,12.85+i*.62,-.0995,-.05,.24,'Granite',20)
put('Courtyard',CO,0,0,0,court); put('Courtyard tree',CO,8,15,0,F.tree,3.1,z=.05); put('Uruli',CO,7.2,13.8,0,F.uruli,z=-.0995)
for i,(x,y) in enumerate(((7.0,15.6),(9.05,15.65),(9.0,12.75),(6.95,14.7))): put('Courtyard shrub',CO,x,y,i*50,F.shrub,2,.55,z=-.1)
put('Nilavilakku',CO,8.95,14.7,0,F.vilakku,.95,z=-.0995)
# ---- stair: 22 risers, 11 + 11, dog-leg
def stair(g):
    r=3.3/22; t=.28
    for i in range(10): x=4.2-i*t; g.box(x-t,13.12,.0,x,14.22,(i+1)*r-.03,'Wall white'); g.box(x-t-.0,13.12,(i+1)*r-.0295,x+.02,14.22,(i+1)*r,'Teak')
    g.box(.2,13.11,11*r-.18,1.4,15.49,11*r-.03,'Wall white'); g.box(.2,13.11,11*r-.0295,1.4,15.49,11*r,'Teak')
    for i in range(10): x=1.4+i*t; z=(12+i)*r; g.box(x,14.40,z-.24,x+t,15.49,z-.03,'Wall white'); g.box(x-.02,14.40,z-.0295,x+t,15.49,z,'Teak')
    def rail(y,x0,z0,s):
        n=11
        for i in range(n):
            x=x0+s*(i+.0)*t*.98; z=z0+i*r if i else z0; g.rod((x,y,z),(x,y,z+.88),.010,'Black matt',6)
        g.rod((x0+s*-.05,y,z0+.88),(x0+s*10*t,y,z0+.88+10*r),.028,'Teak',10)
    rail(14.25,4.15,r,-1); rail(14.37,1.45,11*r,1)
put('Staircase (22 risers)',FU,0,0,0,stair)
# ================= INTERIORS =================
N,WW,S,E=0,90,180,-90   # wall the back of the item is against
# living: veneer TV wall with turned post, limewash wall with a gallery of framed weaves
put('Living|3.4 m sofa',FU,15.62,2.95,E,F.sofa,3.2,.92,4,'Fabric cream',('Fabric rust','Fabric olive')); put('Living|2.4 m sofa',FU,13.3,5.82,N,F.sofa,2.3,.9,3,'Fabric olive',('Fabric mustard','Fabric cream'))
put('Living|rug',DE,13.35,2.95,90,F.rug,3.3,2.5,'Rug brown'); put('Living|coffee table',FU,13.45,3.1,0,F.coffee_round,.48); put('Living|coffee table small',FU,13.0,2.45,0,F.coffee_round,.28,.32)
put('Living|feature wall veneer',DE,11.1,1.9,WW,Y.veneer_wall,-1.698,1.64,CD-.002,(.20,.42,.64,.86)); put('Living|turned post',DE,11.12,3.24,WW,Y.totem,CD-.01)
for i,z in enumerate((1.78,1.42,1.06)): put('Living|roundel',DE,11.12,.56,WW,Y.roundel,(2,1,3)[i],z=z)
put('Living|TV console',FU,11.121,1.95,WW,F.tv_console,1.9,.36); put('Living|TV',FU,11.121,1.95,WW,F.tv,1.4,1.0)
put('Living|gallery of weaves',DE,13.3,5.9,N,Y.gallery); put('Living|floor lamp',DE,15.35,5.4,0,F.lamp_floor); put('Living|tub chair',FU,12.15,.62,150,Y.tub_chair); put('Living|stone side table',FU,11.95,5.35,0,Y.stone_table); put('Living|plant',DE,15.35,.65,0,F.plant,1.35,4)
for x,y,q,h,rr,m in((13.2,3.25,1.02,.50,.17,'Brass'),(13.62,3.12,.80,.46,.15,'Black matt'),(13.36,2.82,.62,.40,.13,'Brass')): put('Living|woven pendant',CE,x,y,0,Y.woven,q,h,rr,m,z=H-.17)
put('Living|curtain south',CU,13.5,.33,S,F.curtains,2.4,2.45,'Fabric cream',.18); put('Living|curtain east',CU,15.69,3.0,E,F.curtains,2.0,2.45,'Fabric cream',.18)
# foyer + sit-out
put('Foyer|console',FU,6.1,4.5,WW,F.console,1.5); put('Foyer|shoe bench',FU,10.05,3.1,S,F.shoe_bench,1.0); put('Foyer|rug',DE,8.5,4.5,0,F.rug,2.4,1.5,'Rug A'); put('Foyer|lantern',CE,8.5,4.5,0,F.pendant,.75,'cane',.26,z=H-.045); put('Foyer|plant',DE,10.5,5.5,0,F.plant,1.2,9,'Brass')
put('Sit-out|swing',FU,6.75,1.35,WW,F.swing)
put('Sit-out|chair',FU,10.75,2.3,-75,F.armchair,'Fabric cream'); put('Sit-out|chair',FU,10.75,.85,-105,F.armchair,'Fabric cream'); put('Sit-out|table',FU,10.45,1.57,0,F.side_table); put('Sit-out|plant',DE,7.35,2.55,0,F.plant,1.2,6,'Roof tile'); put('Sit-out|plant',DE,9.55,2.6,0,F.plant,1.0,7,'Roof tile')
# family living (open to the courtyard and dining, so it follows the same scheme)
put('Family|2.8 m sofa',FU,7.39,10.85,N,F.sofa,2.8,.9,3,'Fabric cream',('Fabric rust','Fabric olive')); put('Family|1.6 m sofa',FU,5.72,8.75,WW,F.sofa,1.65,.86,2,'Fabric olive',('Fabric cream','Fabric mustard')); put('Family|rug',DE,7.75,8.95,0,F.rug,3.2,2.3,'Rug brown'); put('Family|coffee table',FU,7.85,8.87,0,F.coffee_rect,1.3,.8)
put('Family|tub chair',FU,9.65,8.9,-90,Y.tub_chair); put('Family|TV console',FU,6.05,6.1,S,F.tv_console,1.6,.36); put('Family|TV',FU,6.05,6.1,S,F.tv,1.25,.95); put('Family|fan',CE,7.8,8.7,0,F.fan,z=H-.045); put('Family|plant',DE,10.45,6.5,0,F.plant,1.3,11)
put('Family|peacock panel',DE,5.1,8.75,WW,Y.framed_peacock,z=1.65); put('Family|floor lamp',DE,5.5,10.3,0,F.lamp_floor)
# dining: jharokha arch with wallpaper and an arched mirror over the sideboard
put('Dining|table 2.2 x 1.1',FU,13.5,9.66,0,F.dining_table,2.2,1.1)
for x in(12.8,13.5,14.2): put('Dining|chair',FU,x,10.55,0,F.chair); put('Dining|chair',FU,x,8.77,180,F.chair); put('Dining|plate',DE,x,9.98,180,F.plate,z=.75); put('Dining|plate',DE,x,9.34,0,F.plate,z=.75)
put('Dining|head chair',FU,12.05,9.66,90,F.chair,'Fabric rust'); put('Dining|head chair',FU,14.95,9.66,-90,F.chair,'Fabric rust')
for x,q,m in((12.85,1.20,'Brass'),(13.5,1.32,'Black matt'),(14.15,1.20,'Brass')): put('Dining|woven pendant',CE,x,9.66,0,Y.woven,q,.50,.17,m,z=H-.17)
put('Dining|curtain',CU,15.69,10.0,E,F.curtains,2.0,2.45,'Fabric cream',.18); put('Dining|feature wall',DE,14.17,11.9,N,Y.arch_paper,None,1.50); put('Dining|arch moulding',DE,14.17,11.9,N,Y.arch_frame,None,1.50); put('Dining|arch mirror',DE,14.17,11.9,N,Y.arch_mirror,z=.86); put('Dining|sideboard',KI,14.17,11.86,N,F.tv_console,1.9,.36,.62)
put('Wash area|vanity',BA,13.1,6.1,S,F.vanity,.95,.48); put('Wash area|plant',DE,12.25,6.35,0,F.plant,.8,14)
# powder
put('Powder|WC',BA,15.4,7.9,N,F.wc); put('Powder|vanity',BA,15.48,6.1,S,F.vanity,.55,.42)
# bedrooms: folk-contemporary scheme (scalloped terracotta mouldings, veneer, line-art, printed fabrics)
WH=(-.9,.9,.9,2.1)  # window behind the beds, in head-wall coordinates
# bedroom 1: jharokha arch round the window + gold flower mural
put('Bedroom 1|feature wall',DE,.2,8.52,WW,Y.arch_paper,WH); put('Bedroom 1|arch moulding',DE,.2,8.52,WW,Y.arch_frame,WH); put('Bedroom 1|headboard',FU,.212,8.52,WW,Y.soft_head)
put('Bedroom 1|bed',FU,.2,8.52,WW,Y.low_bed,1.8,2.03,'Teak','Fabric white','Fabric olive','Fabric rust','Fabric mustard')
for y in(7.27,9.77): put('Bedroom 1|stone side table',FU,.62,y,0,Y.stone_table,False); put('Bedroom 1|pendant',CE,.62,y,0,F.pendant,1.25,'cane',.13,z=CD)
put('Bedroom 1|rug',DE,1.95,8.52,90,F.rug,2.8,2.1,'Rug brown'); put('Bedroom 1|dresser',FU,2.6,6.1,S,F.dresser,1.8); put('Bedroom 1|pouf',FU,2.6,6.95,0,F.pouf,'Fabric boucle'); put('Bedroom 1|fan',CE,2.6,8.5,0,F.fan,z=H-.045)
put('Bedroom 1|feature wall mural',DE,2.35,10.9,N,Y.wall_mural); put('Bedroom 1|plant',DE,4.5,10.5,0,F.plant,1.2,21); put('Bedroom 1|AC',DE,.9,10.9,N,F.ac); put('Bedroom 1|tub chair',FU,3.35,9.75,-35,Y.tub_chair)
# bedroom 2: kids' room, checks + illustrated blind + bobbin rail
put('Bedroom 2|feature wall',DE,.2,19.7,WW,Y.panel,-2.098,0,2.098,CD-.002,'Wallcover check',(WH,)); put('Bedroom 2|illustrated blind',CU,.21,19.7,WW,Y.kids_blind); put('Bedroom 2|headboard and rail',FU,.21,19.7,WW,Y.kids_head)
put('Bedroom 2|bed',FU,.2,19.7,WW,Y.low_bed,1.6,2.0,'Fabric blue','Fabric cream','Fabric olive','Fabric check','Fabric rust','Fabric white',False)
put('Bedroom 2|rug',DE,2.6,19.35,0,Y.round_rug); put('Bedroom 2|desk',FU,3.85,21.78,N,F.desk); put('Bedroom 2|chair',FU,3.78,20.72,180,F.chair,'Fabric cream'); put('Bedroom 2|curtain',CU,2.5,21.69,N,F.curtains,1.6,2.45,'Fabric cream',.16); put('Bedroom 2|fan',CE,2.6,19.7,0,F.fan,z=H-.045)
put('Bedroom 2|teal niche cabinet',FU,1.35,17.6,S,Y.wall_cab); put('Bedroom 2|bookshelf',FU,2.45,17.6,S,F.shelves,1.1,.30,1.9,5,'Oak','books',5); put('Bedroom 2|AC',DE,.85,21.8,N,F.ac)
for i,z in enumerate((1.95,1.55,1.15)): put('Bedroom 2|roundel',DE,4.9,20.0,E,Y.roundel,(3,4,1)[i],z=z)
# bedroom 3: veneer head wall with line-art roundels and full-height turned posts
put('Bedroom 3|feature wall',DE,15.8,24.2,E,Y.veneer_wall,-2.198,2.098,CD-.002,(.10,.27,.755,.92),(.90,2.10),(WH,)); put('Bedroom 3|headboard',FU,15.779,24.2,E,Y.head_print,2.0,.22,.88,.18)
for s_ in(-1,1):
    put('Bedroom 3|turned post',DE,15.78,24.2+s_*1.72,E,Y.totem,CD-.01)
    for i,z in enumerate((1.35,1.71)): put('Bedroom 3|roundel',DE,15.78,24.2+s_*1.27,E,Y.roundel,(1,2,3,4)[i+(s_>0)*2],z=z)
    put('Bedroom 3|nightstand',FU,15.779,24.2+s_*1.27,E,F.nightstand)
put('Bedroom 3|bed',FU,15.78,24.2,E,Y.low_bed,1.8,2.03,'Teak','Fabric cream','Fabric rust','Fabric boucle','Fabric olive'); put('Bedroom 3|blind',CU,15.80,24.2,E,F.blind,1.78,1.72,2.10); put('Bedroom 3|fan',CE,13.4,24.2,0,F.fan,z=H-.045)
put('Bedroom 3|rug',DE,14.1,24.2,90,F.rug,2.8,2.1,'Rug brown'); put('Bedroom 3|dresser',FU,13.9,26.4,N,F.dresser,2.0); put('Bedroom 3|pouf',FU,13.9,25.6,0,F.pouf,'Fabric boucle')
put('Bedroom 3|TV',FU,11.1,24.0,WW,F.tv,1.25,1.05); put('Bedroom 3|TV console',FU,11.1,24.0,WW,F.tv_console,1.6,.34,.36); put('Bedroom 3|peacock panel',DE,14.3,22.1,S,Y.framed_peacock,z=1.6); put('Bedroom 3|plant',DE,11.5,22.45,0,F.plant,1.1,31)
# master: bed moved to the solid south wall so the wallpaper + arch mirror composition is not cut by a window
put('Master|feature wall',DE,10.0,26.6,S,Y.master_paper); put('Master|scalloped moulding + arch mirror',DE,10.0,26.6,S,Y.master_frame); put('Master|printed headboard',FU,10.17,26.612,S,Y.head_print)
put('Master|bed',FU,10.17,26.6,S,Y.low_bed,1.85,2.05,'Teak','Fabric cream','Fabric green','Fabric olive','Fabric rust'); put('Master|stone side table',FU,8.93,26.98,20,Y.stone_table); put('Master|stone side table',FU,11.45,26.90,0,Y.stone_table,False)
put('Master|rug',DE,10.1,28.45,0,F.rug,3.0,2.2,'Rug brown'); put('Master|tub chair',FU,7.35,29.55,50,Y.tub_chair)
put('Master|feature wall veneer',DE,11.9,29.42,E,Y.veneer_wall,-1.378,1.378,CD-.002,(.14,.42,.62,.86),peacock=None)
for i,y in enumerate((30.35,29.99,29.63,29.27)): put('Master|roundel',DE,11.88,y,E,Y.roundel,i%4+1,z=1.15)
put('Master|turned post',DE,11.88,28.92,E,Y.totem,CD-.01); put('Master|roundel',DE,11.88,28.52,E,Y.roundel,2,z=1.15)
put('Master|TV console',FU,11.10,30.8,N,F.tv_console,1.3,.40); put('Master|TV',FU,11.10,30.8,N,F.tv,1.15,1.05)
put('Master|curtain',CU,9.25,30.69,N,F.curtains,2.0,2.45,'Fabric cream',.2); put('Master|blind',CU,6.7,28.92,WW,F.blind,1.72,1.72,2.14); put('Master|floor lamp',DE,7.05,30.4,0,F.lamp_floor); put('Master|fan',CE,9.4,28.8,0,F.fan,z=H-.045); put('Master|AC',DE,7.6,30.8,N,F.ac)
# dressing
put('Dress 1|wardrobe',KI,3.9,12.9,N,F.wardrobe,1.98,.55); put('Dress 2|wardrobe',KI,3.9,15.7,S,F.wardrobe,1.98,.55); put('Dress 3|wardrobe',KI,12.0,20.1,S,F.wardrobe,1.78,.5)
put('Dress M|wardrobe L',KI,12.1,29.68,WW,F.wardrobe,2.2,.55,2.4,'Walnut'); put('Dress M|wardrobe R',KI,13.9,29.68,E,F.wardrobe,2.2,.55,2.4,'Walnut','Laminate cream',False); put('Dress M|pouf',FU,13.0,28.2,0,F.pouf,'Fabric rust')
# bathrooms
put('Bath 1|shower',BA,.2,12.0,WW,F.shower,1.76,.86); put('Bath 1|WC',BA,1.42,12.9,N,F.wc); put('Bath 1|vanity',BA,2.2,12.9,N,F.vanity,.8); put('Bath 1|towel',BA,1.75,11.1,S,F.towel)
put('Bath 2|shower',BA,.2,16.55,WW,F.shower,1.66,.86); put('Bath 2|WC',BA,1.42,15.7,S,F.wc); put('Bath 2|vanity',BA,2.2,15.7,S,F.vanity,.8); put('Bath 2|towel',BA,1.75,17.4,N,F.towel)
put('Bath 3|shower',BA,15.8,21.0,E,F.shower,1.76,.9); put('Bath 3|WC',BA,14.45,21.9,N,F.wc); put('Bath 3|vanity',BA,13.95,20.1,S,F.vanity,.8); 
put('Master bath|shower',BA,14.95,30.8,N,F.shower,1.68,1.16); put('Master bath|WC',BA,15.8,28.2,E,F.wc); put('Master bath|vanity',BA,15.8,27.1,E,F.vanity,.9); put('Master bath|towel',BA,14.1,28.7,WW,F.towel)
# kitchen
put('Kitchen|sink counter (east)',KI,15.8,15.88,-90,F.base_run,3.76,sink=2.34)
def hobrun(g): F.base_run(g,2.29,hob=1.2)
put('Kitchen|hob counter (north)',KI,12.89,15.9,0,hobrun); put('Kitchen|hood',KI,14.09,15.9,0,F.hood); put('Kitchen|upper cabinets',KI,12.89,15.9,0,F.upper_run,.78); put('Kitchen|upper cabinets',KI,14.51,15.9,0,F.upper_run,1.27)
put('Kitchen|fridge',KI,13.2,12.1,S,F.fridge); put('Kitchen|south counter',KI,15.18,12.1,180,F.base_run,1.55); put('Kitchen|upper cabinets south',KI,15.18,12.1,180,F.upper_run,1.55); put('Kitchen|island',KI,13.2,13.62,0,F.island,1.8,.7)
for x in(12.6,13.2,13.8): put('Kitchen|stool',FU,x,13.0,0,F.stool)
for x in(12.75,13.65): put('Kitchen|pendant',CE,x,13.6,0,F.pendant,.95,'dome',.15,z=2.85)
# service
put('Work area|counter',KI,15.8,16.1,180,F.base_run,1.6,.55,sink=.8); put('Work area|second fridge',KI,13.25,18.1,N,F.fridge,.68,.6,1.6); put('Laundry|washer',KI,15.8,18.62,E,F.washer); put('Laundry|shelf',KI,14.7,19.9,N,F.shelves,1.6,.35,2.1,4,'Oak','jars',9); put('Store|shelves',KI,12.25,19.9,N,F.shelves,2.25,.4)
# pooja
put('Pooja|mandir',FU,10.9,19.0,E,F.mandir); put('Pooja|rug',DE,9.9,19.0,90,F.rug,1.1,.6,'Rug A')
# garden lounge + passage
put('Lounge|sofa',FU,9.45,22.35,S,F.sofa,1.95,.86,2,'Fabric cream',('Fabric green','Fabric rust')); put('Lounge|rug',DE,9.35,23.9,0,F.rug,2.8,2.1,'Rug A'); put('Lounge|coffee table',FU,9.5,24.0,0,F.coffee_rect,.9,.55,'Teak'); put('Lounge|bookshelf',FU,9.45,26.4,N,F.shelves,2.3,.33,2.2,6,'Teak','books',3)
put('Lounge|armchair',FU,8.0,24.85,55,F.armchair,'Fabric green'); put('Lounge|curtain',CU,6.81,24.12,WW,F.curtains,2.6,2.5,'Fabric cream',.14); put('Lounge|plant',DE,7.1,22.3,0,F.plant,1.4,51); put('Lounge|lantern',CE,9.4,24,0,F.pendant,.7,'cane',.24,z=H-.17)
put('Passage|console',FU,5.1,20.4,WW,F.console,1.3); put('Passage|plant',DE,5.45,21.45,0,F.plant,1.2,61,'Brass'); put('Passage|wall light',DE,8.9,18.25,E,F.wall_light); put('Passage|wall light',DE,8.9,19.75,E,F.wall_light)
# courtyard wall: veneer, gold mural between turned posts, roundels; woven lanterns under the skylight
VH=H-.06; put('Verandah|feature wall veneer',DE,10.9,14.1,E,Y.veneer_wall,-1.80,1.80,VH,(.17,.345,.655,.83)); put('Verandah|feature wall mural',DE,10.879,14.1,E,Y.wall_mural,1.10,2.42,z=.22)
for s_ in(-1,1):
    put('Verandah|turned post',DE,10.88,14.1+s_*.90,E,Y.totem,VH-.01)
    for i,z in enumerate((1.98,1.62,1.26)): put('Verandah|roundel',DE,10.88,14.1+s_*1.36,E,Y.roundel,(2,1,3,4,3,1)[i+(s_>0)*3],z=z)
    put('Verandah|bench',FU,10.879,14.1+s_*1.36,E,F.shoe_bench,.80)
put('Verandah|planter',DE,10.55,12.0,0,F.plant,1.3,71); put('Verandah|planter',DE,10.55,16.3,0,F.plant,1.3,71)
for x,y,q,h,rr,m in((7.25,13.0,1.30,.56,.19,'Brass'),(7.62,13.0,1.72,.62,.21,'Black matt'),(8.55,13.0,1.12,.50,.17,'Black matt'),(8.90,13.0,1.60,.58,.20,'Brass')): put('Courtyard|woven pendant',CO,x,y,0,Y.woven,q,h,rr,m,z=H+.55)
# ---- exterior
def site(g):
    lawn=B(-2,-6,18,34).difference(unary_union([shell,B(0,0,11,6),B(-.2,-6,6.0,0),B(6.8,-6,9.8,0)])); g.prism(lawn,-.5,-.45,'Grass'); g.prism(B(-.2,-6,6.0,0),-.5,-.44,'Paver'); g.prism(B(6.8,-6,9.8,0),-.5,-.44,'Granite')
    for p in(B(-2.15,-6.15,-2,34.15),B(18,-6.15,18.15,34.15),B(-2,34,18,34.15),B(-2,-6.15,-.2,-6),B(6.0,-6.15,6.8,-6),B(9.8,-6.15,18,-6)): g.prism(p,-.5,1.0,'Wall exterior'); g.prism(p.buffer(.04,join_style=2),1.0005,1.06,'Granite')
    for x in(-.2,6.0,6.8,9.8): g.box(x-.15,-6.23,-.5,x+.15,-5.93,1.3,'Laterite')
    for i in range(6): g.cyl(3.4+.55*i,24.1,-.4495,-.42,.24,'Granite',18)
put('Site, lawn and compound wall',EX,0,0,0,site); put('Car|white',EX,1.5,1.0,0,F.car,'Car white',z=-.3); put('Car|blue',EX,4.2,1.0,0,F.car,'Car blue',z=-.3)
for i,(x,y) in enumerate(((1.2,30),(4.2,32),(14,-3.5),(17,14))): put('Garden tree',EX,x,y,i*70,F.tree,4.2,8,z=-.45)
for i,(x,y) in enumerate(((5.6,27.5),(-1.2,24),(12,-1.2),(16.9,3),(-1.1,9))): put('Areca palm',EX,x,y,i*60,F.palm,z=-.45)
for i in range(14): put('Garden shrub',EX,*[(5.9,22.9+i*.0),(5.8,26.2),(5.9,28.9),(5.8,30.4),(3,33.3),(7,33.2),(10,33.2),(13,33.2),(11.6,-.6),(13,-.6),(14.2,-.6),(15.4,-.6),(17.3,9),(17.3,20)][i],i*40,F.shrub,3,.75,z=-.45)
names=dict(living='LIVING  4.7 x 5.7',foyer='FOYER  4.8 x 2.8',bed1='BEDROOM 1  4.7 x 4.8',bath1='BATH 1',dress1='DRESS 1',stair='STAIR UP',bath2='BATH 2',dress2='DRESS 2',bed2='BEDROOM 2  4.7 x 4.2',powder='POWDER',kitchen='KITCHEN  4.7 x 3.8',work='WORK AREA',store='STORE',laundry='LAUNDRY',pooja='POOJA',dress3='DRESS 3',bath3='BATH 3',bed3='BEDROOM 3  4.7 x 4.3',master='MASTER BEDROOM  5.2 x 4.2',dressM='DRESS M',bathM='MASTER BATH')
pts=[(v,(R[k][0]+R[k][2])/2,(R[k][1]+R[k][3])/2) for k,v in names.items()]+[('COURTYARD  3.0 x 4.0',8,13.9),('FAMILY LIVING',8,7.4),('DINING',13.5,8.5),('GARDEN LOUNGE',8.9,25.2),('SIT-OUT',8.4,1.4),('CAR PORCH',2.9,3)]
def labels(g):
    for t,x,y in pts:
        a,_,c=t.partition('  '); small=a.startswith(('BATH','DRESS','STORE','LAUN','POOJA','POWD','WORK','MASTER BATH')); h=.17 if small else .27
        g.text(a,x,y+(.24 if c else 0),3.2,h,'Label',0,plate='Ceramic white')
        if c: g.text(c+' m',x,y-.24,3.2,.2,'Label',plate='Ceramic white')
def dims(g):
    def dim(p,q,off,z=0):
        (x0,y0),(x1,y1)=p,q; ox,oy=off; ax,ay,bx,by=x0+ox,y0+oy,x1+ox,y1+oy; hor=abs(bx-ax)>abs(by-ay); w=.02; L_=abs(bx-ax)+abs(by-ay)
        g.box(min(ax,bx)-w,min(ay,by)-w,z,max(ax,bx)+w,max(ay,by)+w,z+.02,'Dimension')
        for x,y in((ax,ay),(bx,by)): g.box(*((x-w,y-.25,z+.0205,x+w,y+.25) if hor else (x-.25,y-w,z+.0205,x+.25,y+w)),z+.04,'Dimension')
        g.text(f'{L_*1000:.0f}',(ax+bx)/2+(0 if hor else -.45),(ay+by)/2+(.45 if hor else 0),z,.5,'Dimension',0 if hor else 90)
    dim((0,0),(16,0),(0,-7.6)); dim((16,0),(16,31),(3.6,0)); dim((-2,-6),(18,-6),(0,-3.0)); dim((-2,-6),(-2,34),(-1.3,0)); dim((0,22),(6.5,22),(0,.8)); dim((6.5,22),(6.5,31),(-.8,0))

put('Room names',LB,0,0,0,labels); put('Dimensions (mm)',DM,0,0,0,dims)
# ---- place everything
for d,n,x,y,z,r,t in todo: b.add_instance(d,name=n,translation=(x*IN,y*IN,z*IN),rotation=((0,0,1),math.radians(r)) if r else None,layer=L[t])
# ---- scenes: name, eye, target, vertical fov, kind
IT=[LB,DM]; PL=[CE,RO]
scenes=[('00 Dollhouse',(-11,-17,29),(8,12.6,0),36,PL+IT),('01 Plan view',(8,14,60),(8,14,0),40,PL),
 ('02 Living',(11.85,5.0,1.6),(14.7,1.5,.95),60,IT),('03 Living TV wall',(15.2,4.75,1.6),(11.3,1.9,1.15),58,IT),('04 Foyer',(9.7,3.3,1.6),(7.5,8.5,1.2),62,IT),('05 Family living',(10.5,6.7,1.62),(6.3,10.6,1.0),60,IT),
 ('06 Courtyard',(8.0,10.95,1.75),(8.15,15.5,1.2),64,IT),('07 Dining',(11.6,8.3,1.55),(14.45,11.6,1.15),64,IT),('08 Kitchen',(12.1,12.5,1.65),(14.35,15.5,1.1),66,IT),('09 Master bedroom',(8.45,30.25,1.5),(10.1,26.6,1.12),64,IT),
 ('10 Master veneer wall',(7.5,28.0,1.55),(11.9,29.6,1.25),60,IT),('11 Bedroom 1',(4.65,8.0,1.55),(.2,8.62,1.2),66,IT),('12 Bedroom 2',(4.6,19.2,1.5),(.2,19.75,1.15),66,IT),('13 Bedroom 3',(11.45,23.7,1.5),(15.8,24.25,1.2),64,IT),
 ('14 Garden lounge',(7.05,26.1,1.62),(9.9,22.9,.95),62,IT),('15 Pooja',(8.35,19.02,1.45),(10.9,19.0,1.2),50,IT),('16 Master bath',(14.25,29.45,1.6),(15.6,27.2,1.0),68,IT),('17 Sit-out',(8.4,-3.4,1.5),(8.5,3,1.15),50,IT),('18 Exterior',(20,-13,6.5),(8.5,6,1.0),40,IT),('19 Bath 2',(2.5,16.7,1.6),(.9,15.95,1.0),70,IT),('20 Kitchen fridge side',(11.4,15.55,1.65),(14.2,12.6,1.0),64,IT),('21 Bedroom 1 mural',(2.0,7.3,1.5),(2.6,10.9,1.2),62,IT),('22 Living gallery wall',(14.1,1.3,1.5),(13.2,5.9,1.4),60,IT),('23 Courtyard mural wall',(5.5,13.55,1.6),(10.9,14.15,1.45),58,IT)]
for n,e,t,f,h in scenes: b.add_scene(n,tuple(v*IN for v in e),tuple(v*IN for v in t),up=(0,1,0) if n[:2]=='01' else None,fov=f,hidden_layers=[L[k] for k in h],perspective=n[:2]!='01',ortho_height=44*IN)
data=b.to_bytes(); import struct
# open on the dollhouse view instead of the library's default start camera
old=struct.pack('<6d',90,-120,80,0,0,0); e0,t0=[np.array(v,float)*IN for v in scenes[0][1:3]]; f0=(t0-e0)/np.linalg.norm(t0-e0); up=np.array([0,0,1.])-f0*f0[2]; up/=np.linalg.norm(up)
print('start camera records',data.count(old)); i=data.find(old)
if i>0: print(struct.unpack_from('<9d',data,i)); data=data[:i]+struct.pack('<9d',*e0,*t0,*up)+data[i+72:]
open(OUT,'wb').write(data); json.dump(scenes,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'scenes.json'),'w'))
print('defs',len(stats),'instances',len(todo),'faces',sum(stats.values()),'size MB',round(os.path.getsize(OUT)/1e6,2)); print(sorted(stats.items(),key=lambda k:-k[1])[:12])
