"""Full-finish exterior of the H-shaped house. Geometry comes from ../build_plan.py (geometry.json).
usage: python scene.py OUTDIR [--views a,b] [--scale 100] [--samples 96] [--save file.blend] [--glb file.glb]"""
import bpy, json, math, random, sys, os, argparse
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from shapely.geometry import box as sbox, Polygon
from shapely.ops import unary_union
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--views", default="")
ap.add_argument("--scale", type=int, default=100); ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--save"); ap.add_argument("--glb"); a = ap.parse_args()
random.seed(4); np.random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
geo = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "geometry.json")))
HOUSE = bpy.data.collections.new("House"); SITE = bpy.data.collections.new("Site"); PLANTS = bpy.data.collections.new("Plants"); LIB = bpy.data.collections.new("Library")
for c in (HOUSE, SITE, PLANTS): sc.collection.children.link(c)

# ---------------- materials ----------------
FLAT = {}
class M:
    def __init__(s, name, col, rough=.6, metal=0):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree
        s.b = s.nt.nodes["Principled BSDF"]; s.col = (*col, 1); FLAT[name] = (s.col, rough, metal)
        s.b.inputs["Base Color"].default_value = s.col; s.b.inputs["Roughness"].default_value = rough; s.b.inputs["Metallic"].default_value = metal
        s.m.diffuse_color = s.col
    def n(s, t, **k):
        x = s.nt.nodes.new(t)
        for q, v in k.items(): setattr(x, q, v)
        return x
    def l(s, o, i): s.nt.links.new(o, i)
    def pos(s): return s.n("ShaderNodeNewGeometry").outputs["Position"]
    def scaled(s, v, sc_):
        m = s.n("ShaderNodeMapping"); m.inputs["Scale"].default_value = sc_; s.l(v, m.inputs[0]); return m.outputs[0]
    def noise(s, v, scale, detail=4, rough=.6):
        x = s.n("ShaderNodeTexNoise"); s.l(v, x.inputs["Vector"]); x.inputs["Scale"].default_value = scale; x.inputs["Detail"].default_value = detail; x.inputs["Roughness"].default_value = rough
        return x.outputs["Fac"]
    def ramp(s, f, stops):
        r = s.n("ShaderNodeValToRGB"); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = (*c, 1)
        s.l(f, r.inputs[0]); return r.outputs[0]
    def mix(s, f, c1, c2, mode="MIX"):
        x = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for sock, v in ((x.inputs[0], f), (x.inputs[6], c1), (x.inputs[7], c2)):
            if isinstance(v, bpy.types.NodeSocket): s.l(v, sock)
            else: sock.default_value = v if isinstance(v, (int, float)) else (*v, 1)[:4]
        return x.outputs[2]
    def bump(s, h, st, d=.01):
        x = s.n("ShaderNodeBump"); x.inputs["Strength"].default_value = st; x.inputs["Distance"].default_value = d
        s.l(h, x.inputs["Height"]); s.l(x.outputs[0], s.b.inputs["Normal"])
    def base(s, c): s.l(c, s.b.inputs["Base Color"]); return s.m
    def wallmap(s):
        g = s.n("ShaderNodeNewGeometry"); p = s.n("ShaderNodeSeparateXYZ"); q = s.n("ShaderNodeSeparateXYZ"); s.l(g.outputs["Position"], p.inputs[0]); s.l(g.outputs["True Normal"], q.inputs[0])
        def mt(op, x, y=None):
            z = s.n("ShaderNodeMath", operation=op); s.l(x, z.inputs[0])
            if y is not None: s.l(y, z.inputs[1])
            return z.outputs[0]
        u = mt("ADD", mt("MULTIPLY", p.outputs[0], mt("ABSOLUTE", q.outputs[1])), mt("MULTIPLY", p.outputs[1], mt("ABSOLUTE", q.outputs[0])))
        c = s.n("ShaderNodeCombineXYZ"); s.l(u, c.inputs[0]); s.l(p.outputs[2], c.inputs[1]); return c.outputs[0]
    def brick(s, v, w, h, mortar, c1, c2, cm, offset=.5):
        x = s.n("ShaderNodeTexBrick"); s.l(v, x.inputs["Vector"]); x.offset = offset
        for k, val in {"Scale": 1, "Brick Width": w, "Row Height": h, "Mortar Size": mortar, "Mortar Smooth": .15, "Color1": (*c1, 1), "Color2": (*c2, 1), "Mortar": (*cm, 1)}.items(): x.inputs[k].default_value = val
        return x

def plaster(name, col):
    k = M(name, col, .75); p = k.pos(); d = tuple(c*.86 for c in col)
    streak = k.noise(k.scaled(p, (1.2, 1.2, .25)), 1.6, 5)
    k.bump(k.noise(p, 90, 3), .12, .004); return k.base(k.ramp(streak, [(.3, d), (.62, col)]))
WHITE = plaster("Plaster warm white", (.80, .77, .71)); GREY = plaster("Plaster charcoal", (.105, .108, .112)); INNER = plaster("Interior paint", (.78, .74, .66))
def f_laterite():
    k = M("Laterite cladding", (.40, .16, .085), .92); v = k.wallmap(); b = k.brick(v, .40, .20, .008, (.44, .175, .085), (.30, .105, .055), (.30, .22, .17))
    p = k.pos(); n1 = k.noise(p, 38, 6, .75); n2 = k.noise(p, 5, 3)
    c = k.mix(k.ramp(n1, [(.38, (1, 1, 1)), (.5, (0, 0, 0))]), b.outputs["Color"], (.14, .045, .025)); c = k.mix(.35, c, k.ramp(n2, [(.3, (.25, .09, .05)), (.7, (.55, .27, .13))]))
    h = k.mix(b.outputs["Fac"], k.ramp(n1, [(.32, (0, 0, 0)), (.6, (1, 1, 1))]), (0, 0, 0)); k.bump(h, .8, .012); return k.base(c)
LATERITE = f_laterite()
def wood(name, c1, c2, axis, rough=.42):
    k = M(name, tuple((x+y)/2 for x, y in zip(c1, c2)), rough); s_ = [22, 22, 22]; s_[axis] = 1.1
    n = k.noise(k.scaled(k.pos(), s_), 1.3, 7, .62); k.bump(n, .15, .003); return k.base(k.ramp(n, [(.3, c1), (.68, c2)]))
