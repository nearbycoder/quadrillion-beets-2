"""Beets in three levels of detail, plus every beet-shaped character."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *

ROOTC, ROOTL, ROOTD = hexc('8f1a4b'), hexc('c23a6b'), hexc('5e0f36')
STEM, LEAF, LEAFL, LEAFD = hexc('c21f5c'), hexc('3f9a2c'), hexc('7cc83c'), hexc('21691f')
# the field palette: deep emerald blades, crimson stalks and ribs, sun-yellow tips, the odd tired old leaf
GDARK, GMID, GLITE, GTIP, GOLD = hexc('143c20'), hexc('2a6e2c'), hexc('56a63a'), hexc('9ccc4e'), hexc('b0b040')
RIB, RIBD, RIBL = hexc('a5123f'), hexc('5c0a26'), hexc('d9406e')
LEAFA = {}      # vertex position -> wind/leaf weight, filled by blade()

BULB = [(0.0, .100), (.018, .098), (.034, .092), (.052, .096), (.078, .090), (.106, .074), (.130, .046), (.144, .010), (.146, -.030), (.138, -.072), (.120, -.114), (.094, -.152), (.066, -.184), (.042, -.214), (.025, -.246), (.014, -.284), (.007, -.326), (0, -.372)]
# the field beet sits a little prouder of the soil so its red shoulder shows between the leaves
LIFT = .035
ROOT0 = [(0, .118), (.022, .117), (.05, .112), (.085, .098), (.116, .072), (.138, .036), (.147, -.004), (.142, -.05), (.124, -.098), (.096, -.142), (.064, -.18), (.038, -.214), (.02, -.252), (.009, -.296), (0, -.345)]


# lane L1: field beet profiles with a domed crown. The old ones had a flat plateau on top (ROOT0) or a ring trough
# round the crown (BULB, kept as-is for the other lanes), which shaded as a hard break at the shoulder. Same point
# counts as before, so the LODs keep their tris; the petioles now grow out of a little crown boss.
ROOT0S = [(0, .127), (.024, .1245), (.05, .1135), (.08, .098), (.11, .0755), (.134, .041), (.147, -.003), (.142, -.05), (.124, -.098), (.096, -.142), (.064, -.18), (.038, -.214), (.02, -.252), (.009, -.296), (0, -.345)]
LOD1S = [(0, .126), (.05, .1145), (.11, .083), (.145, .02), (.137, -.07), (.07, -.17), (.024, -.245), (0, -.34)]
LOD2S = [(0, .124), (.112, .083), (.145, -.03), (.08, -.16), (0, -.33)]
LOD3S = [(0, .124), (.145, -.01), (0, -.3)]
# the giant's bulb: BULB's outline without the trough at the crown, and a few more rings (hero, seen whole at the end)
BULBS = [(0.0, .104), (.02, .1025), (.04, .0985), (.06, .0925), (.08, .0845), (.1, .0735), (.118, .0595), (.132, .0425), (.141, .0225), (.1458, .001), (.1462, -.030), (.1415, -.06), (.132, -.09), (.118, -.12),
         (.098, -.15), (.077, -.178), (.057, -.203), (.040, -.229), (.026, -.258), (.015, -.29), (.007, -.326), (0, -.372)]


def surf(prof, seg, scale=(1.0, 1.0), y0=0.0):
    """Height of a lathe's upper skin at radius r, measured between two of its seg sides (where it is lowest)."""
    P = [(r * scale[0], y * scale[1] + y0) for r, y in prof]
    k = 1 / math.cos(math.pi / seg)

    def f(r):
        r *= k
        for (r0, y0), (r1, y1) in zip(P, P[1:]):
            if r0 <= r <= r1: return y0 + (y1 - y0) * (r - r0) / max(1e-9, r1 - r0)
            if r1 < r0: break
        return P[0][1]
    return f


def tag(p, rg, start=0):
    """Mark p's faces from `start` on as one shading region (see regional())."""
    lay = p.bm.faces.layers.int.get('rg') or p.bm.faces.layers.int.new('rg')
    p.bm.faces.ensure_lookup_table()
    for f in p.bm.faces[start:]: f[lay] = rg


def regional(p, angles, smooth=()):
    """Custom normals by region: a region's faces only blend with their own region, within its angle. `smooth`
    regions (round roots and bulbs) average every neighbour evenly, so a lathe profile shades without the stepped
    rings area-weighting gave; leaves keep a crisp midrib fold. Untagged faces (region 0) behave like weighted()."""
    def setn(me):
        a = me.attributes.get('rg')
        R = [d.value for d in a.data] if a else [0] * len(me.polygons)
        PN = [q.normal.copy() for q in me.polygons]
        PA = [q.area for q in me.polygons]
        vf = [[] for _ in me.vertices]
        for q in me.polygons:
            for v in q.vertices: vf[v].append(q.index)
        out = []
        for q in me.polygons:
            r = R[q.index]
            lim = math.cos(math.radians(angles.get(r, angles.get(0, 80))))
            n0 = PN[q.index]
            for li in q.loop_indices:
                acc = Vector()
                for j in vf[me.loops[li].vertex_index]:
                    if R[j] == r and PN[j].dot(n0) > lim: acc += PN[j] * (1 if r in smooth else PA[j])
                out.append(acc.normalized() if acc.length > 1e-12 else n0.copy())
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.normals_split_custom_set(out)
        if a: me.attributes.remove(a)
    p.normals = setn


