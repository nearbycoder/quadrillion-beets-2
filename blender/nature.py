"""Trees, rocks, cliffs, grass and flowers."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *

BARK, BARKD = '7d5a3c', '4d3625'


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def nf(m, part=None):
    return len((part or m.parts[0]).bm.faces)


def paint(m, fn, start=0, part=None):
    """Repaint the faces added since `start`: fn(position, face normal, colour) -> colour, in model space."""
    p = part or m.parts[0]
    p.bm.faces.ensure_lookup_table()
    p.bm.normal_update()
    for f in p.bm.faces[start:]:
        for l in f.loops:
            c = l[p.col]
            r = fn(l.vert.co, f.normal, (c[0], c[1], c[2]))
            l[p.col] = (*r, c[3])


def touch_tree(m, part=None):
    """A BVH of everything in the part so far, for seating details onto it (lane L4)."""
    from mathutils.bvhtree import BVHTree
    p = part or m.parts[0]
    p.bm.verts.ensure_lookup_table()
    return BVHTree.FromBMesh(p.bm)


def seat(tree_, p, d, r, step=.01, sink=.35):
    """Slide a detail of radius r at p inward along -d until it overlaps the geometry by sink * r (lane L4: fruit
    hung in the air off the crown). Returns the new centre."""
    p, d = Vector(p), Vector(d).normalized()
    for _ in range(60):
        hit = tree_.find_nearest(p)
        if hit[0] is not None and hit[3] <= r * (1 - sink): break
        p = p - d * step
    return p


def ring_profile(prof, y):
    """Radius of a lathe profile [(r, y), ...] at height y (linear, as exact lathes are)."""
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        if y0 <= y <= y1 and y1 > y0: return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    return prof[-1][0]


def nz(v, k=1.0, o=0.0):
    return noise.noise(Vector((v[0] * k + o, v[1] * k, v[2] * k + o * .7)))


def barkcol(h, base=BARKD, moss=.5, top=None):
    """Bark: dark and mossy at the foot, vertical streaks and pale ridges higher up."""
    bd, ml, lt = hexc(base), hexc('4f6a2a'), hexc('a8865c')

    def fn(c, b):
        t = clamp(c.y / (h * .8))
        k = mixc(bd, b if top is None else hexc(top), max(.3, t))
        s = noise.noise(Vector((c.x * 4, c.y * .7, c.z * 4)))
        k = mixc(k, bd, clamp(s) * .45)
        k = mixc(k, lt, clamp(-s - .25) * .35)
        if moss:
            k = mixc(k, ml, moss * clamp((1.1 - c.y) / 1.1) * clamp(.35 + nz(c, 2.5)))
        return k
    return fn


def crowncol(m, blobs, start, dark, lite, sun=(.4, 1, .25)):
    """Repaint leaf cards: inner and under cards in deep shade, the sunny top bright, each blob a slightly different green."""
    bl = [(Vector(c), R) for c, R in blobs]
    sv = Vector(sun).normalized()
    lo = min(c.y - R for c, R in bl)
    hi = max(c.y + R for c, R in bl)
    dk, lt = col(dark), col(lite)

    def fn(p, n, k):
        i, (c, R) = min(enumerate(bl), key=lambda q: (p - q[1][0]).length / q[1][1])
        d = p - c
        out = clamp((d.length / R - .55) / .5)
        h = clamp((p.y - lo) / (hi - lo))
        face = d.normalized().dot(sv) if d.length > 1e-4 else 0
        t = clamp(.22 + .42 * h + .3 * face + .45 * (out - .5) + .15 * nz(c, 1, i * 3.7))
        r = mixc(dk, lt, t)
        j = .06 * math.sin(i * 2.3 + 1)
        return (clamp(r[0] * (1 + j)), r[1], clamp(r[2] * (1 - j)))
    paint(m, fn, start)


def rockcol(h0, h1, lo='5e5a56', hi='b5afa4', warm=.6, band=0.0, oy=0.0):
    """Stone: dark damp foot, sun-bleached top, warm and cool blotches, optional strata bands. oy = part offset."""
    L_, H_ = col(lo), col(hi)
    wa, co = hexc('b39a7c'), hexc('7f8a96')

    base = [None]

    def fn(c, b):
        if base[0] is None: base[0] = b
        y = c.y + oy
        t = clamp((y - h0) / max(.01, h1 - h0))
        k = mixc(L_, H_, t * t * (3 - 2 * t))
        n = nz(c, .9, oy)
        k = mixc(k, wa if n > 0 else co, abs(n) * warm)
        if band: k = mixc(k, mixc(k, (0, 0, 0), .5), band * clamp(math.sin(y * 2.3 + n * 2) * 1.5 - .6))
        lum = sum(b) / 3 / max(.05, sum(base[0]) / 3)        # keep the worn, lightened bevels of rock() catching the light
        return tuple(clamp(x * clamp(lum ** 2.2, .8, 1.2)) for x in k)
    return fn


def tree(name, h, blobs, count, card, c1, c2, seed, r=.32, lean=.4, branches=4, dark=None):
    m = Model(name, 'Nature', ao=0, angle=80)
    rg = random.Random(seed)
    pts, x, z = [], 0, 0
    for i in range(7):
        t = i / 6
        pts.append((x, t * h, z))
        x += rg.uniform(-.5, .5) * lean
        z += rg.uniform(-.5, .5) * lean
    rad = [r * (1.75 if i == 0 else 1.15 if i == 1 else 1 - i * .11) for i in range(7)]
    grad = barkcol(h)
    m.tube([(pts[0][0], -.35, pts[0][2])] + pts, [rad[0] * 1.05] + rad, BARK, 'Bark', 14, colorfn=grad, curve=2, exact=True)
    for i in range(5):      # buttress roots that swell out of the trunk and dive into the soil
        a = i / 5 * 6.283 + rg.uniform(-.35, .35)
        L = r * rg.uniform(2.4, 3.2)
        ca, sa = math.cos(a), math.sin(a)
        m.tube([(ca * r * .4, r * 2.2, sa * r * .4), (ca * r * 1.2, r * .9, sa * r * 1.2), (ca * L * .75, r * .12, sa * L * .75), (ca * L, -.3, sa * L)],
               [r * .55, r * .5, r * .26, r * .05], BARK, 'Bark', 9, colorfn=grad, curve=2, exact=True, caps=False)
    for i, (c, R) in enumerate(blobs[:branches]):
        s = Vector(pts[3 + i % 3])
        e = Vector(c)
        mid = (s + e) / 2 + Vector((0, -.3 * R * .4, 0))
        m.tube([s, mid, s.lerp(e, .9)], [r * .5, r * .33, r * .1], BARK, 'Bark', 8, colorfn=grad, curve=2, exact=True)
    n0 = nf(m)
    m.cards(blobs, count, card, c1, c2, seed=seed)
    crowncol(m, blobs, n0, dark or mixc(hexc(c1), (0.02, .08, .06), .55), c2)
    return m


def build():
    G1, G2 = '3d8f22', '9ad93a'
    tree('TreeA', 4.2, [((-1.6, 4.6, .3), 1.7), ((1.5, 4.9, -.5), 1.8), ((.1, 5.6, 1.3), 1.7), ((0, 6.6, -.2), 1.9), ((-.4, 5.0, -1.6), 1.6)], 430, 1.5, G1, G2, 3)
    tree('TreeB', 3.4, [((0, 4.1, 0), 1.9), ((1.1, 3.5, .8), 1.3), ((-1.1, 3.7, -.6), 1.4)], 260, 1.35, '4d9c24', 'b2e04a', 8, .24, .3, 3)
    tree('TreeC', 6.0, [((-2.8, 6.2, 1.0), 2.1), ((2.7, 6.4, .4), 2.2), ((.4, 6.6, -2.7), 2.1), ((-.3, 7.0, 2.5), 2.0), ((0, 8.3, 0), 2.4), ((-2.0, 7.4, -1.6), 1.9)], 640, 1.7, '2f8020', '86c934', 12, .62, .8, 6)
    tree('TreePink', 3.6, [((0, 4.3, 0), 1.8), ((1.3, 3.8, .6), 1.4), ((-1.2, 3.9, -.5), 1.4)], 280, 1.3, 'c94b86', 'f7a8c8', 21, .22, .4, 3, dark='7a2256')
    for nm, bl, n, c1, c2, s in (('BushA', [((0, .55, 0), .85), ((.6, .42, .3), .6), ((-.55, .45, -.2), .62)], 110, '2f7d20', '7cc433', 4), ('BushB', [((0, .4, 0), .6), ((.35, .3, .1), .42)], 60, '3a8a24', '9ad43c', 9)):
        m = Model(nm, 'Nature', ao=0, angle=80)
        m.cards(bl, n, .8 if nm == 'BushA' else .62, c1, c2, seed=s)
        crowncol(m, bl, 0, mixc(hexc(c1), (0.02, .08, .06), .55), c2)
    # hanging ivy for cliff faces
    m = Model('Ivy', 'Nature', ao=0, angle=80)
    rg = random.Random(5)
    bl = [((rg.uniform(-1.4, 1.4), -i * .42, rg.uniform(-.1, .15)), .62 - i * .03) for i in range(10)]
    m.cards(bl, 150, .85, '2d7a1e', '84c832', seed=6)
    crowncol(m, bl, 0, '173f14', '84c832', sun=(0, .6, 1))

    GR = '8c8d93'
    for i, (sx, sy, sz) in enumerate(((1.8, 1.2, 1.5), (2.6, 1.6, 2.0), (1.1, .8, 1.0))):
        m = Model(f'Rock{i}', 'Nature', aodist=.6)
        m.rock((sx, sy, sz), 'a8a39a', (0, sy * .28, 0), seed=i + 1, bevel=.035, colorfn=rockcol(-sy * .5, sy * .5, '5c5852', 'aba599', .6))
    # Cliff modules, ~8 m wide, faces +Z, origin at ground centre.
    for i in range(4):
        m = Model(f'Cliff{i}', 'Nature', aodist=3)
        rg = random.Random(i * 17 + 5)
        H = (11, 9, 13, 10)[i]
        x = -4.2
        k = 0
        while x < 3.8:
            w = rg.uniform(2.4, 3.8)
            h = H * rg.uniform(.72, 1.05)
            m.rock((w * 1.25, h, rg.uniform(3.6, 5)), mixc(hexc(GR), hexc('6f7078'), rg.random() * .5), (x + w / 2, h * .42, rg.uniform(-.5, .5)), (rg.uniform(-4, 4), rg.uniform(-14, 14), rg.uniform(-4, 4)), cuts=20, seed=i * 10 + k, boxy=.8, bevel=.09, keep=.84,
                   colorfn=rockcol(-.5, H, mixc(hexc('5a5852'), hexc('4e5560'), (k * .37) % 1), mixc(hexc('b4ada0'), hexc('a7adb4'), (k * .61 + i * .3) % 1), .6, .5, h * .42))
            x += w * .82
            k += 1
        for j in range(3):
            s = rg.uniform(1.6, 3)
            m.rock((s * 1.3, s, s), GR, (rg.uniform(-3.4, 3.4), s * .25, rg.uniform(1.9, 2.8)), (0, rg.uniform(0, 360), 0), seed=i * 10 + 50 + j, bevel=.06, cuts=14, colorfn=rockcol(-s * .3, s * .7, '5a5650', 'aaa498', .5, 0, s * .25))
    # Free-standing mesa column
    m = Model('Mesa', 'Nature', aodist=3)
    for j in range(5):
        a = j * 1.257
        m.rock((5.2, 14 - j, 5.2), mixc(hexc(GR), hexc('73747c'), j / 6), (math.cos(a) * 2.2, 5.2, math.sin(a) * 2.2), (0, j * 50, 0), cuts=20, seed=80 + j, boxy=.8, bevel=.1, keep=.84, colorfn=rockcol(-.5, 12, '55534e', 'b2ab9e', .45, .35, 5.2))
    m.rock((8, 2.4, 8), 'a8a39a', (0, .5, 0), seed=99, bevel=.08, colorfn=rockcol(-.6, 1.6, '4f4c46', '9c968a', .5, 0, .5))
    # Flat stepping slabs for the parkour up the bluffs
    m = Model('Slab', 'Nature', aodist=1)
    m.rock((3.4, 1.2, 3.0), 'a8a39a', (0, -.55, 0), cuts=12, seed=120, boxy=.75, bevel=.05, colorfn=rockcol(-1.0, 0, '5e5a54', 'bab3a6', .5, 0, -.55))

    # Grass and flowers (instanced; alpha = wind weight)
    def blades(name, n, h, w, c1, c2, seed, spread=.16, heads=None, lean=.5):
        m = Model(name, 'Nature', ao=0, angle=80)
        m.alphafn = lambda c: max(0, min(1, c.y / h))
        rg = random.Random(seed)
        for i in range(n):
            a, d = rg.uniform(0, 6.283), spread * math.sqrt(rg.random())
            bx, bz = math.cos(a) * d, math.sin(a) * d
            f = rg.uniform(0, 6.283)
            dx, dz = math.cos(f), math.sin(f)
            L = h * rg.uniform(.6, 1.05)
            ln = L * lean * rg.uniform(.3, 1)
            q = rg.uniform(0, 6.283)
            wx, wz = math.cos(q) * w, math.sin(q) * w
            vs = [(bx - wx, 0, bz - wz), (bx + wx, 0, bz + wz), (bx + dx * ln * .35 + wx * .7, L * .55, bz + dz * ln * .35 + wz * .7), (bx + dx * ln * .35 - wx * .7, L * .55, bz + dz * ln * .35 - wz * .7), (bx + dx * ln, L, bz + dz * ln)]
            m.poly(vs, [(0, 1, 2, 3), (3, 2, 4)], c1, 'Plant', recalc=False, vary=.08, colorfn=lambda c, b: mixc(col(c1), col(c2), max(0, min(1, c.y / h))))
            if heads and i % 2 == 0:
                tip = Vector((bx + dx * ln, L, bz + dz * ln))
                if heads[0] == 'flower':
                    P = 5
                    R_ = heads[2]
                    c = heads[1][i // 2 % len(heads[1])]
                    vv = [tip + Vector((0, -.004, 0))]          # lane L4: the head's centre on the stalk tip (it hovered 12 mm over it)
                    for k in range(P * 2):
                        g = k / (P * 2) * 6.283
                        rr = R_ if k % 2 == 0 else R_ * .45
                        vv.append(tip + Vector((math.cos(g) * rr, .02 if k % 2 == 0 else 0, math.sin(g) * rr)))
                    m.poly(vv, [(0, 1 + (k + 1) % (P * 2), 1 + k) for k in range(P * 2)], c, 'Plant', recalc=False, vary=.05, colorfn=lambda cc, b, tip=tip, c=c: hexc('f7c531') if (cc - tip).length < .015 else hexc(c))
                else:
                    m.tube([tip - Vector((dx * .05, .12, dz * .05)), tip, tip + Vector((dx * .05, .06, dz * .05))], [.008, .02, .003], heads[1], 'Plant', 4, vary=.1)
        return m
    blades('Grass', 12, .34, .024, '5fae22', 'b6e04a', 1, .2)
    blades('GrassTall', 12, .85, .02, '7fb526', 'd8e45a', 2, .16)
    blades('Wheat', 8, 1.15, .012, 'a9b32a', 'f0cf45', 3, .14, ('wheat', 'f2c93a'), .35)
    blades('FlowerWhite', 12, .3, .008, '5fae22', '8fcf3a', 4, .24, ('flower', ['ffffff', 'fff6e0'], .055))
    blades('FlowerPink', 12, .28, .008, '5fae22', '8fcf3a', 5, .24, ('flower', ['f06ab0', 'ff9ad0', 'd85ae0'], .05))
    blades('FlowerBlue', 12, .32, .008, '5fae22', '8fcf3a', 6, .22, ('flower', ['7a6af0', '9a8aff', '5a7af0'], .045))
    m = Model('Mushroom', 'Nature', aodist=.2)
    for x, z, s in ((0, 0, 1), (.16, .08, .65), (-.1, .13, .5)):
        m.tube([(x, -.02, z), (x, .16 * s, z)], [.038 * s, .028 * s], 'f0e6d0', 'Paint', 8, colorfn=lambda c, b, s=s: mixc(hexc('8a7458'), hexc('f4ecda'), clamp(c.y / (.08 * s))))
        m.lathe([(0, .0), (.11 * s, .0), (.1 * s, .04 * s), (.05 * s, .085 * s), (0, .095 * s)], 'd9352a', 'Paint', (x, .14 * s, z), seg=12,
                colorfn=lambda c, b, s=s: hexc('f0dcc0') if c.y < .002 * s else mixc(hexc('f05a2a'), hexc('a8141e'), clamp(c.y / (.08 * s))))
        for k in range(5): m.ball(.013 * s, 'ffffff', 'Paint', (x + math.cos(k * 1.3) * .065 * s, .14 * s + .063 * s, z + math.sin(k * 1.3) * .065 * s), sub=1)
    m = Model('Log', 'Nature', aodist=.4)
    ends = lambda c, b: hexc('8a5f3a') if (math.hypot(c.y - .28, c.z) * 22) % 1 < .35 else hexc('dcb680')
    m.tube([(-1.4, .28, 0), (-.5, .30, .03), (.5, .29, .05), (1.4, .27, 0)], [.31, .28, .27, .25], BARK, 'Bark', 18, curve=3, caps=False,
           colorfn=lambda c, b: mixc(barkcol(3, moss=0)(Vector((c.y, c.x * .3 + 1, c.z)), b), hexc('4f7a2a'), clamp((c.y - .45) / .12) * clamp(.3 + nz(c, 3)) * .9))
    for x, r_ in ((1.40, .25), (-1.40, .31)): m.lathe([(r_, -.02), (r_, .01), (r_ * .93, .022), (0, .022)], 'dcb680', 'Wood', (x, .28, 0), (0, 0, -90 if x > 0 else 90), colorfn=ends)
    m.tube([(.4, .5, 0), (.46, .70, .05), (.5, .88, .12)], [.08, .06, .045], BARK, 'Bark', 12, curve=3)
    for x, z, k in ((-.6, .24, 1), (-.45, .28, .7), (-.75, .27, .6)): m.lathe([(0, .0), (.09 * k, .0), (.08 * k, .03 * k), (.04 * k, .06 * k), (0, .066 * k)], 'e8843a', 'Paint', (x, .50 - abs(z) * .2, z), (50, 0, 0), curve=2)
    m = Model('Stump', 'Nature', aodist=.4)
    sb = barkcol(.6, moss=.4)
    m.lathe([(.62, -.1), (.52, .05), (.42, .22), (.40, .52), (.41, .56), (.37, .575), (0, .575)], BARK, 'Bark', colorfn=lambda c, b: (mixc(hexc('8a5f3a'), hexc('5a3a22'), clamp(1 - math.hypot(c.x, c.z) * 6)) if (math.hypot(c.x, c.z) * 20) % 1 < .35 else hexc('dcb680')) if c.y > .57 else sb(c, b))
    for i in range(5):      # lane L4: roots swell out of the trunk, arch over and dive into the soil, bending a little sideways
        a = i * 1.257 + .3
        pt = lambda rr, y, bend: (math.cos(a + bend) * rr, y, math.sin(a + bend) * rr)
        w = .09 * (1 if i % 2 else -1)
        m.tube([pt(.26, .30, 0), pt(.46, .22, w * .3), pt(.66, .12, w), pt(.84, .0, w * 1.2), pt(.95, -.1, w * .9)],
               [.17, .15, .12, .085, .045], BARK, 'Bark', 10, curve=3, exact=True, flat=.72, colorfn=sb)
    # clipped hedge, 3 m long
    m = Model('Hedge', 'Nature', ao=0, angle=80)
    rg = random.Random(31); bl = []
    for i in range(8): bl += [((-1.4 + i * .4, .34, rg.uniform(-.06, .06)), .46), ((-1.4 + i * .4, .72, rg.uniform(-.06, .06)), .42)]
    m.cards(bl, 210, .62, '2c7420', '7cbf34', seed=33)
    crowncol(m, bl, 0, '163d14', '7cbf34')
    # cave dressing
    for i in range(2):
        m = Model(f'Crystal{i}', 'Nature', aodist=.5); rg = random.Random(40 + i); c0, c1 = (('5a2fd0', 'd9b8ff'), ('c02a86', 'ffb8e0'))[i]
        for k in range(8):
            a = k * 2.4; h = (1.9, 1.3, 1.0, .9, .7, .6, .5, .42)[k]; q = .13 + h * .085; t = 0 if k == 0 else rg.uniform(14, 40)
            m.lathe([(q * .72, -.2), (q, h * .12), (q * .92, h * .72), (0, h)], c0, 'Glaze', (math.cos(a) * .26 * min(k, 2), 0, math.sin(a) * .26 * min(k, 2)), (math.sin(a) * t, 0, -math.cos(a) * t), seg=6, smooth=False, colorfn=lambda c, b, h=h, c0=c0, c1=c1: mixc(hexc(c0), hexc(c1), max(0, min(1, c.y / h))))
        m.rock((1.5, .5, 1.3), '6a5f78', (0, .02, 0), seed=200 + i, bevel=.03)
    for i in range(2):
        m = Model(f'Stalagmite{i}', 'Nature', aodist=1); rg = random.Random(50 + i)
        for k in range(4):
            a = k * 1.9; h = (4.2, 2.4, 1.6, 1.0)[k] * (1, .7)[i]; q = h * .17 + .16; n = [rg.uniform(.86, 1.12) for _ in range(6)]
            # lane L4: drip ledges where the column grew in stages, and a blunt, rounded drip tip instead of a needle
            # (the smooth normals pinched where the long thin cone met its pole); flutes are added below
            prof = [(q * 1.35, -.3), (q * n[0], h * .12), (q * .84 * n[1], h * .27), (q * .74 * n[1], h * .31), (q * .64 * n[2], h * .47),
                    (q * .55 * n[2], h * .51), (q * .45 * n[3], h * .66), (q * .37 * n[3], h * .70), (q * .27 * n[4], h * .84),
                    (q * .19, h * .935), (q * .10, h * .985), (0, h)]
            pos = Vector((math.cos(a) * .75 * min(k, 1), 0, math.sin(a) * .75 * min(k, 1)))
            v0 = len(m.bm.verts)
            m.lathe(prof, mixc(hexc('7d6f8c'), hexc('5a4e6a'), rg.random()), 'Rock', pos.to_tuple(), (rg.uniform(-5, 5), 0, rg.uniform(-5, 5)), seg=18, exact=True, curve=2,
                    colorfn=lambda c, b, h=h: mixc(mixc(hexc('3e3448'), b, clamp(c.y / (h * .4) + .2)), hexc('c8bcd4'), clamp((c.y / h - .55) * 1.6) * (.6 + .4 * math.sin(c.y * 11 + math.atan2(c.z, c.x)))))
            for v in list(m.bm.verts)[v0:]:      # soft drip flutes running down the column, twisting a little
                d = v.co - pos
                f_ = 1 + .07 * math.sin(math.atan2(d.z, d.x) * 5 + d.y * .9 + k) * clamp(d.y / (h * .15) + .3)
                v.co.x, v.co.z = pos.x + d.x * f_, pos.z + d.z * f_
    m = Model('RootArch', 'Nature', aodist=1.2); rg = random.Random(60)      # beet roots that broke through the cave roof
    for k in range(5):
        a = rg.uniform(-.35, .35); R = 3.2 + rg.uniform(-.4, .4); o = (k - 2) * .30; w = .34 - abs(k - 2) * .07
        pts = [(math.cos(t) * R, math.sin(t) * (4.4 + rg.uniform(-.3, .3)) - .4, o + math.sin(t * 2 + k) * .35 + a) for t in [math.pi * q / 9 for q in range(10)]]
        m.tube(pts, [w * 1.35] + [w * rg.uniform(.82, 1.1) for _ in range(8)] + [w * 1.35], mixc(hexc('7a2447'), hexc('5d3a2c'), rg.random()), 'Bark', 14, curve=3, colorfn=barkcol(4.4, '3a1424', 0, 'a0406a'))
    bt = touch_tree(m)
    for k in range(9):
        t = rg.uniform(.5, 2.6); p = Vector((math.cos(t) * 3.2, math.sin(t) * 4.4 - .5, rg.uniform(-.5, .5)))
        loc, _n, _i, dd = bt.find_nearest(p)
        if dd > .03: p = loc + (p - loc).normalized() * .03          # lane L4: hang every rootlet from an arch (one hung 45 mm clear)
        m.tube([p, p + Vector((rg.uniform(-.2, .2), -.5, rg.uniform(-.2, .2))), p + Vector((rg.uniform(-.3, .3), rg.uniform(-1.3, -.8), rg.uniform(-.3, .3)))], [.045, .028, .006], '7a2447', 'Bark', 8, curve=3)
    m = Model('GlowShroom', 'Nature', aodist=.3)
    for x, z, k in ((0, 0, 1), (.30, .12, .62), (-.22, .20, .48), (.06, -.26, .36)):
        m.tube([(x, -.05, z), (x + .02, .24 * k, z), (x, .54 * k, z)], [.075 * k, .050 * k, .045 * k], 'cfe6ff', 'Paint', 12, curve=3,      # lane L4: up into the cap (7-13 mm gap)
               colorfn=lambda c, b, k=k: mixc(hexc('5a6a8a'), hexc('d8ecff'), clamp(c.y / (.3 * k))))
        m.lathe([(0, .05 * k), (.12 * k, .03 * k), (.27 * k, -.04 * k), (.29 * k, -.01 * k), (.23 * k, .10 * k), (.11 * k, .18 * k), (0, .205 * k)], '48e0c8', 'Emit', (x, .48 * k, z), curve=2, vary=0,
                colorfn=lambda c, b, k=k: mixc(hexc('7ffff0'), hexc('1e8ab8'), clamp(c.y / (.2 * k))) if c.y > -.01 * k else hexc('2a6a8a'))


def frond(m, base, a, L, droop, w, c1, c2, mat='Plant', seg=13):
    """A palm frond: a folded rib arching out from base at heading a, its tip drooping, the blade torn into
    leaflets (edge points alternate long and short) that hang a little lower than the rib."""
    d = Vector((math.cos(a), 0, math.sin(a)))
    side = Vector((-d.z, 0, d.x))
    vs, fs, cs = [], [], []
    C1, C2, RB, DK = col(c1), col(c2), hexc('c8c070'), mixc(col(c1), (0, 0, 0), .4)
    for i in range(seg + 1):
        t = i / seg
        c = Vector(base) + d * L * t + Vector((0, L * (.45 * t - droop * t * t), 0))
        ww = w * math.sin(math.pi * min(1, t * 1.1 + .06)) * (1.25 if i % 2 else .55) if 0 < i < seg else 0
        hang = Vector((0, ww * .55, 0))
        vs += [c + side * ww - hang, c + Vector((0, w * .1, 0)), c - side * ww - hang]
        g = mixc(C1, C2, t)
        cs += [mixc(g, DK, .25 if i % 2 else 0), mixc(g, RB, .55), mixc(g, DK, .25 if i % 2 else 0)]
        if i:
            k = 3 * i
            fs += [(k - 3, k - 2, k + 1, k), (k - 2, k - 1, k + 2, k + 1)]
    look = {tuple(round(x, 4) for x in v): c_ for v, c_ in zip(vs, cs)}
    m.poly([tuple(v) for v in vs], fs, c1, mat, recalc=False, vary=.06, colorfn=lambda c, b: look.get(tuple(round(x, 4) for x in c), b))


def build2():
    """The sequel's biomes: beach, bog, peaks, canyon, orchard, cave and the storm-blasted island."""
    # palms
    for i, (hgt, lean, n, seed) in enumerate(((6.4, 1.3, 9, 1), (5.0, -.9, 8, 2))):
        m = Model(f'Palm{i}', 'Nature', ao=.4, aodist=1.2, angle=80)
        rg = random.Random(seed)
        pts = [(lean * (k / 6) ** 1.8, hgt * k / 6, lean * .25 * (k / 6) ** 2) for k in range(7)]
        m.tube([(0, -.3, 0)] + pts, [.3, .26, .21, .19, .17, .16, .15, .14], 'a07a50', 'Bark', 10, curve=3,
               colorfn=lambda c, b, h=hgt: mixc(mixc(hexc('5a4028'), hexc('b89468'), clamp(.5 + .5 * math.sin(c.y * 9) + .3 * nz(c, 6))), hexc('4a3622'), clamp((.8 - c.y) / .8) * .6))
        top = Vector(pts[-1]) + Vector((0, .05, 0))
        for k in range(n):
            frond(m, top, k / n * 6.283 + rg.uniform(-.2, .2), rg.uniform(2.3, 3.0), rg.uniform(.75, 1.05), .42, '245f22', '7fc040' if k % 3 else 'a0b84a')
        for k in range(4):
            a = k * 1.7
            m.ball(.15, '5a3b1e', 'Paint', (top.x + math.cos(a) * .2, top.y - .22, top.z + math.sin(a) * .2), sub=2)
    # snowy pines: stacked cones, snow on every tier
    for i, (hgt, tiers, seed) in enumerate(((7.0, 5, 3), (5.0, 4, 4))):
        m = Model(f'PineSnow{i}', 'Nature', ao=.5, aodist=1.4, angle=50)
        rg = random.Random(seed)
        m.tube([(0, -.3, 0), (0, .3, 0), (0, hgt * .5, 0)], [.3, .22, .14], BARK, 'Bark', 8, exact=True, colorfn=barkcol(hgt * .5, moss=0))
        for k in range(tiers):
            t = k / tiers
            y0 = hgt * (.18 + t * .62)
            R = (1.0 - t * .78) * hgt * .3
            h = hgt * .34
            N, o = 8, rg.uniform(0, 1)
            ring = lambda n, r_, y_, f=None, oo=0: [Vector((math.cos((j + oo) / n * 6.283 + o) * r_ * (f(j) if f else 1), y_, math.sin((j + oo) / n * 6.283 + o) * r_ * (f(j) if f else 1))) for j in range(n)]
            ap = Vector((0, y0 + h, 0))
            A = ring(N, R * .5, y0 + h * .45)
            Sk = [v + Vector((0, (-.16 if j % 2 == 0 else .05) * R, 0)) for j, v in enumerate(ring(2 * N, R, y0, lambda j: 1.08 if j % 2 == 0 else .8))]
            U = ring(N, R * .3, y0 + h * .02)
            vs = [ap] + A + Sk + U + [Vector((0, y0 + h * .1, 0))]
            iA, iS, iU, iC = 1, 1 + N, 1 + 3 * N, 1 + 4 * N
            fs = []
            for j in range(N):
                j1 = (j + 1) % N
                fs += [(0, iA + j1, iA + j)]
                fs += [(iA + j, iA + j1, iS + 2 * j + 1), (iA + j, iS + 2 * j + 1, iS + 2 * j), (iA + j1, iS + (2 * j + 2) % (2 * N), iS + 2 * j + 1)]
                fs += [(iU + j, iS + 2 * j, iS + 2 * j + 1), (iU + j, iS + 2 * j + 1, iU + j1), (iU + j1, iS + 2 * j + 1, iS + (2 * j + 2) % (2 * N))]
                fs += [(iC, iU + j, iU + j1)]
            m.poly([tuple(v) for v in vs], fs, '2c6b3e', 'Paint', recalc=True, smooth=False, vary=.05,
                   colorfn=lambda c, b, y0=y0, h=h: mixc(hexc('133d26'), hexc('3f8048'), clamp((c.y - y0 + h * .1) / (h * .6))))
            # the snow cap: a sheet laid over the top of the tier with a soft, scalloped hem
            Sn = [v * 1.0 + Vector((0, .03, 0)) for v in ring(2 * N, R * .78, y0 + h * .2, lambda j: 1.12 if j % 2 == 0 else .95)]
            Sn = [Vector((v.x, y0 + h * (.2 + .22 * (1 - math.hypot(v.x, v.z) / (R * .87))) + .03, v.z)) for v in Sn]
            ap2 = ap + Vector((0, .04, 0))
            sv = [ap2] + [v + Vector((0, .04, 0)) for v in ring(N, R * .5 + .02, y0 + h * .45, oo=0)] + Sn
            sf = []
            for j in range(N):
                j1 = (j + 1) % N
                sf += [(0, 1 + j1, 1 + j), (1 + j, 1 + j1, 1 + N + 2 * j + 1), (1 + j, 1 + N + 2 * j + 1, 1 + N + 2 * j), (1 + j1, 1 + N + (2 * j + 2) % (2 * N), 1 + N + 2 * j + 1)]
            m.poly([tuple(v) for v in sv], sf, 'f4f8ff', 'Paint', recalc=True, smooth=True, vary=.02,
                   colorfn=lambda c, b, y0=y0: mixc(hexc('c9d6ea'), hexc('fbfdff'), clamp((c.y - y0) / .8)))
    # willow: thick leaning trunk, drooping curtains of leaves
    m = Model('Willow', 'Nature', ao=0, angle=80)
    rg = random.Random(11)
    m.tube([(0, -.2, 0), (.2, 1.4, .1), (.1, 2.8, -.1), (-.2, 3.8, 0)], [.62, .5, .42, .32], BARK, 'Bark', 12, curve=3)
    bl = []
    for k in range(7):
        a = k / 7 * 6.283 + rg.uniform(-.2, .2)
        e = Vector((math.cos(a) * 2.4, 4.6 + rg.uniform(-.3, .4), math.sin(a) * 2.4))
        m.tube([(-.2, 3.6, 0), (e.x * .5, e.y + .4, e.z * .5), (e.x, e.y, e.z)], [.2, .13, .06], BARK, 'Bark', 7, curve=2)
        for j in range(5):
            bl.append(((e.x * (1 + j * .06), e.y - j * .62, e.z * (1 + j * .06)), .85 - j * .07))
    bl.append(((0, 5.2, 0), 1.9))
    n0 = nf(m)
    m.cards(bl[-1:] + bl[0::5], 300, 1.0, '4f8a2a', 'b8d860', seed=12)
    crowncol(m, bl[-1:] + bl[0::5], n0, '24461a', 'b0d060')
    for k in range(46):      # hanging curtains of leaves
        a = k / 46 * 6.283 + rg.uniform(-.06, .06); R = rg.uniform(2.0, 2.9); y0 = rg.uniform(4.6, 5.6); L = rg.uniform(3.0, 4.4)
        cx, cz = math.cos(a), math.sin(a); tx, tz = -cz * .22, cx * .22
        vs, fs = [], []
        for j in range(6):
            t = j / 5; r_ = R + .5 * math.sin(t * 2.2); y = y0 - L * t
            vs += [(cx * r_ + tx * (1 - t * .6), y, cz * r_ + tz * (1 - t * .6)), (cx * r_ - tx * (1 - t * .6), y, cz * r_ - tz * (1 - t * .6))]
            if j: fs.append((2 * j - 2, 2 * j - 1, 2 * j + 1, 2 * j))
        m.poly(vs, fs, '5a9a30', 'Plant', recalc=False, vary=.12, colorfn=lambda c, b, y0=y0, L=L: mixc(hexc('8ab850'), hexc('2e5a22'), max(0, min(1, (y0 - c.y) / L)) ** .8))
    # reeds and cattails (scatter, not instanced grass, so no wind alpha)
    def clump(name, n, hgt, c1, c2, seed, heads=None, spread=.35, w=.03, lean=.25, c0=None):
        m = Model(name, 'Nature', ao=.55, aodist=.5, angle=80)
        rg = random.Random(seed)
        C0 = col(c0 or mixc(col(c1), (0, 0, 0), .45))
        for i in range(n):
            a, d = rg.uniform(0, 6.283), spread * math.sqrt(rg.random())
            bx, bz = math.cos(a) * d, math.sin(a) * d
            f = rg.uniform(0, 6.283)
            L = hgt * rg.uniform(.65, 1.1)
            dx, dz = math.cos(f) * L * lean * rg.uniform(.2, 1), math.sin(f) * L * lean * rg.uniform(.2, 1)
            q = rg.uniform(0, 6.283)
            wx, wz = math.cos(q) * w, math.sin(q) * w
            vs = [(bx - wx, -.05, bz - wz), (bx + wx, -.05, bz + wz), (bx + dx * .4 + wx * .7, L * .6, bz + dz * .4 + wz * .7), (bx + dx * .4 - wx * .7, L * .6, bz + dz * .4 - wz * .7), (bx + dx, L, bz + dz)]
            dry = (i * 7 + seed) % 5 == 0      # a few blades already straw-coloured
            tipc = mixc(col(c2), hexc('b0a070'), .6) if dry else col(c2)
            m.poly(vs, [(0, 1, 2, 3), (3, 2, 4)], c1, 'Plant', recalc=False, vary=.1,
                   colorfn=lambda c, b, tipc=tipc: mixc(mixc(C0, col(c1), clamp(c.y / (hgt * .35))), tipc, clamp((c.y / hgt - .35) / .75) ** 1.3))
            if heads and i % 3 == 0:
                tip = Vector((bx + dx * .55, L * .78, bz + dz * .55))
                ax = Vector((dx, L, dz)).normalized()
                m.tube([tip - ax * .11, tip - ax * .08, tip + ax * .15, tip + ax * .25], [.01, .046, .045, .006], heads, 'Paint', 6, exact=True,
                       colorfn=lambda c, b, tip=tip: mixc(hexc('3e2414'), hexc('7a4a2a'), clamp(.5 + nz(c, 30) * .8)))
        return m
    clump('Reeds', 26, 1.5, '3f6326', '8f9656', 21, spread=.45, c0='26381a')
    clump('Cattails', 18, 1.7, '345f26', '7f9a46', 22, heads='5a3420', spread=.4, c0='22361a')
    clump('DuneGrass', 30, .9, '7f8c44', 'e0d295', 23, spread=.5, w=.018, lean=.5, c0='8c8a52')
    # lily pads float on the pond surface (origin at the water line)
    m = Model('LilyPad', 'Nature', ao=0, angle=60)
    for k, (x, z, r) in enumerate(((0, 0, .55), (.8, .4, .38), (-.5, .7, .32), (.3, -.75, .42))):
        n = 14
        A = [.35 + (6.283 - .7) * i / n + k for i in range(n + 1)]
        # lane L4: 2.4 cm lower: world.py stands the pads at y .27 over the .25 sea, so they hovered ~3 cm over the water
        vs = [(x, -.004, z)] + [(x + math.cos(a) * r * .55, -.012, z + math.sin(a) * r * .55) for a in A] + [(x + math.cos(a) * r, -.002 + .012 * (i % 2), z + math.sin(a) * r) for i, a in enumerate(A)]
        fs = [(0, i + 1, i + 2) for i in range(n)] + [(i + 1, n + 2 + i, n + 3 + i, i + 2) for i in range(n)]
        m.poly(vs, fs, '3f8a2e', 'Plant', recalc=False, vary=.1,
               colorfn=lambda c, b, x=x, z=z, r=r: mixc(mixc(hexc('4f9a36'), hexc('2a6a26'), clamp(math.hypot(c.x - x, c.z - z) / r) ** 2), hexc('8a3a3a'), .35 if math.hypot(c.x - x, c.z - z) > r * .97 else 0))
    m.ball(.07, 'f6d6ea', 'Paint', (0, .026, 0), scale=(1, .6, 1))
    for i in range(6): a = i * 1.047; m.ball(.06, 'f39ac8', 'Paint', (math.cos(a) * .08, .026, math.sin(a) * .08), scale=(1.4, .5, .8), rot=(0, -math.degrees(a), 0))
    # cacti
    for i, (hgt, arms, seed) in enumerate(((3.2, 2, 31), (1.9, 1, 32))):
        m = Model(f'Cactus{i}', 'Nature', aodist=.6)
        rg = random.Random(seed)
        rib = lambda c, b: mixc(mixc(hexc('1f5a2c'), hexc('5fb05a'), .5 + .5 * math.cos(math.atan2(c.z, c.x) * 8)), hexc('3a5a2a'), clamp((.35 - c.y) / .45) * .6)
        v0 = len(m.bm.verts)
        body = [(0, -.1), (.3, -.1), (.34, .3), (.33, hgt * .5), (.32, hgt * .8), (.26, hgt * .92), (.15, hgt * .98), (0, hgt)]
        m.lathe(body, '3f8f46', 'Paint', seg=32 if hgt > 2.5 else 24, colorfn=rib, exact=True)
        for v in list(m.bm.verts)[v0:]:          # eight soft ribs
            a_ = math.atan2(v.co.z, v.co.x)
            k_ = 1 - .09 * (.5 - .5 * math.cos(a_ * 8))
            v.co.x *= k_; v.co.z *= k_
        nq = 9 if hgt > 2.5 else 6
        for j in range(8):                       # spines along each rib
            a_ = j / 8 * 6.283
            out, side = Vector((math.cos(a_), 0, math.sin(a_))), Vector((-math.sin(a_), 0, math.cos(a_)))
            for q_, y_ in enumerate([hgt * (.15 + .09 * q * 9 / nq) for q in range(nq)]):
                # lane L4: seat each spine in the rib crest (the old ones stood 5-24 mm off the body) and give it a
                # little three-sided body instead of a flat paper triangle; the base is buried, so 3 tris each
                rr = ring_profile(body, y_)
                nrm = Vector((-(ring_profile(body, y_ + .05) - ring_profile(body, y_ - .05)) / .1, 1, 0))   # profile slope
                up = (Vector((0, 1, 0)) - out * nrm.x).normalized()
                p0 = out * (rr - .012) + Vector((0, y_, 0))
                tip = p0 + out * .075 + up * (.03 + .01 * (q_ % 2))
                b = [p0 + (side * math.cos(t) + up * math.sin(t)) * .009 for t in (0, 2.094, 4.189)]
                m.poly([tuple(v) for v in b] + [tuple(tip)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], 'f4ecc8', 'Paint', recalc=True, vary=.1)
        for k in range(arms):
            a = k * 3.14 + rg.uniform(-.4, .4); y = hgt * rg.uniform(.35, .55); L = rg.uniform(.6, .9)
            dx, dz = math.cos(a), math.sin(a)
            m.tube([(dx * .2, y, dz * .2), (dx * L, y + .05, dz * L), (dx * L * 1.05, y + .35, dz * L * 1.05), (dx * L * 1.05, y + .9 + rg.uniform(0, .4), dz * L * 1.05)], [.17, .17, .17, .13], '3f8f46', 'Paint', 12, curve=3,
                   colorfn=lambda c, b: mixc(hexc('2a6e36'), hexc('5aa85a'), clamp(.5 + .5 * math.sin((c.x + c.z) * 40))))
        if i == 0: m.ball(.12, 'f06aa0', 'Paint', (0, hgt + .02, 0), scale=(1, .6, 1))
    # dead tree (canyon) and burnt tree (Volt Island)
    for nm, colr, seed in (('DeadTree', '8a6f58', 41), ('BurntTree', '2a211d', 42)):
        m = Model(nm, 'Nature', aodist=.8)
        rg = random.Random(seed)
        bk = barkcol(4, base='3a2c22' if nm == 'DeadTree' else '120d0b', moss=0, top='a08a70' if nm == 'DeadTree' else '3a2e28')
        m.tube([(0, -.4, 0), (0, -.2, 0), (.15, 1.5, 0), (-.1, 3.0, .1), (.1, 4.2, 0)], [.42, .34, .26, .18, .07], colr, 'Bark', 10, curve=3, colorfn=bk)
        for k in range(3):
            a = k * 2.1 + .4; ca, sa = math.cos(a), math.sin(a)
            m.tube([(ca * .1, .6, sa * .1), (ca * .4, .15, sa * .4), (ca * .85, -.25, sa * .85)], [.17, .12, .03], colr, 'Bark', 7, curve=2, exact=True, caps=False, colorfn=bk)
        for k in range(5):
            a = k * 1.3 + rg.uniform(-.3, .3); y = rg.uniform(1.6, 3.4); L = rg.uniform(1.0, 1.9)
            p0 = Vector((0, y, 0)); p1 = p0 + Vector((math.cos(a) * L * .5, L * .5, math.sin(a) * L * .5)); p2 = p1 + Vector((math.cos(a + .5) * L * .5, L * .35, math.sin(a + .5) * L * .5))
            m.tube([p0, p1, p2], [.11, .07, .02], colr, 'Bark', 6, curve=2, colorfn=bk)
        if nm == 'BurntTree':
            bt = touch_tree(m)
            for k in range(6):          # lane L4: embers glowing in the cracks, half sunk in the bark (they hung 2-9 cm off it)
                a = k * 1.05; d = Vector((math.cos(a), 0, math.sin(a)))
                m.ball(.05, 'ff7a28', 'Emit', seat(bt, d * .27 + Vector((0, .2 + k * .35, 0)), d, .05, step=.005, sink=.5).to_tuple(), scale=(1, 2, 1))
    # driftwood and shells
    m = Model('Driftwood', 'Nature', aodist=.4)
    drift = lambda c, b: mixc(mixc(hexc('8a7c68'), hexc('e2d8c6'), clamp(.55 + .6 * math.sin(c.x * 3 + 9 * nz(c, 2)))), hexc('6a5c4a'), clamp((.12 - c.y) / .12) * .6)
    m.tube([(-1.5, .14, 0), (-.5, .2, .15), (.6, .17, -.1), (1.5, .12, .05)], [.18, .2, .17, .1], 'c9bba4', 'Bark', 10, curve=3, colorfn=drift)
    m.tube([(.2, .2, -.05), (.7, .5, -.4), (.9, .75, -.5)], [.08, .05, .02], 'c9bba4', 'Bark', 6, curve=2, colorfn=drift)
    # lane L4: Shell0 is a ribbed scallop fan lying convex side up (it was a pinched blob), Shell1 a little spiral
    # whelk lying on its side (it was a 9-tri crumpled sheet floating 2 cm up). Both rest on y 0, sunk a few mm.
    m = Model('Shell0', 'Nature', aodist=.1)
    NA, NR, R0, H0 = 16, 4, .2, .06
    vs, fs = [], []
    for i in range(NR + 1):
        s_ = i / NR
        for j in range(NA + 1):
            u = j / NA; ph = (u - .5) * 2.25                                  # the fan opens ~130 degrees
            rib = .5 + .5 * math.cos(u * NA * math.pi)                         # 8 ribs, crest on every other column
            rr = R0 * s_ * (1 + .07 * rib * s_)
            y = H0 * math.sin(math.pi * min(1, s_ * .92 + .04)) ** .7 * (1 - .55 * (2 * u - 1) ** 4) + .02 * rib * s_ ** .7 - .006
            vs.append((math.sin(ph) * rr, y if s_ > 0 else H0 * .25, math.cos(ph) * rr - .09))
    for i in range(NR):
        for j in range(NA): fs.append((i * (NA + 1) + j, (i + 1) * (NA + 1) + j, (i + 1) * (NA + 1) + j + 1, i * (NA + 1) + j + 1))
    base = len(vs)
    vs += [(x, -.006, z) for x, _, z in vs[NR * (NA + 1):]] + [(0, -.006, -.09)]          # the flat underside
    fs += [(base + j + 1, base + j, base + NA + 1) for j in range(NA)]
    fs += [(NR * (NA + 1) + j + 1, NR * (NA + 1) + j, base + j, base + j + 1) for j in range(NA)]          # the lip
    m.poly(vs, fs, 'f2d9c4', 'Glaze', recalc=True, colorfn=lambda c, b: mixc(mixc(hexc('f7e6d6'), hexc('e89a7a'), clamp(.5 + .5 * math.sin(math.hypot(c.x, c.z + .09) * 90))),
                                                                              hexc('fff4ea'), clamp(c.y / .06) * .35))
    m.box((.07, .024, .035), 'f0d2bc', 'Glaze', (0, .008, -.095), bevel=.007)                  # the hinge ears
    m = Model('Shell1', 'Nature', aodist=.1)
    # a turret of whorls, each one swelling and pinching in at its suture, from the wide mouth to the spire tip
    prof = [(0, -.004), (.045, 0), (.074, .03), (.078, .066), (.052, .104), (.056, .124), (.037, .16), (.039, .174), (.024, .203), (.025, .214), (.012, .238), (0, .258)]
    M = Matrix.Translation(Vector((.12, .061, -.02))) @ Matrix.Rotation(math.radians(82), 4, 'Z') @ Matrix.Rotation(math.radians(20), 4, 'Y')
    m.lathe(prof, 'f4c9b0', 'Glaze', seg=10, exact=True, matrix=M,
            colorfn=lambda c, b: mixc(mixc(hexc('fbe5d0'), hexc('e88d6e'), clamp(.5 + .5 * math.sin(c.y * 120 + math.atan2(c.z, c.x) * 2))), hexc('f8b8a8') if c.y < .03 else hexc('9a4a30'),
                                     clamp(1 - c.y / .03) * .6 if c.y < .03 else clamp(c.y / .26) * .35))
    # boulders, snow rocks, red rocks
    for i, (sx, sy, sz) in enumerate(((3.2, 2.2, 2.8), (2.2, 1.7, 2.0))):
        m = Model(f'Boulder{i}', 'Nature', aodist=1)
        m.rock((sx, sy, sz), '9a958d', (0, sy * .32, 0), seed=60 + i, bevel=.05, boxy=.4)
    for i, (sx, sy, sz) in enumerate(((2.4, 1.5, 2.0), (1.5, 1.1, 1.3))):
        m = Model(f'SnowRock{i}', 'Nature', aodist=.8)
        # lane L4: the snow lies only on the facets that face up, so the chiselled sides and their worn bevels show
        # (the old cap painted every face above a height white, which read as a smooth round lump)
        m.rock((sx, sy, sz), '8a8f99', (0, sy * .3, 0), seed=70 + i, bevel=.04, mat='CaveRock', colorfn=rockcol(-sy * .2, sy * .8, '4c5260', '9aa2b0', .3))
        snow = lambda p, n, k, sy=sy: mixc(k, mixc(hexc('d6e2f2'), hexc('fbfdff'), clamp(p.y / sy * 1.6)), clamp((n.y - .42 - .18 * nz(p, 2.2)) / .16) * clamp((p.y - sy * .05) / (sy * .2)))
        paint(m, snow)
    for i, (sx, sy, sz) in enumerate(((2.6, 2.0, 2.2), (1.6, 1.1, 1.4))):
        m = Model(f'RedRock{i}', 'Nature', aodist=.8)
        m.rock((sx, sy, sz), 'b8603a', (0, sy * .3, 0), seed=80 + i, bevel=.05, boxy=.7, mat='CaveRock',
               colorfn=lambda c, b, sy=sy: mixc(mixc(hexc('a84e2e'), hexc('e09a5e'), .5 + .5 * math.sin(c.y * 6 + nz(c, 1.5) * 1.5)), hexc('6a2c1c'), clamp((-c.y) / sy * 1.4) * .7))
    # red mesa column (canyon scenery, far from the paths)
    m = Model('MesaRed', 'Nature', aodist=3)
    strata = lambda c, b: mixc(hexc('9c4428'), hexc('e09a5c'), clamp(.5 + .5 * math.sin(c.y * 1.6 + nz(c, .4) * .8) + .12 * math.sin(c.y * 7)))
    for j in range(5):
        a = j * 1.257
        m.rock((5.6, 15 - j, 5.6), 'b8603a', (math.cos(a) * 2.2, 5.6, math.sin(a) * 2.2), (0, j * 50, 0), cuts=20, seed=180 + j, boxy=.85, bevel=.1, keep=.86, mat='CaveRock', colorfn=strata)
    m.rock((9, 2.4, 9), 'b8603a', (0, .4, 0), seed=199, bevel=.08, mat='CaveRock', colorfn=strata)
    # ice crystal cluster
    m = Model('IceCrystal', 'Nature', aodist=.5)
    rg = random.Random(90)
    for k in range(7):
        a = k * 2.4; h = (1.8, 1.2, 1.0, .8, .7, .55, .45)[k]; q = .12 + h * .08; t = 0 if k == 0 else rg.uniform(15, 40)
        m.lathe([(q * .7, -.2), (q, h * .12), (q * .9, h * .72), (0, h)], '9fd8ff', 'Glaze', (math.cos(a) * .22 * min(k, 2), 0, math.sin(a) * .22 * min(k, 2)), (math.sin(a) * t, 0, -math.cos(a) * t), seg=6, smooth=False, colorfn=lambda c, b, h=h: mixc(hexc('5aa8e8'), hexc('eaf8ff'), max(0, min(1, c.y / h))))
    m.rock((1.3, .45, 1.1), 'e8eef6', (0, .02, 0), seed=91, bevel=.03, mat='CaveRock')
    # sunflowers, a clump of three
    m = Model('Sunflower', 'Nature', ao=0, angle=70)
    for k, (x, z, hgt) in enumerate(((0, 0, 2.1), (.45, .25, 1.6), (-.35, .35, 1.8))):
        m.tube([(x, -.05, z), (x + .05, hgt * .6, z), (x + .12, hgt, z + .05)], [.04, .035, .03], '4c8a2a', 'Plant', 6, curve=2)
        for j in range(3):
            y = hgt * (.3 + j * .2); a = j * 2.1 + k
            d_, sd = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
            b0 = Vector((x + .05 * min(1, y / (hgt * .6)), y, z))          # lane L4: on the (leaning) stalk, not beside it
            m.poly([tuple(b0), tuple(b0 + d_ * .14 + sd * .09 + Vector((0, .07, 0))), tuple(b0 + d_ * .34 + Vector((0, .04, 0))), tuple(b0 + d_ * .16 + Vector((0, .1, 0))), tuple(b0 + d_ * .14 - sd * .09 + Vector((0, .07, 0)))],
                   [(0, 1, 3), (1, 2, 3), (0, 3, 4), (3, 2, 4)], '4c9a2c', 'Plant', recalc=False, colorfn=lambda cc, b, b0=b0: mixc(hexc('2e6a22'), hexc('6aae3a'), clamp((cc - b0).length / .34)))
        c = Vector((x + .14, hgt + .02, z + .08))
        m.cyl(.17, .06, '5a3418', 'Paint', tuple(c), (0, 0, -70), seg=16,
              colorfn=lambda cc, b: mixc(hexc('2e1a0c'), hexc('7a5a1e'), clamp(.5 + .5 * math.sin(math.hypot(cc.x, cc.z) * 70 + math.atan2(cc.z, cc.x) * 3) - math.hypot(cc.x, cc.z) * 2)))
        for ring, (P_, r0, r1, r2, ph, lean) in enumerate(((16, .14, .26, .42, 0, .05), (16, .12, .22, .34, .5, .02))):
            for i in range(P_):
                g = (i + ph) / P_ * 6.283; g2 = .55 * 6.283 / P_
                ax, up_ = Vector((.94, .342, 0)), Vector((-.342, .94, 0))          # lane L4: petals in the plane of the tilted disc, roots in it
                at = lambda rr, gg, dx=0: c + ax * (.012 + ring * .006 - dx) + up_ * (math.sin(gg) * rr) + Vector((0, 0, math.cos(gg) * rr))
                pv = [at(r0, g), at(r1, g - g2 * .5, lean * .4), at(r2, g, lean), at(r1, g + g2 * .5, lean * .4)]
                m.poly([tuple(v) for v in pv], [(0, 1, 2), (0, 2, 3)], 'f5c518', 'Plant', recalc=False, vary=.06,
                       colorfn=lambda cc, b, c=c: mixc(hexc('e08a10'), hexc('ffd83a'), clamp(((cc - c).length - .12) / .2)))
    # orchard trees: crooked trunks, round crowns, fruit
    for nm, fruit, c1, c2, seed in (('TreeApple', 'd8302a', '3d8a24', '9ad040', 51), ('TreePear', 'c8d040', '468f2a', 'a8d84a', 52)):
        m = tree(nm, 2.6, [((0, 3.4, 0), 1.6), ((1.0, 3.0, .6), 1.1), ((-1.0, 3.1, -.5), 1.2)], 300, 1.2, c1, c2, seed, .2, .9, 3)
        rg = random.Random(seed + 1)
        bt = touch_tree(m)
        for k in range(24):
            d = Vector((rg.uniform(-1, 1), rg.uniform(-.7, .6), rg.uniform(-1, 1))).normalized()
            p = Vector((0, 3.3, 0)) + Vector((d.x * 1.95, d.y * 1.55, d.z * 1.95))
            r_ = .16
            p = seat(bt, p, d, r_)          # lane L4: tuck each fruit into the leaves (five hung 4-12 cm clear of the crown)
            m.lathe([(0, -r_), (r_ * .8, -r_ * .55), (r_, .05), (r_ * .6 if fruit == 'c8d040' else r_ * .8, r_ * .75), (0, r_ * (1.3 if fruit == 'c8d040' else .9))], fruit, 'Paint', tuple(p), seg=7, smooth=False)
    tree('TreeCrooked', 7.5, [((-3.0, 8.8, 1.0), 2.4), ((2.8, 9.4, .4), 2.5), ((.4, 9.8, -2.7), 2.3), ((-.3, 10.6, 2.5), 2.2), ((0, 11.8, 0), 2.6), ((-2.4, 10.2, -1.6), 2.0)], 800, 1.8, '3a8a22', 'a6d438', 53, .95, 2.6, 6)
    # glowing roots for the Underroot
    m = Model('GlowRoot', 'Nature', aodist=.8)
    rg = random.Random(95)
    for k in range(4):
        a = k * 1.6 + rg.uniform(-.3, .3)
        pts = [(math.cos(a) * .2, 2.6 - t * 2.4, math.sin(a) * .2) if t == 0 else (math.cos(a) * (.2 + t * 1.6) + rg.uniform(-.15, .15), 2.6 - t * 2.75, math.sin(a) * (.2 + t * 1.6) + rg.uniform(-.15, .15)) for t in (0, .25, .5, .75, 1)]
        m.tube(pts, [.26, .2, .15, .1, .05], '7a2447', 'Bark', 10, curve=3, colorfn=barkcol(2.6, '3a1424', 0, 'a0406a'))
        for t in (.3, .6, .85):
            p = Vector(pts[int(t * 4)]).lerp(Vector(pts[min(4, int(t * 4) + 1)]), t * 4 % 1)
            m.ball(.09, '5af0d0', 'Emit', tuple(p + Vector((0, .1, 0))), sub=2)



