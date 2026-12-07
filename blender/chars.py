"""The people of Beetsburg. One FBX each in Models/Characters, pivot at the feet, facing +Z.

Every character has the same named parts so one script can animate them all:
  <root>   feet, legs and anything that never moves
  Head     the head, or for one-blob vegetables the whole body (pivot at the hips; tilt it a few degrees)
  EyeL/R   pivot at the eye centre: scale Y towards 0.1 to blink
  BrowL/R  pivot at the brow centre: move Y to emote
  Mouth    pivot on the top lip: scale Y 0.15 (closed) .. 1 (rest smile) .. 1.8 (shout)
  ArmL/R   pivot at the shoulder
All parts hang straight off the root (see flat()): nested parts don't survive the FBX export.
Bolt is a robot: his face is the `Screen` part, like the other robots.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *
import beets

LITE = 1.0      # collect.py turns this down for bobbleheads


def SEG(n):
    """Sides for a round shape seen close in conversations (more), or on a bobblehead shelf (fewer)."""
    return max(8, int(n * (1.5 if LITE >= 1 else LITE)))
INK, WHITE, BLUSH = '2a0e18', 'fffdf6', 'f27b98'
GOLD, BRASS, STEEL, STEELD, DARK = 'f2c230', 'e0a93e', 'b4bcc7', '4b515b', '2b2d35'
LEATHER, LEATHERD = '8a5530', '5a3420'


# ---------------------------------------------------------------- frames and small shapes
def Fr(pos=(0, 0, 0), yaw=0, pitch=0, roll=0, scale=(1, 1, 1)):
    """Translate, then yaw about Y, pitch about X (positive tips +Z down), roll about Z, then scale."""
    return (Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(yaw), 4, 'Y') @
            Matrix.Rotation(math.radians(pitch), 4, 'X') @ Matrix.Rotation(math.radians(roll), 4, 'Z') @ Matrix.Diagonal((*scale, 1)))


def sph(p, r, c, mat='Paint', M=None, seg=12, rings=None, pos=(0, 0, 0), scale=(1, 1, 1), **kw):
    """UV sphere with an exact side count (beetlib's icosphere jumps to 1280 tris above 3 cm)."""
    rings = rings or max(4, seg // 2)
    prof = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    prof[0], prof[-1] = (0, -r), (0, r)
    kw.setdefault('vary', 0)
    return p.lathe(prof, c, mat, seg=seg, exact=True, matrix=M if M is not None else Fr(pos, scale=scale), **kw)


def cap(p, r, a0, a1, c, mat='Paint', M=None, seg=16, rings=5, **kw):
    """Part of a sphere between polar angles a0..a1 (degrees from the top): lids, domes."""
    prof = [(r * math.sin(math.radians(a0 + (a1 - a0) * i / rings)), r * math.cos(math.radians(a0 + (a1 - a0) * i / rings))) for i in range(rings + 1)]
    kw.setdefault('vary', 0)
    return p.lathe(prof, c, mat, seg=seg, exact=True, matrix=M, **kw)


def bent(p, outline, depth, c, mat, M, R=1e9, Rv=None, bevel=0.0, **kw):
    """Outline (x, y) extruded along Z, bent back onto a ball of radius R so it hugs a face."""
    b = bmesh.new()
    f = b.faces.new([b.verts.new((x, y, -depth / 2)) for x, y in outline])
    ex = bmesh.ops.extrude_face_region(b, geom=[f])
    bmesh.ops.translate(b, verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, depth))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    light = set()
    if bevel:
        es = [e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.5]
        light = set(bmesh.ops.bevel(b, geom=es, offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)['faces'])
    big = [g for g in b.faces if len(g.verts) > 4]
    # poke gives each cap a centre vertex so it bends with the rest. The fan from that vertex only works if every rim
    # edge faces it; from the centroid a smile's dipped top edge or a zigzag bolt does not, and the fan folds back over
    # itself (coplanar overlapping triangles: flicker and dark folds, lane L1). So the centre goes to the most central
    # point that does see every edge (same tris as before); a cap with no such point is ear-clipped and its inner
    # diagonals split once so it still bends.
    def sees(g, c):
        n = g.normal
        return min((l.vert.co - c).cross(l.link_loop_next.vert.co - c).dot(n) for l in g.loops)
    def kernel(g):
        c0 = g.calc_center_median()
        if sees(g, c0) > 0: return c0
        lo = Vector([min(v.co[i] for v in g.verts) for i in range(3)]); hi = Vector([max(v.co[i] for v in g.verts) for i in range(3)])
        best, bs = None, 0
        for i in range(1, 16):
            for j in range(1, 16):
                c = Vector((lo.x + (hi.x - lo.x) * i / 16, lo.y + (hi.y - lo.y) * j / 16, c0.z))
                sc = sees(g, c) / max(1e-12, (c - c0).length * .3 + (hi - lo).length * .05)
                if sees(g, c) > 0 and (best is None or sc > bs): best, bs = c, sc
        return best
    ks = {g: kernel(g) for g in big}
    clip = [g for g in big if ks[g] is None]
    pk = [g for g in big if ks[g] is not None]
    if pk:
        for g in pk:
            k = ks[g]
            bmesh.ops.poke(b, faces=[g])['verts'][0].co = k
    if clip:
        t = bmesh.ops.triangulate(b, faces=clip, quad_method='BEAUTY', ngon_method='BEAUTY')
        tf = set(t['faces'])
        long_ = math.sqrt(8 * min(R, Rv or R) * .0004)     # an inner edge sags l^2/8R off the bend: split those over 0.4 mm
        inner = list({e for f in tf for e in f.edges if len(e.link_faces) == 2 and all(ff in tf for ff in e.link_faces) and e.calc_length() > long_})
        if inner: bmesh.ops.subdivide_edges(b, edges=inner, cuts=1, use_grid_fill=False)
    Rv = Rv or R
    for v in b.verts:
        v.co.z -= v.co.x ** 2 / (2 * R) + v.co.y ** 2 / (2 * Rv)
    kw.setdefault('vary', 0)
    return p.add(b, c, mat, matrix=M, light=light, smooth=kw.pop('smooth', False), **kw)


def grow(outline, d, miter=2.0):
    """The outline pushed out by d on every edge: an even sticker border (scaling about the centre left one edge of the
    bolt with no border, its walls flush with the bolt's: flicker, lane L1). Notches take the exact mitre; points
    sharper than `miter` are cut square so the border stays d wide right to the tip."""
    n = len(outline)
    area = sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1] for i in range(n))
    sg = 1 if area > 0 else -1
    P = [Vector((x, y)) for x, y in outline]
    out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        e1, e2 = (b - a).normalized(), (c - b).normalized()
        n1, n2 = Vector((e1.y, -e1.x)) * sg, Vector((e2.y, -e2.x)) * sg
        m = n1 + n2
        convex = (e1.x * e2.y - e1.y * e2.x) * sg > 0
        if m.length < 1e-9 or (convex and 2 / m.length > miter):
            out += [tuple(b + n1 * d), tuple(b + n2 * d)]
        else:
            q = b + m.normalized() * d / (m.length / 2)
            out.append((q.x, q.y))
    return out