TEAK = wood("Teak vertical", (.13, .052, .02), (.36, .165, .068), 2); TEAKY = wood("Teak rafters", (.13, .052, .02), (.34, .155, .064), 1); DECK = wood("Deck boards", (.17, .085, .042), (.40, .23, .125), 0, .6)
ALU = M("Black aluminium", (.018, .018, .02), .35, .6).m; STEEL = M("Brushed steel", (.6, .6, .6), .25, 1).m
def f_glass(name, tint, refl):
    k = M(name, tint, .02); k.m.node_tree.nodes.remove(k.b); t = k.n("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (*tint, 1)
    g = k.n("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .01; fr = k.n("ShaderNodeFresnel"); fr.inputs[0].default_value = refl
    x = k.n("ShaderNodeMixShader"); k.l(fr.outputs[0], x.inputs[0]); k.l(t.outputs[0], x.inputs[1]); k.l(g.outputs[0], x.inputs[2]); k.l(x.outputs[0], k.nt.nodes["Material Output"].inputs[0]); return k.m
GLASS = f_glass("Window glass", (.88, .92, .92), 1.6); RAIL = f_glass("Railing glass", (.955, .985, .975), 1.35)
def tiles(name, col, w, h, mort, rough, var=.85, off=0., bump=.4, dirt=.25):
    k = M(name, col, rough); p = k.pos(); b = k.brick(p, w, h, mort, col, tuple(c*var for c in col), tuple(c*.45 for c in col), off)
    n = k.noise(p, 1.1, 6); c = k.mix(dirt, b.outputs["Color"], k.ramp(n, [(.3, tuple(c*.5 for c in col)), (.7, tuple(min(1, c*1.2) for c in col))])); inv = k.ramp(b.outputs["Fac"], [(0, (1, 1, 1)), (1, (0, 0, 0))])
    h_ = k.mix(.25, inv, k.noise(p, 60, 4)); k.bump(h_, bump, .006); return k.base(c)
FLOOR = tiles("Vitrified floor", (.62, .57, .49), .8, .8, .003, .18, .97, dirt=.05, bump=.05); GRANITE = tiles("Sit-out granite", (.20, .195, .19), .6, .6, .004, .35, .85)
PAVER = tiles("Interlock paver", (.34, .32, .295), .6, .3, .008, .82, .72, .5); STONE = tiles("Path stone", (.46, .41, .34), 1.2, .45, .02, .8, .8, .5)
def f_noise(name, c1, c2, sc_, rough, bs, bd):
    k = M(name, tuple((x+y)/2 for x, y in zip(c1, c2)), rough); p = k.pos(); n = k.noise(p, sc_, 8, .7); m_ = k.noise(p, .35, 4)
    k.bump(k.noise(p, sc_*4, 6, .8), bs, bd); return k.base(k.mix(.5, k.ramp(n, [(.3, c1), (.7, c2)]), k.ramp(m_, [(.3, c1), (.7, c2)])))
SOIL = f_noise("Soil and turf", (.05, .075, .02), (.12, .155, .042), 3, .95, .6, .03); ROAD = f_noise("Asphalt", (.045, .045, .047), (.085, .083, .08), 30, .88, .5, .006)
CONC = f_noise("Roof screed", (.40, .385, .36), (.55, .53, .50), 4, .85, .2, .004); PEBBLE = f_noise("Pebbles", (.25, .23, .2), (.75, .72, .66), 26, .7, 1, .03)
LINE = M("Road paint", (.7, .7, .68), .7).m; CURT = M("Curtain linen", (.72, .67, .58), .9).m; FAB = M("Fabric", (.35, .33, .30), .9).m; BARK = f_noise("Bark", (.10, .072, .05), (.24, .19, .14), 14, .95, 1, .02)
def f_solar():
    k = M("Solar cells", (.012, .02, .055), .12); b = k.brick(k.pos(), .16, .16, .004, (.012, .02, .055), (.010, .017, .045), (.35, .37, .4), 0); return k.base(b.outputs["Color"])
SOLAR = f_solar()
def f_water():
    k = M("Pond water", (.012, .03, .026), .03); k.b.inputs["IOR"].default_value = 1.33; k.bump(k.noise(k.pos(), 3.5, 3), .12, .02); return k.m
WATER = f_water()
def leaf(name, c1, c2):
    k = M(name, tuple((x+y)/2 for x, y in zip(c1, c2)), .45); g = k.n("ShaderNodeNewGeometry"); oi = k.n("ShaderNodeObjectInfo")
    ad = k.n("ShaderNodeMath", operation="MULTIPLY_ADD"); k.l(g.outputs["Random Per Island"], ad.inputs[0]); ad.inputs[1].default_value = .7
    m2 = k.n("ShaderNodeMath", operation="MULTIPLY"); k.l(oi.outputs["Random"], m2.inputs[0]); m2.inputs[1].default_value = .3; k.l(m2.outputs[0], ad.inputs[2])
    c = k.ramp(ad.outputs[0], [(0, c1), (1, c2)]); k.base(c); t = k.n("ShaderNodeBsdfTranslucent"); k.l(k.mix(1., c, (1.5, 1.7, .6), "MULTIPLY"), t.inputs[0])
    x = k.n("ShaderNodeMixShader"); x.inputs[0].default_value = .35; k.l(k.b.outputs[0], x.inputs[1]); k.l(t.outputs[0], x.inputs[2]); k.l(x.outputs[0], k.nt.nodes["Material Output"].inputs[0]); return k.m
LEAF = leaf("Leaves", (.030, .075, .012), (.10, .18, .030)); LEAF2 = leaf("Leaves dark", (.018, .055, .014), (.055, .125, .028)); PALM = leaf("Palm leaflets", (.045, .095, .014), (.15, .20, .035)); GRASS = leaf("Grass blades", (.07, .135, .02), (.17, .25, .045))
BLOOM = M("Bougainvillea", (.62, .035, .22), .6).m
def emit(name, col, st):
    k = M(name, col); k.b.inputs["Emission Color"].default_value = (*col, 1); k.b.inputs["Emission Strength"].default_value = st; return k.m
LAMP = emit("Warm lamp", (1, .72, .42), 4)

# ---------------- geometry helpers (metres) ----------------
def mesh(name, v, f, mat, col=HOUSE):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(mat); me.update()
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def B(name, x0, y0, z0, x1, y1, z1, mat, col=HOUSE):
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return mesh(name, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, col)
def boxes(name, L, mat, col=HOUSE):
    V, F = [], []
    for x0, y0, z0, x1, y1, z1 in L:
        n = len(V); V += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        F += [tuple(n+i for i in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    return mesh(name, V, F, mat, col)
def extrude(name, g, d0, d1, mat, col=HOUSE, to=lambda u, v, d: (u, v, d)):
    V, F = [], []
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.area < 1e-6: continue
        rings = [list(r.coords)[:-1] for r in [p.exterior, *p.interiors]]; flat = [q for r in rings for q in r]; n = len(V); N = len(flat)
        V += [to(*q, d0) for q in flat] + [to(*q, d1) for q in flat]
        for t in tessellate_polygon([[Vector((*q, 0)) for q in r] for r in rings]): F += [tuple(n+i for i in t), tuple(n+N+i for i in reversed(t))]
        k = 0
        for r in rings:
            for i in range(len(r)): j = (i+1) % len(r); F.append((n+k+i, n+k+j, n+N+k+j, n+N+k+i))
            k += len(r)
    o = mesh(name, V, F, mat, col); import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o

# ---------------- house shell ----------------
Z = {"G": (.45, 3.45), "F": (3.6, 6.6)}
L_, R_, BAR = sbox(0, 0, 4.4, 12.6), sbox(9.4, 0, 13.8, 12.6), sbox(4.4, 3, 9.4, 8.7)
FG_ = unary_union([L_, R_, BAR]); FF_ = unary_union([sbox(0, 0, 4.4, 10.56), sbox(4.4, 3, 9.4, 6.925), sbox(9.4, 0, 13.8, 6.05), sbox(9.4, 6.05, 9.6, 6.925)])
def zr(t, k, x0, y0):
    if t == "gap": return 0, 2.4
    if t[0] == "D": return 0, 2.4 if t == "D1" else 2.1
    if t in ("SD1", "SD2", "FG"): return 0, 2.4
    if t == "V": return 1.8, 2.4
    return (.9, 2.4) if k == "F" or (x0 < 4.5 and y0 > 6.9) else (.6, 2.1)
NP = dict(W1=4, W2=3, W3=3, W4=2, W5=2, V=1, FG=1, SD1=3, SD2=2)
extrude("Plinth", FG_, 0, .42, GREY); extrude("Ground floor tiles", FG_, .42, .45, FLOOR)
extrude("First floor slab", FG_, 3.45, 3.585, WHITE); extrude("First floor tiles", FF_, 3.585, 3.6, FLOOR)
extrude("Open roof finish", FG_.difference(FF_), 3.585, 3.6, CONC); extrude("Roof slab", FF_, 6.6, 6.75, WHITE)
allitems = []
for k in "GF":
    z0, z1 = Z[k]; W = unary_union([sbox(*[c/1000 for c in w]) for w in geo[k]["walls"]]); its = [(t, *[c/1000 for c in b]) for t, *b in geo[k]["items"]]
    extrude("Walls "+k, W.difference(unary_union([sbox(*i[1:]) for i in its])), z0, z1, WHITE)
    fill, fr, gl, wd, cu = [], [], [], [], []
    for t, x0, y0, x1, y1 in its:
        s_, h = zr(t, k, x0, y0); s_ += z0; h += z0; allitems.append((k, t, x0, y0, x1, y1, s_, h))
        if s_ > z0: fill.append((x0, y0, z0, x1, y1, s_))
        fill.append((x0, y0, h, x1, y1, z1)); vert = (y1-y0) > (x1-x0)
        if t == "gap": continue
        c = (x0+x1)/2 if vert else (y0+y1)/2; u0, u1 = (y0, y1) if vert else (x0, x1)
        def q(a0, b0, a1, b1, dep, off=0): return (c+off-dep/2, a0, b0, c+off+dep/2, a1, b1) if vert else (a0, c+off-dep/2, b0, a1, c+off+dep/2, b1)
        e = .055
        if t[0] == "D":
            wd += [q(u0, s_, u0+e, h, .12), q(u1-e, s_, u1, h, .12), q(u0, h-e, u1, h, .12), q(u0+e, s_, u1-e, h-e, .045)]
            if t == "D1":
                n = 9; w = (u1-u0-2*e)/n
                wd += [q(u0+e+i*w+.012, s_+.03, u0+e+(i+1)*w-.012, h-e-.03, .085) for i in range(n)]
                B("Door pull", u1-.27, y0+.01, s_+.6, u1-.235, y0+.05, s_+1.8, STEEL)
            continue
        n = NP[t]; fr += [q(u0, s_, u0+e, h, .1), q(u1-e, s_, u1, h, .1), q(u0+e, s_, u1-e, s_+e, .1), q(u0+e, h-e, u1-e, h, .1)]
        for i in range(1, n): m_ = u0+(u1-u0)*i/n; fr.append(q(m_-.03, s_+e, m_+.03, h-e, .08))
        gl.append(q(u0+e, s_+e, u1-e, h-e, .008)); 
        if t == "V": fr += [q(u0+e, s_+.1+i*.09, u1-e, s_+.115+i*.09, .09) for i in range(5)]
        elif t not in ("FG", "SD1"):
            inside = {0: 1, 1: -1}
            wing0 = 0 if (x0+x1)/2 < 4.6 else (9.4 if (x0+x1)/2 > 9.3 else 4.4); mid = wing0 + (2.2 if wing0 != 4.4 else 2.5)
            sg = (1 if mid > c else -1) if vert else (1 if c < (4 if k == "F" and y0 < 5 else 6) else -1)
            for lo, hi in ((u0-.12, u0+(u1-u0)*.27), (u1-(u1-u0)*.27, u1+.12)):
                V, F = [], []; m_ = 60
                for i in range(m_+1):
                    u = lo+(hi-lo)*i/m_; d = c+sg*(.17+.03*math.sin(i*1.05))
                    for zz in (max(z0+.02, s_-.15) if t != "SD2" else z0+.02, h+.12): V.append((d, u, zz) if vert else (u, d, zz))
                for i in range(m_): F.append((2*i, 2*i+2, 2*i+3, 2*i+1))
                o = mesh("Curtain", V, F, CURT); [setattr(p, "use_smooth", True) for p in o.data.polygons]
    boxes("Lintels and sills "+k, fill, WHITE); boxes("Frames "+k, fr, ALU); boxes("Glass "+k, gl, GLASS); boxes("Doors "+k, wd, TEAK)
def cap(name, g, z0, z1, over=0, t=.15, mat=WHITE):
    g2 = g.buffer(over, join_style=2); extrude(name, g2.difference(g2.buffer(-t-over, join_style=2)), z0, z1, mat)
# parapets
FL = sbox(0, 0, 4.4, 10.56); FM = sbox(4.4, 3, 9.4, 6.925); FR = sbox(9.4, 0, 13.8, 6.05)
for nm, g, zt, o in (("left", FL, 7.2, .12), ("right", FR, 7.2, .12)):
    x0, y0, x1, y1 = g.bounds; g2 = sbox(x0-.15, y0-.6, x1+.15, y1+.15)
    extrude("Roof overhang "+nm, g2.difference(g), 6.6, 6.75, WHITE); extrude("Parapet "+nm, g2.difference(sbox(x0+.15, y0-.45, x1-.15, y1-.15)), 6.75, zt, WHITE)
    extrude("Roof finish "+nm, sbox(x0+.15, y0-.45, x1-.15, y1-.15), 6.75, 6.77, CONC)
extrude("Parapet middle", sbox(4.55, 2.4, 9.62, 7.4).difference(FR.buffer(.15, join_style=2)).difference(sbox(4.55, 2.55, 9.45, 7.25)), 6.6, 6.9, WHITE); extrude("Middle overhang", sbox(4.55, 2.4, 9.62, 7.4).difference(FR.buffer(.15, join_style=2)).difference(FM), 6.55, 6.62, WHITE)
B("Middle roof finish", 4.55, 2.55, 6.75, 9.25, 7.25, 6.76, CONC)
# box frames round the front of the upper floor
boxes("Box frame left", [(-.15, -.6, 3.6, 4.55, 0, 3.8), (-.15, -.6, 3.8, .05, 0, 6.6), (4.35, -.6, 3.8, 4.55, 0, 6.6)], WHITE)
boxes("Box frame right", [(9.25, -.6, 3.42, 10.1, 0, 3.6), (9.25, -.6, 3.6, 9.45, 0, 6.6), (13.75, -.6, 3.6, 13.95, 0, 6.6)], WHITE)
boxes("Timber louvers", [(3.55+i*.12, -.42, 3.8, 3.59+i*.12, -.28, 6.6) for i in range(7)], TEAK)
# lower roofs
cap("Parapet suite wing", sbox(9.4, 6.05, 13.8, 12.6), 3.6, 4.2); cap("Parapet work area", sbox(0, 10.56, 4.4, 12.6), 3.6, 4.2)
# claddings
def holes(axis, pos, lo, hi, zl, zh):
    g = sbox(lo, zl, hi, zh)
    for k, t, x0, y0, x1, y1, s_, h in allitems:
        c0, c1, u0, u1 = (x0, x1, y0, y1) if axis == "x" else (y0, y1, x0, x1)
        if (c1-c0) < .3 and c0-.06 <= pos <= c1+.06: g = g.difference(sbox(u0, s_, u1, h))
    return g
tx = lambda u, v, d: (d, u, v); ty = lambda u, v, d: (u, d, v)
extrude("Laterite front", holes("y", 0, .0, .9, .45, 3.6), -.04, 0, LATERITE, to=ty); extrude("Laterite corner", holes("x", 0, -.04, 1.0, .45, 3.6), -.04, 0, LATERITE, to=tx)
extrude("Laterite stair bay", holes("x", 0, 4.5, 6.9, .45, 6.6), -.04, 0, LATERITE, to=tx)
extrude("Charcoal entrance wall", holes("y", 3, 4.4, 9.4, 3.6, 6.55), 2.985, 3, GREY, to=ty)
extrude("Laterite suite rear", holes("y", 12.6, 9.4, 10.5, .45, 3.6), 12.6, 12.64, LATERITE, to=ty); extrude("Laterite suite court", holes("x", 9.4, 11.5, 12.64, .45, 3.6), 9.36, 9.4, LATERITE, to=tx)
extrude("Laterite east", holes("x", 13.8, 4.3, 7.45, .45, 3.6), 13.8, 13.84, LATERITE, to=tx); extrude("Charcoal east upper", holes("x", 13.8, 4.3, 6.05, 3.6, 6.6), 13.8, 13.815, GREY, to=tx)
# sun shades over side / rear windows
sh = []
for k, t, x0, y0, x1, y1, s_, h in allitems:
    if t[0] not in "WV" : continue
    e = .15; zt = h+.06
    if x0 == 0: sh.append((-.5, y0-e, zt, 0, y1+e, zt+.08))
    elif x1 == 13.8: sh.append((13.8, y0-e, zt, 14.3, y1+e, zt+.08))
    elif y1 in (12.6,): sh.append((x0-e, y1, zt, x1+e, y1+.5, zt+.08))
sh += [(3.05, 12.6, 2.62, 4.25, 13.3, 2.70)]
boxes("Sun shades", sh, WHITE)
# pergola over the sit-out
B("Pergola beam", 4.4, 1.3, 3.0, 9.4, 1.5, 3.15, WHITE); boxes("Pergola rafters", [(4.6+i*.4, 1.15, 3.15, 4.68+i*.4, 3, 3.29) for i in range(12)], TEAKY); B("Pergola glass", 4.45, 1.25, 3.29, 9.35, 3, 3.302, RAIL)
# car porch and balcony over it
boxes("Porch columns", [(10.2, -5, 0, 10.5, -4.7, 3.3), (13.5, -5, 0, 13.8, -4.7, 3.3)], LATERITE); B("Porch slab", 10.1, -5.1, 3.3, 13.9, 0, 3.585, WHITE); B("Porch deck", 10.15, -5.05, 3.585, 13.85, 0, 3.6, DECK)
def rail(pts):
    gl, tp = [], []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, round(math.hypot(x1-x0, y1-y0)/1.2))
        for i in range(n):
            q0, q1 = (i+.015)/n, (i+1-.015)/n; X = sorted((x0+(x1-x0)*q0, x0+(x1-x0)*q1)); Y = sorted((y0+(y1-y0)*q0, y0+(y1-y0)*q1))
            gl.append((X[0]-.006, Y[0]-.006, 3.62, X[1]+.006, Y[1]+.006, 4.6))
        X, Y = sorted((x0, x1)), sorted((y0, y1)); tp += [(X[0]-.025, Y[0]-.025, 4.6, X[1]+.025, Y[1]+.025, 4.64), (X[0]-.03, Y[0]-.03, 3.6, X[1]+.03, Y[1]+.03, 3.68)]
    boxes("Railing glass", gl, RAIL); boxes("Railing metal", tp, ALU)
rail([(10.2, -.02), (10.2, -5), (13.8, -5), (13.8, -.62)]); rail([(4.4, 8.6), (9.4, 8.6)])
# solar
for r_ in range(2):
    for c_ in range(3):
        o = B("Solar panel", 0, 0, 0, 1.1, 2.1, .035, SOLAR); o2 = boxes("Solar frame", [(0, 0, -.01, 1.1, .03, .045), (0, 2.07, -.01, 1.1, 2.1, .045), (0, 0, -.01, .03, 2.1, .045), (1.07, 0, -.01, 1.1, 2.1, .045), (.2, 1.9, -.45, .24, 1.94, 0), (.86, 1.9, -.45, .9, 1.94, 0)], STEEL)
        for q in (o, o2): q.matrix_world = Matrix.Translation((9.95+c_*1.2, 7.5+r_*2.35, 3.72)) @ Matrix.Rotation(math.radians(11), 4, "X")
# dining, seen through the glass
boxes("Dining furniture", [(5.9, 6.6-.9, 1.17, 7.7, 7.5-.9, 1.21), (6, 5.8, .45, 6.08, 5.88, 1.17), (7.52, 5.8, .45, 7.6, 5.88, 1.17), (6, 6.42, .45, 6.08, 6.5, 1.17), (7.52, 6.42, .45, 7.6, 6.5, 1.17)]
      + [b for x in (6.05, 6.6, 7.15) for y, bk in ((5.2, 5.2), (6.7, 7.08)) for b in ((x, y, .86, x+.42, y+.42, .92), (x, bk, .92, x+.42, bk+.04, 1.35), (x, y, .45, x+.04, y+.04, .86), (x+.38, y, .45, x+.42, y+.04, .86), (x, y+.38, .45, x+.04, y+.42, .86), (x+.38, y+.38, .45, x+.42, y+.42, .86))], TEAK)
boxes("Lounge furniture", [(6, 3.35, 3.6, 8, 4.15, 4.0), (6, 3.35, 4, 8, 3.6, 4.4), (.3, 1.4, .45, 1.1, 3.3, .87), (1.25, .35, .45, 3.25, 1.1, .87)], FAB)
def ball(name, x, y, z, r, mat, col=HOUSE):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=24, ring_count=12); o = bpy.context.object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    col.objects.link(o); o.data.materials.append(mat); [setattr(p, "use_smooth", True) for p in o.data.polygons]
for x in (6.3, 6.8, 7.3): ball("Pendant", x, 6.15, 2.2, .1, LAMP); B("Pendant cord", x-.004, 6.146, 2.3, x+.004, 6.154, 3.45, ALU)
lampbox = [(x-.05, 2.90, 2.2, x+.05, 3.0, 2.5) for x in (6.1, 7.7)] + [(10.8, -3, 3.285, 11, -2.8, 3.3), (13, -3, 3.285, 13.2, -2.8, 3.3), (4.42, 9.2, 2.2, 4.5, 9.0+.12, 2.5)]
boxes("Wall lamps", lampbox, LAMP)
B("Water tank stand", 1.2, 5.0, 6.77, 3.0, 6.4, 7.0, WHITE)
bpy.ops.mesh.primitive_cylinder_add(radius=.55, depth=1.1, location=(2.1, 5.7, 7.55), vertices=48); o = bpy.context.object; o.name = "Water tank"
for c in o.users_collection: c.objects.unlink(o)
HOUSE.objects.link(o); o.data.materials.append(M("Tank", (.75, .75, .73), .5).m); [setattr(p, "use_smooth", len(p.vertices) == 4) for p in o.data.polygons]

# ---------------- site ----------------
X0, X1, Y0, Y1 = -3.5, 17.3, -9.5, 16
plot = sbox(X0, Y0, X1, Y1); drive = sbox(9.9, Y0, 14.1, 0); path = unary_union([sbox(6.0, -1.5, 7.8, .4), sbox(7.8, -1.5, 9.9, -.3)])
front = unary_union([drive, sbox(5.2, Y0+.0, 9.9, -4.2).intersection(sbox(9.9, Y0, 9.9, 0))]) if False else drive
rc = sbox(4.4, 8.7, 9.4, 12.6); walk = FG_.buffer(.75, join_style=2).difference(unary_union([FG_, rc, sbox(4.4, -2, 9.4, 3), sbox(8.6, -2, 15, 0)]))
hard = unary_union([FG_, drive, path, walk, sbox(4.4, 1.3, 9.4, 3), sbox(6, .4, 7.8, 1.3), sbox(4.7, 8.7, 9.1, 9.9), sbox(4.6, 10.15, 6.6, 11.25)])
B("Terrain", -90, -90, -.3, 110, 110, -.03, SOIL, SITE); extrude("Garden soil", plot.difference(hard), -.03, 0, SOIL, SITE)
extrude("Driveway pavers", drive, -.03, .03, PAVER, SITE); extrude("Side walk pavers", walk, -.03, .04, PAVER, SITE); extrude("Entrance path", path, -.03, .05, STONE, SITE)
B("Sit-out", 4.4, 1.3, 0, 9.4, 3, .45, GRANITE, SITE); boxes("Entrance steps", [(6, .4+.3*i, 0, 7.8, 1.3, .15*(i+1)-(.001 if i == 2 else 0)) for i in range(3)], GRANITE, SITE)
boxes("Courtyard deck", [(4.7, 8.72+i*.118, .30, 9.1, 8.72+i*.118+.108, .36) for i in range(10)], DECK, SITE); B("Deck base", 4.75, 8.75, 0, 9.05, 9.85, .30, ALU, SITE)
extrude("Pond kerb", sbox(4.6, 10.15, 6.6, 11.25).difference(sbox(4.7, 10.25, 6.5, 11.15)), -.03, .25, GRANITE, SITE); B("Pond water", 4.7, 10.25, -.03, 6.5, 11.15, .17, WATER, SITE)
pads = []; V, F = [], []
for i in range(11):
    x, y, r = random.uniform(4.9, 6.3), random.uniform(10.4, 11), random.uniform(.07, .13); n = len(V); V.append((x, y, .178)); V += [(x+r*math.cos(t*.33+.2), y+r*math.sin(t*.33+.2), .182) for t in range(18)]; F += [(n, n+1+t, n+2+t) for t in range(17)]
mesh("Lily pads", V, F, LEAF, SITE)
# compound wall, gate, road
cw = [(X0-.15, Y0, 0, X0, Y1, 1.5), (X1, Y0, 0, X1+.15, Y1, 1.5), (X0-.15, Y1, 0, X1+.15, Y1+.15, 1.5), (X0-.15, Y0-.15, 0, 5.4, Y0, 1.05), (6.0+.0, Y0-.15, 0, 9.5, Y0, 1.05), (14.5, Y0-.15, 0, X1+.15, Y0, .85)]
cw[3:5] = [(X0-.15, Y0-.15, 0, 9.5, Y0, .85)]
boxes("Compound wall", cw, WHITE, SITE); boxes("Compound coping", [(x0-.04, y0-.04, z1, x1+.04, y1+.04, z1+.06) for x0, y0, z0, x1, y1, z1 in cw], GREY, SITE)
boxes("Gate pillars", [(9.45, Y0-.3, 0, 9.9, Y0+.15, 1.7), (14.1, Y0-.3, 0, 14.55, Y0+.15, 1.7)], LATERITE, SITE); boxes("Pillar caps", [(9.4, Y0-.35, 1.7, 9.95, Y0+.2, 1.76), (14.05, Y0-.35, 1.7, 14.6, Y0+.2, 1.76)], GREY, SITE)
boxes("Sliding gate (open)", [(14.6, Y0+.12, .1, 17.2, Y0+.16, .16), (14.6, Y0+.12, 1.4, 17.2, Y0+.16, 1.46)] + [(14.6+i*.1, Y0+.12, .16, 14.64+i*.1, Y0+.16, 1.4) for i in range(27)], ALU, SITE)
B("Road", -90, -17.5, -.03, 110, -11.2, -.01, ROAD, SITE); boxes("Road lines", [(-90, -11.55, -.01, 110, -11.45, -.006), (-90, -17.25, -.01, 110, -17.15, -.006)], LINE, SITE); B("Verge paving", 9.9, -11.2, -.03, 14.1, Y0, .0, PAVER, SITE)

# ---------------- vegetation ----------------
class Mb:
    def __init__(s): s.v, s.f, s.m = [], [], []
    def tube(s, pts, rs, mi=0, k=8):
        n = len(s.v)
        for i, (p, r) in enumerate(zip(pts, rs)):
            d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); x = d.orthogonal().normalized(); y = d.cross(x)
            s.v += [p+(x*math.cos(t*2*math.pi/k)+y*math.sin(t*2*math.pi/k))*r for t in range(k)]
        for i in range(len(pts)-1):
            for t in range(k): s.f.append((n+i*k+t, n+i*k+(t+1) % k, n+(i+1)*k+(t+1) % k, n+(i+1)*k+t)); s.m.append(mi)
    def leaf(s, p, d, up, l, w, mi=1):
        sd = d.cross(up)
        if sd.length < 1e-3: sd = d.orthogonal()
        sd = sd.normalized(); nn = sd.cross(d).normalized(); n = len(s.v)
        s.v += [p, p+d*l*.45+sd*w*.5+nn*w*.18, p+d*l-nn*l*.12, p+d*l*.45-sd*w*.5+nn*w*.18]; s.f += [(n, n+1, n+2), (n, n+2, n+3)]; s.m += [mi, mi]
    def done(s, name, mats):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in s.v], [], s.f)
        for m_ in mats: me.materials.append(m_)
        me.polygons.foreach_set("material_index", s.m); me.polygons.foreach_set("use_smooth", [m_ == 0 for m_ in s.m]); me.update(); return me
