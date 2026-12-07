"""Landmarks across the island: Thunder Stones, Volt Pylons, the Beetaloo, the Storm Bridge, turbines, the lighthouse,
the pirate ship, the Professor's lab and the rest.

Run: blender -b -P blender/landmarks.py  (writes game/Assets/Models/Landmarks/*.fbx and landmarks.blend). Every model
stands on y=0 with its front facing +Z unless its docstring says otherwise.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *
from mathutils.bvhtree import BVHTree
import beets
from town import (M4, merge, tmp, painted, corrugated, window, card, blob, insulator, warning, lantern_head, lamp_glass,
                  vplanks, clapboard, slates, octroof, produce_crate, weather, flowerbox, crate, sack, barrel, basket, potplant,
                  poster, _sm, keep_rng,
                  WOOD, WOODL, WOODD, STEEL, STEELD, BEET, TEAL, CREAM, BRASS, DARK, RED, WHITE, STONE, STONEL, HAY, IRON,
                  GOLD, INK, BRICK, TIN, RUST)

FOLDER = 'Landmarks'
VOLT, VOLTL = '8fe6ff', 'd8f6ff'      # electric blue for everything that glows when the power comes back
COPPER, PATINA = 'c8763a', '5fb0a0'


def surface(part):
    """BVH of what a part holds so far, to lay inlays onto an uneven surface."""
    part.bm.verts.ensure_lookup_table()
    return BVHTree.FromBMesh(part.bm)


def onto(bvh, x, y, z0=6.0, d=(0, 0, -1), lift=.012):
    """Project a point along d onto the surface; returns (point, normal) or None."""
    o = Vector((x, y, z0)) if d == (0, 0, -1) else Vector((x, y, -z0))
    h = bvh.ray_cast(o, Vector(d), 20)
    if h[0] is None: return None
    return h[0] + h[1] * lift, h[1]


def inlay(dst, bvh, strokes, r, color, z0=6.0, d=(0, 0, -1)):
    """Glowing strokes ([(x, y), ...] each) projected onto a surface along d."""
    for st in strokes:
        pts = []
        for x, y in st:
            q = onto(bvh, x, y, z0, d)
            if q: pts.append(q[0].to_tuple())
        if len(pts) >= 2: dst.tube(pts, r, color, 'Emit', 5, flat=.45, exact=True, vary=0)


# ---- Thunder Stones -------------------------------------------------------------------------------------------------
def rune_glyphs(r, x, y, s):
    """A made-up rune: a stave with two or three branches."""
    g = [[(x, y - s), (x, y + s)]]
    for k in range(r.randint(1, 3)):
        yy = y + r.uniform(-.7, .7) * s
        side = r.choice((-1, 1))
        kind = r.random()
        if kind < .4: g.append([(x, yy), (x + side * s * .6, yy + s * .45)])
        elif kind < .7: g.append([(x, yy), (x + side * s * .55, yy - s * .35), (x, yy - s * .7)])
        else: g.append([(x - s * .5, yy), (x + s * .5, yy + s * .3)])
    return g


def bolt(x, y0, y1, w, r, n=5):
    pts, y = [(x, y1)], y1
    for k in range(n):
        y -= (y1 - y0) / n
        pts.append((x + (w if k % 2 == 0 else -w * .6) + r.uniform(-.05, .05), y + (y1 - y0) / n * .25 * (1 if k % 2 else -1)))
    return pts


def thunder_stone(i):
    """Carved standing stone with lightning runes. Glow (the runes: emissive inlays, front and back) lights when the stone wakes.
    The Mandrake cradle is at the front: bowl centre (0, 0.98, 0.62)."""
    m = Model(f'ThunderStone{i}', FOLDER, aodist=.9)
    r = random.Random(40 + i)
    H = (5.4, 4.4, 5.0)[i]
    Wd = (1.5, 2.3, 1.6)[i]
    m.rock((Wd, H, 1.05), ('a4a6a8', '9c978c', 'a29a94')[i], (0, H * .45, -.05), (2, 6 * (i - 1), 1.5), cuts=18, seed=200 + i * 3, boxy=.8, bevel=.05, keep=.82)
    if i == 0:      # split crown: a second horn
        m.rock((.8, 1.6, .8), 'a4a6a8', (.45, H * .86, -.05), (0, 20, -14), seed=230, boxy=.7, bevel=.04)
    if i == 1:      # a lintel slab lying across the top
        m.rock((2.9, .55, 1.2), '969088', (.1, H * .9 + .2, -.05), (0, 4, 3), seed=240, boxy=.9, bevel=.04, keep=.9)
    if i == 2:      # copper bands and a lightning rod, someone has helped it along
        for y in (1.6, 3.4):
            m.torus(.86 - y * .04, .05, COPPER, 'Metal', (0, y, -.05), (0, 0, 2), seg=16, rs=5, exact=True, scale=(1, 1, .68))
        m.tube([(0, H * .88, -.05), (0, H + 1.2, -.05)], .045, COPPER, 'Metal', 6, exact=True)
        blob(m, .1, PATINA, 'Metal', (0, H + 1.25, -.05), seg=8)
    for k in range(4):
        a = k / 4 * math.tau + .4
        m.rock((r.uniform(.8, 1.3), r.uniform(.5, 1.0), r.uniform(.7, 1.1)), mixc(hexc(STONE), hexc('7a8070'), r.random() * .5), (math.cos(a) * (Wd * .55 + .2), .25, math.sin(a) * .7 - .05), (0, r.uniform(0, 360), r.uniform(-10, 10)), seed=250 + i * 7 + k, boxy=.7, bevel=.03, mat='Rock')
    # cradle at the front
    m.rock((.75, .9, .6), STONE, (0, .45, .58), seed=270 + i, boxy=.8, bevel=.03)
    m.lathe([(0, 0), (.18, .0), (.32, .06), (.38, .15), (.37, .19), (.31, .18), (.2, .09), (0, .07)], STONEL, 'Rock', (0, .84, .62), seg=14, exact=True)
    bvh = surface(m.parts[0])
    g = m.part('Glow', (0, H * .45, .3))      # the runes; StandingStone.cs dims the part named Glow until the stone wakes
    for side, (z0, d) in enumerate(((6.0, (0, 0, -1)), (-6.0, (0, 0, 1)))):
        strokes = [bolt(0, 1.4, H * .86, .22, r)]
        for k in range(4):
            y = 1.6 + k * (H * .8 - 1.6) / 3.5
            for sx in (-1, 1): strokes += rune_glyphs(r, sx * Wd * .26, y, .2)
        inlay(g, bvh, strokes, .03, VOLT, 6.0, d) if side == 0 else inlay(g, bvh, [[(x, y) for x, y in st] for st in strokes], .03, VOLT, 6.0, d)
    g.torus(.39, .018, VOLTL, 'Emit', (0, 1.02, .62), seg=16, rs=4, exact=True, vary=0)
    return m


# ---- Volt Pylon ---------------------------------------------------------------------------------------------------------
def lattice(p, legs, ys, color, r=.06, brace=.035):
    """Tapering four-legged lattice tower. legs(y) -> half width at height y."""
    def corner(y, sx, sz): w = legs(y); return (sx * w, y, sz * w)
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p.beam(corner(ys[0], sx, sz), corner(ys[-1], sx, sz), r, color, 'Metal', square=True, bevel=.01)
    faces = (((-1, 1), (1, 1)), ((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1)))
    for y0, y1 in zip(ys, ys[1:]):
        for (ax, az), (bx, bz) in faces:
            p.beam(corner(y0, ax, az), corner(y1, bx, bz), brace, color, 'Metal', square=True)
            p.beam(corner(y0, bx, bz), corner(y1, ax, az), brace, color, 'Metal', square=True)
            p.beam(corner(y1, ax, az), corner(y1, bx, bz), brace, color, 'Metal', square=True)


def volt_pylon():
    """11 m lattice pylon on Volt Island. A Mandrake cradle at the front (bowl centre (0, 1.15, 1.55)); Glow is the
    insulator strings and the crown orb, lit when the pylon is fed."""
    m = Model('VoltPylon', FOLDER, aodist=1)
    G = '5a6a6a'
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.8, .6, .8), 'a8a49a', 'Rock', (sx * 1.25, .3, sz * 1.25), bevel=.05)
    lattice(m, lambda y: 1.25 - y * .085, [.6, 2.6, 4.6, 6.6, 8.4, 10.2], G)
    for y, w in ((6.6, 2.6), (8.4, 2.0)):
        m.box((w * 2, .18, .22), G, 'Metal', (0, y, 0), bevel=.02)
        for sx in (-1, 1): m.beam((sx * w, y, 0), (sx * .7, y - .9, 0), .05, G, 'Metal', square=True)
    m.lathe([(.5, 0), (.5, .2), (.2, .5), (.12, 1.2), (0, 1.3)], G, 'Metal', (0, 10.2, 0), seg=8, exact=True)
    # cradle: a copper bowl on a concrete block, cable up into the tower
    m.box((1.0, .9, .9), 'b4b0a6', 'Rock', (0, .45, 1.5), bevel=.05)
    m.lathe([(0, 0), (.2, 0), (.36, .08), (.44, .2), (.43, .25), (.36, .23), (.22, .11), (0, .09)], COPPER, 'Metal', (0, .9, 1.55), seg=14, exact=True)
    m.tube([(0, .6, 1.05), (0, .7, .6), (0, 1.4, .1), (0, 3.0, 0)], .07, '2b2d35', 'Rubber', 8, curve=3, exact=True)
    warning(m, M4((0, 1.6, 1.13)), .55)
    g = m.part('Glow', (0, 7.5, 0))
    for y, w in ((6.6, 2.6), (8.4, 2.0)):
        for sx in (-1, 1):
            for k in range(5):
                yy = y - .2 - k * .15
                g.lathe([(.015, 0), (.15, .02), (.13, .05), (.015, .08)], VOLT, 'Emit', (sx * (w - .1), yy, 0), seg=8, exact=True, vary=0)    # L2: threaded on the rod (2 cm clear of it)
            m.tube([(sx * (w - .1), y - .9, 0), (sx * (w - .1), y, 0)], .02, '3a3d44', 'Metal', 4, exact=True)
            blob(m, .06, '3a3d44', 'Metal', (sx * (w - .1), y - .95, 0), seg=6)
    blob(g, .38, VOLTL, 'Emit', (0, 11.75, 0), seg=12, vary=0)
    g.torus(.55, .03, VOLT, 'Emit', (0, 11.75, 0), (20, 0, 10), seg=20, rs=4, exact=True, vary=0)
    return m


# ---- the Beetaloo ---------------------------------------------------------------------------------------------------
def revolve(p, prof, seg, color, mat='Paint', rfn=None, colorfn=None, a0=0.0, smooth=True):
    """Surface of revolution about Y from [(r, y)] (bottom to top), radius modulated by rfn(angle, y). Open at both
    ends unless the first/last radius is 0."""
    vs, fs, rows = [], [], []
    for r, y in prof:
        if r < 1e-5:
            rows.append([len(vs)]); vs.append((0, y, 0)); continue
        row = []
        for i in range(seg):
            a = a0 + i / seg * math.tau
            rr = r * (rfn(a, y) if rfn else 1)
            row.append(len(vs)); vs.append((math.cos(a) * rr, y, math.sin(a) * rr))
        rows.append(row)
    for A, B in zip(rows, rows[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            q = ([A[0]] if len(A) == 1 else [A[i], A[j]]) + ([B[0]] if len(B) == 1 else [B[j], B[i]])
            if len(q) >= 3: fs.append(tuple(q[::-1]))
    p.poly(vs, fs, color, mat, recalc=True, vary=0, colorfn=colorfn, smooth=smooth)


def loft_leaf(p, mid, tip, out, W, color0, color1, rib, th=.14, n=14, m_=6, bend=3.0, cup=.5, ruff=.35, seed=0, mat='Metal'):
    """A thick, cupped, arching leaf blade from mid to tip. out is the outward horizontal direction it arches over."""
    r = random.Random(seed)
    up = (tip - mid).normalized()
    side = up.cross(out).normalized()
    nrm = side.cross(up).normalized()
    if nrm.dot(out) < 0: nrm = -nrm
    L = (tip - mid).length
    def C(t): return mid + (tip - mid) * t + out * (bend * t * t) - up * (bend * .25 * t * t * t)
    ph = r.uniform(0, 6)
    def width(t): return W * (math.sin(min(1, t * 1.04) ** .65 * math.pi) * .92 + .08 * (1 - t))
    top, bot = [], []
    for i in range(n + 1):
        t = i / n
        c = C(t)
        w = width(t)
        rt, rb = [], []
        for j in range(m_ * 2 + 1):
            u = j / m_ - 1
            e = w * u * (1 + ruff * .25 * math.sin(t * 15 + ph + u * 2) * abs(u) ** 3)
            q = c + side * e - nrm * (cup * w * .18 * u * u) + nrm * (math.sin(t * 15 + ph) * ruff * .5 * abs(u) ** 4)
            tk = th * (1 - u * u * .85)
            rt.append(q + nrm * tk); rb.append(q - nrm * tk)
        top.append(rt); bot.append(rb)
    vs, fs, uv = [], [], []
    def add(q, t, u): vs.append(q.to_tuple()); uv.append((t, u)); return len(vs) - 1
    T = [[add(q, i / n, j / m_ - 1) for j, q in enumerate(row)] for i, row in enumerate(top)]
    B = [[add(q, i / n, j / m_ - 1) for j, q in enumerate(row)] for i, row in enumerate(bot)]
    M2 = m_ * 2
    for i in range(n):
        for j in range(M2):
            fs.append((T[i][j], T[i][j + 1], T[i + 1][j + 1], T[i + 1][j]))
            fs.append((B[i][j], B[i + 1][j], B[i + 1][j + 1], B[i][j + 1]))
        for j in (0, M2):
            fs.append((T[i][j], T[i + 1][j], B[i + 1][j], B[i][j]) if j == 0 else (T[i][j], B[i][j], B[i + 1][j], T[i + 1][j]))
    fs.append(tuple(T[0][::-1]) + tuple(B[0])) if False else None
    for j in range(M2): fs.append((T[0][j], B[0][j], B[0][j + 1], T[0][j + 1]))
    c0, c1, cr = hexc(color0), hexc(color1), hexc(rib)
    lut = {v: k for k, v in enumerate(vs)}
    def cf(c, b):
        k = lut.get(tuple(c), None)
        t, u = uv[k] if k is not None else (.5, .5)
        g = mixc(c0, c1, _sm(t * 1.1))
        if abs(u) < .07: return mixc(g, cr, .85)
        f = (t * 5.5 - abs(u) * 1.3) % 1.0
        if abs(u) < .85 and f < .09: g = mixc(g, cr, .45)
        return mixc(g, (1, 1, 1), .12 * _sm(abs(u) * 1.2 - .1) * _sm(t))
    p.poly(vs, fs, color0, mat, recalc=True, vary=0, colorfn=cf, smooth=True)
    return C


LOO_AT, LOO_YAW = (372, 10), -90    # where world.py stands the Beetaloo (BEETALOO, yaw -90), to seat its feet on the island


def loo_ground():
    """The island's ground round the Beetaloo, in its own space and relative to its origin: f(x, z) -> y. Read from the
    heights world.py last wrote (world.bytes); the Beetaloo stands on a rise that falls about 3 m between r 11 and r 18, and
    the cables, junction boxes and buttress feet must follow it down. Flat (0) if there is no world yet."""
    import numpy as np, struct
    try:
        with open(os.path.join(ROOT, 'game', 'Assets', 'Resources', 'World', 'world.bytes'), 'rb') as f: d = f.read()
    except OSError:
        return lambda x, z: 0.0
    _, _, X0, Z0, W, H = struct.unpack('<4siiiii', d[:24])
    hm = np.frombuffer(d[24:24 + W * H * 4], '<f4').reshape(H, W)
    def at(x, z):
        u, v = x - X0, z - Z0
        i, j = int(u), int(v)
        fu, fv = u - i, v - j
        return float((hm[j, i] * (1 - fu) + hm[j, i + 1] * fu) * (1 - fv) + (hm[j + 1, i] * (1 - fu) + hm[j + 1, i + 1] * fu) * fv)
    y0, a = at(*LOO_AT), math.radians(LOO_YAW)
    # model -> world for a model turned yaw about Y (Unity): world dx = x cos + z sin, dz = -x sin + z cos
    return lambda x, z: at(LOO_AT[0] + x * math.cos(a) + z * math.sin(a), LOO_AT[1] - x * math.sin(a) + z * math.cos(a)) - y0


def beetaloo():
    """The beet-shaped power station, 41 m tall, a giant beet half sunk in a concrete collar (r 10.5, 4.2 m tall).
    The door is at the front, (0, 0, 10.6), 4 m wide, 5.2 m tall; the lever goes at about (3.5, 0, 12.5).
    Lights holds every window, the glowing bands, the leaf-tip lamps, the flood lamps and the sign: emissive, so keep it
    dark (property block _Emit 0, _Tint grey) until the ending."""
    m = Model('Beetaloo', FOLDER, aodist=6, ao=.55)
    Lt = m.part('Lights', (0, 18, 0))
    K, YC = 100, 21.5
    prof = [(rr * K, YC + (y - .01) * K) for rr, y in beets.BULB if YC + (y - .01) * K > -1.5]
    prof = [(beets.BULB[0][0], YC + (beets.BULB[0][1] - .01) * K)] + prof[1:]
    prof = prof[::-1]
    q_, _ = spline([(r, y, 0) for r, y in prof], [0] * len(prof), 3)
    sprof = [(max(0, v.x), v.y) for v in q_]
    def R(y):
        for (r0, y0), (r1, y1) in zip(sprof, sprof[1:]):
            if y0 <= y <= y1: return r0 + (r1 - r0) * (y - y0) / max(1e-6, y1 - y0)
        return sprof[-1][0] if y > sprof[-1][1] else sprof[0][0]
    def slope(y):
        return (R(y + .3) - R(y - .3)) / .6
    LOBES = 12
    def lobe(a, y): return 1 + .022 * math.cos(a * LOBES) * _sm((y - 3) / 6) * _sm((31 - y) / 4)
    def skin(c, b):
        y = c.y
        a = math.atan2(c.z, c.x)
        t = _sm((y - 2) / 24)
        k = mixc(hexc('5e0e33'), hexc('c23a6b'), t)
        k = mixc(k, hexc('8f1a4b'), .3 + .22 * math.sin(y * 1.25 + math.sin(a * 3) * .6))
        k = mixc(k, hexc('3a0a20'), .35 * _sm(-math.cos(a * LOBES) * 1.5 - .2) * _sm((y - 3) / 6))     # shadowed flutes
        pa, py_ = int((a / math.tau + 1) * 24), int(y / 2.6)
        if (pa + py_) % 2: k = mixc(k, (0, 0, 0), .06)                                                   # riveted plates
        fa, fy = (a / math.tau * 24) % 1, (y / 2.6) % 1
        if fa < .04 or fy < .05: k = mixc(k, hexc('2a0614'), .35)
        k = mixc(k, hexc('7a5a3a'), .85 * _sm((y - 28.4) / 1.2))                                          # soil-brown crown
        k = mixc(k, hexc('3a3030'), .35 * max(0, noise.noise(Vector((a * 3, y * .3, 1)))) * (1 - t))  # grime low down
        return k
    revolve(m, sprof, 48, BEET, 'Glaze', rfn=lobe, colorfn=skin)
    # riveted bands and glowing stripes
    for y in (7.5, 13.0, 27.0):
        m.torus(R(y) * lobe(0, y) + .2, .3, '4a4e58', 'Metal', (0, y, 0), seg=48, rs=6, exact=True)
        for k in range(16):
            a = k / 16 * math.tau
            rr = R(y) * lobe(0, y) + .4    # L2: on the band's upper face (most sat buried inside it, R(y) + .5 or less)
            blob(m, .1, '8a909a', 'Metal', (math.cos(a) * rr, y + .12, math.sin(a) * rr), seg=5)
    for y in (10.2, 24.0): Lt.torus(R(y) * 1.02 + .05, .15, 'ffd34a', 'Emit', (0, y, 0), seg=48, rs=5, exact=True, vary=0)
    # portholes in three rows, each square to the skin: brass ring, four bolts, glowing glass
    for y, n in ((11.6, 14), (16.6, 18), (21.6, 18)):
        for k in range(n):
            a = (k + .5 * (y > 14)) / n * math.tau
            if y < 12 and abs(math.degrees(a) - 90) < 22: continue
            dx, dz = math.cos(a), math.sin(a)
            s = math.atan(-slope(y))
            nrm = Vector((dx * math.cos(s), math.sin(s), dz * math.cos(s)))
            c = Vector((dx, 0, dz)) * R(y) * lobe(a, y) + Vector((0, y, 0))
            q = Vector((0, 1, 0)).rotation_difference(nrm).to_matrix().to_4x4()
            P = Matrix.Translation(c) @ q
            t = tmp(); t.torus(.7, .17, BRASS, 'Metal', (0, 0, 0), (0, 0, 0), seg=10, rs=5, exact=True); merge(m.parts[0], t, P @ M4((0, .14, 0)))
            t = tmp(); t.lathe([(0, .16), (.6, .1), (.62, -.25)], 'ffe07a', 'Emit', seg=10, exact=True, vary=0); merge(Lt, t, P)
    # walkway ring at the waist: grating deck, toe board, posts, two rails, struts back to the skin
    WY = 19.2
    RW = R(WY) * 1.02
    m.lathe([(RW - .2, -.25), (RW + 1.9, -.25), (RW + 1.9, .04), (RW - .2, .04)], '5a606a', 'Metal', (0, WY, 0), seg=64, exact=True, smooth=False,
            colorfn=lambda c, b: mixc(b, hexc('3a3e46'), .5 if int((math.atan2(c.z, c.x) / math.tau + 1) * 256) % 2 else 0))
    m.lathe([(RW + 1.85, 0), (RW + 1.95, 0), (RW + 1.95, .22), (RW + 1.85, .22)], 'f2c230', 'Paint', (0, WY, 0), seg=64, exact=True, smooth=False)
    m.torus(RW + 1.88, .06, BRASS, 'Metal', (0, WY + 1.15, 0), seg=64, rs=6, exact=True)
    m.torus(RW + 1.88, .035, '6a707a', 'Metal', (0, WY + .6, 0), seg=64, rs=4, exact=True)
    for k in range(32):
        a = k / 32 * math.tau
        rr = RW + 1.88
        m.beam((math.cos(a) * rr, WY, math.sin(a) * rr), (math.cos(a) * rr, WY + 1.15, math.sin(a) * rr), .04, '6a707a', 'Metal', seg=5)
        if k % 3 == 0:
            m.beam((math.cos(a) * (RW + 1.6), WY - .25, math.sin(a) * (RW + 1.6)), (math.cos(a) * (R(WY - 3.5) + .1), WY - 3.5, math.sin(a) * (R(WY - 3.5) + .1)), .12, '4a4e58', 'Metal', square=True, bevel=.02)
    # two ladders: collar to walkway, walkway to the crown
    CR, CH = 10.5, 4.2
    for a_deg in (60, 240):
        a = math.radians(a_deg)
        dx, dz = math.cos(a), math.sin(a)
        side = Vector((-dz, 0, dx))
        for y0, y1, r0, r1 in ((CH + .3, WY, CR + .2, RW + 1.2), (WY + .04, 27.0, RW + .4, R(27.0) + .9)):
            A_, B_ = Vector((dx * r0, y0, dz * r0)), Vector((dx * r1, y1, dz * r1))
            for s_ in (-1, 1): m.beam((A_ + side * .32 * s_).to_tuple(), (B_ + side * .32 * s_).to_tuple(), .05, '7c8490', 'Metal', square=True, bevel=.01)
            nr = int((B_ - A_).length / .4)
            for j in range(1, nr):
                q = A_.lerp(B_, j / nr)
                m.beam((q - side * .3).to_tuple(), (q + side * .3).to_tuple(), .025, '9aa2ac', 'Metal', seg=5)
            for j in range(1, 5):
                q = A_.lerp(B_, j / 5)
                yy = q.y
                m.beam(q.to_tuple(), (dx * (R(yy) + .1), yy, dz * (R(yy) + .1)), .04, '4a4e58', 'Metal', square=True)
    # big conduit pipes climbing from the collar to the walkway, clamped to the skin
    for a_deg, rad, col in ((20, .38, '3f5a6a'), (28, .26, 'c8763a'), (152, .38, '3f5a6a'), (200, .3, '6a707a'), (330, .34, 'c8763a')):
        a = math.radians(a_deg)
        dx, dz = math.cos(a), math.sin(a)
        pts = []
        for j in range(15):
            y = CH + .2 + (WY - .6 - CH) * j / 14
            off = .55 + rad + (1.2 if j == 0 else 0)
            pts.append((dx * (R(y) + off), y, dz * (R(y) + off)))
        pts.insert(0, (dx * (CR + .1), CH - .4, dz * (CR + .1)))
        m.tube(pts, rad, col, 'Metal', 10, curve=1, exact=True)
        for j in range(2, 14, 3):
            x_, y_, z_ = pts[j + 1]
            m.torus(rad + .04, .05, '2b2d35', 'Metal', (x_, y_, z_), (0, 0, 0), seg=12, rs=4, exact=True)
            m.beam((x_, y_, z_), (dx * (R(y_) - .1), y_, dz * (R(y_) - .1)), .06, '2b2d35', 'Metal', square=True)
    # two striped exhaust stacks on the shoulders
    for a_deg in (125, 305):
        a = math.radians(a_deg)
        dx, dz = math.cos(a), math.sin(a)
        y0 = 26.0
        b = Vector((dx * (R(y0) - .4), y0, dz * (R(y0) - .4)))
        sp = [(1.25, -.6), (1.15, 0)] + [(1.15 - .15 * j / 10, j * .75 + d) for j in range(1, 11) for d in (-.04, .04)] + [(1.08, 7.7), (1.08, 8.2), (.95, 8.25), (.85, 8.0)]
        m.lathe(sp, 'e8e2d6', 'Paint', b.to_tuple(), seg=16, exact=True,
                colorfn=lambda c, b_: mixc(hexc('c8342c') if int(c.y / 1.5 + .5) % 2 else b_, hexc('2a2424'), _sm((c.y - 6.2) / 2) * .75))
        m.torus(1.1, .08, '4a4e58', 'Metal', (b.x, b.y + 3.0, b.z), seg=20, rs=5, exact=True)
        m.lathe([(0, 0), (.85, 0), (.8, -.6)], '1a1a1e', 'Metal', (b.x, b.y + 8.0, b.z), seg=16, exact=True)
        blob(Lt, .2, 'ff4a3a', 'Emit', (b.x, b.y + 8.17, b.z), seg=8, vary=0)     # L2: on its cap (floated 15 cm over it)
    # crown: cap, magenta stem pipes clamped with steel collars into seven arching steel leaves with lamps on their tips
    TOP = sprof[-1][1]
    m.lathe([(4.2, 0), (4.2, .6), (3.6, 1.0), (1.4, 1.5), (0, 1.6)], '4a4e58', 'Metal', (0, TOP - .7, 0), seg=32, exact=True)
    m.torus(4.2, .18, '6a707a', 'Metal', (0, TOP - .1, 0), seg=32, rs=6, exact=True)
    for k in range(16):
        a = k / 16 * math.tau
        blob(m, .1, '8a909a', 'Metal', (math.cos(a) * 4.0, TOP + .05, math.sin(a) * 4.0), seg=5)
    r = random.Random(9)
    for k in range(7):
        a = k / 7 * math.tau + .3
        dx, dz = math.cos(a), math.sin(a)
        out = Vector((dx, 0, dz))
        base = Vector((dx * 1.7, TOP + .7, dz * 1.7))
        mid = Vector((dx * 3.4, TOP + 5.2, dz * 3.4))
        tall = k % 2 == 0
        tip = Vector((dx * (7.5 if tall else 6.0), TOP + (16.5 if tall else 13.0), dz * (7.5 if tall else 6.0)))
        m.tube([base.to_tuple(), (base.lerp(mid, .5) + Vector((0, .4, 0))).to_tuple(), mid.to_tuple()], [.62, .55, .48], 'c21f5c', 'Glaze', 14, curve=3, exact=True,
               colorfn=lambda c, b: mixc(b, hexc('e04a80'), .25 * _sm(c.y - TOP - 2)))
        for f in (.25, .7):
            q = base.lerp(mid, f) + Vector((0, .3 * math.sin(f * math.pi), 0))
            m.torus(.62, .1, '8a909a', 'Metal', q.to_tuple(), (0, 0, 0), seg=14, rs=5, exact=True, scale=(1, 1, 1))
        C = loft_leaf(m.parts[0], mid, tip, out, 3.1 if tall else 2.6, '1f5f1c', '7cc83c', 'c21f5c', th=.16, bend=(3.4 if tall else 2.6), seed=k)
        m.tube([C(t).to_tuple() for t in [-.03 + j / 10 for j in range(11)]], [.3 - .11 * j / 10 for j in range(11)], 'c21f5c', 'Glaze', 8, exact=True)   # L2: starts inside the stem (its end cap lay on the blade's) and stays proud of the blade (it slid through its face mid-leaf)
        tp = C(1.0)
        m.lathe([(.28, 0), (.32, .2), (.2, .3)], '4a4e58', 'Metal', tp.to_tuple(), seg=10, exact=True)
        blob(Lt, .5, 'fff0a0', 'Emit', (tp + Vector((0, .6, 0))).to_tuple(), seg=12, vary=0)
    # central coil and lightning rod, ringed with little insulator stacks
    for k in range(8): m.torus(.95, .19, COPPER, 'Metal', (0, TOP + 1.3 + k * .5, 0), seg=16, rs=5, exact=True)
    m.cyl(.77, 4.8, '3a3d44', 'Metal', (0, TOP + 3.0, 0), seg=16)     # L2: the coil's windings sit on it (were 4 cm clear)
    m.torus(2.0, .7, 'b8bec8', 'Metal', (0, TOP + 5.7, 0), seg=32, rs=12, exact=True)
    with keep_rng(m):      # L2: a top plate carries the toroid (it hung 0.6 m clear of the coil and the rod)
        m.lathe([(.68, 0), (.76, .05), (1.45, .22), (1.45, .38), (.76, .5), (.17, .56)], '6a707a', 'Metal', (0, TOP + 5.35, 0), seg=32, exact=True)
    m.tube([(0, TOP + 5.7, 0), (0, TOP + 14.5, 0)], [.2, .05], COPPER, 'Metal', 8, exact=True)
    for k in range(3): m.torus(.22 - k * .04, .05, PATINA, 'Metal', (0, TOP + 7.5 + k * 1.6, 0), seg=10, rs=4, exact=True)
    blob(Lt, .38, VOLTL, 'Emit', (0, TOP + 14.6, 0), seg=12, vary=0)
    for k in range(8):
        a = k / 8 * math.tau + .2
        insulator(m, (math.cos(a) * 3.2, TOP + .6, math.sin(a) * 3.2), 4, .16, 'efe8dc')
    # concrete collar with buttresses, panel joints, a lamp on each buttress, the door, the sign
    def conc(c, b):
        a = math.atan2(c.z, c.x)
        k = b
        if (a / math.tau * 32) % 1 < .03 or (c.y % 1.4) < .05: k = mixc(k, hexc('6a665e'), .45)
        k = mixc(k, hexc('7a766a'), .3 * _sm(noise.noise(Vector((a * 4, c.y * .6, 2))) * 2))
        return mixc(k, hexc('d8d0be'), .5) if c.y > CH - .55 else k
    m.lathe([(CR + .6, -.8), (CR + .6, .4), (CR, .6), (CR, CH - .5), (CR + .3, CH - .3), (CR + .3, CH), (R(CH) - .2, CH + .4)], 'b4b0a6', 'Rock', seg=48, exact=True, smooth=False, colorfn=conc)
    for k in range(12):
        a = (k + .5) / 12 * math.tau
        if abs(math.degrees(a) - 90) < 20: continue
        dx, dz = math.cos(a), math.sin(a)
        m.prism([(0, 0), (1.6, 0), (.3, CH + 1.2), (0, CH + 1.2)], .9, 'a8a49a', 'Rock', (dx * CR, 0, dz * CR), (0, -math.degrees(a), 0), bevel=.06)
        m.prism([(0, -.85), (1.5, -.85), (1.5, -.04), (0, -.04)], .9, 'a8a49a', 'Rock', (dx * CR, 0, dz * CR), (0, -math.degrees(a), 0), bevel=.04)  # a foot: the rise falls away
        q = Vector((dx * (CR + .45), CH + 1.0, dz * (CR + .45)))
        m.box((.5, .35, .5), '3a3d44', 'Metal', q.to_tuple(), (0, -math.degrees(a), 0), bevel=.05)
        Lt.lathe([(0, 0), (.24, .02), (.26, .12)], 'fff4c0', 'Emit', (q + Vector((0, .165, 0)) - Vector((dx, 0, dz)) * .05).to_tuple(), (0, 0, 0), seg=10, exact=True, vary=0)   # L2: on the box
    D = M4((0, 0, CR))
    m.box((6.2, 7.4, 1.6), 'c4beb0', 'Rock', matrix=D @ M4((0, 2.9, .2)), bevel=.08)
    m.prism([(-3.4, 0), (3.4, 0), (0, 1.8)], 1.8, 'b4b0a6', 'Rock', matrix=D @ M4((0, 6.6, .2)), bevel=.06)
    m.box((4.0, 5.2, .2), '2b2d35', 'Metal', matrix=D @ M4((0, 2.6, 1.0)), bevel=0)
    for s_ in (-1, 1):
        m.box((1.95, 5.1, .14), '5a616d', 'Metal', matrix=D @ M4((s_ * 1.0, 2.6, 1.1)), bevel=.03)
        for y in (.8, 2.6, 4.4): m.box((1.7, .12, .06), '7c8490', 'Metal', matrix=D @ M4((s_ * 1.0, y, 1.2)), bevel=.01)
        for y in (.5, 1.25, 1.95, 3.3, 4.0, 4.7):
            for xx in (.2, 1.8): blob(m, .05, '9aa2ac', 'Metal', (D @ Vector((s_ * xx, y, 1.18))).to_tuple(), seg=5)
        m.box((.5, 5.4, .3), 'f2c230', 'Paint', matrix=D @ M4((s_ * 2.35, 2.7, 1.05)), bevel=.03, colorfn=lambda c, b: hexc('2b2d35') if int((c.y + c.x * .7 + 9) / .45) % 2 else b)
    m.box((.1, 5.0, .1), '2b2d35', 'Metal', matrix=D @ M4((0, 2.6, 1.19)), bevel=0)
    for k in range(9):
        a = (k - 4) / 4 * .9
        Lt.box((.35, .35, .12), 'ffe07a', 'Emit', matrix=D @ M4((math.sin(a) * 2.3, 5.55 + math.cos(a) * .6 - .6, 1.05)), bevel=0, vary=0)   # L2: back on the porch
    # lane P4: the sign board 35 cm further out. The bulb swells out over it, and its curve came through the top middle of
    # the board in front of the letters: the T lost half its bar and the A its peak ("BEE1ALOO" from every front view).
    SO = .35
    m.box((10.4, 1.9, .3), '2b2d35', 'Metal', matrix=D @ M4((0, 8.1, .95 + SO)), bevel=.05)
    m.box((10.6, .12, .4), 'f2c230', 'Paint', matrix=D @ M4((0, 7.12, .95 + SO)), bevel=.02)
    m.box((10.6, .12, .4), 'f2c230', 'Paint', matrix=D @ M4((0, 9.08, .95 + SO)), bevel=.02)
    for sx in (-1, 1): m.beam((D @ Vector((sx * 4.6, 7.1, .9 + SO))).to_tuple(), (sx * 4.0, R(CH + 2.0) * .0 + 6.0, D.translation.z - 1.0), .08, '4a4e58', 'Metal', square=True)
    painted(Lt, 'BEETALOO', 1.45, 'ffd34a', D @ M4((0, 8.05, 1.1015 + SO)), jitter=0, seed=1)     # L2: on the board (were 2 cm off it)
    # door canopy
    m.box((5.0, .2, 1.8), '4a4e58', 'Metal', matrix=D @ M4((0, 5.6, 1.9), (8, 0, 0)), bevel=.04)
    for sx in (-1, 1): m.beam((D @ Vector((sx * 2.3, 5.55, 2.7))).to_tuple(), (D @ Vector((sx * 2.3, 6.4, 1.2))).to_tuple(), .04, '2b2d35', 'Metal', seg=5)
    for sx in (-.9, .9): Lt.lathe([(0, 0), (.2, -.02), (.24, -.12)], 'fff4c0', 'Emit', (D @ Vector((sx, 5.51, 2.0))).to_tuple(), seg=10, exact=True, vary=0)   # L2: up into the canopy
    # big cables out of the collar into junction boxes at its foot, and on from each box along the ground into the soil.
    # Seated on the island's real heights (the rise falls ~3 m by r 18): the old ones ran out level to r 19 and hung
    # 1.5-3 m over the slope. They stay inside the band the old cables took near the collar (r < 14.7), so the nav cells
    # round the Beetaloo, and the beets and props placed round them, are the same as before.
    gy = loo_ground()
    # per cable: its angle, where it goes into the ground against where the old one cleared a walker's head, and the box's
    # radius; nudged so each one's nav cells are exactly the old cable's (blender/world.py beetaloo_body)
    tune = {25: (-1.4, 1.7, .4), 150: (-1.4, 1.7, .4), 210: (-1.4, 1.7, .4), 330: (-1.4, 1.7, .4), 115: (-1.4, 1.7, .4)}
    for kv in filter(None, os.environ.get('LOO_TUNE', '').split(',')):
        a_, e_, b_, t_ = map(float, kv.split(':')); tune[int(a_)] = (e_, b_, t_)
    for k, (a, (end, rb, th)) in enumerate(tune.items()):
        a = math.radians(a)
        dx, dz = math.cos(a), math.sin(a)
        g = lambda r: gy(dx * r, dz * r)
        side = Vector((-dz, 0, dx))
        c = Vector((dx * (CR + rb), 0, dz * (CR + rb)))                                                    # box centre, r ~12.2
        gb = min(gy(*(c + Vector((dx, 0, dz)) * u + side * v).xz) for u in (-.7, .7) for v in (-.5, .5)) - .12   # lowest corner, a little sunk
        m.tube([(dx * (CR + .1), 2.4, dz * (CR + .1)), (dx * (CR + .7), 2.25, dz * (CR + .7)), (dx * (CR + 1.4), gb + 1.9, dz * (CR + 1.4)),
                (dx * (CR + 1.5), gb + 1.55, dz * (CR + 1.5))], .32, '2b2d35', 'Rubber', 10, curve=3, exact=True)
        # along the ground to where the old cable cleared a walker's head (1.8 m over the falling ground), then into it
        r1 = next((r / 10 for r in range(int((CR + 2.6) * 10), int((CR + 8) * 10)) if .08 - g(r / 10) > 1.8), CR + 4) + end
        m.tube([(dx * (CR + 2.3), gb + .45, dz * (CR + 2.3)), (dx * (CR + 2.8), g(CR + 2.8) + th - .04, dz * (CR + 2.8))] +
               [(dx * r, g(r) + th - .04, dz * r) for r in (CR + 2.8 + (r1 - CR - 2.8) * f for f in (.5, 1)) if r > CR + 3.1] +
               [(dx * (r1 + .5), g(r1 + .5) - .8, dz * (r1 + .5))], th, '2b2d35', 'Rubber', 10, curve=3, exact=True)
        m.box((1.4, 1.6, 1.0), '7f8c84', 'Metal', (c.x, gb + .8, c.z), (0, -math.degrees(a), 0), bevel=.06)
        m.box((1.5, .12, 1.1), '6a766f', 'Metal', (c.x, gb + 1.62, c.z), (0, -math.degrees(a), 0), bevel=.03)
        warning(m, M4((c.x, gb + .8, c.z), (0, 90 - math.degrees(a), 0)) @ M4((0, -.1, .52)), .5)
    # a striped marker post where a cable goes under, standing just where the old cable's nav cell was (see `tune`)
    for x_, z_ in ((11.95, 6.5),):
        g0 = gy(x_, z_)
        m.cyl(.12, 1.15, 'f2c230', 'Paint', (x_, g0 - .25 + .575, z_), seg=10,
              colorfn=lambda c, b, g0=g0: hexc('2b2d35') if int((c.y - g0) / .22) % 2 else b)
    weather(m, h=3.0, dark=.22, dirt=.14, freq=.25, moss='5a6a3a', mossh=1.6, rust='7a4a2a', rusth=2.0, streaks=.08, seed=7, parts=[m.parts[0]])
    return m


def big_lever():
    """The switch at the Beetaloo's door, 4.6 m tall. Handle pivots about X at (0, 1.6, 0): it stands tilted back
    (-35 deg, off); rotate it forward to about +35 to throw it."""
    m = Model('BigLever', FOLDER, aodist=.8)
    m.box((2.6, .4, 2.0), 'b4b0a6', 'Rock', (0, .2, 0), bevel=.05)
    m.box((1.6, 1.3, 1.2), '4a4e58', 'Metal', (0, 1.0, 0), bevel=.08)
    m.box((1.7, .14, 1.3), 'f2c230', 'Paint', (0, .45, 0), bevel=.02, colorfn=lambda c, b: hexc('2b2d35') if int((c.x + c.z + 5) / .3) % 2 else b)
    for sx in (-1, 1):
        m.box((.18, .9, .9), '6a707a', 'Metal', (sx * .55, 1.75, 0), bevel=.04)
        m.cyl(.3, .16, BRASS, 'Metal', (sx * .55, 1.6, 0), (0, 0, 90), seg=14)
        for k in range(2): blob(m, .08, ('e0403a', '58e06a')[k], 'Emit', (sx * .4, .9 + k * .25, .61), seg=6)
    m.lathe([(.26, 0), (.26, .06), (.22, .08), (0, .08)], 'f6efe0', 'Paint', (0, 1.0, .6), (90, 0, 0), seg=14, exact=True)
    m.box((.03, .2, .02), INK, 'Paint', (0, 1.05, .69), (0, 0, 40), bevel=0)
    m.torus(.27, .025, BRASS, 'Metal', (0, 1.0, .65), (90, 0, 0), seg=14, rs=4, exact=True)
    h = m.part('Handle', (0, 1.6, 0))
    Hm = M4((0, 1.6, 0), (-35, 0, 0))
    h.cyl(.16, .9, '7c8490', 'Metal', matrix=Hm @ M4((0, 0, 0), (0, 0, 90)), seg=12)
    h.tube([(Hm @ Vector((0, 0, 0))).to_tuple(), (Hm @ Vector((0, 2.6, 0))).to_tuple()], [.14, .1], 'b8bec8', 'Metal', 10, exact=True)
    h.lathe([(0, -.4), (.2, -.36), (.28, -.2), (.3, 0), (.28, .2), (.2, .36), (0, .4)], 'e0303a', 'Glaze', (Hm @ Vector((0, 2.9, 0))).to_tuple(), (-35, 0, 0), seg=16, exact=True)
    h.torus(.15, .04, BRASS, 'Metal', (Hm @ Vector((0, 2.55, 0))).to_tuple(), (-35, 0, 0), seg=12, rs=4, exact=True)
    return m


# ---- Storm Bridge ---------------------------------------------------------------------------------------------------
def storm_bridge(i, n=6, L=34.0):
    """One of six segments of the Storm Bridge, each L/n (5.67 m) long along X, centred on its own origin with the deck
    top at y 0. Segment i belongs at world x = 272 + (i + 0.5) * 34 / 6, z 10. The pier goes down to y -12. Glow is the
    channel along both kerbs and the conductor tips, for the lightning that crawls along the rails."""
    m = Model(f'StormBridge{i}', FOLDER, aodist=1)
    S = L / n
    Wd = 5.0
    r = random.Random(70 + i)
    m.box((S, .5, Wd), '3a4048', 'Metal', (0, -.25, 0), bevel=.03)
    for k in range(4):
        m.box((S / 4 - .04, .06, Wd - 1.0), mixc(hexc('5a616d'), hexc('4a5058'), r.random()), 'Metal', (-S / 2 + (k + .5) * S / 4, .02, 0), bevel=.01)
    for k in range(3):
        m.box((S, .015, .1), 'f2c230', 'Paint', (0, .055, 0) if k == 1 else (0, -.5, 0), bevel=0) if k == 1 else None
    for sz in (-1, 1):
        m.box((S, .3, .5), '2f4a44', 'Metal', (0, .1, sz * (Wd / 2 - .25)), bevel=.03)
        m.box((S, 1.2, .25), '2f4a44', 'Metal', (0, -.9, sz * (Wd / 2 - .1)), bevel=.03)
        for k in range(int(S / .5)): blob(m, .04, '5a7a74', 'Metal', (-S / 2 + .25 + k * .5, -.55, sz * (Wd / 2 + .03)), seg=5)
        for k in range(4):
            x = -S / 2 + (k + .5) * S / 4
            m.lathe([(.08, 0), (.07, .9), (.1, 1.0), (.05, 1.08)], PATINA, 'Metal', (x, .25, sz * (Wd / 2 - .25)), seg=6, exact=True)
        m.tube([(-S / 2, 1.32, sz * (Wd / 2 - .25)), (S / 2, 1.32, sz * (Wd / 2 - .25))], .07, COPPER, 'Metal', 8, exact=True)
        m.tube([(-S / 2, .75, sz * (Wd / 2 - .25)), (S / 2, .75, sz * (Wd / 2 - .25))], .035, PATINA, 'Metal', 6, exact=True)
        x = 0
        m.lathe([(.22, 0), (.22, .3), (.14, .4), (.1, 2.2), (.05, 3.4), (0, 3.5)], COPPER, 'Metal', (x, .25, sz * (Wd / 2 - .25)), seg=8, exact=True)
        for y in (1.2, 1.9): m.torus(.16, .04, PATINA, 'Metal', (x, .25 + y, sz * (Wd / 2 - .25)), seg=8, rs=4, exact=True)
    # stone pier below, weed and barnacles near the bottom
    m.box((2.4, .8, Wd - .6), '7a7e84', 'Rock', (0, -.9, 0), bevel=.06)
    pp = [(1.5, -12), (1.5, -9.5), (1.25, -9.0)] + [(1.25 - .1 * (j / 7), -9.0 + j * 1.1 + d) for j in range(1, 7) for d in (-.05, .05)] + [(1.15, -1.3), (1.5, -.9), (0, -.9)]
    def pier(c, b):
        k = mixc(b, hexc('3a5a3a'), _sm((-c.y - 5) / 4))
        if abs(((c.y + 9.0) / 1.1 + .5) % 1 - .5) < .06: k = mixc(k, hexc('4a4e52'), .55)
        return mixc(k, (1, 1, 1), .08 * math.sin(math.atan2(c.z, c.x) * 4 + c.y * .7))
    m.lathe(pp, '8a8e94', 'Rock', (0, 0, 0), seg=8, smooth=False, scale=(1, 1, 1.5), colorfn=pier)
    for sz in (-1, 1):
        for k in (-1, 1):
            m.beam((k * S / 2 * .9, -1.45, sz * (Wd / 2 + .02)), (0, -.35, sz * (Wd / 2 + .02)), .06, '3a5a54', 'Metal', square=True, bevel=.01)
    for k in range(10):
        a = r.uniform(0, math.tau)
        blob(m, r.uniform(.08, .16), 'c8c0b0', 'Rock', (math.cos(a) * 1.2, r.uniform(-9, -4), math.sin(a) * 1.75), seg=5)
    g = m.part('Glow', (0, .1, 0))
    for sz in (-1, 1):
        g.box((S, .04, .08), VOLT, 'Emit', (0, .2, sz * (Wd / 2 - .535)), bevel=0, vary=0)     # L2: set into the kerb's face, under its rounded edge (hung 2 cm off it)
        blob(g, .16, VOLTL, 'Emit', (0, 3.8, sz * (Wd / 2 - .25)), seg=8, vary=0)
    return m


# ---- wind --------------------------------------------------------------------------------------------------------------
def wind_turbine():
    """22 m turbine. Rotor (hub and three blades) turns about its local Z axis; pivot at the hub, (0, 21.2, 1.55)."""
    m = Model('WindTurbine', FOLDER, aodist=2)
    m.lathe([(1.6, 0), (1.6, .5), (1.2, .7), (0, .7)], 'b4b0a6', 'Rock', seg=12, exact=True)
    m.lathe([(1.0, .7), (.85, 8), (.6, 20.6)], 'f4f2ec', 'Paint', seg=16, exact=True)
    m.lathe([(1.02, 1.2), (1.01, 1.9)], '22a79b', 'Paint', seg=16, exact=True)
    m.box((.7, 2.1, .1), '5a616d', 'Metal', (0, 1.65, .72), (-3, 0, 0), bevel=.03)
    m.lathe([(0, -1.2), (.4, -1.15), (.62, -.7), (.66, .6), (.55, 1.25), (0, 1.35)], 'f4f2ec', 'Paint', (0, 21.2, .1), (90, 0, 0), seg=14, exact=True)
    bq = Part('bq'); beets.bulb(bq, 10, exact=True, mat='Paint'); beets.greens(bq, 3, 0, .3, .14, 4, (0, .09, 0), 2, 'Paint', .8, across=1)
    for s_ in (-1, 1): merge(m.parts[0], tmp() if False else bq if s_ > 0 else tmp(), M4((s_ * .67, 21.25, .2), (0, 90 * s_, 0)) @ Matrix.Diagonal((1.4, 1.4, .4, 1)))
    ro = m.part('Rotor', (0, 21.2, 1.55))
    ro.lathe([(0, 0), (.45, .05), (.5, .3), (.35, .75), (0, 1.0)], 'f4f2ec', 'Paint', (0, 21.2, 1.4), (90, 0, 0), seg=14, exact=True)
    for k in range(3):
        a = k / 3 * math.tau + math.pi / 2
        dx, dy = math.cos(a), math.sin(a)
        outline = [(.4, -.22), (2.5, -.62), (6.0, -.5), (9.6, -.2), (10.0, 0), (9.6, .16), (6.0, .3), (2.5, .42), (.4, .22)]
        ro.prism(outline, .22, 'f4f2ec', 'Paint', bevel=.04, matrix=M4((0, 21.2, 1.6), (0, 0, math.degrees(a))) @ M4((0, 0, 0), (12, 0, 0)),
                 colorfn=lambda c, b: hexc(RED) if c.x > 8.4 else b)
    return m


def windpump():
    """Prairie windpump on a 9 m lattice tower. Rotor (the wheel) turns about its local Z; pivot (0, 9.4, 0.6). The tail vane
    is fixed, pointing -Z."""
    m = Model('Windpump', FOLDER, aodist=1.2)
    G = '8d949c'
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.45, .3, .45), 'b4b0a6', 'Rock', (sx * 1.4, .15, sz * 1.4), bevel=.04)
    lattice(m, lambda y: 1.4 - y * .118, [.3, 2.5, 4.7, 6.9, 8.8], G, .05, .022)
    m.box((1.6, .08, 1.6), WOOD, 'Wood', (0, 8.85, 0), bevel=.02)
    m.cyl(.18, .6, '5a616d', 'Metal', (0, 9.15, 0), seg=10)
    m.box((.4, .35, 1.3), '5a616d', 'Metal', (0, 9.4, -.1), bevel=.05)
    m.tube([(0, 9.4, -.7), (0, 9.45, -2.6)], .05, G, 'Metal', 6, exact=True)
    m.prism([(-x, y) for x, y in [(-2.9, -.2), (-2.0, -.8), (-.5, -.4), (-.5, .5), (-2.0, .9), (-2.9, .5)]][::-1], .05, RED, 'Paint', (0, 9.45, 0), (0, 90, 0), bevel=.01)
    painted(m.parts[0], 'BEETSBURG', .22, CREAM, M4((.03, 9.5, -1.75), (0, 90, 0)), jitter=0)
    painted(m.parts[0], 'BEETSBURG', .22, CREAM, M4((-.03, 9.5, -1.75), (0, -90, 0)), jitter=0)
    m.tube([(0, 9.0, 0), (0, .5, 0)], .03, '5a616d', 'Metal', 5, exact=True)
    m.lathe([(.9, 0), (.95, .9), (.9, 1.0), (.86, 1.0), (0, .95)], '7c8490', 'Metal', (2.4, 0, .6), seg=14, exact=True)
    m.cyl(.86, .04, '35685a', 'Glaze', (2.4, .9, .6), seg=14)
    m.tube([(.3, .4, 0), (1.6, .8, .4), (1.7, .95, .5)], .05, '5a616d', 'Metal', 6, curve=2, exact=True)
    ro = m.part('Rotor', (0, 9.4, .6))
    ro.torus(2.0, .04, G, 'Metal', (0, 9.4, .62), (90, 0, 0), seg=24, rs=4, exact=True)
    ro.torus(1.0, .035, G, 'Metal', (0, 9.4, .62), (90, 0, 0), seg=16, rs=4, exact=True)
    ro.lathe([(0, -.15), (.22, -.1), (.22, .1), (0, .2)], '5a616d', 'Metal', (0, 9.4, .6), (90, 0, 0), seg=10, exact=True)
    for k in range(18):
        a = k / 18 * math.tau
        dx, dy = math.cos(a), math.sin(a)
        q = M4((dx * 1.5, 9.4 + dy * 1.5, .62), (0, 0, math.degrees(a) - 90)) @ M4((0, 0, 0), (0, 25, 0))
        ro.box((.4, 1.15, .025), 'efe6d2' if k % 2 else 'dcd2b8', 'Metal', matrix=q, bevel=0)
        if k % 3 == 0: ro.beam((0, 9.4, .6), (dx * 2.0, 9.4 + dy * 2.0, .62), .025, G, 'Metal', seg=4)
    return m


# ---- coast -------------------------------------------------------------------------------------------------------------
def lighthouse():
    """24 m striped lighthouse on a rock. Lamp (the lens and its glow) is its own part, pivot (0, 21.3, 0), so code can
    light it and spin it. Door at the front."""
    m = Model('Lighthouse', FOLDER, aodist=2)
    r = random.Random(5)
    for k in range(7):
        a = k / 7 * math.tau
        m.rock((r.uniform(3, 4.5), r.uniform(1.2, 2.2), r.uniform(3, 4)), mixc(hexc('8a8e94'), hexc('6a6e74'), r.random()), (math.cos(a) * 3.6, .3, math.sin(a) * 3.6), (0, r.uniform(0, 360), 0), seed=300 + k, boxy=.6, bevel=.05, sub=2)
    m.lathe([(4.2, 0), (4.2, 1.4), (4.4, 1.5), (4.4, 1.7), (0, 1.7)], 'b4b0a6', 'Rock', seg=16, exact=True)
    for k in range(6):
        y0, y1 = 1.7 + k * 2.75, 1.7 + (k + 1) * 2.75
        rr = lambda y: 3.2 - (y - 1.7) / 16.5 * 1.2
        m.lathe([(rr(y0), y0), (rr(y1), y1)], 'd23a32' if k % 2 else WHITE, 'Paint', seg=20, exact=True, vary=0)
    m.lathe([(2.0, 0), (2.8, .5), (2.9, .75), (0, .75)], '2f3a3a', 'Metal', (0, 18.1, 0), seg=20, exact=True)
    m.torus(2.85, .05, '2f3a3a', 'Metal', (0, 19.95, 0), seg=24, rs=4, exact=True)
    for k in range(24):
        a = k / 24 * math.tau
        m.beam((math.cos(a) * 2.85, 18.85, math.sin(a) * 2.85), (math.cos(a) * 2.85, 19.95, math.sin(a) * 2.85), .03, '2f3a3a', 'Metal', seg=4)
    m.lathe([(1.55, 0), (1.55, .6), (0, .6)], '2f3a3a', 'Metal', (0, 18.85, 0), seg=12, exact=True)
    for k in range(8):
        a = (k + .5) / 8 * math.tau
        m.beam((math.cos(a) * 1.5, 19.45, math.sin(a) * 1.5), (math.cos(a) * 1.5, 22.3, math.sin(a) * 1.5), .05, '2f3a3a', 'Metal', seg=4)
    m.lathe([(1.5, 0), (1.5, 2.85)], 'cfe4ea', 'Glass', (0, 19.45, 0), seg=8, exact=True, smooth=False, rot=(0, 22.5, 0))
    m.lathe([(1.8, 0), (1.8, .15), (1.3, .7), (.4, 1.3), (.2, 1.6), (0, 1.65)], 'd23a32', 'Metal', (0, 22.3, 0), seg=16, exact=True)
    blob(m, .25, BRASS, 'Metal', (0, 24.05, 0), seg=10)
    m.tube([(0, 24.3, 0), (0, 25.2, 0)], .03, BRASS, 'Metal', 4, exact=True)
    L = m.part('Lamp', (0, 21.0, 0))
    L.lathe([(0, -.7), (.55, -.6), (.75, -.2), (.75, .2), (.55, .6), (0, .7)], 'fff2b0', 'Emit', (0, 21.0, 0), seg=12, exact=True, vary=0)
    for s_ in (-1, 1): L.lathe([(0, 0), (.5, .02), (.6, .2), (0, .25)], 'ffffff', 'Emit', (s_ * .78, 21.0, 0), (0, 0, -90 * s_), seg=10, exact=True, vary=0)
    m.cyl(.3, .9, '2f3a3a', 'Metal', (0, 19.95, 0), seg=8)
    # door, windows, the keeper's sign
    D = M4((0, 1.7, 3.1), (-5, 0, 0))
    m.box((1.4, 2.4, .3), 'f6efe0', 'Paint', matrix=D @ M4((0, 1.2, 0)), bevel=.03)
    m.box((1.1, 2.15, .32), '2f6b55', 'Wood', matrix=D @ M4((0, 1.08, .02)), bevel=.02)
    m.box((1.6, .2, .5), '2f3a3a', 'Metal', matrix=D @ M4((0, 2.55, .15)), bevel=.02)
    for y, a in ((6.5, 30), (11, 150), (15, 70)):
        rr = 3.2 - (y - 1.7) / 16.5 * 1.2
        window(m, M4((math.cos(math.radians(a)) * (rr + .02), y, math.sin(math.radians(a)) * (rr + .02)), (0, 90 - a, 0)), .7, 1.0, 'f6efe0', (1, 2), depth=.1)
    # a darker ring where each stripe meets the next, brackets under the gallery, a stone stair to the door
    for k in range(1, 6):
        y = 1.7 + k * 2.75
        m.torus(3.2 - (y - 1.7) / 16.5 * 1.2 + .015, .05, '8a8478', 'Paint', (0, y, 0), seg=20, rs=4, exact=True)
    for k in range(12):
        a = k / 12 * math.tau
        rr0 = 3.2 - (17.6 - 1.7) / 16.5 * 1.2
        m.beam((math.cos(a) * rr0, 17.4, math.sin(a) * rr0), (math.cos(a) * 2.6, 18.12, math.sin(a) * 2.6), .09, '2f3a3a', 'Metal', square=True)
    for k in range(3):
        m.box((1.8 - k * .1, .33, .55), mixc(hexc('b4b0a6'), hexc('8a8478'), k * .3), 'Rock', (0, 1.55 - k * .3, 4.45 + k * .5), bevel=.04)    # L2: each step bears on the next
    for sx in (-1, 1):
        m.box((.3, .6, 1.6), '9a968c', 'Rock', (sx * 1.05, 1.2, 4.9), (8, 0, 0), bevel=.04)
        potplant(m, (sx * .95, 1.5, 4.25), .8, kind=2, seed=sx + 30)
    # lifebuoy and lantern by the door, a lobster pot and a coil of rope at the foot
    m.torus(.38, .1, 'e0402a', 'Rubber', (1.25, 3.2, 3.0), (90, -22, 0), seg=16, rs=6, exact=True,
            colorfn=lambda c, b: hexc('f6efe0') if int((math.atan2(c.z, c.x) / math.tau + 1) * 8) % 2 else b)
    m.tube([(-1.1, 3.9, 2.8), (-1.1, 4.0, 3.35)], .025, IRON, 'Metal', 4, exact=True)      # L2: out of the wall (started 22 cm off it)
    lantern_head(m, (-1.1, 3.4, 3.38), .55)
    LP = M4((2.2, 1.7, 3.2), (0, 35, 0))
    m.box((.9, .05, .6), '6b4527', 'Wood', matrix=LP @ M4((0, .03, 0)), bevel=.01)
    for k in range(5): m.torus(.3, .02, 'c8a060', 'Wood', (LP @ Vector((-.36 + k * .18, .03, 0))).to_tuple(), (0, 35, 90), seg=12, rs=4, arc=.5, exact=True)
    for k in range(4): m.torus(.3 - k * .04, .045, 'c9a05a', 'Cloth', (-2.1, 1.74 + k * .04, 3.0), seg=12, rs=4, exact=True)     # L2: each turn rests on the one below
    m.tube([(0, 24.28, 0), (0, 26.0, 0)], .03, BRASS, 'Metal', 5, exact=True)
    card(m, [(0, 25.95, 0), (0, 25.55, 0), (.9, 25.75, .05)], 'd23a32', 'Cloth')
    return m


def hull_section(z, w, h, keel, n=6):
    """Half-width w at deck (y=h), rounding down to the keel: n+1 points from the deck edge to the keel."""
    pts = []
    for k in range(n + 1):
        t = k / n
        a = t * math.pi / 2
        pts.append((math.cos(a) * w, h - math.sin(a) * (h - keel) * (1 - .15 * (1 - math.cos(a)))))
    return pts


def pirate_ship():
    """The Captain's beached ship, 16 m bow (+Z) to stern, listing to port and nose-up on the sand. Wonky on purpose:
    one mast snapped, sails patched. Its keel sits at about y 0."""
    m = Model('PirateShip', FOLDER, aodist=1.5, ao=.6)
    S = tmp()
    r = random.Random(11)
    Z0, Z1 = -7.2, 7.6
    def W(t): return 3.0 * max(0, math.sin(math.pi * (.18 + .82 * t))) ** .55
    def Hd(t): return 3.0 + 1.5 * (2 * t - 1) ** 2 + (.5 if t > .85 else 0) * ((t - .85) / .15) ** 2
    def Kl(t): return .1 + 2.6 * max(0, (t - .72) / .28) ** 2 + .7 * max(0, (.12 - t) / .12) ** 2
    def Zt(t): return Z0 + (Z1 - Z0) * t
    N, NS = 22, 12
    ts = [i / N for i in range(N + 1)]
    def sec(t, s):
        """Hull point at station t, s from 0 (deck edge) to 1 (keel), port side x<0 mirrored by caller."""
        h, k, w = Hd(t), Kl(t), W(t)
        y = h - (h - k) * s
        x = w * max(0, 1 - s ** 2.4) ** .5 * (1 - .07 * (1 - s) ** 6)
        return x, y
    # planked hull: one strip per strake so each plank row keeps its own tone; wales and a copper bottom
    PL = ['2a2420', '2a2420', 'e0b040', '2a2420', '7a4c2a', '8a5a32', '6b4527', '7f5230', '6b4527', '8a5a32', '5a3a22', 'b87a4a']
    for sx in (1, -1):
        for k in range(NS):
            vs, fs = [], []
            for i, t in enumerate(ts):
                for s in (k / NS, (k + 1) / NS):
                    x, y = sec(t, s)
                    vs.append((x * sx, y, Zt(t)))
            for i in range(N): fs.append((i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) if sx > 0 else (i * 2 + 2, i * 2 + 3, i * 2 + 1, i * 2))
            base = hexc(PL[k])
            ph = r.uniform(0, 9)
            def pc(c, b, base=base, k=k, ph=ph):
                if k in (0, 1, 2, 3): return base
                q = int((c.z + 20 + ph) / 2.6) % 3
                g = (.93, 1.0, 1.06)[q]
                g *= 1 - .18 * max(0, noise.noise(Vector((c.z * .5, c.y * 2, ph))))
                if k == NS - 1: return mixc(base, hexc(PATINA), .45 * _sm(noise.noise(c * .8) * 2 + .3))
                return tuple(min(1, v * g) for v in base)
            S.poly(vs, fs, base, 'Wood', recalc=False, vary=0, smooth=True, colorfn=pc)
        for s, rad, col in ((.18, .13, '1e1a18'), (.36, .11, '1e1a18')):
            S.tube([(sec(t, s)[0] * sx * 1.0 + sx * .04, sec(t, s)[1], Zt(t)) for t in ts[:-1]] + [(0, sec(1, s)[1], Zt(1) + .02)], rad, col, 'Wood', 8, exact=True)
    # transom and stern castle: flat raked stern with gallery windows, castle walls rising from the hull
    CT = .27
    CH = 1.9
    for sx in (1, -1):
        vs, fs = [], []
        cts = [t for t in ts if t <= CT + 1e-6]
        for t in cts:
            x, y = sec(t, 0)
            vs += [(x * sx * .97, y, Zt(t)), (x * sx * .9, y + CH, Zt(t))]
        for i in range(len(cts) - 1): fs.append((i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) if sx > 0 else (i * 2 + 1, i * 2 + 3, i * 2 + 2, i * 2))
        S.poly(vs, fs, '6b4527', 'Wood', recalc=False, vary=0, smooth=False, colorfn=lambda c, b: mixc(b, hexc('e0b040'), .9) if c.y > Hd(0) + CH - .25 else b)
        for t in (.05, .14):
            x, y = sec(t, 0)
            window(S, M4((x * sx * .94, y + .7, Zt(t)), (0, 90 * sx, 0)) @ M4((0, 0, .04)), .5, .55, 'e0b040', (2, 2), sill=False, depth=.08, glass='ffcf6a', mat='Emit')
    sx0, sy0 = sec(0, 0)
    tr = [(-sec(0, s)[0], sec(0, s)[1]) for s in [j / 8 for j in range(9)]]
    tr = [(x, y) for x, y in tr] + [(-x, y) for x, y in tr[::-1]]
    S.prism(tr, .12, '5a3a22', 'Wood', (0, 0, Z0 - .02), bevel=0)
    S.prism([(-sx0 * .97, sy0), (sx0 * .97, sy0), (sx0 * .9, sy0 + CH), (-sx0 * .9, sy0 + CH)], .12, '6b4527', 'Wood', (0, 0, Z0 - .04), bevel=.02)
    for x in (-1.5, -.5, .5, 1.5): window(S, M4((x, sy0 + .55, Z0 - .12), (0, 180, 0)), .62, .8, 'e0b040', (2, 2), depth=.1, glass='ffcf6a', mat='Emit')
    S.box((sx0 * 2 + .3, .25, .5), 'e0b040', 'Paint', (0, sy0 + CH - .05, Z0 - .05), bevel=.03)
    S.box((sx0 * 2 - .3, .32, .06), '2a2420', 'Paint', (0, sy0 - .3, Z0 - .105), bevel=.01)          # L2: on the transom (was 1 cm off it)
    painted(S, 'SALTY TURNIP', .24, 'e0b040', M4((0, sy0 - .3, Z0 - .1365), (0, 180, 0)), jitter=0)   # L2: on the board (was 1 cm off it)
    for sx in (-1, 1):
        S.tube([(sx * (sx0 * .9 + .1), sy0 + CH + .05, Z0 - .1), (sx * (sx0 * .9 + .25), sy0 + CH + .7, Z0 - .45)], .04, IRON, 'Metal', 6, exact=True)   # L2: out of the castle rail (started in mid-air)
        lantern_head(S, (sx * (sx0 * .9 + .25), sy0 + CH + .25, Z0 - .5), .6)
    # decks: main deck planking, castle deck, a hatch, the capstan, barrels and rope
    for i in range(N):
        t0, t1 = ts[i], ts[i + 1]
        w0, w1 = W(t0) * .93, W(t1) * .93
        y0_, y1_ = Hd(t0) - .2, Hd(t1) - .2
        S.poly([(-w0, y0_, Zt(t0)), (w0, y0_, Zt(t0)), (w1, y1_, Zt(t1)), (-w1, y1_, Zt(t1))], [(0, 1, 2, 3)], 'b98a58', 'Wood', vary=0,
               colorfn=lambda c, b: mixc(b, hexc('7a5636'), .5 if (c.x * 3.3 + 20) % 1 < .08 else 0))
    cz1 = Zt(CT)
    S.box((sx0 * 1.8, .14, cz1 - Z0), 'a87a4a', 'Wood', (0, sy0 + CH - .1, (Z0 + cz1) / 2), bevel=.02)
    S.box((sx0 * 1.8, CH, .12), '5a3a22', 'Wood', (0, sy0 + CH / 2 - .1, cz1), bevel=.02)
    for x in (-.9, .9): S.box((.8, 1.5, .06), '3a2618', 'Wood', (x, Hd(CT) + .6, cz1 + .07), bevel=.02)
    for k in range(9): S.lathe([(.05, 0), (.07, .1), (.04, .4), (.07, .6), (.05, .65)], 'e0b040', 'Paint', (-1.8 + k * .45, sy0 + CH, cz1 + .05), seg=6, exact=True)
    S.beam((-2.0, sy0 + CH + .65, cz1 + .05), (2.0, sy0 + CH + .65, cz1 + .05), .05, '5a3a22', square=True)
    S.box((1.4, .25, 1.2), '5a3a22', 'Wood', (0, Hd(.5) - .1, 1.2), bevel=.03)
    for k in range(5): S.box((1.3, .05, .06), '3a2618', 'Wood', (0, Hd(.5) + .05, .75 + k * .23), bevel=0)
    S.lathe([(.35, 0), (.32, .1), (.22, .15), (.22, .6), (.38, .65), (.38, .75), (0, .76)], '6b4527', 'Wood', (0, Hd(.4) - .2, -1.9), seg=10, exact=True)
    for k in range(4):
        a = k / 4 * math.tau + .3
        S.beam((0, Hd(.4) + .35, -1.9), (math.cos(a) * .9, Hd(.4) + .38, -1.9 + math.sin(a) * .9), .035, '8a5a32', seg=5)
    for k, (x, z) in enumerate(((1.6, -2.6), (-1.8, 2.6))):
        barrel(S, (x, Hd(.4) - .2, z), .7, color=('8a5a32', '6b4527', '7a4c2a')[k])
    for k in range(4): S.torus(.32 - k * .04, .04, 'c9a05a', 'Cloth', (-1.5, Hd(.45) - .16 + k * .035, -.2), seg=12, rs=4, exact=True)   # L2: each turn rests on the one below
    # gunports and cannons along the black band
    for sx in (-1, 1):
        for z in (-3.6, -1.0, 1.6, 4.0):
            t = (z - Z0) / (Z1 - Z0)
            x, y = sec(t, .27)
            S.box((.06, .5, .6), '120e0c', 'Wood', (sx * (x + .03), y, z), bevel=0)
            S.box((.05, .62, .08), 'e0b040', 'Paint', (sx * (x + .05), y, z - .34), bevel=0)
            S.cyl(.15, 1.0, '2b2d35', 'Metal', (sx * (x + .25), y, z), (0, 0, 90), r2=.11, seg=10)
            S.torus(.15, .04, '2b2d35', 'Metal', (sx * (x + .74), y, z), (0, 0, 90), seg=10, rs=4, exact=True)
    # rails along the bulwark tops, with knees
    for sx in (-1, 1):
        rail = [(sx * W(t) * .99, Hd(t) + .55, Zt(t)) for t in ts if t >= CT - .02]
        S.tube(rail, .08, '4a3020', 'Wood', 6, exact=True)
        for i, t in enumerate(ts):
            if t < CT or i % 2 or W(t) < .3: continue      # L2: none at the stem, where both sides' knees fell on one another
            x, y = sec(t, 0)
            S.beam((sx * x * .98, y - .2, Zt(t)), (sx * x * .99, y + .55, Zt(t)), .05, '4a3020', square=True)
        bw = []
        for t in ts:
            if t < CT - .02: continue
            x, y = sec(t, 0)
            bw += [(sx * x, y - .02, Zt(t)), (sx * x * .99, y + .5, Zt(t))]
        fs = [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) if sx > 0 else (i * 2 + 1, i * 2 + 3, i * 2 + 2, i * 2) for i in range(len(bw) // 2 - 1)]
        S.poly(bw, fs, '2a2420', 'Wood', recalc=False, vary=0, smooth=False)
        S.poly(bw, [f[::-1] for f in fs], '7a4c2a', 'Wood', recalc=False, vary=0, smooth=False)
    # bowsprit and beet figurehead
    bz = Z1
    S.beam((0, Hd(.9) + .1, bz - 1.4), (0, Hd(1) + 2.4, bz + 4.0), .18, '5a3a22', r2=.1, seg=10)
    for k in range(3): S.torus(.2, .04, '3a2a1c', 'Cloth', (0, Hd(1) + .3 + k * .45, bz + .3 + k * .8), (60, 0, 0), seg=10, rs=4, exact=True)
    fig = Part('fig'); beets.bulb(fig, 14, exact=True, mat='Glaze'); beets.greens(fig, 4, 0, .3, .14, 5, (0, .09, 0), 2, 'Glaze', .8, across=1)
    merge(S, fig, M4((0, Hd(1) - .5, bz + .2), (-30, 0, 0)) @ Matrix.Diagonal((3, 3, 3, 1)))
    # masts: the main one leans, with a crow's nest, yards, patched sails and ratlines; the fore one snapped
    def sail(Mm, y, w, h, hole=False, seed=0):
        rr = random.Random(seed)
        nx, ny = 6, 5
        pts = []
        for j in range(ny + 1):
            for i_ in range(nx + 1):
                u, v = i_ / nx, j / ny
                wob = rr.uniform(-.05, .05)
                pts.append((-w / 2 * .95 + u * w * .95 * (1 + .04 * v), y - .12 - v * h, .35 + math.sin(u * math.pi) * .7 * (1 - v * .35) + math.sin(v * math.pi) * .35 + wob))
        fs2 = [(j * (nx + 1) + i_, j * (nx + 1) + i_ + 1, (j + 1) * (nx + 1) + i_ + 1, (j + 1) * (nx + 1) + i_) for j in range(ny) for i_ in range(nx)
               if not (hole and j in (2, 3) and i_ == 4)]
        pa = [(rr.randint(0, nx - 1), rr.randint(0, ny - 1)) for _ in range(3)]
        def sc(c, b):
            u = (c.x + w / 2) / w * nx; v = (y - .12 - c.y) / h * ny
            for pi_, pj in pa:
                if pi_ < u < pi_ + .8 and pj < v < pj + .7: return hexc(('c9a46a', 'b8c8a0', 'd8b48a')[(pi_ + pj) % 3])
            return mixc(hexc('f2e6c8'), hexc('d8c49a'), _sm(v / ny * 1.4) * .6)
        W_ = [(Mm @ Vector(q)).to_tuple() for q in pts]
        S.poly(W_, fs2, 'efe0c0', 'Cloth', recalc=False, vary=0, colorfn=sc)
        S.poly(W_, [f[::-1] for f in fs2], 'efe0c0', 'Cloth', recalc=False, vary=0, colorfn=sc)
    for x0, z0, H, lean, broken in ((0, -.8, 13.5, (4, 0, -6), False), (0, 3.9, 5.2, (-8, 0, 10), True)):
        yb = Hd((z0 - Z0) / (Z1 - Z0)) - .3
        Mm = M4((x0, yb, z0), lean)
        S.cyl(.24, H, '6b4527', 'Wood', matrix=Mm @ M4((0, H / 2, 0)), seg=12, r2=.16)
        for y in (1.0, 2.2): S.torus(.25, .04, '2b2d35', 'Metal', (Mm @ Vector((0, y, 0))).to_tuple(), lean, seg=12, rs=4, exact=True)
        if broken:
            for k in range(7): S.prism([(-.1, 0), (.1, 0), (0, r.uniform(.4, .9))], .08, 'c8945a', 'Wood', matrix=Mm @ M4((math.cos(k) * .12, H - .05, math.sin(k) * .12), (0, k * 51, r.uniform(-18, 18))))
            S.cyl(.1, 4.2, '5a3a22', 'Wood', (-1.2, Hd(.75) + .5, 4.9), (8, 30, 72), seg=8)
            tc = [(-2.6, Hd(.75) + .6, 4.4), (-1.0, Hd(.75) + .2, 5.0), (.2, Hd(.75) + .1, 5.3), (-3.2, Hd(.75) - .6, 4.6), (-1.4, Hd(.75) - .3, 5.2), (.4, Hd(.75) - .1, 5.5), (-3.3, Hd(.75) - 1.8, 4.5), (-1.6, Hd(.75) - 1.0, 5.1)]
            S.poly(tc, [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 7, 6)], 'e8d8b4', 'Cloth', recalc=True, vary=0)
            S.poly(tc, [(3, 4, 1, 0), (4, 5, 2, 1), (6, 7, 4, 3)], 'e8d8b4', 'Cloth', recalc=False, vary=0)
            continue
        for y, w, h in ((5.0, 5.0, 3.6), (9.4, 3.8, 3.0)):
            S.cyl(.1, w, '5a3a22', 'Wood', matrix=Mm @ M4((0, y, .3), (0, 0, 90)), seg=8)
            for e in (-1, 1): S.torus(.12, .03, '2b2d35', 'Metal', (Mm @ Vector((e * w / 2.3, y, .3))).to_tuple(), (lean[0], lean[1], lean[2] + 90), seg=8, rs=4, exact=True)
            sail(Mm, y, w, h, hole=y > 6, seed=int(y))
        S.lathe([(.75, 0), (.85, .7), (.8, .75), (.62, .72), (0, .7)], '6b4527', 'Wood', (Mm @ Vector((0, 11.0, 0))).to_tuple(), lean, seg=12, exact=True,
                colorfn=lambda c, b: mixc(b, hexc('3a2618'), .4 if int(math.atan2(c.z, c.x) * 4) % 2 else 0))
        jr = [(Mm @ Vector(q)).to_tuple() for q in ((0, H - 1.1, 0), (0, H - .05, 0), (0, H - .3, -1.8), (0, H - 1.0, -1.7))]
        card(S, jr, '1e1e24', 'Cloth')
        q = Part('q'); beets.bulb(q, 8, exact=True, mat='Paint', fn=lambda c, b: hexc('f6efe0'))
        merge(S, q, Mm @ M4((.03, H - .6, -.85), (0, 90, 0)) @ Matrix.Diagonal((1.8, 1.8, .2, 1)))
        for d in (-1, 1):
            q = Part('q'); q.box((.9, .1, .02), 'f6efe0', 'Paint', (0, 0, 0), (0, 0, d * 35), bevel=0, vary=0); merge(S, q, Mm @ M4((.04, H - .95, -.85), (0, 90, 0)))
        for sx in (-1, 1):
            top = Mm @ Vector((0, 10.8, 0))
            feet = [Vector((sx * W(.45) * .98, Hd(.45) + .5, z0 - 1.4 + k * .7)) for k in range(4)]
            for f_ in feet: S.beam(top.to_tuple(), f_.to_tuple(), .018, '3a3226', 'Cloth', seg=4)
            for j in range(1, 9):
                u = j / 9
                S.beam(feet[0].lerp(top, u).to_tuple(), feet[-1].lerp(top, u).to_tuple(), .012, '3a3226', 'Cloth', seg=3)
        S.beam((Mm @ Vector((0, H - .3, 0))).to_tuple(), (0, Hd(1) + 2.3, bz + 3.9), .015, '3a3226', 'Cloth', seg=4)
        S.beam((Mm @ Vector((0, H - .3, 0))).to_tuple(), (0, sy0 + CH + .6, Z0 + .3), .015, '3a3226', 'Cloth', seg=4)
    # a rope ladder down the starboard side
    x, y = sec(.55, 0)
    for k in range(2): S.beam((x + .05, y + .5, Zt(.55) - .25 + k * .5), (x + .45, .2, Zt(.55) - .25 + k * .5), .02, 'c9a05a', 'Cloth', seg=4)
    for j in range(1, 9):
        u = j / 9
        S.beam((x + .05 + .4 * u, y + .5 - (y + .3) * u, Zt(.55) - .25), (x + .05 + .4 * u, y + .5 - (y + .3) * u, Zt(.55) + .25), .025, '8a5a32', seg=5)
    # barnacles and weed near the keel
    for k in range(24):
        t = r.uniform(.05, .95); s = r.uniform(.7, .97); sx = r.choice((-1, 1))
        x, y = sec(t, s)
        blob(S, r.uniform(.05, .1), 'd8d0c0', 'Rock', (sx * x, y - .015, Zt(t)), scale=(1, .6, 1), seg=5)      # L2: on the planks (some stood off them)
    for k in range(6):
        t = r.uniform(.15, .85); sx = r.choice((-1, 1))
        pts = []
        for j in range(5):
            x, y = sec(t + j * .01, .55 + j * .1)
            pts.append((sx * (x + .06), y, Zt(t + j * .01) + math.sin(j * 1.7) * .12))
        S.tube(pts, .05, '3f6a3a', 'Leafy', 5, flat=.4, exact=True)
    # beached: list to port, bow raised, settled into the sand
    weather(m, h=2.6, dark=.25, dirt=.14, freq=.5, moss='4a6a3a', mossh=1.4, seed=9, parts=[S], streaks=.06)
    merge(m.parts[0], S, M4((0, -.35, 0), (-4, 0, 11)))
    def sand(c, b):
        k = mixc(b, hexc('b89c6c'), .45 * _sm(noise.noise(c * 2.5) + .3))
        return mixc(k, hexc('7a6a4a'), .7 * (1 - _sm((c.y - .1) / .45)))      # wet and dark at the waterline
    for (x, z, sxz, h) in ((-.2, .4, (3.8, 9.0), .6), (-2.5, -.4, (2.0, 5.0), .8), (.2, 6.6, (2.2, 2.2), .55), (1.8, -4.6, (1.8, 2.6), .4)):
        t = tmp()
        revolve(t, [(1.0, -.25), (.99, .04), (.9, .25), (.72, .5), (.46, .72), (.2, .84), (0, .87)], 24, 'd8c08a', 'Paint', colorfn=sand,
                rfn=lambda a, y, s_=x + z: 1 + .07 * math.sin(a * 3 + s_) + .04 * math.sin(a * 7 + s_))
        merge(m.parts[0], t, M4((x, -.62, z)) @ Matrix.Diagonal((sxz[0], h, sxz[1], 1)))   # just under the sea (+.25), seen through it as shallows
    # anchor dug in off the bow, chain to the hawse, a crate and a washed-up barrel
    A = M4((1.6, .15, 11.4), (72, 25, 0))
    m.cyl(.09, 2.2, '3a3d44', 'Metal', matrix=A @ M4((0, 1.1, 0)), seg=8)
    m.torus(.18, .05, '3a3d44', 'Metal', (A @ Vector((0, 2.35, 0))).to_tuple(), (0, 30, 70), seg=10, rs=4, exact=True)
    m.cyl(.06, 1.2, '3a3d44', 'Metal', matrix=A @ M4((0, 1.8, 0), (0, 0, 90)), seg=6)
    m.tube([(A @ Vector((-.8, .5, 0))).to_tuple(), (A @ Vector((-.5, .15, 0))).to_tuple(), (A @ Vector((0, .1, 0))).to_tuple(), (A @ Vector((.5, .15, 0))).to_tuple(), (A @ Vector((.8, .5, 0))).to_tuple()],
           .1, '3a3d44', 'Metal', 8, curve=2, exact=True)
    m.tube([(A @ Vector((0, 2.4, 0))).to_tuple(), (1.0, .15, 10.0), (.6, .8, 8.8), (.45, 2.6, 7.7)], .05, '4a4e58', 'Metal', 5, curve=3, exact=True)
    crate(m, (3.6, 0, 1.4), (.8, .7, .8), rot=25, color='8a6a42')
    barrel(m, (3.9, 0, .2), .9, color='6b4527')
    for k in range(3): m.lathe([(.3, 0), (.32, .3), (.3, .6), (0, .6)], WOOD, 'Wood', (-4.2 + k * .5, 0, -2.5 - k * .8), seg=10, exact=True) if False else None
    return m


def docks():
    """Wooden jetty from the shore (z 0) out to sea (z 18), 3.2 m wide, deck y 1.3, pilings down to y -3."""
    m = Model('Docks', FOLDER, aodist=1)
    r = random.Random(8)
    for k in range(int(18 / .32)):
        z = .16 + k * .32
        m.plank((3.2 + r.uniform(-.1, .1), .1, .3), mixc(hexc('a8804c'), hexc('8a6238'), r.random()), (r.uniform(-.05, .05), 1.247, z), (0, r.uniform(-1, 1), 0), bevel=.01)   # L2: bedded on the joists
    for sx in (-1, 1):
        m.box((.2, .3, 18), WOODD, 'Wood', (sx * 1.4, 1.05, 9), bevel=.02)
        for k in range(7):
            z = .5 + k * 2.9
            m.cyl(.2, 5.2 if k else 4.4, '6a4a30', 'Wood', (sx * 1.6, -.6 + (0 if k else .4), z), seg=8, colorfn=lambda c, b: mixc(b, hexc('3a5a3a'), max(0, min(1, (-c.y - .2) / 1.5))))
            if k % 2: m.lathe([(.22, 0), (.22, .45), (.16, .5), (.26, .6), (0, .62)], '2b2d35', 'Metal', (sx * 1.25, 1.3, z), seg=10, exact=True)
        m.beam((sx * 1.6, -1.6, 1.0), (sx * 1.6, .9, 3.4), .06, WOODD, square=True)
    for k in range(3): m.torus(.28 - k * .02, .05, 'c9a05a', 'Cloth', (1.0, 1.36 + k * .07, 6.0), seg=12, rs=5, exact=True)
    for k in range(6): m.box((.5, .06, .05), WOODL, 'Wood', (-1.85, -2.2 + k * .55, 17.5), bevel=0)    # L2: rungs thinner than the rails (faces were flush: z-fight)
    for sx in (-.2, .2): m.box((.06, 3.6, .06), WOODL, 'Wood', (-1.85 + sx, -.7, 17.5), bevel=0)
    m.lathe([(.12, 0), (.12, .2), (.06, .3), (.05, 2.6), (0, 2.6)], '2f6b55', 'Metal', (1.4, 1.3, 17.4), seg=8, exact=True)
    lantern_head(m, (1.4, 3.9, 17.4), .7)
    for k, (x, z) in enumerate(((-.9, 2.0), (-1.0, 2.8), (.9, 13.5))):
        m.lathe([(.33, 0), (.37, .2), (.4, .45), (.37, .7), (.33, .9), (0, .9)], ('5a8a3a', WOOD, '5a8a3a')[k], 'Wood', (x, 1.3, z), seg=12, exact=True)
        for y in (.15, .75): m.torus(.355, .02, STEELD, 'Metal', (x, 1.3 + y, z), seg=12, rs=4, exact=True)
    # rope wraps on the bollard piles, barnacles at the tide line
    for sx in (-1, 1):
        for k in range(7):
            z = .5 + k * 2.9
            if k % 3 == 1:
                for j in range(3): m.torus(.21, .03, 'c9a05a', 'Cloth', (sx * 1.6, .35 + j * .06, z), seg=10, rs=4, exact=True)
            for j in range(5):
                a = r.uniform(0, math.tau)
                blob(m, .05, 'd8d0c0', 'Rock', (sx * 1.6 + math.cos(a) * .2, r.uniform(-1.4, -.4), z + math.sin(a) * .2), scale=(1, .6, 1), seg=5)
    # lobster pots, a crate stack, buoys on the rail, a lifebuoy, a net drying over the edge
    for k, (x, z, yaw) in enumerate(((.9, 4.2, 20), (.7, 5.1, -15), (-.95, 11.0, 70))):
        LP = M4((x, 1.3, z), (0, yaw, 0))
        m.box((.85, .04, .55), '6b4527', 'Wood', matrix=LP @ M4((0, .02, 0)), bevel=.01)
        for j in range(5): m.torus(.27, .018, 'c8a060', 'Wood', (LP @ Vector((-.34 + j * .17, .04, 0))).to_tuple(), (0, yaw, 90), seg=10, rs=4, arc=.5, exact=True)
        m.beam((LP @ Vector((-.42, .3, 0))).to_tuple(), (LP @ Vector((.42, .3, 0))).to_tuple(), .015, 'c8a060', 'Wood', seg=4)
        m.lathe([(.02, 0), (.1, .03), (.1, .07)], '2a3a3a', 'Cloth', (LP @ Vector((.42, .2, 0))).to_tuple(), (0, 0, 90), seg=8, exact=True)
    crate(m, (-.9, 1.3, 7.6), (.7, .55, .6), rot=12, mark='3a6ab0')
    crate(m, (-.85, 1.85, 7.65), (.55, .45, .5), rot=-6)
    crate(m, (-1.05, 1.3, 8.4), (.6, .5, .55), rot=30, color='a8804c')
    for k, z in enumerate((5.2, 10.9, 16.6)):
        x = (-1, 1)[k % 2] * 1.62
        m.tube([(x, 1.3, z), (x * 1.1, .8, z)], .01, 'c9a05a', 'Cloth', 4, exact=True)      # L2: down to the buoy (stopped 18 cm short)
        m.lathe([(0, -.32), (.18, -.25), (.22, -.05), (.18, .14), (.06, .22), (0, .22)], 'e8402a' if k % 2 else 'f2c230', 'Rubber', (x * 1.1, .6, z), seg=10, exact=True,
                colorfn=lambda c, b: hexc('f6efe0') if -.06 < c.y < .06 else b)
    m.box((.1, 1.2, .1), WOODD, 'Wood', (1.4, 1.9, 9.0), bevel=.015)
    m.torus(.36, .1, 'e0402a', 'Rubber', (1.4, 2.2, 9.1), (90, 0, 0), seg=16, rs=6, exact=True,
            colorfn=lambda c, b: hexc('f6efe0') if int((math.atan2(c.z, c.x) / math.tau + 1) * 8) % 2 else b)
    nv = []
    for j in range(6):
        for i in range(7):
            u, v = i / 6, j / 5
            nv.append((-1.62 - .1 * math.sin(v * math.pi), 1.35 - v * 1.4 + .08 * math.sin(u * 9), 12.6 + u * 1.8 + .1 * math.sin(v * 5)))
    nf = [(j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1, (j + 1) * 7 + i) for j in range(5) for i in range(6)]
    netc = lambda c, b: mixc(b, hexc('3a3020'), .5 if ((c.y * 6) % 1 < .25) or ((c.z * 6) % 1 < .25) else 0)
    m.poly(nv, nf, '8a7a5a', 'Cloth', recalc=False, vary=0, colorfn=netc)
    m.poly(nv, [f[::-1] for f in nf], '8a7a5a', 'Cloth', recalc=False, vary=0, colorfn=netc)
    for j in range(4): blob(m, .06, 'e8b040', 'Plastic', (-1.66, .1 + j * .02, 12.8 + j * .45), seg=6)
    return m


# ---- inland landmarks ------------------------------------------------------------------------------------------------
def tesla_coil(p, at, k=1.0, glow=None):
    x, y, z = at
    p.box((1.0 * k, .5 * k, 1.0 * k), '4a4e58', 'Metal', (x, y + .25 * k, z), bevel=.04 * k)
    p.lathe([(.35, 0), (.3, .1), (.22, .2), (.22, 2.4), (.12, 2.6)], '2b2d35', 'Metal', (x, y + .5 * k, z), seg=10, exact=True, scale=(k, k, k))
    for j in range(10): p.torus(.25 * k, .03 * k, COPPER, 'Metal', (x, y + (.8 + j * .16) * k, z), seg=12, rs=4, exact=True)
    p.torus(.55 * k, .2 * k, 'c8ced6', 'Metal', (x, y + 3.2 * k, z), seg=18, rs=8, exact=True)
    with keep_rng(p):      # L2: a top plate carries the toroid and the orb (both hung clear of the column)
        p.lathe([(.1, 3.05), (.12, 3.1), (.42, 3.16), (.42, 3.24), (.2, 3.36), (0, 3.38)], 'c8ced6', 'Metal', (x, y, z), seg=18, exact=True, scale=(k, k, k))
    g = glow or p
    blob(g, .15 * k, VOLTL, 'Emit', (x, y + 3.5 * k, z), seg=8, vary=0)
    r = random.Random(int(x * 10))
    for a in range(4):
        aa = a * 1.57 + .4
        pts = [(x + math.cos(aa) * .1 * k, y + 3.5 * k, z + math.sin(aa) * .1 * k)]      # L2: out of the orb (started 5 cm off it)
        for j in range(4): pts.append((x + math.cos(aa) * (.5 + j * .3) * k + r.uniform(-.1, .1), y + (3.6 + r.uniform(-.2, .3)) * k, z + math.sin(aa) * (.5 + j * .3) * k + r.uniform(-.1, .1)))
        g.tube(pts, .025 * k, VOLT, 'Emit', 4, exact=True, vary=0)


def lab():
    """Professor Kohlrabi's lab: a stone observatory tower with a copper dome and telescope, a lean-to workshop and a
    Tesla coil on the roof. 13 x 9 m, door at the front (+Z). Glow is the coil's sparks and the workshop window."""
    m = Model('Lab', FOLDER, aodist=1.5, ao=.6)
    g = m.part('Glow', (0, 4, 0))
    r = random.Random(12)
    # tower
    TX, TZ = -3.0, -.5
    m.lathe([(3.4, 0), (3.4, .5), (3.2, .6), (3.0, 7.0), (3.25, 7.2), (3.25, 7.5), (0, 7.5)], 'b8ae98', 'Rock', (TX, 0, TZ), seg=18, exact=True,
            colorfn=lambda c, b: mixc(b, hexc('a49884'), .5 if int(c.y / .55) % 2 else 0))
    for k in range(26):
        a = r.uniform(0, math.tau); y = r.uniform(.6, 6.8)
        rr = 3.2 - (y / 7) * .2
        m.box((r.uniform(.4, .8), .4, .1), mixc(hexc('b8ae98'), hexc('8a8070'), r.random()), 'Rock', (TX + math.cos(a) * rr, y, TZ + math.sin(a) * rr), (0, 90 - math.degrees(a), 0), bevel=.03)
    m.lathe([(3.05, 0), (3.0, .8), (2.7, 1.9), (2.0, 2.8), (1.0, 3.3), (0, 3.45)], COPPER, 'Metal', (TX, 7.5, TZ), seg=20, exact=True,
            colorfn=lambda c, b: mixc(b, hexc(PATINA), max(0, min(.8, .3 + noise.noise(Vector((c.x * .8, c.y * .8, c.z * .8))) * .8))))
    for k in range(8):
        a = k / 8 * math.tau
        m.tube([(TX + math.cos(a) * 3.06, 7.5, TZ + math.sin(a) * 3.06), (TX + math.cos(a) * 2.75, 9.35, TZ + math.sin(a) * 2.75), (TX + math.cos(a) * 1.05, 10.8, TZ + math.sin(a) * 1.05)], .05, '8a5a2a', 'Metal', 5, curve=2, exact=True)
    m.box((1.3, 3.2, .3), '2b2d35', 'Metal', (TX + .1, 9.0, TZ + 1.95), (-40, 18, 0), bevel=.02)
    m.cyl(.45, 4.4, 'e8e0cc', 'Paint', matrix=M4((TX + .4, 9.8, TZ + 1.9), (-55, 18, 0)), seg=14, r2=.35)
    m.torus(.47, .06, BRASS, 'Metal', (M4((TX + .4, 9.8, TZ + 1.9), (-55, 18, 0)) @ Vector((0, 2.2, 0))).to_tuple(), (-55 + 90, 18, 0), seg=14, rs=4, exact=True)
    for y, a in ((2.6, 60), (5.2, 120), (5.2, 30)):
        aa = math.radians(a)
        window(m, M4((TX + math.cos(aa) * 3.12, y, TZ + math.sin(aa) * 3.12), (0, 90 - a, 0)), .7, 1.1, '5a3a22', (1, 2), depth=.12)
    # workshop lean-to
    WX0, WX1, WZ0, WZ1 = -.5, 6.5, -3.5, 3.5
    m.box((WX1 - WX0, .3, WZ1 - WZ0), 'a8a49a', 'Rock', ((WX0 + WX1) / 2, .15, 0), bevel=.03)
    for z, ry in ((WZ1, 0), (WZ0, 180)):
        clapboard(m, WX1 - WX0, 4.2, M4(((WX0 + WX1) / 2, .3, z), (0, ry, 0)), '7a5a3a', [(-1.0 if ry == 0 else 99, 0, 1.4, 2.4), (2.0 if ry == 0 else 99, 1.0, 2.2, 1.6)], seed=int(z), gable=None)
    clapboard(m, WZ1 - WZ0, 4.6, M4((WX1, .3, 0), (0, 90, 0)), '7a5a3a', [(0, 1.2, 1.4, 1.2)], seed=5)
    for x in (WX0, WX1):
        for z in (WZ0, WZ1): m.box((.25, 4.8, .25), '4a3020', 'Wood', (x, 2.4, z), bevel=.03)
    D = M4((WX0 + (WX1 - WX0) / 2 - 1.0, .3, WZ1 + .05))
    m.box((1.3, 2.3, .08), '2f6b55', 'Wood', matrix=D @ M4((0, 1.15, -.04)), bevel=.02)
    for y in (.5, 1.82): m.box((1.3, .1, .03), '4a3020', 'Wood', matrix=D @ M4((0, y, .012)), bevel=0)    # L2: on the door; the top one's edge off the KNOCK sign's
    window(g, M4(((WX0 + WX1) / 2 + 2.0, 1.3, WZ1 + .1)), 2.2, 1.6, '5a3a22', (3, 2), depth=.12, glass='bfe8ff', mat='Emit')
    window(m, M4((WX1 + .1, 1.5, 0), (0, 90, 0)), 1.4, 1.2, '5a3a22', (2, 2), depth=.12)
    m.box((1.8, .32, .06), CREAM, 'Paint', matrix=D @ M4((1.0, 2.75, .04)), bevel=.01)
    painted(m.parts[0], 'LABORATORY', .2, '2a1a12', D @ M4((1.0, 2.75, .0715)), jitter=.03)     # L2: on the board
    m.box((.7, .5, .04), 'f2c230', 'Paint', matrix=D @ M4((-.1, 1.6, .02)), bevel=.01)
    painted(m.parts[0], 'KNOCK', .14, INK, D @ M4((-.1, 1.6, .0415)), jitter=.08)
    ang = math.degrees(math.atan2(1.2, WZ1 - WZ0))
    for k in range(9):
        x = WX0 - .3 + (k + .5) * (WX1 - WX0 + .6) / 9
        corrugated(m, WZ1 - WZ0 + 1.0, (WX1 - WX0 + .6) / 9 * 1.06, M4((x, 5.2, 0), (0, 90, 0)) @ M4((0, 0, 0), (0, 0, 0)) @ M4((0, 0, 0), (0, 0, math.degrees(math.atan2(1.0, WZ1 - WZ0)))), TIN, rust=.6, seed=k)
    m.box((.5, 1.6, .5), '8a4030', 'Paint', (WX1 - 1.0, 5.8, -1.8), bevel=.03)
    m.cyl(.22, .4, '2b2d35', 'Metal', (WX1 - 1.0, 6.7, -1.8), seg=10)
    # roof coil and gadgets
    tesla_coil(m.parts[0], (1.6, 5.15, 0), .8, g)
    m.tube([(1.6, 5.6, .4), (0, 6.5, .8), (TX + 2.6, 7.2, TZ + .8)], .05, '2b2d35', 'Rubber', 6, curve=3, exact=True)
    m.lathe([(0, 0), (.9, .25), (1.2, .5)], 'b8bec8', 'Metal', (TX - 1.2, 7.5 + 3.3, TZ - .2), (30, 40, 0), seg=14, exact=True) if False else None
    for k in range(3):
        x = 4.0 + k * .9
        m.lathe([(.25, 0), (.28, .3), (.26, .7), (0, .72)], ('5a8a3a', '8a3a3a', '3a5a8a')[k], 'Metal', (x, 0, WZ1 + .6), seg=10, exact=True)    # L2: on the ground (stood 30 cm up in the air)
    m.box((1.8, .9, .8), '6b4527', 'Wood', (-4.0, .45, 3.6), bevel=.03)
    for k in range(4): m.lathe([(.07, 0), (.08, .2), (.03, .3), (.03, .38)], ('8affb0', 'ff8ad0', 'ffe07a', '8ad8ff')[k], 'Glass', (-4.6 + k * .4, .9, 3.6), seg=8, exact=True)
    return m


