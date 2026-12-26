"""H-shaped contemporary house: 1500 sq.ft ground + 1000 sq.ft first floor.
Units: mm. Usage: python build_plan.py out.dxf"""
import sys
import ezdxf
from ezdxf.enums import TextEntityAlignment as A
from shapely.geometry import box
from shapely.ops import unary_union

doc = ezdxf.new("R2000", setup=False)
doc.header["$INSUNITS"] = 4
doc.header["$LTSCALE"] = 300
doc.linetypes.add("DASHED", [0.75, 0.5, -0.25])
doc.styles.add("PLAN", font="arial.ttf")
for n, c, lw in [("WALL", 7, 50), ("WALL-FILL", 8, 13), ("DOOR", 30, 25), ("WINDOW", 4, 25),
                 ("FURNITURE", 9, 13), ("SANITARY", 5, 13), ("STAIR", 6, 18), ("TEXT", 7, 25),
                 ("DIM", 1, 13), ("LANDSCAPE", 3, 13), ("PAVING", 8, 13), ("WATER", 5, 13),
                 ("BEAM-ABOVE", 8, 13), ("STEELWORK", 32, 25), ("ROOF", 8, 18), ("ELEVATION", 7, 30), ("CLADDING", 32, 13)]:
    doc.layers.add(n, color=c, lineweight=lw)
ds = doc.dimstyles.new("PLAN-CM")
for k, v in dict(dimtxt=170, dimasz=110, dimtsz=70, dimexe=80, dimexo=80, dimgap=50, dimdec=0,
                 dimlfac=0.1, dimtad=1, dimtih=0, dimtoh=0, dimclrd=1, dimclre=1, dimclrt=1, dimtxsty="PLAN").items():
    ds.set_dxf_attrib(k, v)
m = doc.modelspace()
O = [0, 0]

def P(x, y): return (x + O[0], y + O[1])
def line(x0, y0, x1, y1, L, **k): m.add_line(P(x0, y0), P(x1, y1), dxfattribs={"layer": L, **k})
def poly(pts, L, close=True, **k):
    m.add_lwpolyline([P(*p) for p in pts], close=close, dxfattribs={"layer": L, **k})
def rect(x0, y0, x1, y1, L, **k): poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], L, **k)
def circ(x, y, r, L): m.add_circle(P(x, y), r, dxfattribs={"layer": L})
def text(s, x, y, h=170, L="TEXT", al=A.MIDDLE_CENTER, rot=0):
    m.add_text(s, height=h, rotation=rot, dxfattribs={"layer": L, "style": "PLAN"}).set_placement(P(x, y), align=al)
def room(name, x, y, w=None, d=None, h=170):
    text(name, x, y + (120 if w else 0), h)
    if w:
        f = lambda v: "%d'-%d\"" % divmod(round(v / 25.4), 12)
        text(f"{w/10:g} x {d/10:g} cm", x, y - 110, 125)
        text(f"{f(w)} x {f(d)}", x, y - 300, 125)
def dim(x0, y0, x1, y1, off):
    """off: absolute y (horizontal dim) or x (vertical dim) of the dimension line"""
    if y0 == y1:
        d = m.add_linear_dim(base=P(x0, off), p1=P(x0, y0), p2=P(x1, y1), dimstyle="PLAN-CM", dxfattribs={"layer": "DIM"})
    else:
        d = m.add_linear_dim(base=P(off, y0), p1=P(x0, y0), p2=P(x1, y1), angle=90, dimstyle="PLAN-CM", dxfattribs={"layer": "DIM"})
    d.render()
def chain(vals, at, off, horiz=True):
    for a, b in zip(vals, vals[1:]):
        dim(a, at, b, at, off) if horiz else dim(at, a, at, b, off)