rv = lambda: Vector(np.random.normal(size=3)).normalized(); R = random.uniform
def tree(name, H, mat, leaves=16, ll=.15):
    b = Mb(); tips = []
    def grow(p, d, l, r, lev):
        pts, rs = [p], [r]; n = 5
        for i in range(n): d = (d+rv()*(.10+.07*lev)+Vector((0, 0, .05))).normalized(); p = p+d*l/n; pts.append(p); rs.append(r*(1-.42*(i+1)/n))
        b.tube(pts, rs, 0, 8 if lev < 2 else 5)
        if lev >= 2: tips.extend(pts[2:])
        if lev < 4:
            for c in range(3 if lev else 5):
                o = rv(); o = (o-d*o.dot(d)).normalized(); grow(pts[-1] if c < 2 else pts[-1-c % 3], (d*R(.5, .95)+o*R(.55, .95)).normalized(), l*R(.62, .82), rs[-1]*.72, lev+1)
    grow(Vector((0, 0, 0)), Vector((0, 0, 1)), H*.30, H*.022, 0)
    for t in tips:
        for _ in range(leaves):
            o = rv(); b.leaf(t+o*R(.03, .38), (o+Vector((0, 0, -.25))).normalized(), (Vector((0, 0, 1))+rv()*.6).normalized(), ll*R(.7, 1.25), ll*.48)
    return b.done(name, [BARK, mat])
