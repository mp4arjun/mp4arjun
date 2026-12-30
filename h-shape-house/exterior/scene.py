"""Full-finish exterior of the H-shaped house. Geometry comes from ../build_plan.py (geometry.json).
usage: python scene.py OUTDIR [--views a,b] [--scale 100] [--samples 96] [--save file.blend] [--glb file.glb]"""
import bpy, json, math, random, sys, os, argparse
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from shapely.geometry import box as sbox, Polygon
from shapely.geometry import Point as ShPoint
from shapely.ops import unary_union
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--views", default="")
ap.add_argument("--size", default="1600x900"); ap.add_argument("--crop", help="x0,x1,y0,y1 as fractions, y up"); ap.add_argument("--scale", type=int, default=100); ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--dump", required=True, help="geometry written by ../sketchup/build_skp.py"); ap.add_argument("--skp", default="", help="render these scenes of the SketchUp file instead"); ap.add_argument("--save"); ap.add_argument("--glb"); a = ap.parse_args()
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
    k.bump(k.mix(.35, k.noise(p, 130, 5, .75), k.noise(p, 14, 4)), .22, .004); return k.base(k.ramp(streak, [(.3, d), (.62, col)]))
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
    x = k.n("ShaderNodeMixShader")
    ge = k.n("ShaderNodeNewGeometry"); ml = k.n("ShaderNodeMath"); ml.operation = "MULTIPLY_ADD"; ml.inputs[1].default_value = -1; ml.inputs[2].default_value = 1; k.l(ge.outputs["Backfacing"], ml.inputs[0])  # panes are thin boxes: reflect on the outer face only
    m2 = k.n("ShaderNodeMath"); m2.operation = "MULTIPLY"; k.l(fr.outputs[0], m2.inputs[0]); k.l(ml.outputs[0], m2.inputs[1])
    k.l(m2.outputs[0], x.inputs[0]); k.l(t.outputs[0], x.inputs[1]); k.l(g.outputs[0], x.inputs[2]); k.l(x.outputs[0], k.nt.nodes["Material Output"].inputs[0]); return k.m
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
SOIL = f_noise("Soil and turf", (.075, .13, .03), (.17, .25, .06), 3, .95, .6, .03); ROAD = f_noise("Asphalt", (.045, .045, .047), (.085, .083, .08), 30, .88, .5, .006)
CONC = f_noise("Roof screed", (.40, .385, .36), (.55, .53, .50), 4, .85, .2, .004)
def f_slab():  # rough-cut square stone, slightly damp in the hollows
    k = M("Textured square stone", (.40, .37, .33), .7); p = k.pos(); g = k.n("ShaderNodeNewGeometry"); n = k.noise(p, 7, 10, .72); v = k.noise(p, 55, 6, .8); q = k.noise(p, 210, 3, .7)
    c = k.mix(.5, k.ramp(n, [(.38, (.15, .14, .125)), (.5, (.38, .355, .315)), (.62, (.60, .56, .50))]), k.ramp(g.outputs["Random Per Island"], [(0, (.27, .255, .23)), (1, (.55, .51, .46))]))
    c = k.mix(k.ramp(v, [(.38, (.75, .75, .75)), (.47, (0, 0, 0))]), c, (.10, .092, .082)); k.l(k.ramp(n, [(.42, (.34, .34, .34)), (.56, (.80, .80, .80))]), k.b.inputs["Roughness"])
    k.bump(k.mix(.12, k.mix(.35, k.ramp(n, [(.36, (0, 0, 0)), (.64, (1, 1, 1))]), v), q), 1, .06); return k.base(c)