SCHED = {}
class Floor:
    def __init__(s): s.walls, s.open, s.items = [], [], []
    def wall(s, *r): s.walls.append(box(*r))
    def gap(s, *r):
        s.open.append(box(*r)); s.items.append(["gap", *r])
        rect(*r, "BEAM-ABOVE", linetype="DASHED")
    def tag(s, t, x0, y0, x1, y1, out):
        SCHED[t] = SCHED.get(t, 0) + 1
        v = (y1 - y0) > (x1 - x0)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if v: text(t, (x1 + 140) if out > 0 else (x0 - 140), cy, 110, rot=90)
        else: text(t, cx, (y1 + 130) if out > 0 else (y0 - 130), 110)
    def win(s, t, x0, y0, x1, y1, out):
        s.items.append([t, x0, y0, x1, y1])
        s.open.append(box(x0, y0, x1, y1)); rect(x0, y0, x1, y1, "WINDOW")
        if (y1 - y0) > (x1 - x0):
            for k in (.4, .6): line(x0 + (x1-x0)*k, y0, x0 + (x1-x0)*k, y1, "WINDOW")
        else:
            for k in (.4, .6): line(x0, y0 + (y1-y0)*k, x1, y0 + (y1-y0)*k, "WINDOW")
        s.tag(t, x0, y0, x1, y1, out)
    def slide(s, t, x0, y0, x1, y1, out):
        s.items.append([t, x0, y0, x1, y1])
        s.open.append(box(x0, y0, x1, y1)); rect(x0, y0, x1, y1, "BEAM-ABOVE")
        if (y1 - y0) > (x1 - x0):
            c, h = (y0+y1)/2, (x0+x1)/2
            rect(h-50, y0, h, c+50, "WINDOW"); rect(h, c-50, h+50, y1, "WINDOW")
        else:
            c, h = (x0+x1)/2, (y0+y1)/2
            rect(x0, h-50, c+50, h, "WINDOW"); rect(c-50, h, x1, h+50, "WINDOW")
        s.tag(t, x0, y0, x1, y1, out)
    def door(s, t, x0, y0, x1, y1, hinge, swing):
        s.items.append([t, x0, y0, x1, y1, hinge, swing])
        s.open.append(box(x0, y0, x1, y1)); rect(x0, y0, x1, y1, "BEAM-ABOVE")
        SCHED[t] = SCHED.get(t, 0) + 1
        if swing in "ud":
            w = x1 - x0; hx = x0 if hinge == "l" else x1; hy = y1 if swing == "u" else y0
            sy = 1 if swing == "u" else -1; dx = 1 if hinge == "l" else -1
            rect(hx, hy, hx + dx*40, hy + sy*w, "DOOR")
            a = {(1, 1): (0, 90), (-1, 1): (90, 180), (-1, -1): (180, 270), (1, -1): (270, 360)}[(dx, sy)]
            lab = (hx + dx*w*.45, hy + sy*w*.35)
        else:
            w = y1 - y0; hy = y0 if hinge == "b" else y1; hx = x1 if swing == "r" else x0
            sx = 1 if swing == "r" else -1; dy = 1 if hinge == "b" else -1
            rect(hx, hy, hx + sx*w, hy + dy*40, "DOOR")
            a = {(1, 1): (0, 90), (-1, 1): (90, 180), (-1, -1): (180, 270), (1, -1): (270, 360)}[(sx, dy)]
            lab = (hx + sx*w*.4, hy + dy*w*.45)
        m.add_arc(P(hx, hy), w, *a, dxfattribs={"layer": "DOOR"})
        text(t, *lab, 110)
    def draw(s):
        g = unary_union(s.walls).difference(unary_union(s.open))
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            rings = [list(r.coords)[:-1] for r in [p.exterior, *p.interiors]]
            h = m.add_hatch(color=8, dxfattribs={"layer": "WALL-FILL"})
            for i, r in enumerate(rings):
                poly(r, "WALL")
                h.paths.add_polyline_path([P(*c) for c in r], is_closed=True, flags=1 if i == 0 else 16)

# ---------- symbols ----------
def bed(x, y, w, l, d):
    """x,y = lower-left of footprint; d = side where the head is (s/w)"""
    if d == "s":
        rect(x, y, x+w, y+l, "FURNITURE"); line(x, y+l*.35, x+w, y+l*.35, "FURNITURE")
        for i in (0, 1): rect(x+80+i*w/2, y+80, x+w/2-80+i*w/2, y+430, "FURNITURE")
        for a in (x-480, x+w+30): rect(a, y, a+450, y+400, "FURNITURE")
    else:
        rect(x, y, x+l, y+w, "FURNITURE"); line(x+l*.35, y, x+l*.35, y+w, "FURNITURE")
        for i in (0, 1): rect(x+80, y+80+i*w/2, x+430, y+w/2-80+i*w/2, "FURNITURE")
def wardrobe(x0, y0, x1, y1): rect(x0, y0, x1, y1, "FURNITURE"); line(x0, y0, x1, y1, "FURNITURE"); line(x0, y1, x1, y0, "FURNITURE")
def wc(x, y, d):
    """x,y = centre of the back edge; d = facing u/d"""
    s = 1 if d == "u" else -1
    rect(x-190, min(y, y+s*180), x+190, max(y, y+s*180), "SANITARY")
    m.add_ellipse(P(x, y+s*410), (0, 230), .75, dxfattribs={"layer": "SANITARY"})
def basin(x, y, w=500, d=400):
    rect(x-w/2, y-d/2, x+w/2, y+d/2, "SANITARY"); m.add_ellipse(P(x, y), (w*.35, 0), .65, dxfattribs={"layer": "SANITARY"})
