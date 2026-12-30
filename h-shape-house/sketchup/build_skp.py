"""H-shaped house: complete SketchUp model (two floors, full interior, steel pergolas and courtyards).
Walls and openings come from ../build_plan.py via ../exterior/geometry.json, so plan and model agree.
usage: python build_skp.py out.skp dump.pkl"""
import sys, os, math, json, pickle, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'interior'))
from shapely.geometry import box as B, Polygon, Point
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity
from PIL import Image, ImageFilter
from openskp import create
import geo; from geo import *; import furniture as F; import theme as T_
OUT, DUMP = sys.argv[1], sys.argv[2]
# ---------- extra textures
rs = np.random.default_rng(3)
def cloud(n, *sc):
    o = np.zeros((n, n))
    for k in sc:
        im = Image.fromarray((rs.random((k, k))*255).astype('uint8')); im = Image.fromarray(np.tile(np.array(im), (3, 3))).resize((3*n, 3*n), 3); o += np.array(im)[n:2*n, n:2*n]/255./len(sc)
    return o
def ramp(t, a, b): t = np.clip((t-t.min())/(t.max()-t.min()), 0, 1)[..., None]; return (np.array(a)*(1-t)+np.array(b)*t).astype('uint8')
TX2 = os.path.join(HERE, 'textures')
Image.fromarray(ramp(cloud(512, 5, 11, 40, 120), (82, 38, 20), (190, 98, 48))).save(TX2+'/corten.jpg', quality=88)
Image.fromarray(ramp(cloud(512, 4, 9, 30, 200), (128, 126, 122), (182, 180, 175))).save(TX2+'/concrete.jpg', quality=88)
Image.fromarray(ramp(cloud(256, 64, 128, 200), (40, 44, 54), (66, 72, 86))).save(TX2+'/carpet.jpg', quality=88)
b = create(); b.set_document_options(length_unit=2, length_precision=0); M = Mats(b); RGB = {}; TEXF = {}
def tex(n, f, w, h):
    p = os.path.join(TX2 if os.path.exists(os.path.join(TX2, f+'.jpg')) else geo.TX, f+'.jpg'); M.h[n] = b.add_texture_material(n, p, w*IN, h*IN, filename=f+'.jpg'); M.size[n] = (w, h); TEXF[n] = os.path.relpath(p, HERE)
def col(n, c, op=None): M.col(n, c, op); RGB[n] = (c, op)
for n, f, w, h in [('Teak', 'teak', 1.6, .4), ('Oak', 'oak', 1.6, .4), ('Walnut', 'walnut', 1.6, .4), ('Floor wood', 'floor_wood', 1.6, .8), ('Floor marble', 'floor_marble', 1.2, 1.2), ('Marble white', 'marble_white', 1.5, 1.5), ('Granite', 'granite', .5, .5),
    ('Tile grey', 'tile_grey', .6, .6), ('Tile bath', 'tile_bath', 1.2, 1.2), ('Tile green', 'tile_green', .6, .6), ('Tile blue', 'tile_blue', .6, .6), ('Tile subway', 'tile_subway', .6, .6), ('Athangudi', 'athangudi', .4, .4), ('Laterite', 'laterite', .8, .8), ('Grass', 'grass', 2, 2), ('Paver', 'paver', 1.2, 1.2),
    ('Fabric cream', 'fab_cream', .4, .4), ('Fabric grey', 'fab_grey', .4, .4), ('Fabric green', 'fab_green', .4, .4), ('Fabric blue', 'fab_blue', .4, .4), ('Fabric rust', 'fab_rust', .4, .4), ('Fabric mustard', 'fab_mustard', .4, .4), ('Fabric white', 'fab_white', .4, .4), ('Fabric taupe', 'fab_taupe', .4, .4),
    ('Leather tan', 'leather', .5, .5), ('Rug A', 'rug_a', 1, 1), ('Art 1', 'art_1', 1, 1), ('Art 2', 'art_2', 1, 1), ('Art 3', 'art_3', 1, 1), ('Corten steel', 'corten', 1.2, 1.2), ('Concrete', 'concrete', 1.5, 1.5), ('Carpet', 'carpet', .8, .8)]+T_.TEX: tex(n, f, w, h)
for n, c in {'Wall white': (244, 240, 232), 'Wall ceiling': (250, 249, 246), 'Wall sage': (176, 188, 168), 'Wall clay': (216, 186, 164), 'Wall taupe': (202, 190, 174), 'Wall blue': (176, 192, 204), 'Wall theatre': (48, 52, 62), 'Wall exterior': (240, 236, 226), 'Charcoal plaster': (84, 86, 90),
    'Laminate cream': (236, 229, 214), 'Laminate green': (92, 112, 96), 'Black matt': (38, 38, 40), 'Black steel': (28, 28, 30), 'Black gloss': (18, 19, 22), 'Brass': (196, 154, 84), 'Steel': (176, 178, 180), 'Chrome': (208, 210, 213), 'Mirror': (202, 214, 218), 'Ceramic white': (247, 246, 243), 'Ceramic green': (92, 122, 108),
    'Lamp glow': (255, 226, 170), 'LED warm': (255, 214, 140), 'Leaf': (62, 108, 50), 'Leaf light': (104, 146, 72), 'Bark': (110, 84, 62), 'Soil': (70, 52, 40), 'Label': (40, 44, 48), 'Solar': (22, 30, 58), 'Screen': (226, 230, 236), 'Asphalt': (74, 74, 76), **T_.COL, 'Fabric boucle light': (190, 158, 134), 'Fabric stripe': (214, 206, 192)}.items(): col(n, c)
col('Glass', (190, 220, 225), .28); col('Water', (70, 120, 118), .75)
# ---------- tags
TG = ['Walls', 'Floors', 'Ceiling + lights', 'Doors', 'Windows', 'Curtains', 'Furniture', 'Kitchen + wardrobes', 'Bath fittings', 'Decor']
names = ['GF '+t for t in TG]+['FF '+t for t in TG]+['FF Slab', 'Roof + parapets', 'Exterior finishes', 'Steelwork + pergolas', 'Outdoor furniture', 'Courtyards', 'Site', 'Trees + plants', 'Room names']
L = {n: b.add_layer(n, color=(90+(i*53) % 150, 80+(i*31) % 150, 70+(i*77) % 150), hidden=n == 'Room names') for i, n in enumerate(names)}
W_, FL, CE, DO, WI, CU, FU, KI, BA, DE = range(10); ST, OF, CY, EX, SI, PL, RO, SL, LB = 'Steelwork + pergolas', 'Outdoor furniture', 'Courtyards', 'Exterior finishes', 'Site', 'Trees + plants', 'Roof + parapets', 'FF Slab', 'Room names'
todo, stats, cache, geos = [], {}, {}, {}
FP, FZ = 'GF ', .45
INNER = {'Teak': 'Teak honey', 'Oak': 'Oak veneer', 'Laminate green': 'Laminate teal', 'Laminate cream': 'Laminate ivory', 'Rug A': 'Rug block print', 'Tile subway': 'Tile block print'}  # interior finishes of the theme
def put(name, tag, x, y, rot, fn, *a, z=0, **k):
    key = (fn.__name__ if fn.__name__ != '<lambda>' else name, repr(a), repr(sorted(k.items())), isinstance(tag, int))
    if key not in cache:
        base = name.split('|')[-1].strip(); base = base[0].upper()+base[1:]; nm = base; i = 2
        while nm in stats: nm = f'{base} {i}'; i += 1
        g = Geo(); fn(g, *a, **k); g.f = [t[:2]+(INNER.get(t[2], t[2]),)+t[3:] for t in g.f] if isinstance(tag, int) else g.f; d = b.add_component_definition(nm)
        with d: stats[nm] = g.write(d, M)
        cache[key] = (d, nm); geos[nm] = g
    d, nm = cache[key]; tg = FP+TG[tag] if isinstance(tag, int) else tag
    todo.append((d, nm, name.replace('|', ' - '), x, y, z+(FZ if isinstance(tag, int) else 0), rot, tg))
N, WW, S, E = 0, 90, 180, -90
H = 3.0
geoj = json.load(open(os.path.join(HERE, '..', 'exterior', 'geometry.json')))
RG = dict(living=(.2, .2, 4.2, 4.5), stair=(.2, 4.7, 4.2, 6.7), kitchen=(.2, 6.9, 4.2, 10.36), store=(.2, 10.56, 1.5, 12.4), work=(1.6, 10.56, 4.2, 12.4), dining=(4.4, 3.2, 9.4, 8.5), bed2=(9.6, .2, 13.6, 4.2), wash=(9.6, 4.4, 10.9, 5.85), bath2=(11, 4.4, 13.6, 5.85), dress1=(9.6, 5.95, 11.2, 7.4), bath1=(11.3, 5.95, 13.6, 7.4), suite=(9.6, 7.5, 13.6, 12.4))
RF = dict(bed3=(.2, .2, 4.2, 2.9), bed3b=(2.7, 2.9, 4.2, 4.5), bath3=(.2, 3.0, 2.6, 4.5), stairF=(.2, 4.7, 4.2, 6.7), theatre=(.2, 6.9, 4.2, 10.36), lounge=(4.4, 3.2, 9.4, 6.725), bed4=(9.6, .2, 13.6, 4.2), dress4=(9.6, 4.4, 10.9, 5.85), bath4=(11, 4.4, 13.6, 5.85))
WM = dict(bath1='Tile bath', bath2='Tile green', bath3='Tile blue', bath4='Tile bath', wash='Tile green', theatre='Wall oxide', bed2='Grasscloth', suite='Grasscloth', bed3='Check wall', bed3b='Check wall', bed4='Limewash', stair='Limewash', stairF='Limewash', lounge='Limewash')
FM = dict(living='Floor greige', stair='Floor greige', dining='Floor greige', kitchen='Tile grey', store='Tile grey', work='Tile grey', bed2='Floor greige', suite='Floor greige', dress1='Floor greige', bath1='Tile grey', bath2='Tile grey', wash='Tile grey', bed3='Floor greige', bed3b='Floor greige', bath3='Tile grey', theatre='Carpet', lounge='Floor greige', bed4='Floor greige', dress4='Floor greige', bath4='Tile grey')
def zr(t, k, x0, y0):
    if t == 'gap' or t in ('D1', 'SD1', 'SD2', 'FG'): return 0, 2.4
    if t[0] == 'D': return 0, 2.1
    if t == 'V': return 1.8, 2.4
    return (.9, 2.4) if k == 'F' or (x0 < 4.5 and y0 > 6.9) else (.6, 2.1)