def snapto(part, pts, n, sink=0.0, reach=.08):
    """Put points on part's skin as built so far: cast from outside along -n and land `sink` under the hit. For details
    on lumpy, ridged bodies (Mother's bark), where the Body profile is not where the skin really is (lane L1)."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromBMesh(part.bm)
    n = Vector(n).normalized()
    out = []
    for p in pts:
        p = Vector(p)
        hit = tree.ray_cast(p + n * reach, -n, reach * 2)[0]
        out.append(hit - n * sink if hit is not None else p)
    return out


def stitches(p, pts, c='f4ead0', every=.018, size=(.0025, .0025, .009), M=None, mat='Cloth'):
    """Little dashes along a polyline: seams on hats, aprons and bags."""
    P = [Vector(q) for q in pts]
    L = [0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    s = every / 2
    while s < L[-1]:
        i = max(j for j in range(len(L) - 1) if L[j] <= s)
        t = (s - L[i]) / max(1e-6, L[i + 1] - L[i])
        q = P[i].lerp(P[i + 1], t)
        d = (P[i + 1] - P[i]).normalized()
        R = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
        mm = Matrix.Translation(q) @ R
        p.box(size, c, mat, matrix=(M @ mm) if M is not None else mm, bevel=0, vary=0)
        s += every


def polar(p, rin, rout, yfn, c, mat='Cloth', M=None, thick=.012, na=40, nr=4, colorfn=None, **kw):
    """A brim: polar grid from radius rin to rout(a), height yfn(a, s) with s 0..1 across it, given thickness."""
    b = bmesh.new()
    rows = []
    for j in range(nr + 1):
        s = j / nr
        row = []
        for i in range(na):
            a = i / na * math.tau
            r = rin + (rout(a) - rin) * s
            row.append(b.verts.new((r * math.sin(a), yfn(a, s), r * math.cos(a))))
        rows.append(row)
    for j in range(nr):
        for i in range(na):
            k = (i + 1) % na
            b.faces.new((rows[j][i], rows[j][k], rows[j + 1][k], rows[j + 1][i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces:
        if f.normal.y < 0: f.normal_flip()
    bmesh.ops.solidify(b, geom=b.faces[:], thickness=thick)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    kw.setdefault('vary', 0)
    return p.add(b, c, mat, matrix=M if M is not None else Matrix(), colorfn=colorfn, **kw)


def leaf2(p, ang, tilt, L, W, stem, dk, lt, n=7, curl=.6, pos=(0, 0, 0), seed=0, stalk=.4, across=2, vein=None, ruff=.16, mat='LeafHair', twist=0):
    """beets.leaf with any colours: a stalk that becomes a midrib in a ruffled blade."""
    r = random.Random(seed)
    stem, dk, lt = col(stem), col(dk), col(lt)
    vein = col(vein) if vein else stem
    verts, faces, cols = [], [], []
    y, o, t = 0.0, 0.0, tilt
    ca, sa = math.cos(ang), math.sin(ang)
    ss = [i / across for i in range(-across, across + 1)]
    ph = r.uniform(0, 6.28)
    for i in range(n + 1):
        f = i / n
        g = max(0, (f - stalk) / (1 - stalk))
        w = W * (.05 - .015 * f / max(stalk, 1e-3)) if f <= stalk else W * (.10 + .90 * math.sin(min(1, g * 1.02) ** .62 * math.pi)) * .5
        if i == n: w = W * .03
        up = w * .42
        for s in ss:
            a = abs(s)
            ruffle = math.sin(g * 15 + ph + (2 if s > 0 else 0)) * ruff * w * a * a if g > 0 and i < n else 0
            tw = twist * s * w * f
            px, pz = o * ca - s * w * sa, o * sa + s * w * ca
            verts.append((px + pos[0], y + (a ** 1.5 * up + ruffle + tw) * math.cos(t) + pos[1], pz + pos[2]))
            k = mixc(dk, lt, min(1, .12 + f * .62 + .30 * a * a))
            if across > 2 and 0 < a < 1 and i % 2 == 0: k = mixc(k, vein, .3 * (1 - a) + .08)
            if s == 0 and f < .9: k = mixc(vein, k, max(0, g - .55) * 1.6)
            if f <= stalk: k = mixc(stem, mixc(stem, (1, 1, 1), .3), .45 * (1 - a))
            cols.append(k)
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
    p.poly(verts, faces, dk, mat, recalc=False, vary=0, colorfn=lambda c, b: look.get(tuple(round(x, 4) for x in c), b))


def tuft(p, at, n, L, W, stem, dk, lt, seed=0, spread=.45, curl=.7, across=2, nseg=7, **kw):
    r = random.Random(seed)
    for i in range(n):
        a = i * 2.39996 + r.uniform(-.3, .3)
        leaf2(p, a, spread * r.uniform(.5, 1.3), L * r.uniform(.8, 1.15), W * r.uniform(.85, 1.15), stem, dk, lt, nseg, curl * r.uniform(.7, 1.3), at, seed * 13 + i, across=across, **kw)


def flower(p, F, r, c, cc, rot=0):
    """Five round petals cut from one thin plate, with a domed middle."""
    o = [(math.cos(t) * r * (.55 + .45 * abs(math.cos(t * 2.5))), math.sin(t) * r * (.55 + .45 * abs(math.cos(t * 2.5)))) for t in [i / 20 * math.tau + math.radians(rot) for i in range(20)]]
    bent(p, o, r * .12, c, 'Paint', F, r * 4)
    sph(p, r * .3, cc, 'Paint', F @ Fr((0, 0, r * .06), scale=(1, 1, .5)), 8, 4)


# ---------------------------------------------------------------- vegetable bodies
class Body:
    """A surface of revolution through [(radius, y)], smoothed. Knows its own surface, so faces and clothes sit on it."""

    def __init__(self, prof, sx=1.0, sz=1.0, k=2, x=0.0, z=0.0):
        q, _ = spline([(r, y, 0) for r, y in prof], [0] * len(prof), k)
        self.prof = [(max(0.0, v.x), v.y) for v in q]
        self.sx, self.sz, self.x, self.z = sx, sz, x, z
        self.byy = sorted(self.prof, key=lambda t: t[1])

    def R(self, y):
        P = self.byy
        if y <= P[0][1]: return P[0][0]
        for (r0, y0), (r1, y1) in zip(P, P[1:]):
            if y0 <= y <= y1: return r0 + (r1 - r0) * (y - y0) / max(1e-6, y1 - y0)
        return P[-1][0]

    def top(self): return self.byy[-1][1]

    def at(self, y, yaw, out=0.0, aim=1.0, pitch=0.0):
        """Frame on the surface at height y, yaw degrees round from the front. aim<1 turns features towards the front."""
        a = math.radians(yaw)
        r = self.R(y) + out
        pos = Vector((self.x + r * self.sx * math.sin(a), y, self.z + r * self.sz * math.cos(a)))
        d = (self.R(y + .01) - self.R(y - .01)) / .02
        pt = math.degrees(math.atan(d)) * .8
        return Fr(pos, yaw * aim, pt + pitch)

    def mesh(self, p, c, mat='Paint', colorfn=None, seg=32, ridge=None, lump=0.0, seed=0, grow=0.0, arc=None, shade=0.0, **kw):
        if shade:   # darker towards the ground, a touch lighter on top, so a round body reads as round
            y0, y1, f0 = self.byy[0][1], self.byy[-1][1], colorfn
            def colorfn(q, b_, f0=f0):
                k = f0(q, b_) if f0 else b_
                t = max(0, min(1, (q.y - y0) / max(1e-4, y1 - y0)))
                return tuple(min(1, x * (1 - shade * (1 - t) ** 1.6 + shade * .25 * t * t)) for x in k)
        b = bmesh.new()
        rings = []
        n = seg + (1 if arc else 0)
        for r0, y in self.prof:
            if r0 + grow < 1e-5 and not arc:
                rings.append([b.verts.new((self.x, y, self.z))])
                continue
            ring = []
            for i in range(n):
                a = (arc[0] + (arc[1] - arc[0]) * i / seg) if arc else i / seg * math.tau
                rr = r0 + grow
                if ridge: rr *= 1 + ridge(a, y)
                v = Vector((rr * self.sx * math.sin(a), y, rr * self.sz * math.cos(a)))
                if lump and r0 > 1e-4:
                    v *= 1 + lump * noise.noise(Vector((math.sin(a) * 2.2, y * 6, math.cos(a) * 2.2 + seed)))
                ring.append(b.verts.new(v + Vector((self.x, 0, self.z))))
            rings.append(ring)
        for A, B in zip(rings, rings[1:]):
            for i in range(n if not arc else seg):
                j = (i + 1) % n
                vs = ([A[0]] if len(A) == 1 else [A[i], A[j]]) + ([B[0]] if len(B) == 1 else [B[j], B[i]])
                if len(set(vs)) >= 3: b.faces.new(vs)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        kw.setdefault('vary', 0)
        return p.add(b, c, mat, colorfn=colorfn, **kw)

    def ring(self, p, y, c, mat='Cloth', r=.012, flat=3.0, out=.004, tilt=(0, 0), wob=0.0, seg=32, **kw):
        """A band hugging the body at height y, optionally tilted (x slope, z slope)."""
        pts = []
        for i in range(seg):
            a = i / seg * math.tau
            x, z = math.sin(a), math.cos(a)
            yy = y + tilt[0] * x + tilt[1] * z + wob * math.sin(a * 5)
            R = self.R(yy) + out + r
            pts.append((self.x + R * self.sx * x, yy, self.z + R * self.sz * z))
        return p.tube(pts, r, c, mat, kw.pop('rs', 6), closed=True, flat=flat, exact=True, **kw)


def felt(dk, lt, n=.25, ns=30.0):
    """Worn felt or cloth in local coordinates: mottled, lighter where it is high or far out (edges catch wear)."""
    dk, lt = col(dk), col(lt)
    def f(v, b):
        k = mixc(dk, lt, max(0, min(1, .35 + .65 * (math.hypot(v.x, v.z) / .3) ** 3 + v.y * 1.5)) * .7)
        return mixc(k, mixc(k, (1, 1, 1), .3), n * max(0, noise.noise(v * ns)))
    return f


def grad(stops, n=0.0, ns=5.0, seed=0.0, rings=0.0, rf=60.0, spots=None):
    """Vertical colour ramp [(y, colour)], with noise mottling, growth rings and optional freckles."""
    S = [(y, col(c)) for y, c in stops]

    def f(c, b):
        y = c.y
        if y <= S[0][0]: k = S[0][1]
        elif y >= S[-1][0]: k = S[-1][1]
        else:
            for (y0, c0), (y1, c1) in zip(S, S[1:]):
                if y0 <= y <= y1:
                    t = (y - y0) / (y1 - y0); k = mixc(c0, c1, t * t * (3 - 2 * t)); break
        if n:
            v = noise.noise(Vector((c.x * ns, c.y * ns, c.z * ns + seed)))
            k = tuple(min(1, max(0, x * (1 + n * v))) for x in k)
        if rings:
            k = tuple(x * (1 - rings * (.5 + .5 * math.sin(c.y * rf + noise.noise(c * 8) * 2))) for x in k)
        if spots:
            sc, sz, amt = spots
            v = noise.noise(Vector((c.x * sz, c.y * sz, c.z * sz + 7)))
            if v > .45: k = mixc(k, col(sc), amt)
        return k
    return f


# ---------------------------------------------------------------- faces
def eye(m, head, nm, F, r, iris='6b4a2a', look=(0, 0), lid=0, lidc='888888', lash=0, low=0, glint=1.0):
    """Big glossy cartoon eye in its own part. F is a frame on the skin, z out of the face."""
    L = lambda n: max(4, int(n * LITE))
    c = F @ Vector((0, 0, -r * .1))
    e = m.part(nm, c, head)
    E = F @ Fr((0, 0, r * .04))
    sx = 1 if nm == 'EyeR' else -1
    # ink rim that hugs the white where it meets the skin: a heavy upper lash line thinning to a hairline below
    ring, rr = [], []
    for i in range(L(28)):
        a = i / L(28) * math.tau
        up = max(0.0, math.sin(a))
        ring.append(E @ Vector((math.cos(a) * r * .9, math.sin(a) * r * 1.07 + up * r * .04, -r * .02 + up * r * .03)))
        rr.append(r * (.045 + (.03 if lid else .1) * up ** 1.5 + .03 * max(0, math.cos(a) * sx) * up))
    e.tube(ring, rr, INK, 'Paint', L(5) if LITE >= 1 else 3, closed=True, exact=True, vary=0)
    # the white, shaded cool under the lid and towards the corners so it reads as a ball, not a sticker
    def white(v, b):     # v: the sphere's own coordinates, y up the face
        k = max(0, min(1, (v.y / r + .05) * 1.3)) ** 1.5 * .75 + max(0, abs(v.x) / r - .5) * .9
        return mixc(col(WHITE), col('aab6d6'), min(.8, k))
    sph(e, r, WHITE, 'Eye', E @ Fr((0, 0, -r * .3), scale=(1, 1.2, .62)), L(16), colorfn=white)
    lx, ly = look[0] * r * .2, look[1] * r * .2 - low * r
    # iris: a dome facing out of the face; pupil, limbal ring, lighter lower crescent and fine streaks, all in vertex colour
    I = E @ Fr((lx, ly, r * .22), pitch=90, scale=(1, 1, 1.1))
    ic = col(iris)
    ri = r * .64
    def irisc(v, b):     # v: the dome's own coordinates, y out of the eye, z down
        d = math.hypot(v.x, v.z) / ri
        if d < .47: return mixc(col('0c0610'), col('2a1a2e'), max(0, d - .3) * 3)
        a = math.atan2(v.z, v.x)
        k = mixc(ic, (1, 1, 1), max(0, v.z / ri - .05) * .55)
        k = mixc(k, mixc(ic, (0, 0, 0), .55), max(0, -v.z / ri) * .6)
        k = mixc(k, mixc(ic, (1, 1, 1), .4), .25 * max(0, math.sin(a * 11 + d * 4)) * (1 - d))
        if d < .56: k = mixc(k, mixc(ic, (0, 0, 0), .45), (.56 - d) * 6)
        if d > .82: k = mixc(k, col('140a14'), min(1, (d - .82) * 5.5) * .85)
        return k
    prof = [(0, .2), (.3, .195), (.46, .185), (.48, .18), (.56, .17), (.7, .145), (.82, .11), (.86, .1), (.94, .07), (1, .04), (1, 0), (0, 0)]
    if LITE < 1: prof = [(0, .2), (.46, .185), (.48, .18), (.82, .11), (.86, .1), (1, .04), (0, 0)]
    n0 = len(e.bm.faces)
    e.lathe([(x * ri, y * ri) for x, y in prof], iris, 'Iris', matrix=I, seg=L(20), exact=True, colorfn=irisc, vary=0)
    irisuv(e, I, ri, n0)
    sph(e, r * .17 * glint, 'ffffff', 'Catch', E @ Fr((lx + r * .22, ly + r * .25, r * .37), scale=(1, 1.15, .35)), L(8), L(3))
    sph(e, r * .08 * glint, 'ffffff', 'Catch', E @ Fr((lx - r * .17, ly - r * .22, r * .35), scale=(1, 1, .35)), L(6), L(2))
    if lid:
        lc = col(lidc)
        th0 = math.cos(math.radians(lid)) * r * 1.1
        cap(e, r * 1.1, 0, lid, lidc, 'Skin', E @ Fr((0, 0, -r * .3), pitch=-14, scale=(1.04, 1.2, .72)), L(22), L(6),
            colorfn=lambda v, b: mixc(mixc(lc, (1, 1, 1), .12), mixc(lc, (0, 0, 0), .3), max(0, min(1, 1 - (v.y - th0) / (r * 1.1 - th0) * 1.6))))
        th = math.radians(lid)
        pts = [Vector((math.sin(th) * math.sin(a) * r * 1.13, math.cos(th) * r * 1.1 * 1.2, math.sin(th) * math.cos(a) * r * 1.13 * .72)) for a in [math.radians(-80 + 160 * i / 10) for i in range(11)]]
        pts = [Fr(pitch=-14) @ q for q in pts]
        e.tube([E @ Fr((0, 0, -r * .3)) @ q for q in pts], [r * (.04 + .08 * math.sin(math.pi * i / 10) ** .7) for i in range(11)], mixc(col(INK), col(lidc), .2), 'Paint', L(6), exact=True, vary=0, curve=2 if LITE >= 1 else 0)
    for k in range(lash):
        a = math.radians(28 + k * 22)
        sx = 1 if nm == 'EyeR' else -1
        q = Vector((math.cos(a) * r * 1.0 * sx, math.sin(a) * r * 1.18, -r * .05))
        d = Vector((sx * .8, .6, 0)).normalized()
        e.tube([E @ q, E @ (q + d * r * .3)], [r * .08, r * .02], INK, 'Paint', 5, exact=True, vary=0)
    return e


def irisuv(e, I, ri, n0):
    """UVs for the iris faces from n0 on: the place on the iris (x across, y down the face, 1 at the rim), which the
    game's Character shader uses to sink the iris behind the cornea and shade it under the lid."""
    Ii = I.inverted()
    e.bm.faces.ensure_lookup_table()
    for f in e.bm.faces[n0:]:
        for l in f.loops:
            q = Ii @ l.vert.co
            l[e.uv].uv = (q.x / ri, q.z / ri)


def brow(m, head, nm, F, w, c, th=.012, tilt=0, arch=.3, bushy=0):
    p = m.part(nm, F.translation, head)
    s = 1 if nm == 'BrowR' else -1
    pts = [F @ Fr(roll=tilt * s) @ Vector((s * w * t, w * arch * (1 - (t * 2) ** 2) * .5, 0)) for t in (-.5, -.2, .15, .5)]
    if bushy:
        p.blend([('limb', pts, [th * .8, th * 1.3, th * 1.2, th * .6])], c, 'Hair', voxel=th * .35, smooth=2, tris=170,
                colorfn=lambda q, b: mixc(b, (1, 1, 1), .25 * max(0, noise.noise(q * 300))))
    else:
        p.tube(pts, [th * .6, th, th * .9, th * .5], c, 'Hair', 6, curve=2, vary=0, exact=True)
    return p


def mouth(m, head, F, w, h, R=.25, smile=.25, teeth=True, tongue=True, gold=False, lip=None, crease='6a2034', skin=False):
    """D-shaped open smile on a thin bent plate. Pivot on the top lip, so scaling Y opens and shuts it."""
    p = m.part('Mouth', F.translation, head)
    if LITE >= 1 and crease:
        for s_ in (-1, 1):
            q0 = Vector((s_ * w * .5, smile * h * .4, 0))
            pts = [q0 + Vector((s_ * w * .02, h * .12, 0)), q0 + Vector((s_ * w * .09, h * .02, 0)), q0 + Vector((s_ * w * .07, -h * .14, 0))]
            cp = [F @ Fr((0, 0, -.002)) @ Vector((q.x, q.y, -q.x * q.x / (2 * R))) for q in pts]
            if skin: cp = snapto(head, cp, F.col[2].xyz, w * .012)      # on a lumpy face: lie in the skin, not above it
            head.tube(cp, [w * .012, w * .026, w * .01], crease, 'Paint', 6, exact=True, curve=3, vary=0)
    n = 10
    top = [(-w / 2 + w * i / n, smile * h * (2 * i / n - 1) ** 2) for i in range(n + 1)]
    bot = [(w / 2 * math.cos(math.pi * i / n), smile * h * math.cos(math.pi * i / n) ** 2 - h * math.sin(math.pi * i / n)) for i in range(1, n)]
    out = top + bot
    if lip: bent(p, [(x * 1.12, y * 1.1 + h * .04) for x, y in out], .006, lip, 'Paint', F @ Fr((0, 0, -.003)), R, bevel=.002)
    bent(p, out, .008, '4a0c1e', 'Paint', F, R, bevel=.0025 if LITE >= 1 else 0,
         colorfn=lambda v, b: mixc(col('2a0410'), col('8a2238'), max(0, min(1, -v.y / h * 1.2))))
    if teeth:
        tw = w * .78
        tt = [(-tw / 2 + tw * i / n, smile * h * (2 * i / n - 1) ** 2 * 1.02 - h * .03) for i in range(n + 1)]
        tb = [(x, y - h * .2) for x, y in reversed(tt)]
        bent(p, tt + tb, .004, 'fbf6ea', 'Glaze', F @ Fr((0, 0, .004)), R, colorfn=lambda v, b: mixc(b, col('d8cfc0'), max(0, min(1, abs(v.x) / tw * 2 - .4))))
        if gold: bent(p, [(w * .1, -h * .05), (w * .22, -h * .05), (w * .22, -h * .22), (w * .1, -h * .22)], .003, GOLD, 'Metal', F @ Fr((0, 0, .0065)), R)
    if tongue:
        e = [(math.cos(a) * w * .27, -h * .7 + math.sin(a) * h * .24) for a in [i / 16 * math.tau for i in range(16)]]
        bent(p, e, .004, 'e8607c', 'Paint', F @ Fr((0, 0, .004)), R)
    return p


def blush(p, F, r, c=BLUSH, skin=None):
    """A soft oval of colour pressed into the cheek: strongest in the middle, fading at the rim (towards skin if given)."""
    c0 = col(c)
    c1 = mixc(c0, col(skin), .55) if skin else mixc(c0, (1, 1, 1), .18)
    hi = mixc(c0, (1, 1, 1), .45)
    def f(v, b):
        d = math.hypot(v.x, v.z) / r
        k = mixc(c0, c1, max(0, min(1, (d - .45) * 2)))
        return mixc(k, hi, max(0, .7 - math.hypot(v.x + r * .3, v.z + r * .3) / r * 3))
    p.lathe([(0, r * .2), (r * .45, r * .18), (r * .8, r * .1), (r, 0), (r * .9, -r * .1), (0, -r * .1)], c, 'Blush',
            matrix=F @ Fr((0, 0, -r * .07), pitch=90, scale=(1, 1, .62)), seg=SEG(12), exact=True, colorfn=f, vary=0)


# ---------------------------------------------------------------- limbs
def _ell(p, r, axes):
    """A ball for blend(): an ellipsoid with semi-axes along three frame vectors, as near as an axis-aligned scale gets."""
    sc = tuple(max(.35, math.sqrt(sum((ax[i] * k) ** 2 for ax, k in axes))) for i in range(3))
    return ('ball', tuple(p), r, sc)