def palm(name, H, bend, nf=24, fl=3.1, trunk=.15):
    b = Mb(); pts = [Vector((bend*(i/14)**2, 0, H*i/14)) for i in range(15)]; b.tube(pts, [trunk*(1.5 if i == 0 else 1.08-.4*i/14) for i in range(15)], 0, 12); top = pts[-1]
    for i in range(nf):
        az = i*2.39996; el = math.radians(78-105*(i/nf)); d = Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el))); p = top.copy(); ps = [p.copy()]; ds = [d.copy()]
        for s_ in range(26): d = (d+Vector((0, 0, -.052-.0016*s_))).normalized(); p = p+d*fl/26; ps.append(p.copy()); ds.append(d.copy())
        b.tube(ps[::3], [.022*(1-.8*j/9) for j in range(len(ps[::3]))], 1, 4)
        for s_ in range(3, 27):
            for q in range(3):
                pp = ps[s_-1].lerp(ps[s_], q/3); sd = ds[s_].cross(Vector((0, 0, 1))).normalized(); w = math.sin(math.pi*min(1, (s_+2)/29))**.6*fl*.24
                for g in (1, -1): b.leaf(pp, (sd*g+ds[s_]*.55+Vector((0, 0, -.28+R(-.12, .12)))).normalized(), Vector((0, 0, 1)), w*R(.85, 1.1), .045, 1)
    for i in range(7): az = i*.9; b.tube([top+Vector((math.cos(az)*.2, math.sin(az)*.2, -.18+t*.12)) for t in range(3)], [.05, .11, .05], 2, 8)
    return b.done(name, [BARK, PALM, LEAF2])