def shower(x0, y0, x1, y1):
    rect(x0, y0, x1, y1, "SANITARY", linetype="DASHED"); circ((x0+x1)/2, (y0+y1)/2, 90, "SANITARY")
def plant(x, y, r):
    circ(x, y, r, "LANDSCAPE"); circ(x, y, r*.12, "LANDSCAPE")
    from math import cos, sin, pi
    for i in range(8): line(x+r*.2*cos(i*pi/4), y+r*.2*sin(i*pi/4), x+r*.9*cos(i*pi/4+.2), y+r*.9*sin(i*pi/4+.2), "LANDSCAPE")
def stair(up):
    for i in range(9):
        x = 1150 + i*250
        line(x, 4700, x, 5650, "STAIR"); line(x, 5750, x, 6700, "STAIR")
    rect(1150, 5650, 3150, 5750, "STAIR")
    pts = [(3300, 5175), (650, 5175), (650, 6225), (3000, 6225)]
    if not up: pts = pts[::-1]
    poly(pts, "STAIR", close=False)
    (ex, ey) = pts[-1]; s = 1
    poly([(ex, ey), (ex - s*170, ey+70), (ex - s*170, ey-70)], "STAIR")
    text("UP" if up else "DN", 3480, pts[0][1], 130)
def title(s, x, y, sub):
    text(s, x, y, 330); text(sub, x, y-430, 170)
def north(x, y):
    circ(x, y, 450, "TEXT"); poly([(x, y+430), (x-150, y-250), (x, y-100), (x+150, y-250)], "TEXT"); text("N", x, y+650, 250)

# ================= GROUND FLOOR =================
G = Floor()
foot_g = unary_union([box(0, 0, 4400, 12600), box(9400, 0, 13800, 12600), box(4400, 3000, 9400, 8700)])
for X in (0, 9400):
    G.wall(X, 0, X+200, 12600); G.wall(X+4200, 0, X+4400, 12600)
    G.wall(X, 0, X+4400, 200); G.wall(X, 12400, X+4400, 12600)
