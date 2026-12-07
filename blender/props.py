"""Farm structures and everything you can interact with."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *
import beets

import beetlib
from mathutils import noise as _nz

WOOD, WOODL, WOODD, STEEL, STEELD = 'a8703c', 'c99a5f', '6b4527', 'a9b0ba', '4b515b'
BEET, TEAL, CREAM, BRASS, DARK = 'a3205a', '22a79b', 'efe0c0', 'd9a441', '2b2d35'
RED, WHITE, STONE, STONEL, HAY = 'b5342c', 'efe6d2', '9c978c', 'c4beb0', 'dcb868'
# warmer, less grey stone and iron so nothing reads as a flat neutral
STONE, STONEL, STONED = '9a9283', 'c9bfa9', '756d62'
STEEL, STEELD, IRON = 'a7b0b8', '4a505c', '3b3f4a'
MOSS, MOSSL, GRIME = '4d6626', '6f8a34', '4a3b2c'

SKIP = {'Emit', 'Glass', 'Water2', 'Water', 'Vortex', 'Screen', 'Leaves'}


def _sm(t):
    t = max(0., min(1., t))
    return t * t * (3 - 2 * t)


class Model(beetlib.Model):
    """beetlib.Model plus a colour grade applied after the AO bake: darker toward the ground, a little lighter on
    top, warm grime in the crevices the AO found, slow tint drift so big parts aren't one flat colour, and moss
    creeping up stone and wood that stands on the ground outdoors."""

    def __init__(self, name, folder='Props', ao=0.75, aodist=1.0, angle=60, ground=None, fade=None, dark=.74, top=.07,
                 grime=.42, drift=.07, dscale=1.6, moss=0., mossh=.35, seed=0):
        super().__init__(name, folder, ao, aodist, angle)
        self.g = dict(ground=ground, fade=fade, dark=dark, top=top, grime=grime, drift=drift, dscale=dscale, moss=moss, mossh=mossh,
                      seed=seed or sum(map(ord, name)))

    def _bake_ao(self):
        super()._bake_ao()
        g = self.g
        ys = [v.co.y for p in self.parts for v in p.bm.verts]
        if not ys: return
        y0 = g['ground'] if g['ground'] is not None else min(ys)
        H = max(1e-3, max(ys) - y0)
        fade = g['fade'] or min(.6, H * .4)
        off = Vector((g['seed'] * .37 % 11, g['seed'] * .13 % 7, g['seed'] * .71 % 5))
        gr = hexc(GRIME)
        mo, ml = hexc(MOSS), hexc(MOSSL)
        for p in self.parts:
            skip = {i for i, m in enumerate(p.mats) if m in SKIP}
            rocky = {i for i, m in enumerate(p.mats) if m in ('Rock', 'Wood', 'Bark', 'Hay')}
            for f in p.bm.faces:
                if f.material_index in skip: continue
                for l in f.loops:
                    c = l[p.col]; ao = c[3]; q = l.vert.co
                    rgb = Vector(c[:3])
                    h = q.y - y0
                    k = g['dark'] + (1 - g['dark']) * _sm(h / fade)
                    k *= 1 + g['top'] * _sm(h / H)
                    rgb *= k
                    d = _nz.noise((q + off) * g['dscale'])
                    rgb *= 1 + d * g['drift']
                    rgb = Vector((rgb.x * (1 + d * .025), rgb.y, rgb.z * (1 - d * .03)))
                    gm = max(0., min(1., (1 - ao) * 1.6)) * g['grime']
                    rgb = rgb.lerp(Vector(gr) * (rgb.length / 1.0 + .25), gm * .55)
                    if g['moss'] and f.material_index in rocky and h < g['mossh'] * 2:
                        n = l.vert.normal
                        mz = _nz.noise((q + off) * 4.0) * .5 + .5
                        mk = _sm((g['mossh'] - h) / g['mossh'] + (mz - .5) * 1.2) * _sm((n.y + .35) / .7) * _sm((mz - .42) / .22) * g['moss'] * .8
                        rgb = rgb.lerp(Vector(mixc(mo, ml, mz)) * (.8 + .4 * ao), mk)
                    l[p.col] = (min(1, rgb.x), min(1, rgb.y), min(1, rgb.z), ao)


def surf(m, x, y, z0=3.0, d=(0, 0, -1)):
    """Where a ray from (x, y, z0) along d first meets what the model has built so far (to seat details on blends)."""
    from mathutils.bvhtree import BVHTree
    bm = m.parts[0].bm
    bm.verts.ensure_lookup_table()
    hit = BVHTree.FromBMesh(bm).ray_cast(Vector((x, y, z0)), Vector(d))[0]
    return hit.z if hit else None


def tone(a, b, t):
    return mixc(hexc(a) if isinstance(a, str) else a, hexc(b) if isinstance(b, str) else b, t)


def stud(p, pos, r=.014, color=IRON, mat='Metal', face='z', h=.5, seg=8):
    """A domed nail or rivet head. face is the axis it points along: x, -x, y, z, -z."""
    rot = {'z': (90, 0, 0), '-z': (-90, 0, 0), 'x': (0, 0, -90), '-x': (0, 0, 90), 'y': (0, 0, 0), '-y': (180, 0, 0)}[face] if isinstance(face, str) else face
    p.lathe([(r * .9, -r * .35), (r, 0), (r, r * .12), (r * .78, r * h * .75), (r * .4, r * h), (0, r * h * 1.05)], color, mat, pos, rot, seg=seg, exact=True, vary=.03)


def arcstones(p, R0, R1, n, y, h, seed, gap=.035, bevel=.028, cols=(STONE, STONEL), tilt=.02, mat='Rock', a0=0, span=math.tau):
    """A ring of cut stones laid round a circle, each an annular sector with chunky worn edges."""
    r = random.Random(seed)
    for i in range(n):
        a = a0 + (i + r.uniform(-.06, .06)) / n * span
        b = a + span / n - gap / ((R0 + R1) / 2)
        ro, ri = R1 * r.uniform(.97, 1.03), R0
        pts = [(math.cos(a + (b - a) * k / 3) * ro, -math.sin(a + (b - a) * k / 3) * ro) for k in range(4)]
        pts += [(math.cos(b - (b - a) * k / 2) * ri, -math.sin(b - (b - a) * k / 2) * ri) for k in range(3)]
        hh = h * r.uniform(.85, 1.12)
        p.prism(pts, hh, tone(cols[0], cols[1], r.random()), mat, (0, y + hh / 2 - h / 2 + r.uniform(-tilt, tilt), 0), (-90, 0, 0), bevel=bevel, vary=.06)


def planks_wall(p, w, h, th, color, at, rot=(0, 0, 0), pw=.42, holes=(), seed=0, gable=None, bev=.018):
    """Vertical-plank wall, centred in x, base at y=0, facing +Z, with rectangular holes."""
    r = random.Random(seed)
    n = max(1, round(w / pw))
    pw = w / n
    M = Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in rot], 'YXZ').to_matrix().to_4x4()
    for i in range(n):
        x = -w / 2 + (i + .5) * pw
        top = gable(x) if gable else h
        segs = [(0, top)]
        for hx, hy, hw, hh in holes:
            if abs(x - hx) < hw / 2:
                ns = []
                for a, b in segs:
                    if hy > a: ns.append((a, min(b, hy)))
                    if hy + hh < b: ns.append((max(a, hy + hh), b))
                segs = [s for s in ns if s[1] - s[0] > .05]
        for a, b in segs:
            p.box((pw * .985, b - a, th * r.uniform(.8, 1.1)), color, 'Wood', matrix=M @ Matrix.Translation((x, (a + b) / 2, r.uniform(-.012, .012))), bevel=bev, vary=.12, grain=1)


def crate(m, at=(0, 0, 0), full=True):
    """Slatted beet crate: corner posts, nailed slats with gaps, rope handles and a stencilled beet."""
    x, y, z = at
    W, H, D = .8, .44, .58
    r = random.Random(17)
    m.plank((W - .02, .03, D - .02), WOODD, (x, y + .015, z))
    for s in (-1, 1):
        for k in range(3):
            yy = y + .075 + k * .145
            m.plank((W - .02, .118, .028), tone(WOODL, 'd8b07a', r.random()), (x, yy, z + s * D / 2), (0, 0, r.uniform(-.6, .6)), bevel=.012, seg=2, grain=0)
            m.plank((.028, .118, D - .02), tone(WOODL, 'd8b07a', r.random()), (x + s * W / 2, yy, z), (r.uniform(-.6, .6), 0, 0), bevel=.012, seg=2, grain=2)
            for t in (-1, 1):
                stud(m, (x + t * (W / 2 - .04), yy, z + s * (D / 2 + .016)), .008, IRON, face='z' if s > 0 else '-z', seg=6)
        for t in (-1, 1): m.plank((.06, H, .06), WOOD, (x + s * (W / 2 - .04), y + H / 2, z + t * (D / 2 - .04)), bevel=.014, seg=2, grain=1)
        # rope handle through the end slats
        m.tube([(x + s * (W / 2 + .01), y + .37, z - .1), (x + s * (W / 2 + .045), y + .33, z - .05), (x + s * (W / 2 + .05), y + .32, z + .05), (x + s * (W / 2 + .01), y + .37, z + .1)], .012, 'b89a62', 'Cloth', 6, curve=2)
    # the farm's mark, stencilled on the front
    bt = [(math.cos(t) * .055 * (1 - .25 * math.sin(t)), -.01 + math.sin(t) * .06 - (.04 if math.sin(t) < -.5 else 0)) for t in [i / 14 * math.tau for i in range(14)]]
    m.prism(bt, .004, BEET, 'Paint', (x, y + .21, z + D / 2 + .016), bevel=0)
    for a_ in (-30, 0, 30): m.prism([(-.012, 0), (.012, 0), (0, .07)], .004, '3f8a2c', 'Paint', (x, y + .26, z + D / 2 + .017), (0, 0, a_), bevel=0)
    if full:
        r = random.Random(3)
        for ix in range(5):
            for iz in range(4):
                beets.bulb(m, 10, [(0, .09), (.1, .078), (.142, 0), (.1, -.12), (.02, -.24), (0, -.3)], exact=True, pos=(x - .28 + ix * .14 + r.uniform(-.02, .02), y + .4 + r.uniform(-.03, .04), z - .18 + iz * .12), rot=(r.uniform(50, 120), r.uniform(0, 360), 0), scale=(.72,) * 3, mat='Paint')
        for i in range(7): beets.leaf(m, r.uniform(0, 6.28), .9, .3, .13, 4, .6, (x + r.uniform(-.2, .2), y + .46, z + r.uniform(-.12, .12)), i, 'Leafy')


def build():
    # --- selling ---------------------------------------------------------
    def chute_base(m):
        """Cobbled ring round a raised stone collar, on dark grout. Outer radius 1.23 m, like the first game's."""
        m.lathe([(0, 0), (1.18, 0), (1.16, .05), (0, .05)], '5c5348', 'Rock', smooth=False)
        arcstones(m, .80, 1.22, 13, .10, .19, 11, gap=.05, bevel=.035)
        arcstones(m, .66, .82, 10, .16, .17, 12, gap=.04, bevel=.03, cols=(STONEL, 'ddd3bd'), a0=.3)
        for i in range(7):
            a = i * 2.39 + .4; R = 1.0 + (i % 3) * .07
            m.rock((.13, .07, .10), STONED, (math.cos(a) * R, .19, math.sin(a) * R), (0, i * 50, 0), cuts=6, seed=i + 30, sub=1, bevel=.012)

    m = Model('SellChute', 'Props', aodist=1, moss=.8, mossh=.22)
    chute_base(m)
    throat = hexc('0d1b20')
    def glaze(c, b):
        r = math.hypot(c.x, c.z)
        inside = c.y > .29 and r < .44 + max(0, c.y - .8) * .62
        if inside: return mixc(throat, mixc(b, hexc('1f8f86'), .4), _sm((c.y - .55) * 1.5))
        k = _sm((c.y - .2) / 1.0)
        return mixc(mixc(b, hexc('136f6b'), .45), mixc(b, hexc('5fd6c4'), .25), k)
    prof = [(.60, .16), (.63, .24), (.655, .40), (.64, .58), (.58, .76), (.53, .88), (.545, .98), (.62, 1.08), (.74, 1.16), (.86, 1.22), (.92, 1.26),
            (.91, 1.30), (.86, 1.31), (.76, 1.26), (.62, 1.16), (.52, 1.04), (.45, .88), (.42, .6), (.41, .3), (0, .3)]
    m.lathe(prof, TEAL, 'Glaze', seg=36, vary=0, colorfn=glaze, exact=True)
    # brass bands, rolled lip, riveted straps up the barrel
    for y, rr, t in ((.22, .628, .05), (.86, .548, .038)): m.torus(rr, t, BRASS, 'Metal', (0, y, 0), seg=36, rs=10, scale=(1, 1.25, 1), exact=True)
    m.torus(.905, .034, 'e8b850', 'Metal', (0, 1.285, 0), seg=44, rs=10, exact=True)
    for i in range(16):
        a = (i + .5) / 16 * math.tau; stud(m, (math.cos(a) * .676, .22, math.sin(a) * .676), .016, 'f5d27a', face=(90, 90 - math.degrees(a), 0))
    for i in range(6):
        a = (i + .5) / 6 * math.tau + .26; ca, sa = math.cos(a), math.sin(a)
        pts = [(ca * (rr + .012), y, sa * (rr + .012)) for rr, y in ((.635, .27), (.656, .42), (.642, .58), (.585, .74), (.55, .82))]
        m.tube(pts, .022, 'c99536', 'Metal', 8, flat=.45, curve=3)
        for rr, y in ((.658, .40), (.62, .66)): stud(m, (ca * (rr + .02), y, sa * (rr + .02)), .013, 'f5d27a', face=(90, 90 - math.degrees(a), 0))
    # enamel plaque on the front: SELL over a coin, with the old drop arrow
    m.prism([(-.21, -.15), (.21, -.15), (.24, -.12), (.24, .12), (.21, .15), (-.21, .15), (-.24, .12), (-.24, -.12)], .03, BRASS, 'Metal', (0, .52, .655), (-3, 0, 0), bevel=.012)
    m.prism([(-.19, -.13), (.19, -.13), (.215, -.105), (.215, .105), (.19, .13), (-.19, .13), (-.215, .105), (-.215, -.105)], .03, 'f6ead0', 'Paint', (0, .52, .668), (-3, 0, 0), bevel=.006)
    m.text('SELL', .13, 'a3205a', (0, .565, .686), (-3, 180, 0), .012)
    m.cyl(.045, .012, 'f2c230', 'Metal', (-.1, .465, .684), (87, 0, 0), seg=16, bevel=.004); m.cyl(.045, .012, 'f2c230', 'Metal', (.1, .465, .684), (87, 0, 0), seg=16, bevel=.004)
    m.prism([(0, .07), (.07, .0), (.025, .0), (.025, -.06), (-.025, -.06), (-.025, .0), (-.07, .0)][::-1], .016, '2a6f6a', 'Paint', (0, .462, .684), (-3, 0, 180), bevel=.005)
    for x in (-.2, .2):
        for y in (.41, .63): stud(m, (x, y, .676), .011, 'f5d27a', face='z')
    # a little service hatch on the back
    m.prism([(-.13, -.17), (.13, -.17), (.13, .12), (0, .19), (-.13, .12)], .025, '1d7a74', 'Glaze', (0, .45, -.652), (3, 0, 0), bevel=.01)
    for y in (.33, .57): m.box((.05, .035, .02), STEELD, 'Metal', (-.12, y, -.668), bevel=.006)
    m.cyl(.018, .03, BRASS, 'Metal', (.09, .45, -.67), (90, 0, 0), seg=12)

    m = Model('SellChuteLocked', 'Props', aodist=1, moss=.9, mossh=.22)
    chute_base(m)
    m.lathe([(.66, .24), (.64, .27), (0, .27)], '2a2420', 'Rock', smooth=False)
    r = random.Random(4)
    for i in range(5):
        L = 1.62 - abs(i - 2) * .26
        c_ = tone(WOODL, WOOD, r.random() * .5); x_ = r.uniform(-.03, .03); y_ = .2965 + r.uniform(0, .015) * .2; yaw, roll = r.uniform(-2, 2), r.uniform(-1.5, 1.5)
        m.plank((L, .055, .30), c_, (x_, y_, -.64 + i * .32), (0, yaw, roll), bevel=.018, seg=2)
        for s in (-1, 1):
            dx = s * (L / 2 - .08) - x_
            stud(m, (s * (L / 2 - .08), y_ + .0275 * math.cos(math.radians(roll)) + dx * math.cos(math.radians(yaw)) * math.sin(math.radians(roll)) - .001, -.64 + i * .32), .013, IRON, face='y')
    for k, a in enumerate((38, -38)):
        m.plank((1.62, .06, .16), tone(WOOD, WOODD, .3 * k), (0, .36 + k * .05, 0), (0, a, 0), bevel=.02, seg=2)
        for s in (-1, 1): stud(m, (s * .62 * math.cos(math.radians(a)), .39 + k * .05, -s * .62 * math.sin(math.radians(a))), .014, IRON, face='y')
    # an iron hasp across the boards, and the fat padlock that wants paying
    m.box((.09, .022, 1.1), IRON, 'Metal', (0, .45, 0), (0, 90, 0), bevel=.008)
    for x in (-.48, .48): stud(m, (x, .462, 0), .017, STEEL, face='y')
    m.torus(.05, .014, STEEL, 'Metal', (0, .46, 0), (0, 0, 0), seg=16, rs=8, arc=.5, scale=(1, 1, 1.2))
    m.torus(.085, .022, STEEL, 'Metal', (0, .60, .0), (90, 0, 0), seg=20, rs=8, arc=.5)
    m.box((.26, .22, .11), BRASS, 'Metal', (0, .55, 0), bevel=.04, seg=3)
    m.box((.21, .17, .115), 'f2c95a', 'Metal', (0, .55, 0), bevel=.03, seg=2)
    m.cyl(.024, .012, DARK, 'Rubber', (0, .565, .06), (90, 0, 0), seg=12); m.box((.013, .045, .01), DARK, 'Rubber', (0, .535, .06), bevel=0)

    m = Model('Crate', 'Props', aodist=.4); crate(m)

    # --- barriers ---------------------------------------------------------
    m = Model('StoneWall', 'Props', aodist=.4, moss=1, mossh=.35, dark=.7)
    r = random.Random(4)
    for row in range(2):
        x = -1.35 + row * .22
        while x < 1.2:
            w = r.uniform(.45, .8)
            c = tone(STONE, STONEL, r.random()) if r.random() < .75 else tone('8f8a80', 'a39478', r.random())
            m.rock((w * 1.08, .42 - row * .04, .64 - row * .07), c, (x + w / 2, .15 + row * .34, r.uniform(-.03, .03)), (r.uniform(-3, 3), r.uniform(-6, 6), r.uniform(-4, 4)), cuts=8, seed=int(x * 100) + row * 7, boxy=.85, sub=2, bevel=0, dissolve=18, keep=.86)
            x += w
    x = -1.34
    while x < 1.2:      # cap: flat coping stones lying across the top
        w = r.uniform(.42, .62)
        m.rock((w, .22, .58), tone(STONED, STONE, r.random()), (x + w / 2, .8, r.uniform(-.02, .02)), (r.uniform(-2, 2), r.uniform(-5, 5), r.uniform(-3, 3)), cuts=7, seed=int(x * 100) + 99, boxy=.9, sub=2, bevel=0, dissolve=20, keep=.88)
        x += w * .98

    # --- rewards and interactables ------------------------------------------
    m = Model('CoinPile', 'Props', aodist=.25, dark=.85, grime=.25)
    r = random.Random(2)
    def coin(p, pos, rot, c):
        M = Matrix.Translation(pos) @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X') @ Matrix.Rotation(math.radians(rot[2]), 4, 'Z')
        p.lathe([(0, .021), (.074, .021), (.08, .03), (.094, .03), (.1, .022), (.1, .006), (.094, 0), (0, 0)], c, 'Metal', seg=12, exact=True, smooth=True, vary=.04, matrix=M)
    m.ball(.3, 'd8962a', 'Metal', (0, -.035, 0), scale=(1.2, .38, 1.05), sub=2)
    hgt = lambda d: .13 * max(0, 1 - (d / .43) ** 2)
    for i in range(42):
        a, d = i * 2.39996 + r.uniform(-.2, .2), .42 * math.sqrt((i + .5) / 42) * r.uniform(.9, 1.05)
        x, z = math.cos(a) * d, math.sin(a) * d * .92
        y = hgt(d) + .004 + r.uniform(0, .012)
        slope = math.degrees(math.atan(.26 * d / .43 ** 2 * .75))
        coin(m, (x, y, z), (slope + r.uniform(-14, 14), math.degrees(math.atan2(x, z)) + r.uniform(-20, 20), r.uniform(-10, 10)), tone('f7c83a', 'e8a020', r.random() * .7))
    for k in range(5): coin(m, (.26 + r.uniform(-.006, .006), .012 + k * .022, -.16), (r.uniform(-3, 3), r.uniform(0, 90), r.uniform(-3, 3)), tone('f7c83a', 'ffdc6a', r.random()))
    coin(m, (-.36, .09, .1), (70, 30, 0), 'ffd65a')
    m.ball(.03, 'e0304a', 'Glaze', (-.1, .14, .05), scale=(1, .75, 1), sub=2); m.ball(.025, '3a7ae0', 'Glaze', (.12, .11, -.08), scale=(1, .75, 1), sub=2)

    # --- signage --------------------------------------------------------------
    def rrect(w, h, c):
        """Rounded-rectangle outline, corner radius c."""
        out = []
        for cx, cy, a0 in ((w / 2 - c, h / 2 - c, 0), (-w / 2 + c, h / 2 - c, 90), (-w / 2 + c, -h / 2 + c, 180), (w / 2 - c, -h / 2 + c, 270)):
            out += [(cx + c * math.cos(math.radians(a0 + k * 30)), cy + c * math.sin(math.radians(a0 + k * 30))) for k in range(4)]
        return out

    def sign(name, txt, sz=.2, w=1.9):
        """Two planks in a dark-stained frame, letters raised and painted. Abuts its neighbours on the Shed wall."""
        m = Model('Sign_' + name, 'Signs', aodist=.15, dark=1, top=0, grime=.3)
        r = random.Random(sum(map(ord, name)))
        m.prism(rrect(w, .44, .06), .045, '6b4226', 'Wood', (0, 0, -.005), bevel=.014)
        for k, y in enumerate((.088, -.088)):
            m.box((w - .1, .17, .03), tone('d9b27a', 'e6c48e', r.random()), 'Wood', (r.uniform(-.004, .004), y, .025), (0, 0, r.uniform(-.3, .3)), bevel=.01, seg=2, grain=0, vary=.04)
        m.text(txt, sz, '5a1f22', (0, -.006, .048), (0, 180, 0), .016)
        for sx in (-1, 1):
            for sy in (-1, 1): stud(m, (sx * (w / 2 - .055), sy * .155, .04), .014, IRON, face='z')
    for n, t in (('Pitchfork', 'PITCHFORK'), ('Rake', 'RAKE'), ('Vacuum', 'BEET VACUUM'), ('Launcher', 'BEET LAUNCHER'), ('Beacon', 'ROBO-BEACON'), ('Collection', 'FIGURINES'), ('Replant', 'RESCUE LOST BEETS'),
                 ('GustFan', 'GUST FAN'), ('MoleBot', 'MOLE BOT'), ('Scythe', 'SCYTHE'), ('Tractor', 'TRACTOR'), ('Seeds', 'GOLDEN SEEDS')): sign(n, t, .2 if len(t) < 14 else .17)
    for n, t in (('Meadow', 'MEADOW'), ('Maze', 'HAY MAZE'), ('Terraces', 'TERRACES'), ('Bluffs', 'SEA BLUFFS'), ('Barn', 'BARN'),
                 ('Prairie', 'PRAIRIE'), ('Orchard', 'ORCHARD'), ('Bog', 'THE BOG'), ('Ridge', 'RIDGE'), ('Beach', 'BEACH'), ('Peaks', 'PEAKS'), ('Canyon', 'CANYON')):
        m = Model('Post_' + n, 'Signs', aodist=.3, moss=.7, mossh=.3)
        r = random.Random(sum(map(ord, n)))
        m.box((.15, 1.98, .15), '8a5a34', 'Wood', (0, .99, 0), (r.uniform(-1, 1), r.uniform(-8, 8), r.uniform(-1, 1)), bevel=.03, seg=2, grain=1, taper=.86)
        m.lathe([(0, 0), (.11, 0), (.11, .03), (0, .12)], '6b4226', 'Wood', (0, 1.965, 0), (0, 45, 0), seg=4, smooth=False)
        for k in range(5):
            a_ = k * 1.3 + r.random(); m.rock((.2, .12, .17), tone(STONE, STONEL, r.random()), (math.cos(a_) * .14, .03, math.sin(a_) * .14), (0, k * 50, 0), cuts=6, seed=k + len(n), sub=1, bevel=.015)
        arrow = [(-.75, -.17), (.6, -.17), (.82, 0), (.6, .17), (-.75, .17)]
        m.prism([(x * 1.0 + (.02 if x > .7 else 0), y * 1.18) for x, y in arrow], .05, '6b4226', 'Wood', (0, 1.68, .09), bevel=.012)
        for k, (y0, y1) in enumerate(((-.165, -.005), (.005, .165))):
            pl = [(-.72, y0), (.6 - (.0 if True else 0), y0), (.6 + .22 * (1 - max(abs(y0), abs(y1)) / .17) if False else .6, y1), (-.72, y1)]
            ys = sorted((y0, y1)); inner = [(-.72, ys[0]), (.6 + .2 * (1 - abs(ys[0]) / .17), ys[0]), (.6 + .2 * (1 - abs(ys[1]) / .17), ys[1]), (-.72, ys[1])]
            m.prism(inner, .07, tone('d9b27a', 'c9a06a', r.random()), 'Wood', (0, 1.68, .09), bevel=.008, grain=0)
        m.text(t, .24, '4a1c1c', (-.02, 1.67, .13), (0, 180, 0), .016); m.text(t, .24, '4a1c1c', (-.02, 1.67, .05), (0, 0, 0), .016)
        for z in (.13, .05): stud(m, (0, 1.68, z), .016, IRON, face='z' if z > .1 else '-z')
    for pr in (90, 240, 900, 1600, 600, 2400, 4000, 12000):
        m = Model(f'Price_{pr}', 'Signs', aodist=.15, dark=1, top=0, grime=.3)
        m.prism(rrect(.62, .42, .05), .045, 'a8703c', 'Wood', (0, 0, 0), bevel=.014)
        m.prism(rrect(.54, .30, .03), .05, '33393f', 'Paint', (0, -.035, .004), bevel=.006)
        m.prism([(-.32, -.065), (.32, -.065), (.29, 0), (.32, .065), (-.32, .065), (-.29, 0)], .02, 'd8342c', 'Paint', (0, .118, .04), bevel=.005)
        m.text('FOR SALE', .1, 'ffffff', (0, .116, .052), (0, 180, 0), .008)
        m.text(str(pr), .17 if pr < 10000 else .15, 'fff4d8', (-.045, -.06, .032), (0, 180, 0), .012)
        m.lathe([(0, 0), (.055, 0), (.06, .006), (.06, .016), (.05, .02), (.035, .018), (0, .02)], 'f5c22f', 'Metal', (.2, -.06, .03), (90, 0, 0), seg=16)
        m.lathe([(0, 0), (.035, 0), (.035, .004), (0, .004)], 'ffe27a', 'Metal', (.2, -.06, .05), (90, 0, 0), seg=16)
        for s in (-1, 1): m.tube([(s * .2, .17, .0), (s * .1, .30, 0), (0, .42, 0)], .008, '8a6a3a', 'Cloth', 5, curve=2); stud(m, (s * .2, .17, .022), .016, IRON, face='z')
        stud(m, (0, .42, .0), .018, IRON, face='z')

    # --- sequel props: Beetsburg and the Shed ---------------------------------
    # robot charging pad: a hazard-striped plate with a glowing ring, and a charger post with a battery gauge and a coiled lead
    m = Model('ChargingDock', 'Props', aodist=.3, moss=.3, mossh=.12)
    m.lathe([(0, 0), (.64, 0), (.66, .02), (.66, .06), (.63, .085), (.56, .09), (0, .09)], '5d6470', 'Metal', seg=40)
    for i in range(16):
        a0, a1 = i / 16 * math.tau, (i + .82) / 16 * math.tau
        pts = [(math.cos(a0 + (a1 - a0) * k / 2) * .62, -math.sin(a0 + (a1 - a0) * k / 2) * .62) for k in range(3)] + [(math.cos(a1 - (a1 - a0) * k / 2) * .5, -math.sin(a1 - (a1 - a0) * k / 2) * .5) for k in range(3)]
        m.prism(pts, .012, 'f2c230' if i % 2 else '2b2d35', 'Paint', (0, .092, 0), (-90, 0, 0), bevel=.003)
    m.lathe([(0, 0), (.48, 0), (.48, .006), (0, .006)], '3a3f48', 'Metal', (0, .09, 0), seg=40)
    m.torus(.40, .022, '3fd2ff', 'Emit', (0, .104, 0), seg=48, rs=6, vary=0)
    m.prism([(-.06, .2), (.1, .2), (.0, .02), (.1, .02), (-.08, -.24), (0, -.04), (-.1, -.04)], .014, 'f2c230', 'Paint', (0, .1, .05), (-90, 0, 0), bevel=.004)
    for i in range(8): a = (i + .5) / 8 * math.tau; stud(m, (math.cos(a) * .6, .085, math.sin(a) * .6), .014, STEEL, face='y')
    # the post
    m.box((.40, .066, .32), '4a505c', 'Metal', (0, .117, -.5), bevel=.015, seg=2)
    for sx in (-1, 1):
        for sz in (-1, 1): stud(m, (sx * .16, .155, -.5 + sz * .12), .014, STEEL, face='y')
    m.box((.24, 1.08, .2), TEAL, 'Plastic', (0, .69, -.5), bevel=.05, seg=3, taper=.9)
    m.box((.28, .12, .24), '1d7a74', 'Plastic', (0, 1.27, -.5), bevel=.04, seg=3)
    m.lathe([(0, 0), (.04, 0), (.045, .03), (.02, .1), (0, .11)], STEEL, 'Metal', (.06, 1.33, -.5), seg=12)
    m.ball(.025, 'ff5040', 'Emit', (.06, 1.45, -.5), vary=0)
    m.box((.18, .36, .03), DARK, 'Metal', (0, .9, -.392), bevel=.012, seg=2)
    for k in range(4): m.box((.12, .055, .012), '58e06a' if k < 3 else '2e4a34', 'Emit', (0, .78 + k * .075, -.375), bevel=.004, vary=0)
    m.prism([(-.03, .05), (.025, .05), (0, .005), (.03, .005), (-.025, -.06), (0, -.01), (-.03, -.01)], .012, 'f2c230', 'Paint', (0, 1.14, -.39), bevel=.003)
    m.box((.16, .1, .02), DARK, 'Metal', (0, 1.14, -.395), bevel=.008)
    # plug arm with a coiled lead hanging off it
    m.beam((0, 1.2, -.42), (0, 1.25, -.12), .035, STEELD, mat='Metal', seg=12)
    m.lathe([(0, -.08), (.05, -.08), (.06, -.05), (.06, .04), (.045, .07), (0, .07)], '2b2d35', 'Rubber', (0, 1.25, -.06), (90, 0, 0), seg=16)
    for x in (-.018, .018): m.cyl(.008, .04, BRASS, 'Metal', (x, 1.25, .025), (90, 0, 0), seg=8)
    m.tube([(.0, 1.25, -.16), (.03, 1.0, -.2), (.08, .82, -.3), (.12, .9, -.38), (.125, 1.0, -.41)], .016, '2b2d35', 'Rubber', 8, curve=4)

    # flower bed: a kerb of rounded stones round dark crumbly soil, with clumps of leaves and flowers in three heights
    m = Model('FlowerBed', 'Props', aodist=.3, moss=.6, mossh=.15)
    r = random.Random(7)
    for i in range(20):
        a = i / 20 * 6.283; m.rock((.42, .2, .27), tone(STONED, STONE, r.random()), (math.cos(a) * 1.45, .09, math.sin(a) * .78), (0, -math.degrees(a) + 90, 0), cuts=9, seed=i, boxy=.8, sub=1, bevel=.03, dissolve=10)
    m.ball(1.0, '4a2c1a', 'Wood', (0, .02, 0), scale=(1.4, .17, .74), sub=3, colorfn=lambda c, b: mixc(b, hexc('2e1a10'), .5 + .5 * _nz.noise(c * 5)))
    for i in range(14):
        a, d = r.uniform(0, 6.283), math.sqrt(r.random()) * .8; m.rock((.1, .06, .1), '5a3a24', (math.cos(a) * d * 1.3, .15, math.sin(a) * d * .6), seed=i + 90, cuts=5, sub=1, bevel=0, mat='Wood')
    def leafq(p, base, ang, L, W, tilt, c):
        d = Vector((math.cos(ang), 0, math.sin(ang))); s_ = Vector((-d.z, 0, d.x))
        up = Vector((0, 1, 0))
        q0 = Vector(base); tip = q0 + d * L * math.sin(tilt) + up * L * math.cos(tilt)
        mid = q0 + (tip - q0) * .45 + up * .02
        p.poly([q0, mid + s_ * W, tip, mid - s_ * W], [(0, 1, 2, 3)], c, 'Leafy', recalc=False, vary=.08)
    cols = (('e8457a', 'ff8fb0'), ('f2c230', 'ffe27a'), ('ffffff', 'f4eedc'), ('a35cd6', 'c99af0'), ('f27a2c', 'ffb070'))
    spots = []
    for i in range(38):
        a, d = i * 2.39996, math.sqrt((i + .5) / 38) * .92
        spots.append((math.cos(a) * d * 1.3, math.sin(a) * d * .6))
    for i, (x, z) in enumerate(spots):
        y0 = .17 - (x * x / 1.8 + z * z / .5) * .1
        h = y0 + r.uniform(.14, .36) * (1.2 - math.hypot(x / 1.3, z / .6) * .5)
        for k in range(4): leafq(m, (x, y0, z), k * 1.57 + r.random(), r.uniform(.12, .2), .04, r.uniform(.6, 1.2), tone('3f8a2c', '6fb83c', r.random()))
        m.tube([(x, y0, z), (x + r.uniform(-.03, .03), (y0 + h) / 2, z + r.uniform(-.03, .03)), (x, h, z)], .009, '3f8a2c', 'Leafy', 4, exact=True)
        c, c2 = cols[i % 5] if i % 7 else cols[0]
        petal = []
        for k in range(10):
            rr = .1 if k % 2 == 0 else .04
            petal.append((math.cos(k / 10 * math.tau) * rr, math.sin(k / 10 * math.tau) * rr))
        m.prism(petal, .014, c, 'Paint', (x, h, z), (-90 + r.uniform(-20, 20), r.uniform(0, 72), 0), bevel=.006, colorfn=lambda q, b, c2=c2: mixc(hexc(c2), b, min(1, math.hypot(q.x, q.y) / .06)))
        m.ball(.022, 'f2c230' if c != 'f2c230' else 'c8601a', 'Paint', (x, h + .012, z), scale=(1, .6, 1), sub=1)

    # radio mast: a red and white lattice tower on concrete pads, X-braced, with a platform, a dish, a whip aerial and a beacon
    m = Model('RadioMast', 'Props', aodist=.8, moss=.6, mossh=.4)
    H = 16
    m.box((2.2, .25, 2.2), '9a958a', 'Rock', (0, .1, 0), bevel=.05, seg=2)
    corners = [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]
    w = lambda y: 1.4 - 1.1 * y / H
    for (x, z) in corners:
        m.box((.42, .3, .42), 'aaa499', 'Rock', (x * 1.4, .3, z * 1.4), bevel=.04, seg=2)
        for k in range(4): stud(m, (x * 1.4 + (k % 2 - .5) * .24, .448, z * 1.4 + (k // 2 - .5) * .24), .025, IRON, face='y')
        m.beam((x * 1.4, .4, z * 1.4), (x * .3, H, z * .3), .06, STEEL, mat='Metal', seg=8, r2=.04)
    N = 10
    for i in range(N):
        y0, y1 = .45 + i * (H - .45) / N, .45 + (i + 1) * (H - .45) / N
        col = RED if i % 2 == 0 else WHITE
        for (ax, az), (bx, bz) in zip(corners, corners[1:] + corners[:1]):
            m.beam((ax * w(y1), y1, az * w(y1)), (bx * w(y1), y1, bz * w(y1)), .03, col, mat='Paint', seg=6)
            m.beam((ax * w(y0), y0, az * w(y0)), (bx * w(y1), y1, bz * w(y1)), .02, col, mat='Paint', seg=4)
            m.beam((bx * w(y0), y0, bz * w(y0)), (ax * w(y1), y1, az * w(y1)), .02, col, mat='Paint', seg=4)
        if i % 2 == 0:
            for (x, z) in corners: m.box((.14, .1, .14), col, 'Paint', (x * w(y1), y1, z * w(y1)), bevel=.02)
    # a work platform with a rail, two thirds up
    yp = .45 + 6 * (H - .45) / N; R = w(yp) / 2 + .35
    m.box((R * 2, .06, R * 2), '6a707c', 'Metal', (0, yp + .05, 0), bevel=.015)
    for (x, z), (x2, z2) in zip(corners, corners[1:] + corners[:1]):
        m.beam((x * R * 2, yp + .08, z * R * 2), (x * R * 2, yp + 1.0, z * R * 2), .025, 'f2c230', mat='Paint', seg=6)
        for hh in (.55, 1.0): m.beam((x * R * 2, yp + hh, z * R * 2), (x2 * R * 2, yp + hh, z2 * R * 2), .022, 'f2c230', mat='Paint', seg=6)
    # the dish, aimed out to sea
    m.lathe([(0, 0), (.25, .02), (.5, .08), (.68, .17), (.72, .2), (.7, .22), (.5, .12), (.25, .06), (0, .04)], WHITE, 'Metal', (0, H * .72, .75), (70, 0, 0), seg=28)
    m.beam((0, H * .72 + .1, .78), (0, H * .72 + .55, 1.55), .02, STEEL, mat='Metal', seg=6)
    m.cyl(.06, .14, DARK, 'Metal', (0, H * .72 + .57, 1.6), (70, 0, 0), seg=12)
    m.beam((0, H * .72, w(H * .72) / 2 - .02), (0, H * .72, .78), .06, STEELD, mat='Metal', seg=8)
    m.beam((-w(H * .72) / 2, H * .72, w(H * .72) / 2), (w(H * .72) / 2, H * .72, w(H * .72) / 2), .045, STEELD, mat='Metal', seg=6)     # its mounting bar across the front legs
    # equipment box at the foot with a cable up one leg
    m.box((.8, 1.0, .5), '8d97a4', 'Metal', (1.5, .7, -.2), bevel=.04, seg=2); m.box((.9, .06, .6), '6a707c', 'Metal', (1.5, 1.23, -.2), bevel=.02)
    m.box((.5, .25, .02), 'f2c230', 'Paint', (1.5, .85, .06), bevel=.006)
    m.prism([(-.03, .08), (.04, .08), (0, .0), (.04, 0), (-.035, -.1), (0, -.01), (-.04, -.01)], .012, DARK, 'Paint', (1.5, .85, .075))
    m.tube([(1.2, .9, -.2), (.9, 1.0, -.45), (.68, 1.4, -.66), (.55, 4.0, -.55), (.42, 8, -.42)], .03, DARK, 'Rubber', 6, curve=3)
    # whip aerial and the beacon
    m.lathe([(0, 0), (.08, 0), (.08, .15), (.03, .2), (0, .2)], STEELD, 'Metal', (0, H, 0), seg=12)
    m.beam((0, H + .2, 0), (0, H + 1.6, 0), .03, STEEL, mat='Metal', seg=8, r2=.012)
    m.lathe([(0, 0), (.1, 0), (.1, .04), (.13, .06), (.13, .1), (0, .1)], DARK, 'Metal', (0, H + 1.6, 0), seg=16)
    m.ball(.12, 'ff3020', 'Emit', (0, H + 1.78, 0), sub=2, vary=0)
    m.lathe([(0, 0), (.06, 0), (0, .06)], DARK, 'Metal', (0, H + 1.9, 0), seg=12)
    for y in (H * .4, H * .85): m.ball(.07, 'ff3020', 'Emit', (w(y) / 2 + .05, y, w(y) / 2 + .05), sub=1, vary=0)

    # barn ruin: what the Big Zap left of a barn - a broken stone footing, charred posts and wall stubs, a fallen roof, ash
    m = Model('BarnRuin', 'Props', aodist=1.2, moss=.6, mossh=.45, dark=.75)
    W, D = 10, 14
    r = random.Random(21)
    def burnt(h, a=.55):
        return lambda c, b: mixc(mixc(b, hexc('3a2a22'), .25 + .2 * _nz.noise(c * 2.5)), hexc('1e140e'), _sm((c.y / (h / 2) * .5 + .5 - a) / (1 - a)) * .9)
    for side in range(4):      # a footing of chunky blocks, two courses, gaps where stones fell out
        L = D + .6 if side < 2 else W + .6; x = -L / 2
        while x < L / 2 - .2:
            bw = r.uniform(.7, 1.2)
            for course in range(2):
                if course == 1 and r.random() < .22: continue
                c = tone(STONE, STONEL, r.random()) if r.random() > .2 else tone(STONED, '5a5048', r.random())
                lx, ly = x + bw / 2 + (bw / 2 if course else 0), .14 + course * .26
                if lx > L / 2: continue
                pos = ((-1 if side == 0 else 1) * W / 2, ly, lx) if side < 2 else (lx, ly, (-1 if side == 2 else 1) * D / 2)
                size = (.6, .27, bw * .97) if side < 2 else (bw * .97, .27, .6)
                m.box(size, c, 'Rock', pos, (r.uniform(-2, 2), r.uniform(-3, 3), r.uniform(-2, 2)), bevel=.05, seg=2, jit=.02)
            x += bw
    for i, (x, z, h, t) in enumerate(((-W / 2, -D / 2, 5.5, 0), (W / 2, -D / 2, 3.2, 8), (-W / 2, D / 2, 4.1, -6), (W / 2, D / 2, 2.2, 4), (-W / 2, 0, 3.6, 3), (W / 2, -1, 4.8, -4))):
        top = [(-.17, 0), (.17, 0), (.17, h - .2), (.08, h), (.0, h - .35), (-.06, h - .1), (-.17, h - .3)]
        m.prism([(px, py - h / 2) for px, py in top], .34, '4a3020', 'Wood', (x, .55 + h / 2, z), (t, 90 * (i % 2), t * .5), bevel=.03, grain=1, colorfn=burnt(h, .3))
    # charred wall stubs: red planks with jagged burnt tops, a white trim board here and there
    for i in range(int(D / .46) - 6):
        z = -D / 2 + .5 + i * .46; h = max(.6, 3.6 - abs(math.sin(i * 1.7)) * 2.4 - (i / 30) * 1.6)
        top = [(-.22, 0), (.22, 0), (.22, h - r.uniform(0, .3)), (r.uniform(-.1, .1), h + r.uniform(0, .15)), (-.22, h - r.uniform(.1, .4))]
        m.prism([(px, py - h / 2) for px, py in top], .08, tone('7e3428', '94473a', r.random()) if i % 5 else '3a2418', 'Wood', (-W / 2 + .1, .55 + h / 2, z), (0, 90, r.uniform(-2, 2)), bevel=.012, grain=1, colorfn=burnt(h))
    for i in range(int(W / .46) - 2):
        x = -W / 2 + .5 + i * .46; h = max(.5, 2.8 - abs(math.sin(i * 2.3)) * 1.8)
        top = [(-.22, 0), (.22, 0), (.22, h - r.uniform(0, .3)), (r.uniform(-.1, .1), h + r.uniform(0, .15)), (-.22, h - r.uniform(.1, .4))]
        m.prism([(px, py - h / 2) for px, py in top], .08, tone('7e3428', '94473a', r.random()) if i % 4 else '3a2418', 'Wood', (x, .55 + h / 2, -D / 2 + .1), (r.uniform(-2, 2), 0, 0), bevel=.012, grain=1, colorfn=burnt(h))
    m.box((.16, .24, 4.2), WHITE, 'Wood', (-W / 2 + .2, 1.6, -3.6), (0, 0, 4), bevel=.02, colorfn=lambda c, b: mixc(b, hexc('2a1d14'), _sm(c.z / 2.1 + .3)))
    m.box((3.4, .24, .16), WHITE, 'Wood', (-2.4, 1.3, -D / 2 + .25), (0, 0, -6), bevel=.02, colorfn=lambda c, b: mixc(b, hexc('2a1d14'), _sm(c.x / 1.7 + .4)))
    # a gable truss still half standing at the back, and beams fallen across the floor
    m.beam((-W / 2 + .3, 4.4, -D / 2 + .4), (-1.0, 7.3, -D / 2 + .4), .16, '3a2418', square=True, colorfn=lambda c, b: mixc(b, hexc('1e140e'), .5))
    m.beam((-1.0, 7.3, -D / 2 + .4), (.6, 6.2, -D / 2 + .4), .14, '2e1d14', square=True)
    for i, (x, z, a) in enumerate(((-1.5, 2, 20), (2, -3, -35), (0.5, 4, 70), (-2.5, -4.5, -10))):
        m.plank((.3, .3, 4.5), '2e1d14', (x, .7, z), (8, a, 4), colorfn=lambda c, b: mixc(b, hexc('16100c'), .5 + .4 * _nz.noise(c * 3)))
    # a slab of roof that came down in one piece, tin sheets buckled over its boards
    M = Matrix.Translation((2.2, 1.3, 2.6)) @ Matrix.Rotation(math.radians(-28), 4, 'X') @ Matrix.Rotation(math.radians(22), 4, 'Y')
    m.box((3.6, .08, 3.0), '5a3a22', 'Wood', matrix=M, bevel=.02)
    for k in range(7): m.box((.5, .06, 3.1), tone('8d8f9a', '6a5a50', r.random()), 'Metal', matrix=M @ Matrix.Translation((-1.5 + k * .5, .08 + (k % 2) * .03, 0)) @ Matrix.Rotation(math.radians(r.uniform(-4, 4)), 4, 'Z'), bevel=.015, vary=.1)
    # ash and rubble
    m.lathe([(0, 0), (2.5, -.01), (3.4, -.04), (0, -.04)], '2a2420', 'Paint', (-.5, .08, -.5), seg=24, scale=(1, 1, 1.25), colorfn=lambda c, b: mixc(b, hexc('4a423a'), _sm(math.hypot(c.x, c.z) / 3.4)))
    for i in range(16):
        a_, d = r.uniform(0, 6.28), r.uniform(.5, 4)
        m.rock((r.uniform(.3, .6), r.uniform(.2, .35), r.uniform(.3, .6)), tone(STONED, '3a3430', r.random()), (math.cos(a_) * d * .8, .12, math.sin(a_) * d), (0, i * 30, 0), cuts=7, seed=i + 200, sub=1, bevel=.02)

    # seed counter: a glass jar of golden seeds on a turned stand with a brass plaque, on the Shed counter
    m = Model('SeedCounter', 'Props', aodist=.15, dark=.9, grime=.3)
    m.box((.5, .05, .36), WOODD, 'Wood', (0, .025, 0), bevel=.014, seg=2)
    m.lathe([(0, 0), (.17, 0), (.18, .012), (.17, .03), (.155, .04), (0, .04)], WOOD, 'Wood', (0, .05, 0), seg=28)
    m.lathe([(.125, 0), (.135, .02), (.14, .17), (.13, .21), (.095, .25), (.085, .27), (.09, .29), (.075, .295), (.075, .3)], 'd8eef2', 'Glass', (0, .085, 0), seg=28)
    m.lathe([(0, .0), (.09, 0), (.095, .012), (.095, .04), (.085, .05), (.03, .055), (.03, .08), (.045, .09), (.04, .11), (0, .115)], WOOD, 'Wood', (0, .37, 0), seg=24)
    m.torus(.096, .009, BRASS, 'Metal', (0, .385, 0), seg=24, rs=6)
    m.tube([(.09, .36, 0), (.14, .33, .03), (.15, .26, .06)], .004, 'c9a05a', 'Cloth', 5, curve=2); m.box((.05, .07, .004), CREAM, 'Paint', (.155, .24, .065), (0, -30, -8), bevel=.002)
    r = random.Random(3)
    for i in range(30):
        a, d = r.uniform(0, 6.283), r.uniform(0, .1); m.lathe([(0, -.03), (.018, -.016), (.022, .004), (.012, .022), (0, .032)], tone('f5c22f', 'ffe27a', r.random()), 'Metal', (math.cos(a) * d, .12 + (i // 10) * .04 + r.random() * .03, math.sin(a) * d), (r.uniform(0, 90), r.uniform(0, 360), 0), seg=8, exact=True)
    m.prism([(-.15, -.05), (.15, -.05), (.17, -.03), (.17, .03), (.15, .05), (-.15, .05), (-.17, .03), (-.17, -.03)], .02, BRASS, 'Metal', (0, .1, .17), (-15, 0, 0), bevel=.006)
    m.prism([(-.14, -.04), (.14, -.04), (.155, -.025), (.155, .025), (.14, .04), (-.14, .04), (-.155, .025), (-.155, -.025)], .02, CREAM, 'Paint', (0, .1, .176), (-15, 0, 0), bevel=.003)
    m.text('GOLDEN SEEDS', .035, '5a1f22', (0, .1, .19), (-15, 180, 0), .004)

    # --- set dressing ------------------------------------------------------------
    m = Model('Cart', 'Props', aodist=.6)
    for i in range(5): m.plank((2.6, .07, .25), WOODL, (0, .75, -.5 + i * .25))
    for s in (-1, 1):
        for k in range(2): m.plank((2.6, .24, .06), WOOD, (0, .92 + k * .26, s * .68), (s * -10, 0, 0))
        for k in range(12): a = k / 12 * 6.283; m.beam((0, .55, s * .85), (math.cos(a) * .5, .55 + math.sin(a) * .5, s * .85), .025, WOODL, 'Wood')
        m.torus(.52, .055, WOODD, 'Wood', (0, .55, s * .85), (90, 0, 0), seg=24, rs=6); m.cyl(.1, .16, STEELD, 'Metal', (0, .55, s * .85), (90, 0, 0)); m.beam((1.2, .72, s * .4), (2.7, .35, s * .4), .045, WOOD, 'Wood')
    m.plank((.06, .5, 1.3), WOOD, (-1.28, 1.02, 0))
    m = Model('Windmill', 'Props', aodist=2)
    m.lathe([(2.5, 0), (2.3, 2.6), (1.75, 8.2), (0, 8.2)], WHITE, 'Paint', seg=8, smooth=False); m.lathe([(2.75, 0), (2.6, .9), (2.45, .95)], STONE, 'Rock', seg=8, smooth=False); m.lathe([(2.05, 0), (1.9, .2), (.9, 1.7), (0, 2.2)], RED, 'Wood', (0, 8.2, 0), seg=8, smooth=False)
    m.box((1.1, 2.0, .14), WOODD, 'Wood', (0, 1.0, 2.36), (-4, 0, 0)); m.box((.8, .8, .12), '6fb4d8', 'Paint', (0, 5.2, 1.98), (-5.5, 0, 0)); m.beam((0, 8.3, 1.2), (0, 8.5, 2.6), .18, WOODD, 'Wood')
    b = m.part('Blades', (0, 8.5, 2.6)); b.ball(.3, BRASS, 'Metal', (0, 8.5, 2.65))
    for k in range(4):
        a = k * math.pi / 2; dx, dy = math.cos(a), math.sin(a); b.beam((0, 8.5, 2.6), (dx * 5.2, 8.5 + dy * 5.2, 2.6), .07, WOOD, square=True)
        for j in range(9):
            t = 1.2 + j * .46; b.box((1.15 if abs(dy) > .5 else .07, .07 if abs(dy) > .5 else 1.15, .05), WOODL, 'Wood', (dx * t - dy * .6, 8.5 + dy * t + dx * .6, 2.6), bevel=0)
        b.poly([(dx * 1.2 - dy * u, 8.5 + dy * 1.2 + dx * u, 2.57) if q == 0 else (dx * 5 - dy * u, 8.5 + dy * 5 + dx * u, 2.57) for q, u in ((0, .08), (0, 1.15), (1, 1.15), (1, .08))], [(0, 1, 2, 3)], CREAM, 'Leafy')

    # --- the great gate -------------------------------------------------------------
    m = Model('GreatGate', 'Props', aodist=3)
    for s in (-1, 1):
        m.box((3.2, 11, 3.4), STONE, 'Rock', (s * 5.6, 5.5, 0), bevel=.14); m.box((3.8, 1.0, 4.0), STONEL, 'Rock', (s * 5.6, .5, 0), bevel=.12); m.box((3.8, .9, 4.0), STONEL, 'Rock', (s * 5.6, 11.2, 0), bevel=.12); m.box((2.0, 6, .1), BEET, 'Cloth', (s * 5.6, 6.6, 1.78), bevel=.02)
        beets.bulb(m, 16, pos=(s * 5.6, 7.0, 1.86), scale=(4.2, 4, .7), fn=lambda c, b: hexc('f2c95a'), mat='Metal'); beets.bulb(m, 22, pos=(s * 5.6, 13.6, 0), scale=(11, 11, 11), mat='Glaze'); beets.greens(m, 9, 0, 4, 1.8, 5, (s * 5.6, 14.5, 0), 3, 'Leafy')
    for i in range(13):
        a = (i + .5) / 13 * math.pi; m.box((1.75, 1.6, 3.2), mixc(hexc(STONE), hexc(STONEL), (i % 2) * .8), 'Rock', (math.cos(a) * 4.6, 8.0 + math.sin(a) * 4.4, 0), (0, 0, math.degrees(a) - 90), bevel=.09)
    for i in range(5): a = (i + 1) / 6 * math.pi; m.ball(.28, '8ad8ff', 'Emit', (math.cos(a) * 4.6, 8 + math.sin(a) * 4.4, 1.65), sub=2)
    for s, nm in ((-1, 'DoorL'), (1, 'DoorR')):
        d = m.part(nm, (s * 4.0, 0, 0))
        d.prism([(0, 0), (s * 4.0, 0), (s * 4.0, 8)] + [(s * 4.0 * math.cos(t), 8 + 3.7 * math.sin(t)) for t in (.4, .8, 1.2)] + [(0, 11.7)], .6, '7f7a88', 'Rock', bevel=.05)
        for y in (2.2, 5, 7.8): d.box((3.7, .3, .75), BRASS, 'Metal', (s * 2.0, y, 0), bevel=.04)
        d.torus(1.5, .16, 'f2c95a', 'Metal', (0, 5.0, .36), (90, 0, 0) if s > 0 else (90, 0, 0), seg=16, rs=8, arc=.5, scale=(1, 1, 1)) if False else None
        d.ball(.28, BRASS, 'Metal', (s * .5, 3.7, .42))
    m = Model('Stairs', 'Props', aodist=1)
    for i in range(10): m.box((9, .42, 1.2), STONEL, 'Rock', (0, -.2 + i * .3, -i * .9), bevel=.05, vary=.06)
    for s in (-1, 1):
        m.box((.8, 1.2, 10), STONE, 'Rock', (s * 4.9, 1.7, -4.1), (18.4, 0, 0), bevel=.08)
        for z, y in ((.5, .6), (-8.8, 3.6)): m.box((1.2, 2.2, 1.2), STONEL, 'Rock', (s * 4.9, y, z), bevel=.08)
    m = Model('JuiceTable', 'Props', aodist=.6)
    m.lathe([(0, 0), (.62, 0), (.66, .03), (.66, .10), (.60, .15), (.40, .17), (.30, .26), (.25, .45), (.27, .60), (.40, .70), (.74, .74), (.80, .78), (.80, .86), (.76, .90), (0, .90)], STONEL, 'Rock', curve=2)
    m.lathe([(.60, .0), (.62, .012), (.50, .012), (.48, 0)], BRASS, 'Metal', (0, .90, 0))
    for k in range(6): m.box((.05, .34, .05), BRASS, 'Metal', (math.sin(k * 1.047) * .275, .43, math.cos(k * 1.047) * .275), (0, k * 60, 0), bevel=.012)
    rewards(); gates(); ritual(); machines(); dressing()
    # --- barn -----------------------------------------------------------------------
    barn()


def key(m, at=(0, 0, 0), k=1.0):
    """Big old brass key with a beet in its bow. Stands on its tip, 1 m tall."""
    x, y, z = at
    P = lambda a, b, c=0: (x + a * k, y + b * k, z + c * k)
    G, GD, GL = 'e8b040', 'a8782a', 'ffd87a'
    # turned shaft: a bead at the tip, a plain stem, then a stack of collars under the bow
    m.lathe([(0, 0), (.026, .004), (.036, .03), (.03, .06), (.026, .07), (.025, .30), (.027, .48), (.034, .50), (.04, .515), (.034, .53),
             (.029, .545), (.036, .56), (.046, .58), (.046, .60), (.036, .615), (.03, .63), (0, .635)], G, 'Metal', P(0, 0), scale=(k, k, k),
            colorfn=lambda c, b: mixc(hexc(GD), b, _sm((c.y - .05) / .4)))
    # the bit: a stepped plate with a beet-leaf notch, two wards
    bit = [(.024, .07), (.17, .07), (.17, .11), (.12, .11), (.12, .14), (.17, .14), (.17, .215), (.10, .215), (.075, .19), (.05, .215), (.024, .215)]
    m.prism([(px * k, py * k) for px, py in bit], .032 * k, G, 'Metal', P(0, 0), bevel=.007 * k, colorfn=lambda c, b: mixc(hexc(GD), b, .55))
    for py in (.09, .195): stud(m, P(.145, py, .016), .01 * k, GL, face='z')
    # the bow: a thick ring, a rope twist round it and four curls, with a beet set inside
    m.torus(.158 * k, .030 * k, G, 'Metal', P(0, .80), (90, 0, 0), seg=48, rs=14)
    m.tube([P(math.cos(t) * (.158 + .026 * math.cos(t * 14)), .80 + math.sin(t) * (.158 + .026 * math.cos(t * 14)), .026 * math.sin(t * 14)) for t in [i / 140 * math.tau for i in range(140)]],
           .008 * k, GL, 'Metal', 6, closed=True, exact=True)
    for a in range(4):
        t = a * math.pi / 2 + math.pi / 4; cx, cy = math.cos(t), math.sin(t)
        for d, r_ in ((.195, .026), (.226, .016)): m.ball(r_ * k, GL if d > .2 else G, 'Metal', P(cx * d, .80 + cy * d), scale=(1, 1, .7))
    m.lathe([(0, 0), (.05, .0), (.055, .02), (.03, .045), (0, .05)], G, 'Metal', P(0, .625), scale=(k, k, k))
    beets.bulb(m, 28, pos=P(0, .81), scale=(.82 * k, .72 * k, .60 * k), mat='Glaze'); beets.greens(m, 5, 0, .22 * k, .11 * k, 7, P(0, .87), 4, 'Leafy', .7)


def rewards():
    # Carved plinth. The two medallions light up when the prize is ready.
    m = Model('Pedestal', 'Props', aodist=.6, moss=.9, mossh=.3)
    m.lathe([(0, 0), (.78, 0), (.76, .04), (0, .04)], '5c5348', 'Rock', smooth=False)
    arcstones(m, .5, .78, 14, .075, .13, 21, gap=.04, bevel=.026)
    m.lathe([(.60, .10), (.61, .13), (.60, .2), (.57, .22), (.53, .23), (.52, .25), (0, .25)], STONEL, 'Rock', seg=32)
    m.box((.68, .64, .68), STONEL, 'Rock', (0, .56, 0), bevel=.045, seg=3, taper=.9, sub=1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.lathe([(.075, 0), (.08, .02), (.07, .05), (.055, .07), (.05, .30), (.053, .52), (.06, .56), (.078, .59), (.08, .62), (0, .62)], STONE, 'Rock', (sx * .33, .25, sz * .33), seg=12)
    for q in range(4):
        rot = (90, 90 * q, 0); M = Matrix.Rotation(q * math.pi / 2, 4, 'Y')
        def at(x, y, z): return tuple(M @ Vector((x, y, z)))
        m.lathe([(.19, 0), (.20, .010), (.185, .024), (.165, .020), (.155, .006), (0, .006)], STONED, 'Rock', at(0, .56, .332), rot)
        m.torus(.205, .016, BRASS, 'Metal', at(0, .56, .342), rot, seg=32, rs=8)
        for k in range(4): a = k * math.pi / 2 + math.pi / 4; y_ = .56 + math.sin(a) * .24; stud(m, at(math.cos(a) * .24, y_, .338 - max(0, y_ - .56) / .32 * .034 - .002), .012, 'f2c95a', face=(90, 90 * q, 0))
        m.prism([(-.16, -.02), (.16, -.02), (.12, .02), (-.12, .02)], .03, STONE, 'Rock', at(0, .265, .335), (0, 90 * q, 0), bevel=.008)
    m.box((.82, .08, .82), STONE, 'Rock', (0, .895, 0), bevel=.03, seg=2); m.box((.76, .07, .76), 'b3a994', 'Rock', (0, .965, 0), bevel=.028, seg=2)
    m.box((.72, .03, .72), STONE, 'Rock', (0, .85, 0), bevel=.012)
    m.lathe([(.29, 0), (.29, .014), (.25, .02), (.22, .012), (0, .006)], BRASS, 'Metal', (0, 1.0, 0), seg=32)
    m.lathe([(.205, 0), (.2, .012), (0, .01)], STONED, 'Rock', (0, 1.012, 0), seg=24)
    for i in range(5):
        a = i * 1.9 + .3; m.rock((.12, .08, .1), STONED, (math.cos(a) * .82, .03, math.sin(a) * .82), (0, i * 40, 0), cuts=6, seed=i + 60, sub=1, bevel=.012)
    for nm, kind in (('IconKey', 0), ('IconProp', 1)):
        g = m.part(nm, (0, .56, 0))
        for q in range(4):
            M = Matrix.Rotation(q * math.pi / 2, 4, 'Y') @ Matrix.Translation((0, .56, .352))
            def at(x, y): return M @ Vector((x, y, 0))
            if kind == 0:
                g.tube([at(math.cos(t) * .045, .055 + math.sin(t) * .045) for t in [i / 16 * math.tau for i in range(16)]], .010, 'f2b93a', 'Emit', 8, closed=True, vary=0); g.tube([at(0, .01), at(0, -.105)], .010, 'f2b93a', 'Emit', 8, vary=0)
                for y in (-.095, -.065): g.tube([at(0, y), at(.042, y)], .010, 'f2b93a', 'Emit', 8, vary=0)
            else:
                g.ball(.020, 'f2b93a', 'Emit', at(0, 0), vary=0)
                for k in range(3): t = k / 3 * math.tau + .5; g.tube([at(math.cos(t) * .02, math.sin(t) * .02), at(math.cos(t + .25) * .07, math.sin(t + .25) * .07), at(math.cos(t) * .115, math.sin(t) * .115)], [.008, .019, .006], 'f2b93a', 'Emit', 8, curve=3, vary=0)

    m = Model('Key', 'Props', aodist=.1); key(m)

    m = Model('Coin', 'Props', aodist=.05, dark=1, top=0)
    m.lathe([(0, 0), (.112, 0), (.120, -.006), (.134, -.006), (.140, .002), (.140, .030), (.134, .038), (.120, .038), (.112, .032), (0, .032)], 'f5c22f', 'Metal', (0, 0, -.016), (90, 0, 0), colorfn=lambda c, b: mixc(hexc('ffdf6a'), hexc('d9951c'), _sm((math.hypot(c.x, c.z) - .08) / .05)));
    for i in range(16): a = i / 16 * math.tau; m.box((.006, .03, .012), 'c98a1a', 'Metal', (math.cos(a) * .141, math.sin(a) * .141, 0), (0, 0, math.degrees(a)), bevel=0)
    beets.bulb(m, 20, pos=(0, .012, 0), scale=(.46, .40, .16), fn=lambda c, b: hexc('ffe27a'), mat='Metal'); beets.greens(m, 3, 0, .05, .04, 4, (0, .05, 0), 2, 'Metal', .8, across=2)

    # Chest: iron-bound, with gold inside for when the lid goes up.
    m = Model('Chest', 'Props', aodist=.4, dark=.7)
    CW, CWL, CWD = 'a5623a', 'c07c4a', '5a3420'
    r = random.Random(3)
    m.box((.90, .44, .56), '2e1c10', 'Wood', (0, .27, 0), bevel=0)                                   # dark carcass behind the boards
    m.box((.97, .07, .63), CWD, 'Wood', (0, .035, 0), bevel=.022, seg=2)                               # plinth
    for x in (-.40, .40):
        for z in (-.25, .25): m.box((.11, .04, .11), '3a2414', 'Wood', (x, .006, z), bevel=.012)
    for i in range(4):
        y = .118 + i * .101
        for s in (-1, 1):
            m.box((.90, .092, .028), tone(CW, CWL, r.random() * .7), 'Wood', (0, y, s * .292), (0, 0, r.uniform(-.6, .6)), bevel=.012, seg=2, vary=.06, grain=0)
            m.box((.028, .092, .56), tone(CW, CWL, r.random() * .7), 'Wood', (s * .462, y, 0), (r.uniform(-.6, .6), 0, 0), bevel=.012, seg=2, vary=.06, grain=2)
    m.box((.92, .022, .58), CWD, 'Wood', (0, .487, 0), bevel=.008)
    # iron corners and brass straps, studded
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box((.075, .42, .012), IRON, 'Metal', (sx * .44, .285, sz * .309), bevel=.005); m.box((.012, .42, .075), IRON, 'Metal', (sx * .478, .285, sz * .27), bevel=.005)
            for y in (.12, .27, .42):
                stud(m, (sx * .43, y, sz * .316), .011, STEEL, face='z' if sz > 0 else '-z'); stud(m, (sx * .485, y, sz * .26), .011, STEEL, face='x' if sx > 0 else '-x')
        m.box((.08, .44, .64), BRASS, 'Metal', (sx * .25, .28, 0), bevel=.012, seg=2)
        for y in (.13, .41):
            for sz in (-1, 1): stud(m, (sx * .25, y, sz * .321), .014, 'f7dd8a', face='z' if sz > 0 else '-z')
        # ring handle on its bracket
        m.box((.02, .07, .12), IRON, 'Metal', (sx * .482, .34, 0), bevel=.006)
        m.torus(.06, .013, IRON, 'Metal', (sx * .497, .29, 0), (0, 0, 90), seg=20, rs=8, arc=.5, scale=(1, 1, 1))
    # gold heaped inside, for when the lid goes up
    for i in range(30):
        a, d = r.uniform(0, 6.283), math.sqrt(r.random()); m.cyl(.05, .013, tone('f7c83a', 'e09a28', r.random() * .5), 'Metal', (math.cos(a) * d * .34, .43 + (1 - d) * .08 + r.uniform(0, .012), math.sin(a) * d * .19), (r.uniform(-32, 32), 0, r.uniform(-32, 32)), seg=12, bevel=.003)
    m.ball(.24, 'f2b83a', 'Metal', (0, .40, 0), scale=(1.7, .35, .9), sub=2)
    for i, c in enumerate(('e0304a', '35b56a', '3a7ae0', 'b04ad8')): m.ball(.028, c, 'Glaze', (-.2 + i * .13, .505, .06 - (i % 2) * .09), scale=(1, .8, 1), sub=2)
    m.cyl(.05, .09, 'f2c230', 'Metal', (.27, .49, -.06), (12, 0, 20), r2=.035, seg=16, bevel=.006)
    l = m.part('Lid', (0, .49, -.28))
    l.prism([(math.cos(i / 12 * math.pi) * .25, math.sin(i / 12 * math.pi) * .24) for i in range(13)], .86, '3a2414', 'Wood', (0, .50, 0), (0, 90, 0))
    for i in range(8):
        a = (i + .5) / 8 * math.pi
        l.box((.90, .036, .098), tone(CW, CWL, .3 + r.random() * .7), 'Wood', (0, .50 + math.sin(a) * .262, math.cos(a) * .272), (90 - math.degrees(a), 0, 0), bevel=.012, seg=2, vary=.06, grain=0)
    for s in (-1, 1):
        l.prism([(math.cos(i / 12 * math.pi) * .27, math.sin(i / 12 * math.pi) * .262) for i in range(13)], .03, CWD, 'Wood', (s * .44, .50, 0), (0, 90, 0), bevel=.01)
        for i in range(12):
            a = (i + .5) / 12 * math.pi
            l.box((.03, .022, .075), IRON, 'Metal', (s * .458, .50 + math.sin(a) * .262, math.cos(a) * .272), (90 - math.degrees(a), 0, 0), bevel=.006)
            l.box((.075, .02, .082), BRASS, 'Metal', (s * .25, .50 + math.sin(a) * .284, math.cos(a) * .294), (90 - math.degrees(a), 0, 0), bevel=.006, vary=.02)
        for i in range(1, 7):
            t = i / 7 * math.pi; stud(l, (s * .25, .50 + math.sin(t) * .2935, math.cos(t) * .3035), .013, 'f7dd8a', face=(90 - math.degrees(t), 0, 0))
    l.box((.96, .04, .045), BRASS, 'Metal', (0, .51, .29), bevel=.012, seg=2); l.box((.96, .04, .045), BRASS, 'Metal', (0, .51, -.29), bevel=.012, seg=2)
    # a shield-shaped lock plate hanging over the front
    l.prism([(-.09, .07), (.09, .07), (.09, -.04), (0, -.12), (-.09, -.04)], .03, 'f2c230', 'Metal', (0, .48, .318), bevel=.014)
    l.prism([(-.065, .05), (.065, .05), (.065, -.03), (0, -.09), (-.065, -.03)], .02, 'c98a22', 'Metal', (0, .48, .33), bevel=.006)
    l.cyl(.017, .012, DARK, 'Rubber', (0, .49, .342), (90, 0, 0), seg=12); l.box((.011, .04, .01), DARK, 'Rubber', (0, .465, .342), bevel=0)
    for x in (-.065, .065): stud(l, (x, .535, .334), .009, 'fff0b0', face='z')

    # Drinking fountain. The bowl is hollow and the water sits well inside it.
    m = Model('Fountain', 'Props', aodist=.7, moss=.8, mossh=.3)
    m.lathe([(0, 0), (.86, 0), (.84, .05), (0, .05)], '5c5348', 'Rock', (0, 0, .12), smooth=False)
    arcstones(m, .56, .86, 12, .085, .15, 31, gap=.04, bevel=.03)
    m.lathe([(.60, .12), (.62, .15), (.61, .2), (.57, .23), (.50, .25), (.46, .28), (0, .28)], STONEL, 'Rock', (0, 0, .12), seg=32)
    # turned column with a brass collar, then a lobed bowl with a rolled rim
    m.lathe([(.40, .26), (.34, .32), (.27, .40), (.235, .50), (.23, .60), (.25, .68), (.30, .74), (.40, .79), (.48, .83), (.60, .90), (.68, .97), (.72, 1.04),
             (.735, 1.09), (.72, 1.13), (.68, 1.145), (.62, 1.13), (.585, 1.08), (.56, 1.00), (.48, .93), (.30, .885), (0, .87)], STONEL, 'Rock', (0, 0, .12), curve=2,
            colorfn=lambda c, b: mixc(b, hexc(STONE), .45 * (.5 + .5 * math.cos(math.atan2(c.z, c.x) * 12))) if .76 < c.y < 1.0 and math.hypot(c.x, c.z) > .38 else b)
    m.torus(.236, .026, BRASS, 'Metal', (0, .56, .12), seg=28, rs=8)
    m.prism([(-.09, -.02), (.09, -.02), (.06, .14), (-.06, .14)], .3, STONEL, 'Rock', (0, 1.99, -.70), bevel=.025)
    # coins people have thrown in, under the water
    r = random.Random(14)
    for i in range(9):
        a, d = r.uniform(0, math.tau), r.uniform(.05, .4); m.cyl(.04, .01, 'f2c230', 'Metal', (math.cos(a) * d, .895 + d * .12, .12 + math.sin(a) * d), (r.uniform(-15, 15), 0, r.uniform(-15, 15)), seg=12, bevel=.003)
    # the stele: an arched stone with a carved frame, a beet medallion and the brass spout
    m.prism([(-.56, 0), (.56, 0), (.56, 1.5)] + [(.56 * math.cos(t), 1.5 + .56 * math.sin(t)) for t in [k / 12 * math.pi for k in range(1, 12)]] + [(-.56, 1.5)], .24, STONE, 'Rock', (0, 0, -.72), bevel=.05)
    m.prism([(-.48, .3), (.48, .3), (.48, 1.5)] + [(.48 * math.cos(t), 1.5 + .48 * math.sin(t)) for t in [k / 12 * math.pi for k in range(1, 12)]] + [(-.48, 1.5)], .03, STONEL, 'Rock', (0, 0, -.588), bevel=.02)
    m.prism([(-.42, .36), (.42, .36), (.42, 1.5)] + [(.42 * math.cos(t), 1.5 + .42 * math.sin(t)) for t in [k / 12 * math.pi for k in range(1, 12)]] + [(-.42, 1.5)], .03, '8a8272', 'Rock', (0, 0, -.575), bevel=.01)
    m.torus(.36, .03, STONEL, 'Rock', (0, 1.52, -.555), (90, 0, 0), seg=40, rs=8)
    for s in (-1, 1):
        m.box((.18, 1.5, .34), STONEL, 'Rock', (s * .60, .75, -.70), bevel=.04, seg=2)
        m.lathe([(0, 0), (.11, 0), (.12, .03), (.09, .06), (.10, .11), (.06, .17), (0, .19)], STONEL, 'Rock', (s * .60, 1.5, -.70), seg=16)
        m.box((.22, .08, .38), STONE, 'Rock', (s * .60, 1.48, -.70), bevel=.02)
    beets.bulb(m, 28, pos=(0, 1.56, -.53), scale=(1.45, 1.35, .95), mat='Glaze'); beets.greens(m, 5, 0, .34, .16, 8, (0, 1.68, -.51), 6, 'Leafy', .9)
    m.tube([(0, 1.44, -.50), (0, 1.44, -.36), (0, 1.40, -.28), (0, 1.355, -.262)], [.036, .034, .034, .040], BRASS, 'Metal', 16, curve=3); m.torus(.041, .010, BRASS, 'Metal', (0, 1.352, -.262), seg=24, rs=8)
    m.torus(.05, .012, 'f5d27a', 'Metal', (0, 1.44, -.46), (90, 0, 0), seg=20, rs=6)
    w = m.part('Water', (0, 1.04, .12)); w.lathe([(0, 0), (.30, .002), (.572, 0)], '5fe0f5', 'Water2', (0, 1.04, .12), uvs=1)
    w = m.part('Stream', (0, 1.35, -.26)); w.tube([(0, 1.36, -.262), (0, 1.30, -.250), (0, 1.18, -.215), (0, 1.03, -.165)], [.026, .023, .021, .030], 'bdf6ff', 'Water2', 14, curve=4)

    m = Model('Juice', 'Props', aodist=.1); m.lathe([(0, 0), (.10, 0), (.16, .03), (.205, .10), (.20, .19), (.14, .27), (.075, .31), (.058, .35), (.058, .40), (.074, .41), (.074, .43), (.05, .43), (0, .42)], 'b8246a', 'Glaze', curve=3)
    m.lathe([(.048, 0), (.056, .03), (.050, .07), (0, .075)], WOODL, 'Wood', (0, .41, 0)); m.torus(.066, .011, 'c9a05a', 'Cloth', (0, .345, 0), seg=28, rs=8); beets.greens(m, 5, 0, .16, .08, 6, (0, .475, 0), 2, 'Leafy', .8)
    m.lathe([(.206, .0), (.209, .01), (.207, .09), (.200, .10)], CREAM, 'Cloth', (0, .10, 0)); beets.bulb(m, 16, pos=(0, .158, .203), scale=(.26, .24, .06), mat='Paint', exact=True)

    # Targets: a painted straw boss on a swivel, for posts, walls and ropes.
    def bull(m, part=None):
        q = part or m
        q.lathe([(0, -.06), (.44, -.06), (.47, -.045), (.48, -.02), (0, -.02)], WOODD, 'Wood', (0, 0, 0), (90, 0, 0), seg=28)
        q.torus(.48, .06, 'd9b860', 'Hay', (0, 0, -.005), (90, 0, 0), seg=28, rs=7, exact=True, colorfn=lambda c, b: mixc(b, hexc('b8923e'), .5 + .5 * math.sin(math.atan2(c.z, c.x) * 22 + c.y * 40)))
        for i, (rr, c) in enumerate(((.45, RED), (.36, 'fbf3df'), (.265, RED), (.165, 'fbf3df'), (.08, 'f2b81e'))):
            q.lathe([(0, .0), (rr - .008, 0), (rr, -.006), (rr, -.03)] if i < 4 else [(0, 0), (rr, 0), (rr, -.03)], c, 'Paint', (0, 0, .044 + i * .006), (90, 0, 0), vary=0, seg=28 if rr > .2 else 20, exact=True)
        for i in range(6):
            a = i / 6 * math.tau + .3; q.torus(.064, .012, 'a0763a', 'Cloth', (math.cos(a) * .48, math.sin(a) * .48, 0), (0, 0, math.degrees(a)), seg=8, rs=4, scale=(1, 1, 1.3), exact=True)
    def ring(n, R): return [(math.cos(i / n * math.tau) * R, math.sin(i / n * math.tau) * R) for i in range(n)]
    m = Model('TargetPost', 'Props', aodist=.3, moss=.6, mossh=.25)      # stands on the ground, bullseye 2.6 m up
    m.tube([(0, -.2, -.10), (0, 1.2, -.11), (0, 2.75, -.10)], [.085, .075, .07], '8a5a34', 'Wood', 14); m.lathe([(0, 0), (.09, 0), (.10, .03), (.02, .12), (0, .125)], BEET, 'Paint', (0, 2.725, -.10))
    m.box((.2, .08, .06), IRON, 'Metal', (0, 2.15, -.028), bevel=.012); stud(m, (0, 2.15, .0012), .02, STEEL, face='z')
    for s in (-1, 1): m.beam((s * .42, -.05, -.10), (0, .75, -.10), .04, WOOD, 'Wood')
    for k in range(3): m.rock((.36 - k * .05, .2, .3), tone(STONE, STONED, k / 2), ((k - 1) * .2, .05, -.04 - .12 * (k % 2)), (0, k * 50, 0), cuts=8, seed=k + 80, sub=1, bevel=.02)
    b = m.part('Bull', (0, 2.15, 0)); bull(m, b)
    for v in b.bm.verts: v.co.y += 2.15
    m = Model('TargetWall', 'Props', aodist=.3)      # bolted flat to a cliff, barn or hay wall
    m.box((.16, .16, .30), STEELD, 'Metal', (0, 0, -.20), bevel=.02); m.lathe([(0, 0), (.14, 0), (.15, .03), (0, .05)], STEELD, 'Metal', (0, 0, -.36), (90, 0, 0))
    for a in range(4): stud(m, (math.cos(a * 1.57 + .78) * .1, math.sin(a * 1.57 + .78) * .1, -.31), .014, STEEL, face='z')
    b = m.part('Bull', (0, 0, 0)); bull(m, b)
    m = Model('TargetBalloon', 'Props', aodist=.5)      # hangs below a beet balloon
    b = m.part('Bull', (0, 0, 0)); bull(m, b)
    b.torus(.04, .01, IRON, 'Metal', (0, .53, 0), (0, 90, 0), seg=12, rs=5)
    f = m.part('Balloon', (0, .55, 0))
    for s in (-1, 1): f.tube([(s * .30, .44, 0), (s * .16, 1.2, 0), (s * .03, 1.62, 0)], .009, 'c9a05a', 'Cloth', 6, curve=3, exact=True)
    f.lathe([(0, 1.60), (.045, 1.61), (.06, 1.64), (.04, 1.67), (.05, 1.69), (.10, 1.80), (.36, 2.15), (.68, 2.62), (.80, 3.05), (.72, 3.45), (.44, 3.74), (.16, 3.82), (0, 3.80)], BEET, 'Glaze', curve=2, seg=24, exact=True,
            colorfn=lambda c, b: mixc(mixc(b, hexc('e86aa0'), .5 if int((math.atan2(c.z, c.x) / math.tau * 12 + 12) % 2) else 0), hexc('ffffff'), .25 * _sm((c.y - 3.2) / .5) * _sm((c.x + c.z * .3) / .5)))
    beets.greens(f, 7, 0, .95, .45, 8, (0, 3.74, 0), 5, 'Leafy', 1.0)

    m = Model('Lever', 'Props', aodist=.2, dark=1, top=0)
    m.box((.62, .74, .09), STEELD, 'Metal', (0, 0, 0), bevel=.035, seg=3); m.box((.52, .64, .03), '6a717d', 'Metal', (0, 0, .045), bevel=.012)
    for y in (-.285, .285):
        m.box((.46, .07, .012), 'f2c230', 'Paint', (0, y, .062), bevel=.003)
        for i in range(6):
            x0 = -.22 + i * .08; m.prism([(x0, y - .035), (x0 + .035, y - .035), (x0 + .065, y + .035), (x0 + .03, y + .035)], .012, DARK, 'Paint', (0, 0, .066), bevel=.002)
    for x in (-.25, .25):
        for y in (-.31, .31): stud(m, (x, y, .06), .022, BRASS, face='z')
    m.box((.07, .38, .03), '2b2d35', 'Rubber', (0, .04, .06), bevel=.012)
    m.lathe([(0, 0), (.15, 0), (.16, .02), (.14, .06), (.10, .07), (0, .07)], BRASS, 'Metal', (0, 0, .055), (90, 0, 0))
    for i in range(6): a = i / 6 * math.tau; stud(m, (math.cos(a) * .12, math.sin(a) * .12, .115), .01, 'f5d27a', face='z')
    h = m.part('Handle', (0, 0, .12)); h.tube([(0, 0, .12), (0, .20, .145), (0, .40, .16)], [.030, .022, .020], STEEL, 'Metal', 14, curve=3); h.lathe([(0, -.07), (.045, -.06), (.062, 0), (.045, .06), (0, .07)], 'e0303a', 'Glaze', (0, .45, .165), curve=3)
    h.torus(.034, .01, BRASS, 'Metal', (0, .37, .158), seg=16, rs=6)


def gates():
    """Farm gate with a chain and padlock that can burst, plus fences."""
    m = Model('Gate', 'Props', aodist=.6, moss=.7, mossh=.3)
    r = random.Random(11)
    for s in (-1, 1):
        X = s * 1.98
        m.box((.46, 2.5, .46), '93603a', 'Wood', (X, 1.35, 0), bevel=.06, seg=3, taper=.93, grain=1)
        m.rock((.92, .5, .9), STONE, (X, .16, 0), (0, 20 * s, 0), cuts=10, seed=40 + s, boxy=.8, bevel=.04, keep=.85)
        for k in range(3): a_ = k * 2.1 + s; m.rock((.22, .14, .2), STONED, (X + math.cos(a_) * .46, .04, math.sin(a_) * .46), (0, k * 60, 0), cuts=6, seed=50 + k + s * 3, sub=1, bevel=.015)
        for y in (.62, 1.95):
            m.box((.50, .10, .50), IRON, 'Metal', (X, y, 0), bevel=.02, seg=2)
            for q in range(4):
                M = Matrix.Rotation(q * math.pi / 2, 4, 'Y'); stud(m, tuple(Vector((X, y, 0)) + M @ Vector((0, 0, .249))), .016, STEEL, face=(90, q * 90, 0))
        # hinge pins on the gate side of the post
        for y in (.48, 1.52): m.cyl(.035, .2, IRON, 'Metal', (s * 1.76, y, .0), seg=12, bevel=.008); m.box((.09, .05, .05), IRON, 'Metal', (s * 1.71 + s * .05, y + .12, 0), bevel=.01)
        m.box((.60, .10, .60), WOODD, 'Wood', (X, 2.62, 0), bevel=.03, seg=2); m.box((.52, .06, .52), WOOD, 'Wood', (X, 2.70, 0), bevel=.02)
        m.lathe([(.40, 0), (.37, .05), (.05, .36), (0, .38)], BEET, 'Wood', (X, 2.72, 0), (0, 45, 0), seg=4, smooth=False)
        m.lathe([(0, 0), (.05, .0), (.06, .04), (.035, .07), (.06, .12), (.04, .16), (0, .17)], BRASS, 'Metal', (X, 3.06, 0), seg=16)
    for s, nm in ((-1, 'DoorL'), (1, 'DoorR')):
        d = m.part(nm, (s * 1.74, 0, 0))
        for i in range(6):
            x, h = s * (1.60 - i * .283), 1.78 + .62 * math.sin((i + .6) / 6 * math.pi * .5)
            w = .26; top = [(w / 2 * math.cos(t), h + w * .42 * math.sin(t)) for t in [k / 6 * math.pi for k in range(7)]]
            out = [(-w / 2, 0), (w / 2, 0)] + top
            d.prism([(px + x, py + .10) for px, py in out], .075, tone('b88650', 'd2a468', r.random()), 'Wood', (0, 0, 0), bevel=.018, grain=1, vary=.1)
            for y in (.48, 1.52):
                for dx in (-.06, .06): stud(d, (x + dx, y, .036), .013, IRON, face='z')
        for y in (.48, 1.52):
            d.plank((1.68, .17, .07), WOOD, (s * .895, y, -.068), bevel=.02, seg=2)
            # strap hinge with a curled tail
            d.box((.86, .07, .016), IRON, 'Metal', (s * 1.31, y, .046), bevel=.006)
            d.prism([(0, -.035), (.10, -.012), (.10, .012), (0, .035)], .016, IRON, 'Metal', (s * .88 - (.10 if s > 0 else 0), y, .046), (0, 0 if s > 0 else 180, 0), bevel=.004)
            d.torus(.03, .009, IRON, 'Metal', (s * .86, y + .03, .05), (90, 0, 0), seg=14, rs=6, arc=.75)
            for xx in (1.0, 1.25, 1.5): stud(d, (s * xx, y, .0525), .013, '50555f', face='z')
            d.cyl(.042, .22, IRON, 'Metal', (s * 1.745, y, .02), bevel=.008)
        d.beam((s * 1.62, .56, -.068), (s * .18, 1.44, -.068), .068, WOOD, square=True)
    # chain in two halves, so each can whip away when it breaks
    for s, nm in ((-1, 'ChainL'), (1, 'ChainR')):
        c = m.part(nm, (s * 1.76, 1.55, .14))
        n = 13
        for i in range(n):
            t = i / n; x = s * 1.76 * (1 - t); y = 1.55 - math.sin(t * math.pi / 2) * .40 - .03 * t
            ang = math.degrees(math.atan2(-math.cos(t * math.pi / 2) * .63, -s * 1.76)) if s < 0 else math.degrees(math.atan2(-math.cos(t * math.pi / 2) * .63, -1.76))
            c.tube([(x + math.cos(a) * .088 * math.cos(math.radians(ang)) - math.sin(a) * .046 * math.sin(math.radians(ang)) * (i % 2), y + math.cos(a) * .088 * math.sin(math.radians(ang)) + math.sin(a) * .046 * math.cos(math.radians(ang)) * (i % 2), .15 + math.sin(a) * .046 * (1 - i % 2)) for a in [k / 12 * math.tau for k in range(12)]], .0155, '4a4e5a', 'Metal', 8, closed=True)
    l = m.part('Lock', (0, 1.10, .17))
    l.torus(.11, .03, STEEL, 'Metal', (0, 1.07, .19), (90, 0, 0), seg=28, rs=12, arc=.5)
    for x in (-.11, .11): l.cyl(.03, .1, STEEL, 'Metal', (x, 1.04, .19), seg=12)
    l.box((.38, .32, .14), BRASS, 'Metal', (0, .88, .19), bevel=.06, seg=4)
    l.box((.31, .25, .15), 'f5cf7a', 'Metal', (0, .88, .19), bevel=.04, seg=3)
    l.prism([(-.05, .06), (.05, .06), (.06, -.02), (0, -.08), (-.06, -.02)], .02, 'b07a20', 'Metal', (0, .89, .265), bevel=.006)
    l.cyl(.02, .02, DARK, 'Rubber', (0, .905, .275), (90, 0, 0), seg=12); l.box((.014, .045, .02), DARK, 'Rubber', (0, .878, .275), bevel=0)
    for x in (-.13, .13):
        for y in (.77, .99): stud(l, (x, y, .2575), .012, 'fff0b0', face='z')

    # Three rough rails on leaning posts, 3 m long.
    m = Model('Fence', 'Props', aodist=.4, moss=.5, mossh=.25); r = random.Random(8)
    m.box((.17, 1.36, .15), '8a5e38', 'Wood', (-1.5, .56, 0), (2, 0, 3), bevel=.035, seg=2, grain=1, taper=(.85, .9))
    for y in (.30, .66, 1.00):
        m.box((3.12, .135, .065), tone('b08454', 'c9a06a', r.random()), 'Wood', (0, y + r.uniform(-.03, .03), .085), (r.uniform(-2, 2), 0, r.uniform(-1.6, 1.6)), bevel=.026, seg=2, jit=.010, vary=.14, grain=0)
        stud(m, (-1.5, y, .1155), .02, '3a3d46', face='z', seg=6)
    m = Model('FencePost', 'Props', aodist=.4, moss=.5, mossh=.25); m.box((.17, 1.36, .15), '8a5e38', 'Wood', (0, .56, 0), (-2, 8, -2), bevel=.035, seg=2, grain=1, taper=(.85, .9))

    # hay: plump bales tied with twine
    def bale(m, w, h, d, at, r, tw=True):
        m.box((w, h, d), mixc(hexc(HAY), hexc('e8cc7a'), r.random() * .6), 'Hay', at, (0, r.uniform(-1.5, 1.5), 0), bevel=.085, seg=3, sub=0, vary=.07, wear=1.08)
        if tw:
            for s in (-1, 1): m.box((.030, h + .012, d + .012), '9a6a2a', 'Cloth', (at[0] + s * w * .24, at[1], at[2]), bevel=.010)
    m = Model('HayWall', 'Props', aodist=1.2); r = random.Random(9)
    for row in range(5):
        for k in range(5 if row % 2 else 4):
            w = 1.0 if not (row % 2 and k in (0, 4)) else .5
            x = -2 + (k + .5) if not row % 2 else (-1.75 if k == 0 else 1.75 if k == 4 else -2 + k)
            bale(m, w * .992, .79, 1.0 + r.uniform(-.09, .07), (x, .40 + row * .79, r.uniform(-.035, .035)), r, w > .6)
    for i in range(46):
        x, y, s = r.uniform(-1.9, 1.9), r.choice([.79 * k + .02 for k in range(1, 5)] + [3.90]), r.choice((-1, 1))   # top row: on the bale, not above it
        m.tube([(x, y, s * .36), (x + r.uniform(-.08, .08), y + r.uniform(.0, .06), s * r.uniform(.54, .62)), (x + r.uniform(-.14, .14), y - r.uniform(0, .10), s * r.uniform(.60, .70))], [.009, .007, .002], 'e8cc7a', 'Hay', 4, exact=True)
    m = Model('HayBale', 'Props', aodist=.5); bale(m, 1.2, .75, .8, (0, .375, 0), random.Random(1))
    m = Model('HayRoll', 'Props', aodist=.6, dark=.8)
    hayc = lambda c, b: mixc(mixc(b, hexc('f0d890'), _sm((c.x + .7) / 1.4) * .0 + .25 * _nz.noise(c * 6) + .1), hexc('b89040'), .35 * _sm((.6 - abs(c.y)) / .6) * 0)
    m.lathe([(0, -.63), (.30, -.645), (.60, -.63), (.69, -.585), (.725, -.5), (.74, -.25), (.745, 0), (.74, .25), (.725, .5), (.69, .585), (.60, .63), (.30, .645), (0, .63)], HAY, 'Hay', (0, .70, 0), (0, 0, 90), seg=36, exact=True,
            colorfn=lambda c, b: mixc(b, hexc('f2dc96') if abs(c.y) < .6 else hexc('b8903e'), .35 if abs(c.y) < .6 else .4))
    for s in (-1, 1): m.tube([(s * .64, .70 + math.sin(t * .42) * t * .0145, math.cos(t * .42) * t * .0145) for t in range(3, 44)], [.02 - .006 * t / 44 for t in range(3, 44)], '9a7430', 'Hay', 6, exact=True)
    for x in (-.32, 0, .32): m.torus(.748, .013, 'c8462e' if x == 0 else '9a6a2a', 'Cloth', (x, .70, 0), (0, 0, 90), seg=40, rs=5)
    def _lerp(pts, u):
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            if u <= u1: return v0 + (v1 - v0) * (u - u0) / (u1 - u0)
        return pts[-1][1]
    for i in range(34):   # loose straws rooted on the roll's actual surface (side bulge / domed ends)
        a = r.uniform(0, math.tau); x = r.uniform(-.6, .6); R = _lerp([(0, .745), (.25, .74), (.5, .725), (.585, .69), (.63, .60)], abs(x)) - .006
        if i % 3 == 0: sx = r.choice((-1, 1)); R = r.uniform(.2, .7); x = sx * (_lerp([(0, .63), (.30, .645), (.60, .63), (.69, .585), (.725, .5)], R) - .006)
        p0 = Vector((x, .70 + math.sin(a) * R, math.cos(a) * R)); d = Vector((r.uniform(-.1, .1) + (.12 * math.copysign(1, x) if i % 3 == 0 else 0), math.sin(a), math.cos(a))).normalized()
        t = Vector((1, 0, 0)).cross(d).normalized() * r.uniform(-.08, .08)
        m.tube([p0, p0 + d * .05 + t, p0 + d * .07 + t * 2 + Vector((0, -.04, 0))], [.008, .006, .002], 'ecd488', 'Hay', 4, exact=True)


def ritual():
    """Standing stones, the well and the soul pylons."""
    for i in range(3):
        m = Model(f'Stone{i}', 'Props', aodist=.8)
        r = random.Random(i + 3); H = (3.1, 2.7, 3.5)[i]
        m.rock((1.35, H, .95), STONEL, (0, H * .42, -.18), (3, 8, 2), cuts=16, seed=140 + i, boxy=.75, bevel=.04, keep=.8); m.rock((.9, H * .5, .7), STONE, (.62, H * .18, -.05), (0, 30, -8), seed=150 + i, boxy=.7, bevel=.03); m.rock((.8, H * .36, .7), STONE, (-.62, H * .12, .1), (0, 70, 8), seed=160 + i, boxy=.7, bevel=.03)
        m.lathe([(0, 0), (.16, .0), (.30, .06), (.36, .14), (.35, .18), (.30, .17), (.20, .09), (0, .06)], STONE, 'Rock', (0, .74, .46)); m.rock((.5, .6, .5), STONE, (0, .45, .34), seed=170 + i, boxy=.8, bevel=.02)      # cradle
        g = m.part('Glow', (0, 1.2, .4))
        g.torus(.31, .020, 'b7a8ff', 'Emit', (0, .925, .46), seg=32, rs=8, vary=0)
        for k in range(8):
            x, y = r.uniform(-.12, .12), 1.12
            pts = []
            for j in range(7):
                pts.append((x, y, .355 - max(0, y - 1) * .045 - abs(x) * .20)); x += r.uniform(-.15, .15); y += r.uniform(.12, H * .105) * (1 if k < 5 else -.9)
            g.tube(pts, [.017, .020, .017, .014, .011, .007, .002], '9d8cff', 'Emit', 6, vary=0)

    # The well: a real shaft in the middle of a cracked stone floor. Twelve cap wedges lift out when it opens.
    m = Model('PortalBase', 'Props', aodist=1)
    r = random.Random(5)
    for ring_, (R, n) in enumerate(((2.10, 12), (3.15, 17), (4.25, 23), (5.35, 28))):
        for i in range(n):
            a = (i + r.uniform(-.06, .06) + (ring_ % 2) * .5) / n * 360
            m.box((2 * math.pi * R / n * .95, .36 - ring_ * .05, 1.04), mixc(hexc(STONE), hexc(STONEL), r.random()), 'Rock', (math.sin(math.radians(a)) * R, .1 - ring_ * .012 + r.uniform(-.025, .025), math.cos(math.radians(a)) * R), (r.uniform(-1.8, 1.8), a, r.uniform(-1.8, 1.8)), bevel=.04, seg=2)
    for i in range(16): a = i / 16 * 360; m.box((.60, .34, .40), mixc(hexc(STONE), hexc(STONEL), r.random()), 'Rock', (math.sin(math.radians(a)) * 1.50, .40, math.cos(math.radians(a)) * 1.50), (r.uniform(-2, 2), a, 0), bevel=.045, seg=2)
    m.lathe([(2.7, .0), (1.3, .03)], '5a554c', 'Rock')      # grout under the stones, over the hole in the ground
    m.lathe([(1.42, .30), (1.30, .3), (1.30, -2.7), (1.42, -2.7), (1.42, .30)], '8d8678', 'Rock', colorfn=lambda c, b: mixc(hexc('1a1430'), b, max(0, min(1, (c.y + 2.3) / 2.5))))
    for k in range(5):
        for i in range(9): a = (i + (k % 2) * .5) / 9 * 360; m.box((.86, .44, .10), mixc(hexc('2a2340'), hexc('a49c8c'), max(0, 1 - k * .26) * r.uniform(.8, 1)), 'Rock', (math.sin(math.radians(a)) * 1.29, .05 - k * .48, math.cos(math.radians(a)) * 1.29), (0, a, 0), bevel=.03)
    v = m.part('Vortex', (0, -2.2, 0)); v.lathe([(0, -.10), (.5, -.06), (1.0, .0), (1.29, .10)], '7a4cff', 'Vortex', (0, -2.2, 0))
    for i in range(12):
        a0, a1 = i / 12 * math.tau, (i + 1) / 12 * math.tau; am = (a0 + a1) / 2
        c = m.part(f'Cap{i}', (math.sin(am) * .75, .50, math.cos(am) * .75))
        arc = [(math.sin(a0 + (a1 - a0) * k / 3) * 1.34, math.cos(a0 + (a1 - a0) * k / 3) * 1.34) for k in range(4)]; inn = [(math.sin(a1) * .34, math.cos(a1) * .34), (math.sin(a0) * .34, math.cos(a0) * .34)]
        b = bmesh.new(); f = b.faces.new([b.verts.new((x, .46, z)) for x, z in arc + inn]); ex = bmesh.ops.extrude_face_region(b, geom=[f]); bmesh.ops.translate(b, verts=[q for q in ex['geom'] if isinstance(q, bmesh.types.BMVert)], vec=(0, .17, 0)); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        es = [e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6]; lt = set(bmesh.ops.bevel(b, geom=es, offset=.022, segments=2, profile=.5, affect='EDGES')['faces'])
        c.add(b, mixc(hexc(STONE), hexc(STONEL), r.random()), 'Rock', light=lt)
    c = m.part('CapHub', (0, .55, 0)); c.lathe([(0, .44), (.33, .44), (.345, .46), (.345, .64), (.32, .68), (0, .70)], STONEL, 'Rock'); beets.bulb(c, 28, pos=(0, .69, 0), scale=(1.3, .35, 1.3), fn=lambda q, b: hexc(BRASS), mat='Metal')
    for k in range(6):      # one branching crack towards each stone, lit when that stone wakes
        g = m.part(f'Crack{k}', (0, .3, 0))
        a = math.radians(k * 60 + 30); R = 1.72; pts = []
        while R < 6.1: pts.append((math.cos(a) * R, .315 - (R - 1.7) * .038, math.sin(a) * R)); R += r.uniform(.35, .6); a += r.uniform(-.09, .09)
        g.tube(pts, [.05] * (len(pts) - 1) + [.02], 'a796ff', 'Emit', 6, flat=.4, vary=0)
        for p0 in pts[1::2]:
            b0 = math.atan2(p0[2], p0[0]) + r.choice((-1, 1)) * .12; R = math.hypot(p0[0], p0[2]); br = [p0]
            for q in range(4): R += r.uniform(.15, .4); b0 += math.copysign(r.uniform(.05, .13), b0 - math.atan2(p0[2], p0[0])); br.append((math.cos(b0) * R, .315 - (R - 1.7) * .038, math.sin(b0) * R))
            g.tube(br, [.032, .028, .022, .015, .004], '8f7cf5', 'Emit', 6, flat=.4, vary=0)
    g = m.part('Glow', (0, .585, 0)); g.torus(1.50, .040, 'd6ccff', 'Emit', (0, .585, 0), seg=48, rs=8, vary=0)

    m = Model('SoulPylon', 'Props', aodist=1)
    m.lathe([(1.15, 0), (1.18, .05), (1.18, .22), (1.10, .28), (.86, .28), (.82, .46), (.74, .52), (0, .52)], STONE, 'Rock'); m.lathe([(.52, 0), (.48, .3), (.40, 2.4), (.34, 3.9), (.40, 4.0), (.46, 4.12), (.40, 4.22), (0, 4.24)], STONEL, 'Rock', (0, .5, 0), seg=8, smooth=False)
    for y in (1.2, 2.5, 3.8): m.torus(.515 - y * .042, .045, BRASS, 'Metal', (0, y, 0), seg=32, rs=10)
    for i in range(4): a = i * 1.571 + .785; m.tube([(math.cos(a) * .30, 4.45, math.sin(a) * .30), (math.cos(a) * .72, 4.68, math.sin(a) * .72), (math.cos(a) * .86, 5.15, math.sin(a) * .86), (math.cos(a) * .60, 5.68, math.sin(a) * .60), (math.cos(a) * .36, 5.86, math.sin(a) * .36)], [.11, .10, .085, .055, .015], BRASS, 'Metal', 16, curve=4)
    m.lathe([(0, 0), (.16, .0), (.30, .06), (.36, .14), (.35, .18), (.30, .17), (.20, .09), (0, .06)], STONE, 'Rock', (0, .98, .66)); m.box((.26, .5, .34), STONE, 'Rock', (0, .76, .60), bevel=.05, seg=2)
    o = m.part('Orb', (0, 5.1, 0)); o.ball(.44, '8ad8ff', 'Emit', (0, 5.1, 0), sub=4, vary=0); o.torus(.60, .022, 'd6f4ff', 'Emit', (0, 5.1, 0), (24, 0, 12), seg=40, rs=8, vary=0)


def lamp(m, x, y, z, k=1.0):
    """A square iron lantern: flared roof with a ring, four corner posts, a glowing core and a little base dish."""
    S = lambda *q: tuple(v * k for v in q)
    P = (x, y, z)
    m.lathe([(0, .33), (.03, .33), (.04, .30), (.06, .27), (.2, .19), (.215, .17), (.18, .16), (0, .16)], DARK, 'Metal', P, (0, 45, 0), seg=4, smooth=False, scale=(k,) * 3, exact=True)
    m.torus(.035 * k, .009 * k, DARK, 'Metal', (x, y + .36 * k, z), (90, 0, 0), seg=16, rs=6)
    m.lathe([(0, -.19), (.1, -.19), (.15, -.15), (.15, -.12), (.13, -.11), (0, -.11)], DARK, 'Metal', P, (0, 45, 0), seg=4, smooth=False, scale=(k,) * 3, exact=True)
    m.lathe([(0, -.24), (.03, -.23), (.04, -.19), (0, -.19)], DARK, 'Metal', P, seg=8, scale=(k,) * 3, exact=True)
    m.lathe([(0, -.11), (.1, -.105), (.12, .0), (.11, .12), (.09, .16), (0, .16)], 'ffc24a', 'Emit', P, (0, 45, 0), seg=4, smooth=False, scale=(k,) * 3, vary=0, exact=True,
            colorfn=lambda c, b: mixc(hexc('fff0b0'), b, min(1, abs(c.y - .02) * 8)))
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4; cx, cz = math.cos(a), math.sin(a)
        m.box(S(.024, .29, .024), DARK, 'Metal', (x + cx * .125 * k, y + .025 * k, z + cz * .125 * k), (0, -math.degrees(a), 0), bevel=.005 * k)
    for yy in (-.06, .1):
        for i in range(4):
            a = i * math.pi / 2; m.box(S(.2, .012, .012), DARK, 'Metal', (x + math.cos(a) * .102 * k, y + yy * k, z + math.sin(a) * .102 * k), (0, -math.degrees(a) + 90, 0), bevel=0)


def machines():
    """The mine lift: a head frame that stays put and a cage that really travels."""
    m = Model('Elevator', 'Props', aodist=1, moss=.6, mossh=.4)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.26, 5.4, .26), WOOD, 'Wood', (sx * 1.72, 2.7, sz * 1.72), bevel=.04, seg=2, grain=1); m.box((.5, .3, .5), STONE, 'Rock', (sx * 1.72, .10, sz * 1.72), bevel=.05, seg=2); m.box((.30, .10, .30), STEELD, 'Metal', (sx * 1.72, 3.9, sz * 1.72), bevel=.015)
    for s in (-1, 1): m.plank((3.95, .26, .24), WOODL, (0, 5.15, s * 1.72), bevel=.03, seg=2); m.plank((.24, .26, 3.95), WOODL, (s * 1.72, 5.15, 0), bevel=.03, seg=2)
    for s in (-1, 1): m.beam((s * 1.72, 3.2, -1.72), (s * 1.72, 5.0, 1.0), .075, WOODD, square=True); m.beam((s * 1.72, 3.2, 1.72), (s * 1.72, 5.0, -1.0), .075, WOODD, square=True)
    m.beam((-1.72, 3.2, -1.72), (1.0, 5.0, -1.72), .075, WOODD, square=True); m.beam((1.72, 3.2, -1.72), (-1.0, 5.0, -1.72), .075, WOODD, square=True)
    for s in (-1, 1):      # tin roof
        for i in range(9): m.box((.50, .05, 2.45), '8d94a0' if i % 2 else '9aa2ae', 'Metal', (-2.0 + i * .50, 6.0, s * 1.02), (s * 27, 0, 0), bevel=.012)
    m.beam((-2.2, 6.56, 0), (2.2, 6.56, 0), .07, WOODD)
    for s in (-1, 1): m.prism([(-1.75, 0), (1.75, 0), (0, 1.10)], .07, 'a8452c', 'Wood', (s * 1.78, 5.30, 0), (0, 90, 0))
    m.lathe([(0, -.09), (.40, -.09), (.52, -.11), (.54, -.08), (.47, -.04), (.47, .04), (.54, .08), (.52, .11), (.40, .09), (0, .09)], STEELD, 'Metal', (0, 5.15, 0), (0, 0, 90)); m.beam((-1.72, 5.15, 0), (1.72, 5.15, 0), .07, BRASS, 'Metal')
    for i in range(4):      # plank apron round the shaft mouth
        for s in (-1, 1): m.plank((.31, .12, 5.1), WOODL, (s * (1.46 + i * .315), .05, 0), bevel=.02); m.plank((2.62, .12, .31), WOODL, (0, .05, s * (1.46 + i * .315)), bevel=.02)
    for z in (-1.72,): m.plank((3.3, .16, .08), WOOD, (0, 1.0, z)); m.plank((3.3, .16, .08), WOOD, (0, .5, z))
    for s in (-1, 1): m.plank((.08, .16, 3.3), WOOD, (s * 1.72, 1.0, 0)); m.plank((.08, .16, 3.3), WOOD, (s * 1.72, .5, 0))
    m.text('ROOT HOLLOW', .30, '5a1f22', (0, 4.72, 1.80), (0, 180, 0), .016); m.plank((2.5, .42, .06), 'd9b27a', (0, 4.72, 1.765), bevel=.02, seg=2); m.plank((2.7, .56, .05), '6b4226', (0, 4.72, 1.735), bevel=.02, seg=2)
    for x in (-1.2, 1.2): stud(m, (x, 4.92, 1.794), .02, IRON, face='z'); stud(m, (x, 4.52, 1.794), .02, IRON, face='z')
    for s_ in (-1, 1):
        m.box((.06, .06, .5), IRON, 'Metal', (s_ * 1.72, 3.3, 1.98), bevel=.01); m.tube([(s_ * 1.72, 3.3, 2.22), (s_ * 1.72, 3.18, 2.22)], .01, DARK, 'Metal', 6)
        lamp(m, s_ * 1.72, 2.9, 2.22, .8)
    for k in range(8): a = k / 8 * math.tau; m.beam((-1.62, 5.15, 0), (-1.62, 5.15 + math.sin(a) * .5, math.cos(a) * .5), .025, STEELD, 'Metal', seg=6)
    m.torus(.52, .03, STEELD, 'Metal', (-1.62, 5.15, 0), (0, 0, 90), seg=32, rs=8)
    m.tube([(-1.62, 5.6, .05), (-.8, 5.35, .05), (0, 5.2, .05)], .025, '6a5a44', 'Cloth', 8)

    m = Model('Cage', 'Props', aodist=.8, dark=.85)      # 2.4 m square, floor at 0, open at the front behind two sliding gates
    for i in range(7): m.plank((2.36, .10, .325), WOODL, (0, -.02, -1.0 + i * .333), bevel=.02, seg=2)
    for s in (-1, 1): m.box((.08, .16, 2.4), STEELD, 'Metal', (s * 1.18, -.04, 0), bevel=.02); m.box((2.4, .16, .08), STEELD, 'Metal', (0, -.04, s * 1.18), bevel=.02); m.box((.08, .12, 2.4), STEELD, 'Metal', (s * 1.18, 2.62, 0), bevel=.02); m.box((2.4, .12, .08), STEELD, 'Metal', (0, 2.62, s * 1.18), bevel=.02)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.10, 2.7, .10), STEELD, 'Metal', (sx * 1.16, 1.3, sz * 1.16), bevel=.02, seg=2)
    for i in range(6): m.plank((2.4, .05, .38), '8d94a0', (0, 2.70, -1.0 + i * .40)) if False else m.box((2.4, .04, .385), '8d94a0', 'Metal', (0, 2.70, -1.0 + i * .40), bevel=.01)
    for s in (-1, 1):      # wire mesh sides
        for k in range(9): m.beam((s * 1.16, .04, -1.1 + k * .275), (s * 1.16, 2.58, -1.1 + k * .275), .0085, '7c8490', 'Metal')
        for k in range(8): m.beam((s * 1.16, .3 + k * .3, -1.12), (s * 1.16, .3 + k * .3, 1.12), .0085, '7c8490', 'Metal')
    for k in range(9): m.beam((-1.1 + k * .275, .04, -1.16), (-1.1 + k * .275, 2.58, -1.16), .0085, '7c8490', 'Metal')
    for k in range(8): m.beam((-1.12, .3 + k * .3, -1.16), (1.12, .3 + k * .3, -1.16), .0085, '7c8490', 'Metal')
    for s in (-1, 1):      # kick plates and riveted corner gussets
        m.box((.03, .28, 2.25), '6a717d', 'Metal', (s * 1.165, .20, 0), bevel=.008)
        for k in range(8): stud(m, (s * 1.1795, .20, -.98 + k * .28), .012, STEEL, face='x' if s > 0 else '-x')
    m.box((2.25, .28, .03), '6a717d', 'Metal', (0, .20, -1.165), bevel=.008)
    for k in range(8): stud(m, (-.98 + k * .28, .20, -1.1795), .012, STEEL, face='-z')
    for sx in (-1, 1):
        for sz in (-1, 1):
            for y in (.12, 2.5): m.prism([(0, 0), (.22, 0), (0, .22 if y < 1 else -.22)], .02, STEELD, 'Metal', (sx * 1.118, y, sz * 1.19), (0, 0 if sx < 0 else 180, 0), bevel=.004)
    m.box((.5, .16, .02), BRASS, 'Metal', (0, 2.38, -1.1755), bevel=.006); m.text('LIFT', .1, '2a1a12', (0, 2.38, -1.1885), (0, 0, 0), .006)
    m.tube([(0, 2.7, 0), (0, 3.0, 0)], .05, BRASS, 'Metal', 12); q = m.part('Rope', (0, 2.95, 0)); q.tube([(0, 2.95, 0), (0, 3.95, 0)], .032, '6a5a44', 'Cloth', 10, exact=True)
    m.box((.20, .34, .08), STEELD, 'Metal', (.86, 1.25, -1.10), bevel=.02, seg=2); m.ball(.045, '58e06a', 'Emit', (.86, 1.33, -1.06)); m.ball(.045, 'e0403a', 'Emit', (.86, 1.20, -1.06))
    m.cyl(.11, .05, DARK, 'Metal', (0, 2.56, 0), r2=.05); m.lathe([(.07, 0), (.085, -.06), (.06, -.13), (0, -.15)], 'ffc24a', 'Emit', (0, 2.54, 0), curve=2)
    for s, nm in ((-1, 'GateL'), (1, 'GateR')):
        g = m.part(nm, (s * 1.12, 0, 1.16))
        for k in range(5): g.beam((s * (1.10 - k * .262), .06, 1.16), (s * (1.10 - k * .262), 1.9, 1.16), .017, BRASS, 'Metal')
        for y in (.08, 1.0, 1.88): g.beam((s * 1.12, y, 1.16), (s * .04, y, 1.16), .024, BRASS, 'Metal')
        g.beam((s * 1.10, .1, 1.16), (s * .05, .98, 1.16), .013, BRASS, 'Metal'); g.beam((s * 1.10, 1.86, 1.16), (s * .05, 1.02, 1.16), .013, BRASS, 'Metal')

    m = Model('LiftRails', 'Props', aodist=1, moss=.5, mossh=.5)      # the cave end: guide rails hanging from the roof
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.20, 25, .20), '5a3f28', 'Wood', (sx * 1.42, 12.4, sz * 1.42), bevel=.03, grain=1); m.box((.5, .34, .5), STONE, 'Rock', (sx * 1.45, .10, sz * 1.45), bevel=.05, seg=2)
    for k in range(6):
        y = 4.2 + k * 3.9
        for s in (-1, 1): m.box((3.0, .18, .14), WOODD, 'Wood', (0, y, s * 1.46), bevel=.025); m.box((.14, .18, 3.0), WOODD, 'Wood', (s * 1.46, y, 0), bevel=.025)
        m.ball(.085, 'ffc24a', 'Emit', (1.30, y - .16, 1.30), vary=0); m.cyl(.10, .05, DARK, 'Metal', (1.30, y - .05, 1.30), r2=.03)
    for i in range(8): m.plank((3.6, .10, .30), WOODL, (0, -.015, 1.45 + i * .31), bevel=.02) if i < 3 else None
    m = Model('Shaft', 'Props', aodist=2, ground=-11, fade=6, dark=.5, grime=.6)      # timbered pit under the lift, 10 m deep
    r = random.Random(2)
    for q in range(4):
        M = Matrix.Rotation(q * math.pi / 2, 4, 'Y')
        for k in range(12): m.box((3.2, .86, .14), mixc(hexc('6b4a2e'), hexc('3a2818'), k / 12 * .8 + r.random() * .2), 'Wood', matrix=M @ Matrix.Translation((0, -.42 - k * .88, 1.56)), bevel=.03, vary=.10, grain=0)
        m.box((3.5, 10.9, .05), '1c130c', 'Rock', matrix=M @ Matrix.Translation((0, -5.45, 1.67)), bevel=0)
        for x in (-1.38,): m.box((.20, 10.6, .20), '4a3220', 'Wood', matrix=M @ Matrix.Translation((x, -5.3, 1.38)), bevel=.03, grain=1)
        for k in range(3): m.box((3.0, .20, .16), '4a3220', 'Wood', matrix=M @ Matrix.Translation((0, -2.2 - k * 3.2, 1.42)), bevel=.03)
        if q % 2 == 0:
            for k in range(3): m.ball(.09, 'ffc24a', 'Emit', M @ Vector((1.0, -1.6 - k * 3.2, 1.40)), vary=0); m.cyl(.11, .05, DARK, 'Metal', M @ Vector((1.0, -1.49 - k * 3.2, 1.40)), r2=.03)
    m.box((3.4, .2, 3.4), '1a120c', 'Rock', (0, -10.6, 0), bevel=0)


def dressing():
    """Things that make it feel lived in."""
    m = Model('Lantern', 'Props', aodist=.4, moss=.6, mossh=.3)
    m.box((.20, 3.4, .20), '8a5a34', 'Wood', (0, 1.6, 0), bevel=.04, seg=2, grain=1, taper=.88); m.box((.15, .15, 1.45), WOOD, 'Wood', (0, 3.05, .55), bevel=.03, seg=2)
    m.beam((0, 2.4, .05), (0, 3.0, .65), .055, WOODD, square=True); m.lathe([(0, 0), (.14, 0), (.16, .03), (.03, .13), (0, .13)], BEET, 'Wood', (0, 3.285, 0), (0, 45, 0), seg=4, smooth=False)
    for y in (2.98, 2.42): stud(m, (0, y, .105), .016, IRON, face='z')
    m.box((.06, .04, .06), IRON, 'Metal', (0, 2.965, 1.05), bevel=.01); m.tube([(0, 2.95, 1.05), (0, 2.94, 1.05)], .011, DARK, 'Metal', 8)
    lamp(m, 0, 2.58, 1.05)
    for k in range(4): a_ = k * 1.6; m.rock((.2, .12, .17), STONE, (math.cos(a_) * .16, .04, math.sin(a_) * .16), (0, k * 40, 0), cuts=6, seed=k + 70, sub=1, bevel=.015)
    m = Model('WallLamp', 'Props', aodist=.2)
    m.prism([(-.07, -.13), (.07, -.13), (.08, -.1), (.08, .1), (.05, .14), (0, .16), (-.05, .14), (-.08, .1), (-.08, -.1)], .03, DARK, 'Metal', (0, 0, .0), bevel=.01)
    for y in (-.09, .11): stud(m, (0, y, .017), .012, '6a707c', face='z')
    m.tube([(0, .04, .01), (0, .13, .08), (0, .16, .15), (0, .12, .20)], .014, DARK, 'Metal', 10, curve=4)
    m.tube([(0, -.04, .016), (0, .0, .1), (0, .08, .12)], .008, DARK, 'Metal', 8, curve=3)
    m.torus(.025, .007, DARK, 'Metal', (0, .1, .205), (0, 90, 0), seg=12, rs=6)
    lamp(m, 0, -.09, .20, .72)

    m = Model('Barrel', 'Props', aodist=.4, moss=.4, mossh=.15)
    prof = [(.330, .0), (.335, .02), (.375, .20), (.402, .38), (.410, .50), (.402, .62), (.375, .80), (.335, .98), (.330, 1.0)]
    N = 18; r = random.Random(4); tn = [r.uniform(-.10, .10) for _ in range(N)]
    vs, fs = [], []
    for q, y in prof:
        for i in range(N):
            for k, e in ((0, .012), (.12, 0), (.5, -.006), (.88, 0)): a = (i + k) / N * math.tau; vs.append((math.cos(a) * (q - e), y, math.sin(a) * (q - e)))
    C = N * 4
    for j in range(len(prof) - 1):
        for i in range(C): fs.append((j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i))
    m.poly(vs, fs, WOOD, 'Wood', vary=0, grain=1, colorfn=lambda c, b: tuple(max(0, min(1, v * (1 + tn[int((math.atan2(c.z, c.x) / math.tau % 1) * N + .02) % N]))) for v in b))
    for y, q in ((.11, .358), (.27, .388), (.73, .388), (.89, .358)): m.lathe([(q - .004, -.03), (q + .012, -.026), (q + .014, .026), (q - .002, .03)], '565c68', 'Metal', (0, y, 0))
    for k in range(5): m.box((.125, .03, 2 * math.sqrt(max(0, .315 ** 2 - ((k - 2) * .13 + (.06 if k != 2 else 0) * (1 if k > 2 else -1)) ** 2))), tone(WOODL, WOOD, (k % 2) * .4), 'Wood', ((k - 2) * .13, .955, 0), bevel=.008, grain=2)
    m.cyl(.325, .02, WOODD, 'Wood', (0, .945, 0)); m.cyl(.325, .03, WOODL, 'Wood', (0, .035, 0))
    m.lathe([(0, 0), (.05, 0), (.05, .02), (.035, .03), (0, .03)], '6b4527', 'Wood', (.24, .97, 0), seg=12)
    m.lathe([(0, 0), (.04, 0), (.04, .015), (0, .02)], '6b4527', 'Wood', (0, .5, .405), (90, 0, 0), seg=12)
    for y, q in ((.11, .358), (.27, .388), (.73, .388), (.89, .358)):
        for k in range(6): a = k / 6 * math.tau + y; stud(m, (math.cos(a) * (q + .012), y, math.sin(a) * (q + .012)), .01, '7a8290', face=(90, 90 - math.degrees(a), 0), seg=6)

    m = Model('Bench', 'Props', aodist=.4, moss=.4, mossh=.12)
    r = random.Random(5)
    for z in (-.15, .0, .15): m.box((1.9, .07, .135), tone('9a6438', 'b47c4a', r.random()), 'Wood', (r.uniform(-.01, .01), .48 + r.uniform(-.004, .004), z), (0, r.uniform(-.4, .4), 0), bevel=.026, seg=3, vary=.08, grain=0)
    leg = [(-.24, 0), (-.17, 0), (-.13, .06), (-.1, .2), (-.1, .3), (-.13, .38), (-.21, .42), (-.22, .445), (.22, .445), (.21, .42), (.13, .38), (.1, .3), (.1, .2), (.13, .06), (.17, 0), (.24, 0), (.24, .03), (.18, .04), (.0, .1), (-.18, .04), (-.24, .03)]
    for s in (-1, 1):
        m.prism(leg, .06, IRON, 'Metal', (s * .70, 0, 0), (0, 90, 0), bevel=.012)
        m.torus(.05, .012, '50555f', 'Metal', (s * .70, .27, 0), (0, 0, 90), seg=16, rs=6)
        for z in (-.15, .0, .15): stud(m, (s * .70, .516, z), .013, '50555f', face='y')
    m.beam((-.68, .2, 0), (.68, .2, 0), .02, IRON, mat='Metal', seg=12)
    for s in (-1, 1): m.lathe([(0, 0), (.035, 0), (.035, .012), (0, .02)], IRON, 'Metal', (s * .67, .2, 0), (0, 0, 90 * s), seg=12)

    m = Model('Scarecrow', 'Props', aodist=.5)
    m.tube([(0, 0, 0), (0, 2.1, 0)], .055, WOODD, 'Wood', 14); m.tube([(-.92, 1.68, -.02), (.92, 1.68, -.02)], .042, WOODD, 'Wood', 12)
    m.blend([('ball', (0, 1.42, 0), .28, (1.05, 1.25, .72)), ('ball', (0, 1.16, 0), .26, (1.05, .8, .75))] + [('limb', [(s * .12, 1.66, 0), (s * .45, 1.70, 0), (s * .76, 1.66, 0)], [.16, .115, .125]) for s in (-1, 1)], 'c8483a', 'Cloth', voxel=.02, tris=1800, colorfn=lambda c, b: hexc('f2e3c0') if (c.x * 9) % 1 < .16 or (c.y * 9) % 1 < .16 else b)
    m.blend([('ball', (0, 1.20, .02), .285, (1.04, .62, .80)), ('ball', (0, 1.42, .16), .16, (1.05, 1.2, .55))] + [('limb', [(s * .14, 1.08, 0), (s * .16, .85, 0), (s * .17, .62, 0)], [.16, .135, .145]) for s in (-1, 1)], '46729f', 'Cloth', voxel=.02, tris=1600)
    for s in (-1, 1): m.tube([(s * .12, 1.52, .20), (s * .16, 1.74, .10), (s * .14, 1.70, -.14)], .026, '46729f', 'Cloth', 10, flat=.5, curve=4); m.ball(.026, BRASS, 'Metal', (s * .12, 1.52, .235), scale=(1, 1, .5)); m.box((.13, .12, .02), 'e8b040', 'Cloth', (s * .10, 1.02 + s * .05, surf(m, s * .10, 1.02 + s * .05) + .004), (0, s * 12, s * 9), bevel=.008)
    r = random.Random(6)
    for s in (-1, 1):
        for k in range(16): a, q = r.uniform(0, 6.28), r.uniform(.02, .10); m.tube([(s * .74, 1.66, 0), (s * .86, 1.655 + math.sin(a) * q * .7, math.cos(a) * q * .7), (s * r.uniform(.96, 1.06), 1.63 + math.sin(a) * q * 1.6, math.cos(a) * q * 1.6)], [.016, .013, .003], HAY, 'Hay', 5, exact=True)
        for k in range(12): a, q = r.uniform(0, 6.28), r.uniform(.02, .11); m.tube([(s * .17, .66, 0), (s * .17 + math.cos(a) * q, .50, math.sin(a) * q), (s * .17 + math.cos(a) * q * 1.5, .38, math.sin(a) * q * 1.5)], [.016, .013, .003], HAY, 'Hay', 5, exact=True)
    m.blend([('ball', (0, 2.12, 0), .25, (1, 1.05, .95)), ('ball', (0, 1.92, 0), .12, (1, .8, 1)), ('ball', (0, 2.06, .065), .18, (1.05, .9, .95))], 'e0c08a', 'Cloth', voxel=.018, tris=1100); m.torus(.125, .022, 'b5342c', 'Cloth', (0, 1.90, 0), seg=28, rs=8)
    for s in (-1, 1): m.ball(.017 * 1.9, 'f0709a', 'Paint', (s * .14, 2.075, surf(m, s * .14, 2.075) - .004), scale=(1, .66, .4), vary=0)
    beets.face(m, 2.14, .230, 1.9, cheeks=False); m.lathe([(0, .30), (.12, .295), (.19, .26), (.205, .16), (.215, .05), (.34, .03), (.49, .02), (.50, .0), (.42, -.03), (.25, .005), (0, .0)], 'd9ab4a', 'Hay', (0, 2.27, 0), (-5, 0, 6), curve=2); m.lathe([(.213, .03), (.220, .035), (.214, .10), (.206, .10)], BEET, 'Cloth', (0, 2.27, 0), (-5, 0, 6))

    m = Model('Silo', 'Props', aodist=2)
    m.lathe([(1.95, 0), (2.0, .1), (2.0, .7), (1.92, .78)], STONE, 'Rock'); m.lathe([(1.85, .7), (1.85, 8.8)], 'b9c0ca', 'Metal', colorfn=lambda c, b: mixc(b, hexc('8f98a6'), .5 + .5 * math.sin(math.atan2(c.z, c.x) * 24)))
    for k in range(9): m.torus(1.86, .035, '98a1ae', 'Metal', (0, 1.2 + k * .92, 0), seg=48, rs=8)
    m.lathe([(2.0, 0), (2.02, .06), (1.88, .55), (1.45, 1.10), (.75, 1.52), (.20, 1.66), (0, 1.67)], RED, 'Metal', (0, 8.75, 0), curve=2); m.lathe([(.22, 0), (.22, .22), (.30, .24), (.02, .50), (0, .5)], CREAM, 'Metal', (0, 10.35, 0))
    for s in (-1, 1): m.beam((s * .24, .3, 2.0), (s * .24, 9.0, 2.0), .028, STEELD, 'Metal')
    for k in range(22): m.beam((-.24, .5 + k * .39, 2.0), (.24, .5 + k * .39, 2.0), .018, STEELD, 'Metal')
    beets.bulb(m, 32, pos=(1.30, 6.2, 1.33), rot=(0, 44, 0), scale=(6, 5.6, .5), mat='Glaze'); beets.greens(m, 7, 0, 1.5, .8, 8, (1.32, 6.65, 1.36), 4, 'Leafy', 1)

    m = Model('Minecart', 'Props', aodist=.6, moss=.3, mossh=.2)
    rust = lambda c, b: mixc(b, hexc('8a4a26'), max(0, _nz.noise(c * 3.2 + Vector((4, 1, 2)))) * 1.1 + .15 * _sm(-c.y * 3))
    m.box((1.10, .72, 1.5), '5a616d', 'Metal', (0, .72, 0), bevel=.07, seg=3, taper=1.14, sub=2, colorfn=rust); m.box((.98, .05, 1.40), '3a2a1c', 'Wood', (0, 1.02, 0), bevel=0)
    m.box((1.08, .08, 1.46), '3f444e', 'Metal', (0, .42, 0), bevel=.02)
    for s in (-1, 1):
        m.box((1.32, .08, .07), '3f444e', 'Metal', (0, 1.06, s * .84), bevel=.018); m.box((.07, .08, 1.74), '3f444e', 'Metal', (s * .62, 1.06, 0), bevel=.018)
        for k in range(6): stud(m, ((k - 2.5) * .2, 1.06, s * .874), .016, '6a707c', face='z' if s > 0 else '-z')
        for k in range(7): stud(m, (s * .654, 1.06, (k - 3) * .22), .016, '6a707c', face='x' if s > 0 else '-x')
        for y in (.62, .86): m.box((.03, .05, 1.5), '3f444e', 'Metal', (s * (.55 + .077 * (y - .36) / .72 + .011), y, 0), (0, 0, s * -4), bevel=.01)
    for sx in (-1, 1):
        for sz in (-1, 1):
            P = (sx * .50, .22, sz * .48)
            # flanged rim, a web set well back, a hub boss and five spokes in the open face
            m.lathe([(.155, -.045), (.20, -.05), (.22, -.03), (.22, .0), (.18, .01), (.18, .06), (.155, .06), (.155, -.045)], '3f444e', 'Metal', P, (0, 0, 90 * sx))
            m.lathe([(0, .025), (.16, .025), (.16, .04), (0, .04)], '2b2d35', 'Metal', P, (0, 0, 90 * sx), seg=20)
            m.cyl(.045, .09, '3f444e', 'Metal', (sx * .515, .22, sz * .48), (0, 0, 90), seg=12, bevel=.008)
            for k in range(5):
                a = k / 5 * math.tau; m.beam((sx * .535, .22, sz * .48), (sx * .535, .22 + math.sin(a) * .17, sz * .48 + math.cos(a) * .17), .016, '2b2d35', 'Metal', seg=6)
            m.lathe([(0, 0), (.05, 0), (.05, .03), (.03, .05), (0, .05)], BRASS, 'Metal', (sx * .56, .22, sz * .48), (0, 0, -90 * sx), seg=12)
    r = random.Random(7)
    for i in range(22): beets.bulb(m, 14, pos=(r.uniform(-.40, .40), 1.08 + r.uniform(-.04, .12), r.uniform(-.58, .58)), rot=(r.uniform(40, 130), r.uniform(0, 360), 0), scale=(.95,) * 3, mat='Paint', exact=True)
    m = Model('Rail', 'Props', aodist=.4, moss=.4, mossh=.12)
    r = random.Random(12)
    for i in range(6):
        z = -1.5 + i * .6
        m.box((1.6, .10, .22), tone(WOODD, '5a4030', r.random()), 'Wood', (r.uniform(-.04, .04), .04, z), (0, 3 * (-1) ** i, r.uniform(-1, 1)), bevel=.025, vary=.14, grain=0)
        for s in (-1, 1):
            m.box((.2, .02, .16), '4a4e58', 'Metal', (s * .50, .095, z), bevel=.005)
            for dx in (-.07, .07): m.box((.025, .04, .025), IRON, 'Metal', (s * .5 + dx, .11, z), bevel=.006)
    prof = [(-.04, 0), (.04, 0), (.04, .015), (.012, .03), (.012, .075), (.03, .085), (.03, .11), (-.03, .11), (-.03, .085), (-.012, .075), (-.012, .03), (-.04, .015)]
    for s in (-1, 1): m.prism(prof, 3.6, '7c8490', 'Metal', (s * .50, .105, 0), bevel=.006, colorfn=lambda c, b: mixc(hexc('c8ced6'), b, 0) if c[1] > .1 else mixc(b, hexc('7a4a2a'), .45))
    for i in range(10):
        m.rock((.12, .07, .1), tone('7a756c', '9a9488', r.random()), (r.uniform(-.75, .75), .0, r.uniform(-1.7, 1.7)), (0, i * 40, 0), cuts=5, seed=i + 300, sub=1, bevel=0)


def barn():
    """Walk-in gambrel barn. 14 x 20 m, doors on +Z, back door on -Z."""
    m = Model('Barn', 'Props', aodist=1.6, ao=.6)
    W, D, H = 14, 20, 4.6
    prof = [(-W / 2 - .5, H - .25), (-W / 2 + 1.9, H + 3.3), (0, H + 5.0), (W / 2 - 1.9, H + 3.3), (W / 2 + .5, H - .25)]
    def gable(x):
        for (x0, y0), (x1, y1) in zip(prof, prof[1:]):
            if x0 <= x <= x1: return y0 + (y1 - y0) * (x - x0) / (x1 - x0) - .1
        return H
    door = (0, 0, 4.4, 4.0)
    loft = [(-1.6, 6.3, .9, 1.3), (0, 6.3, 1.2, 1.7), (1.6, 6.3, .9, 1.3)]
    for z, sgn in ((D / 2, 0), (-D / 2, 180)):
        hl = [door] + ([(x, y, w, h) for x, y, w, h in loft] if sgn == 0 else [loft[1]])
        planks_wall(m, W, H, .09, RED, (0, 0, z), (0, sgn, 0), .45, hl, 1, gable)
        planks_wall(m, W - .3, H, .07, 'b98450', (0, 0, z - (.14 if sgn == 0 else -.14)), (0, sgn, 0), .5, hl, 2, gable)
        f = 1 if sgn == 0 else -1
        for x in (-2.35, 2.35): m.plank((.32, 4.2, .3), WHITE, (x, 2.1, z + f * .06))
        m.plank((5.0, .34, .3), WHITE, (0, 4.15, z + f * .06)); m.plank((W + .1, .26, .16), WHITE, (0, H + .55, z + f * .1))
        for x in (-W / 2, W / 2): m.plank((.36, H, .36), WHITE, (x, H / 2, z))
        for lx, ly, lw, lh in (loft if sgn == 0 else loft[1:2]):
            for s in (-1, 1): m.plank((.12, lh + .2, .18), WHITE, (lx + s * lw / 2, ly + lh / 2, z + f * .08)); m.plank((lw + .24, .12, .18), WHITE, (lx, ly + (lh if s > 0 else 0), z + f * .08))
            m.plank((.06, lh, .06), WHITE, (lx, ly + lh / 2, z)); m.plank((lw, .06, .06), WHITE, (lx, ly + lh / 2, z))
        for (x0, y0), (x1, y1) in zip(prof, prof[1:]): m.beam((x0, y0 + .1, z + f * .45), (x1, y1 + .1, z + f * .45), .14, WHITE, square=True)
        # open door leaves
        for s in (-1, 1):
            for i in range(5): m.plank((.07, 3.8, .42), RED, (s * 2.55 + s * .05, 1.95, z + f * (.4 + i * .44)), (0, 0, 0))
            for y in (.5, 3.3): m.plank((.1, .2, 2.2), WHITE, (s * 2.68, y, z + f * 1.28))
            m.beam((s * 2.68, .55, z + f * .25), (s * 2.68, 3.25, z + f * 2.3), .08, WHITE, square=True)
    win = [(-6, 1.5, 1.2, 1.4), (0, 1.5, 1.2, 1.4), (6, 1.5, 1.2, 1.4)]
    for x, rt in ((-W / 2, -90), (W / 2, 90)):
        planks_wall(m, D, H, .09, RED, (x, 0, 0), (0, rt, 0), .45, win, 3)
        planks_wall(m, D - .3, H, .07, 'b98450', (x - math.copysign(.14, x), 0, 0), (0, rt, 0), .5, win, 4)
        for z in (-D / 4, D / 4): m.plank((.2, H, .28), WHITE, (x + math.copysign(.05, x), H / 2, z))
        for wz, wy, ww, wh in win:
            for s in (-1, 1): m.plank((.2, wh + .2, .12), WHITE, (x, wy + wh / 2, wz + s * ww / 2)); m.plank((.2, .12, ww + .24), WHITE, (x, wy + (wh if s > 0 else 0), wz))
            m.plank((.06, wh, .06), WHITE, (x, wy + wh / 2, wz)); m.plank((.06, .06, ww), WHITE, (x, wy + wh / 2, wz))
    # roof sheets
    for (x0, y0), (x1, y1) in zip(prof, prof[1:]):
        L = math.hypot(x1 - x0, y1 - y0); ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        m.box((L + .22, .05, D + 1.1), '8a6238', 'Wood', ((x0 + x1) / 2, (y0 + y1) / 2 + .06, 0), (0, 0, ang), bevel=0)
        for i in range(22): m.box((L + .1, .1, (D + 1.2) / 22 * .96), '8d8f9a', 'Metal', ((x0 + x1) / 2, (y0 + y1) / 2 + .14 + (i % 2) * .035, -D / 2 - .6 + (i + .5) * (D + 1.2) / 22), (0, 0, ang), bevel=.02, vary=.06)
    # interior frames, floor
    for z in (-6.5, -2.2, 2.2, 6.5):
        for s in (-1, 1): m.plank((.3, H, .3), WOODD, (s * (W / 2 - .35), H / 2, z)); m.beam((s * (W / 2 - .35), H - 1.4, z), (s * (W / 2 - 1.9), H + .1, z), .1, WOODD, square=True)
        m.plank((W - .5, .3, .28), WOODD, (0, H + .12, z))
        for (x0, y0), (x1, y1) in zip(prof, prof[1:]): m.beam((x0 * .95, y0 - .12, z), (x1 * .95, y1 - .12, z), .11, WOODD, square=True)
    for i in range(28): m.plank((.48, .12, D - .1), '7a5636', (-W / 2 + .25 + i * .5, .03, 0), vary=.16)


if __name__ == '__main__':
    reset(); build()
    finish_all(os.path.join(ROOT, 'blender', 'props.blend'), sys.argv[-1] if sys.argv[-1].endswith('.png') else None)