def shellwalls(g, k):
    w2 = unary_union([B(*[c/1000 for c in w]) for w in geoj[k]['walls']]); its = [(i[0], *[c/1000 for c in i[1:5]]) for i in geoj[k]['items']]; rooms = RG if k == 'G' else RF
    rc = [((x0-.001, y0-.001, x1+.001, y1+.001), *zr(t, k, x0, y0)) for t, x0, y0, x1, y1 in its]
    def crd(ax): return sorted({round(p[ax], 4) for q in getattr(w2, 'geoms', [w2]) for r in [q.exterior, *q.interiors] for p in r.coords} | {round(i[1+ax+j], 4) for i in its for j in (0, 2)} | {v[ax+j] for v in rooms.values() for j in (0, 2)})
    xs, ys = crd(0), crd(1); zs = sorted({0, H} | {z for r in rc for z in r[1:]}); C = [[(p+q)/2 for p, q in zip(e, e[1:])] for e in (xs, ys, zs)]; Ed = (xs, ys, zs); A = np.zeros([len(c)+2 for c in C], bool)
    for i, x in enumerate(C[0]):
        for j, y in enumerate(C[1]):
            if w2.contains(Point(x, y)):
                for q, z in enumerate(C[2]): A[i+1, j+1, q+1] = not any(r[0] < x < r[2] and r[1] < y < r[3] and z0 < z < z1 for r, z0, z1 in rc)
    grp = {}
    for ijk in zip(*np.nonzero(A)):
        for ax in range(3):
            for s in (-1, 1):
                q = list(ijk); q[ax] += s
                if A[tuple(q)]: continue
                d = [v-1 for v in ijk]; pl = Ed[ax][d[ax]+(s > 0)]; mat = 'Wall white'
                if ax < 2:
                    pt = [C[0][d[0]], C[1][d[1]]]; pt[ax] = pl+s*.04; rm = next((n for n, v in rooms.items() if v[0] < pt[0] < v[2] and v[1] < pt[1] < v[3]), None)
                    if rm: mat = WM.get(rm, 'Wall white')
                    elif not w2.contains(Point(*pt)): mat = 'Wall exterior'
                o = [a for a in range(3) if a != ax]; grp.setdefault((ax, s, pl, mat), []).append(B(Ed[o[0]][d[o[0]]], Ed[o[1]][d[o[1]]], Ed[o[0]][d[o[0]]+1], Ed[o[1]][d[o[1]]+1]))
    for (ax, s, pl, mat), cells in grp.items():
        u = unary_union(cells)
        for p in getattr(u, 'geoms', [u]):
            p = orient(p.simplify(1e-7)); flip = (s < 0) != (ax == 1)
            def to3(r): q = [(pl, a, c) if ax == 0 else (a, pl, c) if ax == 1 else (a, c, pl) for a, c in list(r.coords)[:-1]]; return q[::-1] if flip else q
            g.face(to3(p.exterior), mat, holes=[to3(h) for h in p.interiors])
def floors(g, k):
    grp = {}; rooms = RG if k == 'G' else RF; hole = B(.2, 4.7, 3.15, 6.7)
    for n, v in rooms.items(): grp.setdefault(FM.get(n, 'Floor greige'), []).append(B(*v).difference(hole) if n == 'stairF' else B(*v))
    if k == 'G': foy = B(5.7, 3.5, 8.1, 5.3); grp['Floor greige'] = [p.difference(foy) for p in grp['Floor greige']]; grp['Athangudi'] = [foy]
    used = unary_union([q for v in grp.values() for q in v]); grp['Granite'] = [unary_union([B(*[c/1000 for c in i[1:5]]) for i in geoj[k]['items'] if zr(i[0], k, i[1]/1000, i[2]/1000)[0] == 0]).difference(used)]
    for m, v in grp.items():
        u = unary_union(v)
        for p in getattr(u, 'geoms', [u]):
            if p.area > 1e-3: p = orient(p.simplify(1e-6)); g.face([(x, y, 0) for x, y in p.exterior.coords[:-1]], m, holes=[[(x, y, 0) for x, y in h.coords[:-1]] for h in p.interiors])
# ---------- doors, windows
def door(g, w, hinge, sw, t, h, kind):
    m = 'Teak'; y = t/2+.01
    for x0, x1 in ((0, .05), (w-.05, w)): g.box(x0, -y, 0, x1, y, h, m)
    g.box(.0505, -y, h-.05, w-.0505, y, h-.0005, m)
    lw = w-.11; hx = .055 if hinge == 'L' else w-.055; a = (84 if hinge == 'L' else 96)*sw
    with g.push(tr(hx, sw*(t/2-.01)), rz(a)):
        g.box(0, -.02, .01, lw, .02, h-.055, 'Laminate cream' if kind == 'bath' else m)
        for s in (-1, 1):
            yy = s*.0205
            if kind == 'main':
                for i in range(9): g.box(.06+i*(lw-.12)/9+.012, yy, .06, .06+(i+1)*(lw-.12)/9-.012, yy+s*.014, h-.11, 'Walnut')
                g.rod((lw-.09, s*.08, .6), (lw-.09, s*.08, 1.8), .016, 'Black steel')
            else:
                g.box(.08, yy, 1.02, lw-.08, yy+s*.004, 1.05, 'Black steel'); g.rod((lw-.06, yy, 1.0), (lw-.06, yy+s*.05, 1.0), .009, 'Black steel'); g.rod((lw-.06, yy+s*.05, 1.0), (lw-.18, yy+s*.05, 1.0), .009, 'Black steel')
def window(g, w, z0, z1, n, vent=False):
    t = .055; m = 'Black steel'
    g.box(0, -.05, z0, t, .05, z1, m); g.box(w-t, -.05, z0, w, .05, z1, m); g.box(t+.0005, -.05, z1-t, w-t-.0005, .05, z1, m); g.box(t+.0005, -.05, z0, w-t-.0005, .05, z0+t, m)
    for i in range(1, n): x = w*i/n; g.box(x-.03, -.04, z0+t+.0005, x+.03, .04, z1-t-.0005, m)
    g.box(t, -.004, z0+t, w-t, .004, z1-t, 'Glass')
    if vent:
        for i in range(5): g.box(t+.0005, -.045, z0+.1+i*.09, w-t-.0005, -.0045, z0+.115+i*.09, m)
def openings(k):
    PN = dict(W1=4, W2=3, W3=3, W4=2, W5=2, V=1, FG=1, SD1=3, SD2=2)
    for i in geoj[k]['items']:
        t = i[0]; x0, y0, x1, y1 = [c/1000 for c in i[1:5]]; v = y1-y0 > x1-x0; w = round((y1-y0) if v else (x1-x0), 3); th = round((x1-x0) if v else (y1-y0), 3); z0, z1 = zr(t, k, x0, y0); at = ((x0+x1)/2, y0, 90) if v else (x0, (y0+y1)/2, 0)
        if t == 'gap': continue
        if t[0] == 'D':
            hg, sw = i[5], i[6]; put(f'Door|{t}', DO, *at, door, w, 'L' if hg in 'lb' else 'R', 1 if sw in 'ul' else -1, th, z1, {'D1': 'main', 'D3': 'bath'}.get(t, 'std'))
        else: put(f'Window|{t}', WI, *at, window, w, z0, z1, PN[t], t == 'V')
# ---------- ceilings
def ceiling(g, r, style):
    x0, y0, x1, y1 = r; e = .002; room = B(x0+e, y0+e, x1-e, y1-e); CD = 2.72
    if style == 'flat':
        g.prism(room, 2.78, 2.80, 'Wall ceiling'); big = (x1-x0)*(y1-y0) > 5
        for x, y in ([((x0+x1)/2+i*(x1-x0)*.28, (y0+y1)/2+j*(y1-y0)*.25) for i in (-1, 1) for j in (-1, 1)] if big else [((x0+x1)/2, (y0+y1)/2)]): g.cyl(x, y, 2.772, 2.7795, .055, 'LED warm', 18)
        if big: g.prism(room.difference(room.buffer(-.05, join_style=2)), 2.755, 2.7795, 'Teak')
        return
    if style == 'theatre':
        g.prism(room, 2.78, 2.80, 'Black matt'); r_ = np.random.default_rng(5)
        for _ in range(130): x, y = r_.uniform(x0+.5, x1-.5), r_.uniform(y0+.5, y1-.5); g.box(x-.006, y-.006, 2.775, x+.006, y+.006, 2.7795, 'LED warm')
        inn = B(x0+.35, y0+.35, x1-.35, y1-.35); g.prism(room.difference(inn), 2.62, 2.70, 'Black matt'); g.prism(inn.buffer(.10, join_style=2).difference(inn.buffer(.05, join_style=2)), 2.7005, 2.72, 'LED warm'); return
    o = .5; inn = B(x0+o, y0+o, x1-o, y1-o); g.prism(room.difference(inn), CD, CD+.06, 'Wall ceiling'); g.prism(room, H-.03, H-.01, 'Wall ceiling')
    if style in ('wood', 'steel'):
        with g.push(tr((x0+x1)/2, (y0+y1)/2, H-.03)): T_.coffer(g, x1-x0-2*o-.30, y1-y0-2*o-.30)
    g.prism(inn.buffer(.10, join_style=2).difference(inn.buffer(.05, join_style=2)), CD+.0605, CD+.08, 'LED warm'); g.prism(inn.buffer(.02, join_style=2).difference(inn), CD-.012, CD-.0005, 'Black steel' if style == 'steel' else 'Teak')
    for yy in (y0+o/2, y1-o/2):
        n = max(2, round((x1-x0-o)/1.1))
        for i in range(n+1): g.cyl(x0+o/2+(x1-x0-o)*i/n, yy, CD-.008, CD-.0005, .045, 'LED warm', 16)