def shrub(name, r, n, mat, ll, extra=None):
    b = Mb()
    for _ in range(n):
        o = rv(); o.z = abs(o.z); p = Vector((o.x*r, o.y*r, o.z*r*1.05))*R(.55, 1.05); b.leaf(p, (o+rv()*.7).normalized(), Vector((0, 0, 1)), ll*R(.7, 1.2), ll*.45, 2 if extra and random.random() < .35 else 1)
    return b.done(name, [BARK, mat] + ([extra] if extra else []))
def clump(name, n, h, w, mat):
    b = Mb()
    for i in range(n):
        az = R(0, 6.28); p = Vector((math.cos(az)*.06, math.sin(az)*.06, 0)); d = Vector((math.cos(az)*R(.15, .6), math.sin(az)*R(.15, .6), 1)).normalized(); l = h*R(.6, 1.05); pts = [p]
        for s_ in range(6): d = (d+Vector((math.cos(az)*.09, math.sin(az)*.09, -.16))).normalized(); pts.append(pts[-1]+d*l/6)
        sd = Vector((-math.sin(az), math.cos(az), 0)); k = len(b.v)
        for s_, q in enumerate(pts): ww = w*(math.sin(math.pi*min(1, .22+s_*.13))); ww = 0.002 if s_ == 6 else ww; b.v += [q+sd*ww, q-sd*ww]
        for s_ in range(6): b.f.append((k+2*s_, k+2*s_+1, k+2*s_+3, k+2*s_+2)); b.m.append(1)
    return b.done(name, [BARK, mat])