def handshapes(h, d, side, fwd, m, fist=False, thumb=1.0):
    """A cartoon glove hand: chunky palm, three sausage fingers that curl in, and a thumb.
    h wrist end of the palm, d along the arm, side out from the body, fwd the character's front."""
    d, side = d.normalized(), side.normalized()
    fw = (fwd - d * fwd.dot(d) - side * fwd.dot(side))
    fw = fw.normalized() if fw.length > 1e-4 else d.cross(side).normalized()
    inn = -side                     # palm faces the body
    out = [_ell(h + d * m * .15, m * .92, ((d, 1.0), (fw, .95), (side, .62)))]
    if fist:
        out[0] = _ell(h + d * m * .15, m * .95, ((d, .95), (fw, 1.0), (side, .78)))
        for k in (-1, 0, 1):        # rolled fingers: knuckles round the front of the fist
            k0 = h + d * m * .75 + fw * k * m * .36 + side * m * .1
            out.append(('limb', [tuple(k0), tuple(k0 + d * m * .25 + inn * m * .3), tuple(k0 + inn * m * .62 + d * m * .05)], [m * .3, m * .28, m * .26]))
        t0 = h + fw * m * .55 + inn * m * .1
        out.append(('limb', [tuple(t0), tuple(t0 + d * m * .45 + fw * m * .15 + inn * m * .25), tuple(t0 + d * m * .62 + inn * m * .55)], [m * .32, m * .28, m * .25]))
        return out
    for k, ln in ((-1, .9), (0, 1.0), (1, .85)):
        k0 = h + d * m * .7 + fw * k * m * .38
        k1 = k0 + d * m * .42 * ln + fw * k * m * .06 + inn * m * .08
        k2 = k1 + d * m * .3 * ln + inn * m * .2
        out.append(('limb', [tuple(k0), tuple(k1), tuple(k2)], [m * .31, m * .29, m * .26]))
    t0 = h + fw * m * .5 + inn * m * .1
    t1 = t0 + fw * m * .32 + d * m * .2 * thumb + inn * m * .12
    out.append(('limb', [tuple(t0), tuple(t1), tuple(t1 + d * m * .28 * thumb + fw * m * .05 + inn * m * .12)], [m * .34, m * .3, m * .27]))
    return out