# ---------- special interior pieces
def stair(g):
    r, t = .175, .25  # 18 risers: 9 + 9, steel stringers, teak treads
    def flight(y0, y1, x0, s, z0):
        for i in range(8): x = x0+s*i*t; g.box(x-s*.02, y0+.03, z0+(i+1)*r-.045, x+s*t, y1-.03, z0+(i+1)*r, 'Teak')
        for y in (y0+.08, y1-.14):
            a = [(x0, z0), (x0+s*8*t, z0+8*r), (x0+s*8*t, z0+8*r-.05+.0), (x0+s*8*t, z0+8*r-.26), (x0+s*.02, z0-.0)]
            p = [(x0, z0+.0), (x0+s*8*t, z0+8*r-.05), (x0+s*8*t, z0+8*r-.27), (x0+s*.28, z0+.0)]
            f = [(px, y, pz) for px, pz in p]; k = [(px, y+.06, pz) for px, pz in p]; g.face(f if s < 0 else f[::-1], 'Black steel'); g.face(k[::-1] if s < 0 else k, 'Black steel')
            for i in range(4): j = (i+1) % 4; g.face([f[i], f[j], k[j], k[i]], 'Black steel')
    flight(4.7, 5.65, 3.15, -1, 0); g.box(.2, 4.7, 9*r-.05, 1.15, 6.7, 9*r, 'Teak'); g.box(.2, 4.7, 9*r-.2, 1.15, 6.7, 9*r-.0505, 'Black steel'); flight(5.75, 6.7, 1.15, 1, 9*r)
    for y, x0, s, z0 in ((5.67, 3.05, -1, r), (5.73, 1.25, 1, 10*r)):
        for i in range(8): x = x0+s*i*t; g.box(x-.012, y-.006, z0+i*r, x+.012, y+.006, z0+i*r+.9, 'Black steel')
        g.rod((x0, y, z0+.9), (x0+s*7*t, y, z0+7*r+.9), .036, 'Teak', 14)
        for q in (.3, .6): g.rod((x0, y, z0+q), (x0+s*7*t, y, z0+7*r+q), .007, 'Steel', 6)
def guard(g):
    for y in (4.74, 5.15, 5.62): g.box(3.17, y-.02, 0, 3.21, y+.02, .95, 'Black steel')
    g.box(3.16, 4.72, .9505, 3.22, 5.64, .99, 'Teak')
    for z in (.2, .4, .6, .8): g.rod((3.19, 4.72, z), (3.19, 5.64, z), .007, 'Steel', 6)
def recliner(g):
    m = 'Leather tan'; g.rbox(-.28, -.82, .18, .28, -.1, .46, .06, m); g.rbox(-.27, -1.28, .28, .27, -.86, .42, .05, m)
    with g.push(tr(0, -.12, .42), rx(-14)): g.rbox(-.28, -.18, 0, .28, 0, .72, .06, m); g.rbox(-.2, -.24, .48, .2, -.1, .68, .05, m)
    for s in (-1, 1): g.rbox(min(s*.29, s*.43), -.86, .05, max(s*.29, s*.43), -.02, .60, .04, m); g.cyl(s*.36, -.72, .601, .607, .042, 'Black gloss', 18)
    g.box(-.4, -.8, 0, .4, -.1, .05, 'Black matt')
def screen(g):
    g.box(-1.32, -.05, .72, 1.32, -.02, 2.26, 'Black matt'); g.box(-1.24, -.056, .80, 1.24, -.0505, 2.18, 'Screen'); g.box(-1.38, -.015, .66, 1.38, -.002, 2.32, 'LED warm')
    g.box(-1.1, -.42, .1, 1.1, -.02, .42, 'Walnut'); g.box(-.5, -.3, .4205, .5, -.2, .5, 'Black gloss')
    for s in (-1, 1):
        g.box(s*1.55-.11, -.34, 0, s*1.55+.11, -.04, 1.05, 'Black gloss')
        for z in (.35, .62, .88): F.disc(g, s*1.55, -.341, z, .075, 'Steel', .01, 20)
def acoustic(g, w, h, c):
    n = round(w/.5); q = w/n
    for i in range(n):
        for j in range(3): g.rbox(-w/2+i*q+.012, -.05, .3+j*h/3+.012, -w/2+(i+1)*q-.012, -.002, .3+(j+1)*h/3-.012, .03, c[(i+j) % len(c)], rzv=.02)
def projector(g): g.cyl(0, 0, -.22, 0, .015, 'Black matt', 8); g.rbox(-.17, -.15, -.34, .17, .15, -.22, .03, 'Ceramic white', rzv=.02); F.disc(g, 0, -.151, -.28, .045, 'Black gloss', .02, 18)
def panelling(g, w, h, m, n=6):
    for i in range(n): g.box(-w/2+i*w/n+.004, -.03, 0, -w/2+(i+1)*w/n-.004, 0, h, m)
def splash(g, w, z0, z1): g.box(0, -.012, z0, w, 0, z1, 'Tile subway')
def pipe_shelf(g, w):
    for x in (-w/2+.12, w/2-.12): g.rod((x, -.03, .5), (x, -.03, 2.2), .014, 'Black steel', 8)
    for z in (.7, 1.15, 1.6, 2.05):
        g.box(-w/2, -.28, z, w/2, -.05, z+.035, 'Teak')
        for x in (-w/2+.12, w/2-.12): g.rod((x, -.03, z-.012), (x, -.26, z-.012), .011, 'Black steel', 8)
    for i, (x, z, c) in enumerate(((-.35, .735, 'Fabric rust'), (.1, .735, 'Fabric green'), (-.1, 1.185, 'Fabric mustard'), (.35, 1.635, 'Fabric blue'))): g.box(x-.12, -.24, z+.0005, x+.12, -.08, z+.22, c)
    for x, z in ((.35, 1.185), (-.3, 1.635), (0, 2.085)): g.lathe(x, -.16, [(.05, z+.0005), (.08, z+.08), (.03, z+.18), (.035, z+.2)], 'Ceramic white', 16)
def cage(g, drop, r=.13):
    g.cyl(0, 0, -drop+.3, 0, .005, 'Black matt', 6); g.lathe(0, 0, [(.03, -drop+.2), (.03, -drop+.3)], 'Brass', 12); g.lathe(0, 0, [(.02, -drop+.05), (.05, -drop+.09), (.045, -drop+.14), (.015, -drop+.2)], 'Lamp glow', 14)
    for i in range(8):
        a = i*math.pi/4; c, s = math.cos(a), math.sin(a)
        for (r0, z0), (r1, z1) in zip([(.03, -drop+.26), (r, -drop+.14), (r*.75, -drop)], [(r, -drop+.14), (r*.75, -drop), (.0, -drop)]): g.rod((r0*c, r0*s, z0), (r1*c, r1*s, z1), .004, 'Black steel', 4)
# ================= GROUND FLOOR =================
put('Walls', W_, 0, 0, 0, shellwalls, 'G'); put('Floor finishes', FL, 0, 0, 0, floors, 'G'); openings('G')
STY = dict(living='wood', dining='steel', suite='wood', bed2='tray', bed3='tray', bed4='tray', lounge='steel', theatre='theatre')
for k, r in RG.items():
    if k != 'stair': put('Ceiling|'+k, CE, 0, 0, 0, ceiling, r, STY.get(k, 'flat'))
put('Stair|steel and teak staircase', FU, 0, 0, 0, stair)
def bedroom(n, x, y, rot, d, t, hb, w, s):
    put(n+'|bed', FU, x, y, rot, F.bed, w, 2.0, d, t, 'Teak', hb)
    for q in (-s, s): put(n+'|nightstand', FU, x+(q if rot in (N, S) else 0), y+(q if rot in (E, WW) else 0), rot, F.nightstand, .42, .38)
def skirting(g, k):
    """black skirting on every wall, cut at openings that reach the floor"""
    its = [([c/1000 for c in i[1:5]], zr(i[0], k, i[1]/1000, i[2]/1000)) for i in geoj[k]['items']]
    for n, (x0, y0, x1, y1) in (RG if k == 'G' else RF).items():
        if n[:4] in ('bath', 'wash', 'thea') or n == 'stairF' or n == 'store': continue
        for ax, pos, lo, hi, s in ((1, y0, x0, x1, 1), (1, y1, x0, x1, -1), (0, x0, y0, y1, 1), (0, x1, y0, y1, -1)):
            seg = B(lo, 0, hi, 1)
            for r, (z0, _) in its:
                if z0 == 0 and r[ax]-.03 <= pos <= r[ax+2]+.03: seg = seg.difference(B(r[1-ax], -1, r[3-ax], 2))
            if n in ('bed3', 'bed3b') and ax == 1 and abs(pos-2.9) < .01: seg = seg.difference(B(2.7, -1, 4.2, 2))
            for q in getattr(seg, 'geoms', [seg]):
                if q.is_empty: continue
                a, _, c, _ = q.bounds; e = sorted((pos+s*.0005, pos+s*.014)); g.box(*((a, e[0], .0005, c, e[1], .09) if ax == 1 else (e[0], a, .0005, e[1], c, .09)), 'Black matt')