def base_camp():
    """Sven's base camp: three tents, a campfire (Fire part: emissive flames, pivot at the fire), log seats, a pot,
    skis and a flag. About 12 m across; the fire is at (0, 0, 1.5)."""
    m = Model('BaseCamp', FOLDER, aodist=.8)
    r = random.Random(5)
    for k, (x, z, yaw, c, L) in enumerate(((-4.2, -2.4, 25, 'e86a2a', 3.0), (0.5, -4.0, -5, 'f2c230', 3.4), (4.6, -1.8, -35, 'e8402a', 2.6))):
        T = M4((x, 0, z), (0, yaw, 0))
        H, W = 1.7, 1.5
        cc = hexc(c)
        nu, nv = 6, 4
        for sx in (-1, 1):
            vs = []
            for j in range(nv + 1):
                for i in range(nu + 1):
                    u, v = i / nu, j / nv
                    zz = -L / 2 + L * u
                    sag = .12 * math.sin(u * math.pi) * math.sin(v * math.pi)
                    y = H * (1 - v) - sag * .6
                    xx = sx * (W * v * (1 + .05 * math.sin(u * math.pi)) - sag * .5 + .02)
                    vs.append((T @ Vector((xx, max(0, y), zz * (1 + .04 * v)))).to_tuple())
            fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
            tc = lambda q, b, cc=cc: mixc(cc, (0, 0, 0), .18 * (1 - _sm((q.y) / 1.2)))
            m.poly(vs, fs if sx > 0 else [f[::-1] for f in fs], c, 'Cloth', recalc=False, vary=0, colorfn=tc)
            m.poly(vs, [f[::-1] for f in fs] if sx > 0 else fs, c, 'Cloth', recalc=False, vary=0, colorfn=tc)
            for zz in (-L / 2, 0, L / 2):
                g0 = T @ Vector((0, H, zz)); g1 = T @ Vector((sx * W * 1.9, 0, zz * 1.25))
                m.beam(g0.to_tuple(), g1.to_tuple(), .008, 'e8dcc0', 'Cloth', seg=3)
                m.beam(g1.to_tuple(), (g1 + Vector((0, .25, 0))).to_tuple(), .02, '8a909a', 'Metal', seg=4)
        card(m, [(T @ Vector(q)).to_tuple() for q in ((-W, 0, -L / 2), (W, 0, -L / 2), (0, H, -L / 2))], mixc(cc, (0, 0, 0), .2), 'Cloth')
        card(m, [(T @ Vector(q)).to_tuple() for q in ((0, 0, L / 2), (W, 0, L / 2), (0, H, L / 2))], mixc(cc, (1, 1, 1), .15), 'Cloth')
        card(m, [(T @ Vector(q)).to_tuple() for q in ((0, 0, L / 2), (-W, 0, L / 2), (-.35, H * .8, L / 2 + .85))], mixc(cc, (1, 1, 1), .15), 'Cloth')
        m.box((W * 2.2, .02, L + .4), '3a6a5a', 'Cloth', matrix=T @ M4((0, .01, .1)), bevel=0)
        m.beam((T @ Vector((0, H + .02, -L / 2 - .1))).to_tuple(), (T @ Vector((0, H + .02, L / 2 + .1))).to_tuple(), .025, '5a616d', 'Metal', seg=5)
        for zz in (-L / 2, L / 2): m.beam((T @ Vector((0, 0, zz))).to_tuple(), (T @ Vector((0, H + .15, zz))).to_tuple(), .025, '5a616d', 'Metal', seg=4)
        m.lathe([(0, -.3), (.16, -.28), (.2, .2), (.18, .3), (0, .32)], ('3a6ab0', '6a3a8a', '2f8a5a')[k], 'Cloth', (T @ Vector((-.3, .18, .2))).to_tuple(), (90, yaw + 90, 0), seg=8, exact=True, scale=(1, 2.2, .6))
    for k in range(9):
        a = k / 9 * math.tau
        m.rock((.4, .25, .35), '8a8e94', (math.cos(a) * .7, .08, 1.5 + math.sin(a) * .7), (0, k * 40, 0), seed=500 + k, sub=2, bevel=0, cuts=7)
    for a in (0, 1.2, 2.4):
        m.cyl(.07, 1.1, '5a3a22', 'Wood', (math.cos(a) * .15, .18, 1.5 + math.sin(a) * .15), (90, math.degrees(a), 0), seg=6)
    for k in range(3):
        a = k / 3 * math.tau + .5
        m.beam((math.cos(a) * .8, 0, 1.5 + math.sin(a) * .8), (0, 1.5, 1.5), .03, '5a3a22', 'Wood', seg=4)
    m.lathe([(.2, 0), (.26, .1), (.26, .3), (.24, .34), (0, .34)], '2b2d35', 'Metal', (0, .85, 1.5), seg=10, exact=True)
    m.tube([(0, 1.5, 1.5), (0, 1.2, 1.5)], .008, '2b2d35', 'Metal', 4, exact=True)
    for k, a in enumerate((.3, 2.0, 3.8)):
        m.cyl(.22, 1.6, mixc(hexc('6b4527'), hexc('8a5a32'), k / 3), 'Bark', (math.cos(a) * 2.0, .22, 1.5 + math.sin(a) * 2.0), (90, math.degrees(a) + 90, 0), seg=8)
    f = m.part('Fire', (0, .2, 1.5))
    for k in range(5):
        a = k / 5 * math.tau
        f.lathe([(0, 0), (.12, .08), (.1, .3), (.04, .55), (0, .7)], ('ff9a2a', 'ffcf4a', 'ff6a2a')[k % 3], 'Emit', (math.cos(a) * .12, .15, 1.5 + math.sin(a) * .12), (math.cos(a) * 12, 0, math.sin(a) * 12), seg=6, exact=True, vary=0)
    f.lathe([(0, 0), (.14, .1), (.1, .45), (0, .95)], 'fff0a0', 'Emit', (0, .15, 1.5), seg=6, exact=True, vary=0)
    for sx in (-.15, .15): m.box((.08, 1.7, .03), ('3a7ae0', 'e0302a')[sx > 0], 'Plastic', (-2.6 + sx, .85, 1.6), (8, 10, 0), bevel=.01)
    m.tube([(3.0, 0, 2.0), (3.0, 3.2, 2.0)], .03, '8d949c', 'Metal', 4, exact=True)
    card(m, [(3.0, 3.1, 2.0), (3.0, 2.5, 2.0), (2.0, 2.75, 2.1)], 'e8402a', 'Cloth')
    for k in range(3): m.box((.6, .45, .4), ('3a6ab0', '5a7a3a', 'c8302a')[k], 'Cloth', (2.0 + k * .2, .22 + k * .02, -4.0 + k * .5), (0, k * 20, 0), bevel=.08)
    return m