def build3():
    """Small biome props world.py scatters: snowmen, Volt puddles, pickle barrels, bog boardwalks, the frozen fall."""
    # snowman: three snowballs, coal eyes and buttons, carrot nose, twig arms, a scarf
    m = Model('Snowman', 'Nature', aodist=.4)
    for r_, y in ((.55, .5), (.42, 1.28), (.3, 1.88)):
        m.ball(r_, 'f4f8fc', 'Paint', (0, y, 0), sub=3, scale=(1, .92, 1), colorfn=lambda c, b, r_=r_: mixc(hexc('b8c8e0'), hexc('fbfdff'), clamp(.5 + c.y / r_ * .8)))
    for x in (-.1, .1): m.ball(.035, '202428', 'Paint', (x, 1.96, .27), sub=1)
    for y in (1.15, 1.32, 1.49): m.ball(.04, '202428', 'Paint', (0, y, math.sqrt(.42 ** 2 - ((y - 1.28) / .92) ** 2) + .012), sub=1)   # lane L4: on the body, not 17 mm off it
    m.lathe([(.05, 0), (.03, .12), (0, .26)], 'f07a1a', 'Paint', (0, 1.88, .28), (90, 0, 0), seg=6)
    m.torus(.3, .07, 'd8343a', 'Paint', (0, 1.62, 0), seg=14, rs=5)
    for sx in (-1, 1):
        m.tube([(sx * .36, 1.36, 0), (sx * .7, 1.62, .05), (sx * .9, 1.8, 0)], [.03, .022, .012], '5a3a20', 'Bark', 5)
    m.lathe([(0, 0), (.2, 0), (.2, .04), (.13, .05), (.13, .3), (0, .3)], '202428', 'Paint', (0, 2.12, 0), (0, 0, 8), seg=12)   # lane L4: a closed brim that sits on the head
    # puddle: a flat glassy pool with a dark rim, top just above the ground
    m = Model('Puddle', 'Nature', aodist=.3)
    rg = random.Random(97)
    ring = [(math.cos(k / 14 * 6.283) * (1 + rg.uniform(-.18, .18)), math.sin(k / 14 * 6.283) * (.8 + rg.uniform(-.15, .15))) for k in range(14)]
    # lane L4: the muddy rim is a low bank that dips into the ground (a flat ring floated 1.5 cm up, apart from the
    # water), and the water meets its inner edge; the water and the lip keep their heights
    rim = [(x * 1.22, -.03, z * 1.22) for x, z in ring] + [(x * 1.09, .034, z * 1.09) for x, z in ring] + [(x, .028, z) for x, z in ring]
    m.poly(rim, [(k + o, k + o + 14, (k + 1) % 14 + o + 14, (k + 1) % 14 + o) for o in (0, 14) for k in range(14)], '4a3a2c', 'Rock', recalc=False,
           colorfn=lambda c, b: mixc(hexc('5a4836'), hexc('2e241c'), clamp(c.y / .03)))
    m.poly([(0, .028, 0)] + [(x, .028, z) for x, z in ring], [(0, 1 + (k + 1) % 14, 1 + k) for k in range(14)], '5a7aa0', 'Glaze', recalc=False,
           colorfn=lambda c, b: mixc(hexc('8ab4d8'), hexc('3a5a80'), min(1, math.hypot(c.x, c.z))))
    # pickle barrel: staves and hoops, lid half off, pickles poking out
    m = Model('PickleBarrel', 'Nature', aodist=.5)
    m.lathe([(0, 0), (.36, 0), (.42, .45), (.36, .9), (0, .9)], '9a6a3a', 'Bark', seg=14, colorfn=lambda c, b: mixc(b, hexc('6a4424'), .5 if int((math.atan2(c.x, c.z) + 3.2) * 2.2) % 2 else 0))
    for y in (.15, .45, .75): m.torus(.4 if y == .45 else .38, .025, '50545c', 'Metal', (0, y, 0), seg=14, rs=4)
    m.cyl(.34, .03, '6a8a3a', 'Paint', (0, .9, 0), seg=14)
    for k in range(5):
        a = k * 1.25
        m.lathe([(0, -.13), (.05, -.1), (.055, .08), (0, .14)], '5a8a2a', 'Plant', (math.cos(a) * .17, 1.0, math.sin(a) * .17), (math.cos(a) * 25, 0, math.sin(a) * 25), seg=6)
    m.cyl(.36, .04, '7a5030', 'Bark', (.2, .96, .1), (0, 0, 32), seg=14)
    # bog boardwalk: 7 m of planks along Z on stilts, deck top at y 0, origin at its middle
    m = Model('Boardwalk', 'Nature', aodist=.6)
    rg = random.Random(98)
    for k in range(23):
        z = -3.5 + (k + .5) * 7 / 23
        m.box((1.3 + rg.uniform(-.06, .06), .07, .27), mixc(hexc('8a6a44'), hexc('5e4630'), rg.random()), 'Bark', (rg.uniform(-.04, .04), -.035, z), (0, rg.uniform(-3, 3), 0), bevel=.01)
    for sx in (-1, 1):
        m.box((.1, .12, 7.1), '5a4228', 'Bark', (sx * .55, -.13, 0), bevel=.01)
        for z in (-3.2, -1.1, 1.1, 3.2):
            m.cyl(.07, 1.8, '4a3620', 'Bark', (sx * .6, -.9, z), seg=6, colorfn=lambda c, b: mixc(b, hexc('2a3a1a'), clamp((-.1 - c.y) / .5) * .8))
    for sx in (-1, 1):
        m.tube([(sx * .62, .7, -3.4), (sx * .62, .72, 3.4)], .025, '7a6a4a', 'Bark', 5)
        for z in (-3.2, 0, 3.2): m.cyl(.035, .75, '5a4228', 'Bark', (sx * .62, .35, z), seg=5)
    frozen_fall()