FP, FZ = 'GF ', .45
put('Skirting', DE, 0, 0, 0, skirting, 'G')
# living: veneer wall with medallions and a turned post
put('Living|2.0 m sofa', FU, 2.3, .48, S, F.sofa, 2.1, .88, 3, 'Fabric cream', ('Fabric rust', 'Fabric leaf green'), 'Teak'); put('Living|swivel chair', FU, .78, 1.95, 62, T_.swivel); put('Living|swivel chair', FU, .78, 3.05, 100, T_.swivel)
put('Living|rug', DE, 2.35, 2.35, 0, F.rug, 2.6, 1.9, 'Rug A'); put('Living|coffee table', FU, 2.4, 2.35, 0, F.coffee_rect, 1.1, .65)
put('Living|veneer wall', FU, 2.2, 4.5, N, T_.veneer, 3.99, 2.71, (), (.62, 2.12), 9, 4); put('Living|TV console', FU, 1.5, 4.445, N, F.tv_console, 2.0, .36); put('Living|TV', FU, 1.5, 4.468, N, F.tv, 1.45, .95)
put('Living|line art medallions', DE, 0, 4.473, N, T_.medallions, (2.62, 3.0, 3.72), 1.30, .33); put('Living|turned post', DE, 3.36, 4.473, N, T_.totem, 2.71)
put('Living|floor lamp', DE, .52, .55, 0, F.lamp_floor); put('Living|plant', DE, .5, 4.05, 0, F.plant, 1.25, 4); put('Living|wire lanterns', CE, 2.2, 2.35, 0, T_.cluster, ((-.42, .1, .18, 1), (.02, -.12, .42, 1), (.42, .14, .26, 1)), z=2.93)
put('Living|curtain south', CU, 2.2, .33, S, F.curtains, 2.4, 2.5, 'Fabric cream', .16); put('Living|curtain court', CU, 4.09, 1.6, E, F.curtains, 2.0, 2.5, 'Fabric cream', .14)
put('Living|temple border cloth', DE, .2, 3.85, WW, T_.framed, 1.0, .30, 'Textile temple', z=1.65)
# foyer + dining, gold lotus pooja
put('Foyer|rug', DE, 6.9, 4.4, 0, F.rug, 1.8, 1.2, 'Rug A'); put('Foyer|lantern', CE, 6.9, 4.2, 0, T_.cluster, ((0, 0, .12, 2),), z=2.93); put('Foyer|shoe bench', FU, 8.5, 3.24, S, F.shoe_bench, .9); put('Foyer|plant', DE, 4.95, 3.55, 0, F.plant, 1.3, 9, 'Brass')
put('Dining|table 1.8 x 0.9', FU, 6.8, 7.05, 0, F.dining_table, 1.8, .9)
for x in (6.2, 6.8, 7.4):
    put('Dining|chair', FU, x, 7.86, 0, F.chair, 'Leather tan'); put('Dining|chair', FU, x, 6.24, 180, F.chair, 'Leather tan'); put('Dining|plate', DE, x, 7.32, 180, F.plate, z=.75); put('Dining|plate', DE, x, 6.78, 0, F.plate, z=.75)
put('Dining|wire lanterns', CE, 6.8, 7.05, 0, T_.cluster, ((-.6, 0, .62, 1), (0, 0, .78, 1), (.6, 0, .62, 1)), z=2.93)
put('Pooja|gold lotus wall with teak and brass shrine', FU, 9.4, 6.64, E, T_.pooja); put('Dining|curtain', CU, 6.9, 8.39, N, F.curtains, 3.7, 2.5, 'Fabric cream', .1)
put('Wash|vanity', BA, 9.93, 5.85, N, F.vanity, .5, .4, 'Teak', False); put('Wash|arch mirror', BA, 9.93, 5.85, N, T_.archmirror, .46, .8)
# staircase: limewash wall, framed cloths, carved bracket, lantern cluster over the landing
put('Stair|limewash grooves', DE, 2.2, 6.7, N, T_.limegrid, 3.99, .1, 2.74, (-1.2, -.7, .55, .95, 1.5), (.62, 2.1)); put('Stair|limewash grooves', DE, 1.7, 6.7, N, T_.limegrid, 2.99, 3.6, 5.90, (-.9, -.45, .55, .9), (3.75, 5.4))
put('Stair|cloth, brass and carved teak gallery', DE, 1.62, 6.7, N, T_.gallery, z=4.62)
put('Stair|line art medallions', DE, 0, 6.7, N, T_.medallions, (3.05, 3.42, 3.79), 1.40, .32, 3)
put('Stair|lantern cluster', CE, .66, 5.6, 0, T_.cluster, ((0, .12, .45, 3), (.30, -.18, .85, 2), (-.14, -.42, .25, 1), (.34, .30, .3, 1)), z=5.92)
# kitchen
put('Kitchen|sink counter', KI, .2, 7.75, WW, F.base_run, 2.61, sink=1.25)
def hobrun(g): F.base_run(g, 2.33, hob=1.13)
put('Kitchen|hob counter', KI, .82, 10.36, 0, hobrun); put('Kitchen|hood', KI, 1.95, 10.36, 0, F.hood); put('Kitchen|upper cabinets', KI, .2, 10.36, 0, F.upper_run, 1.3); put('Kitchen|upper cabinets', KI, 2.4, 10.36, 0, F.upper_run, .78); put('Kitchen|block print splashback', KI, .2, 10.3595, 0, splash, 2.98, .9, 1.49)
put('Kitchen|fridge', KI, .2, 7.35, WW, F.fridge); put('Kitchen|island', KI, 2.55, 8.35, 0, F.island, 1.5, .7)
for x in (2.05, 2.55, 3.05): put('Kitchen|stool', FU, x, 7.68, 0, F.stool)
put('Kitchen|wire lanterns', CE, 2.55, 8.3, 0, T_.cluster, ((-.42, 0, .42, 1), (.42, 0, .42, 1)), z=2.77)
put('Work area|counter', KI, 1.62, 12.4, 0, F.base_run, 1.45, .55, sink=.75); put('Work area|washer', KI, 2.4, 10.57, S, F.washer); put('Store|shelves', KI, .85, 12.4, N, F.shelves, 1.2, .35)
# bedroom 2: cusped arches with peacock
put('Bedroom 2|arched mouldings', DE, 12.12, .2, S, T_.jharokha); put('Bedroom 2|bed', FU, 12.12, .235, S, T_.bed2)
for q in (-1.12, 1.12): put('Bedroom 2|bedside', FU, 12.12+q, .235, S, T_.floatstand, .36)
put('Bedroom 2|rug', DE, 12.15, 1.8, 0, F.rug, 2.3, 1.6, 'Rug A'); put('Bedroom 2|wardrobe', KI, 12.8, 4.2, N, F.wardrobe, 1.55, .52); put('Bedroom 2|desk', FU, 9.6, 1.45, WW, F.desk, 1.2, .55); put('Bedroom 2|chair', FU, 10.62, 1.5, E, F.chair, 'Fabric cream'); put('Bedroom 2|fan', CE, 11.7, 2.2, 0, F.fan, .3, z=2.97); put('Bedroom 2|blind', CU, 13.6, 1.95, E, F.blind, 1.5, 1.72, 2.14); put('Bedroom 2|AC', DE, 10.2, .2, S, F.ac)
# suite: mural wall
put('Suite|mural, moulding and arched mirror', FU, 12.21, 7.5, S, T_.suite_wall); put('Suite|bed', FU, 12.56, 7.52, S, T_.suite_bed)
put('Suite|marble pedestal table', FU, 11.34, 7.86, 180, T_.pedestal); put('Suite|rug', DE, 12.3, 9.35, 0, F.rug, 2.4, 1.9, 'Rug A')
put('Suite|swivel chair', FU, 11.95, 11.72, -15, T_.swivel); put('Suite|side table', FU, 11.15, 11.88, 0, T_.pedestal); put('Suite|swivel chair', FU, 10.35, 11.72, 20, T_.swivel); put('Suite|floor lamp', DE, 13.25, 12.05, 0, F.lamp_floor)
put('Suite|curtain court', CU, 9.71, 10.3, WW, F.curtains, 2.1, 2.5, 'Fabric cream', .16); put('Suite|curtain garden', CU, 11.6, 12.29, N, F.curtains, 1.8, 2.5, 'Fabric cream', .16); put('Suite|blind', CU, 13.6, 10.6, E, F.blind, 1.8, 1.72, 2.14); put('Suite|fan', CE, 11.6, 10, 0, F.fan, .3, z=2.87)
put('Dress 1|wardrobe', KI, 10.4, 5.95, S, F.wardrobe, 1.55, .52)
for n, x, y, r in (('Bath 2', 13.6, 5.125, E), ('Bath 1', 13.6, 6.675, E)): put(n+'|shower', BA, x, y, r, F.shower, 1.42, .92)
put('Bath 2|WC', BA, 12.35, 5.85, N, F.wc); put('Bath 2|vanity', BA, 12.2, 4.4, S, F.vanity, .55, .36, 'Teak', False); put('Bath 1|WC', BA, 12.35, 5.95, S, F.wc); put('Bath 1|vanity', BA, 12.2, 7.4, N, F.vanity, .55, .36, 'Teak', False); put('Bath 1|towel', BA, 11.65, 5.95, S, F.towel)
put('Bath 2|arch mirror', BA, 12.2, 4.4, S, T_.archmirror); put('Bath 1|arch mirror', BA, 12.2, 7.4, N, T_.archmirror)
# ================= FIRST FLOOR =================
FP, FZ = 'FF ', 3.6
put('Walls', W_, 0, 0, 0, shellwalls, 'F'); put('Floor finishes', FL, 0, 0, 0, floors, 'F'); openings('F'); put('Skirting', DE, 0, 0, 0, skirting, 'F')
for k, r in RF.items():
    if k != 'bed3b': put('Ceiling|'+k, CE, 0, 0, 0, ceiling, r, STY.get(k, 'flat'))