def geyser():
    """Rocky vent with a mineral crust ring, 5 m across. The spout is an effect at (0, 0.3, 0)."""
    m = Model('Geyser', FOLDER, aodist=.8)
    r = random.Random(3)
    for k in range(4):
        rr = 2.6 - k * .5
        m.lathe([(rr + .2, 0), (rr + .1, .15), (rr - .1, .2), (rr - .3, .16), (rr - .45, .08)], mixc(hexc('e8d8b0'), hexc('d87a3a'), k / 4), 'Rock', (0, k * .13, 0), seg=20, exact=True,   # L2: each terrace tucks under the next (they stood 1-2 cm apart)
                colorfn=lambda c, b: mixc(b, hexc('f6efe0'), max(0, noise.noise(Vector((c.x * 2, c.z * 2, 1))) * .8)))
    for k in range(8):
        a = k / 8 * math.tau + r.uniform(-.2, .2)
        m.rock((r.uniform(.6, 1.1), r.uniform(.5, .9), r.uniform(.5, .9)), mixc(hexc('a04a2a'), hexc('7a3a2a'), r.random()), (math.cos(a) * 2.8, .2, math.sin(a) * 2.8), (0, r.uniform(0, 360), 0), seed=600 + k, sub=2, bevel=.02, cuts=10)
    m.lathe([(.75, .55), (.5, .62), (.35, .3), (.3, -.5), (0, -.5)], '2a1e1a', 'Rock', seg=14, exact=True)
    m.torus(.72, .12, 'f6efe0', 'Rock', (0, .58, 0), seg=14, rs=5, exact=True)
    m.lathe([(1.0, .5), (.92, .52), (.75, .58)], 'e8c070', 'Rock', seg=16, exact=True)
    return m