SLAB = f_slab(); PEBBLE = f_noise("Pebbles", (.25, .23, .2), (.75, .72, .66), 26, .7, 1, .03)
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
LEAF = leaf("Leaves", (.030, .075, .012), (.10, .18, .030)); LEAF2 = leaf("Leaves dark", (.018, .055, .014), (.055, .125, .028)); PALM = leaf("Palm leaflets", (.045, .095, .014), (.15, .20, .035)); GRASS = leaf("Grass blades", (.12, .24, .035), (.27, .42, .075))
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
extrude("Plinth", FG_, 0, .42, GREY); extrude("Ground floor tiles", FG_, .42, .44, FLOOR); STH = sbox(.2, 4.7, 3.15, 6.7)
extrude("First floor slab", FG_.difference(STH), 3.45, 3.58, WHITE); extrude("First floor tiles", FF_.difference(STH), 3.58, 3.592, FLOOR)
extrude("Open roof finish", FG_.difference(FF_), 3.585, 3.6, CONC); extrude("Roof slab", FF_, 6.6, 6.75, WHITE)
allitems = []
for k in "GF":
    z0, z1 = Z[k]; W = unary_union([sbox(*[c/1000 for c in w]) for w in geo[k]["walls"]]); its = [(t, *[c/1000 for c in b]) for t, *b in [i[:5] for i in geo[k]["items"]]]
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
            wd += [q(u0, s_, u0+e, h, .12), q(u1-e, s_, u1, h, .12), q(u0+e, h-e, u1-e, h, .12), q(u0+e, s_, u1-e, h-e, .045)]
            if t == "D1":
                n = 9; w = (u1-u0-2*e)/n
                wd += [q(u0+e+i*w+.012, s_+.03, u0+e+(i+1)*w-.012, h-e-.03, .085) for i in range(n)]
                B("Door pull", u1-.27, y0+.01, s_+.6, u1-.235, y0+.05, s_+1.8, STEEL)
            continue
        n = NP[t]; fr += [q(u0, s_, u0+e, h, .1), q(u1-e, s_, u1, h, .1), q(u0+e, s_, u1-e, s_+e, .1), q(u0+e, h-e, u1-e, h, .1)]
        for i in range(1, n): m_ = u0+(u1-u0)*i/n; fr.append(q(m_-.03, s_+e, m_+.03, h-e, .08))
        gl.append(q(u0+e, s_+e, u1-e, h-e, .008)); 
        if t == "V": fr += [q(u0+e, s_+.1+i*.09, u1-e, s_+.115+i*.09, .09) for i in range(5)]
        elif False:  # curtains now come from the interior model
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
    boxes("Frames "+k, fr, ALU); boxes("Glass "+k, gl, GLASS); boxes("Doors "+k, wd, TEAK)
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
cap("Parapet suite wing", sbox(9.4, 6.05, 13.8, 12.6).difference(sbox(9.4, 6.05, 9.6, 6.925)), 3.6, 4.2); cap("Parapet work area", sbox(0, 10.56, 4.4, 12.6), 3.6, 4.2)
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
def ball(name, x, y, z, r, mat, col=HOUSE):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=24, ring_count=12); o = bpy.context.object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    col.objects.link(o); o.data.materials.append(mat); [setattr(p, "use_smooth", True) for p in o.data.polygons]
lampbox = [(10.8, -3, 3.285, 11, -2.8, 3.3), (13, -3, 3.285, 13.2, -2.8, 3.3)]
# square up/down wall sconces: x, y, z, outward normal
SCONCES = [(.45, -.04, 2.35, 0, -1), (3.9, 0, 2.35, 0, -1), (6.1, 2.985, 2.3, 0, -1), (7.7, 2.985, 2.3, 0, -1), (9.8, 0, 2.3, 0, -1), (11.3, 0, 2.2, 0, -1), (12.8, 0, 2.2, 0, -1),
 (10.35, -5, 2.1, 0, -1), (13.65, -5, 2.1, 0, -1), (.5, 0, 5.3, 0, -1), (10.4, 0, 5.4, 0, -1), (5.1, 2.985, 5.3, 0, -1), (8.7, 2.985, 5.3, 0, -1),
 (9.675, -9.8, 1.2, 0, -1), (14.325, -9.8, 1.2, 0, -1), (-1.8, -9.65, .45, 0, -1), (1.4, -9.65, .45, 0, -1), (4.6, -9.65, .45, 0, -1), (7.6, -9.65, .45, 0, -1),
 (-.04, .5, 2.35, -1, 0), (0, 4.0, 2.35, -1, 0), (-.04, 4.85, 2.35, -1, 0), (-.04, 6.55, 2.35, -1, 0), (-.04, 4.85, 5.3, -1, 0), (-.04, 6.55, 5.3, -1, 0), (0, 7.5, 2.35, -1, 0), (0, 10.5, 2.35, -1, 0), (0, 2.2, 5.3, -1, 0), (0, 7.6, 5.3, -1, 0),
 (13.8, .7, 2.35, 1, 0), (13.8, 3.3, 2.35, 1, 0), (13.84, 4.55, 2.35, 1, 0), (13.84, 7.2, 2.35, 1, 0), (13.8, 9.0, 2.35, 1, 0), (13.8, 12.1, 2.35, 1, 0), (13.8, .7, 5.3, 1, 0), (13.8, 3.3, 5.3, 1, 0),
 (9.95, 12.64, 2.35, 0, 1), (13.1, 12.6, 2.35, 0, 1), (1.3, 12.6, 2.35, 0, 1), (4.7, 8.7, 2.3, 0, 1), (9.1, 8.7, 2.3, 0, 1), (4.7, 6.925, 5.5, 0, 1), (9.1, 6.925, 5.5, 0, 1), (2.2, 10.56, 5.4, 0, 1), (11.7, 6.05, 5.4, 0, 1)]+[(17.3, y_, 1.0, -1, 0) for y_ in (-7.2, -4.4, -1.6, 1.2, 4.0)]
bod, tip = [], []
for x, y, z, nx, ny in SCONCES:
    cx, cy = x+nx*.075, y+ny*.075; bod.append((cx-.06, cy-.06, z-.08, cx+.06, cy+.06, z+.08))
    if nx: bod.append((min(x, cx), y-.05, z-.05, max(x, cx), y+.05, z+.05))
    else: bod.append((x-.05, min(y, cy), z-.05, x+.05, max(y, cy), z+.05))
    tip += [(cx-.045, cy-.045, z+.0805, cx+.045, cy+.045, z+.083), (cx-.045, cy-.045, z-.083, cx+.045, cy+.045, z-.0805)]
    for up in (1, -1):
        l = bpy.data.lights.new("Sconce 3000K", "SPOT"); l.energy = 52 if z > 1 else 30 if x == 17.3 else 14; l.color = (1, .56, .22); l.spot_size = math.radians(82); l.spot_blend = .45; l.shadow_soft_size = .03
        q = bpy.data.objects.new("Sconce light", l); q.location = (cx+nx*.02, cy+ny*.02, z+up*.1); q.rotation_euler = (math.pi if up > 0 else 0, 0, 0); sc.collection.objects.link(q)
