"""Interior theme: teak veneer, oxide-red mouldings and turned spindles, folk line art, gold lotus walls, brass and wire lanterns.
Same convention as furniture.py: item centred on x=0, back on y=0, front faces -Y, floor at z=0."""
import math, numpy as np
from shapely.geometry import Polygon, LineString, box as B
from shapely.ops import unary_union
from geo import *
import furniture as F
RED, VN, TK, BR = 'Oxide red', 'Oak veneer', 'Teak honey', 'Brass'
TEX = [('Oak veneer', 'veneer', 1.6, 1.0), ('Teak honey', 'teak_honey', 1.4, .5), ('Limewash', 'limewash', 2.6, 2.6), ('Grasscloth', 'grasscloth', 1.4, .9), ('Floor greige', 'floor_greige', 1.2, 1.2), ('Fabric boucle', 'boucle', .5, .5),
    ('Check wall', 'check_wall', 1.2, 1.2), ('Fabric denim check', 'check_denim', .55, .55), ('Fabric ink check', 'check_ink', .5, .5), ('Tile block print', 'tile_block', .8, .8), ('Rug block print', 'rug_block', 1, 1),
    ('Mural botanical', 'mural_botanical', 1, 1), ('Gold lotus wide', 'gold_lotus_wide', 1, 1), ('Gold lotus tall', 'gold_lotus_tall', 1, 1), ('Fabric procession', 'procession', 1.86, .765), ('Peacock line art', 'peacock_wall', 1, 1),
    ('Textile temple', 'textile_temple', 1, 1), ('Textile patch', 'textile_patch', 1, 1), ('Textile lotus', 'textile_lotus', 1, 1), ('Kids blind', 'kid_blind', 1, 1)]+[('Medallion '+n, 'med_'+n, 1, 1) for n in ('peacock', 'sparrow', 'elephant', 'fish', 'lotus', 'parrot')]
COL = {'Oxide red': (134, 52, 38), 'Laminate teal': (30, 88, 92), 'Panel sage': (170, 184, 157), 'Fabric navy': (38, 56, 84), 'Fabric leaf green': (92, 124, 92), 'Fabric denim': (62, 92, 122), 'Rug grey': (150, 154, 166), 'Laminate ivory': (238, 232, 220), 'Wall oxide': (92, 38, 30)}
MED = ['Medallion '+n for n in ('peacock', 'sparrow', 'elephant', 'lotus', 'parrot', 'fish')]
def quad(g, x0, z0, x1, z1, y, m): g.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], m, stretch=True)
def flat(g, P, y0, y1, m, side=None):
    """polygon drawn in the wall plane (x, z), from depth y0 to y1 towards the room"""
    with g.push(rx(90)): g.prism(P, y0, y1, m, side=side)
def soft(g, n0):
    for i in range(n0, len(g.f)):
        t = g.f[i]
        if len(t[1]) == 4: g.f[i] = t[:3]+(True,)+t[4:]