def waterfall():
    """Cliff 18 m wide, 14 m high and 7 m deep, with a 4 m x 4 m passage through it at ground level (centred on x 0, from
    z +3.5 to -3.5). Water is the falling sheet in front of the passage (Water2), splashing into a pool at the foot."""
    m = Model('Waterfall', FOLDER, aodist=2.5, ao=.6)
    r = random.Random(14)
    STRATA = ('9a8e7e', '8a8070', 'a89a84', '7e766c', '948a7a', '86806f')
    # layered strata: wide, shallow slabs that step back as they rise, each row a warmer or cooler band
    y, row = 0.0, 0
    while y < 13.4:
        hh = r.uniform(1.8, 2.7) if y > 4 else r.uniform(1.4, 2.1)
        hh = min(hh, 14.2 - y)
        back = -.12 * row + (.35 if row % 2 else -.25) + r.uniform(-.15, .15)
        x = -9.2
        while x < 9.2:
            w = r.uniform(4.2, 7.5)
            if y < 4.3 and x < 2.1 and x + w > -2.1:      # leave the passage clear: split the slab round it
                if x < -2.1: w = -2.1 - x
                else: x, w = 2.1, max(1.2, w - (2.1 - x))
            if w < .6: x += w; continue
            cx = x + w / 2
            depth = r.uniform(6.4, 7.6) - abs(cx) * .05
            top = y + hh > 13.0
            col = mixc(hexc(STRATA[row % len(STRATA)]), hexc('6a665e'), r.uniform(0, .25))
            m.rock((w + .9, hh + .5, depth), col, (cx, y + hh / 2, back - .3), (r.uniform(-1.5, 1.5), r.uniform(-5, 5), r.uniform(-2.5, 2.5)),
                   seed=700 + row * 17 + int(x * 3), boxy=.9, bevel=.04, cuts=14, keep=.9, sub=3, dissolve=14, mat='RockMoss' if top or r.random() < .2 else 'Rock')
            x += w
        y += hh * .92
        row += 1
    # rounded shoulders so the silhouette isn't a block
    for sx in (-1, 1):
        for k in range(3):
            m.rock((r.uniform(3, 4.5), r.uniform(4, 7), r.uniform(5, 6.5)), mixc(hexc(STRATA[k]), hexc('6a665e'), .2), (sx * (8.6 + k * .4), 2 + k * 3.6, -.6 - k * .4), (0, r.uniform(-10, 10), sx * r.uniform(4, 9)),
                   seed=760 + k + (sx > 0) * 5, boxy=.7, bevel=.06, cuts=12, sub=2, mat='RockMoss' if k == 2 else 'Rock')
    # the passage: dark walls, a big lintel slab, a worn floor
    for sx in (-1, 1):
        m.box((.6, 4.2, 7.2), '4a4640', 'Rock', (sx * 2.3, 2.1, 0), bevel=.05, colorfn=lambda c, b: mixc(b, hexc('2a2824'), .4 * _sm(-c.z / 3)))
    m.box((4.6, .4, 7.2), '3a3632', 'Rock', (0, 4.3, 0), bevel=0)
    m.rock((5.6, 1.3, 2.2), '7e766c', (0, 4.75, 3.2), (0, 0, 2), seed=781, boxy=.9, bevel=.06, keep=.9, cuts=8, sub=2)
    m.box((4.0, .06, 7.2), '5a544c', 'Rock', (0, .03, 0), bevel=0, colorfn=lambda c, b: mixc(b, hexc('7a7064'), .5 * _sm(1 - abs(c.x) / 1.2)))
    # mossy ledges, ferns and hanging vines on the face
    ledges = [(-6.2, 4.6), (5.4, 5.0), (-3.6, 8.6), (6.6, 9.4), (-7.0, 11.6), (3.2, 12.4)]
    for k, (lx, ly) in enumerate(ledges):
        m.rock((r.uniform(2.4, 3.4), .55, 1.5), '6a7a4a', (lx, ly - .05, 3.3 - ly * .02), (0, r.uniform(-6, 6), r.uniform(-4, 4)), seed=840 + k, boxy=.9, bevel=.05, cuts=8, keep=.9, sub=2, mat='RockMoss')
        for j in range(4):
            a = r.uniform(-1, 1)
            q = Vector((lx + a * 1.1, ly + .15, 3.6 - ly * .02))
            for f in range(5):
                ang = (f - 2) * .5
                tipq = q + Vector((math.sin(ang) * .6, .35 + .15 * math.cos(ang), .35))
                card(m, [q.to_tuple(), (q + Vector((math.sin(ang) * .3 - .08, .3, .15))).to_tuple(), tipq.to_tuple(), (q + Vector((math.sin(ang) * .3 + .08, .25, .2))).to_tuple()],
                     mixc(hexc('3f7a2a'), hexc('7ab84a'), r.random()), 'Leafy')
        for j in range(r.randint(2, 3)):
            vx = lx + r.uniform(-1.0, 1.0)
            L = r.uniform(1.6, 3.4)
            pts = [(vx + math.sin(i * .9 + k) * .15, ly - L * i / 6, 3.75 - ly * .02 + .1 * math.sin(i)) for i in range(7)]
            m.tube(pts, .035, '3a6a2a', 'Leafy', 5, exact=True)
            for i in range(1, 7):
                blob(m, r.uniform(.1, .16), mixc(hexc('2f6a26'), hexc('6aa84a'), r.random()), 'Leafy', pts[i], scale=(1.2, .8, .8), seg=6)
    # bushes along the top (foliage cards in their own part, so the leaf normals don't touch the rock)
    fol = m.part('Foliage')
    bl = []
    for k in range(9):
        bx = -8 + k * 2.0 + r.uniform(-.5, .5)
        if abs(bx) < 2.6: continue
        bl.append(((bx, 14.6 + r.uniform(0, .5), r.uniform(-1.5, 2.0)), r.uniform(1.0, 1.5)))
    fol.cards(bl, 220, .9, '2d7a1e', '8ad034', seed=31)
    weather(m, h=1.2, dark=.3, dirt=.12, freq=.35, moss='4a6a32', mossh=1.0, streaks=.12, seed=11, parts=[m.parts[0]])
    # wet rock: darker and glossy where the spray reaches (beside the fall, under the runnels, round the pool)
    LEDGE_RUNS = ((-6.2, 4.6), (6.6, 9.4))

    def wetness(c):
        w = _sm((4.6 - abs(c.x)) / 2.2) * _sm((c.z - 1.2) / 1.5) * (1 - _sm((c.y - 14.6) / .6))
        for lx, ly in LEDGE_RUNS:
            w = max(w, _sm((1.0 - abs(c.x - lx - .4)) / .7) * _sm((ly + .3 - c.y) / .5) * _sm((c.z - 2.4) / 1.0))
        w = max(w, _sm((1.6 - c.y) / .9) * _sm((c.z - 3.6) / 1.2))       # round the pool
        return min(1.0, w)
    rp = m.parts[0]
    wet_i = rp._mat('RockWet')
    for f in rp.bm.faces:
        if rp.mats[f.material_index] not in ('Rock', 'RockMoss'): continue
        if wetness(f.calc_center_median()) > .45: f.material_index = wet_i
        for l in f.loops:
            k = wetness(l.vert.co)
            if k > 0:
                c = l[rp.col]
                d = mixc((c[0], c[1], c[2]), hexc('343a34'), .42 * k)
                l[rp.col] = (*d, c[3])

    # ---- the water ---------------------------------------------------------------------------------------------
    # Falls use WaterFall (Flow shader, kind 1): UV x = width code (whole metres) + 0..1 across, UV y = metres from the
    # lip, so the streaks run down the curve. Glassy at the lip, whiter as it falls, white where it lands.
    w = m.part('Water', (0, 7, 4.0))
    FALLC = ('6fbcd6', 'b8e2f0', 'dcf2fa', 'ffffff')

    def fall_col(k):                                      # 0 at the lip .. 1 at the foot
        if k < .3: return mixc(hexc(FALLC[0]), hexc(FALLC[1]), k / .3)
        if k < .8: return mixc(hexc(FALLC[1]), hexc(FALLC[2]), (k - .3) / .5)
        return mixc(hexc(FALLC[2]), hexc(FALLC[3]), (k - .8) / .2)

    def sheet(path, hw, nx, code, dz=0.0, bulge=.25, wob=.08, both=True, y0=0.0, top_white=0.0, foot=1.6):
        """A falling ribbon along path [(y, z)] (centre line in the YZ plane), half width hw(t) at t 0..1."""
        L = [0.0]
        for (y1, z1), (y2, z2) in zip(path, path[1:]): L.append(L[-1] + math.hypot(y2 - y1, z2 - z1))
        vs, uv, cs, fs = [], [], [], []
        for j, (yy, zz) in enumerate(path):
            t = j / (len(path) - 1)
            hx = hw(t)
            # the normal of the path in YZ, so the sheet can be pushed forward (layers) and bulge in the middle
            ya, za = path[max(0, j - 1)]; yb, zb = path[min(len(path) - 1, j + 1)]
            ty, tz = yb - ya, zb - za; tl = math.hypot(ty, tz) or 1
            ny, nz = -tz / tl, ty / tl
            if nz < 0: ny, nz = -ny, -nz
            for i in range(nx + 1):
                u = i / nx
                off = dz + bulge * math.sin(u * math.pi) + wob * math.sin(u * 7.3 + t * 9) * t
                vs.append((-hx + 2 * hx * u, yy + ny * off, zz + nz * off))
                uv.append((code + u * .999, L[j] + y0))
                k = L[j] / L[-1]
                cs.append(mixc(fall_col(k), hexc('ffffff'), max(top_white * (1 - k * 4), _sm((L[j] - (L[-1] - foot)) / foot) * .9)))
        for j in range(len(path) - 1):
            for i in range(nx):
                a_ = j * (nx + 1) + i
                fs.append((a_, a_ + 1, a_ + nx + 2, a_ + nx + 1))
        cmap = {}
        for q, v in enumerate(vs): cmap[tuple(round(x, 5) for x in v)] = cs[q]
        cf = lambda c, b: cmap.get(tuple(round(x, 5) for x in c), b)
        w.poly(vs, fs, 'ffffff', 'WaterFall', recalc=False, vary=0, uvl=uv, colorfn=cf)
        if both: w.poly(vs, [f_[::-1] for f_ in fs], 'ffffff', 'WaterFall', recalc=False, vary=0, uvl=uv, colorfn=cf)

    def arc(y0, z0, y1, vz, flat=0.0, n=22):
        """Water leaving a lip at (y0, z0) with forward speed vz: a parabola down to y1, after a flat run-in."""
        pts = []
        if flat > 0:
            for k in range(4): pts.append((y0 + .02 * (3 - k) / 3, z0 - flat + flat * k / 4))
        T = math.sqrt(2 * (y0 - y1) / 9.81)
        for k in range(n + 1):
            tt = T * (k / n) ** .85
            pts.append((y0 - 4.905 * tt * tt, z0 + vz * tt))
        return pts
    # the main drop: a flat run over the top, a glassy tongue over the lip, then a curtain that widens as it falls;
    # a second, wider and lacier veil rides just in front of it
    main = arc(14.38, 3.05, .95, 1.25, flat=1.6, n=24)
    sheet(main, lambda t: 2.15 + .75 * t ** 1.3, 14, 5, bulge=.22, wob=.10, foot=1.0)
    veil = arc(14.2, 3.1, 1.0, 1.4, n=20)
    sheet(veil, lambda t: 2.4 + .95 * t ** 1.2, 12, 6, dz=.16, bulge=.3, wob=.16, y0=7.3, foot=1.3)
    # two thin runnels from the ledges, each landing in a little splash
    for lx, ly in LEDGE_RUNS:
        gy = 1.0 if lx < 0 else .5
        r_ = [(ly + .14, 3.55), (ly + .12, 3.85)] + arc(ly + .1, 4.0, gy, .75, n=12)[1:]
        x0 = lx + .4
        before = len(w.bm.verts)
        sheet(r_, lambda t: .2 + .16 * t, 3, 1, bulge=.05, wob=.04, foot=.8)        # built on x 0, then moved over
        bmesh.ops.translate(w.bm, verts=list(w.bm.verts)[before:], vec=Vector((x0, 0, 0)))
        for k in range(3):
            blob(w, r.uniform(.22, .34), 'ffffff', 'WaterFoam', (x0 + (k - 1) * .25, gy + .05, r_[-1][1] + (k % 2) * .15), scale=(1.3, .5, 1.1), seg=10)
    # white water where the curtain lands: a few heaving boils along the impact line, low in the water with the pool
    # showing between them (lane S: was a solid bank of 26 that read as a white blowout from 7 m; the pool's own rings
    # and drifting foam, Flow.shader, carry the churn outward)
    land_z = main[-1][1]
    for k in range(8):
        x = -2.9 + k * .83 + r.uniform(-.18, .18)
        blob(w, r.uniform(.36, .55), 'ffffff', 'WaterFoam', (x, .73 + r.uniform(0, .1), land_z + r.uniform(-.3, .3)), scale=(1.25, .48, 1.0), seg=12)
    for _ in range(50): r.random()                     # keep the random stream: the rim stones below stay where they were
    # the plunge pool: rings and drifting foam spread from where the curtain lands (its part's origin), and a lip of
    # stones holds it up where the ground falls away towards the stream; it spills over them into the stream's head
    PY = .74
    pool = m.part('Pool', (0, PY, land_z))
    pool.lathe([(0, 0), (1.5, 0), (3.0, 0), (3.9, -.01)], '3f8995', 'Pool', (.1, PY, 6.55), seg=28, exact=True, scale=(1.0, 1, .58))
    spill = [(PY + .02, 3.45), (PY, 3.8)] + [(PY - .52 * (k / 6) ** 1.6, 3.8 + 1.05 * k / 6) for k in range(1, 7)]
    # (the spill runs along +X, down the stream's way: built as a fall in YZ, then turned a quarter round)
    before = len(w.bm.verts)
    sheet(spill, lambda t: .55 + .1 * t, 4, 1, bulge=.04, wob=.03, foot=.5)
    vv = list(w.bm.verts)[before:]
    bmesh.ops.rotate(w.bm, verts=vv, cent=Vector((0, 0, 0)), matrix=Matrix.Rotation(math.radians(90), 3, 'Y'))
    bmesh.ops.translate(w.bm, verts=vv, vec=Vector((0, 0, 5.65)))
    for k in range(3): blob(w, .3, 'ffffff', 'WaterFoam', (4.8 + k * .18, .24, 5.45 + k * .2), scale=(1.2, .45, 1), seg=10)
    # pool rim: big wet stones where the ground drops away to the right, low ones elsewhere
    for k in range(15):
        a = -.35 + k / 14 * (math.pi + .7) + r.uniform(-.06, .06)
        rx, rz = .1 + math.cos(a) * 4.1, 6.55 + math.sin(a) * 2.45
        if 2.8 < rx < 5.0 and 4.5 < rz < 6.8: continue                # the spillway
        big = rx > 2.0 and rz < 8.4                                    # tall only where the ground falls away
        sy = r.uniform(.9, 1.3) if big else r.uniform(.5, .8)
        m.rock((r.uniform(1.0, 1.7), sy, r.uniform(.9, 1.4)), mixc(hexc('5e5a52'), hexc('46423a'), r.random() * .7), (rx, PY + .1 - sy * .32, rz), (0, r.uniform(0, 360), 0),
               seed=800 + k, sub=2, bevel=.04, cuts=10, mat='RockWet')
    for sz in (4.8, 6.5):                                             # the spillway's cheeks and its step
        m.rock((1.1, 1.2, .8), '4a4c44', (4.15, .3, sz), (0, r.uniform(0, 90), 0), seed=830 + int(sz * 3), sub=2, bevel=.04, cuts=10, mat='RockWet')
    m.rock((1.2, .5, 1.1), '4a4c44', (4.1, .05, 5.65), (0, 20, 0), seed=835, sub=2, bevel=.04, cuts=10, mat='RockWet', boxy=.9)
    return m