for a, b in ((4500, 4700), (6700, 6900), (10360, 10560)): G.wall(200, a, 4200, b)
G.wall(1500, 10560, 1600, 12400)
G.wall(4400, 3000, 9400, 3200); G.wall(4400, 8500, 9400, 8700)
G.wall(9600, 4200, 13600, 4400); G.wall(9600, 5850, 13600, 5950); G.wall(9600, 7400, 13600, 7500)
G.wall(10900, 4400, 11000, 5850); G.wall(11200, 5950, 11300, 7400)
# openings
G.win("W1", 1000, 0, 3400, 200, -1); G.win("W2", 0, 1500, 200, 3300, -1)
G.slide("SD2", 4200, 500, 4400, 2700, 1); G.gap(4200, 3200, 4400, 4500); G.gap(4200, 4700, 4400, 6700)
G.gap(4200, 6900, 4400, 8500); G.win("W4", 4200, 8900, 4400, 10100, 1)
G.win("W5", 0, 5200, 200, 6200, -1); G.win("W2", 0, 8100, 200, 9900, -1); G.win("V", 0, 11200, 200, 11800, -1)
G.door("D2", 3250, 10360, 4150, 10560, "r", "u"); G.door("D3", 1500, 10700, 1600, 11450, "b", "l")
G.door("D2", 3200, 12400, 4100, 12600, "l", "u"); G.win("W4", 1800, 12400, 3000, 12600, 1)
G.door("D1", 6300, 3000, 7500, 3200, "l", "u")
G.win("FG", 4700, 3000, 5900, 3200, -1); G.win("FG", 7900, 3000, 9100, 3200, -1)
G.slide("SD1", 5000, 8500, 8800, 8700, 1)
G.win("W3", 9400, 700, 9600, 2200, -1); G.win("W3", 13600, 1200, 13800, 2700, 1)
G.door("D2", 9400, 3250, 9600, 4150, "t", "r"); G.gap(9400, 4500, 9600, 5750)
G.door("D2", 9400, 7550, 9600, 8450, "t", "r"); G.slide("SD2", 9400, 9200, 9600, 11400, -1)
G.door("D3", 11100, 4200, 11850, 4400, "l", "u"); G.door("D3", 10900, 4950, 11000, 5700, "t", "l")
G.win("V", 13600, 4850, 13800, 5450, 1); G.win("V", 13600, 6400, 13800, 7000, 1)
G.gap(9950, 7400, 10700, 7500); G.door("D3", 11200, 6550, 11300, 7300, "t", "r")
G.win("W2", 13600, 9700, 13800, 11500, 1); G.win("W2", 10700, 12400, 12500, 12600, 1)
G.draw()
stair(True)
# living
rect(250, 1400, 1100, 3300, "FURNITURE"); rect(250, 1400, 500, 3300, "FURNITURE")
rect(1250, 260, 3250, 1110, "FURNITURE"); rect(1250, 260, 3250, 510, "FURNITURE")
rect(1700, 1550, 2800, 2150, "FURNITURE"); rect(1100, 4100, 2900, 4500, "FURNITURE"); text("TV", 2000, 4300, 120)
room("LIVING", 2500, 3150, 4000, 4300)
# bar
rect(5900, 6600, 7700, 7500, "FURNITURE")
for x in (6050, 6600, 7150): rect(x, 6150, x+420, 6550, "FURNITURE"); rect(x, 7550, x+420, 7950, "FURNITURE")
rect(8950, 6000, 9390, 7200, "FURNITURE"); text("POOJA", 9170, 6600, 120, rot=90)
line(4400, 6725, 9400, 6725, "BEAM-ABOVE", linetype="DASHED"); line(4400, 6925, 9400, 6925, "BEAM-ABOVE", linetype="DASHED")
text("BEAM ABOVE", 5100, 7100, 100)
room("FOYER / DINING", 7000, 5450, 5000, 5300)
# kitchen
poly([(200, 7750), (800, 7750), (800, 9760), (3150, 9760), (3150, 10360), (200, 10360)], "FURNITURE")
rect(210, 6950, 910, 7650, "FURNITURE"); text("REF", 560, 7300, 110)
rect(280, 8700, 700, 9300, "SANITARY"); rect(1600, 9850, 2300, 10270, "FURNITURE")
for x in (1780, 2120): circ(x, 10060, 110, "FURNITURE")
rect(1700, 7900, 3300, 8600, "FURNITURE"); text("ISLAND", 2500, 8250, 120)
for x in (2000, 2500, 3000): circ(x, 7650, 170, "FURNITURE")
room("OPEN KITCHEN", 2550, 9300, 4000, 3460, 150)
rect(1600, 11800, 3050, 12400, "FURNITURE"); room("WORK AREA", 2450, 11350, 2600, 1840, 130)
text("STORE", 700, 12000, 130)
# bedroom 2
bed(11400, 220, 1500, 1950, "s"); wardrobe(12050, 3600, 13600, 4200); room("BEDROOM 2", 11400, 3000, 4000, 4000)
wc(12250, 5830, "d"); basin(12180, 4610, 480, 400); shower(12650, 4400, 13600, 5850)
text("BATH 2", 11520, 5480, 130); text("260x145", 11520, 5280, 100)
basin(9900, 5600, 480, 420); text("WASH", 9930, 4750, 130)
# suite
wardrobe(9600, 5950, 11200, 6500); text("DRESS", 10300, 6950, 130)
wc(12250, 5970, "u"); basin(12250, 7180, 480, 400); shower(12650, 5950, 13600, 7400)
text("BATH 1", 11680, 6330, 120); text("230x145", 11680, 6150, 100)
bed(11300, 7520, 1800, 2000, "s")
room("SUITE ROOM", 11650, 10600, 4000, 4900)
rect(9850, 11550, 10550, 12250, "FURNITURE"); circ(10900, 11900, 220, "FURNITURE"); rect(11250, 11550, 11950, 12250, "FURNITURE")
# front court, sit-out, porch
rect(4400, 1300, 9400, 3000, "PAVING"); text("SIT-OUT (PERGOLA ABOVE)", 6900, 2200, 150)
for i in range(3): rect(6000, 1300-300*(i+1), 7800, 1300-300*i, "PAVING")
rect(4400, 0, 5900, 1300, "LANDSCAPE"); rect(7900, 0, 9400, 1300, "LANDSCAPE")
plant(5450, 420, 340); plant(8650, 480, 400)
text("FRONT COURT", 5150, 1080, 120); text("(OPEN TO SKY)", 8650, 1080, 110)
rect(6000, -1500, 7800, 400, "PAVING"); rect(7800, -1500, 10200, -300, "PAVING"); text("PATH", 9000, -900, 130)
rect(10200, -5000, 13800, 0, "ROOF", linetype="DASHED")
for x in (10200, 13500):
    rect(x, -5000, x+300, -4700, "WALL"); m.add_hatch(color=8, dxfattribs={"layer": "WALL-FILL"}).paths.add_polyline_path([P(x, -5000), P(x+300, -5000), P(x+300, -4700), P(x, -4700)], is_closed=True)
