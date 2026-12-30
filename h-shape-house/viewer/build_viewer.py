"""Builds the single-file HTML viewer (3D model, photos, plans) from the SketchUp geometry dump.
usage: blender-python build_viewer.py dump.pkl three.bundle.js PLAN_PREFIX out.html
  dump.pkl         written by ../sketchup/build_skp.py
  three.bundle.js  npm i three@0.188.0 esbuild; npx esbuild three.entry.js --bundle --minify --format=iife --global-name=T --outfile=three.bundle.js
  PLAN_PREFIX      prefix of the _gf/_ff/_el PNG plots of the drawing"""
import sys, os, io, json, pickle, gzip, base64, math, struct
import numpy as np, bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from PIL import Image, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
dump, three, plan, out = sys.argv[-4:]
D = pickle.load(open(dump, 'rb')); buf = bytearray(); defs = {}; mats = list(D['tex'])+list(D['rgb'])
def add(a): 
    while len(buf) % 4: buf.append(0)
    o = len(buf); buf.extend(a.tobytes()); return o
for name, faces in D['defs'].items():
    groups = {}
    for mat, soft, rings, uvs in faces: groups.setdefault(mat, []).append((soft, rings, uvs))
    parts = []
    for mat, fs in groups.items():
        P, N, U, I, near = [], [], [], [], {}; softs = []
        for soft, rings, uvs in fs:
            r = [[Vector(map(float, p)) for p in q] for q in rings]; e = r[0]
            n = sum(((e[i]-e[0]).cross(e[(i+1) % len(e)]-e[0]) for i in range(len(e))), Vector()); area = n.length
            if area < 1e-10: continue
            n = n/area; flat = [p for q in r for p in q]; base = len(P)
            tri = [(0, i, i+1) for i in range(1, len(flat)-1)] if len(flat) <= 4 and len(r) == 1 else tessellate_polygon(r)
            for t in tri:
                c = (flat[t[1]]-flat[t[0]]).cross(flat[t[2]]-flat[t[0]]); t = t if c.dot(n) > 0 else t[::-1]; I += [base+k for k in t]
            for p, uv in zip(flat, [u for q in uvs for u in q]):
                if soft: near.setdefault(tuple(round(v, 4) for v in p), []).append((n, area)); softs.append(len(P))
                P.append(tuple(p)); N.append(n); U.append(uv)
        smooth = {}
        for i in softs:
            s = Vector()
            for n, a in near[tuple(round(v, 4) for v in P[i])]:
                if n.dot(N[i]) > .6: s += n*a
            if s.length > 0: smooth[i] = s.normalized()
        for i, n in smooth.items(): N[i] = n
        if not I: continue
        yup = lambda a: np.array([(p[0], p[2], -p[1]) for p in a])  # three.js is Y up
        n8 = np.zeros((len(N), 4), np.int8); n8[:, :3] = np.round(yup(N)*127)
        parts.append([mats.index(mat), len(P), add(yup(P).astype('<f4')), add(n8), add(np.array(U, '<f4')), len(I), add(np.array(I, '<u4'))])
    defs[name] = parts
tag = lambda full, t: {'Room names G': 'Names G', 'Room names F': 'Names F'}.get(full, t)
inst = [[n, x, z, -y, r, tag(full, t)] for n, full, x, y, z, r, t in D['inst'] if tag(full, t)]
def uri(im, fmt='JPEG', **k): b = io.BytesIO(); im.save(b, fmt, **k); return 'data:image/%s;base64,' % fmt.lower()+base64.b64encode(b.getvalue()).decode()
PLAIN = ('Rug A', 'Corten steel', 'Concrete', 'Floor wood', 'Floor marble', 'Floor greige', 'Limewash', 'Grasscloth', 'Oak veneer', 'Teak honey', 'Check wall', 'Tile block print')
ART = ('Mural', 'Gold', 'Fabric procession', 'Peacock', 'Textile', 'Kids', 'Medallion', 'Rug block')  # kept in proportion and sharp
def shrink(k, im):
    if k.startswith(ART): m = 384 if k[0] == 'M' and k[1] == 'e' else 900; im.thumbnail((m, m), 1); return im
    return im.resize((512, 512) if k in PLAIN else (256, 256), 3)