# ---- orchard, canyon and odds and ends ---------------------------------------------------------------------------------
def cider_press():
    """Wooden screw press, 2.4 m, with a basket of apples, a trough and a barrel."""
    m = Model('CiderPress', FOLDER, aodist=.6)
    r = random.Random(2)
    m.box((2.0, .3, 1.2), WOODD, 'Wood', (0, .15, 0), bevel=.03)
    m.box((1.6, .12, 1.0), WOOD, 'Wood', (0, .36, 0), bevel=.02)
    for sx in (-1, 1): m.box((.22, 2.4, .25), WOODD, 'Wood', (sx * .85, 1.35, 0), bevel=.03)
    m.box((2.1, .3, .3), WOODD, 'Wood', (0, 2.45, 0), bevel=.03)
    pts = [(math.cos(t) * .09, 1.3 + t * .06, math.sin(t) * .09) for t in [i * .5 for i in range(36)]]
    m.tube(pts, .045, '6a717d', 'Metal', 5, exact=True)
    m.cyl(.07, 1.2, '6a717d', 'Metal', (0, 1.95, 0), seg=8)
    m.beam((-.9, 2.75, 0), (.9, 2.75, 0), .05, WOODL, 'Wood', seg=6)
    m.cyl(.16, .3, '6a717d', 'Metal', (0, 2.75, 0), seg=10)
    m.cyl(.5, .12, WOODL, 'Wood', (0, 1.3, 0), seg=14)
    for k in range(16):
        a = k / 16 * math.tau
        m.box((.08, .75, .05), WOODL, 'Wood', (math.cos(a) * .5, .8, math.sin(a) * .5), (0, 90 - math.degrees(a), 0), bevel=.01, vary=.1)
    for y in (.6, 1.05): m.torus(.53, .02, STEELD, 'Metal', (0, y, 0), seg=16, rs=4, exact=True)
    for k in range(12): blob(m, .07, r.choice(('d8342c', 'e8503a', '8ac040')), 'Glaze', (r.uniform(-.35, .35), 1.2 + r.uniform(0, .1), r.uniform(-.35, .35)), seg=8)
    m.box((.4, .1, .5), WOOD, 'Wood', (0, .38, .75), (-10, 0, 0), bevel=.01)
    m.box((.8, .3, .5), WOODD, 'Wood', (0, .15, 1.15), bevel=.02)
    m.box((.7, .02, .4), 'e8b04a', 'Glaze', (0, .295, 1.15), bevel=0)      # L2: proud of the tray (its top was flush: z-fight)
    m.lathe([(.33, 0), (.37, .2), (.4, .45), (.37, .7), (.33, .9), (0, .9)], WOOD, 'Wood', (1.6, 0, .5), seg=12, exact=True)
    for y in (.15, .75): m.torus(.355, .02, STEELD, 'Metal', (1.6, y, .5), seg=12, rs=4, exact=True)
    produce_crate(m, (-1.5, 0, .7), 'apple', rot=20, seed=3)
    return m