put('Ceiling|bed3 entry', CE, 0, 0, 0, ceiling, RF['bed3b'], 'flat'); put('Stair|steel guard rail', FU, 0, 0, 0, guard)
# theatre
for x in (.72, 1.6, 2.48): put('Theatre|recliner', FU, x, 7.25, S, recliner)
AC = ('Fabric navy', 'Fabric rust', 'Fabric ink check')
put('Theatre|screen and speakers', FU, 2.2, 10.36, N, screen); put('Theatre|acoustic wall', FU, 4.2, 8.95, E, acoustic, 2.5, 2.1, AC); put('Theatre|acoustic wall', FU, .2, 7.55, WW, acoustic, 1.0, 2.1, AC); put('Theatre|projector', CE, 2.2, 7.6, S, projector, z=2.77); put('Theatre|blackout curtain', CU, .31, 9.0, WW, F.curtains, 1.2, 2.5, 'Fabric rust', .56)
for x in (1.2, 2.9): put('Theatre|pouf', FU, x, 9.35, 0, F.pouf, 'Fabric boucle')
for x in (.36, 4.04): put('Theatre|turned post', DE, x, 10.36, N, T_.totem, 2.6, .055)
# lounge: veneer wall with the door hidden in it
put('Lounge|veneer wall', FU, 9.4, 4.9625, E, T_.veneer, 3.52, 2.71, ((.8125, 1.7125, 2.1),), (.62, 2.1), 8, 6)
put('Lounge|turned post', DE, 9.373, 4.42, E, T_.totem, 2.71); put('Lounge|line art medallions', DE, 9.373, 0, E, T_.medallions, (-4.86, -5.22, -5.58, -5.94), 1.55, .32, 0)
put('Lounge|sofa', FU, 6.9, 3.42, S, F.sofa, 2.2, .88, 3, 'Fabric leaf green', ('Fabric cream', 'Fabric rust'), 'Teak'); put('Lounge|rug', DE, 6.9, 4.85, 0, F.rug, 2.6, 1.8, 'Rug A'); put('Lounge|coffee table', FU, 6.9, 4.95, 0, F.coffee_round, .45); put('Lounge|swivel chair', FU, 5.45, 5.05, 75, T_.swivel); put('Lounge|pipe shelves', FU, 4.4, 3.95, WW, pipe_shelf, 1.25)
put('Lounge|study desk', FU, 9.365, 5.45, E, F.desk, 1.6, .55); put('Lounge|study chair', FU, 8.42, 5.45, WW, F.chair, 'Fabric cream'); put('Lounge|wire lanterns', CE, 6.9, 4.95, 0, T_.cluster, ((-.35, .1, .15, 1), (.1, -.15, .35, 1), (.42, .2, .2, 1)), z=2.93); put('Lounge|curtain front', CU, 6.9, 3.33, S, F.curtains, 2.4, 2.5, 'Fabric cream', .16); put('Lounge|curtain balcony', CU, 6.9, 6.61, N, F.curtains, 3.7, 2.5, 'Fabric cream', .1)
# bedroom 3: check wallpaper, denim, bobbin rail, illustrated blind
put('Bedroom 3|bobbin rail', FU, .2, 1.55, WW, T_.kids_wall, 2.68); put('Bedroom 3|bed', FU, .2, 1.55, WW, T_.bed3)
for q in (-1.12, 1.12): put('Bedroom 3|bedside', FU, .2, 1.55+q, WW, T_.floatstand, .32)
put('Bedroom 3|rug', DE, 2.0, 1.85, 0, T_.roundrug, .95); put('Bedroom 3|wardrobe', KI, 4.2, 2.8, E, F.wardrobe, 1.4, .52, 2.4, 'Laminate green', 'Laminate green', False)
put('Bedroom 3|teak window casing', CU, 2.2, .2, S, T_.casing, 2.4, .9, 2.4); put('Bedroom 3|illustrated blind', CU, 1.62, .235, S, T_.kidblind, 1.14, 1.10, 2.40); put('Bedroom 3|plain blind', CU, 2.80, .235, S, F.blind, 1.14, 2.02, 2.40); put('Bedroom 3|fan', CE, 2.2, 1.5, 0, F.fan, .3, z=2.97)
# bedroom 4: gold lotus wall
put('Bedroom 4|gold lotus wall', DE, 9.6, 1.62, WW, T_.goldwall, 2.72, 1.72, 'Gold lotus wide', z=.80); put('Bedroom 4|bed', FU, 9.6, 1.62, WW, T_.bed4)
for q in (-1.18, 1.18): put('Bedroom 4|bedside', FU, 9.6, 1.62+q, WW, T_.floatstand, .36)
put('Bedroom 4|rug', DE, 11.1, 1.62, 90, F.rug, 2.3, 1.6, 'Rug A'); put('Bedroom 4|TV console', FU, 12.8, 4.2, N, F.tv_console, 1.4, .34); put('Bedroom 4|TV', FU, 12.8, 4.2, N, F.tv, 1.15, 1.0); put('Bedroom 4|swivel chair', FU, 12.95, 1.05, -75, T_.swivel); put('Bedroom 4|curtain terrace', CU, 12.0, .31, S, F.curtains, 2.0, 2.5, 'Fabric cream', .14); put('Bedroom 4|blind', CU, 13.6, 1.95, E, F.blind, 1.5, 2.02, 2.44); put('Bedroom 4|fan', CE, 11.6, 2.2, 0, F.fan, .3, z=2.97)
put('Dress 4|wardrobe', KI, 10.25, 5.85, N, F.wardrobe, 1.26, .52); put('Bath 4|shower', BA, 13.6, 5.125, E, F.shower, 1.42, .92); put('Bath 4|WC', BA, 12.35, 5.85, N, F.wc); put('Bath 4|vanity', BA, 12.2, 4.4, S, F.vanity, .55, .36, 'Teak', False); put('Bath 4|arch mirror', BA, 12.2, 4.4, S, T_.archmirror)
put('Bath 3|shower', BA, .2, 3.75, WW, F.shower, 1.46, .78); put('Bath 3|WC', BA, 1.3, 3.0, S, F.wc); put('Bath 3|vanity', BA, 1.95, 3.0, S, F.vanity, .6, .42, 'Teak', False); put('Bath 3|arch mirror', BA, 1.95, 3.0, S, T_.archmirror)
# ================= STEELWORK, PERGOLAS, COURTYARDS =================
BS, CT = 'Black steel', 'Corten steel'
def ibeam(g, p, q, z0, h=.15, w=.10, m=BS):
    """horizontal I-section between p and q (axis aligned)"""
    (x0, y0), (x1, y1) = p, q; ax = abs(x1-x0) > abs(y1-y0)
    for a, z, t in ((w, z0, .012), (.01, z0+.0125, h-.025), (w, z0+h-.012, .012)): g.box(*((min(x0, x1), y0-a/2, z, max(x0, x1), y0+a/2, z+t) if ax else (x0-a/2, min(y0, y1), z, x0+a/2, max(y0, y1), z+t)), m)
def post(g, x, y, z0, z1, a=.09, m=BS):
    g.box(x-a/2, y-a/2, z0+.0125, x+a/2, y+a/2, z1, m); g.box(x-a*.95, y-a*.95, z0, x+a*.95, y+a*.95, z0+.012, m)
    for i in (-1, 1):
        for j in (-1, 1): g.cyl(x+i*a*.75, y+j*a*.75, z0+.0125, z0+.03, .009, 'Steel', 6)
def jaali(g, w, h, m=CT, seed=1):
    """laser-cut leaf screen, x centred, stands on z=0, in a steel frame"""
    P = B(-w/2+.04, .04, w/2-.04, h-.04); nx = max(3, round(w/.17)); ny = round(h/.2); hs = []
    for i in range(nx):
        for j in range(ny):
            cx = -w/2+.04+(i+.5)*(w-.08)/nx; cy = .04+(j+.5)*(h-.08)/ny; sz = .075*(.72+.28*math.sin(i*.9+j*.7+seed)); lf = Polygon([(sz*math.cos(t)*1.0, sz*.48*math.sin(t)*abs(math.cos(t/2))**.4) for t in np.linspace(0, 2*math.pi, 12, endpoint=False)]).buffer(0)
            hs.append(affinity.translate(affinity.rotate(lf, 45 if (i+j) % 2 else -45, origin=(0, 0)), cx, cy))
    P = P.difference(unary_union(hs))
    with g.push(rx(90)): g.prism(P, -.003, .003, m)
    for a in ((-w/2, -.03, 0, -w/2+.04, .03, h), (w/2-.04, -.03, 0, w/2, .03, h), (-w/2+.0405, -.03, 0, w/2-.0405, .03, .04), (-w/2+.0405, -.03, h-.04, w/2-.0405, .03, h)): g.box(*a, BS)
def festoon(g, p, q, sag=.25, n=9):
    p, q = np.array(p), np.array(q); P = [p+(q-p)*i/(2*n)-np.array([0, 0, sag*4*(i/(2*n))*(1-i/(2*n))]) for i in range(2*n+1)]
    for a_, c_ in zip(P, P[1:]): g.rod(tuple(a_), tuple(c_), .004, 'Black matt', 4)
    for i in range(1, 2*n, 2): x, y, z = P[i]; g.cyl(x, y, z-.06, z-.004, .014, 'Black matt', 8); g.lathe(x, y, [(.012, z-.15), (.034, z-.12), (.03, z-.085), (.013, z-.0605)], 'Lamp glow', 10)
def knee(g, x, y, z, dx, dy, s=.38): g.rod((x, y, z-s), (x+dx*s, y+dy*s, z), .018, BS, 6)
def terrace_pergola(g):  # over the balcony above the porch, z from the terrace floor
    zt = 2.55
    for x in (10.34, 13.66):
        for y in (-4.86, -2.46): post(g, x, y, 0, zt)
        ibeam(g, (x, -4.95), (x, -.05), zt)
        for y in (-4.86, -2.46): knee(g, x, y, zt, 0, 1); knee(g, x, y, zt, 1 if x < 12 else -1, 0)
    for y in (-4.86, -2.46, -.72): ibeam(g, (10.40, y), (13.60, y), zt)
    for i in range(14): y = -4.72+i*.3; g.box(10.2, y-.025, zt+.1505, 13.8, y+.025, zt+.27, 'Teak')
    for x in (10.34, 13.66): g.rod((x, -4.82, .12), (x, -2.5, zt-.05), .008, 'Steel', 6) if x < 12 else None
    festoon(g, (10.4, -4.8, zt-.02), (13.6, -2.5, zt-.02)); festoon(g, (13.6, -4.8, zt-.02), (10.4, -2.5, zt-.02)); festoon(g, (10.4, -2.4, zt-.02), (13.6, -.8, zt-.02), .2, 8)
def pipe_bar(g, w):
    g.box(-w/2, -.2, 1.0, w/2, .2, 1.05, 'Teak')
    for x in (-w/2+.2, w/2-.2):
        g.rod((x, 0, .02), (x, 0, 1.0), .022, BS, 10); g.rod((x, -.18, .02), (x, .18, .02), .022, BS, 10); g.lathe(x, 0, [(.05, .985), (.05, .9995)], BS, 14)
    g.rod((-w/2+.2, 0, .28), (w/2-.2, 0, .28), .018, BS, 10)
def planter(g, w, d, h, seed=1, m=CT, k=3, s=.55):
    g.box(-w/2, -d/2, .03, w/2, d/2, h, m, top='Soil'); g.box(-w/2+.03, -d/2+.03, 0, w/2-.03, d/2-.03, .0295, 'Black matt')
    for i in range(k):
        with g.push(tr(-w/2+(i+.5)*w/k, 0, h)): F.shrub(g, seed+i, s)