tex = {k: uri(shrink(k, Image.open(os.path.join(ROOT, 'sketchup', v)).convert('RGB')), quality=82) for k, v in D['tex'].items()}
model = dict(mats=mats, size=None, rgb=D['rgb'], tex=tex, defs=defs, inst=inst, scenes={s[0][:2]: [[s[1][0], s[1][2], -s[1][1]], [s[2][0], s[2][2], -s[2][1]], s[3], s[4]] for s in D['scenes']})
CAP = {'00': 'Kerala street scene (AI photoreal)', '01': 'Front', '02': 'Front left corner', '03': 'Front right corner', '04': 'Left side', '05': 'Right side', '06': 'Rear', '07': 'Rear left corner', '08': 'Rear right corner', '09': 'Aerial', '10': 'Entrance', '11': 'Rear courtyard', '12': 'Front, evening', '13': 'Pergola terrace', '14': 'Rear balcony', '15': 'Courtyard deck and swing', '16': 'Front, morning', '17': 'Night, lawn and stone pavers', '18': 'Night, garden wall and sconces (8K)', '19': 'Night, front',
       '20': 'Living', '21': 'Living, TV wall', '22': 'Dining and pooja', '23': 'Open kitchen', '24': 'Suite room', '25': 'Bedroom 2', '26': 'Bath 1', '27': 'Staircase', '28': 'Stair gallery and lanterns', '29': 'Pooja, gold lotus wall', '30': 'Home theatre', '31': 'Family lounge', '32': 'Bedroom 3', '33': 'Bedroom 4'}
photos = []
for folder in ('exterior/renders', 'interior-renders'):
    for f in sorted(os.listdir(os.path.join(ROOT, folder))):
        if not f.endswith('.jpg'): continue
        im = Image.open(os.path.join(ROOT, folder, f)).convert('RGB'); im.thumbnail((1920, 1080) if f[:2] == '00' else (1600, 900), 1); photos.append([CAP[f[:2]], 'out' if folder[0] == 'e' else 'in', uri(im, quality=80)])
plans = []
for k, t in (('gf', 'Ground floor plan'), ('ff', 'First floor plan'), ('el', 'Front elevation and schedules')):
    im = Image.open(f'{plan}_{k}.png').convert('RGB'); im = im.crop((0, int(im.height*(.32 if k == 'el' else 0)), int(im.width*(.86 if k == 'gf' else 1)), im.height));  # drop strays from the neighbouring drawing
    bb = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).getbbox(); im = im.crop((max(0, bb[0]-30), max(0, bb[1]-30), min(im.width, bb[2]+30), min(im.height, bb[3]+30))); plans.append([t, im.width, im.height, uri(im.quantize(48), 'PNG', optimize=True)])
b64 = lambda b: base64.b64encode(gzip.compress(bytes(b), 9)).decode()
html = open(os.path.join(HERE, 'viewer.template.html'), encoding='utf8').read()
lib = open(three, encoding='utf8').read().replace('</script', '<\\/script')
for k, v in {'/*THREE*/': lib, '@@BIN@@': b64(buf), '@@MODEL@@': b64(json.dumps(model, separators=(',', ':')).encode()), '"@@PHOTOS@@"': json.dumps(photos), '"@@PLANS@@"': json.dumps(plans)}.items():
    assert html.count(k) == 1, k; html = html.replace(k, v)
open(out, 'w', encoding='utf8').write(html); print('verts MB', round(len(buf)/1e6, 1), 'photos', len(photos), 'html MB', round(len(html)/1e6, 2))