def beehive():
    """Tiered white beehive on legs, 1.3 m, with a few bees."""
    m = Model('Beehive', FOLDER, aodist=.3)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.06, .4, .06), WOOD, 'Wood', (sx * .25, .2, sz * .25), (sz * 6, 0, -sx * 6), bevel=.01)
    m.box((.66, .06, .66), WHITE, 'Wood', (0, .42, 0), bevel=.01)
    m.box((.12, .03, .1), WOOD, 'Wood', (0, .44, .36), bevel=0)
    for k in range(4):
        y = .5 + k * .2
        m.box((.62, .2, .62), WHITE, 'Wood', (0, y + .1, 0), bevel=.015, taper=(1.05, 1.05) if False else None)
        m.box((.68, .03, .68), 'e4ddc8', 'Wood', (0, y + .02, 0), bevel=.005)
    m.box((.1, .02, .015), '2a1a12', 'Wood', (0, .55, .32), bevel=0)
    m.lathe([(.55, 0), (.55, .04), (0, .3)], WHITE, 'Wood', (0, 1.32, 0), seg=4, smooth=False, rot=(0, 45, 0))
    m.box((.8, .03, .8), 'e4ddc8', 'Wood', (0, 1.31, 0), bevel=.005)
    r = random.Random(4)
    for k in range(5):
        p0 = (r.uniform(-.5, .5), r.uniform(.6, 1.6), r.uniform(.3, .7))
        blob(m, .025, 'f2c230', 'Paint', p0, scale=(1, .8, 1.4), seg=6, colorfn=lambda c, b, y=p0[2]: hexc('2a1a12') if int((c.z - y) * 80) % 2 else b)
        card(m, [(p0[0], p0[1] + .02, p0[2]), (p0[0] + .04, p0[1] + .05, p0[2] - .01), (p0[0] - .04, p0[1] + .05, p0[2] - .01)], 'e8f4ff', 'Glass')
    return m