def balcony_pergola(g):  # steel and glass lean-to over the rear balcony
    zt = 2.5
    for x in (4.49, 6.9, 9.31): post(g, x, 8.53, 0, zt, .06); knee(g, x, 8.53, zt, 1 if x < 6 else -1, 0) if x != 6.9 else None
    ibeam(g, (4.42, 8.53), (9.38, 8.53), zt, .10, .08)
    for i in range(9): x = 4.5+i*.6; g.box(x-.02, 6.93, zt+.1005, x+.02, 8.66, zt+.17, BS)
    for i in range(6): g.box(4.42, 7.05+i*.28, zt+.1705, 9.38, 7.09+i*.28, zt+.20, 'Teak')
    g.box(4.42, 6.93, zt+.205, 9.38, 8.68, zt+.215, 'Glass'); festoon(g, (4.5, 8.45, zt-.02), (9.3, 8.45, zt-.02), .16, 12)
def court_pergola(g):  # rear courtyard, over the deck
    zt = 2.86
    for x in (4.56, 9.24): post(g, x, 10.0, 0, zt, .12); knee(g, x, 10.0, zt, 1 if x < 6 else -1, 0, .5)
    ibeam(g, (4.42, 10.0), (9.34, 10.0), zt, .16, .12); g.box(4.42, 8.705, zt, 9.34, 8.75, zt+.16, BS)
    for i in range(14): x = 4.65+i*.35; g.box(x-.025, 8.7505, zt+.1605, x+.025, 10.35, zt+.29, 'Teak')
    festoon(g, (4.62, 9.95, zt-.02), (9.18, 9.95, zt-.02), .22, 11)
def court_portal(g):
    for x in (4.47, 5.55, 8.25, 9.33): post(g, x, 12.5, 0, 2.86, .08)
    ibeam(g, (4.43, 12.5), (9.37, 12.5), 2.86, .14, .10)
    for x in (5.55, 8.25): knee(g, x, 12.5, 2.86, 1 if x < 7 else -1, 0, .45)
    for x in (4.56, 9.24): ibeam(g, (x, 10.06), (x, 12.44), 2.86, .14, .08)
def trellis(g):  # green wall on the kitchen side of the court
    y0, y1 = 10.45, 12.25
    for y in (y0, (y0+y1)/2, y1): g.box(4.41, y-.02, .1, 4.45, y+.02, 2.75, BS)
    for i in range(11): g.rod((4.46, y0, .3+i*.24), (4.46, y1, .3+i*.24), .006, BS, 6)
    for i in range(8): g.rod((4.47, y0+i*(y1-y0)/7, .2), (4.47, y0+i*(y1-y0)/7, 2.75), .006, BS, 6)
    r = np.random.default_rng(2)
    for z in (.75, 1.45, 2.15):
        g.box(4.48, y0, z, 4.62, y1, z+.14, CT, top='Soil')
        for i in range(8):
            with g.push(tr(4.55, y0+.12+i*.22, z+.14)): F.shrub(g, i+int(z*10), .30)
def front_pergola(g):  # steel frame and teak rafters over the sit-out
    zt = 2.55
    ibeam(g, (4.41, 1.4), (9.39, 1.4), zt, .16, .11); g.box(4.41, 2.94, zt, 9.39, 2.98, zt+.16, BS)
    for i in range(12): x = 4.64+i*.42; g.box(x-.03, 1.15, zt+.1605, x+.03, 2.98, zt+.28, 'Teak')
    g.box(4.42, 1.2, zt+.2805, 9.38, 2.97, zt+.29, 'Glass')
def hanging(g, drop, seed): 
    for a in (0, 2.09, 4.19): g.rod((.13*math.cos(a), .13*math.sin(a), -drop), (0, 0, 0), .003, BS, 4)
    g.lathe(0, 0, [(.08, -drop-.16), (.15, -drop-.05), (.15, -drop)], 'Concrete', 18, capmat='Soil')
    with g.push(tr(0, 0, -drop)): F.shrub(g, seed, .34)
def bench(g, w): 
    for x in (-w/2+.15, w/2-.15): g.box(x-.03, -.40, 0, x+.03, -.02, .40, BS)
    for i in range(4): g.box(-w/2, -.42+i*.105, .4005, w/2, -.33+i*.105, .44, 'Teak')
def outsofa(g, w):
    for z in (.12, .30): g.box(-w/2, -.80, z, w/2, -.0, z+.04, BS)
    for x in (-w/2, w/2-.04):
        for y in (-.80, -.04): g.box(x, y, 0, x+.04, y+.04, .1195, BS); g.box(x, y, .1605, x+.04, y+.04, .2995, BS); g.box(x, y, .3405, x+.04, y+.04, .62, BS)
        g.box(x-.01, -.80, .6205, x+.05, 0, .65, 'Teak')
    n = 3; q = (w-.1)/n
    for i in range(n): g.rbox(-w/2+.05+i*q+.005, -.78, .345, -w/2+.05+(i+1)*q-.005, -.1, .47, .05, 'Fabric grey'); F.pillow(g, -w/2+.05+(i+.5)*q, -.2, .47, q-.06, .40, 'Fabric grey', rot=0)
    F.pillow(g, -w/2+.35, -.38, .47, .4, .38, 'Fabric mustard'); F.pillow(g, w/2-.35, -.38, .47, .4, .38, 'Fabric rust')
T = 3.6
put('Terrace|steel and teak pergola', ST, 0, 0, 0, terrace_pergola, z=T); put('Terrace|laser-cut corten screen', ST, 13.66, -3.66, 90, jaali, 2.2, 2.3, z=T+.05)
put('Terrace|outdoor sofa', OF, 13.52, -3.62, E, outsofa, 1.9, z=T); put('Terrace|coffee table', OF, 12.15, -3.4, 90, F.coffee_rect, .9, .5, 'Teak', BS, z=T); put('Terrace|pipe-leg bar', OF, 11.45, -4.62, 0, pipe_bar, 1.7, z=T)
for x in (10.95, 11.45, 11.95): put('Terrace|bar stool', OF, x, -4.15, 0, F.stool, z=T)
put('Terrace|corten planter', OF, 10.48, -1.7, 90, planter, 1.2, .34, .5, 1, z=T); put('Terrace|corten planter', OF, 13.52, -1.6, 90, planter, 1.2, .34, .5, 1, z=T); put('Terrace|hanging plant', OF, 10.9, -2.46, 0, hanging, .45, 3, z=T+2.55); put('Terrace|hanging plant', OF, 13.1, -.95, 0, hanging, .45, 3, z=T+2.55)
put('Balcony|steel and glass pergola', ST, 0, 0, 0, balcony_pergola, z=T); put('Balcony|chair', OF, 5.6, 8.1, 65, F.armchair, 'Fabric cream', z=T); put('Balcony|chair', OF, 7.3, 8.15, -65, F.armchair, 'Fabric cream', z=T); put('Balcony|table', OF, 6.45, 7.95, 0, F.side_table, .26, .5, z=T); put('Balcony|corten planter', OF, 8.6, 8.28, 0, planter, 1.1, .3, .42, 5, z=T)
for i, x in enumerate((4.85, 8.95)): put('Balcony|hanging plant', OF, x, 7.6, 0, hanging, .4, 7+i, z=T+2.6)
put('Courtyard|steel and teak pergola', ST, 0, 0, 0, court_pergola); put('Courtyard|steel portal', ST, 0, 0, 0, court_portal); put('Courtyard|green steel trellis', ST, 0, 0, 0, trellis)
for x in (5.01, 8.79): put('Courtyard|laser-cut corten screen', ST, x, 12.5, 0, jaali, 1.0, 2.6, z=.12)
put('Courtyard|teak swing', OF, 4.95, 9.3, 90, F.swing, 1.05, 2.86-.36+.02, z=.36); put('Courtyard|steel bench', OF, 7.3, 12.38, N, bench, 1.5); put('Courtyard|side table', OF, 8.55, 9.2, 0, F.side_table, .24, .45, z=.36)
put('Courtyard|hanging plant', OF, 7.9, 10.0, 0, hanging, .5, 4, z=2.86); put('Courtyard|hanging plant', OF, 5.9, 10.0, 0, hanging, .5, 4, z=2.86)
put('Sit-out|steel and teak pergola', ST, 0, 0, 0, front_pergola, z=.45); put('Sit-out|laser-cut corten screen', ST, 4.95, 1.4, 0, jaali, 1.0, 2.55, z=.45); put('Sit-out|teak and steel bench', OF, 8.6, 2.93, N, bench, 1.3, z=.45); put('Sit-out|hanging plant', OF, 8.9, 1.4, 0, hanging, .5, 4, z=3.0)
def court(g):
    for i in range(10): g.box(4.7, 8.72+i*.118, .30, 9.1, 8.72+i*.118+.108, .36, 'Teak')
    g.box(4.75, 8.75, 0, 9.05, 9.85, .2995, BS); k = B(4.6, 10.15, 6.6, 11.25); g.prism(k.difference(B(4.7, 10.25, 6.5, 11.15)), -.03, .25, 'Granite'); g.box(4.7005, 10.2505, -.03, 6.4995, 11.1495, .17, 'Water')
    for i in range(3): g.cyl(7.3, 10.35+i*.62, -.0, .045, .25, 'Granite', 20)