boxes("Square wall sconces", bod, ALU)
boxes("Wall lamps", lampbox + tip, LAMP)
B("Water tank stand", 1.2, 5.0, 6.77, 3.0, 6.4, 7.0, WHITE)
bpy.ops.mesh.primitive_cylinder_add(radius=.55, depth=1.1, location=(2.1, 5.7, 7.55), vertices=48); o = bpy.context.object; o.name = "Water tank"
for c in o.users_collection: c.objects.unlink(o)
HOUSE.objects.link(o); o.data.materials.append(M("Tank", (.75, .75, .73), .5).m); [setattr(p, "use_smooth", len(p.vertices) == 4) for p in o.data.polygons]

# ---------------- interior, steelwork and outdoor furniture: same faces as the SketchUp file ----------------
import pickle
DP = pickle.load(open(a.dump, "rb")); SKD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sketchup"); IM = {}
ROUGH = {"Floor marble": .12, "Marble white": .15, "Granite": .3, "Tile grey": .3, "Tile bath": .18, "Tile green": .18, "Tile blue": .18, "Tile subway": .15, "Athangudi": .25, "Floor wood": .35, "Teak": .42, "Oak": .45, "Walnut": .4, "Leather tan": .42, "Corten steel": .8, "Concrete": .8,
         "Black gloss": .06, "Black steel": .42, "Laminate cream": .3, "Laminate green": .3, "Ceramic white": .12, "Ceramic green": .18, "Mirror": .01, "Chrome": .08, "Steel": .28, "Brass": .28, "Water": .03,
         "Oak veneer": .42, "Teak honey": .38, "Floor greige": .1, "Oxide red": .36, "Laminate teal": .32, "Laminate ivory": .32, "Tile block print": .2, "Gold lotus wide": .45, "Gold lotus tall": .45}
