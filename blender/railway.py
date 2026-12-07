"""The Beet Express's own line (lane RL): the tunnel it comes out of under the Frostbeet Peaks, the buffer stop it ran
through at the Allotments, and the stretch of garden wall it broke. The track itself is made by world.py along its curve.

Run: blender -b -P blender/railway.py  (writes game/Assets/Models/Town/{TunnelPortal,BufferStop,WallBreach}.fbx and
railway.blend, which world.py reads for the portal's footprint). Every model stands on y=0 with its front facing +Z.
TunnelPortal and BufferStop: y 0 is the track bed (rail top y 0.40, rails 1.2 m apart as on the Station), the track runs
along Z and a train leaves the tunnel towards +Z.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *
from town import M4, painted, weather, beets, RED, WHITE, CREAM, BRICK, STONE, STONEL, IRON, TEAL, BEET

FOLDER = 'Town'
AW, SPR = 2.5, 3.6                # half the opening, springing height above the bed: crown at 6.1, the train is 4.0 tall
HW, HH, TH = 6.8, 9.4, 1.4        # headwall half width, height, thickness (its face at z 0)
DEEP = 4.6                        # where the dark starts, inside the bore
QB = -TH + .025                   # L2: the quoins' back face (not on the courses' backs or bevels)


def opening(y):
    """Half width of the arch's opening at height y (0 above the crown)."""
    if y <= SPR: return AW
    d = y - SPR
    return math.sqrt(max(0.0, AW * AW - d * d))


MORTAR = '5d5850'


def keep_rng(p):
    """Lane L2: a block that adds geometry without moving p's colour-jitter stream, so every later part keeps its colour."""
    class _K:
        def __enter__(self): self.s = p.rng.getstate()
        def __exit__(self, *a): p.rng.setstate(self.s)
    return _K()