put('Courtyard|deck and lily pond', CY, 0, 0, 0, court); put('Courtyard|tree', PL, 7.95, 11.2, 0, F.tree, 3.0)
for i, (x, y) in enumerate(((5.0, 11.8), (7.0, 11.9), (9.0, 10.5), (4.85, .35), (5.5, .9), (8.4, .7), (9.0, .35))): put('Court shrub', PL, x, y, i*50, F.shrub, 2, .55)
# ================= EXTERIOR SHELL, ROOFS, SITE =================
GF = unary_union([B(0, 0, 4.4, 12.6), B(9.4, 0, 13.8, 12.6), B(4.4, 3, 9.4, 8.7)]); FF = unary_union([B(0, 0, 4.4, 10.56), B(4.4, 3, 9.4, 6.925), B(9.4, 0, 13.8, 6.05), B(9.4, 6.05, 9.6, 6.925)])
WE, CP = 'Wall exterior', 'Charcoal plaster'
put('Plinth', EX, 0, 0, 0, lambda g: g.prism(GF, 0, .445, CP))
def slab(g): g.prism(GF.difference(B(.2, 4.7, 3.15, 6.7)), 3.4505, 3.595, WE, bottom='Wall ceiling')
put('First floor slab', SL, 0, 0, 0, slab)
def roofs(g):
    g.prism(FF, 6.6005, 6.75, WE, bottom='Wall ceiling')
    for r in ((0, 0, 4.4, 10.56), (9.4, 0, 13.8, 6.05)):
        q = B(r[0]-.15, r[1]-.6, r[2]+.15, r[3]+.15); inn = B(r[0]+.15, r[1]-.45, r[2]-.15, r[3]-.15); g.prism(q.difference(B(*r)), 6.6, 6.7495, WE); g.prism(q.difference(inn), 6.7505, 7.2, WE); g.prism(inn, 6.7505, 6.765, 'Concrete')
    m = B(4.55, 2.4, 9.25, 7.4); g.prism(m.difference(B(4.55, 2.55, 9.25, 7.25)), 6.7505, 6.95, WE); g.prism(m.difference(FF), 6.6, 6.7495, WE)
    for r in ((9.4, 6.05, 13.8, 12.6), (0, 10.56, 4.4, 12.6)):
        q = B(*r).difference(B(9.4, 6.05, 9.6, 6.925)); g.prism(q.difference(q.buffer(-.15, join_style=2)), 3.6005, 4.2, WE); g.prism(q.buffer(-.15, join_style=2), 3.5955, 3.61, 'Concrete')
    g.box(1.2, 5, 6.7655, 3, 6.4, 7.0, WE); g.cyl(2.1, 5.7, 7.0005, 8.1, .55, 'Ceramic white', 32)
    for i in range(2):
        for j in range(3):
            with g.push(tr(9.95+j*1.2, 7.5+i*2.35, 3.72), rx(11)): g.box(0, 0, 0, 1.1, 2.1, .035, 'Steel', top='Solar')
put('Roofs and parapets', RO, 0, 0, 0, roofs)
items = [(k, i[0], *[c/1000 for c in i[1:5]]) for k in 'GF' for i in geoj[k]['items']]
def clad(g, axis, pos, th, lo, hi, zl, zh, m):
    p = B(lo, zl, hi, zh)
    for k, t, x0, y0, x1, y1 in items:
        c0, c1, u0, u1 = (x0, x1, y0, y1) if axis == 'x' else (y0, y1, x0, x1); z0, z1 = zr(t, k, x0, y0); f = .45 if k == 'G' else 3.6
        if c1-c0 < .3 and c0-.02 <= pos <= c1+.02: p = p.difference(B(u0, z0+f, u1, z1+f))
    ms = (tr(0, pos), rx(90)) if axis == 'y' else (tr(pos, 0), rz(90), rx(90))
    a, c = sorted((0, -th if axis == 'y' else th))
    with g.push(*ms): g.prism(p, a, c, m)
def finishes(g):
    clad(g, 'y', 0, -.04, 0, .9, .45, 3.6, 'Laterite'); clad(g, 'x', 0, -.04, 0, 1, .45, 3.6, 'Laterite'); clad(g, 'x', 0, -.04, 4.5, 6.9, .45, 6.6, 'Laterite'); clad(g, 'y', 3, -.015, 4.4, 9.4, 3.6, 6.6, CP); clad(g, 'y', 12.6, .04, 9.4, 10.5, .45, 3.6, 'Laterite'); clad(g, 'x', 9.4, -.04, 11.5, 12.6, .45, 3.6, 'Laterite'); clad(g, 'x', 13.8, .04, 4.3, 7.45, .45, 3.6, 'Laterite'); clad(g, 'x', 13.8, .015, 4.3, 6.05, 3.6, 6.6, CP)
    for a in ((-.15, -.6, 3.6, 4.55, -.0405, 3.8), (-.15, -.6, 3.8005, .05, -.0005, 6.5995), (4.35, -.6, 3.8005, 4.55, -.0005, 6.5995), (9.25, -.6, 3.42, 10.1, -.0005, 3.6), (9.25, -.6, 3.6005, 9.45, -.0005, 6.5995), (13.75, -.6, 3.6005, 13.95, -.0005, 6.5995)): g.box(*a, WE)
    for i in range(7): g.box(3.55+i*.12, -.42, 3.8005, 3.59+i*.12, -.28, 6.5995, 'Teak')
    for k, t, x0, y0, x1, y1 in items:
        if t[0] not in 'WV': continue
        zt = zr(t, k, x0, y0)[1]+(.45 if k == 'G' else 3.6)+.06
        if x0 == 0: g.box(-.5, y0-.15, zt, -.0405, y1+.15, zt+.08, WE)
        elif x1 == 13.8: g.box(13.8405, y0-.15, zt, 14.3, y1+.15, zt+.08, WE)
        elif y1 == 12.6: g.box(x0-.15, 12.6005, zt, x1+.15, 13.1, zt+.08, WE)
    g.box(3.05, 12.6005, 2.62, 4.25, 13.3, 2.7, WE)
    for x in (10.2, 13.5): g.box(x, -5, 0, x+.3, -4.7, 3.2995, 'Laterite')
    g.box(10.1005, -5.1, 3.3, 13.9, -.0005, 3.585, WE); g.box(10.15, -5.05, 3.5855, 13.85, -.0005, 3.6, 'Teak')
    def rail(x0, y0, x1, y1):
        n = max(1, round(math.hypot(x1-x0, y1-y0)/1.2)); h = x1-x0 > y1-y0
        for i in range(n): a, c = (i+.015)/n, (i+.985)/n; g.box(*((x0+(x1-x0)*a, y0-.006, 3.68, x0+(x1-x0)*c, y0+.006, 4.6) if h else (x0-.006, y0+(y1-y0)*a, 3.68, x0+.006, y0+(y1-y0)*c, 4.6)), 'Glass')
        for z0, z1 in ((3.6, 3.68), (4.6005, 4.64)): g.box(*((x0, y0-.025, z0, x1, y0+.025, z1) if h else (x0-.025, y0, z0, x0+.025, y1, z1)), BS)
    rail(10.2, -5.0, 10.2, -.02); rail(10.23, -5.0, 13.77, -5.0); rail(13.8, -5.0, 13.8, -.62); rail(4.4, 8.63, 9.4, 8.63)
put('Cladding, frames, shades and railings', EX, 0, 0, 0, finishes)
def sconce(g): g.box(-.05, -.02, -.05, .05, 0, .05, BS); g.box(-.06, -.14, -.08, .06, -.0205, .08, BS, top='LED warm')
for x, y, z, r in [(.45, -.04, 2.35, 0), (3.9, 0, 2.35, 0), (6.1, 2.985, 2.3, 0), (7.7, 2.985, 2.3, 0), (9.8, 0, 2.3, 0), (11.3, 0, 2.2, 0), (12.8, 0, 2.2, 0), (10.35, -5, 2.1, 0), (13.65, -5, 2.1, 0), (.5, 0, 5.3, 0), (10.4, 0, 5.4, 0), (5.1, 2.985, 5.3, 0), (8.7, 2.985, 5.3, 0), (-.04, 4.85, 2.35, E), (-.04, 6.55, 2.35, E), (-.04, 4.85, 5.3, E), (-.04, 6.55, 5.3, E), (0, 7.5, 2.35, E), (0, 2.2, 5.3, E), (13.8, .7, 2.35, WW), (13.8, 3.3, 2.35, WW), (13.84, 7.2, 2.35, WW), (13.8, 9.0, 2.35, WW), (13.8, .7, 5.3, WW), (9.95, 12.64, 2.35, S), (13.1, 12.6, 2.35, S), (1.3, 12.6, 2.35, S), (4.7, 8.7, 2.3, S), (9.1, 8.7, 2.3, S), (4.7, 6.925, 5.5, S), (9.1, 6.925, 5.5, S)]+[(17.3, y_, 1.0, E) for y_ in (-7.2, -4.4, -1.6, 1.2, 4.0)]: put('Up-down wall light', EX, x, y, r, sconce, z=z)
X0, X1, Y0, Y1 = -3.5, 17.3, -9.5, 16
def site(g):
    walk = GF.buffer(.75, join_style=2).difference(unary_union([GF, B(4.4, 8.7, 9.4, 13.4), B(4.4, -2, 9.4, 3), B(8.6, -2, 15, 0)])); pads = []
    def grid(x0, y0, x1, y1, nx, ny, q=.13):
        dx, dy = (x1-x0)/nx, (y1-y0)/ny
        for i in range(nx):
            for j in range(ny): g.box(x0+i*dx+q/2, y0+j*dy+q/2, -.0195, x0+(i+1)*dx-q/2, y0+(j+1)*dy-q/2, .05, 'Paver')
    grid(9.9, -11.2, 14.1, 0, 4, 11); grid(6, -1.5, 7.8, .4, 2, 2); grid(7.8, -1.5, 9.9, -.3, 2, 1)
    g.prism(B(X0, Y0, X1, Y1).difference(GF), -.1, -.02, 'Grass'); g.prism(B(-10, -11.2, 24, Y0-.15), -.1, -.02, 'Grass'); g.prism(B(-10, -17.5, 24, -11.2005), -.1, -.03, 'Asphalt'); g.prism(walk, -.0195, .04, 'Granite'); g.box(4.4005, 1.3, -.0195, 9.3995, 2.9995, .45, 'Granite')
    for i in range(2): g.box(6, .4+.3*i, -.0195, 7.8, .4+.3*(i+1)-.0005, .15*(i+1), 'Granite')
    for r in ((X0-.15, Y0, X0, Y1, 1.5), (X1, Y0, X1+.15, Y1, 1.5), (X0-.15, Y1, X1+.15, Y1+.15, 1.5), (X0-.15, Y0-.15, 9.45, Y0, .85), (14.55, Y0-.15, X1+.15, Y0, .85)): g.box(r[0], r[1], -.1, r[2], r[3], r[4], WE); g.box(r[0]-.04, r[1]-.04, r[4]+.0005, r[2]+.04, r[3]+.04, r[4]+.06, CP)
    for x in (9.451, 14.1): g.box(x, Y0-.3, -.1, x+.448, Y0+.15, 1.7, 'Laterite'); g.box(x-.05, Y0-.35, 1.7005, x+.5, Y0+.2, 1.76, CP)
    for i in range(27): g.box(14.6+i*.1, Y0+.12, .1605, 14.64+i*.1, Y0+.16, 1.3995, BS)
    for z in (.1, 1.4): g.box(14.6, Y0+.12, z, 17.2, Y0+.16, z+.06, BS)