def ladder():
    """Wooden ladder, 3.6 m, standing upright on y 0 (lean it with the placement)."""
    m = Model('Ladder', FOLDER, aodist=.2)
    for sx in (-1, 1): m.box((.07, 3.6, .09), WOODL, 'Wood', (sx * .22, 1.8, 0), bevel=.012, grain=1)
    for k in range(12): m.cyl(.025, .48, WOOD, 'Wood', (0, .25 + k * .29, 0), (0, 0, 90), seg=6)
    return m


def rope_bridge():
    """10 m rope bridge from x -5 to 5 (deck y 0 at the ends, sagging 0.6 m), posts at both ends."""
    m = Model('RopeBridge', FOLDER, aodist=.5)
    r = random.Random(6)
    sag = lambda x: -.6 * (1 - (x / 5) ** 2)
    n = 30
    for k in range(n):
        x = -4.8 + k * 9.6 / (n - 1)
        if k == 17: continue
        m.plank((.26, .05, 1.2 + r.uniform(-.08, .08)), mixc(hexc('a8804c'), hexc('7a5a3a'), r.random()), (x, sag(x), r.uniform(-.04, .04)), (r.uniform(-3, 3), r.uniform(-4, 4), math.degrees(math.atan(1.2 * x / 25))), bevel=.008)
    for sz in (-1, 1):
        m.tube([(-5.2, -.02, sz * .64)] + [(x, sag(x) - .02, sz * .55) for x in [-5 + i * .5 for i in range(21)]] + [(5.2, -.02, sz * .64)], .025, 'b89a5a', 'Cloth', 4, exact=True)   # L2: tied to the posts
        m.tube([(-5.2, 1.0, sz * .68)] + [(x, sag(x) * .7 + 1.0, sz * .65) for x in [-5 + i * .5 for i in range(21)]] + [(5.2, 1.0, sz * .68)], .03, 'b89a5a', 'Cloth', 4, exact=True)  # (they stopped 8 cm short)
        for i in range(1, 20):
            x = -5 + i * .5
            m.beam((x, sag(x), sz * .56), (x, sag(x) * .7 + 1.0, sz * .65), .01, 'b89a5a', 'Cloth', seg=3)
        for x in (-5.2, 5.2): m.cyl(.12, 1.8, '6b4527', 'Wood', (x, .5, sz * .7), seg=8)
    return m