def frozen_fall():
    """The Peaks' frozen waterfall: a fluted curtain of ice draped down an 8 m step, loose columns and icicles in front,
    a frozen pool at the foot with a hole where a thread of water still runs. Faces +Z, cliff behind at -Z. Ice is the
    Ice shader (deep blue inside, frost on white tops); the thread of water is WaterFall/Pool (Flow shader)."""
    m = Model('FrozenFall', 'Nature', aodist=1.2)
    rg = random.Random(99)
    H, HW = 8.4, 3.0
    sm = lambda t: clamp(t) * clamp(t) * (3 - 2 * clamp(t))

    def cz(x, y):
        """The curtain's front: hugs the cliff (z -0.8) at the top and bellies out lower down, fluted like organ pipes."""
        k = 1 - y / H
        taper = max(0.0, math.cos(min(1.0, abs(x) / HW) * math.pi / 2)) ** .6
        flute = abs(math.sin(x * 5.2 + math.sin(y * .7) * .6)) * (.12 + .22 * k)
        return -.8 + (1.25 * k ** 1.4 + flute + .08 * math.sin(y * 3.1 + x * 2)) * taper
    vs, fs, nx, ny = [], [], 40, 18
    for j in range(ny + 1):
        y = H * j / ny
        for i in range(nx + 1):
            x = -HW + 2 * HW * i / nx
            vs.append((x, y, cz(x, y)))
    for j in range(ny):
        for i in range(nx): fs.append((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))
    # blue in the flutes' hollows, pale on the ridges, white frost along the top
    ice_c = lambda c, b: mixc(mixc(hexc('5f9fd6'), hexc('d8eefa'), clamp(abs(math.sin(c.x * 5.2 + math.sin(c.y * .7) * .6)) * 1.2)), hexc('f4faff'), sm((c.y - (H - .9)) / .9))
    m.poly(vs, fs, 'bfe6ff', 'Ice', recalc=True, colorfn=ice_c)
    # loose columns hanging off the lip, proud of the curtain: thick at the top, lumpy like candle drips, the longest
    # reaching the ground; a gap is left round x 0.4 for the thread of water
    for k, x in enumerate((-2.35, -1.5, -.7, 1.25, 2.1, 2.6)):
        x += rg.uniform(-.1, .1); w = rg.uniform(.24, .4)
        y0 = 0 if k % 2 == 0 else rg.uniform(1.2, 3.2)                  # some stop short as giant icicles
        h = H - y0
        prof = [(0 if y0 > 0 else w * .7, 0)] + [(w * (min(1.0, t * 3) if y0 > 0 else 1) * (1 + .25 * math.sin(t * 11 + k * 1.7) + .35 * t), h * t) for t in [q / 10 for q in range(1, 10)]] + [(w * 1.4, h)]
        m.lathe(prof, 'bfe6ff', 'Ice', (x, y0, cz(x, (y0 + H) * .5) + w * .7 + .03), seg=9, scale=(1, 1, .8),
                colorfn=lambda c, b, h=h: mixc(hexc('6aaee0'), hexc('eaf6ff'), clamp(c.y / h * .7 + .2)))
    # icicles hanging off the lip
    for k in range(14):
        x = -2.7 + k * .42 + rg.uniform(-.1, .1); L_ = rg.uniform(.6, 1.8) * (1.4 if abs(x) < 1.2 else 1)
        m.lathe([(.13, 0), (.09, L_ * .35), (.05, L_ * .7), (0, L_)], 'd8f0ff', 'Ice', (x, H - .05, cz(x, H) + .1), (180, 0, 0), seg=6, smooth=False,
                colorfn=lambda c, b: mixc(hexc('f4faff'), hexc('8cc4ec'), clamp(-c.y * .8)))
    # snow on the lip and the cliff behind
    for k in range(6):                                                  # snow drifted along the lip, in lumps
        x = -2.9 + k * 1.15 + rg.uniform(-.2, .2)
        m.rock((rg.uniform(1.3, 1.9), rg.uniform(.45, .7), rg.uniform(1.0, 1.5)), 'f4f8fc', (x, H + .05, -.95 + rg.uniform(-.2, .2)), (0, rg.uniform(0, 360), 0),
               seed=120 + k, bevel=.12, keep=.8, sub=2, mat='CaveRock')
    m.rock((8.5, 9, 2.4), 'c8d4de', (0, 4.2, -1.9), seed=101, bevel=.1, keep=.9, mat='CaveRock',
           colorfn=lambda c, b: hexc('f4f8fc') if c.y > 3.9 else mixc(b, hexc('8894a0'), .4))
    # the frozen pool: clear blue ice, snow drifted round its edge, a dark hole near the middle where the thread lands
    m.lathe([(0, .12), (1.2, .12), (2.6, .09), (3.4, .04), (3.7, -.05)], 'a6d6f0', 'Ice', (.1, 0, 1.55), seg=24, scale=(1.08, 1, .62),
            colorfn=lambda c, b: mixc(b, hexc('f4faff'), clamp((math.hypot(c.x, c.z) - 2.6) / 1.0) * .8))
    for k in range(12):
        a = k / 12 * math.tau + rg.uniform(-.15, .15)
        m.rock((rg.uniform(.9, 1.6), rg.uniform(.25, .45), rg.uniform(.7, 1.1)), 'f4f8fc', (.1 + math.cos(a) * 3.8, .05, 1.55 + math.sin(a) * 2.3), (0, math.degrees(-a), 0),
               seed=110 + k, bevel=.08, keep=.9, mat='CaveRock')
    m.lathe([(0, .02), (.45, .04), (.62, .13), (.75, .12)], '1e3a52', 'Ice', (.4, 0, 1.15), seg=14, exact=True)      # the hole's dark rim
    # the thread of water still running down the middle of the curtain
    w = m.part('Water', (0, 4, 0))
    path = [(H - .2, cz(.4, H - .2) + .05)] + [(y, cz(.4, y) + .07) for y in [H - .2 - (H - .4) * q / 14 for q in range(1, 15)]] + [(.2, 1.1)]
    L = [0.0]
    for (y1, z1), (y2, z2) in zip(path, path[1:]): L.append(L[-1] + math.hypot(y2 - y1, z2 - z1))
    vs, uv, fs = [], [], []
    for j, (y, z) in enumerate(path):
        hw = .13 + .07 * j / len(path)
        for i in range(3):
            vs.append((.4 - hw + hw * i, y, z)); uv.append((1 + i * .4995, L[j] * 2.2))
    for j in range(len(path) - 1):
        for i in range(2): fs.append((j * 3 + i, j * 3 + i + 1, (j + 1) * 3 + i + 1, (j + 1) * 3 + i))
    tc = lambda c, b: mixc(hexc('8cc8e2'), hexc('ffffff'), clamp(1 - c.y / 1.2))
    w.poly(vs, fs, 'ffffff', 'WaterFall', recalc=False, vary=0, uvl=uv, colorfn=tc)
    w.poly(vs, [f[::-1] for f in fs], 'ffffff', 'WaterFall', recalc=False, vary=0, uvl=uv, colorfn=tc)
    pool = m.part('Melt', (.4, .1, 1.15))
    pool.lathe([(0, 0), (.5, 0)], '3a7a9a', 'Pool', (.4, .1, 1.15), seg=14, exact=True)