def slab(p, quads, z0, z1, color, mat='Rock'):
    """Lane L2: a flat solid from a 2D quad mesh (lists of (x, y) corners sharing exact corner points), z0..z1 thick."""
    b = bmesh.new()
    vm = {}
    def v(q):
        k = (round(q[0], 5), round(q[1], 5))
        if k not in vm: vm[k] = b.verts.new((k[0], k[1], z0))
        return vm[k]
    fs = [b.faces.new([v(q) for q in f]) for f in quads]
    ex = bmesh.ops.extrude_face_region(b, geom=fs)
    bmesh.ops.translate(b, verts=[e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0, z1 - z0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    with keep_rng(p): p.add(b, color, mat, vary=0, smooth=False)


def mortar(p, x0, x1, y0, y1, z0, z1, cut, R=AW + .02, n=10):
    """Lane L2: the mortar bed behind a masonry() course: 4 cm behind the stone faces and 2 cm inside their backs, so
    every block sits in it (no block floats and no daylight shows through the joints). When cut, it leaves the arch
    open, its edge just behind the quoins and the voussoirs' intrados (radius R), so it fills their joints too."""
    if not cut:
        slab(p, [((x0, y0), (x1, y0), (x1, y1), (x0, y1))], z0, z1, MORTAR); return
    ys = [y0, SPR] + [SPR + R * math.sin(math.pi / 2 * k / n) for k in range(1, n + 1)]
    os_ = [R, R] + [R * math.cos(math.pi / 2 * k / n) for k in range(1, n + 1)]
    os_[-1] = 0
    yt = ys[-1]
    qs = []
    for sx in (-1, 1):
        xo = x1 if sx > 0 else x0
        for i in range(len(ys) - 1):
            a, b_ = (sx * os_[i], ys[i]), (sx * os_[i + 1], ys[i + 1])
            q = [(xo, ys[i]), a, b_, (xo, ys[i + 1])] if os_[i + 1] > 0 else [(xo, ys[i]), a, (0, yt), (xo, yt)]
            qs.append(q if sx < 0 else q[::-1])
        q = [(xo, yt), (0, yt), (0, y1), (xo, y1)]
        qs.append(q if sx < 0 else q[::-1])
    slab(p, qs, z0, z1, MORTAR)


def masonry(p, x0, x1, y0, y1, z0, z1, r, cut=True, row=.56, color=STONE, bed=None):
    """Coursed stone blocks between x0..x1 and y0..y1, z0..z1 thick, leaving the arch open when cut. bed=(yb0, yb1)
    lays the mortar bed behind them (lane L2); yb0 None starts it at the second course, the first sitting on pads (the bed
    then never reaches below a block, so world.py's columns of this mesh keep their lowest points)."""
    y = y0
    k = 0
    pads = []
    while y < y1 - .01:
        h = min(row * r.uniform(.9, 1.1), y1 - y)
        ow = opening(y) + .02 if cut and y < SPR + AW else 0
        spans = [(x0, -ow), (ow, x1)] if ow > 0 else [(x0, x1)]
        for a, b in spans:
            x = a - (r.uniform(.2, .7) if k % 2 else 0)
            while x < b - .05:
                w = r.uniform(.8, 1.5)
                xa, xb = max(x, a), min(x + w, b)
                if xb - xa > .08:
                    c = mixc(hexc(color), hexc(r.choice(('8a857a', 'a9a397', 'b3ab9a', '918c84'))), r.uniform(.2, .7))
                    out = r.uniform(0, .05)
                    p.box((xb - xa - .03, h - .03, z1 - z0 + out), c, 'Rock', ((xa + xb) / 2, y + h / 2, (z0 + z1 + out) / 2), bevel=.035, vary=.06)
                    if k == 0 and xb - xa > .3: pads.append((xa + .08, xb - .08, y + h - .035, y + h + .025))
                x += w
        if k == 0: y_1 = y + h
        y += h
        k += 1
    if bed:
        yb0 = y_1 + .018 if bed[0] is None else bed[0]
        mortar(p, x0 + .03, x1 - .03, yb0, bed[1], z0 + .02, z1 - .04, cut)
        if bed[0] is None:
            with keep_rng(p):
                for xa, xb, ya, yb in pads: p.box((xb - xa, yb - ya, z1 - z0 - .08), MORTAR, 'Rock', ((xa + xb) / 2, (ya + yb) / 2, z0 + .03 + (z1 - z0 - .08) / 2), bevel=0, vary=0)


def tunnel_portal():
    """A stone portal in the cliff under the Frostbeet Peaks: coursed headwall with a voussoir arch and a keystone beet,
    a BEET RAIL plaque, pilasters, wing walls running back into the rock, a short sooty bore that goes dark DEEP m in,
    and a cap of rock behind the parapet so the line reads as running into the mountain from the air too."""
    m = Model('TunnelPortal', FOLDER, aodist=1.6, ao=.7)
    p = m.parts[0]
    r = random.Random(41)
    # headwall
    masonry(p, -HW, HW, -1.2, 8.5, -TH, 0, r, bed=(None, 8.51))
    for sx in (-1, 1):                                                   # quoins down each side of the opening
        y = -1.2
        k = 0
        while y < SPR - .05:
            h = min(.56, SPR - y)
            w = .75 if k % 2 else 1.15
            n0 = len(p.bm.faces)
            p.box((w, h - .03, .12 - QB), STONEL, 'Rock', (sx * (AW + w / 2), y + h / 2, (.12 + QB) / 2), bevel=.04, vary=.05)   # L2: back 3 cm inside the wall's
            if k == 0:                                                   # L2: its buried bottom lay on the course's
                p.bm.faces.ensure_lookup_table(); p.bm.normal_update()
                bmesh.ops.delete(p.bm, geom=[f for f in list(p.bm.faces)[n0:] if f.normal.y < -.99], context='FACES_ONLY')
            y += h
            k += 1
        p.box((1.5, .32, TH + .3), STONEL, 'Rock', (sx * (AW + .6), SPR + .16, -TH / 2 + .1), bevel=.04)       # impost
    # voussoirs, the keystone with a beet on it
    n = 15
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        ro = AW + (.95 if i == n // 2 else .7)
        pts = [(math.cos(a) * rr, SPR + math.sin(a) * rr) for a, rr in ((a0, AW), (a0, ro), (a1, ro), (a1, AW))]
        g = .012                                                         # a hairline of mortar between stones
        ca, sa = math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2)
        pts = [(x - sa * g * (1 if j in (0, 1) else -1), y + ca * g * (1 if j in (0, 1) else -1)) for j, (x, y) in enumerate(pts)]
        c = mixc(hexc(STONEL), hexc('d8d0bf'), r.random() * .6) if i != n // 2 else hexc('d9cfb8')
        p.prism(pts[::-1], TH + .3, c, 'Rock', (0, 0, -TH / 2 + .12), bevel=.03, vary=.04)
    bq = Part('bq'); beets.bulb(bq, 14, exact=True, mat='Paint', fn=lambda c, b: mixc(hexc('a3205a'), hexc('d0407a'), max(0, c.x * 3 + .2)))
    beets.greens(bq, 4, 0, .3, .14, 5, (0, .09, 0), 2, 'Paint', .8, across=1)
    from town import merge
    merge(p, bq, M4((0, SPR + AW + .42, .3)) @ Matrix.Diagonal((2.6, 2.6, 1.2, 1)))
    # plaque between the arch and the cornice
    p.box((3.9, 1.1, .16), '2f6b55', 'Paint', (0, 7.65, .05), bevel=.03)
    p.box((3.6, .86, .04), '24564a', 'Paint', (0, 7.65, .14), bevel=.01)
    painted(p, 'BEET RAIL', .5, CREAM, M4((0, 7.62, .1615)), jitter=0, seed=3)     # L2: on the panel, not 1 cm off it
    for sx in (-1, 1): p.ball(.07, 'd9a441', 'Metal', (sx * 1.72, 7.65, .16))
    # cornice, parapet and coping
    p.box((2 * HW + .5, .3, TH + .45), STONEL, 'Rock', (0, 8.65, -TH / 2 + .15), bevel=.05)
    masonry(p, -HW, HW, 8.8, HH, -TH + .1, -.15, r, cut=False, row=.6, bed=(8.79, HH - .02))
    for i in range(14):
        x = -HW + (i + .5) * 2 * HW / 14
        p.box((2 * HW / 14 - .05, .22, TH + .1), mixc(hexc(STONEL), hexc(STONE), r.random() * .4), 'Rock', (x, HH + .11, -TH / 2 - .05), bevel=.04)
        with keep_rng(p):                                                # L2: bedded on the parapet's mortar, inside its own footprint
            p.box((2 * HW / 14 - .21, .05, TH - .33), MORTAR, 'Rock', (x, HH - .005, -TH / 2 - .075), bevel=0, vary=0)
    # pilasters at each end, battered a little
    for sx in (-1, 1):
        p.box((.9, HH + 1.6, TH + .5), mixc(hexc(STONE), hexc(STONEL), .3), 'Rock', (sx * (HW + .2), (HH - 1.2) / 2 + .1, -TH / 2 + .1), bevel=.05, taper=(.86, .9))
        p.box((1.1, .35, TH + .7), STONEL, 'Rock', (sx * (HW + .2), HH + .35, -TH / 2 + .1), bevel=.05)
    # wing walls: back into the rock on both sides, stepping down
    for sx in (-1, 1):
        a = math.radians(32)
        d = (sx * math.cos(a), -math.sin(a))
        L = 7.5
        for k in range(5):
            t0, t1 = k / 5, (k + 1) / 5
            hgt = 8.2 - 4.4 * t0
            cx, cz = sx * (HW + .5) + d[0] * L * (t0 + t1) / 2, -TH / 2 + d[1] * L * (t0 + t1) / 2
            yaw = math.degrees(math.atan2(d[0], d[1])) - 90 * sx
            q = M4((cx, 0, cz), (0, yaw, 0))
            w = L / 5 + .05
            n_old = int(hgt / .6) + 2                                    # (that count forgot the courses start at -1.2: it left
            rk = random.Random(310 + k + 5 * (sx > 0))                   #  the coping 12-48 cm over open air; L2 fills it, with
            for j in range(int((hgt + 1.2) / .6) + 2):                   #  its own dice so the rocks after keep their shapes)
                y = -1.2 + j * .6
                if y >= hgt: break
                hh = hgt - y if hgt - y < .9 else .6                     # L2: the top course reaches the coping
                rc = r if j < n_old else rk
                c = mixc(hexc(STONE), hexc(rc.choice(('8a857a', 'a9a397', 'b3ab9a'))), rc.uniform(.2, .7))
                if j < n_old: p.box((w - .03, hh - .03, 1.0), c, 'Rock', matrix=q @ M4((0, y + hh / 2, 0)), bevel=.035, vary=.05)
                else:
                    with keep_rng(p): p.box((w - .03, hh - .03, 1.0), c, 'Rock', matrix=q @ M4((0, y + hh / 2, 0)), bevel=.035, vary=.05)
                if hh != .6: break
            with keep_rng(p):                                            # L2: a mortar core, so no daylight between the courses
                yb = -1.17 + .01 * (k % 2)                                   # neighbours overlap: no shared faces
                e = .06 if k == 4 else 0                                    # the far end stays inside the bevelled blocks
                p.box((w - .04 - e, hgt + .01 - yb, .9 - .04 * (k % 2)), MORTAR, 'Rock', matrix=q @ M4((-sx * e / 2, (hgt + .01 + yb) / 2, 0)), bevel=0, vary=0)
            p.box((w + .02, .22, 1.2), STONEL, 'Rock', matrix=q @ M4((0, hgt + .11, 0)), bevel=.04)
    # the bore: sooty brick lining that goes dark, then black
    seg = 14
    ring = [(sx * AW, y) for sx, y in ((1, -.3), (1, SPR))] + [(math.cos(math.pi * i / seg) * AW, SPR + math.sin(math.pi * i / seg) * AW) for i in range(1, seg)] + [(-AW, SPR), (-AW, -.3)]
    zs = [-.02 - TH * 0, -.6, -1.2, QB, -1.9, -2.6, -3.3, -4.0, -DEEP]          # L2: a ring at the quoins' back (same surface)
    vs, fs = [], []
    for z in zs:
        for x, y in ring: vs.append((x, y, z))
    nr = len(ring)
    for a in range(len(zs) - 1):
        for i in range(nr - 1):
            fs.append((a * nr + i, a * nr + i + 1, (a + 1) * nr + i + 1, (a + 1) * nr + i))
    # L2: where the quoins line the opening (z 0..QB) the lining's upright walls sat on their faces and flickered: those
    # go, the quoins show (and the mortar in their joints). Upright faces only, so world.py's columns see the same mesh.
    fs = [f for f in fs if not (f[0] % nr in (0, nr - 2) and vs[f[2]][2] > QB - .001)]
    dark = lambda c, b: mixc(b, hexc('0a0807'), min(1, max(0, (-c.z - .4) / (DEEP - .6))) ** .8)
    p.poly(vs, fs, '5a3a2e', 'Rock', recalc=False, vary=0, colorfn=dark)
    # check the lining faces the inside of the bore: its first face's normal should point at the axis
    p.poly([(x, y, -DEEP) for x, y in ring[:-1]], [tuple(range(nr - 1))[::-1]], '060505', 'Paint', recalc=False, vary=0)
    # the bore's roof and walls from outside, under the rock cap (only seen from the air, if at all)
    p.box((2 * AW + 1.6, 1.0, 9.0), '5f5d58', 'Rock', (0, SPR + AW + .6, -TH - 4.3), bevel=.1)
    n0 = len(p.bm.faces)
    for sx in (-1, 1): p.box((.8, SPR + AW + 1.2, 9.0), '5f5d58', 'Rock', (sx * (AW + .4), (SPR + AW) / 2 - .4, -TH - 4.3), bevel=.1)
    # L2: their inner faces lay on the lining's walls and flickered through it; nothing sees them, so they go (upright)
    p.bm.faces.ensure_lookup_table()
    bmesh.ops.delete(p.bm, geom=[f for f in list(p.bm.faces)[n0:] if all(abs(abs(v.co.x) - AW) < 1e-4 for v in f.verts)], context='FACES_ONLY')
    # rock cap behind the parapet, merging into the cliff
    GR = '8c8d93'
    for k, (x, y, z, s) in enumerate(((-4.6, 9.4, -3.6, 4.2), (.8, 10.4, -4.4, 4.8), (5.2, 9.2, -3.2, 4.0), (-1.8, 9.0, -7.5, 5.5), (3.6, 8.6, -7.8, 5.0),
                                      (-7.8, 6.4, -4.8, 4.6), (8.0, 6.0, -4.6, 4.4))):
        p.rock((s * 1.3, s, s * 1.1), mixc(hexc(GR), hexc('6f7078'), r.random() * .5), (x, y, z), (0, r.uniform(0, 360), 0), cuts=18, seed=200 + k, boxy=.75, bevel=.08, keep=.84)
    bmesh.ops.delete(p.bm, geom=[f for f in p.bm.faces if f.calc_area() < 1e-9], context='FACES_ONLY')   # L2: a collapsed rock tri
    weather(m, h=2.6, dark=.28, dirt=.2, freq=.8, moss='5a6a3a', mossh=1.6, streaks=.14, seed=21)
    return m


def buffer_stop():
    """The buffer stop the Beet Express ran through: its two rail legs bent, the striped beam thrown forward onto the
    ground, the red lamp in the grass, the end sleepers kicked about. The rails stop at z 0 (bed y 0, rail top y .40)."""
    m = Model('BufferStop', FOLDER, aodist=.8)
    p = m.parts[0]
    r = random.Random(9)
    for i, (z, yaw, dy) in enumerate(((-1.8, 0, 0), (-1.2, 4, 0), (-.6, 11, .03), (.1, 27, .05))):
        p.box((2.1, .12, .24), mixc(hexc('6b4a2e'), hexc('4a3220'), r.random()), 'Wood', (r.uniform(-.1, .1) + i * .06, .24 + dy, z), (0, yaw, r.uniform(-3, 3)), bevel=.02)
    for sx in (-1, 1):                                                   # the legs: rail bent up off the end, then buckled
        a, b, c = (sx * .6, .36, -1.4), (sx * .62, .7, -.5), ((sx * .9 if sx > 0 else -.3), 1.05 if sx > 0 else .55, .25 if sx > 0 else -.05)
        p.beam(a, b, .05, '5a616d', 'Metal', square=True)
        p.beam(b, c, .05, '5a616d', 'Metal', square=True)
    p.box((.2, 1.02, .2), '5a616d', 'Metal', (.95, .51, .3), (0, 0, 18), bevel=.02)        # a post, knocked over (L2: long enough to rest on the bent leg)
    beam = M4((.5, .3, 2.6), (0, 24, 9))
    for i in range(5):                                                   # red and white, in blocks along the beam
        p.box((.44 - .004, .5, .5), WHITE if i % 2 else RED, 'Paint', matrix=beam @ M4((-.88 + i * .44, 0, 0)), bevel=.03)
    p.box((2.1, .3, .3), '3a2a20', 'Wood', matrix=beam @ M4((0, 0, -.35)), bevel=.02)
    lamp = M4((-1.3, .18, 1.5), (60, 30, 90))
    p.box((.32, .4, .32), IRON, 'Metal', matrix=lamp, bevel=.02)
    p.box((.26, .26, .34), 'c0402a', 'Paint', matrix=lamp @ M4((0, .02, 0)), bevel=.01)
    for k in range(4):
        p.box((r.uniform(.5, 1.1), .06, .14), mixc(hexc('6b4a2e'), hexc('caa070'), r.random() * .5), 'Wood', (r.uniform(-1.6, 1.8), .05, r.uniform(-.5, 3.5)), (0, r.uniform(0, 180), r.uniform(-6, 6)), bevel=.01)
    for k in range(7):                                                   # earth shoved up ahead of the end
        p.rock((r.uniform(.5, 1.1), r.uniform(.25, .5), r.uniform(.5, 1.0)), mixc(hexc('6b4a30'), hexc('4a3220'), r.random()), (r.uniform(-1.3, 1.3), .02, r.uniform(1.2, 3.8)), (0, r.uniform(0, 360), 0), cuts=8, seed=90 + k, sub=2, bevel=0)
    weather(m, h=1.0, dark=.2, dirt=.14, rust='6a3a22', rusth=1.2, seed=22)
    return m


def wall_breach():
    """A 4 m length of Allotment wall (as BrickWall, x -2..2) broken off towards +x: whole at its -x pier, then torn down
    to a stump. Two placed end to end (the second turned round) make the hole the Beet Express went through. The loose
    bricks are their own part, Rubble, so the arrival can show them falling when the train goes through."""
    m = Model('WallBreach', FOLDER, aodist=.5)
    p = m.parts[0]
    rb = m.part('Rubble')
    r = random.Random(15)
    H, T, L = 2.1, .42, 4.0
    bw, bh = .44, .175
    tops = {}

    def top(x):
        if x < -.5: return H
        k = (x + .5) / 2.5
        return max(.18, H * (1 - k ** .7) + r.uniform(-.25, .2) * k)
    p.box((L - 2.61, H, T - .06), 'b8a890', 'Rock', (-1.99 + (L - 2.61) / 2, H / 2, 0), bevel=0)     # L2: its end inside the pier (flush: z-fight)
    for row in range(int(H / bh)):
        x = -L / 2 - (bw / 2 if row % 2 else 0)
        while x < L / 2 - .01:
            x0, x1 = max(x, -L / 2), min(x + bw, L / 2)
            key = round((x0 + x1) / 2, 2)
            if key not in tops: tops[key] = top((x0 + x1) / 2)
            if x1 - x0 > .05 and (row + 1) * bh <= tops[key] + .05:
                c = mixc(hexc(BRICK), hexc('c86a4a' if r.random() < .5 else '8a3a2a'), r.random() * .6)
                if row < 2: c = mixc(c, hexc('5a6a3a'), r.uniform(.1, .4))
                # whole bricks right through the wall where it is broken, so the torn edge is solid
                d = T - .056 if (x0 + x1) / 2 > -.7 else .05      # L2: through-bricks 2 mm proud of the core (faces were flush)
                for sz in ((-1, 1) if d < .1 else (0,)):
                    p.box((x1 - x0 - .025, bh - .025, d), c, 'Paint', ((x0 + x1) / 2, row * bh + bh / 2, sz * (T / 2 - .02)), bevel=0, vary=.03)
                if d > .1 and (x0 + x1) / 2 > -.6:      # L2: mortar behind the torn part's joints (the bricks stood apart over open air)
                    with keep_rng(p):
                        p.box((x1 - x0, bh, d - .03 - .004 * ((row + int((x0 + 3) / bw * 2)) % 2)), 'b8a890', 'Rock', ((x0 + x1) / 2, row * bh + bh / 2, 0), bevel=0, vary=0)
            x += bw
    for k in range(2): p.box((.84, .12, T + .14), mixc(hexc(STONEL), hexc(STONE), r.random()), 'Rock', (-1.6 + k * .8, H + .06, 0), bevel=.025)
    p.box((.3, H + .1, T + .16), mixc(hexc(BRICK), hexc('8a3a2a'), .3), 'Paint', (-(L / 2 - .15), (H + .1) / 2, 0), bevel=.02)
    p.box((.34, .14, T + .24), STONEL, 'Rock', (-(L / 2 - .17), H + .17, 0), bevel=.025)
    # rubble: a heap across the hole, spilling out on both sides, and a broken coping stone
    for k in range(70):
        x = r.uniform(-.2, 2.3) + abs(r.gauss(0, .3))
        z = r.gauss(0, .9)
        hgt = max(0, .7 * (1 - abs(z) / 2.2) * min(1, (x + .2) / 1.2)) * r.random()
        c = mixc(hexc(BRICK), hexc('c86a4a' if r.random() < .5 else '8a3a2a'), r.random() * .6)
        rb.box((.22, .09, .12), c, 'Paint', (x, .045 + hgt, z), (r.uniform(-30, 30), r.uniform(0, 180), r.uniform(-30, 30)), bevel=.01, vary=.05)
    for k in range(6):
        rb.rock((r.uniform(.4, .8), r.uniform(.25, .45), r.uniform(.4, .7)), mixc(hexc('6b4a30'), hexc('4a3220'), r.random()), (r.uniform(.4, 2.2), .02, r.uniform(-1.3, 1.3)), (0, r.uniform(0, 360), 0), cuts=8, seed=130 + k, sub=2, bevel=0)
    rb.box((.84, .12, T + .14), STONEL, 'Rock', (1.3, .12, .9), (8, 37, 14), bevel=.025)
    weather(m, h=.8, dark=.25, dirt=.12, freq=1.1, moss='4f6a32', mossh=.7, streaks=.12, seed=8)
    return m


if __name__ == '__main__':
    reset()
    for f in (tunnel_portal, buffer_stop, wall_breach): f()
    finish_all(os.path.join(ROOT, 'blender', 'railway.blend'), sys.argv[-1] if sys.argv[-1].endswith('.png') else None)