METAL = {"Mirror": 1, "Chrome": 1, "Steel": 1, "Brass": 1, "Black steel": .5}
def lin(c): return tuple((x/255/12.92 if x/255 <= .04045 else ((x/255+.055)/1.055)**2.4) for x in c)
def skmat(n):
    if n in IM: return IM[n]
    if n == "Wall exterior": m_ = WHITE
    elif n == "Glass": m_ = GLASS
    elif n == "Water": m_ = WATER
    elif n in ("LED warm", "Lamp glow"): m_ = emit("SK "+n, (1, .74, .44), 5 if n == "LED warm" else 3); m_.cycles.emission_sampling = "NONE"
    elif n == "Screen": m_ = emit("SK Screen", (.34, .48, .72), 1.0)
    elif n in ("Leaf", "Leaf light"): m_ = LEAF
    elif n in DP["tex"]:
        k = M("SK "+n, (.5, .5, .5), ROUGH.get(n, .85)); t = k.n("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(SKD, DP["tex"][n]), check_existing=True); k.l(t.outputs[0], k.b.inputs["Base Color"])
        if n.startswith(("Fabric", "Rug", "Carpet")): k.b.inputs["Sheen Weight"].default_value = .4
        if n.startswith(("Fabric", "Rug", "Carpet", "Corten", "Concrete", "Leather")): k.bump(k.noise(k.pos(), 220 if n[0] in "FRC" else 60, 3), .25, .002)
        m_ = k.m
    else:
        k = M("SK "+n, lin(DP["rgb"][n][0]), ROUGH.get(n, .7), METAL.get(n, 0)); m_ = k.m
    IM[n] = m_; return m_
SKIP = ("Doors", "Windows"); DROP = {"FF Slab", "Roof + parapets", "Exterior finishes", "Site", "Trees + plants", "Room names", "Courtyards"}; MESH = {}
def skmesh(nm_):
    if nm_ in MESH: return MESH[nm_]
    import bmesh
    V, F, UV, MI, SM, mats = [], [], [], [], [], []
    for mat, soft, rings, uv in DP["defs"][nm_]:
        if mat not in mats: mats.append(mat)
        flat = [q for r_ in rings for q in r_]; fu = [q for r_ in uv for q in r_]; n = len(V); V += flat
        if len(rings) == 1 and len(flat) <= 4: fs = [tuple(range(len(flat)))]
        elif len(rings) == 1 and len(flat) > 12 and nm_[:5] != "Walls": fs = [tuple(range(len(flat)))]
        else:
            fs = [tuple(t) for t in tessellate_polygon([[Vector(q) for q in r_] for r_ in rings])]; e = [Vector(q) for q in rings[0]]; nn = sum((((e[i]-e[0]).cross(e[(i+1) % len(e)]-e[0])) for i in range(len(e))), Vector())
            fs = [t if (Vector(flat[t[1]])-Vector(flat[t[0]])).cross(Vector(flat[t[2]])-Vector(flat[t[0]])).dot(nn) > 0 else t[::-1] for t in fs]
        for t in fs: F.append(tuple(n+i for i in t)); UV += [fu[i] for i in t]; MI.append(mats.index(mat)); SM.append(soft)
    me = bpy.data.meshes.new(nm_); me.from_pydata(V, [], F); [me.materials.append(skmat(m_)) for m_ in mats]
    ul = me.uv_layers.new(name="UV"); ul.data.foreach_set("uv", [c for q in UV for c in q]); me.polygons.foreach_set("material_index", MI); me.polygons.foreach_set("use_smooth", SM)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
    if any(SM) and not all(SM): me.set_sharp_from_angle(angle=math.radians(50))
    MESH[nm_] = me; return me
for nm_, full, x, y, z, rot, tag in DP["inst"]:
    if tag in DROP or tag[3:] in SKIP: continue
    o = bpy.data.objects.new(full, skmesh(nm_)); o.location = (x, y, z); o.rotation_euler[2] = math.radians(rot); HOUSE.objects.link(o)

# ---------------- site ----------------
X0, X1, Y0, Y1 = -3.5, 17.3, -9.5, 16
plot = sbox(X0, Y0, X1, Y1); drive = sbox(9.9, Y0, 14.1, 0); path = unary_union([sbox(6.0, -1.5, 7.8, .4), sbox(7.8, -1.5, 9.9, -.3)])
front = unary_union([drive, sbox(5.2, Y0+.0, 9.9, -4.2).intersection(sbox(9.9, Y0, 9.9, 0))]) if False else drive
rc = sbox(4.4, 8.7, 9.4, 12.6); walk = FG_.buffer(.75, join_style=2).difference(unary_union([FG_, rc, sbox(4.4, -2, 9.4, 3), sbox(8.6, -2, 15, 0)]))
hard = unary_union([FG_, drive, path, walk, sbox(4.4, 1.3, 9.4, 3), sbox(6, .4, 7.8, 1.3), sbox(4.7, 8.7, 9.1, 9.9), sbox(4.6, 10.15, 6.6, 11.25)])
B("Terrain", -90, -90, -.3, 110, 110, -.03, SOIL, SITE); extrude("Garden soil", plot.difference(hard), -.03, 0, SOIL, SITE)
extrude("Side walk pavers", walk, -.03, .04, PAVER, SITE); B("Paver bed", 9.9, -11.2, -.029, 14.1, 0, 0, SOIL, SITE); extrude("Path bed", path, -.03, 0, SOIL, SITE)
PADS, CELLS = [], []
def grid(x0, y0, x1, y1, nx, ny, g=.13):
    dx, dy = (x1-x0)/nx, (y1-y0)/ny; CELLS.append((x0, y0, x1, y1))
    for i in range(nx):
        for j in range(ny): PADS.append((x0+i*dx+g/2, y0+j*dy+g/2, -.03, x0+(i+1)*dx-g/2, y0+(j+1)*dy-g/2, .05+random.uniform(-.003, .003)))
grid(9.9, -11.2, 14.1, 0, 4, 11); grid(6, -1.5, 7.8, .4, 2, 2); grid(7.8, -1.5, 9.9, -.3, 2, 1)
po = boxes("Square stone pavers", PADS, SLAB, SITE); bv = po.modifiers.new("Bevel", "BEVEL"); bv.width = .012; bv.segments = 2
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
B("Road", -90, -17.5, -.03, 110, -11.2, -.01, ROAD, SITE); boxes("Road lines", [(-90, -11.55, -.01, 110, -11.45, -.006), (-90, -17.25, -.01, 110, -17.15, -.006)], LINE, SITE)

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
def banana(name, H, n=11):
    b = Mb()
    for st, (ox, oy, hs) in enumerate(((0, 0, 1), (.42, .2, .72), (-.25, .4, .5))):
        o0 = Vector((ox, oy, 0)); h = H*hs; b.tube([o0+Vector((.03*i*hs, 0, h*.55*i/6)) for i in range(7)], [.13*hs*(1-.09*i) for i in range(7)], 0, 10); top = o0+Vector((.18*hs, 0, h*.55))
        for i in range(n if st == 0 else 7):
            az = i*2.4+st; el = math.radians(82-62*i/n); d = Vector((math.cos(az)*math.cos(el), math.sin(az)*math.cos(el), math.sin(el))); L = h*.62*R(.85, 1.1); p = top.copy(); S_ = 22; ps, ds = [p.copy()], [d.copy()]
            for q in range(S_): d = (d+Vector((0, 0, -.028-.0035*q))).normalized(); p = p+d*L/S_; ps.append(p.copy()); ds.append(d.copy())
            b.tube(ps[::3], [.026*hs*(1-.8*j/7) for j in range(len(ps[::3]))], 2, 5)
            for g in (1, -1):
                tear = 0
                for q in range(4, S_):
                    w = .30*hs*H/3.6*math.sin(math.pi*min(1, (q-3)/(S_-2.5)))**.45
                    if random.random() < .22: tear = R(-.35, .05)
                    sd = ds[q].cross(Vector((0, 0, 1))).normalized()*g; ou = (sd+Vector((0, 0, .25+tear))).normalized(); k = len(b.v); w2 = .30*hs*H/3.6*math.sin(math.pi*min(1, (q-2)/(S_-2.5)))**.45 if q < S_-1 else .01
                    b.v += [ps[q], ps[q+1]+ds[q]*.004, ps[q+1]+ou*w2*.55+ds[q]*.03, ps[q+1]+ou*w2+ds[q]*.06-Vector((0, 0, w2*.18)), ps[q]+ou*w+ds[q]*.05-Vector((0, 0, w*.18)), ps[q]+ou*w*.55+ds[q]*.03]; b.f += [(k, k+1, k+2, k+5), (k+5, k+2, k+3, k+4)]; b.m += [1, 1]
    return b.done(name, [STEM, BANANA, STEM])
STEM = f_noise("Banana stem", (.10, .12, .03), (.26, .27, .09), 9, .7, .4, .01); BANANA = leaf("Banana leaf", (.055, .13, .014), (.15, .26, .04))
BAN = [banana("Banana A", 3.9), banana("Banana B", 3.2, 9)]
TREES = [tree("Tree A", 7.5, LEAF, 14, .17), tree("Tree B", 6.5, LEAF2, 14, .16)]; SMALL = tree("Courtyard tree", 3.9, LEAF, 9, .11)
PALMS = [palm("Coconut palm A", 9.5, 1.3), palm("Coconut palm B", 7.8, -.9)]; ARECA = palm("Areca", 2.0, .1, 13, 1.25, .035)
BUSH = shrub("Shrub", .42, 1300, LEAF2, .075); BUSH2 = shrub("Bougainvillea shrub", .5, 1500, LEAF, .07, BLOOM); CL = clump("Heliconia clump", 26, 1.0, .05, LEAF); CL2 = clump("Spider lily", 40, .5, .018, GRASS)
# inside plot
put(SMALL, 7.95, 11.2, 0, .72)
for x, y, m_, s_ in [(4.75, .3, CL, .9), (5.5, .75, BUSH, .8), (5.1, 1.0, CL2, 1), (8.4, .8, BUSH, .8), (9.0, .35, CL, .9), (8.2, .25, CL2, 1), (6.95, 10.6, CL2, 1), (7.1, 11.1, CL2, .8), (6.9, 12.2, BUSH, .7), (7.6, 12.3, CL, .8), (8.8, 10.6, CL2, .9)]: put(m_, x, y, 0, s_)
put(ARECA, 5.4, .35, 0, .8)
for i in range(11): put(BUSH if i % 3 else BUSH2, -2.9+i*1.15, Y0+.55+R(-.05, .05), 0, R(.85, 1.1))
for y in np.arange(-7.5, 15.5, 1.5): put(random.choice([BUSH, CL, BUSH2]), X0+.5, y, 0, R(.7, 1.0)); put(random.choice([BUSH, CL, BUSH]), X1-.5, y, 0, R(.7, 1.0))
for x in np.arange(-2.5, 17, 1.4): put(random.choice([BUSH, CL, CL2]), x, Y1-.5, 0, R(.7, 1.05))
for i in range(5): put(CL2, .4+i*.75, -.95, 0, .8)
for x, y, m_, s_ in [(-1.6, -7.2, BUSH2, 1.3), (-.6, -7.7, CL, 1.1), (-2.2, -6.2, CL, 1.2), (15.6, -7.6, BUSH2, 1.2), (16.2, -6.6, CL, 1.1)]: put(m_, x, y, 0, s_)
# neighbourhood: kept clear of the camera lanes
BG = []
S_, N_ = (215, 42), (52, 44)
VIEWS = {  # name: eye, target, lens, sun(az, el), level camera, dusk
 "01_front": ((7.2, -23.5, 3.3), (7.0, 0, 3.4), 29, S_, True, True),
 "02_front_left_corner": ((-8.5, -15.5, 3.4), (6.2, 1.5, 3.1), 28, S_, True, True),
 "03_front_right_corner": ((22.5, -16, 3.6), (7.6, 1.5, 3.1), 28, (150, 40), True, True),
 "04_left_side": ((-14.5, 5.2, 5.2), (0, 6.0, 3.0), 26, (262, 40), True, True),
 "05_right_side": ((29, 5.4, 5.6), (13.8, 5.2, 2.7), 26, (98, 42), True, True),
 "06_rear": ((6.9, 30.0, 6.2), (6.9, 9, 2.9), 28, N_, True, True),
 "07_rear_left_corner": ((-9.5, 25.5, 7.5), (5.5, 8.0, 2.8), 28, (320, 44), False, True),
 "08_rear_right_corner": ((24.5, 25.5, 7.5), (8.5, 8.0, 2.8), 28, N_, False, True),
 "09_aerial": ((-9.5, -19, 19.5), (7.2, 3.2, 1.0), 28, (128, 42), False, False),
 "10_entrance": ((5.4, -6.6, 1.75), (7.2, 3, 2.5), 22, S_, True, True),
 "11_rear_courtyard": ((7.0, 14.95, 2.1), (6.85, 8.6, 2.3), 19, (20, 52), True, True),
 "16_front_morning": ((3.6, -21.5, 1.9), (7.0, 0, 3.0), 25, (128, 30), True, False), "13_pergola_terrace": ((10.55, -.35, 5.35), (13.1, -4.6, 4.75), 19, S_, True, True), "14_rear_balcony": ((9.25, 7.35, 5.25), (5.0, 7.95, 4.75), 20, S_, True, True), "15_courtyard_deck": ((9.0, 9.95, 1.95), (4.9, 9.5, 1.55), 18, S_, True, True),
 "20_living": ((3.95, 4.25, 1.95), (1.35, .9, 1.35), 19, (215, 38), True, False), "21_living_tv": ((3.75, .55, 1.95), (1.55, 4.5, 1.6), 21, (215, 38), True, False), "22_dining": ((4.75, 3.45, 2.0), (7.5, 8.4, 1.6), 20, (30, 45), True, False), "23_kitchen": ((4.75, 7.05, 2.0), (1.2, 9.6, 1.55), 20, (285, 35), True, False), "24_suite": ((9.85, 11.75, 1.95), (12.75, 7.6, 1.35), 21, (75, 35), True, False), "25_bedroom2": ((9.95, 3.95, 1.95), (12.8, .6, 1.3), 19, (100, 35), True, False), "26_bath1": ((11.42, 6.2, 2.0), (13.2, 6.95, 1.55), 16, (90, 40), True, False), "27_staircase": ((5.95, 4.85, 1.95), (1.3, 5.9, 2.05), 20, (285, 35), True, False),
 "28_stair_gallery": ((3.95, 4.95, 5.35), (1.35, 6.5, 4.85), 21, (262, 35), True, False), "29_pooja": ((6.75, 5.75, 1.75), (9.4, 6.62, 1.55), 21, (30, 45), True, False),
 "17_night_garden": ((6.3, -7.6, 1.45), (10.9, 0, 1.75), 22, S_, True, 2), "18_night_pavers": ((10.5, -9.1, 1.5), (17.3, -2.9, 2.15), 21, S_, True, 2), "19_night_front": ((1.2, -17.5, 1.75), (7.4, 0, 3.1), 24, S_, True, 2),
 "30_theatre": ((3.85, 7.05, 5.35), (1.6, 10.3, 4.75), 18, (285, 35), True, True), "31_lounge": ((4.65, 6.45, 5.1), (8.0, 3.6, 4.6), 19, (200, 40), True, False), "32_bedroom3": ((3.45, 2.75, 5.1), (.5, .9, 4.5), 18, (215, 38), True, False), "33_bedroom4": ((13.3, 3.75, 5.1), (10.0, 1.0, 4.55), 19, (190, 38), True, False),
 "12_front_evening": ((2.5, -19.0, 2.4), (7.3, 0, 3.3), 26, (250, 0), True, True)}
def blocks(x, y, view):
    p = Vector((x, y)); out = False
    for e, t, *_ in (VIEWS[view],):
        e, t = Vector(e[:2]), Vector(t[:2]); d = (t-e); L = d.length; d /= L; u = (p-e).dot(d); lat = abs((p-e).dot(Vector((-d.y, d.x))))
        out |= -3 < u < L and lat < 4.5+max(0, u)*.62
    return out
def far(m_, x, y, s_, z=0):
    BG.append(put(m_, x, y, z, s_))
for i in range(120):
    x, y = R(-60, 75), R(-60, 75)
    if -22 < x < 36 and -34 < y < 34: continue
    far(random.choice(TREES+PALMS), x, y, R(.9, 1.45))
for x, y, k, s_ in [(-7, 24, 0, 1.1), (-1, 27, 3, 1.2), (4, 25, 1, 1.15), (9, 28, 2, 1.25), (15, 25, 0, 1.15), (21, 26, 3, 1.2), (26, 20, 1, 1.1), (-13, 20, 2, 1.2), (-19, 26, 1, 1.2), (31, 28, 2, 1.2), (12, 33, 1, 1.3), (-17, 10, 0, 1), (-20, 3, 3, 1.15), (-19, -4, 1, 1), (32, 10, 1, 1.1), (34, 2, 2, 1.2), (33, -5, 0, 1.0), (-8, 32, 0, 1.3), (22, 34, 0, 1.3), (-12, -24, 1, 1), (28, -25, 0, 1), (2, -30, 0, 1.1), (16, -31, 3, 1.1)]: far((TREES+PALMS)[k], x, y, s_)
BIGARECA = palm("Areca tall", 4.2, .25, 14, 1.7, .05)
def belt(x0, y0, x1, y1, n):
    for _ in range(n):
        x, y = R(x0, x1), R(y0, y1); m_, lo, hi = random.choice([(BAN[0], .9, 1.25), (BAN[1], .9, 1.3), (BAN[0], .9, 1.2), (TREES[0], .75, 1.1), (TREES[1], .8, 1.15), (PALMS[0], .95, 1.3), (PALMS[1], .95, 1.25), (BIGARECA, .8, 1.2), (BUSH, 2.2, 4), (BUSH, 2.2, 4), (CL, 1.6, 2.6)]); far(m_, x, y, R(lo, hi))
belt(-9, 17.6, 23, 24, 75); belt(-16, 24, 30, 34, 70); belt(-12, -8, -5.2, 17.5, 50); belt(19.2, -8, 26, 17.5, 50); belt(-24, -8, -12, 24, 45); belt(26, -8, 38, 24, 45); belt(-24, -32, 38, -20, 60)
for x, y, k, s_ in [(-2.3, 14.3, 0, .8), (15.9, 14.2, 1, .9), (16.1, 2.6, 0, .7), (-2.3, 9.5, 1, .75), (16.0, -3.4, 1, .85)]: far(BAN[k], x, y, s_)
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
GJ = patch("Lawn patch joint", 75, .075, .125)
lawn = plot.difference(hard).buffer(-.03); RG = patch("Verge patch", 2600, .10)
for i in np.arange(X0+.5, X1+.5, 1):
    for j in np.arange(Y0+.5, Y1+.5, 1):
        c = sbox(i-.5, j-.5, i+.5, j+.5)
        if lawn.contains(c): put(random.choice(GP), i, j, 0, 1, random.randrange(4)*math.pi/2)
        elif lawn.intersects(c):
            for u in np.arange(i-.375, i+.5, .25):
                for w in np.arange(j-.375, j+.5, .25):
                    if lawn.contains(sbox(u-.115, w-.115, u+.115, w+.115)): put(GS, u, w, 0, 1, random.randrange(4)*math.pi/2)
                    else:  # fill the ragged edge right up to the paving
                        for du in (-.0575, .0575):
                            for dw in (-.0575, .0575):
                                if lawn.contains(ShPoint(u+du, w+dw)): put(GJ, u+du, w+dw, 0, 1, random.randrange(4)*math.pi/2)
solid = unary_union([sbox(p_[0], p_[1], p_[3], p_[4]) for p_ in PADS])
for x0, y0, x1, y1 in CELLS:
    for u in np.arange(x0+.06, x1, .12):
        for q in np.arange(y0+.06, y1, .12):
            if solid.intersection(sbox(u-.05, q-.05, u+.05, q+.05)).area < .0035: put(GJ, u, q, 0, 1, random.randrange(4)*math.pi/2)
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
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(nm("MULTIPLY", rp.outputs[0], nm("MINIMUM", nm("MULTIPLY", nm("MAXIMUM", sep.outputs[2], 0), 4), .8)), mx.inputs[0]); nt.links.new(sky.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (6.5, 6.6, 6.9, 1); tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1; tint.inputs[7].default_value = (1, 1, 1, 1); nt.links.new(mx.outputs[2], tint.inputs[6]); nt.links.new(tint.outputs[2], bg.inputs[0])
sun = bpy.data.lights.new("Sun", "SUN"); so = bpy.data.objects.new("Sun", sun); sc.collection.objects.link(so); sun.angle = math.radians(.6)
def light(az, el, dusk=True, n_=""):
    d = Vector((math.sin(math.radians(az))*math.cos(math.radians(el)), math.cos(math.radians(az))*math.cos(math.radians(el)), math.sin(math.radians(el))))
    so.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); sky.sun_rotation = math.radians(az); sky.sun_elevation = math.radians(el)
    if dusk: sun.energy = 1.1; sun.color = (1, .55, .28); sun.angle = math.radians(4); so.rotation_euler = Vector((math.sin(math.radians(az)), math.cos(math.radians(az)), .16)).to_track_quat("Z", "Y").to_euler(); bg.inputs[1].default_value = 1.05; mx.inputs[7].default_value = (.42, .33, .36, 1); sky.sun_elevation = math.radians(.3)
    else: sun.energy = 4.2; sun.color = (1, .91, .79); bg.inputs[1].default_value = .13; mx.inputs[7].default_value = (6.5, 6.6, 6.9, 1)
    tint.inputs[7].default_value = (.20, .34, .80, 1) if dusk == 2 else (1, 1, 1, 1)
    if dusk == 2: sun.energy = .10; sun.color = (.55, .70, 1); sun.angle = math.radians(1); so.rotation_euler = Vector((-.5, -.6, .8)).to_track_quat("Z", "Y").to_euler(); bg.inputs[1].default_value = .42; mx.inputs[7].default_value = (.20, .20, .24, 1)  # blue hour, moonlight
    inside = n_[:2] >= "20"
    for o in NIGHT: o.hide_render = dusk != 2
    for o in EVE: o.hide_render = False; o.data.color = (1, .70, .42) if dusk else (1, .84, .66)
    for o in sc.collection.objects:
        if o.name.startswith("Sconce light"): o.hide_render = inside
    LAMP.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 28 if dusk else 3
EVE = []
def area(x, y, z, sx, sy, p):
    l = bpy.data.lights.new("Evening", "AREA"); l.shape = "RECTANGLE"; l.size = sx; l.size_y = sy; l.energy = p; l.color = (1, .70, .42); o = bpy.data.objects.new("Evening light", l); o.location = (x, y, z); sc.collection.objects.link(o); EVE.append(o)
for x, y, z, p in [(2.2, 2.3, 3.1, 60), (6.9, 5.2, 3.1, 90), (2.4, 8.7, 3.1, 60), (12, 2.2, 3.1, 50), (11.6, 10, 3.1, 65), (12.2, 5.1, 3.1, 25), (12.4, 6.7, 3.1, 25), (10.2, 5.1, 3.1, 12), (10.4, 6.7, 3.1, 12), (2.8, 11.4, 3.1, 20), (2.2, 5.7, 6.3, 45), (2.2, 1.6, 6.25, 50), (6.9, 5, 6.25, 75), (11.9, 2.2, 6.25, 55), (2.2, 8.6, 6.15, 26), (1.4, 3.8, 6.25, 18), (12.2, 5.1, 6.25, 25), (10.2, 5.1, 6.25, 12)]: area(x, y, z, 1.0, 1.0, p)
area(6.9, 9.4, 2.8, 4.2, .3, 45); area(12, -2.6, 6.1, 2.6, 3, 40); area(6.9, 7.8, 6.05, 4, .3, 18)
for x, y, tx_, ty_, p in [(5.0, 13.7, 5.0, 12.5, 60), (8.8, 13.7, 8.8, 12.5, 60), (8.0, 12.9, 8.5, 11.4, 40), (5.6, 11.6, 4.5, 11.3, 45), (4.95, .55, 4.95, 1.4, 30)]:
    l = bpy.data.lights.new("Garden spot", "SPOT"); l.energy = p; l.color = (1, .62, .30); l.spot_size = math.radians(85); l.spot_blend = .7; l.shadow_soft_size = .04; o = bpy.data.objects.new("Sconce light garden", l); o.location = (x, y, .1); o.rotation_euler = Vector((x-tx_, y-ty_, -1.5)).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(o)
NIGHT = []
for x, y, dx, dy, p in [(18.3, -7, .5, .1, 420), (18.4, -3, .5, 0, 420), (18.3, 1.5, .5, 0, 420), (18.4, 7, .5, 0, 380), (-4.3, -5, -.5, 0, 420), (-4.3, 1, -.5, 0, 420), (-4.3, 7, -.5, 0, 380), (1, 17, 0, .5, 650), (6, 17, 0, .5, 650), (11, 17, 0, .5, 650), (16, 17, 0, .5, 600)]:
    l = bpy.data.lights.new("Foliage uplight", "SPOT"); l.energy = p; l.color = (1, .80, .52); l.spot_size = math.radians(120); l.spot_blend = .9; l.shadow_soft_size = .12; o = bpy.data.objects.new("Foliage uplight", l); o.location = (x, y, .15); o.rotation_euler = Vector((-dx, -dy, -1)).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(o); NIGHT.append(o)
area(12, -2.5, 3.27, 2, 3, 40); area(6.9, 2.2, 2.98, 3.5, .15, 28)
cam = bpy.data.cameras.new("Cam"); co = bpy.data.objects.new("Camera", cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_end = 500
r_ = sc.render; r_.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
c.max_bounces = 7; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
r_.resolution_x, r_.resolution_y, r_.resolution_percentage = *map(int, a.size.split('x')), a.scale; r_.use_persistent_data = True; r_.image_settings.file_format = "JPEG"; r_.image_settings.quality = 93
if a.crop: r_.use_border = r_.use_crop_to_border = True; r_.border_min_x, r_.border_max_x, r_.border_min_y, r_.border_max_y = map(float, a.crop.split(','))
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
def setview(n):
    for o in BG: o.hide_render = o.hide_viewport = blocks(o.location.x, o.location.y, n)
    e, t, lens, s_, level, dusk = VIEWS[n]; e, t = Vector(e), Vector(t); co.location = e; cam.lens = lens; d = t-e; cam.shift_y = 0
    if level: h = math.hypot(d.x, d.y); cam.shift_y = (d.z/h)*lens/cam.sensor_width; d.z = 0
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); light(*s_, dusk, n); sc.view_settings.exposure = 1.25 if dusk == 2 else .8 if dusk else .75 if n[:2] >= "20" else .5
if a.skp:
    for c_ in (HOUSE, SITE, PLANTS): c_.hide_render = True
    K = bpy.data.collections.new("SKP"); sc.collection.children.link(K); obs = []
    for nm_, full, x, y, z, rot, tag in DP["inst"]:
        o = bpy.data.objects.new(full, skmesh(nm_)); o.location = (x, y, z); o.rotation_euler[2] = math.radians(rot); K.objects.link(o); obs.append((o, tag))
    gp = B("Backdrop", -90, -90, -.3, 110, 110, -.2, CONC, K)
    for n, e, t, f_, hid in DP["scenes"]:
        if n[:2] not in a.skp.split(","): continue
        light(215, 48, False, "20"); sc.view_settings.exposure = .55
        for o in EVE: o.hide_render = True
        for o, tag in obs: o.hide_render = tag in hid
        e, t = Vector(e), Vector(t); co.location = e; cam.shift_y = 0; pl = "plan" in n; cam.type = "ORTHO" if pl else "PERSP"; cam.ortho_scale = 40; cam.sensor_fit = "VERTICAL"; cam.angle_y = math.radians(f_); cam.sensor_fit = "AUTO" if pl else "VERTICAL"
        co.rotation_euler = (0, 0, 0) if pl else (t-e).to_track_quat("-Z", "Y").to_euler(); r_.filepath = os.path.join(os.path.abspath(a.out), "SKP_"+n.replace(" ", "_")+".jpg"); bpy.ops.render.render(write_still=True); print("DONE", n, flush=True)
    sys.exit()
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