poly([(11100, -4500), (12900, -4500), (13000, -4300), (13000, -500), (12850, -250), (11150, -250), (11000, -500), (11000, -4300)], "FURNITURE")
rect(11200, -3900, 12800, -3350, "FURNITURE"); rect(11200, -1500, 12800, -1050, "FURNITURE")
room("CAR PORCH", 12000, -2300, 3600, 5000)
# rear court
rect(4400, 8700, 9400, 12600, "LANDSCAPE")
rect(4700, 8700, 9100, 9900, "PAVING"); text("DECK", 8400, 9480, 130)
for y in range(8900, 9900, 200): line(4700, y, 9100, y, "PAVING")
plant(8350, 11300, 720); plant(5100, 12050, 380)
poly([(4700, 10250), (6500, 10250), (6500, 11150), (4700, 11150)], "WATER"); text("LILY POND", 5600, 10700, 130, L="WATER")
for x in (4500, 9180): rect(x, 9940, x+120, 10060, "STEELWORK")
rect(4450, 9950, 9350, 10050, "STEELWORK", linetype="DASHED")
for x in range(4650, 9300, 350): line(x, 8700, x, 10250, "STEELWORK", linetype="DASHED")
rect(4450, 12470, 5550, 12530, "STEELWORK"); rect(8250, 12470, 9350, 12530, "STEELWORK"); line(5550, 12500, 8250, 12500, "STEELWORK", linetype="DASHED")
rect(4400, 10400, 4500, 12300, "STEELWORK"); rect(4450, 1330, 5350, 1390, "STEELWORK")
text("STEEL + WOOD PERGOLA ABOVE", 6900, 10350, 100, L="STEELWORK"); text("LASER-CUT SCREEN", 5000, 12730, 90, L="STEELWORK"); text("GREEN TRELLIS", 4600, 11350, 90, L="STEELWORK", rot=90)
room("REAR COURTYARD", 6500, 11850, 5000, 3900, 150)
# dims
chain([0, 4400, 9400, 13800], 12600, 13500); dim(0, 12600, 13800, 12600, 14000)
chain([0, 200, 4500, 4700, 6700, 6900, 10360, 10560, 12400, 12600], 0, -700, False); dim(0, 0, 0, 12600, -1250)
chain([0, 200, 4200, 4400, 5850, 5950, 7400, 7500, 12400, 12600], 13800, 14500, False)
chain([0, 3000, 8700, 12600], 13800, 15050, False); dim(13800, -5000, 13800, 0, 14500)
dim(0, 0, 4400, 0, -700); dim(10200, -5000, 13800, -5000, -5500)
title("GROUND FLOOR PLAN", 6900, -6500, "BUILT-UP AREA %.2f sq.m / %.0f sq.ft" % (foot_g.area/1e6, foot_g.area/92903.04))
north(1500, -4000); text("NORTH / ROAD SIDE ASSUMED", 1500, -4900, 130)

# ================= FIRST FLOOR =================
O[0] = 21000
F = Floor()
foot_f = unary_union([box(0, 0, 4400, 10560), box(4400, 3000, 9400, 6925), box(9400, 0, 13800, 6050), box(9400, 6050, 9600, 6925)])
F.wall(9400, 6050, 9600, 6925)  # closes the lounge side, on the ground floor wall line
# family lounge over the foyer
F.wall(4400, 3000, 9400, 3200); F.wall(4400, 6725, 9400, 6925)
F.win("W1", 5700, 3000, 8100, 3200, -1); F.slide("SD1", 5000, 6725, 8800, 6925, 1)
# bedroom 4 over bedroom 2, bath 4 over bath 2
F.wall(9400, 0, 9600, 6050); F.wall(13600, 0, 13800, 6050); F.wall(9400, 0, 13800, 200)
F.wall(9400, 5850, 13800, 6050); F.wall(9600, 4200, 13600, 4400); F.wall(10900, 4400, 11000, 5850)
F.slide("SD2", 10900, 0, 13100, 200, -1); F.win("W3", 13600, 1200, 13800, 2700, 1)
F.win("V", 13600, 4850, 13800, 5450, 1); F.door("D2", 9400, 3250, 9600, 4150, "b", "r")
F.door("D3", 11100, 4200, 11850, 4400, "l", "u"); F.gap(9750, 4200, 10650, 4400)
F.wall(0, 0, 200, 10560); F.wall(4200, 0, 4400, 10560); F.wall(0, 0, 4400, 200); F.wall(0, 10360, 4400, 10560)
F.wall(200, 4500, 4200, 4700); F.wall(200, 6700, 4200, 6900)
F.wall(200, 2900, 2700, 3000); F.wall(2600, 2900, 2700, 4500)
F.win("W1", 1000, 0, 3400, 200, -1); F.win("W4", 4200, 700, 4400, 1900, 1)
F.win("V", 0, 3450, 200, 4050, -1); F.win("W5", 0, 5200, 200, 6200, -1); F.win("W4", 0, 8400, 200, 9600, -1)
F.door("D3", 2600, 3650, 2700, 4400, "t", "l")
F.door("D2", 3250, 4500, 4150, 4700, "r", "d"); F.door("D2", 3250, 6700, 4150, 6900, "r", "u")
F.gap(4200, 4700, 4400, 6700)
F.draw(); stair(False); text("LOBBY", 3680, 5600, 120)
bed(220, 750, 1500, 1950, "w"); wardrobe(3600, 2050, 4200, 3450)
room("BEDROOM 3", 3050, 1200, 4000, 2700, 150)
wc(1250, 3020, "u"); basin(1750, 3230, 420, 380); shower(200, 3000, 950, 4500); text("BATH 3", 1450, 4300, 120); text("240x150", 1380, 4050, 100)
for x in (250, 1150, 2050):
    rect(x, 7450, x+850, 8350, "FURNITURE"); rect(x, 7450, x+850, 7650, "FURNITURE")
    rect(x, 7650, x+130, 8350, "FURNITURE"); rect(x+720, 7650, x+850, 8350, "FURNITURE")