def rootcol(c, b):
    """Deep magenta with growth rings, a soil-brown crown and a pale root tip."""
    t = max(0, min(1, (c.y + .2) / .3))
    k = mixc(ROOTD, ROOTL, t * t * (3 - 2 * t))
    k = mixc(k, ROOTC, .30 + .22 * math.sin(c.y * 120 + math.sin(math.atan2(c.z, c.x) * 3) * .6))
    streak = noise.noise(Vector((math.atan2(c.z, c.x) * 2.2, c.y * 5, 3)))
    k = mixc(k, ROOTD, max(0, streak) * .45)
    k = mixc(k, hexc('8a6238'), .75 * max(0, min(1, (c.y - .078) / .02)))
    return mixc(k, hexc('e2a0b0'), .6 * max(0, min(1, (-.20 - c.y) / .1)))


def fieldroot(c, b):
    """The field beet's skin: a glowing crimson shoulder in the sun, deep wine below, soil still clinging
    round the waist where it came out of the ground, faint growth rings and a pale whiskery tip."""
    y = c.y - LIFT
    a = math.atan2(c.z, c.x)
    t = max(0, min(1, (y + .16) / .26))
    k = mixc(hexc('4a0b2a'), hexc('a8184c'), t * t * (3 - 2 * t))
    k = mixc(k, hexc('c8336a'), .35 * max(0, min(1, (y - .02) / .05)) * (1 - max(0, min(1, (y - .07) / .02))))
    k = mixc(k, hexc('3c0820'), .22 * (.5 + .5 * math.sin(y * 150 + math.sin(a * 3) * .8)))
    k = mixc(k, hexc('3c0820'), .35 * max(0, noise.noise(Vector((a * 2.2, y * 6, 3)))))
    dirt = max(0, min(1, (.03 - abs(y + .035)) / .04)) * (.55 + .45 * noise.noise(Vector((a * 3, y * 14, 7))))
    k = mixc(k, hexc('5a3a26'), .55 * max(0, dirt))
    t = max(0, min(1, (y - .062) / .03))
    k = mixc(k, hexc('4a1a24'), t * t * (3 - 2 * t))          # leaf scars round the crown, fading up the boss
    return mixc(k, hexc('d89aa8'), .65 * max(0, min(1, (-.21 - y) / .1)))


def bulb(m, seg=12, prof=BULB, scale=(1, 1, 1), pos=(0, 0, 0), fn=rootcol, rot=(0, 0, 0), mat='Plant', exact=False):
    """Smooth when it can be. exact keeps the side count, for far-away beets."""
    n = seg if exact or seg <= 8 else max(seg, fine(.15 * max(scale)))
    if n <= 8 and prof is BULB: prof = [(0, .095), (.07, .088), (.13, .045), (.145, -.03), (.112, -.12), (.05, -.2), (.015, -.27), (0, -.36)]
    m.lathe(prof, ROOTC, mat, seg=n, colorfn=fn, vary=0, scale=scale, pos=pos, rot=rot, exact=True)


def leaf(m, ang, tilt, L, W, n=5, curl=.5, pos=(0, .085, 0), seed=0, mat='Plant', stalk=.42, green=1.0, across=2):
    """One beet leaf: magenta stalk that becomes a magenta midrib in a ruffled green blade with red side veins."""
    r = random.Random(seed)
    verts, faces, cols = [], [], []
    y, o, t = 0.0, 0.0, tilt
    ca, sa = math.cos(ang), math.sin(ang)
    ss = [i / across for i in range(-across, across + 1)]
    ph = r.uniform(0, 6.28)
    for i in range(n + 1):
        f = i / n
        g = max(0, (f - stalk) / (1 - stalk))
        if f <= stalk:
            w = W * (.055 - .015 * f / stalk)
        else:
            w = W * (.10 + .90 * math.sin(min(1, g * 1.02) ** .62 * math.pi)) * .5
            if i == n: w = W * .03
        up = w * .42
        for s in ss:
            a = abs(s)
            ruff = math.sin(g * 15 + ph + (2 if s > 0 else 0)) * .16 * w * a * a if g > 0 and i < n else 0
            px, pz = o * ca - s * w * sa, o * sa + s * w * ca
            verts.append((px + pos[0], y + (a ** 1.5 * up + ruff) * math.cos(t) + pos[1], pz + pos[2]))
            k = mixc(LEAFD, LEAFL, min(1, .12 + f * .62 + .30 * a * a))
            if across > 2 and 0 < a < 1 and i % 2 == 0: k = mixc(k, STEM, .38 * (1 - a) + .1)
            if s == 0 and f < .9: k = mixc(STEM, k, max(0, g - .55) * 1.6)
            if f <= stalk: k = mixc(STEM, hexc('e85a8c'), .45 * (1 - a))
            cols.append(tuple(c * (1 if f <= stalk or s == 0 else green) for c in k))
        step = L / n
        y += math.cos(t) * step
        o += math.sin(t) * step
        t += curl / n * (1 + f)
    c_ = len(ss)
    for i in range(n):
        for s in range(c_ - 1):
            a = i * c_ + s
            faces.append((a, a + 1, a + c_ + 1, a + c_))
    look = {tuple(round(x, 4) for x in v): c for v, c in zip(verts, cols)}
    m.poly(verts, faces, LEAF, mat, recalc=False, vary=0,
           colorfn=lambda c, b: look.get(tuple(round(x, 4) for x in c), b))


def greens(m, n=7, n2=5, L=.5, W=.2, seg=5, pos=(0, .085, 0), seed=3, mat='Plant', spread=1.0, across=None):
    r = random.Random(seed)
    if across is None: seg, across = max(seg, 9), 3
    for i in range(n):
        a = i * 2.39996 + r.uniform(-.25, .25)
        inner = i < n // 3
        leaf(m, a, (.1 if inner else .38) * spread + r.uniform(-.05, .08), L * r.uniform(.85, 1.1) * (1.05 if inner else 1),
             W * r.uniform(.85, 1.15), seg, .55 if inner else .95, pos, seed * 10 + i, mat, across=across)