def arm(m, parent, nm, pts, rs, c, hand=None, mitt=.04, fn=None, fist=False, voxel=.006, tris=380, thumb=1.0):
    """Shoulder to wrist through pts, with a mitten hand. Pivot at the shoulder."""
    a = m.part(nm, pts[0], parent)
    s = 1 if nm == 'ArmR' else -1
    P = [Vector(q) for q in pts]
    d = (P[-1] - P[-2]).normalized()
    h = P[-1] + d * mitt * .7
    side = Vector((s, 0, 0)) - d * d.x * s
    fwd = Vector((0, 0, 1))
    sh = [('limb', pts, rs)]
    hc = hand or c
    a.blend(sh, c, 'Skin', voxel=voxel, smooth=3, tris=tris // 2, colorfn=fn)
    hs = handshapes(h, d, side, fwd, mitt, fist, thumb)
    a.blend(hs, hc, 'Skin' if hand is None else 'Cloth', voxel=min(voxel * .7, mitt * .085), smooth=2, tris=int(tris * (1.4 if LITE >= 1 else .5)),
            colorfn=lambda q, b: mixc(b, (0, 0, 0), .12 * max(0, min(1, (q - h).dot(d) / mitt + .3))))
    a.hand, a.d, a.side = h, d, side
    return a


def leg(p, hip, ankle, r, c, fn=None, voxel=.007, mat='Skin'):
    p.blend([('limb', [hip, ((hip[0] + ankle[0]) / 2 * 1.05, (hip[1] + ankle[1]) / 2, (hip[2] + ankle[2]) / 2 + .01), ankle], [r, r * .85, r * .8])], c, mat, voxel=voxel, smooth=3, tris=160, colorfn=fn)


def bootz(x, dx, y, len_=.2, h=.13, w=.11, z=.03, back=False):
    """Where the boot() upper's skin is at (x + dx, y): z of its front (or back) surface, from the two shapes blend()
    melts, so laces, stitching and straps can sit on the leather instead of hovering off it."""
    out = []
    t = 1 - (dx / (w * .5)) ** 2 - ((y - h * .47) / (h * .475)) ** 2
    if t > 0: out.append(z + len_ * .1 + (-1 if back else 1) * len_ * .46 * math.sqrt(t))
    r = w * .41
    if h * .5 <= y <= h * .95 and abs(dx) < r: out.append(z - len_ * .11 + (-1 if back else 1) * math.sqrt(r * r - dx * dx))
    if not out: return z + len_ * .1
    return min(out) if back else max(out)


def boot(p, x, c, sole=DARK, lace=None, cuff=None, toe=None, len_=.2, h=.13, w=.11, heel=0.0, z=.03):
    """Chunky cartoon boot standing on y=0, toe towards +Z."""
    p.blend([('ball', (x, h * .47, z + len_ * .1), w * .5, (1, h / w * .95, len_ / w * .92)), ('limb', [(x, h * .5, z - len_ * .12), (x, h * .95, z - len_ * .1)], [w * .42, w * .4])],
            c, 'Paint', voxel=.006, smooth=3, tris=220, colorfn=lambda q, b: mixc(b, (1, 1, 1), .12) if q.z > z + len_ * .3 and q.y > h * .25 else b)
    # a sole that follows the foot: round toe, narrower heel, a lighter welt on top and a darker tread underneath
    sh = h * .16
    def foot(t, grow=0.0):
        c, s_ = math.cos(t), math.sin(t)
        hw = w * (.5 if s_ > 0 else .5 - .07 * -s_) + grow
        hl = len_ * .5 + grow
        e = .62
        return (x + math.copysign(abs(c) ** e, c) * hw, z + len_ * .1 + math.copysign(abs(s_) ** e, s_) * hl)
    out = [foot(i / 28 * math.tau) for i in range(28)]
    sc_, lt = col(sole), mixc(col(sole), (1, 1, 1), .22)
    y0 = heel if heel else 0.0
    p.prism([(px, pz) for px, pz in out], sh, sole, 'Rubber', matrix=Fr((0, y0 + sh / 2, 0), pitch=90), bevel=min(.008, sh * .3),
            colorfn=lambda q, b: mixc(sc_, lt, max(0, min(1, (.5 - q.z / sh) * 1.3 - .3))))
    if heel:
        hb = [(x + math.cos(t) * w * .4, z - len_ * .25 + math.sin(t) * w * .34) for t in [i / 16 * math.tau for i in range(16)]]
        p.prism(hb, heel + .002, sole, 'Rubber', matrix=Fr((0, heel / 2, 0), pitch=90), bevel=.004,
                colorfn=lambda q, b: mixc(sc_, (0, 0, 0), .25))
    if LITE >= 1 and lace is not None or (LITE >= 1 and cuff):
        stitches(p, [(px, y0 + sh * 1.02, pz) for px, pz in [foot(i / 40 * math.tau, -.006) for i in range(41)]], mixc(lt, (1, 1, 1), .4), .016, (.0022, .0022, .007), mat='Cloth')
    if toe: sph(p, w * .46, toe, 'Paint', pos=(x, h * .42, z + len_ * .38), scale=(1, .62, .8), seg=10, rings=4)
    if lace:
        # laces lie on the leather (they floated up to 6 mm in front of it): each point is put on the upper's skin
        # and sunk 1.5 mm, so they read as cord pulled tight across the tongue
        bz = lambda dx, y: bootz(x, dx, y, len_, h, w, z) - .0015
        for k in range(3):
            yy = h * (.62 + k * .14)
            p.tube([(x + w * u, yy + .006 * (1 - 4 * u * u), bz(w * u, yy + .006 * (1 - 4 * u * u)) + .0008 * (1 - 4 * u * u)) for u in (-.21, -.1, 0, .1, .21)], .0042, lace, 'Cloth', 6, exact=True, vary=0)
        y0 = h * .9
        p.tube([(x, y0, bz(0, y0)), (x - w * .15, h * .98, bz(0, y0) + len_ * .08), (x - w * .22, h * .9, bz(0, y0) + len_ * .12)], .004, lace, 'Cloth', 6, exact=True, vary=0)
    if cuff: p.tube([(x, h * .86, z - len_ * .1), (x, h * 1.02, z - len_ * .1)], w * .5, cuff, 'Cloth', 16, exact=True)


def flat(m):
    """Hang every part straight off the model root. Blender's FBX export (bake_space_transform) writes grandchildren
    with their offsets in Blender axes and a stray 90 degree turn, which put faces and arms under the floor in Unity.
    Pivots stay where they are; nothing in the game tilts Head, so eyes, brows, mouth and arms don't need to ride on it."""
    for q in m.parts[1:]: q.parent = m.parts[0]
    return m


# ================================================================ the cast
BEETL, BEETD = 'c23a6b', '5e0f36'


def beetskin(scale, dy, hi=.12):
    return lambda c, b: mixc(beets.rootcol(Vector((c.x / scale, (c.y - dy) / scale, c.z / scale)), b), col('e0608c'), hi)


def trix():
    m = Model('NpcTrix', 'Characters', aodist=.3, angle=70)
    B = Body([(0, .80), (.08, .795), (.16, .77), (.23, .71), (.265, .62), (.27, .52), (.25, .42), (.20, .34), (.13, .28), (.06, .24), (0, .22)])
    hd = m.part('Head', (0, .3, 0))
    B.mesh(hd, BEETL, 'Skin', beetskin(1.85, .64), SEG(24), shade=.32)
    # legs and work boots
    for s in (-1, 1):
        leg(m, (s * .075, .32, 0), (s * .095, .1, .01), .042, BEETD, lambda c, b: mixc(col('7a1240'), col('a8285a'), max(0, min(1, (c.y - .1) / .25))))
        boot(m, s * .1, '7a4a26', DARK, 'f2c230', 'e0a93e', toe='a87a50', len_=.21, h=.14, w=.12)
    # face
    for s, nm in ((-1, 'EyeL'), (1, 'EyeR')):
        eye(m, hd, nm, B.at(.58, s * 19, aim=.55), .066, '2a7a3a', look=(s * -.1, 0), lash=3)
        brow(m, hd, 'Brow' + nm[-1], B.at(.665, s * 21, out=.006, aim=.5), .07, '5e0f36', .011, tilt=-8, arch=.35)
        blush(hd, B.at(.49, s * 34, aim=.6), .036, skin=BEETL)
        for k in range(3): sph(hd, .0055, 'a8285a', 'Paint', B.at(.515 + (k % 2) * .012, s * (26 + k * 5), aim=.6) @ Fr(scale=(1, 1, .4)), 6, 3)
    sph(hd, .028, 'b02a5a', 'Skin', B.at(.53, 0, out=-.008) @ Fr(scale=(1.1, .9, .8)), 14)
    mouth(m, hd, B.at(.475, 0, out=.002), .12, .07, .27, .3)
    # hard hat with a lamp, a bolt sticker and leaves poking through the vent
    H = Fr((0, .705, .005), pitch=-6)
    hat = lambda v, b: mixc(mixc(mixc(col('d89a08'), col('ffe04a'), max(0, min(1, v.y / .2))), col('7a5a20'), .4 * max(0, noise.noise(v * 28) - .25)), (1, 1, 1), .5 * max(0, noise.noise(v * 90 + Vector((3, 0, 0))) - .6))
    hd.lathe([(0, .2), (.07, .195), (.13, .17), (.172, .125), (.193, .065), (.198, .0), (.188, -.006), (0, -.006)], 'f5c518', 'Plastic', matrix=H, seg=SEG(24), exact=True, curve=2, colorfn=hat)
    hd.tube([(0, .232, -.015), (.012, .19, -.05), (.035, .16, -.06), (.05, .15, -.045)], [.016, .011, .006, .001], '7a1240', 'Paint', 7, exact=True, curve=3)   # her root tail
    for k in range(3): sph(hd, .009 - k * .002, '3a2a2a', 'Paint', B.at(.44 + k * .014, -40 - k * 6, out=-.002) @ Fr(scale=(1.4, .8, .3)), 8, 4)   # a smudge of grease
    polar(hd, .19, lambda a: .245 + .045 * max(0, math.cos(a)) ** 2, lambda a, s: -.002 - s * .012 - .02 * s * max(0, math.cos(a)) ** 3, 'f5c518', 'Plastic', H, .012, SEG(28), 2)
    hd.tube([H @ Vector((0, .2 * math.cos(t), .2 * math.sin(t) * 1.0)) for t in [math.radians(-80 + i * 16) for i in range(11)]], .018, 'e6b008', 'Plastic', 10, flat=.7, exact=True)
    hd.torus(.198, .010, 'd8a40c', 'Plastic', matrix=H @ Fr((0, .02, 0)), seg=28, rs=4, exact=True)
    L = H @ Fr((0, .1, .175), pitch=-30)
    hd.cyl(.032, .04, DARK, 'Metal', matrix=L @ Fr(pitch=90), seg=16, bevel=.004)
    sph(hd, .027, 'fff4c0', 'Emit', L @ Fr((0, 0, .02), scale=(1, 1, .45)), 14)
    hd.torus(.031, .005, STEEL, 'Metal', matrix=L @ Fr((0, 0, .021), pitch=90), seg=14, rs=4, exact=True)
    for s in (-1, 1): hd.tube([L @ Vector((s * .03, 0, -.02)), H @ Vector((s * .1, .07, .16))], .004, DARK, 'Rubber', 6, exact=True)
    bolt = [(-.012, .03), (.018, .03), (.004, .004), (.02, .004), (-.016, -.034), (-.004, -.006), (-.02, -.006)]
    for s in (-1, 1):
        S_ = H @ Fr((s * .163, .095, -.02), yaw=s * 90, pitch=-25)
        bent(hd, grow(bolt, .0032), .004, DARK, 'Paint', S_, .2)
        bent(hd, bolt, .005, 'e0403a', 'Paint', S_ @ Fr((0, 0, .0025)), .2)      # its back 2 mm clear of the border's (1 mm flickered)
    tuft(hd, (0, .9, -.01), 4, .2, .11, 'c21f5c', '21691f', '7cc83c', seed=3, spread=.35, across=2)
    # tool belt: buckle, two pouches, a screwdriver, pliers and a coil of copper wire
    B.ring(hd, .36, '6b3f20', 'Cloth', .012, 2.2, .002, tilt=(0, -.01))
    hd.box((.05, .04, .012), BRASS, 'Metal', matrix=B.at(.36, 0, out=.016), bevel=.004)
    hd.box((.03, .022, .018), '6b3f20', 'Cloth', matrix=B.at(.36, 0, out=.016), bevel=.003)
    for s, yaw in ((-1, -50), (1, 55)):
        P = B.at(.335, yaw, out=.03)
        hd.box((.075, .085, .045), '8a5530', 'Cloth', matrix=P, bevel=.012, seg=2)
        hd.box((.08, .03, .05), '6b3f20', 'Cloth', matrix=P @ Fr((0, .035, .004)), bevel=.01, seg=2)
        stitches(hd, [(-.026, -.031, .0228), (.026, -.031, .0228), (.026, .02, .0228)], 'f4dca0', .012, (.002, .002, .006), P)
        hd.cyl(.006, .006, BRASS, 'Metal', matrix=P @ Fr((0, .03, .03), pitch=90), seg=10)
    P = B.at(.335, -50, out=.03)
    hd.cyl(.011, .07, 'e0403a', 'Plastic', matrix=P @ Fr((-.015, .07, 0)), seg=10, bevel=.003)
    hd.beam(P @ Vector((-.015, .1, 0)), P @ Vector((-.015, .14, 0)), .0035, STEEL, 'Metal')
    P = B.at(.335, 55, out=.03)
    for s in (-1, 1): hd.tube([P @ Vector((s * .004, .03, 0)), P @ Vector((s * .012, .1, 0)), P @ Vector((s * .02, .125, .004))], .006, '3a6ad8' if s < 0 else STEELD, 'Plastic', 8, exact=True)
    W = B.at(.3, 100, out=.035)
    for k in range(2): hd.torus(.045 - k * .0015, .005, 'd87a3a', 'Metal', matrix=W @ Fr((0, 0, k * .009), pitch=90), seg=12, rs=4, exact=True)
    # arms in rubber gloves; a big spanner in the right hand
    for nm, s in (('ArmL', -1), ('ArmR', 1)):
        a = arm(m, hd, nm, [(s * .235, .5, 0), (s * .3, .42, .03), (s * .33, .33, .07)], [.036, .03, .028], BEETL, hand='f2c230', mitt=.045,
                fn=lambda c, b: mixc(col('a8285a'), col('d65a8a'), max(0, min(1, (c.y - .3) / .25))), fist=(s > 0))
        a.tube([tuple(a.hand - a.d * .045), tuple(a.hand - a.d * .02)], [.034, .036], 'e0a020', 'Cloth', 14)
    a = m.parts[-1]
    g = a.hand
    # the shaft runs head to head (it stopped 2.4 cm short of the top head, which floated); the fist holds its middle
    a.box((.024, .30, .010), STEEL, 'Metal', matrix=Fr(g + Vector((0, .06, .01)), pitch=-15, roll=-8) @ Fr((0, .02, 0)), bevel=.004)
    for k, y in ((0, .17), (1, -.13)):
        J = Fr(g + Vector((0, .06, .01)), pitch=-15, roll=-8) @ Fr((0, y, 0))
        a.prism([(math.cos(t) * .036, math.sin(t) * .036) for t in [i / 8 * math.tau for i in range(8)]], .014, STEEL, 'Metal', matrix=J, bevel=.003)
        a.box((.026, .03, .02), '30333c', 'Metal', matrix=J @ Fr((0, .022 if k == 0 else -.022, 0)), bevel=.002)
    return flat(m)


def tilly():
    m = Model('NpcTilly', 'Characters', aodist=.3, angle=70)
    B = Body([(0, .78), (.06, .77), (.13, .735), (.2, .67), (.255, .56), (.275, .45), (.265, .36), (.23, .28), (.16, .22), (.08, .19), (0, .18)])
    hd = m.part('Head', (0, .26, 0))
    skin = grad([(.2, 'f4efe2'), (.43, 'f0e8dc'), (.5, 'c78ac8'), (.6, '9a4a9a'), (.75, '7a2f7e')], .08, 9)
    B.mesh(hd, 'f4efe2', 'Skin', skin, SEG(24), shade=.32)
    for k in range(5):   # root hairs
        a = k * 1.3
        hd.tube([(math.sin(a) * .1, .23, math.cos(a) * .1), (math.sin(a) * .14, .2, math.cos(a) * .14), (math.sin(a + .2) * .15, .16, math.cos(a + .2) * .15)], [.004, .003, .001], 'd8ccb8', 'Skin', 5, exact=True)
    # stockinged legs, sensible shoes with a strap
    for s in (-1, 1):
        leg(m, (s * .07, .26, 0), (s * .085, .08, .01), .034, '8a7a9a', voxel=.006, mat='Cloth')
        boot(m, s * .088, '5a1a2e', '2b1a1e', None, None, toe='7a2a40', len_=.16, h=.09, w=.1, heel=.025)
        m.tube([(s * .045, .075, .03), (s * .088, .093, .05), (s * .13, .075, .03)], .007, '3a0f1e', 'Cloth', 8, exact=True); m.cyl(.007, .006, GOLD, 'Metal', (s * .13, .074, .03), (0, 0, 90), seg=10)
    # face: kind, sleepy lids, round spectacles, laughter lines
    for s, nm in ((-1, 'EyeL'), (1, 'EyeR')):
        F = B.at(.555, s * 19, aim=.55)
        eye(m, hd, nm, F, .056, '5a7ac8', lid=58, lidc='a85aa8', lash=2)
        brow(m, hd, 'Brow' + nm[-1], B.at(.635, s * 21, out=.008, aim=.5), .06, 'e8e0ea', .01, tilt=6, arch=.45, bushy=0)
        G = B.at(.555, s * 19, out=.045, aim=.55)
        hd.torus(.054, .0055, 'c89a3a', 'Metal', matrix=G @ Fr(pitch=90), seg=20, rs=4, exact=True)
        hd.cyl(.051, .003, 'dfe9f2', 'Glass', matrix=G @ Fr(pitch=90), seg=16, caps=True) if False else hd.lathe([(0, .0015), (.051, .0015), (.051, -.0015), (0, -.0015)], 'dfe9f2', 'Glass', matrix=G @ Fr(pitch=90), seg=16, exact=True)
        hd.tube([G @ Vector((s * .054, .0, 0)), B.at(.565, s * 62, out=.012) @ Vector((0, 0, 0)), B.at(.57, s * 95, out=.01) @ Vector((0, 0, 0))], .0035, 'c89a3a', 'Metal', 6, exact=True, curve=3)
        for k in (-1, 1): hd.tube([B.at(.555 + k * .02, s * 37, aim=.6) @ Vector(q) for q in ((0, 0, 0), (s * .012, k * .008, 0))], .0025, '8a5a8a', 'Paint', 6, exact=True)
        blush(hd, B.at(.47, s * 33, aim=.6), .04, skin='d8a0d0')
    hd.tube([B.at(.555, -8, out=.047, aim=.5) @ Vector((0, 0, 0)), B.at(.565, 0, out=.05) @ Vector((0, 0, 0)), B.at(.555, 8, out=.047, aim=.5) @ Vector((0, 0, 0))], .004, 'c89a3a', 'Metal', 6, exact=True, curve=2)
    sph(hd, .03, 'd6a0c8', 'Skin', B.at(.505, 0, out=-.006) @ Fr(scale=(1.1, .95, .85)), 14)
    mouth(m, hd, B.at(.445, 0, out=.002), .1, .05, .27, .35)
    sph(hd, .006, '6a3a3a', 'Paint', B.at(.43, 22, aim=.6) @ Fr(scale=(1, 1, .4)), 8)
    # headscarf: polka-dot cap, a band and a big knot with two ears on top
    dots = lambda c, b: b
    S_ = Fr((0, .58, -.02), pitch=-16)
    sp = [(0, .245), (.08, .238), (.16, .205), (.22, .15), (.255, .085), (.262, .03), (.258, 0)]
    hd.lathe(sp, 'd8433a', 'Cloth', matrix=S_, seg=SEG(28), exact=True, curve=2, colorfn=dots)
    hd.torus(.26, .02, 'b83028', 'Cloth', matrix=S_ @ Fr((0, .008, 0)), seg=28, rs=5, exact=True)
    q_, _ = spline([(r_, y_, 0) for r_, y_ in sp], [0] * len(sp), 2)

    def capr(th):     # distance from the scarf's centre to its cloth, th from the top
        d = Vector((math.sin(th), math.cos(th)))
        for a_, b_ in zip(q_, q_[1:]):
            A, Bv = Vector((a_.x, a_.y)), Vector((b_.x, b_.y))
            e = Bv - A
            den = d.x * e.y - d.y * e.x
            if abs(den) < 1e-9: continue
            t = (A.x * e.y - A.y * e.x) / den
            u = (A.x * d.y - A.y * d.x) / den
            if t > 0 and -1e-6 <= u <= 1 + 1e-6: return t
        return .258
    for i in range(16):      # polka dots pressed into the cloth (on a .258 ball they hovered up to 9 mm over the crown)
        th, ph = math.acos(1 - (i + .5) / 16 * .9), i * 2.39996
        if th < .2: continue
        sph(hd, .022, 'fff4e8', 'Cloth', S_ @ Fr(yaw=math.degrees(ph)) @ Fr(pitch=-90 + math.degrees(th)) @ Fr((0, 0, capr(th) + .0015), scale=(1, 1, .4)), 6, 3)
    K = S_ @ Fr((0, .232, .118), pitch=-25)
    sph(hd, .035, 'c83a30', 'Cloth', K @ Fr(scale=(1.2, 1, 1)), 10, colorfn=dots)
    for s in (-1, 1):
        hd.blend([('limb', [tuple(K @ Vector((s * .02, 0, 0))), tuple(K @ Vector((s * .07, .05, .0))), tuple(K @ Vector((s * .1, .09, -.01)))], [.026, .03, .012])], 'd8433a', 'Cloth', voxel=.005, tris=200, colorfn=dots)
    tuft(hd, tuple(S_ @ Vector((0, .2, -.13))), 4, .2, .1, '9a3a9a', '2f7a2a', '7cc83c', seed=7, spread=.6, across=2)
    # apron with lace edge, pocket and stitching; strings round the waist
    afold = lambda a, y: max(0, min(1, (.38 - y) / .14)) * math.sin(a * 9 + 1)
    def ap(c, b):
        u = abs(c.x) / max(.01, B.R(c.y))
        k = col('f2a6c4') if u > .62 or c.y < .245 else b
        k = mixc(k, mixc(k, col('8a6a9a'), .5), .3 * max(0, -afold(math.atan2(c.x, c.z), c.y)))
        return mixc(k, col('e8dcd0'), .3 * max(0, min(1, (.3 - c.y) * 8)))
    Ba = Body([(B.R(y) + .008, y) for y in [.42 - i * .02 for i in range(11)]], k=1)
    Ba.mesh(hd, 'fbf8f2', 'Cloth', ap, SEG(24), arc=(-1.0, 1.0), ridge=lambda a, y: .03 * afold(a, y))
    for i in range(14):
        a = -1.0 + 2.0 * i / 13
        r_ = Ba.R(.22) + .004
        sph(hd, .011, 'fbf8f2', 'Cloth', Fr((math.sin(a) * r_, .218, math.cos(a) * r_), scale=(1, .8, .6)), 6, 3)
    B.ring(hd, .425, 'f2a6c4', 'Cloth', .006, 2.2, .01)
    P = B.at(.32, 0, out=.02)
    hd.box((.11, .07, .008), 'f2a6c4', 'Cloth', matrix=P @ Fr(pitch=-5), bevel=.004)
    stitches(hd, [(-.05, .032, .006), (-.05, -.032, .006), (.05, -.032, .006), (.05, .032, .006)], 'ffffff', .011, (.002, .002, .006), P @ Fr(pitch=-5))
    hd.cyl(.008, .07, 'c08a4a', 'Wood', matrix=P @ Fr((.02, .05, -.003), roll=-15), seg=8)
    # arms: left holds a ball of wool with knitting needles
    for nm, s in (('ArmL', -1), ('ArmR', 1)):
        a = arm(m, hd, nm, [(s * .24, .48, 0), (s * .3, .38, .06), (s * .25, .3, .14)], [.032, .027, .025], 'f0e8dc', mitt=.04,
                fn=lambda c, b: mixc(col('e8d8e0'), col('b070b0'), max(0, min(1, (c.y - .38) / .1))))
        a.tube([tuple(Vector((s * .24, .48, 0)) + Vector((s * .01, -.03, 0))), (s * .28, .41, .04)], [.04, .036], 'f4efe2', 'Cloth', 14, exact=True)
    a = m.parts[-2]
    g = a.hand + Vector((.03, .02, .03))
    wool = lambda c, b: mixc(b, (1, 1, 1), .25 * (.5 + .5 * math.sin((c.x + c.y * .7) * 260)))
    sph(a, .055, '4aa0b8', 'Cloth', Fr(g), 12, colorfn=wool)
    for k in range(3): a.torus(.056, .004, '3a8aa8', 'Cloth', matrix=Fr(g, yaw=k * 60, pitch=60 + k * 20), seg=16, rs=3, exact=True)
    for s in (-1, 1): a.tube([tuple(g + Vector((s * .03, -.04, .02))), tuple(g + Vector((s * .05, .11, -.03)))], .004, 'e0c070', 'Wood', 6, exact=True); sph(a, .008, 'e0403a', 'Plastic', pos=tuple(g + Vector((s * .05, .115, -.03))))
    return flat(m)


def captain():
    m = Model('NpcCaptain', 'Characters', aodist=.3, angle=70)
    B = Body([(0, .72), (.07, .715), (.15, .69), (.22, .64), (.262, .56), (.275, .47), (.26, .38), (.22, .30), (.15, .245), (.07, .215), (0, .2)])
    hd = m.part('Head', (0, .26, 0))
    skin = grad([(.2, 'f6e8ea'), (.27, 'f0c0cc'), (.33, 'e0405a'), (.55, 'd8283c'), (.72, 'b81e34')], .1, 7)
    B.mesh(hd, 'd8283c', 'SkinGloss', skin, SEG(24), shade=.32)
    hd.tube([(0, .205, 0), (.01, .15, -.02), (.03, .1, -.04), (.02, .07, -.07)], [.012, .007, .004, .001], 'f6e8ea', 'Paint', 6, exact=True, curve=3)
    # one boot, one peg leg
    leg(m, (-.075, .28, 0), (-.09, .1, .01), .04, 'c02a40')
    boot(m, -.095, '22202a', '141418', None, '3a3640', toe='3a3640', len_=.19, h=.15, w=.12)
    m.box((.03, .012, .03), GOLD, 'Metal', (-.095, .085, .14), bevel=.004)
    leg(m, (.075, .28, 0), (.085, .18, .01), .04, 'c02a40')
    m.lathe([(.042, .21), (.05, .19), (.044, .17), (.03, .10), (.024, .02), (.028, .0), (0, .0)], 'a8743e', 'Wood', (.085, 0, .01), seg=12, exact=True)
    m.torus(.047, .006, BRASS, 'Metal', (.085, .175, .01), seg=14, rs=4, exact=True)
    # face: one eye, one patch
    eye(m, hd, 'EyeR', B.at(.555, 19, aim=.55), .068, '3a6a2a', look=(-.1, .1))
    e = m.part('EyeL', B.at(.555, -19, aim=.55).translation, hd)      # under the patch
    sph(e, .02, INK, 'Paint', B.at(.555, -19, out=-.01, aim=.55) @ Fr(scale=(1, .5, .3)), 8)
    P = B.at(.555, -19, out=.004, aim=.55)
    bent(hd, [(math.cos(t) * .052, math.sin(t) * .045 - (.01 if math.sin(t) < 0 else 0)) for t in [i / 18 * math.tau for i in range(18)]], .01, '16161c', 'Cloth', P, .26, bevel=.003)
    B.ring(hd, .615, '16161c', 'Cloth', .004, 1.6, .003, tilt=(.075, 0), rs=4)
    for s, nm in ((-1, 'BrowL'), (1, 'BrowR')): brow(m, hd, nm, B.at(.64, s * 22, out=.008, aim=.5), .08, 'c8402a', .014, tilt=-10 * s * s, arch=.3, bushy=1)
    sph(hd, .042, 'e85a6a', 'SkinGloss', B.at(.5, 0, out=.0) @ Fr(scale=(1.05, .9, .9)), 16)
    # the enormous beard, a moustache, braids with gold rings
    beard = lambda c, b: mixc(mixc(b, col('8a2a12'), .3 * (.5 + .5 * math.sin(c.x * 160 + noise.noise(c * 30) * 3))), col('ff8a4a'), max(0, min(1, (c.z - .25) * 6)) * .4)
    locks = []
    for i, yaw in enumerate(range(-75, 76, 15)):
        k = 1 - abs(yaw) / 90
        top = B.at(.44 - (1 - k) * .1, yaw, out=-.01)
        a = math.radians(yaw)
        o = Vector((math.sin(a), 0, math.cos(a)))
        p0 = top.translation
        L = .12 + .16 * k
        curl = (1 if i % 2 else -1) * .025
        locks.append(('limb', [tuple(p0), tuple(p0 + o * .06 + Vector((0, -L * .35, 0))), tuple(p0 + o * .08 + Vector((curl, -L * .75, 0))), tuple(p0 + o * .05 + Vector((curl * 2, -L, 0)))], [.04 + .02 * k, .05 + .02 * k, .035, .012]))
    for s in (-1, 1):
        q = B.at(.3, s * 18, out=.04).translation
        locks.append(('limb', [tuple(q), tuple(q + Vector((s * .01, -.1, .02))), (s * .06, .1, .24)], [.035, .028, .02]))
    hd.blend(locks, 'd04a22', 'Hair', voxel=.008, smooth=3, tris=1150, colorfn=beard)
    for s in (-1, 1):
        q = Vector((s * .06, .1, .24))
        hd.torus(.02, .006, GOLD, 'Metal', matrix=Fr(q + Vector((0, .025, -.004)), pitch=10), seg=14, rs=4, exact=True)
        sph(hd, .016, 'c84a22', 'Hair', pos=tuple(q + Vector((0, -.005, 0))), seg=8)
        hd.blend([('limb', [tuple(B.at(.475, s * 4, out=.03).translation), tuple(B.at(.47, s * 22, out=.03).translation), tuple(B.at(.49, s * 38, out=.025).translation), tuple(B.at(.53, s * 44, out=.02).translation + Vector((s * .02, .01, 0)))], [.02, .026, .016, .006])], 'c0401e', 'Hair', voxel=.005, tris=240, colorfn=beard)
    mouth(m, hd, B.at(.452, 0, out=.03), .1, .05, .3, .25)
    E_ = B.at(.5, 84, out=.004)       # a gold hoop on the side of his head
    hd.torus(.026, .0045, GOLD, 'Metal', matrix=E_ @ Fr((0, -.03, .006), yaw=90), seg=SEG(14), rs=5, exact=True)
    # tricorn with gold trim, a skull, and a radish-leaf plume
    T = Fr((0, .655, -.01), pitch=-8)
    hd.lathe([(0, .13), (.1, .125), (.17, .08), (.2, .03), (.21, 0)], '22202a', 'Cloth', matrix=T, seg=SEG(28), exact=True, curve=2, colorfn=felt('18161e', '4a4458'))
    up = lambda a, s: .01 + (.13 * s ** 1.3) * (.5 - .5 * math.cos(3 * a))
    out = lambda a: .29 + .06 * (.5 + .5 * math.cos(3 * a))
    polar(hd, .19, out, up, '22202a', 'Cloth', T, .014, 48, 3, colorfn=felt('18161e', '4a4458'))
    hd.tube([T @ Vector((out(a) * math.sin(a) * 1.0, up(a, 1) + .004, out(a) * math.cos(a))) for a in [i / 48 * math.tau for i in range(48)]], .007, GOLD, 'Metal', 4, closed=True, exact=True)
    K = T @ Fr((0, .09, .25), pitch=-62)
    sph(hd, .028, 'f4efe2', 'Paint', K @ Fr(scale=(1, 1.05, .5)), 14)
    sph(hd, .016, 'f4efe2', 'Paint', K @ Fr((0, -.024, 0), scale=(1, .7, .5)), 10)
    for s in (-1, 1):
        sph(hd, .008, '16161c', 'Paint', K @ Fr((s * .011, .004, .012), scale=(1, 1, .4)), 8)
        hd.tube([K @ Vector((-s * .04, -.05, 0)), K @ Vector((s * .04, -.02, 0))], .006, 'f4efe2', 'Paint', 6, exact=True)
    leaf2(hd, -2.5, .5, .32, .13, 'b81e34', '2f7a2a', '8ad04a', 8, .9, tuple(T @ Vector((-.14, .1, -.04))), 5, across=2)
    leaf2(hd, -2.0, .35, .28, .1, 'b81e34', '2f7a2a', '8ad04a', 8, .8, tuple(T @ Vector((-.13, .1, -.06))), 6, across=2)
    # striped sash with a wooden toy cutlass
    stripes = lambda c, b: (.96, .94, .9) if math.sin((c.x + c.y * 1.4) * 90) > 0 else b
    B.ring(hd, .3, 'c82838', 'Cloth', .014, 2.0, .01, tilt=(.03, 0), colorfn=stripes)
    hd.box((.05, .04, .012), GOLD, 'Metal', matrix=B.at(.3, -25, out=.03), bevel=.004)
    S_ = B.at(.28, -75, out=.03)
    hd.box((.03, .3, .012), 'c8a070', 'Wood', matrix=S_ @ Fr((0, -.05, .01), roll=-25, pitch=10), bevel=.004)
    hd.box((.09, .018, .02), '7a4a26', 'Wood', matrix=S_ @ Fr((.04, .09, .02), roll=-25), bevel=.005)
    # arms: a spyglass and a hook
    for nm, s in (('ArmL', -1), ('ArmR', 1)):
        a = arm(m, hd, nm, [(s * .24, .46, 0), (s * .32, .4, .05), (s * .34, .32, .1)], [.034, .028, .026], 'd02a40', mitt=.042, fist=True,
                fn=lambda c, b: mixc(col('b81e34'), col('e85a6a'), max(0, min(1, (c.y - .3) / .2))))
    aL = m.parts[-2]
    g = aL.hand
    G = Fr(g + Vector((0, .02, .03)), pitch=-60)
    aL.lathe([(.02, -.1), (.024, -.09), (.024, 0), (.027, .005), (.027, .06), (.031, .065), (.031, .12), (.036, .125), (.036, .15), (0, .15)], BRASS, 'Metal', matrix=G, seg=16, exact=True)
    aL.cyl(.0275, .08, '6b3f20', 'Cloth', matrix=G @ Fr((0, -.046, 0)), seg=16, bevel=.002)
    aL.cyl(.031, .004, 'a8ded6', 'Glass', matrix=G @ Fr((0, .151, 0)), seg=16)
    return flat(m)


def mayor():
    m = Model('NpcMayor', 'Characters', aodist=.35, angle=70)
    B = Body([(0, 1.33), (.06, 1.325), (.13, 1.3), (.19, 1.24), (.215, 1.14), (.21, 1.0), (.19, .88), (.16, .76), (.125, .65), (.09, .56), (.055, .5), (0, .47)])
    hd = m.part('Head', (0, .52, 0))
    skin = grad([(.47, 'cdb88a'), (.75, 'eadcb8'), (1.15, 'f4ead2'), (1.33, 'd8c49a')], .05, 8, rings=.06, rf=55)
    B.mesh(hd, 'f0e6cc', 'Skin', skin, SEG(24), shade=.32)
    for k in range(4):
        a = k * 1.7 + .4
        hd.tube([(math.sin(a) * .05, .5, math.cos(a) * .05), (math.sin(a) * .07, .47, math.cos(a) * .07), (math.sin(a + .3) * .06, .43, math.cos(a + .3) * .06)], [.004, .003, .001], 'c8b48a', 'Skin', 5, exact=True)
    # thin legs, glossy shoes, white spats
    for s in (-1, 1):
        leg(m, (s * .045, .56, 0), (s * .07, .09, .0), .03, 'e4d6b2', voxel=.006)
        boot(m, s * .075, '18161c', '0e0e12', None, 'f4f2ec', toe='2a2830', len_=.17, h=.1, w=.09, heel=.02)
        for k in range(3): sph(m, .006, '9a9a9a', 'Metal', pos=(s * (.075 + .0405), .06 + k * .018, .02), seg=6, rings=3)
    # face: smug half lids, monocle, a proud nose and a handlebar moustache
    for s, nm in ((-1, 'EyeL'), (1, 'EyeR')):
        eye(m, hd, nm, B.at(1.13, s * 19, aim=.5), .058, '3a6ab8', lid=48, lidc='e0d0a8', look=(0, .2))
        brow(m, hd, 'Brow' + nm[-1], B.at(1.215, s * 21, out=.006, aim=.5), .075, '6a4a2e', .012, tilt=-12, arch=.5, bushy=1)
        blush(hd, B.at(1.04, s * 33, aim=.6), .036, 'f0a0a0', 'f0e6cc')
    G = B.at(1.13, 19, out=.04, aim=.5)
    hd.torus(.058, .006, GOLD, 'Metal', matrix=G @ Fr(pitch=90, scale=(1, 1, 1.15)), seg=20, rs=4, exact=True)
    hd.lathe([(0, .0015), (.056, .0015), (.056, -.0015), (0, -.0015)], 'e6f0f4', 'Glass', matrix=G @ Fr(pitch=90, scale=(1, 1, 1.15)), seg=16, exact=True)
    ch = [G @ Vector((.05, -.04, 0))] + [B.at(1.0 - k * .07, 30 - k * 2, out=.02 + k * .004) @ Vector((0, 0, 0)) for k in range(1, 5)]
    hd.tube(ch, .0035, GOLD, 'Metal', 5, exact=True, curve=3)
    N = B.at(1.07, 0, out=-.01)
    hd.lathe([(0, -.02), (.026, -.018), (.03, .01), (.022, .04), (.012, .055), (0, .06)], 'f0d8b0', 'Skin', matrix=N @ Fr(pitch=80), seg=12, exact=True, colorfn=lambda c, b: mixc(b, col('f09090'), max(0, min(1, ((N.inverted() @ c).z - .02) / .04))))
    must = lambda c, b: mixc(b, col('8a6a4a'), .3 * (.5 + .5 * math.sin(c.y * 300)))
    for s in (-1, 1):
        pts = [B.at(1.03, s * 3, out=.012).translation, B.at(1.025, s * 18, out=.018).translation, B.at(1.035, s * 33, out=.02).translation + Vector((s * .02, 0, .0)), B.at(1.075, s * 40, out=.03).translation + Vector((s * .03, .01, 0)), B.at(1.09, s * 34, out=.04).translation + Vector((s * .015, 0, .0))]
        hd.blend([('limb', [tuple(q) for q in pts], [.02, .026, .016, .01, .006])], '5a3a22', 'Hair', voxel=.0045, smooth=2, tris=300, colorfn=must)
    mouth(m, hd, B.at(1.005, 0, out=.004), .095, .045, .22, .2)
    # wing collar and a bow tie
    for s in (-1, 1): bent(hd, [(0, 0), (s * .07, .01), (s * .05, -.05)], .008, 'fbf9f2', 'Cloth', B.at(.95, s * 12, out=.008), .2, bevel=.002)
    T = B.at(.935, 0, out=.02)
    for s in (-1, 1): bent(hd, [(0, .012), (s * .055, .035), (s * .06, -.03), (0, -.012)], .018, '8a1830', 'Cloth', T, .2, bevel=.005)
    sph(hd, .016, '6a1024', 'Cloth', T @ Fr((0, 0, .012), scale=(1, 1, .7)), 10)
    # sash with gold edges and the beet medal
    for dy, c, r in ((0, '6a2a8a', .012), (.042, GOLD, .0045), (-.042, GOLD, .0045)):
        B.ring(hd, .8 + dy, c, 'Cloth' if c != GOLD else 'Metal', r, 3.0 if c != GOLD else 1.0, .006 if c != GOLD else .012, tilt=(.22, 0), rs=4)
    Md = B.at(.8 - .22 * math.sin(math.radians(18)), -18, out=.03)
    for k in range(12): sph(hd, .02, ('c82838', 'f4efe2')[k % 2], 'Cloth', Md @ Fr(roll=k * 30) @ Fr((0, .028, 0), scale=(.6, 1, .35)), 8, 4)
    hd.lathe([(0, .008), (.026, .006), (.03, 0), (.028, -.004), (0, -.004)], GOLD, 'Metal', matrix=Md @ Fr((0, 0, .01), pitch=90), seg=16, exact=True)
    sph(hd, .011, 'a3205a', 'Glaze', Md @ Fr((0, 0, .018), scale=(1, 1.1, .5)), 10)
    for s in (-1, 1): bent(hd, [(s * .005, 0), (s * .03, 0), (s * .04, -.08), (s * .025, -.07), (s * .015, -.085)], .005, '6a2a8a', 'Cloth', Md @ Fr((0, -.02, -.004), roll=s * 8), .3)
    # top hat with a band
    T = Fr((0, 1.285, -.01), pitch=-6, roll=4)
    hd.lathe([(.125, .0), (.12, .06), (.124, .2), (.135, .27), (.13, .275), (0, .275)], '1c1a22', 'Glaze', matrix=T, seg=SEG(24), exact=True,
             colorfn=lambda v, b: mixc(b, col('6a6478'), .55 * max(0, math.cos(math.atan2(v.x, v.z) + .7)) ** 6 + .3 * max(0, math.cos(math.atan2(v.x, v.z) - 2.2)) ** 8))
    hd.lathe([(.1215, .0235), (.127, .025), (.123, .075), (.1175, .0765)], '8a1830', 'Cloth', matrix=T, seg=SEG(24), exact=True)
    polar(hd, .12, lambda a: .21 + .015 * math.cos(a) ** 2, lambda a, s: .004 + .045 * s * s * math.sin(a) ** 2, '1c1a22', 'Glaze', T, .01, SEG(32), 3)
    hd.box((.035, .03, .006), GOLD, 'Metal', matrix=T @ Fr((0, .05, .124)), bevel=.003)
    # long arms in white gloves; a cane with a gold knob
    for nm, s in (('ArmL', -1), ('ArmR', 1)):
        if s < 0: pts = [(s * .19, .98, 0), (s * .27, .84, .03), (s * .29, .7, .1)]
        else: pts = [(s * .19, .98, 0), (s * .3, 1.02, .06), (s * .36, 1.14, .1)]
        a = arm(m, hd, nm, pts, [.03, .025, .022], 'eadcb8', hand='f6f4ee', mitt=.04, fist=(s < 0))
        a.tube([tuple(a.hand - a.d * .05), tuple(a.hand - a.d * .025)], [.03, .032], 'f6f4ee', 'Cloth', 12, exact=True)
    a = m.parts[-2]
    g = a.hand
    a.tube([tuple(g + Vector((0, .05, 0))), tuple(g + Vector((.01, -.3, .02))), (s * 0 - .3, .01, .17)], .011, '1c1a22', 'Glaze', 8, exact=True)
    sph(a, .022, GOLD, 'Metal', pos=tuple(g + Vector((0, .06, 0))), seg=12)
    return flat(m)


def prof():
    m = Model('NpcProf', 'Characters', aodist=.3, angle=70)
    B = Body([(0, .63), (.07, .625), (.15, .605), (.21, .56), (.24, .49), (.245, .42), (.232, .34), (.19, .27), (.12, .225), (.05, .207), (0, .205)])
    hd = m.part('Head', (0, .24, 0))
    skin = grad([(.2, 'd4e6a8'), (.35, 'bcd98a'), (.55, 'a8cc72'), (.63, '96bc62')], .1, 10, spots=('e4f0c8', 6, .35))
    B.mesh(hd, 'b8d880', 'Skin', skin, SEG(24), shade=.32)
    for k, (y, a) in enumerate(((.5, 70), (.44, -75), (.36, 115), (.52, -120), (.4, 160))):   # stalk stubs, a kohlrabi's tell
        F = B.at(y, a, out=-.01)
        hd.tube([F @ Vector((0, 0, 0)), F @ Vector((0, .03, .05)), F @ Vector((0, .06, .07))], [.016, .013, .011], '9cc468', 'Paint', 8, exact=True)
        hd.cyl(.012, .004, 'e8f2c8', 'Paint', matrix=F @ Fr((0, .062, .072), pitch=60), seg=8)
    # wild leaf hair
    tuft(hd, (0, .62, 0), 10, .3, .15, 'b8d488', '2e6e3a', '8cc860', seed=11, spread=1.0, curl=1.3, across=2)
    # face: big eyes, white bushy brows, a little white moustache
    for s, nm in ((-1, 'EyeL'), (1, 'EyeR')):
        eye(m, hd, nm, B.at(.45, s * 20, aim=.55), .064, '7a4a2a', look=(s * .15, .1))
        brow(m, hd, 'Brow' + nm[-1], B.at(.535, s * 21, out=.01, aim=.5), .08, 'f4f2ee', .016, tilt=14, arch=.2, bushy=1)
        blush(hd, B.at(.37, s * 34, aim=.6), .034, 'f0a0a8', 'b8d880')
    sph(hd, .026, 'c8e09a', 'Skin', B.at(.4, 0, out=-.006) @ Fr(scale=(1, .9, .8)), 12)
    for s in (-1, 1): hd.blend([('limb', [tuple(B.at(.365, s * 2, out=.008).translation), tuple(B.at(.36, s * 14, out=.012).translation), tuple(B.at(.35, s * 22, out=.006).translation)], [.012, .014, .006])], 'f4f2ee', 'Hair', voxel=.004, tris=160)
    mouth(m, hd, B.at(.335, 0, out=.002), .085, .045, .245, .3)
    # brass goggles pushed up on the forehead
    B.ring(hd, .575, '4a2e1e', 'Cloth', .008, 1.8, .002, rs=4)
    for s in (-1, 1):
        G = B.at(.575, s * 17, out=.02, pitch=-30)
        hd.lathe([(.04, -.02), (.042, -.016), (.042, .016), (.036, .02), (.03, .02)], BRASS, 'Metal', matrix=G @ Fr(pitch=90), seg=16, exact=True)
        hd.lathe([(0, .012), (.031, .012), (.031, .006), (0, .006)], '5ac8c0', 'Glass', matrix=G @ Fr(pitch=90), seg=16, exact=True)
        for k in range(4): sph(hd, .004, 'f2d890', 'Metal', G @ Fr((math.cos(k * 1.57 + .78) * .041, math.sin(k * 1.57 + .78) * .041, .015)), 6, 3)
    hd.tube([B.at(.575, -8, out=.025) @ Vector((0, 0, 0)), B.at(.58, 0, out=.03) @ Vector((0, 0, 0)), B.at(.575, 8, out=.025) @ Vector((0, 0, 0))], .006, BRASS, 'Metal', 6, exact=True, curve=2)
    # lab coat, open at the front, with pockets, pens and a badge
    C = Body([(B.R(.43) + .006, .43)] + [(B.R(y) + .014, y) for y in (.4, .36, .32, .28)] + [(B.R(.27) + .035, .22), (B.R(.27) + .045, .19)], k=2)
    fold = lambda a, y: max(0, min(1, (.36 - y) / .14)) * math.sin(a * 6 + .6 + math.sin(a * 2.3)) 
    def coat(c, b):
        k = mixc(col('d4dee8'), col('fbfcfa'), max(0, min(1, (c.y - .2) / .2)))
        k = mixc(k, col('b4c2d2'), .35 * max(0, -fold(math.atan2(c.x, c.z), c.y)))
        if noise.noise(c * 40) > .55 and c.y < .3: k = mixc(k, col('c8d8a0'), .35)     # a few old stains
        return k
    C.mesh(hd, 'f8f8f4', 'Cloth', coat, SEG(28), arc=(.42, math.tau - .42), smooth=True, ridge=lambda a, y: .045 * fold(a, y))
    C.mesh(hd, 'e8ecef', 'Cloth', None, 28, arc=(.42, math.tau - .42), grow=-.004, smooth=True, scale=(1, 1, 1)) if False else None
    for s in (-1, 1):
        a0 = s * .42
        pts = [Vector((math.sin(a0) * (C.R(y) + .002), y, math.cos(a0) * (C.R(y) + .002))) for y in (.43, .38, .33, .28, .23, .19)]
        hd.tube(pts, .006, 'eef0ee', 'Cloth', 6, exact=True, curve=1)
        bent(hd, [(0, 0), (s * .07, .0), (s * .02, -.09)], .008, 'f2f4f0', 'Cloth', B.at(.43, s * 30, out=.012), .25, bevel=.002)
        for k in range(2):     # buttons on the coat's folded surface (they hovered up to 5 mm off it)
            y = .34 - k * .07
            sph(hd, .009, 'c8ccd0', 'Plastic', B.at(y, s * 30, out=C.R(y) * (1 + .045 * fold(math.radians(s * 30), y)) - B.R(y) + .0015) @ Fr(scale=(1, 1, .4)), 8, 4)
    P = B.at(.33, -48, out=.02)
    hd.box((.07, .06, .008), 'eef0ee', 'Cloth', matrix=P, bevel=.003)
    stitches(hd, [(-.032, .028, .005), (-.032, -.028, .005), (.032, -.028, .005), (.032, .028, .005)], 'b8c0c8', .01, (.0018, .0018, .005), P)
    for k, c_ in enumerate(('2a5ad8', 'e0403a', 'f2c230')): hd.cyl(.0055, .07, c_, 'Plastic', matrix=P @ Fr((-.02 + k * .016, .04, -.004), roll=(k - 1) * 8), seg=8)
    P = B.at(.4, 45, out=.02)
    hd.box((.05, .03, .006), '3a6ab8', 'Plastic', matrix=P, bevel=.003); sph(hd, .008, 'a3205a', 'Glaze', P @ Fr((-.012, 0, .004), scale=(1, 1, .5)), 8, 4)
    # sleeves, a fizzing flask
    for nm, s in (('ArmL', -1), ('ArmR', 1)):
        pts = [(s * .22, .4, 0), (s * .29, .32, .04), (s * .27, .26, .12)] if s < 0 else [(s * .22, .4, 0), (s * .3, .44, .06), (s * .32, .52, .1)]
        a = arm(m, hd, nm, pts, [.034, .03, .028], 'f6f6f2', hand='a8cc72', mitt=.036, fist=(s > 0))
        a.tube([tuple(a.hand - a.d * .06), tuple(a.hand - a.d * .035)], [.032, .034], 'e4e8ec', 'Cloth', 12, exact=True)
    a = m.parts[-1]
    g = a.hand + Vector((0, .04, .01))
    a.lathe([(0, 0), (.04, 0), (.045, .01), (.04, .04), (.016, .08), (.014, .11), (.018, .115), (0, .115)], 'e6f4f8', 'Glass', matrix=Fr(g + Vector((0, -.03, 0))), seg=14, exact=True)
    a.lathe([(0, .004), (.038, .004), (.042, .012), (.036, .045), (.02, .065), (0, .065)], '7af04a', 'Emit', matrix=Fr(g + Vector((0, -.03, 0))), seg=14, exact=True)
    for k in range(3): sph(a, .006 + k * .002, 'c8ffa0', 'Emit', pos=tuple(g + Vector((.004 * k, .09 + k * .025, .003 * k))), seg=6, rings=3)
    for s in (-1, 1):
        leg(m, (s * .07, .26, 0), (s * .085, .08, .01), .032, '9cc468')
        boot(m, s * .088, '6a3a22', '3a2016', '2a1a12', None, toe='7a4a2e', len_=.17, h=.1, w=.1)
    return flat(m)


def mother():
    m = Model('NpcMother', 'Characters', aodist=.9, angle=70)
    B = Body([(0, 2.26), (.18, 2.23), (.36, 2.13), (.5, 1.96), (.6, 1.74), (.63, 1.5), (.6, 1.25), (.54, 1.0), (.5, .8), (.42, .6), (.3, .45), (.15, .37), (0, .34)], sz=.9)
    hd = m.part('Head', (0, .8, 0))

    def bark(c, b):
        a = math.atan2(c.x, c.z)
        k = mixc(col('3e1a28'), col('7a3452'), max(0, min(1, (c.y - .3) / 1.5)))
        k = mixc(k, col('8a4a3a'), .25 + .25 * noise.noise(c * 3))
        k = mixc(k, col('2a1018'), .45 * max(0, math.sin(a * 9 + c.y * 3 + noise.noise(c * 2) * 2)) ** 3)
        mo = noise.noise(Vector((c.x * 2.2, c.y * 2.2, c.z * 2.2 + 5))) + (c.y - 1.6) * .35
        if mo > .12: k = mixc(k, mixc(col('4a6a22'), col('8aaa3a'), max(0, noise.noise(c * 9))), min(1, (mo - .12) * 5) * .45)
        return k
    B.mesh(hd, '6a2a48', 'Skin', bark, SEG(30), shade=.32, ridge=lambda a, y: .035 * math.sin(a * 9 + y * 3) + .012 * math.sin(a * 23 + y * 9), lump=.05, seed=3)
    # cushions of moss on her crown and shoulders, with a few strands hanging from them
    mossc = lambda c, b: mixc(mixc(col('3a5a1e'), col('9aba4a'), max(0, min(1, noise.noise(c * 14) * .8 + .5))), col('c8d86a'), .3 * max(0, noise.noise(c * 40)))
    clumps = []
    for y, yaw, r_ in ((2.0, 55, .13), (2.06, 150, .12), (1.98, -70, .11), (1.72, 100, .12), (1.62, -105, .1), (1.4, -130, .09), (2.12, -150, .1)):
        F = B.at(y, yaw, out=-.02)
        for j in range(4):
            q = F @ Vector(((j - 1.5) * r_ * .55, (j % 2) * r_ * .3, 0))
            clumps.append(('ball', tuple(q), r_ * (.8 if j % 3 else 1.0), (1, .7, 1)))
        if LITE >= 1:
            for j in range(3):
                q0 = F @ Vector(((j - 1) * r_ * .5, -r_ * .2, r_ * .3))
                hd.tube([q0, q0 + Vector((0, -.1, .03)), q0 + Vector((.01 * (j - 1), -.22 - .04 * j, .04))], [.016, .011, .002], '5a7a2a', 'Moss', 5, exact=True, colorfn=mossc)
    hd.blend(clumps, '5a7a2a', 'Moss', voxel=.02, smooth=2, tris=int(900 * LITE), colorfn=mossc)
    # roots she stands on
    r = random.Random(4)
    roots = []
    for k in range(9):
        a = k / 9 * math.tau + r.uniform(-.2, .2)
        d = Vector((math.sin(a), 0, math.cos(a) * .9))
        L = r.uniform(.75, 1.15)
        roots.append(('limb', [tuple(d * .25 + Vector((0, .75, 0))), tuple(d * .45 + Vector((0, .3, 0))), tuple(d * L * .75 + Vector((0, .06, 0))), tuple(d * L + Vector((r.uniform(-.1, .1), .03, 0)))], [.15, .11, .05, .015]))
    m.blend(roots, '4a2030', 'Paint', voxel=.022, smooth=3, tris=1000, colorfn=lambda c, b: mixc(mixc(col('3a1822'), col('6a3048'), min(1, c.y * 2)), col('5a7a2a'), .5 * max(0, noise.noise(c * 4) - .2)))
    # face: deep heavy-lidded eyes, a long root nose, a wide old mouth
    for s, nm in ((-1, 'EyeL'), (1, 'EyeR')):
        eye(m, hd, nm, B.at(1.74, s * 21, out=.03, aim=.5), .12, 'd8a020', lid=72, lidc='5a2a3a', look=(0, -.2))
        brow(m, hd, 'Brow' + nm[-1], B.at(1.89, s * 23, out=.05, aim=.5), .2, '5a7a2a', .04, tilt=-10, arch=.4, bushy=1)
        for k in range(3):
            F = B.at(1.72 + k * .04 - .04, s * (38 + k * 2), aim=.6)
            hd.tube(snapto(hd, [F @ Vector(q) for q in ((0, 0, 0), (s * .025, (k - 1) * .01, -.0025), (s * .05, (k - 1) * .02, -.005))], F.col[2].xyz, .0035), .007, '2a1018', 'Paint', 5, exact=True)
    N = B.at(1.62, 0, out=-.04)
    hd.tube([N @ Vector((0, 0, 0)), N @ Vector((0, -.02, .12)), N @ Vector((.02, -.09, .2)), N @ Vector((.03, -.15, .2))], [.07, .055, .03, .012], '7a3a4a', 'Skin', 12, exact=True, curve=3)
    mouth(m, hd, B.at(1.5, 0, out=.04), .3, .12, .6, .25, skin=True)
    moss = lambda c, b: mixc(col('4a6a22'), col('9aba4a'), max(0, min(1, (c.y - 1.1) / .3)))
    for k in range(0):
        a = (k - 3) * 9
        p0 = B.at(1.33 - abs(k - 3) * .02, a * 1.6, out=-.01).translation
        hd.tube([p0, p0 + Vector((0, -.12, .04)), p0 + Vector((.01 * (k - 3), -.26 - .03 * (k % 2), .02))], [.025, .018, .004], '6a8a2a', 'Moss', 5, exact=True, colorfn=moss)
    # flower crown on a vine, and her leaves
    B.ring(hd, 1.99, '3a6a2a', 'LeafHair', .025, 1.0, .0, wob=.02, rs=5)
    for k in range(11):
        F = B.at(1.99 + .02 * math.sin(k / 11 * math.tau * 5), k / 11 * 360, out=.04)
        pc = ('f4efe6', 'f6a8c8', 'f2d04a', 'b8a0f0')[k % 4]
        flower(hd, F, .075, pc, 'f2b81e' if k % 4 != 2 else 'a85a1e', k * 13)
        # neighbouring flowers' leaves cross: give each its own droop so none lie in one plane (they flickered)
        for j in (-1, 1): leaf2(hd, k / 11 * math.tau + j * .4, 1.32 + .1 * (j > 0) + .03 * (k % 3), .12, .07, '3a6a2a', '2a5a1e', '6aa03a', 3, .2, tuple(F @ Vector((0, 0, -.02))), k * 2 + j, across=1)
    tuft(hd, (0, 2.2, 0), 7, .95, .42, '8a2a4a', '1e5a1e', '5a9a2a', seed=9, spread=.55, curl=1.0, across=2, nseg=8)
    # toadstools on her shoulder
    for k, (a, y, sc) in enumerate(((-58, 1.62, 1), (-70, 1.55, .7), (-48, 1.58, .55))):
        F = B.at(y, a, out=-.02)
        hd.lathe([(.025, 0), (.022, .08), (.02, .1)], 'f4ead8', 'Paint', matrix=F @ Fr(pitch=-70, scale=(sc,) * 3), seg=8, exact=True)
        hd.lathe([(0, .07), (.07, .085), (.1, .11), (.085, .15), (.04, .17), (0, .175)], 'd8342c', 'Glaze', matrix=F @ Fr(pitch=-70, scale=(sc,) * 3), seg=14, exact=True,
                 colorfn=lambda c, b: (1, .97, .9) if noise.noise(c * 60) > .3 else b)
    # long root arms ending in twiggy fingers, hung with moss
    for nm, s in (('ArmL', -1), ('ArmR', 1)):
        a = m.part(nm, (s * .55, 1.5, 0), hd)
        h = Vector((s * .82, .62, .32))
        a.blend([('limb', [(s * .5, 1.5, 0), (s * .78, 1.3, .05), (s * .88, 1.0, .18), tuple(h)], [.16, .13, .1, .08])] +
                [('limb', [tuple(h), tuple(h + Vector((s * .05 * j, -.1, .06))), tuple(h + Vector((s * .09 * j, -.26, .1)))], [.05, .035, .01]) for j in (-1, 0, 1, 2)],
                '5a2a40', 'Paint', voxel=.02, smooth=3, tris=520, colorfn=bark)
        for k in range(3):
            q = Vector((s * (.62 + k * .1), 1.42 - k * .14, .04 + k * .05))
            a.tube([q, q + Vector((0, -.1, .02)), q + Vector((s * .01, -.22 - k * .03, .03))], [.02, .014, .003], '6a8a2a', 'Moss', 5, exact=True, colorfn=moss)
    return flat(m)


def sven():
    m = Model('NpcSven', 'Characters', aodist=.3, angle=70)
    B = Body([(0, .96), (.05, .955), (.12, .93), (.2, .87), (.255, .77), (.272, .65), (.262, .53), (.222, .43), (.15, .36), (.07, .32), (0, .31)])
    hd = m.part('Head', (0, .35, 0))
    skin = grad([(.31, 'e8cf8a'), (.55, 'e2bf66'), (.7, 'd8a860'), (.76, '9a4a8a'), (.96, '5e2a62')], .08, 9, rings=.04, rf=80)
    B.mesh(hd, 'e2c06a', 'Skin', skin, SEG(24), shade=.32)
    for k in range(6):
        a = k * 1.1
        hd.tube([(math.sin(a) * .09, .33, math.cos(a) * .09), (math.sin(a) * .13, .3, math.cos(a) * .13), (math.sin(a + .3) * .15, .27, math.cos(a + .3) * .15)], [.004, .003, .001], 'd8c08a', 'Skin', 5, exact=True)
    # wool socks, big mountain boots
    for s in (-1, 1):
        leg(m, (s * .075, .37, 0), (s * .1, .12, .01), .04, 'e2c06a')
        boot(m, s * .105, '6a4022', '2a2420', 'd8342c', 'eae4d8', toe='8a5a32', len_=.22, h=.15, w=.125)
        for k in range(4): m.box((.03, .012, .02), '1a1a1e', 'Rubber', (s * .105, .006, -.05 + k * .06), bevel=.004)
    # face: calm, sleepy, cold red nose
    for s, nm in ((-1, 'EyeL'), (1, 'EyeR')):
        eye(m, hd, nm, B.at(.67, s * 19, aim=.55), .06, '3a8ad0', lid=55, lidc='8a4a8a')
        brow(m, hd, 'Brow' + nm[-1], B.at(.75, s * 21, out=.008, aim=.5), .07, 'f0e0a0', .012, tilt=4, arch=.25, bushy=1)
        blush(hd, B.at(.585, s * 32, aim=.6), .042, 'f07080', 'e2bf66')
    sph(hd, .033, 'e0505e', 'SkinGloss', B.at(.615, 0, out=-.004) @ Fr(scale=(1.05, .95, .85)), 12)
    mouth(m, hd, B.at(.565, 0, out=.002), .085, .04, .27, .35)
    # knitted hat: ribbed cuff, pattern bands, earflaps with braids, pompom
    def knit(c, b):     # c: the hat's own coordinates
        y = c.y
        a = math.atan2(c.x, c.z)
        if .055 < y < .085: return col('f4f0e6') if math.sin(a * 16) * (y - .07) * 100 > -.3 and abs(((a * 16 / math.pi) % 2) - 1) < (y - .055) * 40 else col('c8303a')
        if .095 < y < .11 or .02 < y < .03: return col('1e3a6a')
        return mixc(b, (0, 0, 0), .14 * (.5 + .5 * math.cos(a * 44)) + .08 * max(0, (.15 - y) * 6))
    H = Fr((0, .8, -.01), pitch=-6)
    hd.lathe([(.24, -.02), (.25, .0), (.255, .04), (.24, .1), (.21, .15), (.15, .2), (.08, .225), (0, .23)], 'c8303a', 'Cloth', matrix=H, seg=SEG(28), exact=True, curve=2, colorfn=knit)
    hd.lathe([(.245, -.035), (.262, -.03), (.266, .0), (.262, .025), (.245, .03)], 'b02830', 'Cloth', matrix=H, seg=SEG(28), exact=True,
             colorfn=lambda c, b: mixc(b, (0, 0, 0), .25 * (.5 + .5 * math.cos(math.atan2(c.x, c.z) * 28))))
    fluff = lambda c, b: mixc(b, col('d8d0c4'), max(0, noise.noise(c * 90)))
    hd.blend([('ball', tuple(H @ Vector((0, .25, 0))), .06)] + [('ball', tuple(H @ Vector((math.cos(k) * .03, .25 + math.sin(k * 2.3) * .025, math.sin(k) * .03))), .035) for k in range(6)], 'f6f2ea', 'Cloth', voxel=.006, smooth=1, tris=300, colorfn=fluff)
    for s in (-1, 1):
        F = B.at(.72, s * 88, out=.006)
        bent(hd, [(-.06, .03), (.06, .03), (.05, -.04), (0, -.08), (-.05, -.04)], .018, 'c8303a', 'Cloth', F, .27, bevel=.005, colorfn=lambda c, b: b)
        q = F @ Vector((0, -.08, .01))
        hd.tube([q, q + Vector((0, -.06, .01)), q + Vector((0, -.12, .02))], .009, 'f4f0e6', 'Cloth', 6, exact=True, colorfn=lambda c, b: mixc(b, col('1e3a6a'), .5 * (.5 + .5 * math.sin(c.y * 300))))
        for k in range(5): m_ = hd.tube([q + Vector((0, -.12, .02)), q + Vector(((k - 2) * .006, -.16, .02 + (k % 2) * .004))], .003, 'f4f0e6', 'Cloth', 4, exact=True)
    # striped scarf with a hanging end and fringe
    sc = lambda c, b: col(('d8342c', 'f4f0e6', 'd8342c', '1e3a6a')[int((c.y * 60 + math.atan2(c.x, c.z) * 0) % 4)])
    def scarf(c, b):
        a = math.atan2(c.x, c.z)
        k = col('f4f0e6') if .55 < (a % 1.6) < .7 or .8 < (a % 1.6) < .95 else b
        k = mixc(k, (0, 0, 0), .2 * (.5 + .5 * math.sin(a * 90)))
        return mixc(k, mixc(col(b), col('5a0a14'), .5), .5 * max(0, min(1, (.512 - c.y) * 40)))
    B.ring(hd, .52, 'd8342c', 'Cloth', .02, 1.9, -.01, rs=SEG(7), seg=SEG(30), wob=.008, colorfn=scarf)
    B.ring(hd, .49, 'c82c28', 'Cloth', .017, 1.7, -.012, rs=SEG(6), seg=SEG(30), wob=.006, tilt=(.025, .012), colorfn=scarf)
    T0 = B.at(.5, 32, out=.04)
    sph(hd, .042, 'd8342c', 'Cloth', T0 @ Fr((0, .02, -.01), scale=(1.1, .9, .75)), SEG(10), colorfn=lambda v, b: mixc(b, (0, 0, 0), .15 * (.5 + .5 * math.sin(v.x * 300))))
    tail = [T0 @ Vector((0, 0, 0)), T0 @ Vector((.01, -.08, .02)), T0 @ Vector((.0, -.18, .02)), T0 @ Vector((-.01, -.25, .03))]
    hd.tube(tail, .03, 'd8342c', 'Cloth', 6, flat=.35, exact=True, colorfn=sc)
    for k in range(5): hd.tube([tail[-1] + Vector((-.024 + k * .012, 0, 0)), tail[-1] + Vector((-.026 + k * .013, -.04, .004))], .003, 'f4f0e6', 'Cloth', 4, exact=True)
    # rucksack with a bedroll, a tin mug and straps
    Pk = Fr((0, .62, -.33), pitch=8)
    hd.box((.36, .42, .2), 'd8702a', 'Cloth', matrix=Pk, bevel=.06, seg=2)
    hd.box((.26, .16, .06), 'c05a1e', 'Cloth', matrix=Pk @ Fr((0, -.08, -.1)), bevel=.025, seg=2)
    stitches(hd, [(-.12, .0, -.131), (.12, .0, -.131)], 'f4dca0', .016, (.0025, .0025, .008), Pk)
    hd.box((.27, .05, .02), '8a4a20', 'Cloth', matrix=Pk @ Fr((0, .02, -.125)), bevel=.008)
    hd.cyl(.06, .4, '2a6a8a', 'Cloth', matrix=Pk @ Fr((0, .26, .0), roll=90), seg=12, bevel=.012)
    for x in (-.12, .12): hd.torus(.063, .007, '5a3420', 'Cloth', matrix=Pk @ Fr((x, .26, 0), roll=90), seg=12, rs=4, exact=True)
    hd.cyl(.035, .06, 'b4bcc7', 'Metal', matrix=Pk @ Fr((.2, -.05, 0), roll=90), seg=12, bevel=.004)
    hd.torus(.018, .004, 'b4bcc7', 'Metal', matrix=Pk @ Fr((.235, -.05, 0)), seg=10, rs=4, exact=True)
    for s in (-1, 1):
        pts = [B.at(.75 - k * .07, s * (128 - k * 14), out=.012) @ Vector((0, 0, 0)) for k in range(6)]
        hd.tube(pts, .012, '3a2a20', 'Cloth', 5, flat=2.0, exact=True, curve=2)
        hd.box((.03, .03, .012), 'b4bcc7', 'Metal', matrix=B.at(.43, s * 60, out=.02), bevel=.003)
    B.ring(hd, .43, '3a2a20', 'Cloth', .01, 2.0, .004, rs=4)
    hd.box((.05, .035, .012), 'b4bcc7', 'Metal', matrix=B.at(.43, 0, out=.018), bevel=.004)
    # arms in red mittens; a trekking pole
    for nm, s in (('ArmL', -1), ('ArmR', 1)):
        pts = [(s * .25, .58, 0), (s * .33, .5, .04), (s * .35, .42, .1)]
        a = arm(m, hd, nm, pts, [.036, .032, .03], 'e2c06a', hand='c8303a', mitt=.045, fist=(s > 0),
                fn=lambda c, b: mixc(col('d8a860'), col('e8cf8a'), max(0, min(1, (.55 - c.y) / .1))))
        a.tube([tuple(a.hand - a.d * .055), tuple(a.hand - a.d * .025)], [.036, .038], 'f4f0e6', 'Cloth', 10, exact=True)
    a = m.parts[-1]
    g = a.hand
    a.tube([tuple(g + Vector((0, .12, 0))), tuple(g + Vector((.01, -.3, .04))), (.36, .02, .17)], .009, '3a6ab8', 'Metal', 6, exact=True)
    a.cyl(.016, .1, '2b2d35', 'Rubber', matrix=Fr(g + Vector((0, .02, 0))), seg=10)
    P1, P2 = g + Vector((.01, -.3, .04)), Vector((.36, .02, .17))
    q = P1.lerp(P2, (.08 - P1.y) / (P2.y - P1.y))
    a.lathe([(.0085, .007), (.03, -.001), (.036, -.004), (.034, -.008), (.0085, -.003)], '2b2d35', 'Rubber', matrix=Fr(q) @ Vector((0, 1, 0)).rotation_difference(P1 - P2).to_matrix().to_4x4(), seg=12, exact=True)
    return flat(m)


def dusty():
    m = Model('NpcDusty', 'Characters', aodist=.3, angle=70)
    rib = lambda a, y: .045 * math.cos(a * 9)
    B = Body([(0, 1.33), (.09, 1.32), (.15, 1.28), (.168, 1.2), (.165, 1.02), (.155, .82), (.145, .66), (.13, .54), (.1, .47), (0, .45)], sx=1.12, sz=.92)
    hd = m.part('Head', (0, .5, 0))

    def stalk(c, b):
        k = grad([(.45, '8a1028'), (.8, 'c02840'), (1.05, 'd84a5a'), (1.25, 'b8a050'), (1.33, '90a040')], .06, 6)(c, b)
        a = math.atan2(c.x, c.z)
        k = mixc(k, col('f08aa0'), .35 * max(0, math.cos(a * 9)) ** 4)
        if noise.noise(c * 70) > .45: k = mixc(k, col('f4c0c8'), .5)
        return k
    B.mesh(hd, 'c02840', 'Skin', stalk, SEG(30), shade=.32, ridge=rib)
    # long legs, cowboy boots with spurs
    for s in (-1, 1):
        leg(m, (s * .06, .52, 0), (s * .08, .14, .0), .036, '8a1028')
        boot(m, s * .085, '8a5a30', '3a2416', None, None, toe='6a4020', len_=.2, h=.17, w=.1, heel=.035)
        m.lathe([(.055, 0), (.06, .02), (.056, .04)], '6a4020', 'Cloth', (s * .085, .15, -.005), seg=12, exact=True)
        # spur strap wrapped round the heel (it hung 5 cm behind the boot), a shank out the back and the rowel on it
        bk = lambda dx: bootz(s * .085, dx, .05, .2, .17, .1, back=True)
        m.tube([(s * .085 + dx, .05, bk(dx) + .0015) for dx in (-.046, -.036, -.018, 0, .018, .036, .046)], .004, 'c8ccd0', 'Metal', 4, exact=True, curve=2)
        zb = bk(0)
        m.tube([(s * .085, .05, zb + .004), (s * .085, .052, zb - .03)], [.0045, .003], 'c8ccd0', 'Metal', 6, exact=True)
        S_ = Fr((s * .085, .052, zb - .034), roll=0)
        for k in range(5): m.box((.003, .028, .006), 'e0e4e8', 'Metal', matrix=S_ @ Fr(roll=k * 36), bevel=0)
        for k in range(3):     # stitching up the boot front, on the leather (it floated 1.3-1.6 cm off it)
            y = .1 + k * .02
            m.box((.016, .004, .004), 'e8c070', 'Cloth', (s * .085, y, bootz(s * .085, 0, y, .2, .17, .1) - .0008), bevel=0)
    # squinty prospector face, big red nose, droopy moustache and chin whiskers, gold tooth
    for s, nm in ((-1, 'EyeL'), (1, 'EyeR')):
        eye(m, hd, nm, B.at(1.1, s * 22, aim=.5), .05, '6a4a2a', lid=(70 if s < 0 else 45), lidc='c84a5a', look=(s * .1, 0))
        brow(m, hd, 'Brow' + nm[-1], B.at(1.17, s * 24, out=.008, aim=.5), .07, 'd8d4cc', .013, tilt=(-14 if s < 0 else 10), arch=.3, bushy=1)
    sph(hd, .04, 'c83050', 'SkinGloss', B.at(1.04, 0, out=-.002) @ Fr(scale=(1, .9, .85)), 12)
    wh = lambda c, b: mixc(b, col('8a8478'), .35 * max(0, noise.noise(c * 120)))
    for s in (-1, 1):
        hd.blend([('limb', [tuple(B.at(1.005, s * 3, out=.012).translation), tuple(B.at(.99, s * 18, out=.018).translation), tuple(B.at(.94, s * 30, out=.012).translation), tuple(B.at(.89, s * 32, out=.005).translation)], [.016, .022, .016, .006])], 'e8e4dc', 'Hair', voxel=.004, smooth=2, tris=280, colorfn=wh)
    hd.blend([('limb', [tuple(B.at(.92, 0, out=.0).translation), tuple(B.at(.86, 0, out=.02).translation), tuple(B.at(.8, 0, out=.01).translation + Vector((0, 0, .0)))], [.03, .025, .006])], 'e8e4dc', 'Hair', voxel=.005, tris=260, colorfn=wh)
    mouth(m, hd, B.at(.975, 0, out=.002), .1, .05, .17, .3, gold=True)
    # cowboy hat with a pinched crown, curled brim and silver conchos; a rhubarb leaf flopping out behind
    T = Fr((0, 1.27, -.01), pitch=-8, roll=-5)
    pinch = lambda c, b: b
    hd.lathe([(.13, 0), (.14, .06), (.135, .13), (.11, .17), (.06, .185), (0, .17)], 'a07a4a', 'Cloth', matrix=T, seg=SEG(24), exact=True, colorfn=lambda v, b: mixc(felt('7a5430', 'c8a070')(v, b), col('5a3a1e'), .45 * max(0, 1 - abs(v.y - .06) / .02)), curve=1)
    hd.lathe([(.133, .012), (.141, .016), (.142, .045), (.137, .048)], '4a2a18', 'Cloth', matrix=T, seg=SEG(24), exact=True)
    for k in range(5): sph(hd, .01, 'd8dce0', 'Metal', T @ Fr(yaw=k * 72 + 10) @ Fr((0, .03, .142), scale=(1, 1, .4)), 8, 4)
    polar(hd, .13, lambda a: .29 - .04 * math.sin(a) ** 2, lambda a, s: .01 + .11 * s ** 2 * math.sin(a) ** 2 - .03 * s * math.cos(a) ** 2, '9a7244', 'Cloth', T, .012, SEG(36), 3, colorfn=felt('6e4a28', 'c09868'))
    leaf2(hd, math.pi, 1.0, .55, .5, 'c02840', '3a7a2a', '7ab83a', 9, 1.4, tuple(T @ Vector((0, .1, -.08))), 21, across=3, vein='d84a5a', ruff=.3)
    # bandana
    B.ring(hd, .87, 'c82a2a', 'Cloth', .018, 1.0, .004, rs=5)
    bent(hd, [(-.09, 0), (.09, 0), (0, -.1)], .008, 'c82a2a', 'Cloth', B.at(.875, 0, out=.03), .2, bevel=.003, colorfn=lambda c, b: (1, .95, .9) if noise.noise(c * 200) > .35 else b)
    # belt and buckle
    B.ring(hd, .63, '4a2a18', 'Cloth', .01, 2.2, .002, rs=4)
    hd.box((.07, .05, .012), 'e8c040', 'Metal', matrix=B.at(.63, 0, out=.02), bevel=.006, seg=2)
    sph(hd, .012, 'c8a8a0', 'Metal', B.at(.63, 0, out=.03) @ Fr(scale=(1, 1, .4)), 8, 4)
    # pickaxe and a gold pan
    for nm, s in (('ArmL', -1), ('ArmR', 1)):
        pts = [(s * .17, .95, 0), (s * .26, .82, .03), (s * .28, .7, .1)]
        a = arm(m, hd, nm, pts, [.03, .026, .024], 'c02840', mitt=.038, fist=True, fn=lambda c, b: mixc(col('a01830'), col('d84a5a'), max(0, min(1, (c.y - .7) / .2))))
    a = m.parts[-1]
    g = a.hand
    PA = Fr(g, pitch=-10, roll=-12)
    a.tube([PA @ Vector((0, -.22, 0)), PA @ Vector((0, .45, 0))], [.016, .014], 'a07040', 'Wood', 8, exact=True, grain=1)
    a.tube([PA @ Vector((-.22, .36, 0)), PA @ Vector((-.1, .44, 0)), PA @ Vector((0, .46, 0)), PA @ Vector((.1, .44, 0)), PA @ Vector((.24, .36, 0))], [.004, .018, .026, .018, .004], '7a828c', 'Metal', 8, exact=True, curve=2)
    a.box((.05, .05, .04), '5a606a', 'Metal', matrix=PA @ Fr((0, .45, 0)), bevel=.008)
    a = m.parts[-2]
    g = a.hand + Vector((.06, .0, .06))
    a.lathe([(0, 0), (.12, .0), (.15, .04), (.155, .05), (.145, .05), (.115, .012), (0, .012)], '5a5048', 'Metal', matrix=Fr(g, pitch=25, roll=-10), seg=18, exact=True)
    for k in range(5): sph(a, .014 + .004 * (k % 2), 'f2c230', 'Metal', Fr(g, pitch=25, roll=-10) @ Fr((math.cos(k * 1.9) * .05, .02, math.sin(k * 1.9) * .05), scale=(1, .7, 1)), 6, 3)
    return flat(m)


def dj():
    m = Model('NpcDj', 'Characters', aodist=.3, angle=70)
    B = Body([(0, 1.02), (.015, .99), (.045, .92), (.09, .82), (.16, .7), (.225, .58), (.255, .47), (.25, .38), (.21, .3), (.14, .25), (.06, .225), (0, .22)])
    hd = m.part('Head', (0, .26, 0))

    def skin(c, b):
        k = grad([(.22, 'f0c0b0'), (.3, 'c86a50'), (.6, 'c87458'), (.85, 'a85a3a'), (1.0, 'c89a6a')], .06, 6)(c, b)
        a = math.atan2(c.x, c.z)
        k = mixc(k, col('7a3a4a'), .3 * max(0, math.sin(a * 14 + c.y * 2)) ** 6)
        return mixc(k, col('d890a8'), .25 * max(0, noise.noise(Vector((a * 3, c.y * 4, 0)))))
    B.mesh(hd, 'c87058', 'Skin', skin, SEG(24), shade=.32)
    for k in range(6): hd.tube([(0, .99, 0), (math.sin(k) * .03, 1.05 + k * .005, math.cos(k) * .03), (math.sin(k) * .05, 1.08 + k * .008, math.cos(k) * .06)], [.006, .004, .001], 'd8b080', 'Paint', 4, exact=True)
    for k in range(7): a = k * .9; hd.tube([(math.sin(a) * .05, .23, math.cos(a) * .05), (math.sin(a) * .09, .2, math.cos(a) * .09), (math.sin(a + .3) * .1, .16, math.cos(a + .3) * .1)], [.004, .003, .001], 'e8d8c0', 'Skin', 4, exact=True)
    # high-tops
    for s in (-1, 1):
        leg(m, (s * .07, .3, 0), (s * .09, .12, .01), .036, 'c86a50')
        boot(m, s * .095, 'f6f4f0', 'e040a0', 'e040a0', 'ffffff', toe='e8e6e2', len_=.2, h=.16, w=.115)
        m.box((.006, .05, .06), '2a2a3a', 'Paint', (s * (.095 + .056), .09, .03), bevel=.002)
    # cool half-lidded eyes over pushed-down shades
    for s, nm in ((-1, 'EyeL'), (1, 'EyeR')):
        eye(m, hd, nm, B.at(.585, s * 19, aim=.5), .052, '6a3a8a', lid=62, lidc='a85a48', look=(0, .3))
        brow(m, hd, 'Brow' + nm[-1], B.at(.66, s * 21, out=.006, aim=.5), .06, '4a2030', .011, tilt=(-8 if s < 0 else 12), arch=.2)
    for s in (-1, 1):
        G = B.at(.54, s * 20, out=.034, aim=.45)
        bent(hd, [(-.055, .022), (.055, .026), (.05, -.012), (.02, -.03), (-.04, -.026), (-.055, -.005)], .012, '140f1c', 'Glaze', G, .26, bevel=.004,
             colorfn=lambda c, b: mixc(b, col('e040a0'), .35 * max(0, min(1, (c.y - .54) * 25))))
    hd.tube([B.at(.555, -34, out=.03) @ Vector((0, 0, 0)), B.at(.56, -20, out=.04) @ Vector((0, .012, 0)), B.at(.565, 0, out=.03) @ Vector((0, .01, 0)), B.at(.56, 20, out=.04) @ Vector((0, .012, 0)), B.at(.555, 34, out=.03) @ Vector((0, 0, 0))], .008, '1a1420', 'Plastic', 6, exact=True, curve=2)
    for s in (-1, 1): hd.tube([B.at(.555, s * 34, out=.03) @ Vector((0, 0, 0)), B.at(.565, s * 60, out=.012) @ Vector((0, 0, 0)), B.at(.6, s * 86, out=.01) @ Vector((0, 0, 0))], .005, '1a1420', 'Plastic', 5, exact=True, curve=2)
    sph(hd, .026, 'd88068', 'Skin', B.at(.5, 0, out=-.004) @ Fr(scale=(1, .9, .8)), 10)
    mouth(m, hd, B.at(.455, 0, out=.002), .11, .05, .27, .45)
    # big headphones with glowing rings
    for s in (-1, 1):
        E = B.at(.6, s * 90, out=.01)
        hd.lathe([(0, 0), (.08, 0), (.085, .01), (.085, .05), (.075, .06), (0, .06)], '1e1a28', 'Plastic', matrix=E @ Fr(pitch=90), seg=20, exact=True)
        hd.torus(.068, .018, '3a3048', 'Cloth', matrix=E @ Fr((0, 0, .0), pitch=90), seg=20, rs=6, exact=True)
        hd.torus(.07, .006, ('ff4ad8', '4ae8ff')[s > 0], 'Emit', matrix=E @ Fr((0, 0, .05), pitch=90), seg=20, rs=4, exact=True)
        sph(hd, .03, 'e040a0', 'Glaze', E @ Fr((0, 0, .062), scale=(1, 1, .3)), 12)
    band = []
    for t in range(-90, 91, 15):
        y = .66 + .25 * math.cos(math.radians(t))
        band.append(Vector((math.copysign(B.R(y) + .022, t) if t else 0, y + (.02 if t == 0 else 0), -.01)))
    hd.tube(band, .018, '1e1a28', 'Plastic', 6, flat=.45, exact=True, curve=2)
    # gold chain with a record pendant
    hd.tube([B.at(.5 - .17 * math.cos(math.radians(a)) ** 2 + .0, a, out=.008) @ Vector((0, 0, 0)) for a in range(-70, 71, 10)], .006, GOLD, 'Metal', 4, exact=True, curve=2)
    P = B.at(.32, 0, out=.03)
    hd.lathe([(0, .005), (.05, .005), (.05, -.005), (0, -.005)], '141018', 'Glaze', matrix=P @ Fr(pitch=90), seg=20, exact=True)
    hd.lathe([(0, .007), (.018, .007), (.018, -.007), (0, -.007)], 'ff4ad8', 'Paint', matrix=P @ Fr(pitch=90), seg=12, exact=True)
    # one arm pointing at the sky, one hand on the headphones
    for nm, s in (('ArmL', -1), ('ArmR', 1)):
        pts = [(s * .24, .48, 0), (s * .33, .6, .05), (s * .36, .78, .06)] if s > 0 else [(s * .24, .48, 0), (s * .34, .52, .05), (s * .3, .62, .06)]
        a = arm(m, hd, nm, pts, [.034, .028, .026], 'c86a50', mitt=.04, fist=True, fn=lambda c, b: mixc(col('b85a40'), col('d88068'), max(0, min(1, (c.y - .45) / .3))))
        a.tube([tuple(a.hand + a.d * .03), tuple(a.hand + a.d * .1)], [.013, .01], 'c86a50', 'Paint', 8, exact=True) if s > 0 else None
        a.torus(.03, .007, GOLD, 'Metal', matrix=Fr(a.hand - a.d * .04, pitch=90) if False else Fr(tuple(a.hand - a.d * .035)), seg=14, rs=4, exact=True)
    return flat(m)


def bolt():
    import tools
    m = tools.bot('NpcBolt', 'e06a2c', '8a3018', 'ffd27a', folder='Characters', prop=False, arms='RobotPlucker', lite=True)
    a = m.part('Antenna', (0, .87, -.05))
    a.cyl(.03, .03, '4b515b', 'Metal', (0, .885, -.05), seg=12, bevel=.004)
    a.tube([(math.sin(t * 2.6) * .018, .9 + t * .028, -.05 + math.cos(t * 2.6) * .018) for t in range(9)], .0045, 'b4bcc7', 'Metal', 6, exact=True)
    a.tube([(0, 1.12, -.05), (0, 1.2, -.05)], .005, 'b4bcc7', 'Metal', 6, exact=True)
    sph(a, .032, '7fe3ff', 'Emit', pos=(0, 1.23, -.05), seg=14)
    a.torus(.034, .005, 'e0a93e', 'Metal', matrix=Fr((0, 1.205, -.05)), seg=14, rs=4, exact=True)
    m.text('B0-LT', .05, '2b2d35', (.3125, .5, 0), (0, 90, 0), .006)
    m.box((.004, .11, .14), 'b4bcc7', 'Metal', (-.285, .52, -.08), (0, 0, 6), bevel=.003)
    for y in (.475, .565):
        for z in (-.14, -.02): sph(m, .006, 'e0a93e', 'Metal', pos=(-.288, y, z), seg=6, rings=3)
    m.box((.16, .1, .012), 'ffd27a', 'Plastic', (0, .905, .16), (-20, 0, 0), bevel=.004)
    m.text('No.1', .045, 'a8261e', (0, .91, .168), (-20, 180, 0), .004)
    return flat(m)


CAST = [bolt, trix, mayor, tilly, prof, mother, captain, sven, dusty, dj]


def build():
    for f in CAST: f()


if __name__ == '__main__':
    reset(); build()
    finish_all(os.path.join(ROOT, 'blender', 'chars.blend'), sys.argv[-1] if sys.argv[-1].endswith('.png') else None)