def put(me, x, y, z=0, s=1, rot=None, col=PLANTS, flat=1):
    o = bpy.data.objects.new(me.name, me); o.location = (x, y, z); o.rotation_euler[2] = R(0, 6.28) if rot is None else rot; o.scale = (s, s, s*flat); col.objects.link(o); return o
TREES = [tree("Tree A", 7.5, LEAF, 14, .17), tree("Tree B", 6.5, LEAF2, 14, .16)]; SMALL = tree("Courtyard tree", 3.9, LEAF, 9, .11)
PALMS = [palm("Coconut palm A", 9.5, 1.3), palm("Coconut palm B", 7.8, -.9)]; ARECA = palm("Areca", 2.0, .1, 13, 1.25, .035)
BUSH = shrub("Shrub", .42, 1300, LEAF2, .075); BUSH2 = shrub("Bougainvillea shrub", .5, 1500, LEAF, .07, BLOOM); CL = clump("Heliconia clump", 26, 1.0, .05, LEAF); CL2 = clump("Spider lily", 40, .5, .018, GRASS)
# inside plot
put(SMALL, 8.5, 11.2, 0, .85); put(ARECA, 4.8, 9.95, 0, .7); put(ARECA, 9.0, 12.2, 0, .8)
for x, y, m_, s_ in [(4.75, .3, CL, .9), (5.5, .75, BUSH, .8), (5.1, 1.0, CL2, 1), (8.4, .8, BUSH, .8), (9.0, .35, CL, .9), (8.2, .25, CL2, 1), (4.75, 11.7, CL, .8), (6.95, 10.6, CL2, 1), (7.1, 11.1, CL2, .8), (6.9, 12.2, BUSH, .7), (7.6, 12.3, CL, .8), (9.0, 10.3, CL, .8), (8.95, 11.0, BUSH, .7)]: put(m_, x, y, 0, s_)
put(ARECA, 5.4, .35, 0, .8)
for i in range(11): put(BUSH if i % 3 else BUSH2, -2.9+i*1.15, Y0+.55+R(-.05, .05), 0, R(.85, 1.1))
for y in np.arange(-7.5, 15.5, 1.5): put(random.choice([BUSH, CL, BUSH2]), X0+.5, y, 0, R(.7, 1.0)); put(random.choice([BUSH, CL, BUSH]), X1-.5, y, 0, R(.7, 1.0))
for x in np.arange(-2.5, 17, 1.4): put(random.choice([BUSH, CL, CL2]), x, Y1-.5, 0, R(.7, 1.05))
for i in range(5): put(CL2, .4+i*.75, -.95, 0, .8)
for x, y, m_, s_ in [(-1.6, -7.2, BUSH2, 1.3), (-.6, -7.7, CL, 1.1), (-2.2, -6.2, CL, 1.2), (15.6, -7.6, BUSH2, 1.2), (16.2, -6.6, CL, 1.1)]: put(m_, x, y, 0, s_)
for x, y in ((10.6, -4.6), (13.4, -4.6)): B("Planter", x-.2, y-.2, 3.6, x+.2, y+.2, 4.0, GREY); put(CL, x, y, 3.98, .8)
for x in (4.8, 9.0): B("Planter", x-.2, 8.05, 3.6, x+.2, 8.45, 4.0, GREY); put(CL, x, 8.25, 3.98, .75)
for x in (4.75, 9.05): B("Planter", x-.2, 1.5, .45, x+.2, 1.9, .9, GREY); put(ARECA if x < 5 else CL, x, 1.7, .88, .55 if x < 5 else .8)
# neighbourhood: kept clear of the camera lanes
BG = []
S_, N_ = (215, 42), (52, 44)
VIEWS = {  # name: eye, target, lens, sun(az, el), level camera, dusk
 "01_front": ((7.2, -23.5, 3.3), (7.0, 0, 3.4), 29, S_, True, False),
 "02_front_left_corner": ((-8.5, -15.5, 3.4), (6.2, 1.5, 3.1), 28, S_, True, False),
 "03_front_right_corner": ((22.5, -16, 3.6), (7.6, 1.5, 3.1), 28, (150, 40), True, False),
 "04_left_side": ((-14.5, 5.2, 5.2), (0, 6.0, 3.0), 26, (262, 40), True, False),
 "05_right_side": ((29, 5.4, 5.6), (13.8, 5.2, 2.7), 26, (98, 42), True, False),
 "06_rear": ((6.9, 30.0, 6.2), (6.9, 9, 2.9), 28, N_, True, False),
 "07_rear_left_corner": ((-9.5, 25.5, 7.5), (5.5, 8.0, 2.8), 28, (320, 44), False, False),
 "08_rear_right_corner": ((24.5, 25.5, 7.5), (8.5, 8.0, 2.8), 28, N_, False, False),
 "09_aerial": ((-9.5, -19, 19.5), (7.2, 3.2, 1.0), 28, S_, False, False),
 "10_entrance": ((5.4, -6.6, 1.75), (7.2, 3, 2.5), 22, S_, True, False),
 "11_rear_courtyard": ((5.0, 15.6, 2.7), (7.0, 8.6, 2.6), 21, (20, 52), True, False),
 "12_front_evening": ((2.5, -19.0, 2.4), (7.3, 0, 3.3), 26, (250, 0), True, True)}