def blade(m, ang, tilt, L, W, cols, stalk_rows, rows, curl, age=.5, seed=0, base=(0, .15, 0), ring=.025, mat='Plant',
          stalk=.4, ruffle=1.0, cup=.5, twist=0.0, tipcol=None, fold=0.0, recurve=0.0, seat=None):
    """A field beet leaf. A crimson petiole, grooved like a celery stick, opens into an oval blade that is
    cupped along its midrib, ruffled at the edge and arches over; age 0 is a young pale leaf, 1 an old dark one.
    cols are the cross positions (-1..1, crowded at the midrib so the red rib stays a thin line);
    rows=0 makes a far leaf: a folded kite of four triangles.
    fold creases the blade along the midrib into a shallow V and recurve rolls the margins under (lane L1: flat paper
    blades); seat(r) is the bulb's skin height at radius r, and the petiole's foot is pushed down into it."""
    r = random.Random(seed)
    ph, fq = r.uniform(0, 6.28), r.uniform(8.5, 10.5)
    hv = r.uniform(-1, 1)
    hue = (1 + .07 * hv, 1 + .02 * hv, 1 - .1 * hv)      # some leaves lean blue-green, some sun-yellow
    d = Vector((math.cos(ang), 0, math.sin(ang)))
    side = Vector((-d.z, 0, d.x))
    p = Vector(base) + d * ring
    sink = (p.y - (seat(ring) - W * .03)) if seat else 0
    sink = max(0, sink)
    th = tilt
    nr = stalk_rows + rows if rows else 2
    fs_ = ([stalk * i / stalk_rows for i in range(stalk_rows)] + [stalk + (1 - stalk) * (1 - math.cos(math.pi * i / rows)) / 2 for i in range(rows + 1)]) if rows else [0, .58, 1]
    rings, cols_, prev = [], [], 0
    for f in fs_:
        # walk the centreline up to f
        step = (f - prev) * L
        for _ in range(3):
            th_ = th + curl * ((prev + f) / 2) ** 1.4
            p = p + (d * math.sin(th_) + Vector((0, math.cos(th_), 0))) * step / 3
            prev_f = f
        prev = f
        th_ = th + curl * f ** 1.4
        T = (d * math.sin(th_) + Vector((0, math.cos(th_), 0))).normalized()
        N = side.cross(T).normalized()
        if N.y < 0: N = -N
        tw = twist * f * f
        S = side * math.cos(tw) + N * math.sin(tw)
        N = T.cross(S).normalized() if T.cross(S).y > 0 else -T.cross(S).normalized()
        g = max(0, (f - stalk) / (1 - stalk))
        row = []
        for s in cols:
            a = abs(s)
            if f < stalk - 1e-6 or (rows == 0 and f == 0):
                rr = W * (.05 - .014 * f / stalk) * (.5 if rows == 0 else 1)
                q = s * 1.15
                off = S * math.sin(q) * rr + N * (rr * .35 - math.cos(q) * rr * .6)
                k = mixc(RIBD, RIB, min(1, f / stalk * 1.6))
                k = mixc(k, RIBL, .35 * a)
                if rows == 0: k = mixc(k, GDARK, .35)
            else:
                gg = g ** .82
                w = W * .5 * math.sqrt(max(0, 1 - (2 * gg - 1) ** 2)) ** .85
                w = max(w, W * .045 if g < .5 else 0)
                lift = (a ** 1.6) * w * cup + fold * a * w * min(1, g * 4) * (1 - .45 * g) - recurve * w * max(0, a - .62) ** 2 * 5
                rf = math.sin(g * fq + ph + (1.9 if s > 0 else 0)) * .12 * w * ruffle * a ** 2.2 * min(1, g * 4)
                crinkle = math.sin(g * 14 + s * 6 + ph) * .02 * w * ruffle * (1 - a) * a * 4 if len(cols) > 3 else 0
                off = S * (s * w) + N * (lift + rf + crinkle)
                light = .15 + .45 * g + .35 * a * a
                k = mixc(GDARK, GMID, min(1, light * 1.6))
                k = mixc(k, GLITE, max(0, light - .45) * 1.6)
                k = mixc(k, GTIP, max(0, g - .72) * 2.2 * (.4 + .6 * a))
                if age > .85: k = mixc(k, GOLD, .55 * min(1, g * 1.4))
                k = mixc(k, mixc(GDARK, GTIP, .25 + .5 * (1 - age)), .25 * abs(age - .5) * 2)
                k = tuple(min(1, x * y) for x, y in zip(k, hue))
                if a < .05:
                    k = mixc(k, mixc(RIB, RIBL, g), max(0, min(1, 1.5 - g * 1.1)) * (1.0 if len(cols) > 3 else .6))
                elif a < .3 and len(cols) > 3:
                    k = mixc(k, mixc(RIBD, RIB, g), .42 * (1 - g * .8))  # red veins bleeding out from the rib
                if tipcol: k = tipcol(k, g, a)
            if sink and f == fs_[0]: off = off - Vector((0, sink, 0))
            row.append((p + off, k))
            # Plants.shader reads alpha as wind weight and as 'how much leaf' (below ~.33 it shades as glossy root):
            # ramp it along the stalk, not by height, so drooping tips stay leafy and the stalk foot stays put
            LEAFA[tuple(round(x, 4) for x in (p + off))] = min(1, .03 + 1.9 * f)
        rings.append(row)
    if rows == 0:      # a folded kite: base point, a mid row, tip point
        b0, mid, tip = rings[0][len(cols) // 2], rings[1], rings[2][len(cols) // 2]
        vs = [b0[0]] + [v for v, _ in mid] + [tip[0]]
        cs = [b0[1]] + [c for _, c in mid] + [tip[1]]
        fs = [(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 4)]
    else:
        vs = [v for row in rings for v, _ in row]
        cs = [c for row in rings for _, c in row]
        nc = len(cols)
        fs = [(i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j) for i in range(len(rings) - 1) for j in range(nc - 1)]
    look = {tuple(round(x, 5) for x in v): c for v, c in zip(vs, cs)}
    m.poly([tuple(v) for v in vs], fs, GMID, mat, recalc=False, vary=0, colorfn=lambda c, b: look.get(tuple(round(x, 5) for x in c), b))


def crown(m, nleaf, L, W, cols, srows, rows, seed=3, base=(0, .118, 0), mat='Plant', fold=0.0, recurve=0.0, seat=None):
    """A rosette: short pale upright hearts in the middle, long arching dark leaves round the outside,
    and one tired yellowing leaf lying on the soil."""
    r = random.Random(seed)
    for i in range(nleaf):
        u = i / max(1, nleaf - 1)                     # 0 = oldest, outermost
        a = i * 2.39996 + r.uniform(-.2, .2)
        old = 1 - u
        tilt = .12 + .62 * old ** .9 + r.uniform(-.06, .06)
        Ln = L * (.7 + .36 * old ** .6) * r.uniform(.92, 1.06)
        Wn = W * (.8 + .3 * old) * r.uniform(.9, 1.1)
        curl = (.35 + .75 * old) * r.uniform(.85, 1.15)
        age = .95 if i == 0 and rows >= 5 else .15 + .7 * old
        blade(m, a, tilt, Ln, Wn, cols, srows, rows, curl, age, seed * 31 + i, base, (.012 + .02 * old) * L / .56, mat, stalk=.3 + .08 * old,
              ruffle=1.0 if rows >= 5 else .5, cup=.3 + .2 * (1 - old), twist=r.uniform(-.35, .35), fold=fold * (1.15 - .3 * old), recurve=recurve, seat=seat)


class Beet(Model):
    def finish(self, export=True):
        if getattr(self, 'prefinish', None): self.prefinish()
        return super().finish(export)


def wind(c):
    return max(0, min(1, (c.y - .08) / .5))


def beet(name, seg, n, lseg, L, W, prof=BULB, across=1, roots=0, cols=(-1, 0, 1), srows=1, fold=0.0, recurve=0.0):
    m = Beet(name, 'Beets', ao=0, angle=80)
    bulb(m, seg, prof, fn=fieldroot, exact=True)
    nb = len(m.bm.faces)
    tag(m.parts[0], 1)
    r = random.Random(5)
    for i in range(roots):      # fine side roots
        a, y = i * 2.4 + .4, -.15 - i * .04
        q = .085 + (y + .15) * .45
        m.tube([(math.cos(a) * q * .8, y, math.sin(a) * q * .8), (math.cos(a) * (q + .045), y - .035, math.sin(a) * (q + .045)), (math.cos(a + .35) * (q + .075), y - .095, math.sin(a + .35) * (q + .075))], [.0075, .0045, .0012], 'b06a80', 'Plant', 4, exact=True, vary=0)
    nr = len(m.bm.faces)
    tag(m.parts[0], 2, nb)
    crown(m, n, L, W, cols, srows, lseg, fold=fold, recurve=recurve, seat=surf(prof, seg))
    tag(m.parts[0], 3, nr)
    regional(m.parts[0], {1: 80, 2: 80, 3: 30}, smooth=(1,))
    m.alphafn = None

    def alpha():
        # vertex alpha is the wind weight, and Plants.shader also reads it as 'how much leaf': keep the root at 0
        p = m.parts[0]
        for i, f in enumerate(p.bm.faces):
            for l in f.loops:
                c = l[p.col]
                l[p.col] = (c[0], c[1], c[2], 0 if i < nr else LEAFA.get(tuple(round(x, 4) for x in l.vert.co), max(0, min(1, (l.vert.co.y - .1) / .5))))
    m.prefinish = alpha
    return m


def face(m, y, z, s=1.0, mood='happy', mat='Paint', cheeks=True, snap=False):
    """Cute glossy face pushed onto +Z. snap seats the brows and mouth on the body built so far (lane L1: on the wide
    Boom beet they floated 4-6 mm in front of it); off by default because props.py draws this face onto other heads."""
    if snap:
        from mathutils.bvhtree import BVHTree
        tree = BVHTree.FromBMesh(m.parts[0].bm)

    def on(pts, rads):
        if not snap: return pts
        out = []
        for (px, py, pz), rr in zip(pts, rads):
            hit = tree.ray_cast(Vector((px, py, pz + .1)), Vector((0, 0, -1)), .2)[0]
            out.append((px, py, hit.z + rr * .3) if hit is not None else (px, py, pz))
        return out
    for sx in (-1, 1):
        x = sx * .052 * s
        m.ball(.0295 * s, '3a0a1e', mat, (x, y, z - .003 * s), scale=(1, 1.24, .46), vary=0)
        m.ball(.027 * s, 'fffdf8', 'Glaze', (x, y, z), scale=(1, 1.25, .5), vary=0)
        m.ball(.0165 * s, '1a0f1e', 'Glaze', (x - sx * .004 * s, y - .002 * s, z + .0085 * s), scale=(1, 1.3, .42), vary=0)
        m.ball(.0058 * s, 'ffffff', 'Emit', (x - sx * .004 * s + .005 * s, y + .009 * s, z + .0148 * s), scale=(1, 1.2, .5), vary=0)
        if mood == 'angry':
            m.tube(on([(x - .026 * s, y + (.044 if sx < 0 else .022) * s, z + .012 * s), (x, y + .038 * s, z + .016 * s), (x + .026 * s, y + (.022 if sx < 0 else .044) * s, z + .012 * s)], [.005 * s, .0085 * s, .005 * s]), [.005 * s, .0085 * s, .005 * s], '3a0a1e', mat, 8, curve=3, vary=0)
        elif cheeks:
            m.ball(.017 * s, 'f0709a', mat, (sx * .088 * s, y - .034 * s, z - .012 * s), scale=(1, .66, .4), vary=0)
    if mood == 'scream':
        m.ball(.036 * s, '4a0a26', mat, (0, y - .064 * s, z - .001 * s), scale=(.86, 1.15, .5), vary=0)
        m.ball(.020 * s, 'e8607c', mat, (0, y - .083 * s, z + .0075 * s), scale=(1, .6, .5), vary=0)   # L1: was +.006, its skin z-fought the mouth's
    else:
        m.tube(on([(-.026 * s, y - .038 * s, z + .010 * s), (-.013 * s, y - .050 * s, z + .015 * s), (.013 * s, y - .050 * s, z + .015 * s), (.026 * s, y - .038 * s, z + .010 * s)], [.004 * s, .0055 * s, .0055 * s, .004 * s]), [.004 * s, .0055 * s, .0055 * s, .004 * s], '3a0a1e', mat, 8, curve=4, vary=0)


def build_lods():
    C7 = (-1, -.62, -.2, 0, .2, .62, 1)
    # lane L1: domed crowns, folded leaves and petioles that reach the bulb at every LOD (LOD1-3 leaves floated
    # 3-19 mm over it); the same sides, rows and leaves as before, so no LOD gains tris
    beet('Beet_LOD0', 14, 10, 10, .56, .21, ROOT0S, roots=3, cols=C7, srows=2, fold=.32, recurve=.08)
    beet('Beet_LOD1', 10, 9, 5, .56, .21, LOD1S, cols=(-1, 0, 1), srows=1, fold=.3)
    beet('Beet_LOD2', 6, 7, 2, .56, .25, LOD2S, cols=(-1, 0, 1), srows=1, fold=.28)
    beet('Beet_LOD3', 4, 8, 0, .56, .3, LOD3S, cols=(-1, 0, 1), fold=.25)


def build():
    build_lods()

    # Mandrake: a beet that really would rather not be picked.
    def skin(dy, hi=.13):
        return lambda c, b: mixc(rootcol(Vector((c.x * .8, (c.y - dy) * .9, c.z * .8)), b), hexc('e0608c'), hi)
    m = Model('Mandrake', 'Beets', angle=80)
    m.blend([('ball', (0, .44, 0), .165, (1, .95, .95)), ('ball', (0, .34, 0), .125), ('limb', [(0, .3, 0), (0, .2, 0), (.01, .13, -.02)], [.075, .03, .006])], ROOTC, voxel=.011, smooth=6, tris=1800, colorfn=skin(.42))
    n0 = len(m.bm.faces)
    crown(m, 8, .44, .17, (-1, -.6, -.18, 0, .18, .6, 1), 2, 8, 5, (0, .57, 0), 'Leafy', fold=.3, recurve=.08)
    tag(m.parts[0], 3, n0)
    regional(m.parts[0], {0: 80, 3: 30})
    m.lathe([(0, .02), (.03, .016), (.045, 0)], '8a6238', 'Paint', (0, .585, 0))
    face(m, .45, .156, 1.3, 'scream')
    # lane L1: feet lowered .035 -> .028 so the soles touch the ground (they hovered 7 mm)
    for s, nm in ((-1, 'LegL'), (1, 'LegR')):
        p = m.part(nm, (s * .07, .26, 0))
        p.blend([('limb', [(s * .065, .30, 0), (s * .085, .18, .01), (s * .082, .07, 0)], [.042, .027, .026]), ('ball', (s * .085, .028, .025), .038, (.95, .75, 1.5))], ROOTC, voxel=.006, colorfn=lambda c, b: mixc(hexc('a8285a'), hexc('7a1240'), max(0, min(1, (.2 - c.y) / .2))))
    for s, nm in ((-1, 'ArmL'), (1, 'ArmR')):
        p = m.part(nm, (s * .16, .42, 0))
        p.blend([('limb', [(s * .13, .42, 0), (s * .24, .49, .02), (s * .30, .61, .03)], [.032, .022, .019]), ('ball', (s * .302, .625, .03), .03)] +
                [('limb', [(s * .302, .63, .03), (s * (.302 + k * .030), .668, .032), (s * (.302 + k * .042), .70, .032)], [.014, .012, .010]) for k in (-1, 0, 1)], ROOTC, voxel=.005, smooth=2, colorfn=lambda c, b: mixc(hexc('a8285a'), hexc('d65a8a'), max(0, min(1, (c.y - .45) / .25))))

    # Boom beet: swollen, cracked, glowing, on a short fuse.
    m = Model('BoomBeet', 'Beets', angle=80)
    def hot(c, b):
        n = noise.noise(Vector((c.x * 14, c.y * 14, c.z * 14)))
        return mixc(mixc(hexc('2b0b16'), hexc('6b1230'), .5 + n), hexc('b8401e'), max(0, min(1, (-c.y - .02) / .25)) * .5)
    bulb(m, 32, scale=(1.5, 1.2, 1.5), pos=(0, .18, 0), fn=hot, mat='Glaze')
    r = random.Random(4)
    for i in range(7):
        a = 2.3 + i / 6 * 4.85
        pts = []
        for j in range(6):
            y = .265 - j * .052
            u = (y - .18) / 1.2
            rr = 1.5 * next((r0 + (r1 - r0) * (y0 - u) / (y0 - y1) for (r0, y0), (r1, y1) in zip(BULB[4:], BULB[5:]) if y1 <= u <= y0), .07) + .001
            aa = a + (-1) ** j * r.uniform(.03, .13)
            pts.append((rr * math.cos(aa), y, rr * math.sin(aa)))
        m.tube(pts, [.003, .009, .0105, .009, .007, .002], 'ff8a1e', 'Emit', 6, vary=0)
    m.cyl(.04, .05, '4a4d57', 'Metal', (0, .31, 0), bevel=.008)
    m.tube([(0, .32, 0), (.02, .38, .01), (-.02, .44, .02), (.03, .5, 0)], .0125, 'd8c49a', 'Cloth', 10, curve=4)
    m.ball(.026, 'ffe27a', 'Emit', (.03, .515, 0), vary=0)
    for k in range(6):
        a = k * 1.047; m.tube([(.03 + math.cos(a) * .02, .515, math.sin(a) * .02), (.03 + math.cos(a) * .055, .53 + .02 * (k % 2), math.sin(a) * .055)], [.007, .001], 'ffb33a', 'Emit', 5, vary=0)
    face(m, .2, .213, 1.4, 'angry', snap=True)

    # Giant beet (the one stuck in the rock on the little island).
    m = Model('GiantBeet', 'Beets', angle=80)
    bulb(m, 48, BULBS, scale=(10, 11, 10), mat='Paint', fn=lambda c, b: fieldroot(Vector((c.x, c.y + LIFT + .018, c.z)), b))
    tag(m.parts[0], 1)
    n0 = len(m.bm.faces)
    crown(m, 13, 6.2, 2.4, (-1, -.72, -.4, -.14, 0, .14, .4, .72, 1), 3, 12, 8, (0, .95, 0), 'Leafy', fold=.3, recurve=.08, seat=surf(BULBS, 48, (10, 11)))
    tag(m.parts[0], 3, n0)
    regional(m.parts[0], {1: 80, 3: 30}, smooth=(1,))

    figurines()

    # Crate contents.
    m = Model('BeetPile', 'Beets', angle=80)
    r = random.Random(11)
    for ix in range(5):
        for iz in range(4):
            p, rt = (-.3 + ix * .15 + r.uniform(-.03, .03), r.uniform(-.02, .05), -.2 + iz * .135), (r.uniform(40, 120), r.uniform(0, 360), 0)
            bulb(m, 12, ROOT0, (.8, .8, .8), p, fieldroot, rt, 'Paint', exact=True)
            M = Matrix.Translation(p) @ Euler([math.radians(x) for x in rt], 'YXZ').to_matrix().to_4x4() @ Matrix.Diagonal((.8, .8, .8, 1))
            for k in range(3):      # the leaves were twisted off, leaving short red stubs
                a = k * 2.1 + r.uniform(0, 1)
                m.tube([M @ Vector((math.cos(a) * .012, .11, math.sin(a) * .012)), M @ Vector((math.cos(a) * .03, .16, math.sin(a) * .03))], [.009, .007], RIB, 'Paint', 5, exact=True, vary=.1)


def figurines():
    """Ten collectable beets in silly outfits, each on a brass-rimmed wooden base."""
    def fig(name, body=None, mood='happy', arms=True, leaves=False, mat='Paint'):
        m = Model('Fig_' + name, 'Figurines', angle=70, aodist=.12)
        m.lathe([(0, 0), (.135, 0), (.14, .006), (.136, .016), (.128, .022), (.128, .03), (0, .03)], '7a4c2a', 'Wood',
                colorfn=lambda c, b: mixc(mixc(hexc('4a2a16'), hexc('9a6438'), min(1, c.y / .026)), hexc('5e3820'), .3 * (.5 + .5 * math.sin(math.hypot(c.x, c.z) * 260))))
        m.box((.07, .015, .004), 'e8b838', 'Metal', (0, .012, .1375), (-14, 0, 0), bevel=.0015, vary=0)      # a little brass name plate
        m.torus(.131, .0055, 'f2c230', 'Metal', (0, .024, 0), seg=40, rs=8)
        c0 = hexc(body) if body else None
        fn = (lambda c, b: mixc(mixc(c0, (0, 0, 0), .28), tuple(min(1, x * 1.25 + .04) for x in c0), max(0, min(1, (c.y - .04) / .22)))) if body else (lambda c, b: mixc(rootcol(Vector((c.x, (c.y - .178) * .9, c.z)), b), hexc('e0608c'), .15))
        sh = [('ball', (0, .165, 0), .138, (1.03, .98, 1.0)), ('ball', (0, .10, 0), .105)]
        if arms:
            for s in (-1, 1): sh += [('limb', [(s * .12, .165, .01), (s * .170, .135, .035), (s * .158, .105, .085)], [.021, .017, .016]), ('ball', (s * .155, .104, .092), .022)]
        for s in (-1, 1): sh.append(('ball', (s * .055, .042, .05), .036, (1, .55, 1.35)))
        m.blend(sh, ROOTC, mat, voxel=.007, smooth=4, tris=1800, colorfn=fn)
        face(m, .19, .134, 1.12, mood)
        if leaves: crown(m, 7, .21, .08, (-1, -.55, 0, .55, 1), 2, 7, 9, (0, .292, 0), 'Leafy')
        return m
    ring = lambda n, R, o=0: [(math.cos(i / n * 6.283 + o) * R, math.sin(i / n * 6.283 + o) * R) for i in range(n)]
    top = .272

    m = fig('Farmer')
    m.lathe([(0, .095), (.055, .094), (.078, .085), (.086, .06), (.088, .012), (.10, .003), (.15, -.004), (.168, .004), (.166, .010), (.12, .010), (0, .004)], 'e6bb62', 'Hay', (0, top, 0), (-5, 0, 4))
    m.lathe([(.0885, .012), (.0905, .014), (.0895, .032), (.087, .034)], 'b5342c', 'Cloth', (0, top, 0), (-5, 0, 4))
    m.tube([(.10, .168, .105), (.135, .21, .16), (.15, .235, .19)], .0035, 'cfa64a', 'Hay', 6)
    m.tube([(-.075, .098, .112), (0, .082, .140), (.075, .098, .112)], .012, 'd8342c', 'Cloth', 10, curve=4); m.blend([('ball', (0, .07, .143), .02, (1.2, 1, .4))], 'd8342c', 'Cloth', voxel=.004, tris=150)

    m = fig('King')
    m.lathe([(.074, 0), (.079, .004), (.079, .014), (.075, .018), (.077, .046), (.071, .046), (.069, .004)], 'f2c230', 'Metal', (0, top - .004, 0))
    for i, (x, z) in enumerate(ring(5, .074, .3)):
        m.lathe([(.017, 0), (.011, .022), (.004, .046), (0, .05)], 'f2c230', 'Metal', (x, top + .036, z)); m.ball(.010, 'e0304a', 'Glaze', (x, top + .09, z)); m.ball(.008, ('3a7ae0', '35b56a')[i % 2], 'Glaze', (x * 1.06, top + .022, z * 1.06))
    m.ball(.062, 'a3205a', 'Cloth', (0, top + .022, 0), scale=(1, .72, 1))
    m.blend([('limb', [(-.11, .235, -.07), (0, .245, -.135), (.11, .235, -.07)], [.02, .026, .02]), ('limb', [(0, .22, -.14), (0, .12, -.165), (0, .045, -.17)], [.05, .075, .08])], 'b5243c', 'Cloth', voxel=.008, colorfn=lambda c, b: hexc('f6efe2') if c.y > .222 else hexc('b5243c'))

    m = fig('Wizard')
    m.lathe([(0, .25), (.010, .235), (.022, .19), (.040, .13), (.062, .07), (.082, .022), (.094, .008), (.145, -.006), (.166, .0), (.164, .007), (.10, .016), (0, .01)], '4348b8', 'Cloth', (0, top, 0), (-6, 0, 7), colorfn=lambda c, b: mixc(b, hexc('6a50d8'), max(0, min(1, c.y / .25))))
    m.lathe([(.0835, .022), (.0855, .024), (.078, .04), (.076, .04)], 'f2c230', 'Cloth', (0, top, 0), (-6, 0, 7))
    for x, y, z in ((-.02, .09, .058), (.034, .065, .062), (-.004, .145, .034)): m.prism([(math.sin(k * .6283) * (.012 if k % 2 == 0 else .005), math.cos(k * .6283) * (.012 if k % 2 == 0 else .005)) for k in range(10)], .005, 'ffe066', 'Emit', (x - .012, top + y, z + .012), (-22, 0, 7), vary=0)
    m.blend([('ball', (0, .105, .135), .04, (1.1, 1, .5)), ('limb', [(0, .1, .14), (0, .065, .15), (.006, .035, .145)], [.034, .022, .006])], 'f4f1ea', 'Cloth', voxel=.005)
    m.tube([(.162, .035, .105), (.158, .2, .10), (.155, .27, .098)], .007, '7a4c2a', 'Wood', 8); m.ball(.018, '7fe0ff', 'Emit', (.155, .285, .098))

    m = fig('Pirate')
    m.blend([('ball', (0, top + .01, 0), .085, (1, .75, .95)), ('limb', [(-.135, top + .028, .03), (-.06, top + .055, .085), (0, top + .075, .095), (.06, top + .055, .085), (.135, top + .028, .03)], [.016, .02, .022, .02, .016]), ('limb', [(-.135, top + .028, .03), (-.05, top + .03, -.07), (.05, top + .03, -.07), (.135, top + .028, .03)], [.016, .022, .022, .016])], '2a2a34', 'Cloth', voxel=.007)
    m.tube([(-.138, top + .038, .034), (-.06, top + .072, .096), (0, top + .096, .106), (.06, top + .072, .096), (.138, top + .038, .034)], .0045, 'f2c230', 'Metal', 8, curve=5)
    m.ball(.016, 'fffdf4', 'Paint', (0, top + .058, .114), scale=(1, 1, .5)); m.ball(.009, 'fffdf4', 'Paint', (0, top + .042, .114), scale=(1, .8, .5))
    for s in (-1, 1): m.ball(.004, '16161c', 'Paint', (s * .006, top + .058, .122)); m.tube([(-s * .018, top + .032, .112), (s * .018, top + .046, .112)], .0035, 'fffdf4', 'Paint', 6)
    m.ball(.037, '16161c', 'Cloth', (-.058, .19, .139), scale=(1, 1.1, .5)); m.tube([(-.095, .20, .115), (-.02, .235, .128), (.07, .258, .10)], .0035, '16161c', 'Cloth', 6, curve=4)
    m.torus(.014, .003, 'f2c230', 'Metal', (.142, .15, .03), (90, 0, 0), seg=16, rs=6)

    m = fig('Chef')
    m.lathe([(.072, 0), (.076, .004), (.077, .05), (.073, .054), (0, .054)], 'fbf8f0', 'Cloth', (0, top - .006, 0))
    m.blend([('ball', (x, top + .082, z), .050) for x, z in ring(7, .052)] + [('ball', (0, top + .10, 0), .06)], 'fbf8f0', 'Cloth', voxel=.006, smooth=2)
    m.tube([(-.05, .108, .125), (0, .088, .143), (.05, .108, .125)], .012, 'd8342c', 'Cloth', 10, curve=4); m.tube([(0, .09, .143), (.016, .06, .15)], [.011, .003], 'd8342c', 'Cloth', 8); m.tube([(0, .09, .143), (-.018, .062, .148)], [.011, .003], 'd8342c', 'Cloth', 8)
    m.tube([(.158, .105, .09), (.185, .20, .12)], .0055, '7a4c2a', 'Wood', 8); m.blend([('ball', (.192, .225, .128), .026, (1, 1.2, .55))], 'a9b0ba', 'Metal', voxel=.004)

    m = fig('Viking')
    m.lathe([(0, .098), (.04, .092), (.076, .068), (.096, .03), (.099, .004), (.095, 0)], 'a2a9b4', 'Metal', (0, top - .026, 0)); m.torus(.098, .0085, 'd9a441', 'Metal', (0, top - .02, 0), seg=36, rs=10)
    for k in range(2): m.tube([(math.cos(t) * .0985 * (k == 0), top - .022 + math.sin(t) * .096, math.cos(t) * .0985 * (k == 1)) for t in [i / 10 * math.pi for i in range(11)]], .006, 'd9a441', 'Metal', 8)
    for s in (-1, 1): m.tube([(s * .09, top + .004, 0), (s * .145, top + .018, 0), (s * .172, top + .06, .004), (s * .168, top + .11, .010)], [.026, .021, .013, .002], 'f2e9cf', 'Glaze', 14, curve=5); m.torus(.026, .0055, 'd9a441', 'Metal', (s * .098, top + .006, 0), (0, 0, 90), seg=20, rs=8)
    m.blend([('ball', (0, .105, .128), .05, (1.5, .75, .45)), ('limb', [(0, .10, .136), (0, .07, .146), (.004, .035, .142)], [.045, .03, .006]), ('limb', [(0, .132, .140), (.045, .126, .134), (.08, .138, .115)], [.015, .014, .004]), ('limb', [(0, .132, .140), (-.045, .126, .134), (-.08, .138, .115)], [.015, .014, .004])], 'e08a2e', 'Cloth', voxel=.005)

    m = fig('Astronaut', None)
    m.ball(.172, 'dff2fa', 'Glass', (0, .205, 0), sub=4)
    m.lathe([(.150, 0), (.162, .005), (.165, .016), (.160, .028), (.148, .032)], 'f2f2f4', 'Paint', (0, .088, 0)); m.torus(.163, .006, 'e07b28', 'Paint', (0, .104, 0), seg=40, rs=8)
    m.box((.14, .16, .06), 'f2f2f4', 'Paint', (0, .17, -.185), bevel=.018, seg=3)
    for s in (-1, 1): m.cyl(.022, .12, 'a9b0ba', 'Metal', (s * .038, .17, -.225), bevel=.008)
    m.tube([(.06, .36, -.04), (.07, .43, -.045)], .004, 'a9b0ba', 'Metal', 8); m.ball(.012, 'ff3a3a', 'Emit', (.07, .437, -.045))

    m = fig('Ninja', None, 'angry')
    m.lathe([(.1405, .012), (.1485, .026), (.1490, .052), (.139, .078), (.112, .110), (.068, .134), (0, .144)], '26262f', 'Cloth', (0, .163, 0)); m.lathe([(.1445, -.052), (.1500, -.030), (.1485, -.012), (.1445, -.010)], '26262f', 'Cloth', (0, .163, 0))
    m.torus(.1495, .0085, 'c22a3a', 'Cloth', (0, .232, 0), seg=40, rs=8, scale=(.965, 1.5, .965))
    for s in (-1, 1): m.tube([(0, .232, -.142), (s * .03, .215, -.185), (s * .05, .175, -.215), (s * .075, .165, -.25)], [.008, .012, .012, .004], 'c22a3a', 'Cloth', 8, flat=.35, curve=4)
    m.tube([(.10, .06, -.12), (-.12, .34, -.145)], .0075, 'b8bec8', 'Metal', 8); m.tube([(-.095, .308, -.1425), (-.13, .353, -.146)], .0105, '3a1a1e', 'Cloth', 10)

    m = fig('Cactus', '4da552')
    for i in range(54):
        y = 1 - 2 * (i + .5) / 54; a = i * 2.39996; q = math.sqrt(1 - y * y)
        x_, z_ = math.cos(a) * q, math.sin(a) * q
        if y < -.5 or z_ > .5 and y < .6: continue
        m.tube([(x_ * .134, .165 + y * .13, z_ * .132), (x_ * .163, .165 + y * .158, z_ * .160)], [.0034, .0008], 'fbf6dc', 'Paint', 5, exact=True, vary=0)
    for k in range(8): a = k / 8 * 6.283; m.ball(.022, 'f06aa8', 'Paint', (math.cos(a) * .026, top + .036, math.sin(a) * .026), scale=(1, .5, 1))
    m.ball(.015, 'ffe066', 'Paint', (0, top + .043, 0)); m.lathe([(.145, .0), (.155, .008), (.155, .03), (.142, .032), (.135, .012)], 'c96a3a', 'Paint', (0, .028, 0))

    m = fig('Golden', 'f0a81e', leaves=True, mat='Metal')


if __name__ == '__main__':
    reset(); build()
    finish_all(os.path.join(ROOT, 'blender', 'beets.blend'), sys.argv[-1] if sys.argv[-1].endswith('.png') else None)