for x in (3300,): circ(x, 8650, 330, "FURNITURE")
rect(900, 10290, 3500, 10350, "WINDOW"); text("SCREEN 110\"", 2200, 10150, 110)
room("HOME THEATRE", 2350, 9350, 4000, 3460, 150)
# lower roofs
# lounge
rect(6000, 3300, 8000, 4150, "FURNITURE"); rect(6000, 3300, 8000, 3550, "FURNITURE")
rect(6450, 4500, 7550, 5050, "FURNITURE")
rect(8850, 4500, 9400, 6300, "FURNITURE"); text("STUDY", 9120, 5400, 120, rot=90); circ(8600, 5400, 200, "FURNITURE")
room("FAMILY LOUNGE", 6700, 5850, 5000, 3525, 150)
# bedroom 4
bed(9620, 850, 1500, 1950, "w"); room("BEDROOM 4", 12450, 3200, 4000, 4000)
wardrobe(9600, 5250, 10900, 5850); text("DRESS", 10250, 4900, 130)
wc(12250, 5830, "d"); basin(12180, 4610, 480, 400); shower(12650, 4400, 13600, 5850)
text("BATH 4", 11520, 5480, 130); text("260x145", 11520, 5280, 100)
# balconies and lower roofs
rect(4400, 6925, 9400, 8700, "ROOF"); line(4400, 8600, 9400, 8600, "WINDOW")
room("REAR BALCONY", 6900, 7950, 5000, 1775, 150)
for x in (4460, 6870, 9280): rect(x, 8500, x+60, 8560, "STEELWORK")
for x in range(4500, 9400, 600): line(x, 6925, x, 8600, "STEELWORK", linetype="DASHED")
text("STEEL + GLASS PERGOLA", 6900, 7250, 100, L="STEELWORK")
for y in (-4900, -2500):
    for x in (10300, 13620): rect(x, y, x+80, y+80, "STEELWORK")
rect(10300, -4900, 13700, -100, "STEELWORK", linetype="DASHED")
for y in range(-4600, -700, 300): line(10300, y, 13700, y, "STEELWORK", linetype="DASHED")
text("STEEL + WOOD PERGOLA ABOVE", 12000, -1250, 110, L="STEELWORK")
for x in (4800, 9000): plant(x, 8250, 270)
rect(9400, 6050, 13800, 12600, "ROOF"); rect(9600, 6050, 13650, 12450, "ROOF")
for r in range(2):
    for c in range(3): rect(9900+c*1200, 7600+r*2300, 11000+c*1200, 9700+r*2300, "WINDOW"); line(9900+c*1200, 8650+r*2300, 11000+c*1200, 8650+r*2300, "WINDOW")