def blocks(x, y):
    p = Vector((x, y)); out = False
    for e, t, *_ in VIEWS.values():
        e, t = Vector(e[:2]), Vector(t[:2]); d = (t-e); L = d.length; d /= L; u = (p-e).dot(d); lat = abs((p-e).dot(Vector((-d.y, d.x))))
        out |= -3 < u < L and lat < 4.5+max(0, u)*.62
    return out
def far(m_, x, y, s_, z=0):
    if not blocks(x, y): BG.append(put(m_, x, y, z, s_))
for i in range(120):
    x, y = R(-60, 75), R(-60, 75)
    if -22 < x < 36 and -34 < y < 34: continue
    far(random.choice(TREES+PALMS), x, y, R(.9, 1.45))
for x, y, k, s_ in [(-7, 24, 0, 1.1), (-1, 27, 3, 1.2), (4, 25, 1, 1.15), (9, 28, 2, 1.25), (15, 25, 0, 1.15), (21, 26, 3, 1.2), (26, 20, 1, 1.1), (-13, 20, 2, 1.2), (-19, 26, 1, 1.2), (31, 28, 2, 1.2), (12, 33, 1, 1.3), (-17, 10, 0, 1), (-20, 3, 3, 1.15), (-19, -4, 1, 1), (32, 10, 1, 1.1), (34, 2, 2, 1.2), (33, -5, 0, 1.0), (-8, 32, 0, 1.3), (22, 34, 0, 1.3), (-12, -24, 1, 1), (28, -25, 0, 1), (2, -30, 0, 1.1), (16, -31, 3, 1.1)]: far((TREES+PALMS)[k], x, y, s_)
for i in range(130):
    x, y = R(-45, 60), R(-45, 60)
    if (-15 < x < 30 and -27 < y < 24) or -19 < y < -10: continue
    far(random.choice([BUSH, BUSH, CL]), x, y, R(1.6, 3.4))
# lawn: instanced 1 m patches
def patch(name, n, h, w=1):
    b = Mb(); P_ = np.random.uniform(-.5*w, .5*w, (n, 2))
    for x, y in P_:
        az, l = R(0, 6.28), h*R(.55, 1.2); d = Vector((math.cos(az), math.sin(az), 0)); sd = Vector((-d.y, d.x, 0))*.0035; p = Vector((x, y, 0)); k = len(b.v)
        b.v += [p-sd, p+sd, p+d*l*.22+sd*.8+Vector((0, 0, l*.6)), p+d*l*.22-sd*.8+Vector((0, 0, l*.6)), p+d*l*.6+Vector((0, 0, l*.95))]; b.f += [(k, k+1, k+2, k+3), (k+3, k+2, k+4)]; b.m += [0, 0]
    return b.done(name, [GRASS])
GP = [patch("Lawn patch %d" % i, 5200, .055) for i in range(2)]; GS = patch("Lawn patch small", 330, .055, .25)
lawn = plot.difference(hard).buffer(-.03); RG = patch("Verge patch", 2600, .10)
for i in np.arange(X0+.5, X1+.5, 1):
    for j in np.arange(Y0+.5, Y1+.5, 1):
        c = sbox(i-.5, j-.5, i+.5, j+.5)
        if lawn.contains(c): put(random.choice(GP), i, j, 0, 1, random.randrange(4)*math.pi/2)
        elif lawn.intersects(c):
            for u in np.arange(i-.375, i+.5, .25):
                for w in np.arange(j-.375, j+.5, .25):
                    if lawn.contains(sbox(u-.115, w-.115, u+.115, w+.115)): put(GS, u, w, 0, 1, random.randrange(4)*math.pi/2)