def build4():
    """The sequel's set dressing (world.py places these): farm clutter for field edges, beach and camp life, and the
    pieces each area's set piece is built from. Every model stands on y=0 with its front facing +Z."""
    import town as T
    blob, card, crate, sack, weather = T.blob, T.card, T.crate, T.sack, T.weather
    WD, WL, WK, IRON, RED, CREAM = 'a8703c', 'c99a5f', '6b4527', '3b3f4a', 'c8402e', 'f2e6cc'

    def beet(m, at, k=1.0, rg=None):
        """A pulled beet lying in a crate or barrow: a red root and a few leaf cards."""
        x, y, z = at
        blob(m, .12 * k, 'a3205a', 'Paint', (x, y, z), scale=(1, .9, 1), seg=8, colorfn=lambda c, b: mixc(b, hexc('d84a7a'), clamp(c.y / (.12 * k)) * .5))
        for i in range(3):
            a = i * 2.1 + (rg.random() if rg else 0)
            d = Vector((math.cos(a), 0, math.sin(a)))
            b = Vector((x, y + .09 * k, z))
            card(m, [b.to_tuple(), (b + d * .1 * k + Vector((0, .2, 0)) * k + Vector((-d.z, 0, d.x)) * .06 * k).to_tuple(),
                     (b + d * .2 * k + Vector((0, .3, 0)) * k).to_tuple(), (b + d * .1 * k + Vector((0, .2, 0)) * k - Vector((-d.z, 0, d.x)) * .06 * k).to_tuple()],
                 mixc(hexc('3f8a2a'), hexc('7ac43a'), rg.random() if rg else .5), 'Leafy')

    # wheelbarrow: wooden tray on one iron wheel, handles to -Z, a few beets in it
    m = Model('Wheelbarrow', 'Nature', aodist=.5)
    m.box((.62, .3, .95), WL, 'Wood', (0, .58, .02), taper=(1.3, 1.18), bevel=.02)
    m.box((.6, .05, .92), WK, 'Wood', (0, .46, .02), bevel=.01)
    for sx in (-1, 1):
        m.beam((sx * .26, .47, .55), (sx * .32, .62, -1.05), .03, WD, 'Wood', square=True)
        m.beam((sx * .26, .45, -.35), (sx * .28, 0, -.42), .028, WK, 'Wood', square=True)
        m.beam((sx * .05, .3, .62), (sx * .24, .47, .45), .02, IRON, 'Metal')
    m.torus(.27, .045, '2b2d35', 'Rubber', (0, .3, .62), (0, 0, 90), seg=18, rs=6)
    m.cyl(.06, .14, '6a707c', 'Metal', (0, .3, .62), (0, 0, 90), seg=10)
    rg = random.Random(3)
    for i in range(5): beet(m, (rg.uniform(-.18, .18), .66, rg.uniform(-.25, .3)), .9, rg)
    weather(m, h=.6, dark=.2, moss='4a6a32', mossh=.3, seed=3)

    # three burlap sacks, one slumped against the others
    m = Model('Sacks', 'Nature', aodist=.4)
    sack(m, (-.3, 0, 0), 1.0, 'c8b080', 20); sack(m, (.32, 0, .05), .9, 'b8a070', -30); sack(m, (0, 0, -.42), 1.05, 'd0b888', 70)
    m.lathe([(0, 0), (.2, .01), (.27, .1), (.28, .25), (.24, .4), (.12, .5), (0, .52)], 'c0a878', 'Cloth', (.1, .22, .26), (80, 30, 0), seg=10, exact=True, scale=(1, 1, .8))   # lane L4: slumped against the others (it lay 23 cm clear)

    # crates of produce: beets for the field edges and the market, apples for the orchard
    for name, fruit in (('BeetCrate', 'beet'), ('AppleCrate', 'apple')):
        m = Model(name, 'Nature', aodist=.4)
        rg = random.Random(len(name))
        crate(m, (0, 0, 0), (.8, .42, .56), 0, WL, lid=False)
        m.box((.76, .02, .52), WK, 'Wood', (0, .3, 0), bevel=0)
        crate(m, (.12, 0, -.62), (.8, .42, .56), 8, WD, lid=True)
        for i in range(12 if fruit == 'apple' else 6):
            x, z = -.3 + (i % (4 if fruit == 'apple' else 3)) * (.2 if fruit == 'apple' else .3) + rg.uniform(-.03, .03), -.16 + (i // (4 if fruit == 'apple' else 3)) * (.16 if fruit == 'apple' else .3)
            if fruit == 'beet': beet(m, (x, .42, z), 1.0, rg)
            else:
                c = ('c8282a', 'e04a2a', '9ac83a', 'd83a2a')[i % 4]
                blob(m, .07, c, 'Glaze', (x, .38, z), scale=(1, .9, 1), seg=8, colorfn=lambda q, b: mixc(b, hexc('f2d04a'), clamp(q.y / .07) * .25))
                m.beam((x, .44, z), (x + .01, .47, z), .006, '5a3a20', 'Wood', seg=4)

    # beach parasol over a striped towel
    m = Model('Parasol', 'Nature', aodist=.6)
    m.cyl(.025, 2.3, CREAM, 'Paint', (0, 1.1, 0), (0, 0, -6), seg=8)

    def canopy(m, at, R, h, n, c1, c2, tilt=0):
        """An umbrella of n flat panels alternating c1/c2 (each panel its own vertices, so the stripes stay crisp)."""
        M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(tilt), 4, 'Z')
        for k in range(n):
            a0, a1 = k / n * 6.283, (k + 1) / n * 6.283
            q = lambda a, r, y: (M @ Vector((math.cos(a) * r, y, math.sin(a) * r))).to_tuple()
            card(m, [q(0, 0, h), q(a0, R * .55, h * .58), q(a0, R, 0), q((a0 + a1) / 2, R * .97, .06), q(a1, R, 0), q(a1, R * .55, h * .58)], c1 if k % 2 else c2, 'Cloth')
    canopy(m, Vector((-.12, 2.05, 0)), 1.2, .42, 12, 'e8402e', 'fff4e0', -6)
    m.box((.8, .015, 1.7), '2a8ac8', 'Cloth', (.55, .01, .3), (0, 12, 0), bevel=0, colorfn=lambda c, b: hexc('fff4e0') if int((c.z + 2) * 5) % 2 else b)
    m.box((.3, .12, .2), 'f2c230', 'Cloth', (.5, .06, .95), (0, 12, 0), bevel=.04)
    # deckchair: a wooden frame with a striped canvas sling
    m = Model('Deckchair', 'Nature', aodist=.4)
    for sx in (-1, 1):
        m.beam((sx * .28, 0, .45), (sx * .28, .95, -.35), .025, WL, 'Wood', square=True)
        m.beam((sx * .3, 0, -.4), (sx * .3, .5, .2), .025, WL, 'Wood', square=True)
        m.beam((sx * .3, .5, .2), (sx * .3, .45, .55), .02, WL, 'Wood', square=True)      # lane L4: the arm starts on the back leg (it floated 46 mm off it)
    for k in range(5):
        x0, x1 = -.26 + k * .104, -.26 + (k + 1) * .104
        for f in (((x0, .38, .4), (x1, .38, .4), (x1, .28, .1), (x0, .28, .1)), ((x0, .28, .1), (x1, .28, .1), (x1, .9, -.3), (x0, .9, -.3))):
            card(m, list(f), ('2a8ac8', 'fff4e0', 'e8402e', 'fff4e0', '2a8ac8')[k], 'Cloth')

    # cafe table for the town square: a round table, two chairs and a little parasol
    m = Model('CafeTable', 'Nature', aodist=.5)
    m.lathe([(0, .74), (.42, .74), (.44, .76), (.42, .78), (0, .78)], 'f2f0e8', 'Paint', seg=16)
    m.cyl(.03, .74, IRON, 'Metal', (0, .39, 0), seg=8); m.lathe([(0, 0), (.25, 0), (.2, .04), (0, .05)], IRON, 'Metal', seg=12)   # lane L4: column foot off the base's floor
    for k, a in enumerate((20, 200)):
        q = math.radians(a); cx, cz = math.cos(q) * .72, math.sin(q) * .72
        m.cyl(.2, .04, '2a6a5a', 'Paint', (cx, .46, cz), seg=12)
        for j in range(4):
            b = math.radians(a + 45 + j * 90); m.beam((cx + math.cos(b) * .14, 0, cz + math.sin(b) * .14), (cx + math.cos(b) * .12, .45, cz + math.sin(b) * .12), .014, IRON, 'Metal', seg=5)
        bx, bz = cx + math.cos(q) * .19, cz + math.sin(q) * .19
        m.box((.36, .44, .03), '2a6a5a', 'Paint', (bx, .68, bz), (8, 90 - a, 0), bevel=.01)     # lane L4: the back meets the seat (36 mm gap)
    m.cyl(.02, 1.7, CREAM, 'Paint', (0, 1.55, 0), seg=6)
    canopy(m, Vector((0, 2.3, 0)), .95, .3, 10, 'f2c230', 'fff4e0')
    blob(m, .05, 'e0305a', 'Paint', (.1, .82, -.05), seg=6); m.cyl(.04, .12, 'ffffff', 'Glaze', (-.15, .84, .1), seg=8)

    # beach hut: a striped wooden cabin on a little deck, pitched roof
    m = Model('BeachHut', 'Nature', aodist=1)
    for k in range(10):
        x = -1.1 + (k + .5) * .22
        c = ('e8402e', 'fff4e0', '2a8ac8', 'fff4e0', 'f2c230')[(k // 2) % 5] if k % 2 == 0 else 'fff4e0'
        for z, w in ((1.2, None), (-1.2, None)):
            if z > 0 and 3 <= k <= 6: continue
            m.box((.22, 2.0, .06), c, 'Wood', (x, 1.25, z), bevel=.01, vary=.06)
    for sx in (-1, 1):
        for k in range(11): m.box((.06, 2.0, .22), ('2a8ac8' if k % 2 == 0 else 'fff4e0'), 'Wood', (sx * 1.1, 1.25, -1.1 + (k + .5) * .2), bevel=.01, vary=.06)
    m.box((.68, 1.85, .06), '2a8ac8', 'Wood', (.1, 1.18, 1.32), (0, -25, 0), bevel=.01)
    m.prism([(-1.35, 0), (1.35, 0), (0, .9)], 2.9, 'b5342c', 'Wood', (0, 2.25, 0), bevel=.03)
    m.box((2.6, .1, 3.4), WL, 'Wood', (0, .2, .3), bevel=.02)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.12, .4, .12), WK, 'Wood', (sx * 1.15, .0, .3 + sz * 1.55), bevel=.02)
    m.box((0.60, 0.60, .05), '3a3028', 'Paint', (-0.6, 1.6, 1.24), bevel=.01)  # frame; the pane is a Window quad (lit room at night)
    m.poly([(-0.850, 1.350, 1.270), (-0.350, 1.350, 1.270), (-0.350, 1.850, 1.270), (-0.850, 1.850, 1.270)], [(0, 1, 2, 3)],
           '35485a', 'Window', recalc=False, vary=0, uvl=[(10, 10), (10 + .999, 10), (10 + .999, 10 + .999), (10, 10 + .999)])
    weather(m, h=1.0, dark=.15, dirt=.1, seed=5)

    # the bog's sunken shack: a stilt hut slumped into the water, roof broken, door hanging (world.py tilts it)
    m = Model('SunkenShack', 'Nature', aodist=1.2)
    rg = random.Random(12)
    WB = '6a5238'
    for sx, sz, L in ((-1, 0, 3.0), (1, 0, 3.0), (0, -1, 2.6), (0, 1, 2.6)):
        for k in range(9):
            y = .2 + k * .26
            w = L
            if sz == 1 and k < 7:            # the door gap
                for x0, x1 in ((-1.3, -.45), (.45, 1.3)):
                    m.box((x1 - x0, .24, .06), mixc(hexc(WB), hexc('8a6a48'), rg.random()), 'Bark', ((x0 + x1) / 2, y, 1.5 + .014 * (k % 2)), (0, 0, rg.uniform(-2, 2)), bevel=.01)
                continue
            if sx == 1 and k in (3, 4, 5): continue    # a hole in the side wall
            st = .014 * (k % 2)          # lane L4: lap alternate boards like clapboard; tilted neighbours overlapped coplanar and flickered
            if sx: m.box((.06, .24, w), mixc(hexc(WB), hexc('8a6a48'), rg.random()), 'Bark', (sx * (1.3 + st), y, 0), (rg.uniform(-2, 2), 0, 0), bevel=.01)
            else: m.box((w, .24, .06), mixc(hexc(WB), hexc('8a6a48'), rg.random()), 'Bark', (0, y, sz * (1.5 + st)), (0, 0, rg.uniform(-2, 2)), bevel=.01)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.16, 3.6, .16), '4a3a26', 'Bark', (sx * 1.32, 1.0, sz * 1.52), bevel=.02)
    for sx in (-1, 1):       # the roof: one side sagging, planks missing
        for k in range(8):
            if sx == 1 and k in (2, 3, 5): continue
            z = -1.6 + (k + .5) * .4
            m.box((1.7, .06, .42), mixc(hexc('5a4a3a'), hexc('7a6a4a'), rg.random()), 'Bark', (sx * .72, 2.75 - (.25 if sx == 1 else 0), z), (0, 0, sx * -(28 + (8 if sx == 1 else 0)) + rg.uniform(-3, 3)), bevel=.01)
    m.box((.7, 1.7, .05), '5a4228', 'Bark', (.6, 1.0, 1.75), (0, -40, 8), bevel=.01)
    m.box((.5, .4, .05), '1a1a14', 'Paint', (-1.33, 1.5, 0), (0, 90, 0), bevel=0)
    for k in range(6):          # a rickety jetty to the door
        m.box((1.0, .06, .26), mixc(hexc(WB), hexc('8a6a48'), rg.random()), 'Bark', (rg.uniform(-.05, .05), .3 - k * .02, 1.9 + k * .32), (rg.uniform(-4, 4), rg.uniform(-6, 6), 0), bevel=.01)
    for sx in (-1, 1):          # lane L4: the jetty boards lie on two stringers on posts (they floated 14-44 mm apart)
        m.beam((sx * .36, .255, 1.72), (sx * .36, .15, 3.6), .04, '4a3a26', 'Bark', square=True)
        m.cyl(.06, 1.0, '4a3a26', 'Bark', (sx * .36, -.32, 3.45), seg=6)
    m.cards([((-1.1, 3.0, -.6), .5), ((1.0, 2.6, .9), .45), ((-1.3, 1.0, 1.4), .4)], 90, .5, '3a6a22', '7aa83a', seed=12)
    weather(m, h=1.6, dark=.35, moss='4a6a2a', mossh=1.4, seed=12)

    # irrigation: a raised pipe on trestles with sprinkler heads, 6 m along X, and a hand pump at one end
    m = Model('Irrigation', 'Nature', aodist=.6)
    m.cyl(.06, 6.2, '6a8a9a', 'Metal', (0, 1.0, 0), (0, 0, 90), seg=10)
    for x in (-2.8, 0, 2.8):
        for sz in (-1, 1): m.beam((x, 0, sz * .45), (x, 1.05, 0), .035, WK, 'Wood', square=True)
        m.cyl(.08, .1, '4a5a68', 'Metal', (x, 1.0, 0), (0, 0, 90), seg=10)
    for x in (-1.4, 1.4):
        m.cyl(.015, .35, '6a707c', 'Metal', (x, 1.2, 0), seg=6); m.lathe([(0, 0), (.06, .02), (.07, .05), (0, .06)], 'c8a040', 'Metal', (x, 1.37, 0), seg=8)
    m.cyl(.07, 1.12, '4a5a68', 'Metal', (-3.2, .66, 0), seg=10)         # lane L4: the pump column reaches the handle and wheel
    m.box((.3, .5, .3), '2a6a5a', 'Metal', (-3.2, .25, 0), bevel=.03)
    m.beam((-3.2, 1.0, 0), (-3.6, 1.35, 0), .025, IRON, 'Metal', seg=6)
    m.torus(.18, .025, 'b5342c', 'Metal', (-3.2, 1.15, .12), (90, 0, 0), seg=12, rs=5)
    m.beam((-3.2, 1.15, 0), (-3.2, 1.15, .14), .02, IRON, 'Metal', seg=6)           # lane L4: the wheel on a spindle, with spokes
    for q in (0, 90): m.beam((-3.2 - .17 * math.cos(math.radians(q)), 1.15 - .17 * math.sin(math.radians(q)), .12), (-3.2 + .17 * math.cos(math.radians(q)), 1.15 + .17 * math.sin(math.radians(q)), .12), .012, 'b5342c', 'Metal', seg=5)
    m.beam((-3.2, 1.0, 0), (-3.07, 1.0, 0), .055, '4a5a68', 'Metal', seg=10)          # and an elbow into the main pipe
    m.lathe([(0, 0), (.45, 0), (.5, .3), (0, .3)], '4a3a28', 'Wood', (-3.2, 0, -.9), seg=14)
    m.lathe([(0, .26), (.46, .26), (0, .27)], '5a8aa8', 'Glaze', (-3.2, 0, -.9), seg=14)

    # water tank on a timber stand, with a ladder: a field-edge landmark you can see over the beets
    m = Model('WaterTank', 'Nature', aodist=1.2)
    for sx in (-1, 1):
        for sz in (-1, 1): m.beam((sx * .9, 0, sz * .9), (sx * .75, 3.0, sz * .75), .08, WK, 'Wood', square=True)
    for y in (1.0, 2.0):
        for a in range(4): m.beam(*[(math.cos(math.radians(a * 90 + 45 + d)) * (1.25 - y * .05), y, math.sin(math.radians(a * 90 + 45 + d)) * (1.25 - y * .05)) for d in (0, 90)], .04, WD, 'Wood', square=True)
    m.box((1.8, .12, 1.8), WD, 'Wood', (0, 3.05, 0), bevel=.02)
    m.lathe([(0, 0), (1.0, 0), (1.0, 1.7), (.9, 1.95), (0, 2.05)], '8a9aa8', 'Metal', (0, 3.1, 0), seg=20, colorfn=lambda c, b: mixc(b, hexc('6a7a88'), .5 + .5 * math.sin(math.atan2(c.z, c.x) * 18)))
    for y in (3.5, 4.2): m.torus(1.01, .03, '5a6470', 'Metal', (0, y, 0), seg=24, rs=5)
    for sx in (-1, 1): m.beam((sx * .22, 0, 1.25), (sx * .22, 5.0, 1.02), .03, WL, 'Wood', square=True)
    for k in range(12): m.beam((-.22, .35 + k * .38, 1.25 - k * .019), (.22, .35 + k * .38, 1.25 - k * .019), .02, WL, 'Wood', seg=5)
    m.cyl(.08, 2.6, '5a6a78', 'Metal', (.7, 1.6, .5), seg=8)
    weather(m, h=1.5, dark=.2, moss='4a6a32', mossh=.5, seed=7)

    # the Ridge maintenance hut: corrugated tin shed with a lamp, a gas bottle and spare blades
    m = Model('MaintHut', 'Nature', aodist=1)
    tin = lambda c, b: mixc(b, hexc('7a848e'), .5 + .5 * math.sin((c.x + c.z) * 28))
    for sx in (-1, 1): m.box((.05, 2.4, 3.2), 'a9b0b8', 'Metal', (sx * 1.6, 1.2, 0), colorfn=tin, bevel=0)
    m.box((3.2, 2.4, .05), 'a9b0b8', 'Metal', (0, 1.2, -1.6), colorfn=tin, bevel=0)
    for x0, x1 in ((-1.6, -.5), (.5, 1.6)): m.box((x1 - x0, 2.4, .05), 'a9b0b8', 'Metal', ((x0 + x1) / 2, 1.2, 1.6), colorfn=tin, bevel=0)
    m.box((1.0, .4, .05), 'a9b0b8', 'Metal', (0, 2.2, 1.6), bevel=0)
    m.box((.95, 2.0, .05), '2a6a8a', 'Paint', (.05, 1.0, 1.62), bevel=.01)
    m.box((3.6, .06, 3.8), '8a949e', 'Metal', (0, 2.62, .1), (8, 0, 0), colorfn=lambda c, b: mixc(b, hexc('6a747e'), .5 + .5 * math.sin(c.x * 28)), bevel=0)
    m.box((0.70, 0.50, .05), '3a3028', 'Paint', (-1.0, 1.5, 1.63), bevel=.01)  # frame; the pane is a Window quad (lit room at night)
    m.poly([(-1.300, 1.300, 1.660), (-0.700, 1.300, 1.660), (-0.700, 1.700, 1.660), (-1.300, 1.700, 1.660)], [(0, 1, 2, 3)],
           '35485a', 'Window', recalc=False, vary=0, uvl=[(12, 8), (12 + .999, 8), (12 + .999, 8 + .999), (12, 8 + .999)])
    m.box((.3, .2, .2), IRON, 'Metal', (0, 2.35, 1.75), bevel=.02); blob(m, .09, 'ffd37a', 'Emit', (0, 2.2, 1.8), seg=8, vary=0)
    m.cyl(.15, .7, 'c8402e', 'Metal', (1.9, .35, 1.0), seg=10); m.ball(.15, 'c8402e', 'Metal', (1.9, .7, 1.0), sub=2, scale=(1, .5, 1))
    for k in range(2): m.box((.35, 5.2, .06), 'f4f4f0', 'Paint', (-1.85 - k * .12, 2.5, -.6 + k * .5), (0, 10 * k, 4 + k * 3), taper=(.45, 1), bevel=.02)
    crate(m, (1.95, 0, -.6), (.6, .5, .5), 20, WL, mark='c8402e')
    weather(m, h=1.0, dark=.25, dirt=.2, rust='9a5532', rusth=1.0, seed=9)
    # windsock: a striped sock on a mast, blown out to +X
    m = Model('Windsock', 'Nature', aodist=.5)
    # lane L4: a stouter tapered mast with a foot and a cap, and a fuller sock that bellies and droops a little: the
    # old 5 cm pole and 20 cm sock read as a line at distance. Mast top, sock length and heading are unchanged.
    m.cyl(.085, 5.0, 'f4f4f0', 'Paint', (0, 2.5, 0), r2=.06, seg=8, colorfn=lambda c, b: hexc('c8402e') if int(c.y * 1.5) % 2 else b)
    m.cyl(.15, .3, IRON, 'Metal', (0, .16, 0), r2=.11, seg=8, bevel=.02)
    m.lathe([(0, 0), (.075, 0), (.075, .02), (.05, .05), (0, .06)], IRON, 'Metal', (0, 4.97, 0), seg=8, exact=True)
    m.torus(.25, .028, IRON, 'Metal', (.05, 4.85, 0), (0, 0, 90), seg=12, rs=4, exact=True)
    m.lathe([(.25, 0), (.255, .3), (.22, .7), (.17, 1.1), (.13, 1.35)], 'e86a2a', 'Cloth', (.06, 4.85, 0), (0, 0, -84), seg=12, exact=True, curve=2,
            colorfn=lambda c, b: hexc('fff4e0') if int(c.y / .45) % 2 else b)

    # campfire: a ring of stones, crossed logs and flames (glowing), a log to sit on and a kettle
    m = Model('Campfire', 'Nature', aodist=.4)
    for k in range(9):
        a = k / 9 * 6.283
        m.rock((.32, .22, .28), '7a756c', (math.cos(a) * .6, .07, math.sin(a) * .6), (0, k * 40, 0), cuts=8, seed=300 + k, sub=2, bevel=.02)
    for k in range(4):
        a = k * .8
        m.beam((math.cos(a) * .4, .05, math.sin(a) * .4), (-math.cos(a) * .1, .32, -math.sin(a) * .1), .06, '5a3a22', 'Bark', seg=6)
    m.cyl(.32, .04, '2a1a12', 'Rock', (0, .02, 0), seg=10)
    fire = m.part('Fire')
    # lane L4: a fat glowing core with licking tongues round it (each one curls, twists and tapers to its own height)
    # instead of four plain cones; the tallest tip still ends at y .87
    fire.lathe([(.2, 0), (.19, .1), (.13, .24), (.06, .36), (0, .42)], 'ff8a2a', 'Emit', (0, .12, 0), seg=8, exact=True, vary=0,
               colorfn=lambda c, b: mixc(hexc('fff0a0'), hexc('ffa030'), clamp(c.y / .42)))
    frg = random.Random(301)
    for k, (a, rr, hh) in enumerate(((0, .02, .75), (1.1, .11, .5), (2.3, .12, .58), (3.3, .1, .44), (4.4, .12, .54), (5.4, .1, .4), (.6, .14, .34))):
        ca, sa = math.cos(a), math.sin(a)
        sw = frg.uniform(-.6, .6)
        pts, rs = [], []
        for j in range(5):
            t = j / 4
            b_ = a + sw * t                                                   # curl round the fire as it rises
            lean = rr * (1 + .5 * t) + .05 * math.sin(t * 3.0 + k)              # sway out, then back in at the tip
            pts.append((math.cos(b_) * lean, .12 + hh * t, math.sin(b_) * lean))
            rs.append((.085 if k else .11) * (1 - t) ** .8 * (1 + .25 * math.sin(t * 3.14)) + .004)
        fire.tube(pts, rs, 'ff8a2a', 'Emit', 5, exact=True, flat=.75, caps=False, vary=0,
                  colorfn=lambda c, b, hh=hh: mixc(mixc(hexc('ffe27a'), hexc('ff7a1a'), clamp((c.y - .12) / hh * 1.3)), hexc('e8401a'), clamp(((c.y - .12) / hh - .7) / .3)))
    m.tube([(-.8, .2, 1.2), (.8, .2, 1.3)], .18, '6a4a2e', 'Bark', 10)
    m.lathe([(0, 0), (.14, .02), (.15, .16), (.1, .22), (0, .22)], '3a3d44', 'Metal', (.62, .12, -.55), seg=10)

    # timbered mine entrance, set into a canyon wall: posts, a lintel, braces, a dark mouth, rails and a lamp
    m = Model('MineEntrance', 'Nature', aodist=1.5)
    for sx in (-1, 1):
        m.box((.32, 4.2, .32), '6a4a2e', 'Wood', (sx * 1.9, 2.1, 0), (0, 0, sx * -3), bevel=.03)
        m.beam((sx * 1.85, 3.3, 0), (sx * 1.2, 4.0, 0), .1, '5a3e26', 'Wood', square=True)
        m.box((.3, 3.6, .3), '5a3e26', 'Wood', (sx * 1.8, 1.8, -2.4), bevel=.03)
    m.box((4.6, .4, .4), '6a4a2e', 'Wood', (0, 4.25, 0), bevel=.04)
    m.box((4.2, .35, .35), '5a3e26', 'Wood', (0, 3.75, -2.4), bevel=.04)
    m.box((3.4, 3.9, 4.8), '0d0b09', 'Rock', (0, 1.95, -2.4), bevel=0)
    m.box((3.6, .05, 5.0), '3a2a1e', 'Rock', (0, .02, -2.0), bevel=0)
    for sx in (-1, 1): m.box((.07, .07, 6.0), '6a6460', 'Metal', (sx * .5, .08, -1.0), bevel=.01)
    for k in range(9): m.box((1.4, .07, .18), '4a3422', 'Wood', (0, .04, 1.6 - k * .6), bevel=.01)
    m.box((1.8, .6, .08), 'c8a060', 'Wood', (0, 4.75, .25), (0, 0, 4), bevel=.02)
    m.text('MINE', .38, '3a1a12', (0, 4.75, .3), (0, 180, 4), .03)
    m.beam((1.83, 3.25, .05), (1.6, 3.22, .6), .02, IRON, 'Metal', seg=5)          # lane L4: the bracket comes out of the post
    m.beam((1.6, 3.23, .6), (1.6, 3.1, .6), .012, IRON, 'Metal', seg=5)            # and the lamp hangs from it (52 mm gap)
    blob(m, .11, 'ffc24a', 'Emit', (1.6, 3.0, .6), scale=(1, 1.4, 1), seg=8, vary=0)
    rg = random.Random(31)
    for k in range(8):
        a = (k / 7) * math.pi
        m.rock((rg.uniform(1.6, 2.6), rg.uniform(1.5, 2.6), rg.uniform(1.5, 2.4)), '9a5038', (math.cos(a) * 3.0, .4 + math.sin(a) * 3.8, -1.2 + rg.uniform(-.4, .3)), (0, rg.uniform(0, 360), 0), seed=320 + k, cuts=12, bevel=.06,
               colorfn=lambda c, b: mixc(b, hexc('c8704a'), clamp(c.y * .4 + .2)))
    weather(m, h=1.2, dark=.3, dirt=.2, seed=31)

    # the smugglers' hoard: a heap of gold, spilled coins, goblets, gems and an open sea chest
    m = Model('TreasureHoard', 'Nature', aodist=.6)
    GOLD = 'f2c230'
    m.lathe([(0, .55), (.5, .45), (1.0, .2), (1.3, 0), (0, 0)], GOLD, 'Metal', (0, 0, 0), seg=18, scale=(1.2, 1, .9),
            colorfn=lambda c, b: mixc(b, hexc('fff0a0'), clamp(.5 + noise.noise(c * 9) * 1.2) * .6))
    rg = random.Random(77)
    for k in range(40):
        a, d = rg.uniform(0, 6.283), rg.uniform(.1, 1.9)
        y = max(0, .55 * (1 - d / 1.35)) if d < 1.35 else 0
        m.cyl(.06, .015, GOLD, 'Metal', (math.cos(a) * d * 1.1, y + .01, math.sin(a) * d * .9), (rg.uniform(-30, 30), 0, rg.uniform(-30, 30)), seg=8)
    for k, (x, z, c) in enumerate(((-.5, .3, 'e0305a'), (.4, -.2, '30a0e0'), (.1, .5, '40d080'), (-.2, -.4, 'b04ad8'), (.7, .3, 'e0305a'))):
        blob(m, .08, c, 'Glaze', (x, .32 - abs(x) * .15, z), seg=6, scale=(1, 1.2, 1))
    for x, z, t in ((.9, .5, 0), (-1.0, -.2, 70)):
        m.lathe([(0, 0), (.1, 0), (.03, .05), (.03, .18), (.12, .22), (.13, .34), (0, .3)], GOLD, 'Metal', (x, .003, z), (0, 0, t), seg=10)
    m.box((1.0, .55, .65), '7a4a2a', 'Wood', (-.4, .28, -1.1), (0, 15, 0), bevel=.03)
    m.box((1.0, .08, .65), '7a4a2a', 'Wood', (-.4, .75, -1.5), (-70, 15, 0), bevel=.02)
    for dx in (-.42, .42): m.box((.06, .58, .68), GOLD, 'Metal', (-.4 + dx * .97, .28, -1.1 + dx * .26), (0, 15, 0), bevel=.01)
    m.lathe([(0, .5), (.42, .5), (.42, .52), (0, .53)], GOLD, 'Metal', (-.4, .05, -1.1), seg=10, scale=(1.1, 1, .7))
    m.lathe([(0, 0), (.14, 0), (.16, .06), (0, .07)], 'd0c8b8', 'Paint', (1.1, .003, -.6), seg=8)     # lane L4: 3 mm up, off the heap's floor (flicker)

    # brass telescope on a tripod, aimed out to sea (+Z)
    m = Model('Telescope', 'Nature', aodist=.4)
    for k in range(3):
        a = k * 2.094 + .3
        m.beam((math.cos(a) * .45, 0, math.sin(a) * .45), (0, 1.15, 0), .025, WD, 'Wood', square=True)
    m.cyl(.06, .12, IRON, 'Metal', (0, 1.18, 0), seg=10)
    m.cyl(.07, 1.1, 'c8a040', 'Metal', (0, 1.35, .1), (78, 0, 0), r2=.05, seg=12)
    m.cyl(.085, .2, 'c8a040', 'Metal', (0, 1.47, .62), (78, 0, 0), seg=12)
    m.cyl(.03, .12, IRON, 'Metal', (0, 1.24, -.45), (78, 0, 0), seg=8)
    # a cairn of stacked stones with a little pennant
    m = Model('Cairn', 'Nature', aodist=.4)
    y = 0
    for k, s in enumerate((.9, .75, .62, .5, .4, .3, .22)):
        hh = s * .45
        m.rock((s, hh, s * .85), mixc(hexc('8a8680'), hexc('b5afa4'), k / 7), (math.sin(k * 2.1) * .05, y + hh * .45, math.cos(k * 1.7) * .05), (0, k * 47, 0), cuts=10, seed=340 + k, sub=2, bevel=.02)
        y += hh * .82
    m.cyl(.015, 1.0, WK, 'Wood', (0, y + .45, 0), seg=5)
    card(m, [(0, y + .9, 0), (.4, y + .82, 0), (0, y + .72, 0)], 'c8402e', 'Cloth')

    # picnic table with bench seats either side
    m = Model('PicnicTable', 'Nature', aodist=.5)
    for k in range(5): m.box((1.8, .05, .15), mixc(hexc(WL), hexc(WD), (k % 2) * .4), 'Wood', (0, .76, -.32 + k * .16), bevel=.012)
    for sz in (-1, 1):
        for k in range(2): m.box((1.8, .05, .14), WL, 'Wood', (0, .45, sz * (.62 + k * .15)), bevel=.012)
    for sx in (-1, 1):
        for sz in (-1, 1): m.beam((sx * .7, 0, sz * .85), (sx * .7, .76, sz * .12), .035, WD, 'Wood', square=True)
        m.box((.08, .06, 1.9), WD, 'Wood', (sx * .7, .4, 0), bevel=.01)
    for sx in (-1, 1): m.box((.07, .045, .78), WD, 'Wood', (sx * .62, .715, 0), bevel=.01)     # lane L4: cleats under the top (3 planks floated)
    weather(m, h=.5, dark=.2, moss='4a6a32', mossh=.25, seed=11)

    # kerb stones: a 3 m run of rounded stones that edges a path (runs along X)
    m = Model('KerbStones', 'Nature', aodist=.3)
    rg = random.Random(51)
    x = -1.5
    k = 0
    while x < 1.4:
        w = rg.uniform(.38, .62)
        m.rock((w, rg.uniform(.22, .34), rg.uniform(.3, .42)), mixc(hexc('8a857c'), hexc('b8b0a2'), rg.random()), (x + w / 2, .06, rg.uniform(-.05, .05)), (0, rg.uniform(-12, 12), 0), cuts=8, seed=360 + k, sub=1, bevel=.02, boxy=.7)
        x += w + rg.uniform(.02, .12)
        k += 1

    # five-bar farm gate between two posts, hung ajar (opening 3 m along X)
    m = Model('FarmGate', 'Nature', aodist=.4)
    for sx in (-1, 1): m.box((.2, 1.5, .2), '7a5a38', 'Wood', (sx * 1.6, .7, 0), bevel=.03, taper=.9)
    g = Matrix.Translation(Vector((-1.45, 0, 0))) @ Matrix.Rotation(math.radians(-35), 4, 'Y')
    for k in range(5): m.box((2.84, .1, .05), 'c9a06a', 'Wood', matrix=g @ Matrix.Translation(Vector((1.45, .3 + k * .22, 0))), bevel=.015)   # lane L4: bar ends inside the stiles (coplanar: 64 flicker tris)
    for x in (.05, 2.85): m.box((.1, 1.1, .06), 'b08454', 'Wood', matrix=g @ Matrix.Translation(Vector((x, .72, 0))), bevel=.015)
    m.beam((g @ Vector((.1, .3, 0))).to_tuple(), (g @ Vector((2.8, 1.18, 0))).to_tuple(), .04, 'b08454', 'Wood', square=True)
    weather(m, h=.6, dark=.2, moss='4a6a32', mossh=.3, seed=13)

    # rowboat, pulled up on the sand or tied at a jetty: hull along Z, seats, oars
    m = Model('Rowboat', 'Nature', aodist=.6)
    hull = lambda c, b: hexc('c8402e') if .34 < c.y < .42 else (hexc('2a6a8a') if c.y < .2 else b)
    m.lathe([(0, 0), (.4, .02), (.62, .18), (.7, .42), (.72, .5)], 'f2ead8', 'Wood', (0, 0, 0), seg=20, scale=(1, 1, 2.6), colorfn=hull)
    m.lathe([(.66, .5), (.6, .48), (.55, .2), (0, .12)], '8a6a44', 'Wood', (0, 0, 0), seg=20, scale=(1, 1, 2.6))
    for z in (-.7, .2, 1.0): m.box((1.2 - abs(z) * .3, .05, .26), WL, 'Wood', (0, .38, z), bevel=.01)
    for sx in (-1, 1): m.beam((sx * .3, .45, -.9), (sx * .45, .3, 1.4), .025, WL, 'Wood')
    m.torus(.08, .015, 'b8a070', 'Cloth', (0, .5, 1.8), (90, 0, 0), seg=10, rs=4)


if __name__ == '__main__':
    reset(); build(); build2(); build3(); build4()
    finish_all(os.path.join(ROOT, 'blender', 'nature.blend'), sys.argv[-1] if sys.argv[-1].endswith('.png') else None)