text("SOLAR PANELS (6 NOS)", 11600, 7250, 140)
text("SUITE WING ROOF", 11600, 6850, 150); text("(RAINWATER HARVESTING)", 11600, 6550, 120)
rect(0, 10560, 4400, 12600, "ROOF"); text("WORK AREA ROOF", 2200, 11550, 140)
rect(10200, -5000, 13800, 0, "ROOF"); rect(10300, -4900, 13700, 0, "WINDOW")
room("BALCONY ABOVE PORCH", 12000, -2300, 3600, 5000, 150)
for x in (10700, 13300): plant(x, -4500, 300)
text("FRONT COURT", 6900, 1600, 150); text("OPEN TO SKY", 6900, 1350, 120)
text("REAR COURTYARD", 6900, 10800, 150); text("OPEN TO SKY", 6900, 10550, 120)
chain([0, 200, 4500, 4700, 6700, 6900, 10360, 10560], 0, -700, False); dim(0, 0, 0, 10560, -1250)
chain([0, 200, 4200, 4400], 10560, 13500); chain([4400, 9400, 13800], 12600, 13500); dim(0, 12600, 13800, 12600, 14000)
chain([0, 200, 4200, 4400, 5850, 6050], 13800, 14500, False); chain([3000, 6925, 8700], 13800, 15050, False)
title("FIRST FLOOR PLAN", 6900, -6500, "BUILT-UP AREA %.2f sq.m / %.0f sq.ft" % (foot_f.area/1e6, foot_f.area/92903.04))

# ================= FRONT ELEVATION =================
O[:] = [0, -17500]
E = "ELEVATION"
line(-1500, 0, 15300, 0, E)
rect(0, 0, 4400, 450, E); rect(0, 450, 4400, 3600, E)                      # left wing GF
rect(-150, 3600, 4550, 3800, E); rect(0, 3800, 4400, 6750, E); rect(-150, 6750, 4550, 7200, E)
rect(-150, 3800, 50, 6750, E); rect(4350, 3800, 4550, 6750, E)              # box frame
rect(4400, 0, 9400, 450, E); rect(4400, 450, 9400, 3600, E); rect(4400, 3600, 9400, 3750, E)
rect(9400, 450, 13800, 3600, E); rect(9400, 0, 13800, 450, E); rect(9400, 3600, 13800, 6750, E); rect(9250, 6750, 13950, 7200, E)
rect(4400, 3750, 9400, 6600, E); rect(4550, 6600, 9250, 6900, E)
def ewin(x0, y0, x1, y1, n):
    rect(x0, y0, x1, y1, "WINDOW")
    for i in range(1, n): line(x0+(x1-x0)*i/n, y0, x0+(x1-x0)*i/n, y1, "WINDOW")
ewin(1000, 1050, 3400, 2550, 4); ewin(1000, 4500, 3400, 6000, 4)
ewin(4700, 450, 5900, 2850, 2); ewin(7900, 450, 9100, 2850, 2)
rect(6300, 450, 7500, 2850, "DOOR")
for x in (6600, 6900, 7200): line(x, 450, x, 2850, "DOOR")
rect(7320, 1500, 7360, 1900, "DOOR")
for i in range(3): rect(6000, i*150, 7800, (i+1)*150, E)
rect(4400, 3000, 9400, 3150, E)                                             # pergola beam
for x in range(4600, 9400, 400): rect(x, 3150, x+80, 3270, "CLADDING")
ewin(5700, 4500, 8100, 6000, 4)
rect(10200, 0, 10500, 3300, E); rect(13500, 0, 13800, 3300, E); rect(10100, 3300, 13900, 3600, E)
ewin(10900, 3600, 13100, 6000, 2)
for x in range(10200, 13801, 1200): line(x, 3600, x, 4600, "WINDOW")
rect(10200, 4600, 13800, 4650, "WINDOW")                                    # glass rail above porch
poly([(11000, 300), (11000, 900), (11250, 1000), (11450, 1500), (12550, 1500), (12750, 1000), (13000, 900), (13000, 300)], "FURNITURE")
rect(11080, 0, 11330, 300, "FURNITURE"); rect(12670, 0, 12920, 300, "FURNITURE")
for x in range(3550, 4300, 120): line(x, 3850, x, 6700, "CLADDING")         # timber-look louvers
for i, y in enumerate(range(450, 3600, 225)):                               # laterite cladding strip
    line(100, y, 850, y, "CLADDING")
    for x in ((350, 700) if i % 2 else (180, 530)): line(x, y, x, y+225, "CLADDING")
line(100, 450, 100, 3600, "CLADDING"); line(850, 450, 850, 3600, "CLADDING")
for y, s in ((0, "GL +0"), (450, "FFL +45"), (3600, "FF SLAB +360"), (6750, "ROOF SLAB +675"), (7200, "PARAPET +720")):
    line(-1500, y, -400, y, "DIM"); text(s, -1550, y, 150, al=A.MIDDLE_RIGHT)
text("LATERITE CLADDING", 475, -350, 130); text("WOOD-FINISH LOUVERS", 4700, 7500, 130, al=A.MIDDLE_LEFT); line(3900, 6300, 4650, 7450, "DIM")
text("GLASS RAILING", 12000, 4350, 130)
title("FRONT ELEVATION", 6900, -1100, "LEVELS IN cm")