for i in np.arange(-16, 32, 1.):
    for j in list(np.arange(-10.6, -9.6, 1.)) + list(np.arange(-22, -17.9, 1.)):
        if not (9 < i < 15 and j > -12): put(RG, i, j, -.03, 1.05, random.randrange(4)*math.pi/2)
for i in np.arange(-15, 31, 1.):
    for j in np.arange(-9, 27, 1.):
        if not (X0 < i < X1+.4 and j < Y1+.6): put(RG, i, j, -.03, 1.05, random.randrange(4)*math.pi/2)

# ---------------- light and cameras ----------------
w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
sky = nt.nodes.new("ShaderNodeTexSky"); sky.sky_type = "NISHITA"; sky.sun_disc = False; sky.air_density = 1.1; sky.dust_density = .8; sky.ozone_density = 1.5
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
def nm(op, x, y):
    z = nt.nodes.new("ShaderNodeMath"); z.operation = op
    for i, q in enumerate((x, y)):
        if isinstance(q, (int, float)): z.inputs[i].default_value = q
        else: nt.links.new(q, z.inputs[i])
    return z.outputs[0]
zz = nm("ADD", nm("MAXIMUM", sep.outputs[2], 0), .16); cb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(nm("DIVIDE", sep.outputs[0], zz), cb.inputs[0]); nt.links.new(nm("DIVIDE", sep.outputs[1], zz), cb.inputs[1])
no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .75; no.inputs["Detail"].default_value = 9; no.inputs["Roughness"].default_value = .58; no.inputs["Distortion"].default_value = .25; nt.links.new(cb.outputs[0], no.inputs["Vector"])
rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = .50; rp.color_ramp.elements[1].position = .74; nt.links.new(no.outputs["Fac"], rp.inputs[0])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(nm("MULTIPLY", rp.outputs[0], .8), mx.inputs[0]); nt.links.new(sky.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (6.5, 6.6, 6.9, 1); nt.links.new(mx.outputs[2], bg.inputs[0])
sun = bpy.data.lights.new("Sun", "SUN"); so = bpy.data.objects.new("Sun", sun); sc.collection.objects.link(so); sun.angle = math.radians(.6)
def light(az, el, dusk=False):
    d = Vector((math.sin(math.radians(az))*math.cos(math.radians(el)), math.cos(math.radians(az))*math.cos(math.radians(el)), math.sin(math.radians(el))))
    so.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); sky.sun_rotation = math.radians(az); sky.sun_elevation = math.radians(el)
    if dusk: sun.energy = 0; bg.inputs[1].default_value = .6; mx.inputs[7].default_value = (.42, .33, .36, 1); sky.sun_elevation = math.radians(.3)
    else: sun.energy = 4.2; sun.color = (1, .91, .79); bg.inputs[1].default_value = .13; mx.inputs[7].default_value = (6.5, 6.6, 6.9, 1)
    for o in EVE: o.hide_render = not dusk
    LAMP.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 28 if dusk else 3
EVE = []
def area(x, y, z, sx, sy, p):
    l = bpy.data.lights.new("Evening", "AREA"); l.shape = "RECTANGLE"; l.size = sx; l.size_y = sy; l.energy = p; l.color = (1, .70, .42); o = bpy.data.objects.new("Evening light", l); o.location = (x, y, z); sc.collection.objects.link(o); EVE.append(o)
for x, y, z, p in [(2.2, 2.3, 3.4, 70), (6.9, 5.5, 3.4, 90), (2.2, 8.5, 3.4, 70), (11.6, 2, 3.4, 45), (11.6, 10, 3.4, 60), (2.2, 1.6, 6.55, 55), (6.9, 5, 6.55, 80), (11.6, 2, 6.55, 60), (2.2, 8.6, 6.55, 35), (2.2, 5.7, 6.55, 40)]: area(x, y, z, 1.2, 1.2, p)
area(12, -2.5, 3.27, 2, 3, 40); area(6.9, 2.2, 2.98, 3.5, .15, 28)
cam = bpy.data.cameras.new("Cam"); co = bpy.data.objects.new("Camera", cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_end = 500
r_ = sc.render; r_.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
c.max_bounces = 8; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
r_.resolution_x, r_.resolution_y, r_.resolution_percentage = 1600, 900, a.scale; r_.use_persistent_data = True; r_.image_settings.file_format = "JPEG"; r_.image_settings.quality = 93
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
def setview(n):
    e, t, lens, s_, level, dusk = VIEWS[n]; e, t = Vector(e), Vector(t); co.location = e; cam.lens = lens; d = t-e; cam.shift_y = 0
    if level: h = math.hypot(d.x, d.y); cam.shift_y = (d.z/h)*lens/cam.sensor_width; d.z = 0
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); light(*s_, dusk); sc.view_settings.exposure = .9 if dusk else .55
if a.save: setview("02_front_left_corner"); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True)
if a.views != "none":
    for n in VIEWS:
        if a.views and not any(n.startswith(q) for q in a.views.split(",")): continue
        setview(n); r_.filepath = os.path.join(os.path.abspath(a.out), n+".jpg"); bpy.ops.render.render(write_still=True); print("DONE", n, flush=True)
if a.glb:  # portable model: house + site with flat colours (procedural textures do not survive GLB)
    for m_ in bpy.data.materials:
        if m_.name in FLAT and m_.name not in ("Window glass", "Railing glass"):
            col, ro, me = FLAT[m_.name]; nt_ = m_.node_tree; p = nt_.nodes.get("Principled BSDF")
            for l in list(nt_.links): nt_.links.remove(l)
            nt_.links.new(p.outputs[0], nt_.nodes["Material Output"].inputs[0]); p.inputs["Base Color"].default_value = col; p.inputs["Emission Strength"].default_value = 0
        elif m_.name in FLAT:
            nt_ = m_.node_tree; nt_.nodes.clear(); p = nt_.nodes.new("ShaderNodeBsdfPrincipled"); o_ = nt_.nodes.new("ShaderNodeOutputMaterial"); nt_.links.new(p.outputs[0], o_.inputs[0]); p.inputs["Base Color"].default_value = (.35, .45, .47, 1); p.inputs["Alpha"].default_value = .35; p.inputs["Roughness"].default_value = .05
    for o in bpy.data.objects: o.select_set(False)
    for o in list(HOUSE.objects)+[x for x in SITE.objects if x.name not in ("Terrain", "Road", "Road lines")]: o.select_set(True)
    for o in PLANTS.objects:
        if o not in BG and "patch" not in o.name and not o.name.startswith(("Tree", "Coconut")) and X0 < o.location.x < X1: o.select_set(o.name.startswith(("Courtyard", "Areca", "Heli")))
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(a.glb), export_format="GLB", use_selection=True, export_apply=True)