put('Site, pavers and compound wall', SI, 0, 0, 0, site); put('Car', SI, 12.0, -4.5, 0, F.car, 'Steel', z=.05)
for i, (x, y, h) in enumerate(((-6, 20, 8), (2, 21, 9), (11, 20.5, 8.5), (19.5, 19, 9), (20.5, 6, 8), (-6.5, 7, 8.5), (16.3, 13.8, 7))): put('Coconut palm', PL, x, y, i*60, F.palm, h, 3, 22, 2.9, z=-.05)
for i, (x, y) in enumerate(((-2.4, 14.6), (15.9, -7.5), (-1, 19), (-6, 14))): put('Garden tree', PL, x, y, i*70, F.tree, 4.2, 8, z=-.05)
for i in range(26): x, y = ([(-3, -8.9+i*1.6) for i in range(13)]+[(16.8, -8.9+i*1.6) for i in range(13)])[i]; put('Garden shrub', PL, x, y, i*40, F.shrub, 3, .8, z=-.05)
# room names
NM = {'G': dict(living='LIVING', kitchen='OPEN KITCHEN', work='WORK', store='STORE', dining='DINING', bed2='BEDROOM 2', bath2='BATH 2', bath1='BATH 1', dress1='DRESS', suite='SUITE'), 'F': dict(bed3='BEDROOM 3', bath3='BATH 3', theatre='HOME THEATRE', lounge='LOUNGE', bed4='BEDROOM 4', bath4='BATH 4', dress4='DRESS')}
def labels(g, k):
    for n, t in NM[k].items(): r = (RG if k == 'G' else RF)[n]; g.text(t, (r[0]+r[2])/2, (r[1]+r[3])/2, 2.5, .22 if (r[2]-r[0])*(r[3]-r[1]) > 6 else .13, 'Label', plate='Ceramic white')
for k, z in (('G', .45), ('F', 3.6)): put('Room names '+k, LB, 0, 0, 0, labels, k, z=z)
# ---------- clash check: furniture against walls and against each other
def foot(nm, x, y, z, r):
    out = []
    for m, P, mat, *_ in geos[nm].f:
        q = (m@np.c_[P, np.ones(len(P))].T).T[:, :3]
        if q[:, 2].min() < 1.9 and q[:, 2].max() > .06: out.append(q[:, :2])
    if not out: return None
    p = affinity.rotate(Polygon(np.array(B(*np.vstack(out).min(0), *np.vstack(out).max(0)).exterior.coords)), r, origin=(0, 0)); return affinity.translate(p, x, y)
bad = 0; Wp = {'GF': 'G', 'FF': 'F'}; its = []
for d, nm, full, x, y, z, r, t in todo:
    if t[3:] in ('Furniture', 'Kitchen + wardrobes', 'Bath fittings') and 'stair' not in full.lower() and t[:2] in Wp:
        p = foot(nm, x, y, z, r)
        if p is None: continue
        w = unary_union([B(*[c/1000 for c in q]) for q in geoj[Wp[t[:2]]]['walls']]); a = p.buffer(-.02).intersection(w).area
        if a > .004: print('WALL CLASH', full, round(a, 3)); bad += 1
        for i in geoj[Wp[t[:2]]]['items']:
            if zr(i[0], Wp[t[:2]], i[1]/1000, i[2]/1000)[0] == 0 and i[0] != 'FG':
                x0, y0, x1, y1 = [c/1000 for c in i[1:5]]; v = y1-y0 > x1-x0; dz = B(x0-.35, y0+.1, x1+.35, y1-.1) if v else B(x0+.1, y0-.35, x1-.1, y1+.35); a = p.intersection(dz).area
                if a > .03: print('BLOCKS OPENING', full, i[0], round(a, 2)); bad += 1
        for q, f2, t2 in its:
            if t2[:2] == t[:2] and not any(s in full+f2 for s in ('slat', 'panelling', 'splash', 'upper', 'hood')) and p.intersection(q).area > .05 and {full, f2} != {'Kitchen - stool', 'Kitchen - island'} and 'TV' not in full: print('OVERLAP', full, '/', f2, round(p.intersection(q).area, 2)); bad += 1
        its.append((p, full, t))
print('clashes', bad)
# plants must not poke into the house
for d, nm, full, x, y, z, r, t in todo:
    if t in ('Trees + plants', 'Outdoor furniture', 'Courtyards', 'Steelwork + pergolas') and z < 3:
        hit = 0
        for m, P, *_ in geos[nm].f:
            q = (m@np.c_[P, np.ones(len(P))].T).T[:, :3]; a = math.radians(r); X = x+q[:, 0]*math.cos(a)-q[:, 1]*math.sin(a); Y = y+q[:, 0]*math.sin(a)+q[:, 1]*math.cos(a)
            hit = max([hit]+[min(px, 4.38-px, py, 12.6-py) if px < 4.4 else min(px-9.42, 13.8-px, py, 12.6-py) for px, py, pz in zip(X, Y, q[:, 2]+z) if .5 < pz < 3.5])
        if hit > .15: print('POKES INTO HOUSE', full, round(hit, 2))
# ---------- place, scenes, write
for d, nm, full, x, y, z, r, t in todo: b.add_instance(d, name=full, translation=(x*IN, y*IN, z*IN), rotation=((0, 0, 1), math.radians(r)) if r else None, layer=L[t])
FFT = [n for n in names if n.startswith('FF')]; RF_ = ['Roof + parapets']; UP = FFT+RF_+['Exterior finishes', 'Steelwork + pergolas', 'Outdoor furniture']; LBL = ['Room names']; CEG = ['GF Ceiling + lights']; CEF = ['FF Ceiling + lights']
SC = [('01 Exterior front', (1.5, -20, 4.5), (7.2, 0, 3.0), 42, LBL), ('02 Exterior rear court', (6.9, 24, 7), (6.9, 9, 2.4), 40, LBL), ('03 Aerial', (-11, -17, 19), (7, 3, 1), 42, LBL),
 ('04 Ground floor cutaway', (4.5, -9, 19), (6.9, 5.2, 0), 46, UP+CEG+LBL), ('05 First floor cutaway', (4.5, -9, 22), (6.9, 3.6, 3), 42, RF_+CEF+LBL), ('06 Ground floor plan', (6.9, 4, 50), (6.9, 4, 0), 40, UP+CEG), ('07 First floor plan', (6.9, 4, 50), (6.9, 4, 0), 40, RF_+CEF+['Steelwork + pergolas']),
 ('10 Living', (3.95, 4.2, 2.05), (1.0, .9, 1.25), 66, LBL), ('11 Living TV wall', (3.6, .75, 2.05), (1.4, 4.5, 1.5), 66, LBL), ('12 Foyer and dining', (5.0, 3.6, 2.1), (7.6, 8.4, 1.5), 66, LBL), ('13 Open kitchen', (4.6, 7.0, 2.1), (1.0, 9.8, 1.5), 66, LBL), ('14 Suite room', (9.95, 11.9, 2.1), (13.0, 7.8, 1.2), 66, LBL), ('15 Bedroom 2', (10.0, 3.9, 2.1), (13.0, .5, 1.2), 66, LBL), ('16 Bath 1', (11.4, 6.1, 2.1), (13.2, 7.0, 1.4), 72, LBL),
 ('20 Home theatre', (3.9, 7.1, 5.3), (1.5, 10.2, 4.7), 72, LBL), ('21 Family lounge', (4.7, 6.4, 5.25), (8.4, 3.8, 4.4), 66, LBL), ('22 Bedroom 3', ((3.45, 2.75, 5.1), (.5, .9, 4.5), 70, LBL), ('23 Bedroom 4', (13.3, 3.6, 5.25), (10.0, .9, 4.3), 68, LBL), ('24 Steel staircase', (4.9, 5.0, 2.1), (.6, 5.9, 2.2), 64, LBL),
 ('30 Pergola terrace', (10.6, -.7, 5.3), (13.3, -4.6, 4.5), 70, LBL), ('31 Rear balcony', (4.7, 7.1, 5.3), (9.2, 8.5, 4.7), 70, LBL), ('32 Courtyard pergola', (6.9, 15.6, 1.9), (6.8, 8.7, 1.7), 56, LBL), ('33 Sit-out', (6.9, -5.5, 1.7), (6.9, 3, 1.9), 52, LBL)]
for n, e, t, f, h in SC:
    pl = 'plan' in n; b.add_scene(n, tuple(v*IN for v in e), tuple(v*IN for v in t), up=(0, 1, 0) if pl else None, fov=f, hidden_layers=[L[k] for k in h], perspective=not pl, ortho_height=24*IN)
data = b.to_bytes(); old = struct.pack('<6d', 90, -120, 80, 0, 0, 0); i = data.find(old); e0, t0 = [np.array(v, float)*IN for v in SC[0][1:3]]; f0 = (t0-e0)/np.linalg.norm(t0-e0); up = np.array([0, 0, 1.])-f0*f0[2]; up /= np.linalg.norm(up)
if i > 0: data = data[:i]+struct.pack('<9d', *e0, *t0, *up)+data[i+72:]
open(OUT, 'wb').write(data)
# ---------- same geometry for the renderer
D = {}
for nm, g in geos.items():
    fs = []
    for m, P, mat, soft, Hs, U, V, st in g.f:
        w, h = M.size.get(mat, (1, 1)); rings = [P, *Hs]; uv = [[(0, 0), (1, 0), (1, 1), (0, 1)]] if st else [[(float(p@U/w), float(p@V/h)) for p in r] for r in rings]
        fs.append((mat, soft, [[tuple((m@np.array([*p, 1.]))[:3]) for p in r] for r in rings], uv))
    D[nm] = fs
pickle.dump(dict(defs=D, inst=[t[1:] for t in todo], rgb=RGB, tex=TEXF, scenes=SC), open(DUMP, 'wb'))
print('components', len(stats), 'instances', len(todo), 'faces', sum(stats.values()), 'MB', round(len(data)/1e6, 1))