# ================= SCHEDULES =================
O[:] = [21000, -10500]
def table(x, y, ws, rows, head):
    text(head, x, y+230, 220, al=A.MIDDLE_LEFT); W = sum(ws); h = 380
    for i in range(len(rows)+1): line(x, y-i*h, x+W, y-i*h, "TEXT")
    cx = x
    for j, w in enumerate(ws + [0]):
        line(cx, y, cx, y-len(rows)*h, "TEXT")
        if j < len(ws):
            for i, r in enumerate(rows): text(str(r[j]), cx+100, y-(i+.5)*h, 140, al=A.MIDDLE_LEFT)
        cx += w
f = lambda a: ("%.2f" % (a/1e6), "%.0f" % (a/92903.04))
AR = [("DESCRIPTION", "sq.m", "sq.ft"), ("GROUND FLOOR", *f(foot_g.area)), ("FIRST FLOOR", *f(foot_f.area)),
      ("TOTAL HOUSE", *f(foot_g.area+foot_f.area)), ("CAR PORCH (EXTRA)", *f(3600*5000)), ("SIT-OUT (EXTRA)", *f(5000*1700)),
      ("REAR BALCONY (EXTRA)", *f(5000*1775)), ("BALCONY ABOVE PORCH (EXTRA)", *f(3600*5000)),
      ("REAR COURTYARD (OPEN)", *f(5000*3900)), ("FRONT COURT INCL. SIT-OUT (OPEN)", *f(5000*3000))]
table(0, 0, [4300, 1100, 1100], AR, "AREA STATEMENT")
SZ = {"D1": ("MAIN DOOR", "120 x 240"), "D2": ("DOOR", "90 x 210"), "D3": ("BATH / STORE DOOR", "75 x 210"),
      "SD1": ("GLASS SLIDING DOOR", "380 x 240"), "SD2": ("GLASS SLIDING DOOR", "220 x 240"), "FG": ("FIXED GLASS", "120 x 240"),
      "W1": ("WINDOW 4-PANEL", "240 x 150"), "W2": ("WINDOW 3-PANEL", "180 x 150"), "W3": ("WINDOW 3-PANEL", "150 x 150"),
      "W4": ("WINDOW 2-PANEL", "120 x 150"), "W5": ("STAIR WINDOW", "100 x 150"), "V": ("VENTILATOR", "60 x 60")}
assert set(SZ) == set(SCHED), set(SZ) ^ set(SCHED)
table(7200, 0, [700, 2900, 1600, 800], [("TAG", "TYPE", "SIZE cm", "NOS")] + [(k, *SZ[k], SCHED[k]) for k in SZ], "DOOR / WINDOW SCHEDULE")
for i, s in enumerate(["GENERAL NOTES", "1. DRAWN 1:1 IN mm. DIMENSIONS SHOWN IN cm.",
    "2. OUTER / MAIN WALLS 20 cm, PARTITIONS 10 cm (UNPLASTERED).", "3. FLOOR HEIGHT 315 cm. STAIR: 18 RISERS 17.5 cm, TREAD 25 cm.",
    "4. LOUNGE REAR WALL RESTS ON A 5 m SPAN BEAM OVER THE DINING.",
    "    OTHER FIRST FLOOR OUTER WALLS SIT ON GROUND FLOOR WALL LINES.",
    "5. PRELIMINARY DESIGN - NOT FOR CONSTRUCTION. STRUCTURE,", "    SETBACKS AND PERMIT TO BE CHECKED BY A LICENSED ENGINEER."]):
    text(s, 0, -4900-i*330, 220 if i == 0 else 140, al=A.MIDDLE_LEFT)

# LibreDWG cannot read rotated MTEXT: use plain TEXT inside the dimension blocks
for b in doc.blocks:
    if b.name.startswith("*D"):
        for t in list(b.query("MTEXT")):
            b.add_text(t.plain_text(), height=t.dxf.char_height, rotation=t.get_rotation(),
                       dxfattribs={"layer": "DIM", "color": 1, "style": "PLAN"}).set_placement(t.dxf.insert, align=A.MIDDLE_CENTER)
            b.delete_entity(t)
doc.header["$DIMSTYLE"] = "PLAN-CM"
print("GF sqft", foot_g.area/92903.04, "FF sqft", foot_f.area/92903.04, SCHED)
print("audit errors:", len(doc.audit().errors))
doc.saveas(sys.argv[1])
if len(sys.argv) > 2:  # wall / opening geometry for the 3D model
    import json
    json.dump({k: {"walls": [w.bounds for w in f_.walls], "items": f_.items} for k, f_ in (("G", G), ("F", F))}, open(sys.argv[2], "w"))