def arc(cx, cz, r, a0, a1, n=8, k=1): return [(cx+r*math.cos(math.radians(a0+(a1-a0)*i/n)), cz+k*r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def crown(w):
    """right half of a cusped Indian arch, from its shoulder up to the tip; origin at shoulder height"""
    a = w/2; p = [(a, 0), (a*.88, 0)]+arc(a*.62, .02*w, a*.26, 0, 90, 7, 1.1)[1:]+arc(a*.34, .165*w, a*.24, 5, 90, 7, 1.0)[1:]
    x0, z0 = p[-1]; return p+[(x0*(1-t)**1.35, z0+.15*w*t**1.6) for t in np.linspace(.15, 1, 8)]
def arch(w, h):
    c = crown(w); top = c[-1][1]; r = [(x, z+h-top) for x, z in c]; return Polygon([(-w/2, 0), (w/2, 0)]+r+[(-x, z) for x, z in r[-2::-1]]).buffer(0)
def moulding(g, P, t=.022, y=0, m=RED):
    """two-step profile along the outline of P (polygon) or along a line"""
    e = P.exterior if P.geom_type == 'Polygon' else P
    flat(g, e.buffer(t, join_style=2), y, y+.022, m); flat(g, e.buffer(t*.5, join_style=2), y+.0225, y+.034, m)
BULB = [(.0, .55), (.03, .75), (.055, .75), (.07, .5), (.20, 1.0), (.33, .5), (.35, .8), (.38, .8), (.40, .45), (.5, .92)]
def spindle(g, x, y, z0, z1, r, m=RED, n=1):
    """turned baluster made of n repeats"""
    pr = []; L = (z1-z0)/n; one = BULB+[(1-t, q) for t, q in BULB[-2::-1]]
    for i in range(n): pr += [(r*q, z0+L*(i+t)) for t, q in one if not (i and t == 0)]
    g.lathe(x, y, pr, m, 18)
def totem(g, h, r=.065, m=RED):
    """tall tapered turned post, floor to ceiling"""
    p = [(1, 0), (1, .02), (.82, .06), (.74, .26), (.50, .40), (.42, .435), (.95, .475), (.42, .515), (.42, .525), (1.08, .575), (.42, .625), (.42, .635), (.9, .672), (.40, .71), (.40, .72), (.68, .745), (.36, .77), (.34, .80), (.24, 1)]
    g.lathe(0, -r-.004, [(r*q, h*t) for q, t in p], m, 24)
def veneer(g, w, h, cuts=(), rows=(.62, 2.12), cols=6, seed=1):
    """full wall in grooved veneer; cuts are (x0, x1, z1) openings"""
    r = np.random.default_rng(seed); xs = [-w/2]
    for q in np.linspace(0, 1, cols+1)[1:-1]: xs.append(-w/2+w*q+r.uniform(-.09, .09)*w/cols)
    xs.append(w/2); hole = unary_union([B(a, -.01, b, z) for a, b, z in cuts]) if cuts else Polygon()
    flat(g, B(-w/2, 0, w/2, h).difference(hole), 0, .010, 'Walnut')
    zs = [0, *rows, h]
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            p = B(a+.003, c+.003, b-.003, d-.003).difference(hole)
            for q in getattr(p, 'geoms', [p]):
                if q.area > .002: flat(g, q, .0105, .026, VN)
def medallions(g, xs, z, s=.32, first=0):
    for i, x in enumerate(xs):
        g.box(x-s/2, -.018, z-s/2, x+s/2, 0, z+s/2, RED); quad(g, x-s/2, z-s/2, x+s/2, z+s/2, -.0185, MED[(i+first) % 6])
def framed(g, w, h, m, fr=TK, t=.03):
    P = B(-w/2, -h/2, w/2, h/2); flat(g, P.difference(P.buffer(-t, join_style=2)), 0, .035, fr); quad(g, -w/2+t, -h/2+t, w/2-t, h/2-t, -.012, m)
    g.face([(-w/2+t, -.001, -h/2+t), (-w/2+t, -.001, h/2-t), (w/2-t, -.001, h/2-t), (w/2-t, -.001, -h/2+t)], TK)
def throne(g, s=.3):
    """antique brass prabhavali: beaded arch on two posts"""
    P = [(-s*.42, -s*.55), (-s*.42, 0)]+[(-x, z) for x, z in arc(0, 0, s*.42, 0, 180, 14)[::1]][::1]+[(s*.42, -s*.55)]
    P = [(-s*.42, -s*.55)]+arc(0, 0, s*.42, 180, 0, 16)+[(s*.42, -s*.55)]
    flat(g, LineString(P).buffer(s*.09), .004, .03, BR); flat(g, LineString(P).buffer(s*.045), .0305, .042, BR)
    for x, z in arc(0, 0, s*.60, 200, -20, 14): F.disc(g, x, -.004, z, s*.055, BR, .02, 10)
    for q in (-1, 1): flat(g, B(q*s*.42-s*.14, -s*.68, q*s*.42+s*.14, -s*.55), .004, .045, BR)
    F.disc(g, 0, -.004, s*.70, s*.12, BR, .035, 14)
def bracket(g, h=1.1, w=.17):
    """carved teak bracket: stem, two scrolls, rows of beads"""
    g.box(-w/2, -.05, -h/2, w/2, 0, h/2, TK)
    for q in (-1, 1):
        for i, r in enumerate((.075, .055, .034, .016)): F.disc(g, 0, -.05-i*.012, q*(h/2-.12), r, TK, .0125, 20)
        g.box(-w/2-.015, -.075, q*(h/2+.012)-.012, w/2+.015, 0, q*(h/2+.012)+.012, TK)
    n = 11
    for i in range(n):
        z = -h/2+.26+i*(h-.52)/(n-1)
        for x in (-.05, .05): F.disc(g, x, -.0505, z, .016, TK, .014, 10)
        g.box(-.022, -.066, z-.014, .022, -.0505, z+.014, TK)
def limegrid(g, w, z0, z1, xs, zs):
    for x in xs: g.box(x-.003, -.004, z0, x+.003, 0, z1, 'Walnut')
    for z in zs: g.box(-w/2, -.004, z-.003, w/2, 0, z+.003, 'Walnut')
def gallery(g):
    """stair wall composition: temple-border cloth with brass throne, carved bracket, two framed cloths"""
    with g.push(tr(-.62, 0, .32)):
        framed(g, 1.25, .33, 'Textile temple')
        with g.push(tr(.28, -.036, .03)): F.disc(g, 0, 0, 0, .19, 'Panel sage', .012, 32); g.push(tr(0, -.012, -.01)); throne(g, .22); g.pop()
    with g.push(tr(.20, 0, 0)): bracket(g, 1.15)
    with g.push(tr(.66, 0, .10)): framed(g, .50, .64, 'Textile lotus')
    with g.push(tr(-.42, 0, -.24)): framed(g, .72, .50, 'Textile patch')
def lantern(g, z, r=.17, h=.46, up='Black steel', dn=BR, n=12):
    """double-cone lantern of crossing wires, top at z"""
    zm = z-h*.46; zb = z-h
    for (r0, z0, r1, z1, m) in ((.018, z, r, zm, up), (r, zm, .012, zb, dn)):
        for i in range(n):
            for s in (-1, 1):
                a = 2*math.pi*i/n; ps = []
                for t in np.linspace(0, 1, 5): q = r0+(r1-r0)*t+math.sin(math.pi*t)*r*.10; b = a+s*t*1.0; ps.append((q*math.cos(b), q*math.sin(b), z0+(z1-z0)*t))
                for p, q in zip(ps, ps[1:]): g.rod(p, q, .0022, m, 3)
    n0 = len(g.f)
    for i in range(24): a, b = 2*math.pi*i/24, 2*math.pi*(i+1)/24; g.rod((r*math.cos(a), r*math.sin(a), zm), (r*math.cos(b), r*math.sin(b), zm), .005, BR, 4)
    g.lathe(0, 0, [(.02, z-.02), (.028, z+.02), (.006, z+.05)], BR, 12); g.lathe(0, 0, [(.004, zb-.05), (.022, zb+.02)], dn, 12); g.cyl(0, 0, zb+.05, z-.05, .012, 'LED warm', 10)
def cluster(g, L):
    """lanterns at (x, y, drop, how many on one cord)"""
    for x, y, d, k in L:
        with g.push(tr(x, y, 0)):
            g.cyl(0, 0, -d, 0, .003, 'Black matt', 5); g.cyl(0, 0, -.02, -.0005, .035, BR, 14)
            for i in range(k): lantern(g, -d-i*.47, .17 if k > 1 else .15)
def swivel(g):
    """tub chair, tan leather shell with boucle lining, faces -y"""
    out = Polygon(arc(0, 0, .40, 0, 360, 40)[:-1]); inn = Polygon(arc(0, -.02, .285, 0, 360, 40)[:-1]); mid = Polygon(arc(0, -.01, .345, 0, 360, 40)[:-1]); front = Polygon([(0, -.05), (-.62, -.62), (.62, -.62)])
    n0 = len(g.f); g.prism(out.difference(mid).difference(front), .24, .70, 'Leather tan'); g.prism(mid.difference(inn).difference(front), .24, .72, 'Fabric boucle'); g.prism(out, .20, .2395, 'Leather tan'); g.prism(Polygon(arc(0, 0, .27, 0, 360, 36)[:-1]), .0, .1995, 'Leather tan')
    for i in range(n0, len(g.f)):  # back higher than the arms
        P = g.f[i][1]; k = P[:, 2] > .6; P[k, 2] += .16*(P[k, 1]+.05)
    soft(g, n0); g.rbox(-.27, -.36, .24, .27, .20, .43, .10, 'Fabric boucle'); F.pillow(g, 0, .10, .43, .38, .32, 'Fabric leaf green', t=.12, tilt=74)
def pedestal(g, r=.20, h=.52):
    g.lathe(0, 0, [(r*.6, 0), (r*.62, .015), (r*.22, h*.55), (r*.20, h*.72), (r*.34, h-.03)], TK, 26); g.cyl(0, 0, h-.03, h, r, 'Marble white', 32)
    g.box(-.10, -.07, h+.0005, .08, .07, h+.03, 'Fabric navy'); g.box(-.09, -.06, h+.0305, .07, .06, h+.05, 'Fabric white'); g.lathe(.0, 0, [(.03, h+.0505), (.045, h+.09), (.012, h+.15), (.02, h+.19)], BR, 14)
def rounded(w, h, r): return B(-w/2+r, r, w/2-r, h-r).buffer(r)
def bedbase(g, w, l, sheet, throw, cushions, frame=TK, floating=None):
    m = floating or frame
    g.box(-w/2-.05, -l, .14, w/2+.05, -.06, .33, m); g.box(-w/2+.10, -l+.14, 0, w/2-.10, -.2, .1395, TK)
    if floating: g.box(-w/2-.055, -l-.005, .3305, w/2+.055, -.06, .345, TK)
    g.rbox(-w/2+.01, -l+.03, .345, w/2-.01, -.08, .53, .06, 'Fabric white'); g.rbox(-w/2-.025, -l-.005, .33, w/2+.025, -.72, .575, .06, sheet); g.rbox(-w/2-.03, -.88, .34, w/2+.03, -.62, .592, .05, 'Fabric white')
    if throw:  # laid across the foot, longer on one side
        g.rbox(-w/2-.04, -l+.10, .22, w/2+.04, -l+.72, .592, .05, throw)
        for i in range(24): x = -w/2-.045; y = -l+.12+i*.025; g.rod((x, y, .23), (x-.004, y, .15), .004, throw, 4)
    for s in (-1, 1): F.pillow(g, s*w/4, -.40, .56, w/2-.12, .44, 'Fabric white', t=.17, tilt=60)
    for x, y, a, b, m, t in cushions: F.pillow(g, x, y, .585, a, b, m, t=.13, tilt=t)
def suite_wall(g, w=2.74):
    """botanical mural, red moulding with stepped corner, cusped mirror and spindle; mirror on the +x side"""
    z0, z1 = .16, 2.30; xm = w/2-.62; X0, X1 = -w/2+.03, w/2-.05
    quad(g, X0, z0, xm-.02, z1, -.004, 'Mural botanical')
    c = [(X1-.01-.30+x*1.0, z) for x, z in ()]
    step = [(xm+.10, z1), (xm+.12, z1-.05)]+arc(xm+.27, z1-.07, .13, 170, 270, 6)[1:]+arc(xm+.27, z1-.32, .12, 90, 0, 6)[1:]+arc(xm+.51, z1-.34, .12, 180, 270, 6)[1:]+[(X1, z1-.46), (X1, 1.60)]
    moulding(g, LineString([(X1, .62), (X1, .50), (X1-.05, .46), (X1-.05, z0), (X0, z0), (X0, z1)]+step), .022)
    with g.push(tr(X1, -.020, 0)): spindle(g, 0, 0, .62, 1.60, .036, RED, 3)
    M = arch(.46, 1.72)
    with g.push(tr(xm+.25, 0, z0+.05)):
        flat(g, M, .004, .012, 'Mirror', side=RED); moulding(g, M, .026, .003)
    moulding(g, LineString([(xm-.02, z0), (xm-.02, z1)]), .012)
def suite_bed(g):
    w = 1.7; P = rounded(1.86, .92, .20)
    with g.push(tr(0, 0, .34)):
        flat(g, P, .03, .10, 'Fabric procession'); flat(g, P.buffer(.028).difference(P.buffer(-.004)), .02, .112, RED)
        for s in (-1, 1):
            for k in range(8): g.lathe(s*.955, -.066, [(.0, .20+k*.062), (.026, .231+k*.062), (.0, .262+k*.062)], RED, 10)
    with g.push(tr(0, -.05)): bedbase(g, w, 1.98, 'Fabric cream', 'Fabric leaf green', [(-.38, -.62, .50, .40, 'Fabric cream', 58), (.38, -.62, .50, .40, 'Fabric rust', 58), (0, -.78, .52, .30, 'Fabric leaf green', 50)])
def ledge(g): g.box(-.10, -.34, .42, .10, 0, .47, TK); g.lathe(0, -.17, [(.045, .4705), (.06, .53), (.02, .62), (.028, .66)], 'Ceramic green', 14)
def jharokha(g, w=2.5, h=2.2):
    """three cusped arches in red moulding; the middle one carries the peacock"""
    a = 1.24; P = arch(a, h)
    flat(g, P, .0, .006, 'Panel sage'); moulding(g, P, .024, .004)
    zp = 1.10; k = .50; quad(g, -k, zp, k, zp+.72, -.0066, 'Peacock line art')
    for s in (-1, 1):
        with g.push(tr(s*(a/2+.34), 0, 0)): Q = arch(.58, h*.82); flat(g, Q, 0, .006, 'Limewash'); moulding(g, Q, .018, .004)
        spindle(g, s*(a/2+.025), -.03, .08, h*.60, .028, RED, 4)
def bed2(g):
    w = 1.5
    for i in range(3): q = .56; g.rbox(-.84+i*q+.004, -.10, .34, -.84+(i+1)*q-.004, -.03, .98, .03, 'Fabric leaf green', rzv=.03)
    g.box(-.88, -.12, .985, .88, -.02, 1.02, TK)
    for s in (-1, 1): g.lathe(s*.88, -.07, [(.03, 0), (.03, .30), (.018, .34), (.034, .50), (.018, .66), (.030, .80), (.020, .96), (.036, 1.04), (.0, 1.12)], TK, 18)
    with g.push(tr(0, -.05)): bedbase(g, w, 1.95, 'Fabric white', 'Fabric rust', [(-.34, -.62, .46, .40, 'Fabric leaf green', 58), (.34, -.62, .46, .40, 'Fabric leaf green', 58), (0, -.78, .50, .30, 'Fabric rust', 50)])
def bobbin(g, w, z, y=-.13):
    g.box(-w/2, y-.03, z-.035, w/2, y+.03, z-.018, TK); g.box(-w/2, y-.03, z+.018, w/2, y+.03, z+.035, TK); n = int(w/.055)
    for i in range(n): x = -w/2+(i+.5)*w/n; g.lathe(x, y, [(.004, z-.018), (.021, z), (.004, z+.018)], TK, 8)
def kids_wall(g, w): 
    bobbin(g, w, 1.16)
    for a in np.linspace(-w/2+.08, w/2-.08, 4): g.box(a-.02, -.10, 1.135, a+.02, 0, 1.185, TK)
def bed3(g):
    g.box(-.92, -.10, .36, .92, -.02, 1.12, 'Fabric denim check'); g.box(-.92, -.10, 1.20, .92, -.02, 1.34, 'Fabric denim check')
    with g.push(tr(0, -.04)): bedbase(g, 1.5, 1.95, 'Fabric boucle light', 'Fabric cream', [(-.36, -.62, .46, .40, 'Fabric denim', 58), (.34, -.66, .52, .36, 'Fabric stripe', 54), (0, -.80, .40, .26, 'Fabric cream', 50)], floating='Fabric denim')
def bed4(g):
    w = 1.6; P = rounded(1.84, .72, .10)
    with g.push(tr(0, 0, .34)): flat(g, P, .03, .10, 'Fabric ink check'); flat(g, P.buffer(.03).difference(P.buffer(-.004)), .02, .112, TK)
    with g.push(tr(0, -.05)): bedbase(g, w, 1.95, 'Fabric white', 'Fabric mustard', [(-.38, -.62, .48, .40, 'Fabric ink check', 58), (.38, -.62, .48, .40, 'Fabric ink check', 58), (0, -.78, .52, .30, 'Fabric mustard', 50)])
def floatstand(g, w=.40):
    g.box(-w/2, -.36, .34, w/2, 0, .50, TK); g.box(-w/2+.01, -.374, .35, w/2-.01, -.3605, .49, TK); F.disc(g, 0, -.3745, .42, .014, BR, .02, 12); F.lamp_table_at(g, 0, -.18, .50)
def goldwall(g, w, h, m, t=.035): 
    P = B(-w/2, 0, w/2, h); quad(g, -w/2+t, t, w/2-t, h-t, -.012, m); flat(g, P.difference(P.buffer(-t, join_style=2)), 0, .032, TK); flat(g, P.buffer(-t, join_style=2).difference(P.buffer(-t-.012, join_style=2)), .0, .02, BR)
def pooja(g, w=1.56, h=2.62):
    goldwall(g, w, h, 'Gold lotus tall'); g.box(-.66, -.44, 0, .66, -.0325, .50, TK, top='Marble white')
    for i in range(3):
        x = -.44+i*.44; g.box(x-.21, -.456, .04, x+.21, -.4405, .46, TK); F.disc(g, x, -.4565, .25, .13, TK, .012, 28); F.disc(g, x, -.4685, .25, .07, BR, .008, 20)
    for s in (-1, 1): g.box(s*.58-.05, -.42, .5005, s*.58+.05, -.32, .56, RED); spindle(g, s*.58, -.37, .56, 1.95, .045, RED, 3); g.box(s*.58-.05, -.42, 1.95, s*.58+.05, -.32, 2.0, RED)
    P = B(-.68, 0, .68, .46).difference(affinity_shift(arch(1.02, .56), -.18))
    with g.push(tr(0, -.35, 1.80)): flat(g, P.difference(B(-.7, -.01, .7, .195).difference(B(-.7, -.01, -.51, .195).union(B(.51, -.01, .7, .195)))), 0, .035, TK)
    g.box(-.74, -.44, 2.265, .74, -.0325, 2.31, TK); n = 20
    for i in range(n): g.lathe(-.70+i*1.40/(n-1), -.40, [(.0, 2.215), (.022, 2.24), (.0, 2.264)], BR, 8)
    g.lathe(0, -.22, [(.17, .5005), (.17, .54), (.12, .57), (.13, .62)], BR, 24)
    with g.push(tr(0, -.12, .815)): throne(g, .46)
    g.lathe(0, -.22, [(.10, .6205), (.11, .68), (.055, .72), (.085, .82), (.05, .92), (.06, .98), (.02, 1.04), (.0, 1.09)], BR, 18)
    for x in (-.40, .40):
        with g.push(tr(x, -.24, .50)): F.vilakku(g, .46)
    for i in range(7): x = -.45+i*.15; zt = 1.99 if abs(x) > .3 else 2.12; g.rod((x, -.30, 2.26), (x, -.30, zt), .002, BR, 4); g.lathe(x, -.30, [(.028, zt-.05), (.020, zt-.015), (.006, zt)], BR, 10)
def affinity_shift(P, dz):
    from shapely import affinity; return affinity.translate(P, 0, dz)
def archmirror(g, w=.52, h=.84, z=1.02):
    P = arch(w, h)
    with g.push(tr(0, 0, z)): flat(g, P.buffer(.05), .0, .006, 'LED warm'); flat(g, P, .0065, .014, 'Mirror', side=RED); moulding(g, P, .020, .007)
def kidblind(g, w, z0, z1):
    n = 4; h = (z1-z0)/n
    for i in range(n): g.box(-w/2, -.03-.006*(n-1-i), z0+i*h, w/2, -.006, z0+(i+1)*h-.002, 'Fabric cream')
    quad(g, -w/2, z0, w/2, z1, -.052, 'Kids blind')
def casing(g, w, z0, z1, t=.07):
    P = B(-w/2-t, z0-t, w/2+t, z1+t); flat(g, P.difference(B(-w/2, z0, w/2, z1)), 0, .03, TK)
def roundrug(g, r):
    for q, m, z in ((r, 'Fabric navy', .008), (r-.05, 'Rug grey', .0085), (r-.11, 'Laminate teal', .009), (r-.14, 'Rug grey', .0095)): g.cyl(0, 0, .0005, z, q, m, 56)
def coffer(g, w, d):
    """veneer ceiling panel with grooves and a beaded teak border; hangs down from z=0"""
    n = max(3, round(d/.36)); q = d/n
    for i in range(n): g.box(-w/2, -d/2+i*q+.004, -.022, w/2, -d/2+(i+1)*q-.004, -.002, VN)
    for a, b, ax in ((w, d/2, 0), (w, -d/2, 0), (d, w/2, 1), (d, -w/2, 1)):
        g.box(*((-a/2, b-.035, -.05, a/2, b+.035, -.0225) if ax == 0 else (b-.035, -a/2, -.05, b+.035, a/2, -.0225)), TK); k = int(a/.09)
        for i in range(k): u = -a/2+(i+.5)*a/k; g.lathe(*((u, b) if ax == 0 else (b, u)), [(.0, -.066), (.022, -.0505)], TK, 8)