def minecart2():
    """Red ore cart on a stub of rail, loaded with golden beets. 1.8 m long, along Z."""
    m = Model('MineCart2', FOLDER, aodist=.5)
    r = random.Random(7)
    for k in range(4): m.box((1.4, .1, .22), WOODD, 'Wood', (0, .05, -.9 + k * .6), bevel=.02)
    for sx in (-1, 1): m.box((.08, .1, 2.4), '7c8490', 'Metal', (sx * .5, .15, 0), bevel=.015)
    m.box((1.2, .75, 1.6), 'b5342c', 'Metal', (0, .8, 0), bevel=.06, taper=1.12)
    m.box((1.1, .05, 1.5), '3a2a1c', 'Wood', (0, 1.1, 0), bevel=0)
    for y in (.5, 1.12):
        for sx in (-1, 1): m.box((.06, .08, 1.8 if y > 1 else 1.62), '3f444e', 'Metal', (sx * (.67 if y > 1 else .61), y, 0), bevel=.015)
        for sz in (-1, 1): m.box((1.36 if y > 1 else 1.24, .08, .06), '3f444e', 'Metal', (0, y, sz * (.9 if y > 1 else .81)), bevel=.015)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.lathe([(0, -.05), (.2, -.05), (.22, -.03), (.22, .0), (.18, .01), (.18, .06), (0, .06)], '3f444e', 'Metal', (sx * .5, .4, sz * .55), (0, 0, 90 * sx), seg=12, exact=True)
            blob(m, .04, BRASS, 'Metal', (sx * .58, .4, sz * .55), seg=6)
        for k in range(4): blob(m, .02, '2b2d35', 'Metal', (sx * (.61 + (.65 + (k % 2) * .3 - .425) * .096), .65 + (k % 2) * .3, -.5 + (k // 2)), seg=5)    # L2: on the tapered side
    for k in range(14):
        beets.bulb(m, 8, pos=(r.uniform(-.42, .42), 1.18 + r.uniform(0, .12), r.uniform(-.6, .6)), rot=(r.uniform(40, 130), r.uniform(0, 360), 0), scale=(.95,) * 3, mat='Metal', exact=True, fn=lambda c, b: mixc(hexc('c8902a'), hexc('f6d36a'), max(0, min(1, (c.y + .2) * 3))))
    return m


def tesla_coil_model():
    """Free-standing Tesla coil, 3.7 m. Glow is the spark ball and its arcs."""
    m = Model('TeslaCoil', FOLDER, aodist=.6)
    g = m.part('Glow', (0, 3.5, 0))
    tesla_coil(m.parts[0], (0, 0, 0), 1.0, g)
    for sx in (-1, 1): warning(m, M4((0, .1, .51)), .35) if sx > 0 else None
    return m


def cable():
    """A power line span: two sagging wires from x -6 to 6 at y 0 (0.5 m apart in z), sagging 1.0 m."""
    m = Model('Cable', FOLDER, ao=0)
    for z in (-.25, .25):
        m.tube([(-6 + i * .5, -1.0 * (1 - ((-6 + i * .5) / 6) ** 2), z) for i in range(25)], .025, '2b2d35', 'Rubber', 4, exact=True)
    return m


def power_pole():
    """Wooden utility pole, 8 m, crossarm at y 7.4. Wires tie on at (+-0.9, 7.65, 0) and (0, 7.9, 0)."""
    m = Model('PowerPole', FOLDER, aodist=.5)
    m.cyl(.16, 8.2, '6b5a42', 'Wood', (0, 4.1, 0), r2=.12, seg=10, colorfn=lambda c, b: mixc(b, hexc('4a3a2a'), .4) if c.y < .8 else b)
    m.box((2.2, .14, .14), '6b5a42', 'Wood', (0, 7.4, 0), bevel=.02)
    for sx in (-1, 1): m.beam((sx * .7, 7.33, 0), (0, 6.8, 0), .03, '5a616d', 'Metal', square=True)
    for x, y in ((-.9, 7.47), (.9, 7.47), (0, 8.2)):
        m.cyl(.015, .12, '5a616d', 'Metal', (x, y, 0), seg=4)
        m.lathe([(.05, 0), (.09, .03), (.08, .08), (.05, .1), (.07, .14), (.04, .18), (0, .205)], '6ab0a0', 'Glaze', (x, y - .005, 0), seg=10, exact=True)   # L2: seated, and capped
    m.lathe([(.3, 0), (.32, .1), (.32, .8), (.28, .85), (0, .86)], '8d949c', 'Metal', (0, 5.6, .45), seg=12, exact=True)
    m.box((.1, .5, .3), '5a616d', 'Metal', (0, 6.0, .2), bevel=.02)
    for k in range(8): m.cyl(.015, .25, '5a616d', 'Metal', (0, 2.0 + k * .45, 0), (0, k * 90, 90), seg=4)
    warning(m, M4((0, 2.4, .155)), .3)
    return m


def sign_post():
    """Finger post, 3 m. Arrow0-2 are blank boards (pointing +X from the post) that turn about the post; each board's face
    is 1.4 x 0.32 m, centred 0.85 m out from the post, so code can yaw it at a destination and print its name."""
    m = Model('SignPost', FOLDER, aodist=.3)
    m.box((.16, 3.1, .16), '6b4527', 'Wood', (0, 1.55, 0), bevel=.03)
    m.lathe([(0, 0), (.14, 0), (.14, .06), (.04, .2), (0, .225)], BEET, 'Paint', (0, 3.095, 0), seg=4, smooth=False, rot=(0, 45, 0))    # L2: a closed cap on the post (an open skirt beside it)
    m.rock((.6, .4, .6), STONE, (0, .1, 0), seed=3, sub=2, bevel=0, cuts=8)
    for k in range(3):
        y = 2.55 - k * .45
        a = m.part(f'Arrow{k}', (0, y, 0))
        a.prism([(.12, -.18), (1.4, -.18), (1.62, 0), (1.4, .18), (.12, .18)], .06, 'efe0c0', 'Wood', (0, y, 0), bevel=.012, vary=.06)
        a.prism([(.18, -.13), (1.37, -.13), (1.55, 0), (1.37, .13), (.18, .13)], .07, ('a3205a', '2f6b55', '3a6ab0')[k], 'Paint', (0, y, 0), bevel=0) if False else None
        for z in (-.0315, .0315): a.box((1.25, .025, .005), ('a3205a', '2f6b55', '3a6ab0')[k], 'Paint', (.78, y - .15, z), bevel=0)
        blob(a, .025, STEELD, 'Metal', (.2, y, .035), seg=5)
    return m


BUILDERS = {}


def builder(*names):
    def deco(f):
        for n in names: BUILDERS[n] = f
        return f
    return deco


for _i in range(3): builder(f'ThunderStone{_i}')(lambda _i=_i: thunder_stone(_i))
builder('VoltPylon')(volt_pylon)
builder('Beetaloo')(beetaloo)
builder('BigLever')(big_lever)
for _i in range(6): builder(f'StormBridge{_i}')(lambda _i=_i: storm_bridge(_i))
builder('WindTurbine')(wind_turbine)
builder('Windpump')(windpump)
builder('Lighthouse')(lighthouse)
builder('PirateShip')(pirate_ship)
builder('Docks')(docks)
builder('Lab')(lab)
builder('BaseCamp')(base_camp)
builder('Geyser')(geyser)
builder('Waterfall')(waterfall)
builder('CiderPress')(cider_press)
builder('Beehive')(beehive)
builder('Ladder')(ladder)
builder('RopeBridge')(rope_bridge)
builder('MineCart2')(minecart2)
builder('TeslaCoil')(tesla_coil_model)
builder('Cable')(cable)
builder('PowerPole')(power_pole)
builder('SignPost')(sign_post)


WEATHER = {
    'ThunderStone': dict(h=1.2, dark=.3, dirt=.12, freq=.8, moss='5f7a3a', mossh=1.1, streaks=.1),
    'VoltPylon': dict(h=1.2, dark=.25, dirt=.12, rust='7a4a2a', rusth=2.5, moss='5a6a3a', mossh=.4, streaks=.06),
    'BigLever': dict(h=.6, dark=.22, dirt=.12, rust='7a4a2a', rusth=.7),
    'StormBridge': dict(h=3.0, dark=.25, dirt=.14, freq=.6, rust='7a4a2a', rusth=1.5, moss='3f5a32', mossh=1.0, streaks=.1, y0=-12),
    'WindTurbine': dict(h=2.0, dark=.18, dirt=.06, freq=.3, moss='6a7a4a', mossh=.5, streaks=.05),
    'Windpump': dict(h=1.0, dark=.22, dirt=.12, rust='7a4a2a', rusth=6.0, moss='6a7a4a', mossh=.3),
    'Lighthouse': dict(h=2.4, dark=.25, dirt=.1, freq=.35, moss='4a6a3a', mossh=2.2, rust='7a4a2a', rusth=1.0, streaks=.12),
    'Docks': dict(h=2.5, dark=.3, dirt=.14, moss='3a5a32', mossh=1.6, rust='7a4a2a', rusth=1.5, y0=-3.0),
    'Lab': dict(h=1.2, dark=.25, dirt=.12, moss='5a7a3a', mossh=.7, rust='7a4a2a', rusth=1.0, streaks=.08),
    'BaseCamp': dict(h=.5, dark=.2, dirt=.12, moss='6a7a4a', mossh=.2),
    'Geyser': dict(h=.4, dark=.2, dirt=.15, freq=1.4),
    'CiderPress': dict(h=.6, dark=.22, dirt=.12, moss='5a7a3a', mossh=.3, rust='6a4a30', rusth=.6),
    'Beehive': dict(h=.5, dark=.2, dirt=.1, moss='6a7a4a', mossh=.3),
    'Ladder': dict(h=.6, dark=.2, dirt=.1, moss='5a7a3a', mossh=.4),
    'RopeBridge': dict(h=.5, dark=.1, dirt=.12, moss='5a7a3a', mossh=.3, y0=-.6),
    'MineCart2': dict(h=.6, dark=.25, dirt=.15, rust='6a3a22', rusth=.9),
    'TeslaCoil': dict(h=.6, dark=.22, dirt=.1, rust='6a4a30', rusth=.8),
    'PowerPole': dict(h=1.2, dark=.25, dirt=.1, moss='5a6a3a', mossh=.6),
    'SignPost': dict(h=.6, dark=.2, dirt=.1, moss='5a7a3a', mossh=.5),
}


def build(names=None):
    done = set()
    for n, f in BUILDERS.items():
        if (names is None or n in names) and f not in done:
            done.add(f)
            m = f()
            key = next((k for k in WEATHER if m is not None and m.name.startswith(k)), None)
            if key: weather(m, seed=len(m.name), **WEATHER[key])


if __name__ == '__main__':
    reset(); build()
    finish_all(os.path.join(ROOT, 'blender', 'landmarks.blend'), sys.argv[-1] if sys.argv[-1].endswith('.png') else None)
