"""Hand tools, gadgets and robots."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *
import beets

WOOD, WOODD, STEEL, STEELD = 'b07a45', '6e4526', 'b4bcc7', '4b515b'
BEET, TEAL, CREAM, BRASS, DARK = 'a3205a', '1f8a8c', 'f3e6c9', 'e0a93e', '2b2d35'
GLOVE, GLOVED, DENIM = 'ecb54c', 'b97a24', '3f6fa8'


def ring(n, R, o=0.0):
    return [(math.cos(i / n * math.tau + o) * R, math.sin(i / n * math.tau + o) * R) for i in range(n)]


def leather(c, b):
    """Glove leather: worn pale on the knuckles, darker towards the palm."""
    n = noise.noise(Vector((c.x * 40, c.y * 40, c.z * 40)))
    return mixc(mixc(hexc(GLOVE), hexc(GLOVED), max(0, min(1, .35 + c.z * 14)) * .55), hexc('ffdc8a'), max(0, n) * .35)


def sleeve(m, a, b, r=.04):
    """Ribbed cuff and a denim sleeve from the wrist a towards the elbow b."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    m.tube([a - d * .012, a + d * .004, a + d * .03, a + d * .046], [r * .92, r * 1.04, r * 1.08, r * .98], BEET, 'Cloth', 20)
    for k in range(3): m.tube([a + d * (.004 + k * .013), a + d * (.011 + k * .013)], r * 1.13, 'bd3a72', 'Cloth', 20)
    m.tube([a + d * .04, a + d * .05, a + d * .12, b.lerp(a, .4), b], [r * 1.12, r * 1.2, r * 1.17, r * 1.3, r * 1.45], DENIM, 'Cloth', 20)
    m.tube([a + d * .052, a + d * .066], r * 1.25, '5a8cc4', 'Cloth', 20)


# ---------------------------------------------------------------- shared kit for close-up detail
def mul(b, k):
    return tuple(min(1, v * k) for v in b)


def axisM(at, n=(0, 1, 0), spin=0):
    """Matrix that puts local +Y along n at point at (bolts, labels, fittings)."""
    q = Vector((0, 1, 0)).rotation_difference(Vector(n).normalized()).to_matrix().to_4x4()
    return Matrix.Translation(Vector(at)) @ q @ Matrix.Rotation(math.radians(spin), 4, 'Y')


def faceM(at, n=(0, 0, 1), up=(0, 1, 0)):
    """Matrix whose +Z is the normal n and +Y leans to up: decals lying on a surface."""
    z = Vector(n).normalized(); x = Vector(up).cross(z)
    if x.length < 1e-6: x = Vector((1, 0, 0))
    x.normalize(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(at)
    return M


def shade(lo, hi, dk=.74, lt=1.1, axis=1, inner=None):
    """Colour fn: darker towards lo, lighter towards hi (grimy bottoms, sunlit tops)."""
    def fn(c, b):
        t = max(0., min(1., (c[axis] - lo) / (hi - lo)))
        b = mul(b, dk + (lt - dk) * t * t * (3 - 2 * t))
        return inner(c, b) if inner else b
    return fn


def woodfn(dark=WOODD, hold=(), f=1.0, polish='5a3418', axis=1):
    """Wood along an axis (Y by default): streaky grain, the odd knot, and a dark polish where hands have worn it."""
    o = [i for i in range(3) if i != axis]
    def fn(c, b):
        u, y, w = c[o[0]], c[axis], c[o[1]]
        a = math.atan2(u, w)
        n = noise.noise(Vector((math.cos(a) * 1.3, y * 2.2 * f, math.sin(a) * 1.3)))
        s = .5 + .5 * math.sin(a * 5 + y * 4 * f + n * 9)
        r = mixc(b, hexc(dark), .45 * s ** 3)
        r = mixc(r, hexc('f0c88a'), .3 * max(0, n))
        kn = noise.noise(Vector((u * 9, y * 7 * f, w * 9)))
        if kn > .55: r = mixc(r, hexc('4a2a14'), min(1, (kn - .55) * 5))
        for h in hold:
            k = max(0, 1 - abs(y - h) / .09)
            r = mixc(r, hexc(polish), .5 * k * k)
        return r
    return fn


def forged(lo, hi, base='5f6670', tip='e6edf4', rust=.0, axis=1):
    """Steel that is dark and scaly at the root and polished bright by use at the working end."""
    def fn(c, b):
        t = max(0., min(1., (c[axis] - lo) / (hi - lo)))
        r = mixc(hexc(base), hexc(tip), t ** 1.6)
        n = noise.noise(Vector((c.x * 70, c.y * 70, c.z * 70)))
        r = mul(r, .92 + .12 * n)
        if rust and n > .3 and t < .55: r = mixc(r, hexc('9a4a22'), min(1, (n - .3) * 3) * rust * (1 - t / .55))
        return r
    return fn


def dense(pts, rs, ds=.03):
    """Catmull-Rom through pts, resampled every ds (enough rings for grain and colour to read)."""
    P, R = spline(pts, rs, 16)
    L = [0.0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    n = max(2, int(L[-1] / ds) + 1)
    out, ro, j = [], [], 0
    for i in range(n + 1):
        s = L[-1] * i / n
        while j < len(L) - 2 and L[j + 1] < s: j += 1
        t = (s - L[j]) / max(1e-9, L[j + 1] - L[j])
        out.append(P[j].lerp(P[j + 1], t)); ro.append(R[j] * (1 - t) + R[j + 1] * t)
    return out, ro


def shaft(m, pts, rs, color=WOOD, hold=(), seg=14, ds=.03, **kw):
    """A turned wooden handle along Y with grain and worn hand-holds."""
    P, R = dense(pts, rs, ds)
    kw.setdefault('colorfn', woodfn(hold=hold))
    return m.tube(P, R, color, 'Wood', seg, exact=True, grain=1, uvs=kw.pop('uvs', 5), **kw)


def hexbolt(p, at, n=(0, 0, 1), r=.006, c=STEEL, washer=True, spin=0):
    """Hex head on a washer, sitting on a surface with normal n."""
    M = axisM(at, n, spin)
    if washer: p.lathe([(r * 1.55, -r * .12), (r * 1.55, r * .22), (r * 1.3, r * .3), (0, r * .3)], c, 'Metal', matrix=M, seg=10, exact=True, vary=.08)
    # the hex sits on its washer, or straight on the surface (a touch sunk so it never hovers)
    p.cyl(r, r * .7, c, 'Metal', matrix=M @ Matrix.Translation((0, (r * .3 if washer else -r * .1) + r * .35, 0)), seg=6, bevel=r * .16, vary=.08)


def screw(p, at, n=(0, 0, 1), r=.005, c=STEEL, spin=0):
    """Domed slotted screw head."""
    M = axisM(at, n, spin)
    p.lathe([(r, 0), (r * .96, r * .22), (r * .72, r * .42), (0, r * .5)], c, 'Metal', matrix=M, seg=8, exact=True, vary=.1)
    p.box((r * 1.7, r * .3, r * .32), '30333c', 'Metal', matrix=M @ Matrix.Translation((0, r * .42, 0)), bevel=0)


def rivet(p, at, n=(0, 0, 1), r=.004, c=BRASS):
    M = axisM(at, n)
    p.lathe([(r, 0), (r * .9, r * .35), (r * .55, r * .62), (0, r * .7)], c, 'Metal', matrix=M, seg=8, exact=True, vary=.1)


def label(p, txt, size, c, M, depth=.0016, mat='Paint', font='Fredoka-SemiBold.ttf', R=None, solid=False):
    """Raised lettering placed by a matrix, readable from the matrix's +Z. R curls it round a cylinder (axis Y).
    solid keeps the glyph walls: embossed letters whose foot sinks into the plate under them."""
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.resolution_u = txt, size, 'CENTER', 'CENTER', depth / 2, 1
    cu.font = bpy.data.fonts.load(os.path.join(ROOT, 'game', 'Assets', 'Fonts', font), check_existing=True)
    ob = bpy.data.objects.new('t', cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    b = bmesh.new(); b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bpy.data.objects.remove(ob)
    b.normal_update()
    if not solid:
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z < .9], context='FACES_ONLY')   # a printed decal: just the face
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=math.radians(4), verts=b.verts, edges=b.edges)
    if R:
        for v in b.verts: v.co.z -= v.co.x ** 2 / (2 * R)
    # Blender text lies in XY facing +Z (Blender); flip x so it reads right through the Unity mirror
    return p.add(b, c, mat, matrix=M @ Matrix.Diagonal((-1, 1, 1, 1)), smooth=False, vary=0)


def rrect(w, h, r, n=3):
    """Rounded-rectangle outline."""
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return out


def sticker(p, M, w, h, c, txt=None, tc=DARK, ts=None, border=None, r=None, d=.0012, R=None):
    """A slightly raised decal with optional border and text, lying on the XY plane of M facing +Z.
    R bends it round a cylinder of that radius (about Y)."""
    from chars import bent
    r = r if r is not None else min(w, h) * .22
    dd = max(d, .0016)
    M = M @ Matrix.Translation((0, 0, .0011 - dd / 2)); d = dd
    if border:
        bw = min(w, h) * .1
        inner = rrect(w - bw * 2, h - bw * 2, max(.0005, r - bw))
        frame(p, rrect(w, h, r), inner, d, border, 'Paint', M, R=R or 1e9)
        bent(p, inner, d, c, 'Paint', M, R=R or 1e9, Rv=1e9)
    else:
        bent(p, rrect(w, h, r), d, c, 'Paint', M, R=R or 1e9, Rv=1e9)
    if txt:
        # printed face 1.1 mm proud of the sticker (stacked decals under 1 mm apart flicker at range), curled with it
        label(p, txt, ts or h * .5, tc, M @ Matrix.Translation((0, -(ts or h * .5) * .05, d * .5 + .0011 - d * .4)), depth=d * .8, R=R)


def frame(p, outer, inner, depth, c, mat, M, R=1e9, Rv=1e9):
    """A flat ring between two outlines with the same number of points (a sticker's border), bent like chars.bent()."""
    b = bmesh.new()
    lay = lambda pts, z: [b.verts.new((x, y, z)) for x, y in pts]
    ob, ot, ib, it = lay(outer, -depth / 2), lay(outer, depth / 2), lay(inner, -depth / 2), lay(inner, depth / 2)
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        for q in ((ot[i], ot[j], it[j], it[i]), (ob[j], ob[i], ib[i], ib[j]), (ob[i], ob[j], ot[j], ot[i]), (ib[j], ib[i], it[i], it[j])):
            b.faces.new(q)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for v in b.verts:
        v.co.z -= v.co.x ** 2 / (2 * R) + v.co.y ** 2 / (2 * Rv)
    return p.add(b, c, mat, matrix=M, smooth=False, vary=0)


def wrap(p, y0, y1, R, c, turns=None, w=.009, t=.0022, x=0, z=0, mat='Cloth', fn=None, seg=14, M=None):
    """Tape or leather wound round a handle along Y: overlapping lapped bands, each edge standing proud."""
    n = max(2, int(round((y1 - y0) / w)))
    prof = [(R, y0 - .001)]
    for i in range(n):
        a = y0 + (y1 - y0) * i / n; b_ = y0 + (y1 - y0) * (i + 1) / n
        prof += [(R + t * .55, a + .0004), (R + t, b_ - (b_ - a) * .12), (R + t * .35, b_)]
    prof.append((R, y1 + .001))
    kw = dict(matrix=M) if M is not None else dict(pos=(x, 0, z))
    p.lathe(prof, c, mat, seg=seg, exact=True, colorfn=fn or (lambda q, b: mul(b, .9 + .18 * noise.noise(q * 300))), vary=.08, **kw)


def clamp(p, M, R, c=STEEL, w=.008):
    """Worm-drive hose clamp round a pipe along M's Y."""
    p.lathe([(R, -w / 2), (R + .0015, -w / 2), (R + .0015, w / 2), (R, w / 2)], c, 'Metal', matrix=M, seg=fine(R) if R > .02 else 16, exact=True)
    p.box((w * 1.3, w * 1.2, w * 1.5), c, 'Metal', matrix=M @ Matrix.Translation((R + w * .7, 0, 0)), bevel=w * .2)
    p.cyl(w * .35, w * 1.9, '8a929e', 'Metal', matrix=M @ Matrix.Translation((R + w * .9, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), seg=6, bevel=w * .05)


def cable(p, pts, r, c='23252c', ties=(), tc='e8e0d0', curve=4, seg=8):
    """A rubber cable with zip ties at fractions along it."""
    P, Rr = dense(pts, [r] * len(pts), r * 4)
    p.tube(P, Rr, c, 'Rubber', seg, exact=True)
    for f in ties:
        i = min(len(P) - 2, int(f * (len(P) - 1)))
        d = (P[i + 1] - P[i]).normalized()
        p.lathe([(r * 1.25, -r * .5), (r * 1.25, r * .5)], tc, 'Plastic', matrix=axisM(P[i], d), seg=8, exact=True)
        p.box((r * 1.1, r * 1.2, r * 1.1), tc, 'Plastic', matrix=axisM(P[i], d) @ Matrix.Translation((r * 1.6, 0, 0)), bevel=0)


def gauge(p, M, r, face=CREAM, rim=BRASS, needle='e0303a', a=-30):
    """Round dial: brass bezel, cream face with ticks, red needle, glass. Faces M's +Z."""
    from chars import Fr
    F = r * .2      # dial face height
    p.lathe([(0, 0), (r * 1.18, 0), (r * 1.22, r * .14), (r * 1.12, r * .3), (r * 1.02, r * .3), (r * .98, F)], rim, 'Metal', matrix=M @ Fr(pitch=90), seg=20, exact=True)
    p.cyl(r * .99, F * .55, face, 'Paint', matrix=M @ Fr((0, 0, F * .725), pitch=90), seg=20)
    for k in range(7):
        t = math.radians(-120 + k * 40)
        p.box((r * .06, r * .22, .0014), DARK, 'Paint', matrix=M @ Fr((math.sin(t) * r * .78, math.cos(t) * r * .78, F + .0004), roll=-math.degrees(t)), bevel=0)
    p.box((r * .2, r * .2, .0014), 'e0303a', 'Paint', matrix=M @ Fr((math.sin(math.radians(100)) * r * .66, math.cos(math.radians(100)) * r * .66, F + .0004), roll=-100), bevel=0)
    p.box((r * .07, r * .78, .0012), needle, 'Paint', matrix=M @ Fr((0, 0, F + .0007), roll=a) @ Fr((0, r * .3, 0)), bevel=0)
    p.cyl(r * .1, .0038, DARK, 'Metal', matrix=M @ Fr((0, 0, F + .0009), pitch=90), seg=8)


def hazard(c, b, f=60, y='f2c230', k='2b2d35'):
    return hexc(y) if math.sin((c.x + c.y + c.z) * f) > 0 else hexc(k)


def tools():
    from chars import Fr, stitches
    # Gloved hand for the first-person view, palm forward, fingers up (+Y).
    m = Model('Hand', 'Tools', aodist=.06, ao=.6, angle=80)
    sh = [('ball', (0, .048, 0), .046, (1.12, 1.12, .55)), ('ball', (0, .012, 0), .038, (1, .9, .62))]
    for x, l in ((-.040, .078), (-.0135, .094), (.0135, .089), (.039, .068)):
        sh.append(('limb', [(x * .9, .072, -.002), (x * 1.16, .082 + l * .45, .004), (x * 1.3, .082 + l * .8, .019), (x * 1.34, .082 + l, .040)], [.0155, .0145, .0135, .0122]))
    sh.append(('limb', [(-.026, .018, .004), (-.060, .040, .016), (-.078, .068, .030), (-.084, .092, .044)], [.0195, .0180, .0158, .0135]))
    m.blend(sh, GLOVE, 'Cloth', voxel=.0027, smooth=3, tris=3200, colorfn=leather)
    for x in (-.026, 0, .026): m.tube([(x * .8, .038, -.0245), (x * 1.02, .062, -.0265), (x * 1.15, .082, -.020)], [.0012, .0022, .0012], GLOVED, 'Cloth', 8, curve=3, vary=0)
    # wrist strap with a brass snap and a sewn-on tag across the back of the hand
    m.torus(.0395, .0042, GLOVED, 'Cloth', (0, .004, 0), seg=28, rs=6, exact=True, scale=(1, 1.6, .68), colorfn=leather)
    m.cyl(.0062, .003, BRASS, 'Metal', (.012, .004, -.0285), (90, 0, 0), seg=12, bevel=.0008)
    m.ball(.0035, 'fff0c0', 'Metal', (.012, .004, -.0303), scale=(1, 1, .4))
    sticker(m, faceM((-.014, .03, -.0262), (0, -.15, -1)), .016, .011, CREAM, 'QB', BEET, ts=.0065, d=.0008)
    stitches(m, [(-.034, .026, -.022), (-.03, .06, -.0255), (-.022, .085, -.024)], GLOVED, every=.007, size=(.0011, .0011, .004))
    stitches(m, [(.034, .026, -.022), (.031, .058, -.0255), (.026, .08, -.024)], GLOVED, every=.007, size=(.0011, .0011, .004))
    sleeve(m, (0, -.018, 0), (0, -.34, -.03), .036)

    # The same glove closed around a handle that runs along Y. The sleeve leaves towards -Z.
    m = Model('Grip', 'Tools', aodist=.06, ao=.6, angle=80)
    sh = [('ball', (-.034, 0, -.012), .034, (.62, 1.25, 1.05)), ('ball', (-.024, 0, -.040), .034, (.85, 1.05, .9))]
    for k, y in enumerate((.039, .0135, -.0125, -.037)):
        q = 1 - .04 * abs(k - 1)
        sh.append(('limb', [(-.036, y, .004), (-.020, y, .034 * q), (.012, y, .036 * q), (.032, y, .012), (.024, y, -.010)], [.0150, .0150, .0146, .0135, .0118]))
    sh.append(('limb', [(-.026, .020, -.040), (.004, .044, -.036), (.028, .050, -.014), (.030, .048, .012)], [.0175, .0165, .0150, .0128]))
    m.blend(sh, GLOVE, 'Cloth', voxel=.0027, smooth=3, tris=3000, colorfn=leather)
    m.torus(.031, .004, GLOVED, 'Cloth', (-.022, -.001, -.058), (90, 0, 0), seg=28, rs=6, exact=True, scale=(1.05, 1.25, 1), colorfn=leather)
    m.cyl(.0058, .003, BRASS, 'Metal', (-.0545, -.001, -.058), (0, 0, 90), seg=12, bevel=.0008)
    m.ball(.0033, 'fff0c0', 'Metal', (-.0562, -.001, -.058), scale=(.4, 1, 1))
    stitches(m, [(-.052, .03, -.03), (-.055, .0, -.028), (-.052, -.03, -.03)], GLOVED, every=.007, size=(.0011, .0011, .004))
    sleeve(m, (-.022, -.002, -.072), (-.03, -.02, -.42), .034)

    # --- Pitchfork: ash handle worn dark where the hands go, forged socket and tines polished bright by use.
    m = Model('Pitchfork', 'Tools', aodist=.12)
    shaft(m, [(0, -.772, 0), (0, -.74, 0), (.002, -.2, 0), (-.002, .2, 0), (0, .40, 0)], [.019, .0206, .0188, .0186, .0176], hold=(.24, -.12))
    m.lathe([(0, -.79), (.011, -.788), (.0185, -.782), (.0224, -.772), (.0224, -.744), (.0208, -.736)], BRASS, 'Metal', seg=20, exact=True, colorfn=shade(-.79, -.74, .7, 1.1))
    for a in (0, 180): rivet(m, (math.sin(math.radians(a)) * .0223, -.758, math.cos(math.radians(a)) * .0223), (math.sin(math.radians(a)), 0, math.cos(math.radians(a))), .0032, 'c08a2e')
    for y, c in ((-.705, BEET), (-.682, CREAM), (-.659, BEET)): m.tube([(0, y, 0), (0, y + .02, 0)], .0221, c, 'Paint', 16, exact=True)
    m.tube([(-.0205, -.718, 0), (-.03, -.728, .003), (-.034, -.77, .01), (-.016, -.81, .014), (.016, -.81, .014), (.034, -.77, .01), (.03, -.728, .003), (.0205, -.718, 0)], .0032, '7a4a26', 'Cloth', 6, curve=3, exact=True)
    sk = forged(.37, .55, '4f555e', '9aa3ae')
    m.lathe([(.0182, 0), (.0236, .003), (.0242, .012), (.0236, .024), (.0212, .028), (.0202, .06), (.0178, .095), (.0148, .122), (.0132, .14), (.0136, .148), (.0125, .156)], STEELD, 'Metal', (0, .37, 0), seg=20, exact=True, colorfn=forged(0, .18, '4f555e', '9aa3ae'))
    m.box((.004, .11, .0016), '3e434b', 'Metal', matrix=Fr((0, .435, -.0205), pitch=-4), bevel=0)
    for y in (.385, .455): hexbolt(m, (.0241 if y < .4 else .0230, y, 0), (1, 0, 0), .0036, '7d8590', washer=False); m.cyl(.0024, .046, '7d8590', 'Metal', (0, y, 0), (0, 0, 90), seg=8)
    label(m, 'QB', .011, '3a3e46', faceM((0, .41, .0206), (0, 0, 1)), .0007)
    m.tube([(0, .50, 0), (0, .515, 0), (0, .53, 0)], [.0142, .0152, .0128], STEELD, 'Metal', 14, exact=True, colorfn=sk)
    for s in (-1, 1):
        m.tube([(0, .515, 0), (s * .045, .512, 0), (s * .10, .522, .002), (s * .132, .556, .010), (s * .139, .66, .022), (s * .137, .78, .016), (s * .136, .895, -.018)], [.0128, .0128, .012, .0114, .0102, .0082, .0012], STEEL, 'Metal', 10, curve=5, exact=True, flat=.78, colorfn=forged(.5, .9, '7a838f', 'f6f9fc', .7))
    for x in (-.046, .046):
        m.tube([(x, .512, 0), (x * 1.02, .556, .009), (x * 1.03, .67, .022), (x * 1.03, .79, .016), (x * 1.03, .91, -.018)], [.0114, .0112, .0102, .0082, .0012], STEEL, 'Metal', 10, curve=5, exact=True, flat=.78, colorfn=forged(.5, .92, '7a838f', 'f6f9fc', .7))
    m.tube([(-.13, .55, .008), (-.07, .528, .004), (0, .523, .003), (.07, .528, .004), (.13, .55, .008)], .0062, '59606a', 'Metal', 8, curve=3, exact=True, flat=1.3)
    # a card price tag still tied on with string
    m.tube([(0, .356, .0186), (.016, .352, .012), (.03, .33, .016), (.034, .30, .022)], .0011, 'e8dcc0', 'Cloth', 4, curve=2, exact=True)
    sticker(m, Fr((.04, .28, .024), yaw=-20, roll=-12), .03, .046, 'f4e8c8', '$', 'b8302a', ts=.02, d=.0009, r=.004)

    # --- Rake: leaf rake, sprung steel fan clamped into a beet-red socket.
    m = Model('Rake', 'Tools', aodist=.12)
    shaft(m, [(0, -.772, 0), (0, -.74, 0), (0, .38, 0)], [.0185, .0205, .0172], hold=(.24, -.12))
    m.lathe([(0, -.79), (.011, -.788), (.0185, -.782), (.0224, -.772), (.0224, -.744), (.0208, -.736)], TEAL, 'Plastic', seg=20, exact=True, colorfn=shade(-.79, -.74, .7, 1.1))
    for y in (-.70, -.62): m.tube([(0, y, 0), (0, y + .05, 0)], .0226, TEAL, 'Cloth', 16, exact=True)
    m.cyl(.0055, .044, DARK, 'Rubber', (0, -.70, 0), (0, 0, 90), seg=8)
    gl = shade(0, .135, .72, 1.12)
    m.lathe([(.0180, 0), (.0235, .004), (.0240, .03), (.021, .045), (.023, .09), (.034, .125), (.030, .135), (0, .135)], BEET, 'Glaze', (0, .35, 0), curve=3, colorfn=gl)
    for y in (.364, .376): m.torus(.0242, .0016, CREAM, 'Plastic', (0, y, 0), seg=24, rs=4, exact=True)
    m.ball(.0055, BRASS, 'Metal', (0, .372, .022))
    sticker(m, faceM((0, .412, .0236), (0, 0, 1)), .026, .016, CREAM, 'QB', BEET, ts=.0085, d=.0008, R=.023)
    for i in range(11):
        a = math.radians((i - 5) * 8.6); sn, cs = math.sin(a), math.cos(a)
        m.tube([(sn * .03, .455 + cs * .012, 0), (sn * .12, .455 + cs * .12, .012), (sn * .24, .455 + cs * .24, .016), (sn * .315, .455 + cs * .315, .010), (sn * .333, .455 + cs * .333, .030), (sn * .330, .455 + cs * .330, .062)], [.0062, .0060, .0058, .0055, .0050, .0030], STEEL, 'Metal', 8, flat=.62, curve=3, exact=True,
               colorfn=lambda c, b, a=a: forged(.08, .34, '6a7480', 'eef3f8', .5)(Vector((0, (c - Vector((0, .455, 0))).length, 0)), b))
    for R_, q in ((.15, .0078), (.235, .006)): m.tube([(math.sin(math.radians(a)) * R_, .455 + math.cos(math.radians(a)) * R_, .016) for a in range(-45, 46, 6)], q, BEET, 'Glaze', 10)
    # clamp plate across the tine roots
    m.tube([(math.sin(math.radians(a)) * .072, .455 + math.cos(math.radians(a)) * .072, .006) for a in range(-48, 49, 8)], .0072, '4f555e', 'Metal', 8, exact=True, flat=2.2)
    for a in (-30, 0, 30): hexbolt(m, (math.sin(math.radians(a)) * .072, .455 + math.cos(math.radians(a)) * .072, .0129), (0, 0, 1), .0042, '8a929e', washer=False)

    # --- Beet vacuum: barrel along +Z.
    m = Model('Vacuum', 'Tools', aodist=.2)
    bd = shade(-.075, .1, .7, 1.12)
    m.box((.180, .165, .34), BEET, 'Plastic', (0, .012, -.05), bevel=.048, seg=4, colorfn=bd)
    m.box((.186, .050, .31), CREAM, 'Plastic', (0, -.070, -.05), bevel=.020, seg=3, colorfn=shade(-.095, -.045, .78, 1.05))
    m.box((.187, .012, .315), BRASS, 'Metal', (0, -.040, -.05), bevel=.004)
    for z in (-.165, .065): m.box((.1825, .1675, .0028), '6a1238', 'Rubber', (0, .012, z), bevel=.0012)
    for s in (-1, 1):
        m.cyl(.084, .034, CREAM, 'Plastic', (s * .092, .008, -.06), (0, 0, 90), bevel=.009)
        m.torus(.066, .009, BRASS, 'Metal', (s * .110, .008, -.06), (0, 0, 90), seg=40, rs=10)
        m.cyl(.060, .004, DARK, 'Rubber', (s * .1085, .008, -.06), (0, 0, 90))
        for k in range(7):
            a = k / 7 * math.tau
            m.box((.005, .046, .018), '7fd0c8', 'Metal', (s * .112, .008 + math.cos(a) * .030, -.06 + math.sin(a) * .030), (math.degrees(a), 0, s * 18), bevel=.002)
        m.ball(.013, BRASS, 'Metal', (s * .112, .008, -.06))
        for k in range(4):
            a = k / 4 * math.tau + .4
            screw(m, (s * .1095, .008 + math.cos(a) * .076, -.06 + math.sin(a) * .076), (s, 0, 0), .0042, BRASS)
        for z in (-.18, .08): m.ball(.0065, BRASS, 'Metal', (s * .088, .060, z))
        for z in (-.2, .1): screw(m, (s * .093, -.072, z), (s, 0, 0), .0045)
        for k in range(3): m.box((.003, .006, .05), '6a1238', 'Rubber', (s * .0905, .065 - k * .013, .095), bevel=.0012)
    # top deck, what the player looks down on: a pressure dial, a switch and a sticker
    gauge(m, Fr((-.05, .0945, .06), pitch=-90), .021)
    m.box((.034, .006, .05), DARK, 'Rubber', (.05, .095, .07), bevel=.002)
    m.box((.012, .02, .012), 'e0303a', 'Plastic', matrix=Fr((.05, .104, .08), pitch=25), bevel=.003)
    sticker(m, faceM((.046, .0947, -.08), (0, 1, 0), (0, 0, 1)), .05, .075, CREAM, None, border=BEET, d=.001)
    label(m, 'VAC', .019, BEET, faceM((.046, .0964, -.074), (0, 1, 0), (0, 0, 1)), .0012)
    m.box((.034, .002, .012), 'f2c230', 'Paint', (.046, .0966, -.1), bevel=0)
    m.lathe([(.070, 0), (.074, .010), (.070, .020), (.056, .045), (.052, .09)], STEELD, 'Metal', (0, .018, .108), (90, 0, 0))
    clamp(m, Fr((0, .018, .19), pitch=90), .051, STEEL, .01)
    m.tube([(0, .018 - .004 * math.sin(i / 23 * math.pi), .195 + i * .0105) for i in range(24)], [.049 if i % 2 else .042 for i in range(24)], '34363f', 'Rubber', 20,
           colorfn=shade(-.04, .06, .8, 1.15, inner=lambda c, b: mixc(b, hexc('6a5a40'), .35) if c.y < -.02 else b))
    clamp(m, Fr((0, .018, .44), pitch=90), .047, STEEL, .01)
    m.lathe([(.045, 0), (.052, .006), (.054, .028), (.066, .052), (.084, .086), (.088, .096), (.085, .102), (.076, .098), (.054, .05), (.046, .0)], 'ee8430', 'Plastic', (0, .018, .435), (90, 0, 0), colorfn=shade(.0, .1, .82, 1.08))
    m.torus(.0862, .0062, CREAM, 'Plastic', (0, .018, .5335), (90, 0, 0), seg=40, rs=8)
    m.tube([(0, .075, .105), (0, .128, .096), (0, .152, .055), (0, .156, -.03), (0, .150, -.12), (0, .118, -.165), (0, .078, -.175)], [.015, .016, .0175, .018, .0175, .016, .015], DARK, 'Rubber', 16, curve=4)
    for z in (.05, .02, -.01, -.04, -.07, -.10): m.torus(.0185, .003, '4b4e5a', 'Rubber', (0, .1555, z), (90, 0, 0), seg=20, rs=6)
    for z in (.105, -.175): m.lathe([(.02, 0), (.024, .004), (.024, .018), (.018, .022)], '8a929e', 'Metal', (0, .082, z), seg=16, exact=True)
    m.box((.034, .014, .046), 'e0303a', 'Emit', (0, .100, -.208), (18, 0, 0), bevel=.005)
    m.lathe([(.066, 0), (.070, .008), (.066, .016), (.062, .050), (.048, .088), (.024, .108), (0, .113)], 'a8ded6', 'Glass', (0, .008, -.205), (-90, 0, 0)); m.torus(.067, .008, BRASS, 'Metal', (0, .008, -.214), (90, 0, 0), seg=36, rs=10)
    for k in range(4): a = k / 4 * math.tau + .78; m.box((.012, .008, .016), BRASS, 'Metal', (math.cos(a) * .072, .008 + math.sin(a) * .072, -.214), (0, 0, math.degrees(a)), bevel=.002)
    for x, y, z in ((.02, -.01, -.25), (-.022, .018, -.245), (.0, .03, -.262)): beets.bulb(m, 12, pos=(x, y, z), scale=(.15,) * 3, rot=(40, x * 4000, 0), mat='Paint', exact=True)

    # --- Beet launcher: revolver drum, barrel +Z.
    m = Model('Launcher', 'Tools', aodist=.2)
    m.lathe([(.056, 0), (.058, .01), (.052, .02), (.048, .30), (.052, .315), (.058, .33)], STEELD, 'Metal', (0, 0, .13), (90, 0, 0), colorfn=forged(0, .33, '4b515b', '7d8692'))
    for z in (.20, .29, .38): m.torus(.052, .0055, '6a717d', 'Metal', (0, 0, z), (90, 0, 0), seg=32, rs=8)
    for k in range(4):
        a = k / 4 * math.tau + .785
        for z in (.18, .27, .36): m.box((.006, .006, .07), '3e434b', 'Metal', (math.cos(a) * .049, math.sin(a) * .049, z + .045), (0, 0, math.degrees(a)), bevel=.002)
    m.tube([(0, 0, .43), (0, 0, .455)], .0495, 'f2c230', 'Paint', 24, colorfn=lambda c, b: hazard(c, b, 120))
    m.lathe([(.056, 0), (.064, .006), (.066, .045), (.072, .06), (.080, .118), (.077, .126), (.064, .124), (.050, .10), (.046, .0)], 'ee8430', 'Plastic', (0, 0, .455), (90, 0, 0), colorfn=shade(.0, .12, .82, 1.08)); m.cyl(.048, .004, '101114', 'Rubber', (0, 0, .52), (90, 0, 0))
    m.torus(.0785, .0055, CREAM, 'Plastic', (0, 0, .578), (90, 0, 0), seg=40, rs=8)
    d = m.part('Drum', (0, -.015, 0))
    d.lathe([(0, 0), (.104, 0), (.114, .008), (.118, .02), (.118, .18), (.114, .192), (.104, .2), (0, .2)], '74b53c', 'Plastic', (0, -.015, -.1), (90, 0, 0), colorfn=lambda c, b: mul(b, .8 + .28 * max(0, min(1, (c.z + .12) / .24))))
    for i, (x, y) in enumerate(ring(6, .072)):
        d.cyl(.034, .203, '16171c', 'Rubber', (x, -.015 + y, 0), (90, 0, 0)); d.torus(.034, .0038, BRASS, 'Metal', (x, -.015 + y, .1005), (90, 0, 0), seg=24, rs=6); d.ball(.028, 'b02a62', 'Glaze', (x, -.015 + y, .092))
        d.box((.012, .006, .004), '2a5a18', 'Paint', (x * 1.5, -.015 + y * 1.5, .1005), (0, 0, math.degrees(math.atan2(y, x)) + 90), bevel=0)
    for x, y in ring(6, .119, math.pi / 6): d.box((.018, .018, .14), '4d8a26', 'Plastic', (x * .985, -.015 + y * .985, 0), (0, 0, math.degrees(math.atan2(y, x))), bevel=.006)
    m.lathe([(0, 0), (.112, 0), (.123, .006), (.125, .034), (.116, .044), (0, .046)], STEELD, 'Metal', (0, -.015, -.152), (90, 0, 0)); m.lathe([(.118, 0), (.127, .005), (.127, .020), (.118, .026), (.05, .026), (.05, 0)], BRASS, 'Metal', (0, -.015, .104), (90, 0, 0))
    for x, y in ring(8, .098, .2): hexbolt(m, (x, -.015 + y, .1300), (0, 0, 1), .0055, '8a929e', washer=False)
    for x, y in ring(8, .108, .2): screw(m, (x, -.015 + y, -.153), (0, 0, -1), .005)
    m.tube([(0, -.012, -.15), (0, -.020, -.22), (0, -.036, -.32), (0, -.058, -.42), (0, -.066, -.465)], [.046, .040, .046, .062, .060], WOOD, 'Wood', 20, curve=4, flat=1.25, colorfn=woodfn(axis=2, f=2), uvs=5); m.tube([(0, -.066, -.462), (0, -.069, -.480)], [.063, .058], DARK, 'Rubber', 20, flat=1.25)
    for z in (-.30, -.36): m.box((.004, .003, .045), '5a3418', 'Wood', (.0465 if z < -.33 else -.0445, -.032 - (z + .3) * .2, z), bevel=0)
    m.tube([(0, -.105, -.095), (0, -.160, -.118), (0, -.225, -.150)], [.025, .023, .027], WOODD, 'Wood', 16, curve=4, flat=1.3, colorfn=woodfn(axis=1, dark='4a2a14')); m.torus(.034, .0055, STEEL, 'Metal', (0, -.135, -.055), (0, 0, 90), seg=24, rs=8)
    m.box((.006, .03, .012), 'e0303a', 'Plastic', matrix=Fr((0, -.112, -.06), pitch=-20), bevel=.002)
    m.tube([(0, .10, -.12), (0, .150, -.10), (0, .166, -.05), (0, .166, .12), (0, .150, .20), (0, .06, .25)], [.013, .014, .016, .016, .014, .012], WOOD, 'Wood', 14, curve=4, colorfn=woodfn(axis=2, f=2, hold=(-.03,)))
    m.lathe([(.016, 0), (.020, .004), (.020, .055), (.016, .06), (0, .06)], DARK, 'Metal', (0, .200, -.02), (90, 0, 0)); m.ball(.013, '7fe0ff', 'Emit', (0, .200, .036), scale=(1, 1, .4)); m.beam((0, .17, .01), (0, .19, .01), .009, BRASS, 'Metal')
    m.torus(.0205, .0025, BRASS, 'Metal', (0, .2, .03), (90, 0, 0), seg=16, rs=4, exact=True)
    m.box((.004, .014, .004), 'e0303a', 'Emit', (0, .2, -.022), bevel=0)

    m = Model('Grenade', 'Tools', aodist=.1)
    beets.bulb(m, 24, [(0, .09), (.05, .098), (.1, .078), (.136, .03), (.142, -.02), (.125, -.075), (.08, -.12), (0, -.14)], scale=(.7,) * 3, mat='Glaze')
    m.torus(.0985, .012, BRASS, 'Metal', (0, 0, 0), seg=36, rs=10)
    for x, z in ring(8, .1095, .2): rivet(m, (x, 0, z), (x, 0, z), .0042, 'f0c050')
    m.lathe([(.032, 0), (.034, .006), (.03, .03), (.026, .036), (0, .036)], STEELD, 'Metal', (0, .062, 0), seg=16, exact=True)
    for x, z in ring(4, .033, .3): hexbolt(m, (x, .072, z), (x, 0, z), .0035, '8a929e', washer=False)
    m.torus(.022, .0028, STEEL, 'Metal', (.034, .085, 0), (90, 0, 0), seg=18, rs=5, exact=True)
    m.tube([(0, .095, 0), (.012, .104, 0), (.04, .1, 0)], .0024, STEEL, 'Metal', 6, curve=2, exact=True)
    m.tube([(0, .096, 0), (-.006, .114, .004), (.004, .128, -.002), (-.004, .14, .002), (.002, .15, 0)], [.0035, .0033, .003, .0028, .0026], 'e8d0a0', 'Cloth', 6, curve=3, exact=True, colorfn=rope)
    m.ball(.009, 'ffcf3a', 'Emit', (.002, .154, 0)); m.ball(.005, 'fff8d0', 'Emit', (.002, .158, .004))
    for k in range(5): a = k / 5 * math.tau; m.tube([(.002, .154, 0), (.002 + math.cos(a) * .014, .158 + (k % 2) * .006, math.sin(a) * .014)], [.0018, .0004], 'ffb030', 'Emit', 4, exact=True)
    sticker(m, faceM((0, .046, .083), (0, .45, 1)), .05, .028, 'f4efe2', 'BOOM', 'b8202a', ts=.013, d=.001, border='f2c230', R=.09)

    # One smooth wing-shaped blade, thick in the middle and fine at the tips; hand-painted, the paint worn back to wood.
    m = Model('Boomerang', 'Tools', aodist=.1, angle=80)
    L = [(x, y, 0) for x, y in ((-.315, -.115), (-.27, -.065), (-.16, .035), (-.06, .112), (0, .13), (.06, .112), (.16, .035), (.27, -.065), (.315, -.115))]
    P, Rr = dense(L, [.020, .042, .050, .056, .060, .056, .050, .042, .020], .009)
    cum = [0.0]
    for p0, p1 in zip(P, P[1:]): cum.append(cum[-1] + (p1 - p0).length)
    def paint(c, b):
        i = min(range(len(P)), key=lambda j: (P[j] - c).length)
        d = abs(cum[i] / cum[-1] - .5) * 2
        if d > .76: r = hexc(BEET)
        elif d > .69: r = hexc(CREAM)
        elif abs(d - .55) < .025 or abs(d - .62) < .018: r = hexc('f0b040')
        elif d < .08: r = mixc(hexc('f0b040'), b, .5) if abs(c.y - .13) < .02 else b
        else: r = mixc(b, hexc('a86a34'), .35 + .35 * math.sin(c.x * 70 + c.y * 50 + noise.noise(Vector((c.x * 20, c.y * 20, 0))) * 4))
        if d > .96: r = mixc(r, hexc('d8a878'), .7)   # tips knocked back to bare wood
        return mul(r, .85 + .25 * max(0, min(1, c.z / .02 + .5)))
    m.tube(P, Rr, WOOD, 'Wood', 12, flat=.42, exact=True, colorfn=paint)


    m = Model('Radio', 'Tools', aodist=.1)
    G, GD = '74b53c', '4d8a26'
    m.box((.130, .205, .050), G, 'Plastic', (0, 0, 0), bevel=.020, seg=4, colorfn=shade(-.1, .1, .74, 1.1)); m.box((.104, .170, .012), CREAM, 'Plastic', (0, 0, -.0235), bevel=.005, seg=2)
    m.box((.132, .0035, .051), '3a6a1e', 'Rubber', (0, -.045, 0), bevel=.0012)
    m.lathe([(.034, 0), (.034, .008), (.030, .012), (0, .013)], 'f2b81e', 'Emit', (0, -.040, -.028), (-90, 0, 0)); m.torus(.035, .004, DARK, 'Metal', (0, -.040, -.030), (90, 0, 0), seg=32, rs=8)
    m.box((.07, .03, .004), '0e2a14', 'Glass', (0, .055, -.0298), bevel=.0015)
    for k, ch in enumerate('BEET'): m.box((.008, .014, .001), '6affa0', 'Emit', (-.022 + k * .015, .055, -.0318), bevel=0)
    for k in range(3): m.box((.062, .0045, .005), '4a4e5a', 'Rubber', (0, .024 - k * .009, -.0295), bevel=.001)
    m.prism([(-.004, -.026), (.004, -.026), (.005, .026), (-.005, .026)], .004, DARK, 'Paint', (0, -.040, -.0425)); m.prism([(-.026, -.002), (.026, -.002), (.004, .010), (-.004, .010)], .004, DARK, 'Paint', (0, -.042, -.0425)); m.prism([(-.011, -.026), (.011, -.026), (0, -.017)], .004, DARK, 'Paint', (0, -.040, -.0425))
    for x, y in ((-.05, .088), (.05, .088), (-.05, -.088), (.05, -.088)): screw(m, (x, y, -.0298), (0, 0, -1), .0038)
    sticker(m, faceM((0, -.055, .0252), (0, 0, 1)), .08, .06, CREAM, None, border='e0303a', d=.001)
    label(m, 'AIR', .016, 'e0303a', faceM((0, -.044, .0269), (0, 0, 1)), .0012); label(m, 'BEET', .013, DARK, faceM((0, -.064, .0269), (0, 0, 1)), .0012)
    m.box((.05, .06, .008), '3a3a42', 'Metal', (0, .05, .03), bevel=.003)
    m.tube([(.040, .095, 0), (.040, .125, 0)], .015, GD, 'Plastic', 16); m.tube([(.040, .12, 0), (.040, .275, 0)], [.0095, .0070], DARK, 'Rubber', 12)
    for k in range(5): m.torus(.0092 - k * .0004, .0018, '3a3d46', 'Rubber', (.04, .14 + k * .025, 0), seg=12, rs=4, exact=True)
    m.ball(.013, 'f2c230', 'Emit', (.040, .28, 0)); m.cyl(.013, .016, DARK, 'Rubber', (-.036, .107, 0), bevel=.003)
    for k in range(10): a = k / 10 * math.tau; m.box((.003, .015, .003), '3a3d46', 'Rubber', (-.036 + math.cos(a) * .0132, .107, math.sin(a) * .0132), (0, -math.degrees(a), 0), bevel=0)
    for s in (-1, 1): m.box((.006, .08, .03), GD, 'Rubber', (s * .066, .0, 0), bevel=.003)
    m.box((.01, .035, .022), 'e0303a', 'Rubber', (-.068, .045, 0), bevel=.004)
    for k in range(4): m.box((.0025, .008, .02), '2a2c34', 'Rubber', (.0705, .0 + (k - 1.5) * .018, 0), bevel=.0008)

    m = Model('Beacon', 'Tools', aodist=.12)
    m.tube([(0, -.9, 0), (0, -.60, 0), (0, -.55, 0)], [.002, .015, .017], STEEL, 'Metal', 14, curve=4, exact=True, colorfn=forged(-.9, -.55, 'eef3f8', '6a717c'))
    m.tube([(0, -.56, 0), (0, -.10, 0)], .021, DARK, 'Rubber', 18)
    for k in range(7): m.torus(.0215, .003, '4b4e5a', 'Rubber', (0, -.48 + k * .022, 0), seg=24, rs=6)
    m.lathe([(.016, 0), (.024, .006), (.024, .02), (.02, .026)], 'ee8430', 'Plastic', (0, -.575, 0), seg=16, exact=True)
    sticker(m, faceM((0, -.25, .0214), (0, 0, 1)), .03, .09, 'f2c230', None, d=.0009, R=.0214, r=.005)
    for k in range(4): m.box((.024, .006, .0008), DARK, 'Paint', matrix=faceM((0, -.28 + k * .02, .0234), (0, 0, 1)) @ Fr(roll=35), bevel=0)
    m.lathe([(.021, 0), (.031, .006), (.031, .036), (.024, .044), (.024, .14), (.034, .150)], 'ee8430', 'Plastic', (0, -.12, 0), colorfn=shade(0, .15, .8, 1.1))
    m.lathe([(.02, 0), (.060, .006), (.077, .026), (.079, .058), (.070, .070), (0, .070)], CREAM, 'Plastic', (0, .010, 0)); m.torus(.079, .006, 'ee8430', 'Plastic', (0, .052, 0), seg=40, rs=8)
    for x, z in ring(6, .0782, .3): screw(m, (x, .036, z), (x, 0, z), .004, BRASS)
    m.lathe([(.063, 0), (.068, .035), (.064, .075), (.044, .112), (.016, .128), (0, .13)], 'a8ded6', 'Glass', (0, .080, 0)); m.ball(.034, 'ffd23a', 'Emit', (0, .125, 0)); m.lathe([(.02, 0), (.010, .02), (.010, .05)], BRASS, 'Metal', (0, .08, 0))
    m.lathe([(.024, 0), (.036, .01), (.03, .03), (.0, .035)], 'f0f0e8', 'Glaze', (0, .15, 0), seg=16, exact=True)
    for x, z in ring(3, .075, .4): m.tube([(x, .08, z), (x * .98, .13, z * .98), (x * .62, .195, z * .62), (0, .215, 0)], .0042, BRASS, 'Metal', 8, curve=4)
    m.torus(.071, .0035, BRASS, 'Metal', (0, .14, 0), seg=32, rs=5, exact=True)
    m.lathe([(.012, 0), (.014, .006), (.008, .016), (0, .018)], BRASS, 'Metal', (0, .213, 0), seg=10, exact=True)
    m.torus(.014, .0025, BRASS, 'Metal', (0, .238, 0), (90, 0, 0), seg=12, rs=4, exact=True)


def bot(name, c1, c2, trim, folder='Robots', wheels=True, prop=True, arms=None, lite=False):
    """One chassis, many jobs. Faces +Z. Screen is its own part so the face can change.
    Seen by the dozen at field distance, so the budget goes on silhouette and colour: sun-lit cap, darker
    skirt with field mud, a hazard bumper and a few big readable details rather than many small ones."""
    from chars import Fr, sph
    m = Model(name, folder, aodist=.4)
    kind = arms or name
    dark = '%02x%02x%02x' % tuple(int(v * 255 * .72) for v in hexc(c1))
    MUD = '6e5236'
    mud = lambda lo, hi, k=.6: (lambda c, b: mixc(b, hexc(MUD), k * max(0., min(1., (hi - c.y) / (hi - lo)))))
    # body: slightly flared at the bottom so it sits planted, darker and muddier towards the ground
    m.box((.565, .42, .47), c1, 'Plastic', (0, .50, 0), bevel=.085, seg=4, taper=(.97, .97), colorfn=shade(-.21, .21, .66, 1.1, inner=mud(-.21, -.12, .45)))
    m.box((.578, .1, .482), dark, 'Plastic', (0, .345, 0), bevel=.03, seg=2, colorfn=mud(-.05, .03, .55))      # darker skirt band reads at distance
    m.box((.612, .185, .515), CREAM, 'Plastic', (0, .775, 0), bevel=.070, seg=4, colorfn=shade(-.09, .09, .8, 1.08))
    # a little chimney on the back corner puffs character into the silhouette
    m.tube([(-.19, .84, -.16), (-.19, .94, -.17)], [.03, .026], STEELD, 'Metal', 10, exact=True, colorfn=lambda c, b: mixc(b, hexc('2a2220'), max(0, (c.y - .9) / .1)))
    m.lathe([(.026, 0), (.036, .006), (.038, .03), (.03, .036), (.022, .03)], '30333c', 'Metal', (-.19, .94, -.17), seg=10, exact=True)
    m.box((.618, .020, .520), trim, 'Plastic', (0, .690, 0), bevel=.009, seg=1)
    for s in (-1, 1):
        m.box((.004, .3, .006), dark, 'Rubber', (s * .2835, .5, .06), bevel=.0015)      # panel seam down each side
        m.box((.004, .006, .3), dark, 'Rubber', (s * .2835, .36, -.05), bevel=.0015)
    m.box((.480, .318, .030), '30333c', 'Rubber', (0, .60, .236), bevel=.014, seg=2)
    m.box((.5, .02, .075), trim, 'Plastic', (0, .712, .278), (14, 0, 0), bevel=.008, seg=1, colorfn=shade(-.037, .037, .8, 1.1, axis=2))   # a cap brim over the face
    for sx in (-1, 1):
        for sz in (-1, 1): m.cyl(.03, .3, '30333c', 'Rubber', (sx * .262, .44, sz * .208), seg=8, bevel=.008, colorfn=mud(-.15, -.06, .5))   # rubber corner guards
    for a, b in (((-.222, .455), (.222, .455)), ((-.222, .745), (.222, .745)), ((-.222, .455), (-.222, .745)), ((.222, .455), (.222, .745))): m.beam((*a, .2515), (*b, .2515), .0085, '565b67', 'Metal', seg=6)
    for x, y in ((-.222, .455), (.222, .455), (-.222, .745), (.222, .745)): sph(m, .013, '8a929e', 'Metal', pos=(x, y, .252), seg=8, rings=4)
    # bumper with hazard chevrons and two headlamps
    m.box((.52, .062, .085), c2, 'Plastic', (0, .375, .215), bevel=.026, seg=3, colorfn=shade(-.031, .031, .75, 1.08))
    for k in range(7): m.box((.026, .05, .003), '2b2d35' if k % 2 else 'f2c230', 'Paint', matrix=Fr((-.12 + k * .04, .375, .2595), roll=35), bevel=0)
    m.box((.3, .046, .0025), 'f2c230', 'Paint', (0, .375, .25775), bevel=0)
    for s in (-1, 1):
        m.lathe([(0, .012), (.026, .010), (.03, .0), (.03, -.008)], 'fff0b0', 'Emit', matrix=Fr((s * .205, .376, .252), pitch=90), seg=14, exact=True)
        m.torus(.031, .0055, STEEL, 'Metal', (s * .205, .376, .256), (90, 0, 0), seg=18, rs=5, exact=True)
    # top: hatch, beacon, aerial
    m.box((.23, .014, .18), c2, 'Plastic', (0, .868, 0), bevel=.006, seg=1); m.lathe([(.050, 0), (.054, .006), (.050, .020), (.030, .032), (0, .035)], 'e0403a', 'Emit', (0, .872, 0), seg=16, exact=True)
    for x, z in ((-.1, -.075), (.1, -.075), (-.1, .075), (.1, .075)): sph(m, .007, '8a929e', 'Metal', pos=(x, .876, z), seg=6, rings=3)
    for k in range(3): m.box((.012, .006, .1), '9a9080', 'Rubber', (-.21 + k * .022, .868, .1), bevel=.002)
    m.tube([(.21, .85, -.13), (.212, .88, -.131)], .013, STEELD, 'Metal', 10, exact=True); m.tube([(.212, .87, -.131), (.215, .97, -.135), (.205, 1.07, -.15)], [.0055, .0045, .0038], STEELD, 'Metal', 6, curve=3, exact=True); sph(m, .0165, 'e0403a', 'Emit', pos=(.205, 1.08, -.15), seg=10)
    # back: vents, a battery hatch with a carry handle, and the model plate
    for k in range(4): m.box((.22, .014, .010), dark, 'Rubber', (0, .56 - k * .030, -.2335), bevel=.003)
    m.box((.26, .12, .012), dark, 'Plastic', (0, .4, -.236), bevel=.004)
    m.tube([(-.07, .43, -.242), (-.07, .45, -.262), (.07, .45, -.262), (.07, .43, -.242)], .008, '30333c', 'Rubber', 8, exact=True, curve=2)
    m.box((.06, .03, .004), 'f2c230', 'Paint', (.09, .38, -.2425), bevel=.001)
    for s in (-1, 1):
        m.lathe([(0, 0), (.084, 0), (.092, .008), (.092, .030), (.078, .042), (.060, .046), (0, .046)], CREAM, 'Plastic', (s * .270, .58, 0), (0, 0, -90 * s), seg=20, exact=True)
        m.cyl(.048, .05, STEELD, 'Metal', (s * .315, .58, 0), (0, 0, 90), seg=14, bevel=.007)
        for y, z in ((.40, .15), (.40, -.15), (.60, -.15), (.60, .15)): sph(m, .0105, BRASS, 'Metal', pos=(s * (.281 if y < .5 else .2775), y, z), scale=(.6, 1, 1), seg=8, rings=4)
        # a beet badge on each flank
        m.cyl(.04, .006, CREAM, 'Plastic', matrix=Fr((s * .2815, .45, -.02), roll=90), seg=16)
        m.lathe([(0, .02), (.012, .018), (.019, .006), (.017, -.008), (.008, -.022), (0, -.028)], 'a3205a', 'Paint', matrix=Fr((s * .2855, .448, -.02), roll=-90 * s, scale=(1, 1, .3)), seg=10, exact=True)
        m.box((.006, .016, .012), '3e8a30', 'Paint', matrix=Fr((s * .287, .476, -.02), roll=0), bevel=0)
    s = m.part('Screen', (0, .60, .252))
    s.poly([(-.2, .475, .2525), (.2, .475, .2525), (.2, .725, .2525), (-.2, .725, .2525)], [(0, 1, 2, 3)], '10251a', 'Screen', uvl=[(1, 0), (0, 0), (0, 1), (1, 1)], recalc=False, vary=0)
    if wheels:
        for i, (sx, z) in enumerate(((-1, .145), (1, .145), (-1, -.145), (1, -.145))):
            w = m.part(f'Wheel{i}', (sx * .24, .14, z))
            tyre = lambda c, b: mixc(b, hexc(MUD), .3 + .25 * max(0, noise.noise(Vector(c) * 30)))
            w.lathe([(.085, -.052), (.112, -.052), (.127, -.044), (.132, -.028), (.132, .028), (.127, .044), (.112, .052), (.085, .052)], '2c2e36', 'Rubber', (sx * .245, .14, z), (0, 0, 90), seg=20, exact=True, colorfn=tyre)
            for k in range(12):
                a = k / 12 * math.tau
                w.box((.102, .016, .030), '2c2e36', 'Rubber', matrix=Fr((sx * .245, .14 + math.cos(a) * .134, z + math.sin(a) * .134), pitch=-math.degrees(a)) @ Fr(yaw=18 * (1 if k % 2 else -1)), bevel=.005, seg=1, colorfn=tyre)
            w.lathe([(0, 0), (.030, 0), (.034, -.008), (.074, -.012), (.084, -.004), (.088, .010), (.088, .10)], c2, 'Plastic', (sx * (.245 + .058), .14, z), (0, 0, 90 * sx), seg=18, exact=True)
            sph(w, .022, BRASS, 'Metal', pos=(sx * .300, .14, z), scale=(.6, 1, 1), seg=12)
            for k in range(5): a = k / 5 * math.tau; w.cyl(.0075, .008, STEEL, 'Metal', (sx * .3152, .14 + math.cos(a) * .052, z + math.sin(a) * .052), (0, 0, 90), seg=6, bevel=.0015)
        m.box((.35, .085, .40), STEELD, 'Metal', (0, .262, 0), bevel=.022, seg=2, colorfn=mud(-.04, .04, .5))
        for z in (.145, -.145): m.beam((-.24, .14, z), (.24, .14, z), .022, STEELD, 'Metal', seg=10); m.box((.10, .13, .05), STEELD, 'Metal', (0, .20, z), bevel=.012, colorfn=mud(-.06, .06, .5))
    for sx, nm in ((-1, 'ArmL'), (1, 'ArmR')):
        a = m.part(nm, (sx * .34, .58, 0))
        a.tube([(sx * .345, .58, 0), (sx * .395, .52, .02), (sx * .42, .46, .05)], [.034, .028, .028], STEEL, 'Metal', 12, curve=3, exact=True); a.tube([(sx * .42, .46, .05), (sx * .41, .41, .12), (sx * .39, .36, .20)], [.028, .025, .028], STEEL, 'Metal', 12, curve=3, exact=True)
        a.tube([(sx * .395, .52, .0), (sx * .43, .47, .03)], .007, '30333c', 'Rubber', 6, exact=True)
        sph(a, .045, CREAM, 'Plastic', pos=(sx * .42, .46, .05), seg=16); a.torus(.045, .006, trim, 'Plastic', (sx * .42, .46, .05), (0, 0, 90), seg=20, rs=6, exact=True); sph(a, .041, CREAM, 'Plastic', pos=(sx * .39, .36, .20), seg=16)
        if kind == 'RobotPlucker':
            for k in range(3):
                t = k / 3 * math.tau + .5; dx, dy = math.cos(t), math.sin(t)
                a.tube([(sx * .39 + dx * .018, .355 + dy * .018, .225), (sx * .39 + dx * .058, .345 + dy * .058, .285), (sx * .39 + dx * .046, .335 + dy * .046, .345), (sx * .39 + dx * .010, .33 + dy * .010, .385)], [.0165, .0170, .0140, .0060], c2, 'Plastic', 10, curve=3, exact=True)
                sph(a, .012, '30333c', 'Rubber', pos=(sx * .39 + dx * .058, .345 + dy * .058, .285), seg=8, rings=4)
        elif kind == 'RobotCollector':
            a.tube([(sx * .39 - .058, .335, .225), (sx * .39 - .052, .315, .30), (sx * .39 - .02, .306, .375), (sx * .39 + .02, .306, .375), (sx * .39 + .052, .315, .30), (sx * .39 + .058, .335, .225)], .013, c2, 'Plastic', 10, curve=3, exact=True)
            a.box((.102, .012, .14), c2, 'Plastic', (sx * .39, .312, .30), (9, 0, 0), bevel=.005, seg=1); a.box((.118, .060, .022), c2, 'Plastic', (sx * .39, .350, .226), bevel=.009, seg=2)
            for k in range(3): a.box((.09, .004, .006), '30333c', 'Rubber', (sx * .39, .3195, .26 + k * .035), (9, 0, 0), bevel=0)
        else:
            a.box((.062, .030, .27), c2, 'Plastic', (sx * .36, .338, .34), bevel=.013, seg=2); a.box((.070, .012, .10), '30333c', 'Rubber', (sx * .36, .356, .40), bevel=.005)
    if prop:
        p = m.part('Propeller', (0, .9, 0))
        p.tube([(0, .88, 0), (0, 1.0, 0)], [.024, .016], STEELD, 'Metal', 12, exact=True); p.lathe([(.034, 0), (.038, .010), (.032, .034), (.014, .052), (0, .055)], BRASS, 'Metal', (0, .995, 0), seg=14, exact=True)
        for k in (-1, 1):
            p.tube([(k * .02, 1.018, 0), (k * .10, 1.020, 0), (k * .26, 1.022, 0), (k * .385, 1.022, 0), (k * .41, 1.022, 0)], [.018, .036, .050, .044, .012], 'ee8430', 'Plastic', 12, flat=.16, curve=3, exact=True, colorfn=lambda c, b: hexc(CREAM) if abs(c.x) > .33 else b)
    return m


def robots():
    """One chassis, three jobs. Faces +Z. Screen is its own part so the face can change."""
    from chars import Fr, sph
    m = bot('RobotPlucker', 'e06a2c', '8a3018', 'ffd27a')
    # the plucker carries a wire basket of its pickings on its back
    m.box((.3, .012, .16), STEELD, 'Metal', (0, .3, -.33), bevel=.004)
    for x in (-.15, .15):
        for z in (-.25, -.41): m.beam((x, .3, z), (x, .44, z), .006, STEEL, 'Metal', seg=6)
    for y in (.37, .44):
        m.tube([(-.15, y, -.25), (-.15, y, -.41), (.15, y, -.41), (.15, y, -.25)], .005, STEEL, 'Metal', 6, exact=True)
    for k in range(5): beets.bulb(m, 8, pos=(-.09 + k * .045, .38 + (k % 2) * .02, -.33 + ((k * 3) % 5 - 2) * .02), scale=(.3,) * 3, rot=(20 * k, 50 * k, 15), mat='Paint', exact=True)
    m = bot('RobotCollector', '2f7db4', 'e8b040', 'e8b040')
    m.box((.47, .34, .06), '2f7db4', 'Plastic', (0, .46, -.43), bevel=.024, seg=2, colorfn=shade(-.17, .17, .7, 1.08)); m.box((.47, .045, .24), STEELD, 'Metal', (0, .30, -.34), bevel=.012)
    for s in (-1, 1): m.box((.045, .30, .22), '2f7db4', 'Plastic', (s * .214, .45, -.33), bevel=.018, seg=2, colorfn=shade(-.15, .15, .7, 1.08))
    m.box((.49, .030, .075), 'e8b040', 'Plastic', (0, .635, -.43), bevel=.012, seg=1)
    for k in range(4): beets.bulb(m, 8, pos=(-.12 + k * .08, .37, -.33 + (k % 2) * .05), scale=(.28,) * 3, rot=(20 * k, 40 * k, 0), mat='Paint', exact=True)
    m = bot('RobotHauler', '78a83e', 'f3e6c9', 'f3e6c9')
    for i in range(4): m.plank((.52, .030, .082), WOOD, (0, .30, -.270 - i * .088), bevel=.008, colorfn=woodfn(axis=0, f=3))
    for s in (-1, 1): m.beam((s * .2, .272, -.23), (s * .2, .272, -.58), .015, STEELD, 'Metal')
    for i in range(4):
        for s in (-1, 1): sph(m, .006, '8a929e', 'Metal', pos=(s * .2, .316, -.270 - i * .088), seg=6, rings=3)
    m.tube([(-.2, .30, -.24), (-.2, .92, -.262), (-.17, 1.0, -.265), (.17, 1.0, -.265), (.2, .92, -.262), (.2, .30, -.24)], .0165, STEEL, 'Metal', 10, curve=3, exact=True); m.tube([(-.15, 1.0, -.265), (.15, 1.0, -.265)], .0235, 'ee8430', 'Rubber', 12, exact=True)
    for y in (.5, .72): m.beam((-.2, y, -.25), (.2, y, -.25), .011, STEEL, 'Metal')
    m.box((.24, .2, .2), 'c89a5a', 'Wood', (0, .42, -.42), (0, 8, 0), bevel=.01, colorfn=woodfn(axis=0, f=3))
    m.box((.245, .02, .205), 'a87a40', 'Wood', (0, .48, -.42), (0, 8, 0), bevel=.004)

    m = Model('Drone', 'Robots', aodist=.15)
    m.box((.25, .125, .25), BEET, 'Plastic', (0, 0, 0), bevel=.055, seg=4, colorfn=shade(-.06, .06, .72, 1.12)); m.box((.256, .014, .256), BRASS, 'Metal', (0, -.018, 0), bevel=.006)
    m.lathe([(0, .0), (.046, .0), (.05, .01), (.046, .03), (0, .03)], DARK, 'Metal', matrix=Fr((0, -.004, .1), pitch=90), seg=16, exact=True)
    sph(m, .038, '7fe0ff', 'Emit', Fr((0, -.004, .128), scale=(1, 1, .5)), 16); sph(m, .012, 'ffffff', 'Emit', Fr((.012, .008, .14), scale=(1, 1, .4)), 8, 4)
    sticker(m, faceM((0, .0626, -.02), (0, 1, 0), (0, 0, 1)), .1, .06, CREAM, 'AIR', BEET, ts=.024, border=BEET, d=.0012)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.tube([(sx * .08, .03, sz * .08), (sx * .15, .060, sz * .15), (sx * .22, .060, sz * .22)], [.017, .013, .013], STEELD, 'Metal', 10, curve=3, exact=True)
            m.torus(.115, .007, CREAM, 'Plastic', (sx * .22, .098, sz * .22), seg=28, rs=6, exact=True)
            m.lathe([(.020, 0), (.022, .035), (.012, .052), (0, .054)], DARK, 'Metal', (sx * .22, .050, sz * .22), seg=12, exact=True)
            for k in range(3): a = k / 3 * math.tau + .3; m.beam((sx * .22, .07, sz * .22), (sx * .22 + math.cos(a) * .113, .096, sz * .22 + math.sin(a) * .113), .004, CREAM, 'Plastic', seg=6)
            sph(m, .01, ('3ae06a', 'e0403a')[sx < 0], 'Emit', pos=(sx * .22, .03, sz * .22), seg=8, rings=4)
            r = m.part(f'Rotor{(sx + 1) + (sz + 1) // 2}', (sx * .22, .1, sz * .22))
            r.cyl(.11, .003, 'd6e4ec', 'Glass', (sx * .22, .105, sz * .22), seg=24)
            for k in (-1, 1): r.tube([(sx * .22 + k * .01, .102, sz * .22), (sx * .22 + k * .06, .103, sz * .22), (sx * .22 + k * .105, .103, sz * .22)], [.008, .014, .006], 'ee8430', 'Plastic', 8, flat=.2, exact=True, curve=2)
    m.lathe([(.05, 0), (.050, -.04), (.058, -.07), (.082, -.11), (.078, -.11), (.05, -.06)], DARK, 'Rubber', (0, -.055, 0), seg=20, exact=True)
    m.torus(.08, .006, 'f2c230', 'Plastic', (0, -.163, 0), seg=24, rs=5, exact=True)

    m = Model('Plane', 'Robots', aodist=1)
    m.lathe([(0, 2.62), (.20, 2.58), (.40, 2.40), (.54, 1.95), (.61, 1.2), (.61, .4), (.55, -.5), (.42, -1.5), (.26, -2.4), (.12, -2.95), (0, -3.05)], BEET, 'Glaze', (0, 0, 0), (90, 0, 0), seg=28, exact=True, curve=2)
    m.lathe([(.545, 1.93), (.575, 1.95), (.585, 2.05), (.50, 2.20), (.46, 2.22)], CREAM, 'Plastic', (0, 0, 0), (90, 0, 0), seg=28, exact=True)
    m.lathe([(.612, -.15), (.62, -.1), (.62, .1), (.612, .15)], CREAM, 'Plastic', (0, 0, 0), (90, 0, 0), seg=28, exact=True)
    for k in range(16): a = k / 16 * math.tau; sph(m, .018, BRASS, 'Metal', pos=(math.cos(a) * .588, math.sin(a) * .588, 1.6), seg=6, rings=3)
    def wing(w, c, y, z, b):
        m.tube([(-w, y, z), (-w + .10, y, z), (-w * .6, y, z), (w * .6, y, z), (w - .10, y, z), (w, y, z)], [c * .28, c * .44, c * .5, c * .5, c * .44, c * .28], b, 'Plastic', 20, flat=.11, curve=3, exact=True,
               colorfn=lambda q, k: hexc(BEET) if abs(q.x) > w * .78 else hexc('e8c040') if abs(abs(q.x) - w * .74) < .05 else k)
    wing(3.9, 1.25, .66, .7, CREAM); wing(3.6, 1.15, -.42, .6, CREAM)
    for s in (-1, 1):
        m.cyl(.32, .012, BEET, 'Paint', matrix=Fr((s * 2.6, .73, .7)), seg=20); m.cyl(.2, .018, CREAM, 'Paint', matrix=Fr((s * 2.6, .73, .7)), seg=20)
        for x in (1.35, 2.85): m.tube([(s * x, -.40, .85), (s * x, .64, .95)], .034, WOOD, 'Wood', 10, exact=True); m.tube([(s * x, -.40, .32), (s * x, .64, .42)], .034, WOOD, 'Wood', 10, exact=True)
        for q in (1, -1): m.tube([(s * 1.35, -.4 * q, .6), (s * 2.85, .64 * q if q > 0 else .4, .65)], .009, STEEL, 'Metal', 6, exact=True)
        m.tube([(s * .3, .45, .7), (s * .42, .64, .7)], .04, WOOD, 'Wood', 10, exact=True); m.lathe([(0, -.08), (.13, -.08), (.16, -.06), (.24, -.07), (.30, -.05), (.315, 0), (.30, .05), (.24, .07), (.16, .06), (.13, .08), (0, .08)], DARK, 'Rubber', (s * .72, -1.15, 1.0), (0, 0, 90), seg=24, exact=True, colorfn=lambda q, b: hexc(CREAM) if math.hypot(q.x, q.z) < .17 else b)
        m.tube([(s * .38, -.35, 1.15), (s * .66, -1.12, 1.0)], .036, STEELD, 'Metal', 10, exact=True); m.tube([(s * .38, -.35, .75), (s * .66, -1.12, 1.0)], .030, STEELD, 'Metal', 10, exact=True)
        for k in range(3): y_ = .2 + k * .12; x_ = math.sqrt(.6 ** 2 - y_ ** 2); m.tube([(s * x_, y_, 1.2), (s * (x_ + .006), y_, .9)], .025, '6a1238', 'Rubber', 8, exact=True)
    m.tube([(-1.3, .1, -2.6), (-1.1, .1, -2.6), (1.1, .1, -2.6), (1.3, .1, -2.6)], [.18, .34, .36, .2], CREAM, 'Plastic', 18, flat=.12, curve=3, exact=True); m.prism([(-.42, 0), (.45, 0), (.36, .60), (.22, .92), (0, 1.02), (-.2, .96), (-.32, .6)], .075, CREAM, 'Plastic', (0, .1, -2.65), (0, 90, 0), bevel=.022); beets.bulb(m, 14, pos=(.045, .55, -2.62), rot=(0, 90, 0), scale=(1.5, 1.4, .12), mat='Paint', exact=True); beets.bulb(m, 14, pos=(-.045, .55, -2.62), rot=(0, -90, 0), scale=(1.5, 1.4, .12), mat='Paint', exact=True)
    m.lathe([(.34, 0), (.36, .04), (.31, .05), (.29, .20), (.18, .34), (0, .38)], 'a8ded6', 'Glass', (0, .50, -.30), scale=(1, 1, 1.4)); sph(m, .20, 'b02a62', 'Paint', pos=(0, .66, -.36), seg=16); m.torus(.36, .035, WOODD, 'Cloth', (0, .52, -.30), seg=36, rs=8, scale=(1, 1, 1.4))
    for s in (-1, 1): sph(m, .09, '3a2a20', 'Cloth', pos=(s * .1, .78, -.38), scale=(1, .7, 1), seg=10)
    m.tube([(0, .7, -.22), (.25, .72, -.5), (.5, .66, -.9), (.62, .6, -1.15)], [.035, .03, .025, .012], 'f4efe2', 'Cloth', 8, exact=True, curve=3)
    for k in range(7): a = k / 7 * math.tau; m.lathe([(.06, 0), (.07, .02), (.07, .12), (.05, .14)], STEELD, 'Metal', (math.cos(a) * .42, math.sin(a) * .42, 2.16), (0, 0, math.degrees(a) - 90), seg=12, exact=True)
    p = m.part('Prop', (0, 0, 2.6)); p.lathe([(.15, 0), (.16, .03), (.11, .16), (0, .22)], BRASS, 'Metal', (0, 0, 2.58), (90, 0, 0), seg=16, exact=True)
    for k in (-1, 1): p.tube([(0, k * .06, 2.64), (0, k * .3, 2.64), (.0, k * .75, 2.64), (0, k * 1.05, 2.64)], [.07, .105, .115, .04], WOODD, 'Wood', 12, flat=.26, curve=4, exact=True, colorfn=lambda q, b: hexc('f2b81e') if abs(q.y) > .86 else b)


# ================================================================ the sequel's tools
COPPER, COPPERL, RUBBER, CHROME = 'd87a3a', 'f0a060', '23252c', 'd8dee6'


def helix(p, a, b, R, r, turns, c, mat='Metal', n=None, rs=4, **kw):
    """A coil from a to b (points on the axis)."""
    from chars import Fr
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((0, 1, 0)).rotation_difference(d.normalized()).to_matrix()
    n = n or int(turns * 10)
    pts = [a + q @ Vector((math.cos(t / n * turns * math.tau) * R, d.length * t / n, math.sin(t / n * turns * math.tau) * R)) for t in range(n + 1)]
    return p.tube(pts, r, c, mat, rs, exact=True, **kw)


def rope(c, b):
    return mixc(b, (0, 0, 0), .22 * (.5 + .5 * math.sin((c.x + c.y + c.z) * 260)))


def insulator(p, at, r, n=3, c='f4f0e6', M=None):
    from chars import Fr
    for k in range(n):
        p.lathe([(r * .5, 0), (r, .004), (r * 1.02, .01), (r * .55, .022)], c, 'Glaze', matrix=(M or Fr()) @ Fr((at[0], at[1] + k * .022, at[2])), seg=14, exact=True)


def hoeblade(m, M, colorfn, n=9):
    """The hoe's blade in its own frame (as the old flat prism): trapezoid from a 12 mm thick top at y=.05 down to a
    bright cutting edge along y=-.064, with a ground bevel above it and rounded, slightly drawn-out corners."""
    rows = [(.05, .006, .060), (.036, .0062, .066), (.0, .0058, .085), (-.032, .0052, .103), (-.048, .0026, .108), (-.060, .0009, .110), (-.064, .0003, .106)]
    V, F = [], []
    for y, t, hw in rows:
        for s in (1, -1):
            for j in range(n):
                u = -1 + 2 * j / (n - 1)
                V.append((u * hw * (1 - .02 * u * u), y, s * t * (1 - .25 * u ** 4)))
    N = n * 2
    for i in range(len(rows) - 1):
        a, b = i * N, (i + 1) * N
        for j in range(n - 1):
            F.append((a + j, a + j + 1, b + j + 1, b + j))                     # front
            F.append((a + n + j + 1, a + n + j, b + n + j, b + n + j + 1))     # back
        F.append((a + n, a, b, b + n)); F.append((a + n - 1, a + N - 1, b + N - 1, b + n - 1))   # ends
    e = (len(rows) - 1) * N
    for j in range(n - 1):
        F.append((j + 1, j, n + j, n + j + 1))                                   # top
        F.append((e + j, e + j + 1, e + n + j + 1, e + n + j))                   # cutting edge
    m.poly(V, F, STEEL, 'Metal', matrix=M, colorfn=colorfn, smooth=True)


def zaphoe():
    from chars import Fr, sph, bent
    m = Model('ZapHoe', 'Tools', aodist=.12)
    shaft(m, [(0, -.772, 0), (0, -.74, 0), (.002, -.2, 0), (-.002, .2, 0), (0, .42, 0)], [.019, .0206, .0188, .0186, .0176], hold=(.24, -.12), seg=12)
    m.lathe([(0, -.79), (.011, -.788), (.0185, -.782), (.0224, -.772), (.0224, -.744), (.0208, -.736)], COPPER, 'Metal', seg=16, exact=True, colorfn=shade(-.79, -.74, .7, 1.1))
    for y in (-.70, -.62): m.tube([(0, y, 0), (0, y + .05, 0)], .0222, 'f2c230', 'Cloth', 12, exact=True)
    helix(m, (0, .04, 0), (0, .34, 0), .0205, .0042, 12, COPPER, rs=5, colorfn=lambda c, b: mul(b, .85 + .3 * (.5 + .5 * math.sin(c.y * 300))))
    for y in (.035, .345): m.torus(.021, .004, BRASS, 'Metal', (0, y, 0), seg=14, rs=5, exact=True)
    # the battery: a fat yellow cell strapped to the handle, cable taped up to the coil
    B = Fr((0, -.38, -.034))
    m.lathe([(0, -.05), (.026, -.05), (.03, -.046), (.031, -.04), (.031, .036), (.03, .042), (.026, .046), (0, .046)], 'f2c230', 'Plastic', matrix=B, seg=16, exact=True, colorfn=shade(-.05, .046, .8, 1.1))
    m.tube([(0, -.4315, -.034), (0, -.4115, -.034)], .0322, DARK, 'Plastic', 16, exact=True)
    m.lathe([(.009, 0), (.009, .008), (.006, .011), (0, .011)], CHROME, 'Metal', matrix=B @ Fr((0, .046, 0)), seg=10, exact=True)
    for y in (-.355, -.405): m.torus(.0322, .003, DARK, 'Rubber', (0, y, -.032), seg=16, rs=4, exact=True, scale=(1, 1, 1.04))
    sticker(m, faceM((0, -.375, -.0655), (0, 0, -1)), .03, .036, DARK, None, d=.0008, R=.031, r=.004)
    bent(m, [(-.007, .013), (.008, .013), (.0, .001), (.009, .001), (-.008, -.016), (-.001, -.004), (-.009, -.004)], .0012, 'f2c230', 'Paint', faceM((0, -.375, -.0673), (0, 0, -1)), R=.031, Rv=1e9)
    cable(m, [(0, -.33, -.03), (0, -.25, -.024), (0, .0, -.0215), (0, .03, -.023)], .0034, 'c8302a', ties=(.25, .6, .9))
    m.lathe([(.018, 0), (.024, .004), (.024, .022), (.02, .028), (.02, .07), (.016, .08)], STEELD, 'Metal', (0, .4, 0), seg=14, exact=True, colorfn=forged(0, .08, '3f454e', '8a929e'))
    for y in (.41, .45): m.cyl(.0024, .05, '8a929e', 'Metal', (0, y, 0), (0, 0, 90), seg=6)
    m.tube([(0, .47, 0), (0, .53, .02), (0, .56, .08), (0, .55, .14)], [.014, .013, .012, .011], STEELD, 'Metal', 10, curve=3, exact=True, colorfn=forged(.47, .56, '3f454e', '7d8692'))
    # hoe blade with a honed edge and heat-tint where the sparks have played on it
    def blade(c, b):
        r = mixc(hexc('7a828e'), hexc('aab3be'), max(0, min(1, (c.y + .06) / .11)))
        h = max(0, min(1, (c.y - .02) / .03))
        r = mixc(r, mixc(hexc('c89048'), hexc('5a6ac8'), max(0, c.x * 8 + .5)), .45 * h)
        if c.y < -.05: r = hexc('f2f6fa')
        return mul(r, .94 + .1 * noise.noise(Vector((c.x * 90, c.y * 90, 0))))
    hoeblade(m, Fr((0, .5, .155), pitch=8), blade)
    # a socket where the neck meets the blade, with a ring at its mouth
    S = axisM((0, .548, .128), (0, -.16, 1))
    m.lathe([(.0118, -.012), (.0132, -.008), (.0142, .010), (.0175, .018), (.0185, .024), (0, .026)], STEELD, 'Metal', matrix=S, seg=14, exact=True, colorfn=forged(-.01, .03, '3f454e', '7d8692'))
    m.torus(.0124, .0024, BRASS, 'Metal', matrix=S @ Matrix.Translation((0, -.006, 0)), seg=14, rs=4, exact=True)
    for x in (-.035, .035): hexbolt(m, (x, .5355, .1662), (0, -.14, 1), .0052, BRASS, washer=False)   # on the blade face
    insulator(m, (0, .565, .07), .022, 3)
    m.cyl(.018, .07, '3a2a20', 'Plastic', (0, .66, .07), seg=12)
    helix(m, (0, .63, .07), (0, .69, .07), .019, .0035, 7, COPPERL, rs=4)
    m.lathe([(.022, 0), (.026, .006), (.01, .02)], BRASS, 'Metal', (0, .695, .07), seg=12, exact=True)
    t = m.part('Tip', (0, .74, .07))
    sph(t, .026, 'c8f4ff', 'Emit', pos=(0, .74, .07), seg=16)
    sph(t, .013, 'ffffff', 'Emit', pos=(0, .745, .078), seg=10)
    for k in range(3): t.torus(.031, .0028, COPPERL, 'Metal', (0, .74, .07), (90, k * 60, 0), seg=18, rs=4, exact=True)


def gustfan():
    from chars import Fr, sph, bent, stitches
    m = Model('GustFan', 'Tools', aodist=.2)
    G, GD = '74b53c', '4d8a26'
    m.box((.17, .19, .26), G, 'Plastic', (0, -.01, -.1), bevel=.05, seg=3, colorfn=shade(-.1, .085, .7, 1.12))
    m.box((.176, .07, .23), CREAM, 'Plastic', (0, -.085, -.1), bevel=.022, seg=2, colorfn=shade(-.12, -.05, .78, 1.05))
    m.box((.178, .012, .235), BRASS, 'Metal', (0, -.05, -.1), bevel=.004)
    m.box((.1725, .1925, .0028), '2e5e18', 'Rubber', (0, -.01, -.04), bevel=.0012)
    for s in (-1, 1):
        for k in range(4): m.box((.004, .012, .1), GD, 'Rubber', (s * .087, .03 - k * .022, -.12), bevel=.002)
        for z in (-.21, .01): screw(m, (s * .089, -.088, z), (s, 0, 0), .0045)
    # fuel cap, primer bulb and the pull-start, the bits a hand would touch
    m.lathe([(.022, 0), (.024, .004), (.024, .014), (.02, .018), (0, .018)], 'e0303a', 'Plastic', (-.045, .085, -.17), seg=16, exact=True)
    for k in range(10): a = k / 10 * math.tau; m.box((.003, .012, .003), 'a82420', 'Plastic', (-.045 + math.cos(a) * .0242, .093, -.17 + math.sin(a) * .0242), (0, -math.degrees(a), 0), bevel=0)
    sph(m, .011, 'f4efe2', 'Glaze', pos=(.05, .088, -.17), scale=(1, .8, 1), seg=12)
    sticker(m, faceM((.045, .0855, -.08), (0, 1, 0), (0, 0, 1)), .05, .07, CREAM, None, border='2e6e1e', d=.001)
    label(m, 'GUST', .016, '2e6e1e', faceM((.045, .0873, -.071), (0, 1, 0), (0, 0, 1)), .0012)
    m.tube([(.03, .087, -.096), (.045, .087, -.09), (.058, .087, -.1), (.046, .087, -.108), (.036, .087, -.1)], .0018, '2a5ad8', 'Paint', 4, curve=3, exact=True)
    m.prism([(0, -.03), (.022, -.01), (.02, .018), (0, .034), (-.02, .018), (-.022, -.01)], .004, '2e6e1e', 'Paint', (.088, .02, -.02), (0, 90, 0))
    m.lathe([(.135, -.03), (.142, -.025), (.142, .025), (.135, .03), (.12, .03), (.12, -.03)], DARK, 'Plastic', (0, 0, -.26), (90, 0, 0), seg=32, exact=True)
    for x, y in ring(6, .131, .26): hexbolt(m, (x, y, -.231), (0, 0, 1), .005, '8a929e', washer=False)
    for R in (.035, .07, .105): m.torus(R, .0035, CHROME, 'Metal', (0, 0, -.29), (90, 0, 0), seg=24, rs=4, exact=True)
    for k in range(8): a = k / 8 * math.tau; m.beam((0, 0, -.29), (math.cos(a) * .125, math.sin(a) * .125, -.29), .003, CHROME, 'Metal', seg=4)
    m.cyl(.02, .012, BRASS, 'Metal', (0, 0, -.295), (90, 0, 0), seg=12)
    f = m.part('Fan', (0, 0, -.25))
    f.lathe([(0, -.022), (.026, -.022), (.031, -.016), (.031, .012), (.022, .02), (0, .022)], STEELD, 'Metal', matrix=Fr((0, 0, -.25), pitch=90), seg=14, exact=True)
    for k in range(7):
        a = k / 7 * 360
        P = Fr((0, 0, -.25)) @ Fr(roll=a)
        f.tube([P @ Vector((0, .026, 0)), P @ Vector((.006, .06, .002)), P @ Vector((.012, .095, .0)), P @ Vector((.008, .112, -.001))], [.012, .017, .019, .012], 'ee8430', 'Plastic', 8, exact=True, curve=2, flat=.2,
               colorfn=lambda c, b: hexc(CREAM) if c.length > .345 else b)
    m.lathe([(.052, 0), (.056, .012), (.05, .03), (.046, .30), (.042, .36), (.05, .37), (.058, .39), (.056, .40), (.04, .40)], 'ee8430', 'Plastic', (0, -.02, .02), (90, 0, 0), seg=20, exact=True, colorfn=shade(-.06, .06, .82, 1.08, axis=2))
    m.tube([(0, -.02, .05), (0, -.02, .07)], .0468, 'f2c230', 'Paint', 20, exact=True, colorfn=lambda c, b: hazard(c, b, 140))
    for z in (.12, .24): m.torus(.0475, .005, CREAM, 'Plastic', (0, -.02, z), (90, 0, 0), seg=20, rs=4, exact=True)
    clamp(m, Fr((0, -.02, .035), pitch=90), .0535, STEEL, .009)
    m.tube([(0, .08, -.16), (0, .15, -.15), (0, .155, -.08), (0, .155, .04), (0, .15, .08), (0, .07, .09)], [.014, .016, .017, .017, .016, .014], RUBBER, 'Rubber', 12, curve=3, exact=True)
    for z in (-.1, -.07, -.04, -.01, .02): m.torus(.0175, .0028, '4b4e5a', 'Rubber', (0, .155, z), (90, 0, 0), seg=12, rs=4, exact=True)
    m.box((.02, .04, .03), 'e0403a', 'Plastic', (0, .12, .0), (-15, 0, 0), bevel=.006)
    m.tube([(.09, .0, -.18), (.12, -.01, -.19)], .0025, CREAM, 'Cloth', 4, exact=True)
    m.tube([(.12, -.035, -.19), (.12, .015, -.19)], .011, 'e0403a', 'Plastic', 10, exact=True)
    m.cyl(.016, .05, STEELD, 'Metal', (-.06, -.06, -.2), (0, 0, 90), seg=10)
    cable(m, [(-.085, .04, -.2), (-.1, .05, -.21), (-.1, .07, -.19), (-.075, .08, -.17)], .0032, 'c8302a')
    m.lathe([(.007, 0), (.009, .004), (.009, .02), (.006, .024)], DARK, 'Rubber', matrix=Fr((-.075, .082, -.17), pitch=-40), seg=8, exact=True)


def scythe():
    from chars import Fr, sph
    m = Model('Scythe', 'Tools', aodist=.12)
    shaft(m, [(0, -.8, 0), (.012, -.45, 0), (0, -.05, 0), (-.018, .35, 0), (-.01, .58, 0), (0, .66, 0)], [.016, .019, .019, .018, .018, .017], '8a5a30', hold=(.2, -.2), seg=10, ds=.06, colorfn=woodfn('4e3018', hold=(.2, -.2)))
    m.lathe([(0, -.812), (.01, -.81), (.016, -.802), (.017, -.79)], '6a4020', 'Wood', seg=10, exact=True)
    for y in (-.32, .32):
        m.tube([(0, y, 0), (0, y, .03), (0, y + .004, .07), (0, y + .006, .092)], [.0145, .013, .0125, .012], '8a5a30', 'Wood', 10, curve=2, exact=True, colorfn=woodfn('4e3018', axis=2))
        m.lathe([(.0205, -.012), (.0215, -.008), (.0215, .008), (.0205, .012)], BRASS, 'Metal', (0, y, 0), seg=12, exact=True)
        sph(m, .013, '6a4020', 'Wood', pos=(0, y + .006, .095), seg=10)
        wrap(m, .034, .082, .0128, '5a3420', w=.016, t=.0017, seg=8, M=axisM((0, y + .0005, 0), (0, .06, 1)))
    # leather wrap at the hands
    for y in (.2, -.2): wrap(m, y - .05, y + .05, .0188, '5a3420', w=.016, t=.0018, seg=8)
    m.lathe([(.02, -.02), (.024, -.015), (.024, .02), (.02, .025)], BRASS, 'Metal', (0, .64, 0), seg=12, exact=True)
    b = m.part('Blade', (0, .66, 0))
    # tang clamp: a ring round the snath with a wedge and a square nut
    b.lathe([(.021, -.018), (.025, -.014), (.025, .014), (.021, .018)], '4f555e', 'Metal', (0, .67, 0), seg=12, exact=True)
    b.box((.05, .03, .035), STEELD, 'Metal', (-.02, .67, 0), bevel=.005)
    hexbolt(b, (.024, .67, 0), (1, 0, 0), .006, '8a929e', washer=True)
    # the blade: a rolled spine on the back, a hollow-ground body with a little dish to it, then a secondary bevel down
    # to a bright honed edge, swept in a long crescent that hooks in at the toe
    P, W = dense([(-.03, .67, .0), (-.15, .675, .03), (-.3, .67, .07), (-.45, .655, .12), (-.58, .63, .18), (-.655, .611, .23)], [.068, .07, .062, .048, .028, .002], .032)
    L = len(P)
    # section across the blade, spine (s<0) to edge (s>0): (s / w, half-thickness / th, dish)
    SEC = [(-.42, .5, .3), (-.2, .48, .8), (.22, .3, 1), (.44, .1, .6), (.55, 0, .4)]
    rings, ns, ths = [], [], []
    for i, p in enumerate(P):
        t = (P[min(i + 1, L - 1)] - P[max(i - 1, 0)]); t.y = 0; t.normalize()
        n = Vector((-t.z, 0, t.x))
        if n.z < 0: n = -n
        w = W[i]; th = .0078 * (1 - i / L * .62)
        hook = max(0., (i / (L - 1) - .82) / .18) ** 2 * .008     # the toe curls toward the edge
        cup = .0024 * (1 - i / L * .5)
        q = p + n * hook
        top = [q + n * w * s + Vector((0, th * h + cup * d, 0)) for s, h, d in SEC]
        bot = [q + n * w * s + Vector((0, -th * h + cup * d, 0)) for s, h, d in SEC[:-1]][::-1]
        back = q + n * w * -.47 + Vector((0, cup * .1, 0))
        rings.append(top + bot + [back]); ns.append(n); ths.append(th)
    K = len(rings[0])
    V = [v for r in rings for v in r]
    F = [(i * K + k, i * K + (k + 1) % K, (i + 1) * K + (k + 1) % K, (i + 1) * K + k) for i in range(L - 1) for k in range(K)]
    F.append(tuple(range(K))[::-1])
    def bl(c, bb):
        j = min(range(L), key=lambda q: (P[q] - c).length)
        p = P[j]; d = (Vector(c) - p); n = ns[j]
        f = d.dot(n) / max(1e-6, W[j] * .55)
        if f > .76: return hexc('f4f8fc')                              # the honed edge
        if f > .38: r = mixc(hexc('b4bcc6'), hexc('dfe5ec'), (f - .38) / .38)   # secondary bevel, polished by the stone
        else: r = mixc(hexc('5c646e'), hexc('a8b0ba'), max(0, min(1, (f + .45) / .83)))
        return mul(r, .9 + .16 * noise.noise(Vector(c) * 80))
    b.poly(V, F, 'aab4c0', 'Metal', colorfn=bl, smooth=True)
    b.tube([rings[i][0].lerp(rings[i][K - 2], .5) + ns[i] * .0015 for i in range(L - 3)], [ths[i] * .62 for i in range(L - 3)], '30353c', 'Metal', 6, exact=True)
    # maker's mark stamped on the flat of the blade, sitting on its face
    j = min(range(L), key=lambda q: abs(P[q].x + .11))
    y = rings[j][1].y * .55 + rings[j][2].y * .45
    label(b, 'QB', .016, '2a2e34', faceM((P[j].x, y + .0003, P[j].z + ns[j].z * W[j] * .02), (0, 1, 0), (1, 0, .2)), .0016, solid=True)


def ropetube(p, pts, r, c, mat='Cloth', seg=8, closed=True, pitch=.06, amp=.2, **kw):
    """A swept rope: the section has two lobes that turn along the length, so it reads as two strands laid together.
    pitch is the length of one strand's lay; on a closed loop it is rounded so the twist meets itself."""
    pts = [Vector(q) for q in pts]
    n = len(pts)
    segs = [(pts[(i + 1) % n] - pts[i]).length for i in range(n)]
    Ltot = sum(segs if closed else segs[:-1])
    turns = max(1, round(Ltot / pitch * 2)) / 2      # half-lays, so two lobes line up at the seam
    b = bmesh.new()
    rings, up, s = [], None, 0.0
    for i, q in enumerate(pts):
        t = (pts[(i + 1) % n] - pts[i - 1]) if closed else (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        t.normalize()
        if up is None: up = Vector((0, 1, 0)) if abs(t.y) < .9 else Vector((1, 0, 0))
        side = t.cross(up).normalized(); up = side.cross(t).normalized()
        ph = math.tau * turns * s / Ltot
        ring = []
        for k in range(seg):
            a = math.tau * k / seg
            ring.append(b.verts.new(q + (side * math.cos(a) + up * math.sin(a)) * r * (1 + amp * math.cos(2 * (a - ph)))))
        rings.append(ring); s += segs[i]
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg): b.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    if not closed:
        b.faces.new(rings[0][::-1]); b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return p.add(b, c, mat, **kw)


def lasso():
    from chars import Fr
    m = Model('Lasso', 'Tools', aodist=.1)
    R = 'd8b070'
    tw = lambda c, b: mul(rope(c, b), .9 + .2 * noise.noise(c * 40))
    for k in range(5):
        r_ = .1 + k * .004
        w = k * 1.3
        pts = [((k * .012 - .024) + .004 * math.sin(i * .9 + w), math.sin(i / 30 * math.tau) * r_, r_ - .002 + math.cos(i / 30 * math.tau) * r_ * 1.15) for i in range(30)]
        m.tube(pts, .0105, R, 'Cloth', 8, closed=True, exact=True, colorfn=tw)
    # the coil is held in a leather strap with a brass buckle
    m.torus(.016, .012, 'a8743e', 'Cloth', (0, 0, 0), seg=12, rs=6, exact=True, scale=(1.4, 1.8, 1), colorfn=tw)
    m.box((.05, .026, .006), '6a3a1e', 'Cloth', (0, .0, -.008), bevel=.002)
    m.box((.014, .03, .004), BRASS, 'Metal', (0, 0, -.0125), bevel=.0012)
    m.tube([(0, -.02, .0), (.01, -.12, .03), (.0, -.22, .02), (.02, -.28, .05), (.0235, -.298, .0535)], [.009, .009, .009, .009, .0085], R, 'Cloth', 8, curve=3, exact=True, colorfn=tw)
    for k in range(4): m.torus(.0098, .0018, 'b84a2a', 'Cloth', (.02 + .0012 * k, -.271 - k * .006, .048 + k * .002), seg=10, rs=4, exact=True)
    m.tube([(.02, -.295, .052), (.026, -.31, .056), (.024, -.325, .05)], [.008, .006, .002], 'f0d8a0', 'Cloth', 6, exact=True, curve=2)
    m.tube([(0, .02, 0), (0, .12, .04), (0, .24, .12), (0, .3, .2)], .009, R, 'Cloth', 8, curve=3, exact=True, colorfn=tw)
    L = m.part('Loop', (0, .3, .2))
    # the loop is what the camera sees: a smooth 96-step ring of two-strand laid rope (the same wobble as before)
    ropetube(L, [(math.sin(i / 96 * math.tau) * .22 * (1 + .03 * math.sin(i / 96 * 40 * 1.7)), .3, .2 + .22 - math.cos(i / 96 * math.tau) * .22) for i in range(96)], .0095, R, 'Cloth', 8, pitch=.055, colorfn=tw)
    L.torus(.022, .011, 'b88848', 'Cloth', (0, .3, .2), (0, 0, 90), seg=12, rs=6, exact=True, scale=(1, 1, 1.3), colorfn=tw)
    L.lathe([(.0125, -.012), (.0135, -.008), (.0135, .008), (.0125, .012)], BRASS, 'Metal', matrix=Fr((0, .3, .2), roll=90), seg=10, exact=True)


def magnet():
    from chars import Fr
    m = Model('Magnet', 'Tools', aodist=.15)
    m.tube([(0, -.34, 0), (0, -.32, 0), (0, .0, 0)], [.018, .022, .021], RUBBER, 'Rubber', 14, exact=True)
    for k in range(6): m.torus(.0222, .0032, '4b4e5a', 'Rubber', (0, -.28 + k * .03, 0), seg=14, rs=4, exact=True)
    m.lathe([(0, -.36), (.012, -.358), (.02, -.35), (.023, -.338), (.023, -.326), (.02, -.322)], 'd8342c', 'Glaze', seg=14, exact=True)
    m.lathe([(.022, 0), (.03, .006), (.03, .03), (.04, .04), (.04, .06), (.03, .066)], STEELD, 'Metal', (0, 0, 0), seg=16, exact=True, colorfn=forged(0, .066, '3f454e', '8a929e'))
    m.box((.1, .04, .06), STEEL, 'Metal', (0, .085, 0), bevel=.01, colorfn=shade(-.02, .02, .75, 1.1))
    for x in (-.03, .03): m.cyl(.007, .065, BRASS, 'Metal', (x, .085, 0), (90, 0, 0), seg=8); hexbolt(m, (x, .085, .0325), (0, 0, 1), .0055, '8a929e', washer=False)
    U = [(-.13, .43, 0), (-.13, .26, 0), (-.12, .17, 0), (-.07, .11, 0), (0, .095, 0), (.07, .11, 0), (.12, .17, 0), (.13, .26, 0), (.13, .43, 0)]
    def red(c, b):
        if abs(c.y - .3) < .012: return hexc('f4efe2')
        n = noise.noise(Vector(c) * 45)
        r = mul(b, .78 + .3 * max(0, min(1, (c.z + .04) / .08)))
        return mixc(r, hexc('9aa2ac'), .9) if n > .48 else r
    m.tube(U, .055, 'd8342c', 'Glaze', 10, curve=4, exact=True, flat=.8, colorfn=red)
    # copper windings round the bend make it an electromagnet; the cable runs down to the handle
    UP, _ = dense(U, [0] * len(U), .004)
    mid = [i for i, q in enumerate(UP) if abs(q.x) < .055]
    for i in mid[::max(1, len(mid) // 9)]:
        c = UP[i]; d = (UP[i + 1] - UP[i - 1]).normalized()
        m.lathe([(.058, -.0045), (.061, -.0035), (.061, .0035), (.058, .0045)], COPPER, 'Metal', matrix=axisM(c, d) @ Matrix.Diagonal((.82, 1, 1, 1)), seg=14, exact=True, colorfn=lambda c, b: mul(b, .85 + .3 * (.5 + .5 * math.sin(c.x * 900))))
    cable(m, [(.035, .07, .03), (.05, .03, .028), (.03, -.01, .026), (.02, -.04, .022)], .0034, 'c8302a', ties=(.7,))
    cable(m, [(-.035, .07, .03), (-.05, .03, .028), (-.03, -.01, .026), (-.02, -.04, .022)], .0034, DARK)
    for s in (-1, 1):
        m.box((.118, .1, .096), 'e0e6ec', 'Metal', (s * .13, .48, 0), bevel=.012, seg=2, colorfn=lambda c, b: mul(b, .82 + .25 * max(0, min(1, (c.y + .05) / .1)) + .06 * noise.noise(Vector(c) * 120)))
        m.box((.122, .012, .1), '9aa2ac', 'Metal', (s * .13, .433, 0), bevel=.003)
        for x in (-.035, .035): screw(m, (s * .13 + x, .48, .0485), (0, 0, 1), .0045)
    m.text('N', .05, 'd8342c', (-.13, .48, .049), (0, 180, 0), .004)
    m.text('S', .05, '2a5ad8', (.13, .48, .049), (0, 180, 0), .004)
    for s in (-1, 1): m.ball(.008, BRASS, 'Metal', (s * .09, .15, .04))
    sticker(m, faceM((0, .108, .044), (0, 0, 1)), .045, .022, 'f2c230', '!', DARK, ts=.016, d=.0009, border=DARK)


def watercannon():
    from chars import Fr, sph
    m = Model('WaterCannon', 'Tools', aodist=.2)
    RED = 'd8342c'
    tank = lambda c, b: mul(b, .74 + .36 * max(0, min(1, (c.x + .06) / .14)))
    m.lathe([(0, -.06), (.04, -.055), (.07, -.035), (.08, -.01), (.08, .27), (.07, .295), (.04, .31), (0, .312)], RED, 'Glaze', (0, -.02, -.27), (90, 0, 0), seg=24, exact=True, colorfn=lambda c, b: tank(Vector((-c.z, 0, 0)), b))
    for z in (-.24, .02):
        m.torus(.081, .007, BRASS, 'Metal', (0, -.02, z), (90, 0, 0), seg=24, rs=5, exact=True)
        for k in range(10): a = k / 10 * math.tau; rivet(m, (math.cos(a) * .0875, -.02 + math.sin(a) * .0875, z), (math.cos(a), math.sin(a), 0), .0032, 'f0c050')
    m.box((.012, .03, .2), '6ac8f0', 'Glass', (.079, -.02, -.11), bevel=.004)
    m.box((.014, .04, .21), BRASS, 'Metal', (.075, -.02, -.11), bevel=.004)
    for k in range(5): m.box((.002, .012, .002), DARK, 'Paint', (.0858, -.008, -.18 + k * .035), bevel=0)
    gauge(m, Fr((-.05, .07, -.06), yaw=-30, pitch=-60) @ Fr((0, 0, -.012)), .029, a=40)
    m.cyl(.01, .03, BRASS, 'Metal', matrix=Fr((-.05, .07, -.06), yaw=-30, pitch=-60) @ Fr((0, 0, -.025), pitch=90), seg=8)
    sticker(m, faceM((.0517, .0417, -.12), (.643, .766, 0), (-.766, .643, 0)), .07, .03, CREAM, 'H2O', '2a6ad8', ts=.018, border='2a6ad8', d=.001, R=.081)
    # hand pump at the back: plunger rod and T handle
    m.lathe([(.026, 0), (.03, .006), (.03, .02), (.016, .026)], BRASS, 'Metal', (0, -.02, -.33), (-90, 0, 0), seg=16, exact=True)
    m.tube([(0, -.02, -.355), (0, -.02, -.39)], .006, CHROME, 'Metal', 8, exact=True)
    m.tube([(-.04, -.02, -.395), (.04, -.02, -.395)], .011, '8a5a30', 'Wood', 10, exact=True, colorfn=woodfn(axis=0))
    m.tube([(0, .06, -.2), (0, .14, -.19), (0, .166, -.14), (0, .166, .0), (0, .15, .05), (0, .06, .06)], [.012, .013, .016, .016, .013, .012], '8a5a30', 'Wood', 12, curve=3, exact=True, colorfn=woodfn(axis=2, f=2, hold=(-.03,)))
    for z in (-.15, .02): m.lathe([(.017, -.006), (.0185, -.004), (.0185, .004), (.017, .006)], BRASS, 'Metal', (0, .164 if z < 0 else .162, z), (90, 0, 0), seg=12, exact=True)
    m.tube([(0, -.09, -.05), (.0, -.13, .0), (.0, -.12, .07), (0, -.05, .08)], .016, RUBBER, 'Rubber', 10, curve=3, exact=True)
    for z in (-.18, -.05): m.torus(.082, .005, '5a3420', 'Cloth', (0, -.02, z), (90, 0, 0), seg=24, rs=4, exact=True)
    m.box((.014, .03, .008), BRASS, 'Metal', (0, .064, -.05), bevel=.002)
    n = m.part('Nozzle', (0, -.02, .06))
    n.lathe([(.05, 0), (.052, .01), (.045, .03), (.04, .2), (.034, .3), (.03, .36), (.036, .37), (.036, .4), (.026, .4)], BRASS, 'Metal', (0, -.02, .05), (90, 0, 0), seg=20, exact=True, colorfn=lambda c, b: mul(b, .82 + .3 * max(0, min(1, (-c.z + .04) / .08)) + .05 * noise.noise(Vector(c) * 100)))
    for z in (.1, .17, .24): n.torus(.042 - (z - .1) * .03, .005, 'f2c86a', 'Metal', (0, -.02, z), (90, 0, 0), seg=18, rs=4, exact=True)
    n.lathe([(.038, 0), (.044, .006), (.044, .03), (.036, .036)], RUBBER, 'Rubber', (0, -.02, .43), (90, 0, 0), seg=18, exact=True)
    n.cyl(.026, .003, '2a6ad8', 'Glass', (0, -.02, .466), (90, 0, 0), seg=14)
    sph(n, .007, '9adcf8', 'Glass', pos=(0, -.058, .462), scale=(1, 1.4, 1), seg=8)
    n.tube([(0, .02, .12), (0, .07, .14), (0, .08, .2)], .008, RED, 'Plastic', 6, curve=2, exact=True); n.ball(.013, RED, 'Plastic', (0, .08, .2), sub=2)
def mole(m, at=(0, 0, 0), k=1.0, part=None):
    """The robot mole: chubby tin body, drill nose (part `Drill`), goggle eyes, shovel paws."""
    from chars import Fr, sph
    p = m
    O = Vector(at)
    q = lambda x, y, z: tuple(O + Vector((x, y, z)) * k)
    BRN, BRNL = 'a0704a', 'd4a478'
    body = lambda c, b: mul(mixc(b, hexc(BRNL), max(0, min(1, (c.x - O.y + .02 * k) / (.09 * k)))), .95 + .1 * noise.noise(Vector(c) * 60 / k))
    p.lathe([(0, -.15), (.05, -.145), (.085, -.11), (.1, -.05), (.1, .04), (.085, .09), (.06, .12), (0, .13)], BRN, 'Glaze', matrix=Fr(q(0, .1, 0), pitch=90, scale=(k, k * 1.0, k * .9)), seg=20, exact=True,
            colorfn=lambda c, b: mul(b, .72 + .4 * max(0, min(1, (-c.z / .1 + 1) / 2))))
    p.lathe([(0, -.1), (.07, -.09), (.08, .0), (.07, .08), (0, .1)], 'f0d8b8', 'Paint', matrix=Fr(q(0, .045, .01), pitch=90, scale=(k * .9, k, k * .55)), seg=16, exact=True)
    for z in (-.06, .02):
        p.torus(.1 * k, .006 * k, BRNL, 'Metal', q(0, .1, z), (90, 0, 0), seg=20, rs=4, exact=True)
        for j in range(8):
            a = j / 8 * math.tau
            if math.sin(a) > -.5: sph(p, .0055 * k, 'e8c070', 'Metal', pos=q(math.cos(a) * .104, .1 + math.sin(a) * .104 * .9, z), seg=6, rings=3)
    for x in (-1, 1):
        for z in (-.09, -.02, .05): sph(p, .007 * k, BRASS, 'Metal', pos=q(x * .092, .13, z), seg=6, rings=3)
    # a riveted patch and a number plate on the back
    p.box((.06 * k, .004 * k, .05 * k), '8a6040', 'Metal', matrix=Fr(q(.05, .19, -.04), roll=-35), bevel=.002 * k)
    for x, z in ((-.024, -.02), (.024, -.02), (-.024, .02), (.024, .02)): sph(p, .004 * k, BRASS, 'Metal', M=Fr(q(.05, .19, -.04), roll=-35) @ Fr((x * k, .002 * k, z * k)), seg=6, rings=3)
    for s in (-1, 1):
        E = Fr(q(s * .045, .17, .095), yaw=s * 20, pitch=-20)
        p.lathe([(0, .012 * k), (.028 * k, .012 * k), (.032 * k, 0), (.028 * k, -.012 * k), (0, -.012 * k)], DARK, 'Metal', matrix=E @ Fr(pitch=90), seg=14, exact=True)
        p.torus(.031 * k, .004 * k, BRASS, 'Metal', matrix=E @ Fr((0, 0, .008 * k), pitch=90), seg=14, rs=4, exact=True)
        sph(p, .022 * k, '6affa0', 'Emit', E @ Fr((0, 0, .008 * k), scale=(1, 1, .4)), 12)
        sph(p, .007 * k, 'ffffff', 'Emit', E @ Fr((.008 * k, .008 * k, .016 * k), scale=(1, 1, .4)), 6, 3)
        sph(p, .03 * k, 'f0a0a8', 'Paint', pos=q(s * .075, .135, .08), scale=(.5, 1, .7), seg=10)
        for j in (-1, 1): p.tube([q(s * .06, .1 + j * .008, .12), q(s * .1, .1 + j * .016, .13), q(s * .13, .1 + j * .026, .125)], [.0016 * k, .0012 * k, .0006 * k], '2b2d35', 'Paint', 4, exact=True, curve=2)
        P = Fr(q(s * .085, .03, .07), yaw=s * 30, roll=s * 20)
        p.box((.05 * k, .012 * k, .06 * k), CHROME, 'Metal', matrix=P, bevel=.004 * k)
        for j in (-1, 0, 1): p.tube([P @ Vector((j * .016 * k, 0, .03 * k)), P @ Vector((j * .018 * k, -.004 * k, .05 * k))], [.005 * k, .002 * k], CHROME, 'Metal', 4, exact=True)
        p.cyl(.03 * k, .03 * k, RUBBER, 'Rubber', q(s * .07, .03, -.08), (0, 0, 90), seg=12)
        p.cyl(.014 * k, .036 * k, BRASS, 'Metal', q(s * .07, .03, -.08), (0, 0, 90), seg=8)
    p.lathe([(.014 * k, 0), (.016 * k, .008 * k), (.011 * k, .014 * k), (0, .016 * k)], DARK, 'Metal', q(0, .185, .03), seg=10, exact=True)
    sph(p, .009 * k, 'fff4c0', 'Emit', pos=q(0, .19, .044), seg=8)
    p.tube([q(0, .17, -.12), q(0, .22, -.15), q(0, .27, -.14)], .004 * k, STEELD, 'Metal', 4, exact=True); sph(p, .012 * k, 'ff3a3a', 'Emit', pos=q(0, .275, -.14), seg=8)
    p.tube([q(0, .08, -.15), q(0, .05, -.21), q(.02, .06, -.25)], [.01 * k, .008 * k, .004 * k], 'f0a0a8', 'Paint', 6, curve=2, exact=True)
    d = (m.part('Drill', q(0, .1, .13)) if part is None else part)
    d.lathe([(.06 * k, 0), (.064 * k, .01 * k), (.055 * k, .02 * k), (0, .02 * k)], BRASS, 'Metal', matrix=Fr(q(0, .1, .125), pitch=90), seg=16, exact=True)
    d.lathe([(.05 * k, 0), (.035 * k, .05 * k), (.018 * k, .1 * k), (0, .13 * k)], STEEL, 'Metal', matrix=Fr(q(0, .1, .14), pitch=90), seg=14, exact=True, colorfn=lambda c, b: mul(b, .7 + .35 * min(1, c.y / (.13 * k))))
    n = 30
    d.tube([q(math.cos(t / n * 3 * math.tau) * .05 * (1 - t / n), .1 + math.sin(t / n * 3 * math.tau) * .05 * (1 - t / n), .14 + t / n * .12) for t in range(n + 1)], [.007 * k * (1 - t / n * .7) for t in range(n + 1)], 'eef3f8', 'Metal', 5, exact=True)
    return d


def molebot():
    from chars import Fr, sph
    m = Model('MoleBot', 'Tools', aodist=.2)
    Y = 'f2c230'
    m.box((.2, .19, .34), Y, 'Plastic', (0, -.01, -.06), bevel=.045, seg=3, colorfn=shade(-.105, .085, .7, 1.12))
    for s in (-1, 1):
        m.box((.003, .028, .2), DARK, 'Paint', (s * .1005, -.075, -.08), bevel=.001)
        for k in range(9): m.box((.002, .036, .009), 'f2c230', 'Paint', matrix=Fr((s * .1022, -.075, -.17 + k * .022), roll=0, pitch=40), bevel=0)
    m.box((.2025, .1925, .0028), 'a88218', 'Rubber', (0, -.01, -.13), bevel=.0012)
    m.lathe([(.07, 0), (.09, .005), (.092, .03), (.08, .035), (.07, .035)], STEELD, 'Metal', (0, -.005, .1), (90, 0, 0), seg=24, exact=True, colorfn=lambda c, b: mixc(b, hexc('6a4a2a'), .5) if c.z < -.04 else b)
    for x, y in ring(8, .0815, .2): hexbolt(m, (x, -.005 + y, .1342), (0, 0, 1), .0045, '8a929e', washer=False)
    m.cyl(.072, .01, '16171c', 'Rubber', (0, -.005, .06), (90, 0, 0), seg=18)
    for k in range(5): sph(m, .006 + k * .002, '6a4a2a', 'Paint', pos=(-.04 + k * .02, -.09, .1 + (k % 2) * .01), scale=(1.6, .5, 1), seg=6, rings=3)
    for s in (-1, 1):
        m.box((.012, .08, .12), '9ad8f0', 'Glass', (s * .1015, .0, -.05), bevel=.004)
        m.box((.016, .1, .14), STEELD, 'Metal', (s * .098, .0, -.05), bevel=.006)
        for y, z in ((.04, .01), (-.04, .01), (.04, -.11), (-.04, -.11)): screw(m, (s * .1065, y, z), (s, 0, 0), .0036)
    for k, c_ in enumerate(('3ae06a', 'ffcf3a', 'e0403a')): m.ball(.009, c_, 'Emit', (-.06 + k * .02, .085, -.2), sub=2); m.torus(.0095, .002, CHROME, 'Metal', (-.06 + k * .02, .086, -.2), seg=10, rs=4, exact=True)
    sticker(m, faceM((.05, .0855, -.1), (0, 1, 0), (0, 0, 1)), .05, .06, CREAM, None, border='6a4022', d=.001)
    label(m, 'MOLE', .014, '6a4022', faceM((.05, .0874, -.088), (0, 1, 0), (0, 0, 1)), .0011)
    for j, (x, z) in enumerate(((0, -.008), (-.009, .0), (-.003, .006), (.004, .006), (.009, .0))): m.cyl(.0055 if j == 0 else .0028, .0012, '6a4022', 'Paint', (.05 + x, .0874, -.112 + z), seg=8)
    m.tube([(0, .08, -.2), (0, .166, -.18), (0, .17, -.1), (0, .17, .02), (0, .16, .06), (0, .08, .07)], [.013, .015, .016, .016, .015, .013], RUBBER, 'Rubber', 12, curve=3, exact=True)
    for z in (-.12, -.09, -.06, -.03, .0): m.torus(.0162, .0026, '4b4e5a', 'Rubber', (0, .17, z), (90, 0, 0), seg=12, rs=4, exact=True)
    m.box((.02, .035, .03), 'e0403a', 'Plastic', (0, .13, -.03), (-15, 0, 0), bevel=.006)
    for s in (-1, 1): m.prism([(0, 0), (.012, .01), (.006, .022), (-.006, .022), (-.012, .01)], .004, '6a4022', 'Paint', (s * .101, .06, -.17), (0, 90 * s, 0))
    m.tube([(-.07, .085, -.2), (-.075, .15, -.21), (-.08, .24, -.22)], [.0035, .0025, .0018], DARK, 'Rubber', 5, exact=True, curve=2); sph(m, .006, 'e0403a', 'Emit', pos=(-.08, .245, -.22), seg=8)
    mole(m, (0, -.005 - .1 * .62, .02), .62)


def boombox():
    from chars import Fr, sph
    m = Model('BoomBox', 'Tools', aodist=.15)
    T, PK = '1f8a8c', 'e0407a'
    m.box((.46, .24, .13), T, 'Plastic', (0, -.02, 0), bevel=.03, seg=3, colorfn=shade(-.14, .1, .7, 1.12))
    m.box((.47, .012, .135), CHROME, 'Metal', (0, .085, 0), bevel=.004)
    m.box((.47, .012, .135), CHROME, 'Metal', (0, -.125, 0), bevel=.004)
    m.box((.14, .16, .01), CREAM, 'Plastic', (0, -.025, .064), bevel=.004)
    m.box((.1, .06, .008), '2a2430', 'Glass', (0, .0, .070), bevel=.002)
    m.box((.08, .045, .004), 'f4e8c8', 'Paint', (0, .0, .070), bevel=.001)
    m.box((.05, .012, .001), 'e05030', 'Paint', (0, .012, .0702), bevel=0)
    for x in (-.02, .02):
        m.cyl(.008, .005, DARK, 'Paint', (x, .0, .071), (90, 0, 0), seg=12)
        for k in range(6): a = k / 6 * math.tau; m.box((.0016, .005, .002), 'f4e8c8', 'Paint', (x + math.cos(a) * .0045, math.sin(a) * .0045, .0737), (0, 0, math.degrees(a)), bevel=0)
    # level meter and EQ sliders under the deck
    for k in range(8): m.box((.006, .006, .002), ('3ae06a', '3ae06a', '3ae06a', '3ae06a', 'f2c230', 'f2c230', 'e0403a', 'e0403a')[k], 'Emit', (-.035 + k * .01, -.045, .0695), bevel=0)
    for k in range(5):
        m.box((.003, .03, .002), DARK, 'Rubber', (-.04 + k * .02, -.08, .0695), bevel=0)
        m.box((.012, .008, .006), CHROME, 'Metal', (-.04 + k * .02, -.08 + ((k * 7) % 5 - 2) * .005, .0728), bevel=.0015)
    for k, c_ in enumerate(('e0403a', 'f2c230', '3ae06a', '3a8ad8', 'f4efe2', PK)):
        m.box((.016, .012, .022), c_, 'Plastic', (-.05 + k * .02, .078 + (.003 if k == 2 else 0), .03), bevel=.003)
    for s in (-1, 1):
        m.cyl(.012, .014, CHROME, 'Metal', (s * .062, -.1, .068), (90, 0, 0), seg=14, bevel=.002)
        for k in range(12): a = k / 12 * math.tau; m.box((.0016, .003, .012), '8a929e', 'Metal', (s * .062 + math.cos(a) * .012, -.1 + math.sin(a) * .012, .068), (0, 0, math.degrees(a)), bevel=0)
        sp = m.part('SpeakerL' if s < 0 else 'SpeakerR', (s * .15, -.025, .06))
        sp.torus(.078, .009, CHROME, 'Metal', (s * .15, -.025, .068), (90, 0, 0), seg=28, rs=5, exact=True)
        sp.lathe([(.075, 0), (.072, .01), (.058, .016), (.045, .012), (.03, .008), (.022, .012), (0, .012)], '1c1a22', 'Rubber', (s * .15, -.025, .064), (90, 0, 0), seg=28, exact=True)
        for R in (.064, .052, .04): sp.torus(R, .0025, '3a3446', 'Rubber', (s * .15, -.025, .079 - (.064 - R) * .25), (90, 0, 0), seg=24, rs=3, exact=True)
        sp.ball(.022, PK, 'Glaze', (s * .15, -.025, .078), scale=(1, 1, .55), sub=2)
        for k in range(4): a = k / 4 * math.tau + .785; screw(sp, (s * .15 + math.cos(a) * .088, -.025 + math.sin(a) * .088, .066), (0, 0, 1), .0042)
    for s in (-1, 1): m.tube([(s * .17, .09, 0), (s * .17, .13, 0), (s * .14, .145, 0)], .01, CHROME, 'Metal', 8, exact=True, curve=2); m.box((.03, .012, .04), CHROME, 'Metal', (s * .17, .093, 0), bevel=.003)
    m.tube([(-.14, .145, 0), (.14, .145, 0)], .016, RUBBER, 'Rubber', 12, exact=True)
    for k in range(9): m.torus(.0163, .0022, '3a3d46', 'Rubber', (-.1 + k * .025, .145, 0), (0, 0, 90), seg=12, rs=4, exact=True)
    m.cyl(.01, .012, CHROME, 'Metal', (.2, .095, -.04), seg=10, bevel=.002)
    m.tube([(.2, .09, -.04), (.27, .3, -.06)], [.006, .003], CHROME, 'Metal', 6, exact=True); m.ball(.007, CHROME, 'Metal', (.27, .3, -.06), sub=2)
    label(m, 'BEETBOX', .02, PK, faceM((0, .06, .0705), (0, 0, 1)), .0016)
    # stickers slapped on the top and back
    sticker(m, faceM((-.15, .0995, .02), (0, 1, 0), (0, 0, -1)), .05, .05, 'f2c230', None, d=.001, r=.024)
    m.cyl(.012, .0012, PK, 'Paint', (-.15, .1014, .02), seg=12)
    sticker(m, faceM((.12, -.03, -.0655), (0, 0, -1)), .09, .05, PK, 'DJ', 'f4efe2', ts=.03, d=.001, r=.008)


def tornadojar():
    from chars import Fr, sph, bent
    m = Model('TornadoJar', 'Tools', aodist=.1)
    m.lathe([(0, -.15), (.06, -.15), (.07, -.145), (.075, -.13), (.077, .02), (.072, .055), (.055, .075), (.05, .085), (.056, .09), (.057, .105), (.05, .108)], 'd8f0f4', 'Glass', seg=28, exact=True, curve=1)
    m.lathe([(0, -.148), (.068, -.148), (.07, -.143), (.066, -.138), (0, -.138)], 'a8d4dc', 'Glass', seg=24, exact=True)
    # a little twister: a twisting funnel of cloud with debris caught in it
    b = bmesh.new()
    rings, H, n, sg = [], .19, 18, 12
    for j in range(n + 1):
        t = j / n
        r0 = .008 + .045 * t ** 1.5
        ox = math.sin(t * 5) * .01 * (1 - t)
        rings.append([b.verts.new((ox + r0 * math.cos(i / sg * math.tau + t * 6) * (1 + .12 * math.sin(i * 3 + t * 9)), -.135 + t * H, r0 * math.sin(i / sg * math.tau + t * 6))) for i in range(sg)])
    for A, B_ in zip(rings, rings[1:]):
        for i in range(sg): b.faces.new((A[i], A[(i + 1) % sg], B_[(i + 1) % sg], B_[i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    m.add(b, 'e8f0f8', 'Paint', colorfn=lambda c, k: mixc(mixc(hexc('7a8aa8'), hexc('f0f6fc'), min(1, (c.y + .135) / .15)), hexc('9aaac8'), .3 * (.5 + .5 * math.sin(math.atan2(c.z, c.x) * 3 - c.y * 60))), vary=0)
    # the debris rides on the funnel's skin (it hung 3 cm out in the jar), at the funnel's radius for its height
    fr = lambda y: .008 + .045 * max(0, (y + .135) / H) ** 1.5
    fo = lambda y: math.sin((y + .135) / H * 5) * .01 * (1 - (y + .135) / H)
    for k in range(3): y = -.06 + k * .04; sph(m, .009, 'a3205a', 'Glaze', pos=(fo(y) + math.cos(k * 2.1) * (fr(y) + .005), y, math.sin(k * 2.1) * (fr(y) + .005)), seg=8)
    for k in range(3): a = k * 2.1 + 1; y = -.04 + k * .045; m.box((.012, .005, .006), '3e8a30', 'Leafy', (fo(y) + math.cos(a) * (fr(y) + .002), y, math.sin(a) * (fr(y) + .002)), (k * 40, k * 70, 30), bevel=0)
    bent(m, [(-.06, .045), (.06, .045), (.06, -.045), (-.06, -.045)], .002, 'f4e8c8', 'Paint', Fr((0, -.04, .0792)), R=.0792, Rv=1e9)
    bent(m, [(-.055, .04), (.055, .04), (.055, .033), (-.055, .033)], .002, 'd8342c', 'Paint', Fr((0, -.04, .0806)), R=.0806, Rv=1e9)
    bent(m, [(-.055, -.033), (.055, -.033), (.055, -.04), (-.055, -.04)], .002, 'd8342c', 'Paint', Fr((0, -.04, .0806)), R=.0806, Rv=1e9)
    label(m, 'TWISTER', .0135, '2a3a6a', Fr((0, -.018, .0808)), .0008, R=.0808)
    sw = [(math.cos(t * .5) * t * .0018, math.sin(t * .5) * t * .0018 - .002) for t in range(16)]
    m.tube([Vector((x, -.054 + y, .0816 - (x * x) / .163)) for x, y in sw], .0016, '2a3a6a', 'Paint', 4, exact=True)
    m.torus(.054, .004, 'b8904a', 'Cloth', (0, .078, 0), seg=20, rs=4, exact=True, colorfn=rope)
    for s in (-1, 1): m.tube([(.0, .078, .055), (s * .02, .07, .07), (s * .012, .05, .075)], .0035, 'b8904a', 'Cloth', 4, exact=True, curve=2)
    c = m.part('Cork', (0, .1, 0))
    c.lathe([(0, .09), (.046, .09), (.05, .095), (.056, .14), (.05, .15), (0, .152)], 'c8a070', 'Wood', seg=20, exact=True,
            colorfn=lambda q, b: mixc(b, hexc('7a5a30'), .6) if noise.noise(q * 220) > .35 else b)
    # red sealing wax dribbled over the cork with a stamped seal
    c.lathe([(0, .148), (.03, .151), (.05, .149), (.057, .14), (.058, .128), (.054, .12)], 'b8202a', 'Glaze', seg=20, exact=True,
            colorfn=lambda q, b: mul(b, .85 + .25 * max(0, min(1, (q.y - .12) / .03))))
    for k in range(5): a = k / 5 * math.tau + .3; c.tube([(math.cos(a) * .057, .13, math.sin(a) * .057), (math.cos(a) * .0575, .118 - (k % 3) * .006, math.sin(a) * .0575)], [.006, .004], 'b8202a', 'Glaze', 6, exact=True)
    c.ball(.015, 'b8202a', 'Glaze', (0, .153, 0), scale=(1.4, .5, 1.4), sub=2)
    c.cyl(.013, .002, 'a01822', 'Glaze', (0, .158, 0), seg=14)


def tornado():
    m = Model('Tornado', 'Tools', ao=.3, aodist=.5, angle=80)
    b = bmesh.new()
    rings, H, n = [], 3.2, 34
    seg = 28
    for j in range(n + 1):
        t = j / n
        y = t * H
        r0 = .12 + 1.15 * t ** 1.7
        ring = []
        for i in range(seg):
            a = i / seg * math.tau + t * 5.5
            rr = r0 * (1 + .1 * math.sin(a * 3 - t * 9) + .05 * math.sin(a * 7) + .04 * math.sin(a * 2 + t * 20))
            ring.append(b.verts.new((rr * math.cos(a) + math.sin(t * 4) * .15 * (1 - t), y, rr * math.sin(a))))
        rings.append(ring)
    for A, B_ in zip(rings, rings[1:]):
        for i in range(seg): b.faces.new((A[i], A[(i + 1) % seg], B_[(i + 1) % seg], B_[i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    def cf(c, k):
        t = c.y / H
        a = math.atan2(c.z, c.x)
        base = mixc(hexc('8a7458'), hexc('e8eff6'), min(1, t * 2.4))
        base = mixc(base, hexc('b8c6d8'), .4 * max(0, t - .6) / .4)
        band = .5 + .5 * math.sin(a * 3 - t * 9 - t * 5.5 * 3)
        return mixc(base, hexc('6a7a98'), .4 * band ** 2)
    m.add(b, 'dfe8f2', 'Paint', colorfn=cf, vary=0)
    # a dusty skirt where it touches the ground
    m.torus(.26, .13, 'a89070', 'Paint', (0, .02, 0), seg=20, rs=6, exact=True, scale=(1, .3, 1), colorfn=lambda c, b: mixc(b, hexc('c8b498'), .5 + .5 * math.sin(math.atan2(c.z, c.x) * 5)))
    r = random.Random(3)
    for k in range(9):
        t = .12 + k * .09
        a = r.uniform(0, 6.28)
        rr = (.12 + 1.15 * t ** 1.7) * 1.15
        beets.bulb(m, 8, pos=(math.cos(a) * rr, t * H, math.sin(a) * rr), scale=(.9,) * 3, rot=(r.uniform(0, 360), r.uniform(0, 360), 0), mat='Paint', exact=True)
    for k in range(6):
        t = .2 + k * .12
        a = r.uniform(0, 6.28)
        rr = (.12 + 1.15 * t ** 1.7) * 1.12
        m.plank((.32, .025, .08), WOOD, (math.cos(a) * rr, t * H, math.sin(a) * rr), (r.uniform(-40, 40), math.degrees(-a), r.uniform(-30, 30)), bevel=.008)
    for k in range(10):
        t = r.uniform(.1, .9); a = r.uniform(0, 6.28)
        # on the funnel's own surface at that height and angle (same wobble as the rings above), so no leaf flies free
        rr = (.12 + 1.15 * t ** 1.7) * (1 + .1 * math.sin(a * 3 - t * 9) + .05 * math.sin(a * 7) + .04 * math.sin(a * 2 + t * 20)) * 1.02
        m.box((.08, .004, .05), ('5aa03a', '8ac04a', 'c8a040')[k % 3], 'Leafy', (math.cos(a) * rr + math.sin(t * 4) * .15 * (1 - t), t * H, math.sin(a) * rr), (r.uniform(0, 360), r.uniform(0, 360), 0), bevel=0)


def pogo():
    from chars import Fr, sph
    m = Model('Pogo', 'Tools', aodist=.15)
    RED = 'd8342c'
    m.tube([(0, -.36, 0), (0, .45, 0)], .022, RED, 'Glaze', 14, exact=True, curve=10,
           colorfn=lambda c, b: hexc('f4efe2') if abs(c.y - .2) < .02 or abs(c.y + .05) < .02 else mul(b, .85 + .25 * max(0, min(1, c.z / .02 * .5 + .5))))
    m.tube([(-.182, .4595, 0), (-.15, .45, 0), (.15, .45, 0), (.182, .4595, 0)], .018, CHROME, 'Metal', 12, exact=True, curve=2)
    m.lathe([(.024, -.01), (.032, -.005), (.032, .03), (.026, .035)], CHROME, 'Metal', (0, .43, 0), seg=14, exact=True)
    m.torus(.0235, .004, '9aa2ac', 'Metal', (0, .43, 0), seg=14, rs=4, exact=True)
    label(m, 'BOING', .022, 'f4efe2', Fr((0, .08, .0222), roll=90), .002)
    sticker(m, faceM((0, -.17, .0218), (0, 0, 1)), .03, .05, 'f2c230', None, d=.001, R=.022, r=.006)
    m.prism([(-.008, .014), (.006, .014), (-.001, .002), (.008, .002), (-.006, -.016), (.0, -.004), (-.009, -.004)], .0012, RED, 'Paint', matrix=faceM((0, -.17, .0239), (0, 0, 1)))
    for s in (-1, 1):
        m.tube([(s * .07, .45, 0), (s * .19, .46, 0)], .024, RUBBER, 'Rubber', 12, exact=True)
        for k in range(5): m.torus(.025, .003, '4b4e5a', 'Rubber', (s * (.085 + k * .022), .452, 0), (0, 0, 90), seg=12, rs=3, exact=True)
        m.lathe([(.024, 0), (.03, .002), (.03, .008), (.024, .01)], RUBBER, 'Rubber', matrix=Fr((s * .066, .45, 0), roll=90 * s), seg=12, exact=True)
        m.cyl(.026, .008, RED, 'Plastic', (s * .195, .46, 0), (0, 0, 90), seg=14)
        m.box((.1, .016, .07), CHROME, 'Metal', (s * .075, -.29, 0), bevel=.005)
        m.box((.09, .006, .062), 'f2c230', 'Rubber', (s * .078, -.279, 0), bevel=.002, colorfn=lambda c, b: mixc(b, (0, 0, 0), .25) if math.sin(c.x * 300) > 0 else b)
        m.tube([(s * .02, -.3, -.03), (s * .03, -.33, 0), (s * .02, -.3, .03)], .006, CHROME, 'Metal', 8, exact=True, curve=2)
        m.ball(.007, CHROME, 'Metal', (s * .03, -.28, .03), sub=2)
    m.lathe([(.026, 0), (.04, .01), (.04, .05), (.03, .06)], CHROME, 'Metal', (0, -.36, 0), seg=16, exact=True)
    m.torus(.0255, .003, '9aa2ac', 'Metal', (0, -.3, 0), seg=14, rs=4, exact=True)
    sp = m.part('Spring', (0, -.36, 0))
    helix(sp, (0, -.37, 0), (0, -.56, 0), .034, .0065, 7, CHROME, rs=6)
    sp.tube([(0, -.36, 0), (0, -.6, 0)], .011, STEELD, 'Metal', 8, exact=True)
    sp.lathe([(.012, 0), (.03, -.01), (.034, -.04), (.03, -.07), (.016, -.08), (0, -.082)], RUBBER, 'Rubber', (0, -.585, 0), seg=16, exact=True, colorfn=lambda c, b: mixc(b, hexc('6a5a40'), .5) if c.y < -.06 else b)


def thunderrod():
    from chars import Fr, sph
    m = Model('ThunderRod', 'Tools', aodist=.12)
    shaft(m, [(0, -.74, 0), (0, -.72, 0), (0, .3, 0), (0, .42, 0)], [.012, .018, .0185, .017], '3a2a30', hold=(), seg=12, colorfn=woodfn('1e141a', polish='1e141a'))
    m.lathe([(0, -.765), (.012, -.76), (.02, -.74), (.02, -.72), (.018, -.71)], COPPER, 'Metal', seg=14, exact=True, colorfn=shade(-.765, -.71, .7, 1.1))
    wrap(m, -.22, .02, .0188, '6a4022', w=.016, t=.0019, seg=10)
    for y in (-.235, .035): m.lathe([(.0185, -.01), (.0225, -.006), (.0225, .006), (.0185, .01)], BRASS, 'Metal', (0, y, 0), seg=14, exact=True)
    m.tube([(0, -.4, 0), (0, -.385, 0)], .0195, '6ad8e0', 'Emit', 14, exact=True)
    m.tube([(0, -.5, 0), (0, -.49, 0)], .0192, '6ad8e0', 'Emit', 14, exact=True)
    helix(m, (0, .08, 0), (0, .4, 0), .019, .004, 11, COPPER, rs=5, colorfn=lambda c, b: mul(b, .85 + .3 * (.5 + .5 * math.sin(c.y * 300))))
    cable(m, [(0, .05, .02), (.02, .06, .025), (.025, .2, .024), (.02, .42, .02)], .0028, '2a2c34', ties=(.4, .75))
    for k in range(3): m.lathe([(.012, 0), (.045 - k * .005, .006), (.046 - k * .005, .012), (.014, .02)], '6ad8e0', 'Glass', (0, .42 + k * .028, 0), seg=18, exact=True)
    m.tube([(0, .42, 0), (0, .8, 0)], [.012, .007], COPPER, 'Metal', 10, exact=True, curve=4, colorfn=lambda c, b: mul(b, .75 + .35 * (c.y - .42) / .38))
    for k in range(3):
        a = k / 3 * math.tau + .3
        d = Vector((math.cos(a), 0, math.sin(a)))
        m.tube([Vector((0, .54, 0)) + d * .01, Vector((0, .58, 0)) + d * .06, Vector((0, .7, 0)) + d * .07], [.006, .005, .004], COPPERL, 'Metal', 6, exact=True, curve=2)
        sph(m, .009, 'c8f4ff', 'Emit', pos=tuple(Vector((0, .7, 0)) + d * .07), seg=10)
    for s in (-1, 1):
        m.prism([(0, .0), (.04, .03), (.025, .035), (.06, .07), (.01, .035), (.025, .03)], .006, 'f2c230', 'Metal', (s * .01, .5, 0), (0, 0 if s > 0 else 180, 0), bevel=.001)
    t = m.part('Tip', (0, .82, 0))
    sph(t, .03, 'dff8ff', 'Emit', pos=(0, .82, 0), seg=16)
    sph(t, .016, 'ffffff', 'Emit', pos=(0, .825, .01), seg=10)
    for k in range(3): t.torus(.036, .0035, COPPERL, 'Metal', (0, .82, 0), (90, k * 60, 0), seg=18, rs=4, exact=True)


def tractor():
    """The ridden tractor. The rider sees the hood, the dash and the wheel close up; everyone else the chunky
    silhouette, so the hood gets the hero treatment: rounded glossy panels, chrome trim, a beet mascot, gauges."""
    from chars import Fr, sph, bent, polar, stitches
    m = Model('Tractor', 'Tools', aodist=.8, ao=.7)
    RED, REDD, YEL, IRON = 'd8342c', 'a82420', 'f2c230', '3a3a42'
    MUD = '6e5236'
    mud = lambda lo, hi, k=.6, ax=1: (lambda c, b: mixc(b, hexc(MUD), k * max(0., min(1., (hi - c[ax]) / (hi - lo)))))

    def wheel(nm, x, y, z, R, W, lugs):
        w = m.part(nm, (x, y, z))
        s = 1 if x > 0 else -1
        tyre = lambda c, b: mixc(b, hexc(MUD), .2 + .3 * max(0, noise.noise(Vector(c) * 8)))
        w.lathe([(R * .62, -W / 2), (R * .9, -W / 2), (R * .96, -W * .46), (R * .99, -W * .36), (R, -W * .2), (R, W * .2), (R * .99, W * .36), (R * .96, W * .46), (R * .9, W / 2), (R * .62, W / 2)], '24242a', 'Rubber', (x, y, z), (0, 0, 90), seg=24 if R > .4 else 20, exact=True, colorfn=tyre)
        for k in range(lugs):
            a = k / lugs * 360
            for h in (-1, 1):
                w.box((W * .48, R * .075, R * .15), '2e2e36', 'Rubber', matrix=Fr((x, y, z)) @ Fr(pitch=a + h * 360 / lugs / 4) @ Fr((h * W * .24, R * .995, 0), yaw=h * 32), bevel=0, colorfn=tyre)
        # sidewall lettering ring and a rim with a deep dish, lug nuts and a dust cap
        w.torus(R * .8, R * .012, '3a3a42', 'Rubber', matrix=Fr((x + s * W * .5, y, z), roll=90), seg=28, rs=4, exact=True)
        w.lathe([(R * .62, -W * .48), (R * .64, -W * .3), (R * .6, -W * .1), (R * .58, W * .1), (R * .64, W * .3), (R * .62, W * .48)], YEL, 'Plastic', (x, y, z), (0, 0, 90), seg=24, exact=True, colorfn=lambda c, b: mul(b, .7) if abs(c.y) < W * .2 else b)
        w.lathe([(0, 0), (R * .6, 0), (R * .64, W * .1), (R * .6, W * .16), (R * .3, W * .1), (R * .15, W * .25), (0, W * .26)], YEL, 'Plastic', (x + s * W * .04, y, z), (0, 0, -90 * s), seg=20, exact=True,
                colorfn=lambda c, b: mixc(b, hexc(MUD), .35 * max(0, noise.noise(Vector(c) * 14))))
        for k in range(8):
            a = k / 8 * math.tau
        for k in range(6):
            a = k / 6 * math.tau
            w.cyl(R * .035, W * .06, CHROME, 'Metal', (x + s * W * .29, y + math.cos(a) * R * .2, z + math.sin(a) * R * .2), (0, 0, 90), seg=6)
        w.lathe([(R * .11, 0), (R * .11, W * .06), (R * .08, W * .1), (0, W * .11)], CHROME, 'Metal', matrix=Fr((x + s * W * .29, y, z), roll=-90 * s), seg=14, exact=True)
    wheel('WheelBL', -.6, .55, -.55, .55, .34, 14); wheel('WheelBR', .6, .55, -.55, .55, .34, 14)
    wheel('WheelFL', -.46, .32, .8, .32, .2, 10); wheel('WheelFR', .46, .32, .8, .32, .2, 10)
    # chassis, axles and the engine showing under the hood
    m.box((.24, .2, 1.7), IRON, 'Metal', (0, .45, .1), bevel=.03, seg=2, colorfn=mud(-.1, .0, .5))
    m.beam((-.6, .55, -.55), (.6, .55, -.55), .06, IRON, 'Metal', seg=12)
    m.beam((-.46, .32, .8), (.46, .32, .8), .045, IRON, 'Metal', seg=12)
    m.box((.36, .26, .7), '4a4a52', 'Metal', (0, .62, .6), bevel=.03, seg=2)
    for s in (-1, 1):
        for k in range(3): m.cyl(.045, .1, '5a5a64', 'Metal', (s * .2, .66, .4 + k * .2), (0, 0, 90), seg=8)
        m.tube([(s * .19, .7, .35), (s * .26, .62, .4), (s * .26, .58, .7), (s * .2, .56, .9)], .018, '2a2a30', 'Rubber', 8, exact=True, curve=3)
    # the hood: one rounded glossy shell, a cream pin-stripe, chrome centre trim, louvres, badge and mascot
    hood = shade(-.26, .26, .7, 1.1)
    m.box((.62, .52, 1.05), RED, 'Glaze', (0, .86, .55), bevel=.11, seg=4, colorfn=hood)
    m.box((.64, .03, 1.07), CREAM, 'Plastic', (0, 1.0, .55), bevel=.012, seg=1)
    m.tube([(0, 1.121, .04), (0, 1.123, .6), (0, 1.118, 1.0), (0, 1.08, 1.07)], .012, CHROME, 'Metal', 8, exact=True, curve=3, flat=.5)
    m.lathe([(.035, 0), (.035, .02), (.028, .03), (0, .034)], CHROME, 'Metal', (-.16, 1.115, .92), seg=14, exact=True)
    m.box((.5, .4, .04), '2a2a30', 'Metal', (0, .84, 1.085), bevel=.015)
    for k in range(6): m.box((.46, .018, .03), CHROME, 'Metal', (0, .68 + k * .06, 1.1), bevel=.006)
    m.box((.52, .04, .05), CHROME, 'Metal', (0, 1.04, 1.09), bevel=.015)
    # beet mascot on the nose
    m.lathe([(0, .02), (.03, .018), (.045, .0), (.04, -.025), (.02, -.05), (0, -.065)], 'a3205a', 'Glaze', matrix=Fr((0, 1.16, 1.03), pitch=-15), seg=14, exact=True)
    for k in (-1, 0, 1): m.box((.012, .06, .004), '3e8a30', 'Leafy', matrix=Fr((k * .012, 1.2, 1.025), roll=-k * 25, pitch=-15), bevel=0)
    m.cyl(.03, .02, CHROME, 'Metal', (0, 1.125, 1.03), seg=12)
    for s in (-1, 1):
        m.cyl(.07, .05, CHROME, 'Metal', (s * .24, 1.05, 1.06), (90, 0, 0), seg=16)
        sph(m, .058, 'fff4c0', 'Emit', pos=(s * .24, 1.05, 1.088), scale=(1, 1, .4), seg=14)
        for k in range(5): m.box((.008, .2, .03), REDD, 'Plastic', (s * .313, .86, .45 + k * .07), bevel=.003)
        bent(m, [(math.cos(t) * .1, math.sin(t) * .1) for t in [i / 16 * math.tau for i in range(16)]], .006, 'a3205a', 'Paint', Fr((s * .314, .9, .82), yaw=90 * s), 1e9)
        sph(m, .05, 'f4efe2', 'Paint', Fr((s * .318, .9, .82), yaw=90 * s, scale=(1, 1.15, .2)), 14)
        label(m, 'BEETMASTER', .042, CREAM, Fr((s * .3115, .72, .78), yaw=90 * s), .004)
    # front weights with bolts and a tow eye
    m.box((.66, .16, .14), IRON, 'Metal', (0, .42, 1.2), bevel=.02, seg=2, colorfn=mud(-.08, .0, .5))
    for k in range(4):
        m.box((.13, .14, .1), '4a4a52', 'Metal', (-.24 + k * .16, .42, 1.3), bevel=.02, seg=2, colorfn=mud(-.07, .0, .45))
        hexbolt(m, (-.24 + k * .16, .44, 1.3512), (0, 0, 1), .014, '8a929e', washer=True)
    m.torus(.05, .014, IRON, 'Metal', (0, .33, 1.335), (90, 0, 0), seg=14, rs=6, exact=True)
    # rear body, fenders with lamps, the platform
    m.box((.76, .32, .66), RED, 'Glaze', (0, .78, -.45), bevel=.06, seg=3, colorfn=shade(-.16, .16, .72, 1.08))
    for s in (-1, 1):
        m.tube([(s * .62, .62 + math.sin(math.radians(a)) * .66, -.55 + math.cos(math.radians(a)) * .66) for a in range(20, 181, 16)], .19, RED, 'Paint', 10, flat=.13, exact=True, curve=1,
               colorfn=lambda c, b: mixc(mul(b, .75 + .35 * max(0, min(1, (c.y - .6) / .6))), hexc(MUD), .5 * max(0, min(1, (.75 - c.y) / .3))))
        m.tube([(s * .62 + s * .19, .62 + math.sin(math.radians(a)) * .67, -.55 + math.cos(math.radians(a)) * .67) for a in range(20, 181, 16)], .012, CHROME, 'Metal', 6, exact=True)
        m.lathe([(0, .02), (.04, .02), (.045, .0), (.04, -.02), (0, -.02)], 'ff9a30', 'Emit', matrix=Fr((s * .64, 1.24, -.6), pitch=90), seg=12, exact=True)
        m.box((.2, .03, .3), IRON, 'Metal', (s * .42, .52, .1), bevel=.008)
        for k in range(4): m.box((.18, .006, .02), '5a5a64', 'Metal', (s * .42, .538, -.03 + k * .08), bevel=0)
    # exhaust stack with a perforated heat shield and a flapping rain cap
    m.tube([(.22, 1.05, .8), (.22, 1.7, .8)], .04, IRON, 'Metal', 12, exact=True, colorfn=lambda c, b: mixc(b, hexc('2a2220'), max(0, (c.y - 1.4) / .3)))
    m.tube([(.22, 1.6, .8), (.22, 1.72, .8)], .045, CHROME, 'Metal', 12, exact=True)
    m.tube([(.22, 1.18, .8), (.22, 1.46, .8)], .052, CHROME, 'Metal', 14, exact=True)
    for k in range(4):
        for j in range(3): m.cyl(.008, .004, '2a2a30', 'Metal', matrix=Fr((.22, 1.24 + k * .06, .8), yaw=-50 + j * 50) @ Fr((0, 0, .0525), pitch=90), seg=6)
    for y in (1.19, 1.45): clamp(m, Fr((.22, y, .8)), .052, '8a929e', .014)
    m.box((.1, .01, .1), IRON, 'Metal', (.22, 1.73, .82), (-25, 0, 0), bevel=.003)
    # dash: gauges, key, warning lamps and a sticker the rider sees every time they climb on
    m.box((.5, .3, .08), '2a2a30', 'Plastic', (0, 1.08, .02), (-30, 0, 0), bevel=.03, seg=2)
    D = Fr((0, 1.08, .02), pitch=-30) @ Fr((0, 0, -.041)) @ Fr(yaw=180)
    for x, a in ((-.12, 30), (.12, -50)): gauge(m, D @ Fr((x, .02, 0)), .045, a=a)
    for k, c_ in enumerate(('3ae06a', 'f2c230', 'e0403a')): sph(m, .011, c_, 'Emit', D @ Fr((-.04 + k * .04, .1, .004), scale=(1, 1, .5)), 10)
    m.cyl(.016, .012, CHROME, 'Metal', matrix=D @ Fr((.0, -.04, .006), pitch=90), seg=12)
    m.box((.008, .03, .004), BRASS, 'Metal', matrix=D @ Fr((.0, -.055, .014), roll=20), bevel=.001)
    sticker(m, D @ Fr((0, -.105, 0)), .16, .04, YEL, None, d=.002)
    for k in range(5): m.box((.012, .03, .001), DARK, 'Paint', matrix=D @ Fr((-.05 + k * .025, -.105, .0022), roll=30), bevel=0)
    # steering column with a rubber boot, wheel with spokes and a beet horn cap
    m.tube([(0, 1.08, -.02), (0, 1.3, -.14)], .02, IRON, 'Metal', 10, exact=True)
    m.lathe([(.04, 0), (.044, .02), (.034, .04), (.04, .06), (.03, .08), (.034, .1), (.024, .12)], '1a1a20', 'Rubber', matrix=axisM((0, 1.08, -.02), (0, .22, -.12)), seg=12, exact=True)
    W = Fr((0, 1.32, -.15), pitch=-55)
    m.torus(.17, .019, '1a1a20', 'Rubber', matrix=W, seg=28, rs=6, exact=True)
    for k in range(3): m.tube([W @ Vector((0, 0, 0)), W @ Vector((math.cos(k * 2.09 + 1.57) * .09, -.012, math.sin(k * 2.09 + 1.57) * .09)), W @ Vector((math.cos(k * 2.09 + 1.57) * .16, 0, math.sin(k * 2.09 + 1.57) * .16))], .011, CHROME, 'Metal', 8, exact=True, curve=2)
    m.lathe([(0, .03), (.035, .028), (.045, .012), (.045, 0), (0, 0)], 'a3205a', 'Glaze', matrix=W, seg=16, exact=True)
    for x in (-.32, .32): m.lathe([(.011, -.112), (.012, 0), (.014, .02), (.02, .1), (.026, .11), (0, .12)], 'e0403a' if x > 0 else '2a2a30', 'Plastic', matrix=Fr((x * .9, 1.04, -.2), roll=-x * 50), seg=10, exact=True)
    # rear plate, tool box, tow hitch
    m.box((.3, .02, .14), YEL, 'Plastic', (0, .78, -.79), bevel=.006)
    for k in range(3): m.box((.04, .07, .004), '1a1a20', 'Paint', (-.06 + k * .06, .78, -.80), bevel=0)
    m.box((.36, .14, .16), '2a5ad8', 'Metal', (0, 1.02, -.86), bevel=.015, seg=2, colorfn=shade(-.07, .07, .75, 1.1))
    m.tube([(-.08, 1.09, -.86), (-.08, 1.12, -.86), (.08, 1.12, -.86), (.08, 1.09, -.86)], .008, CHROME, 'Metal', 6, exact=True, curve=2)
    for s in (-1, 1): m.box((.04, .04, .02), CHROME, 'Metal', (s * .12, 1.04, -.945), bevel=.005)
    m.tube([(0, .45, -.78), (0, .45, -.95)], .03, IRON, 'Metal', 10, exact=True); m.torus(.05, .012, IRON, 'Metal', (0, .45, -.98), seg=14, rs=5, exact=True)
    for s in (-1, 1): m.box((.16, .025, .12), IRON, 'Metal', (s * .36, .38, -.05), bevel=.006, colorfn=lambda c, b: mixc(b, (0, 0, 0), .2) if math.sin(c.z * 200) > .5 else b)
    st = m.part('Seat', (0, 1.0, -.5))
    st.tube([(0, .93, -.5), (0, 1.02, -.5)], .03, IRON, 'Metal', 10, exact=True)
    helix(st, (0, .94, -.5), (0, 1.01, -.5), .045, .007, 4, CHROME, rs=5)
    st.lathe([(0, .0), (.2, .0), (.23, .02), (.24, .08), (.22, .09), (.19, .04), (0, .035)], YEL, 'Plastic', (0, 1.02, -.52), seg=24, exact=True, scale=(1, 1, .95), colorfn=lambda c, b: mul(b, .8 + .25 * min(1, c.y / .08)))
    st.lathe([(.18, .0), (.2, .02), (.19, .045), (0, .05)], 'e8b828', 'Cloth', (0, 1.06, -.52), seg=24, exact=True, scale=(1, 1, .95))
    stitches(st, [(math.cos(t / 24 * math.tau) * .19, 1.085, -.52 + math.sin(t / 24 * math.tau) * .18) for t in range(25)], 'a87a18', every=.045, size=(.004, .004, .016))
    st.box((.38, .25, .04), YEL, 'Plastic', (0, 1.17, -.71), (-12, 0, 0), bevel=.018, seg=2)
    st.box((.32, .19, .03), 'e8b828', 'Cloth', (0, 1.18, -.69), (-12, 0, 0), bevel=.012, seg=2)
    for x in (-.08, .08): sph(st, .012, CHROME, 'Metal', pos=(x, 1.07, -.45), seg=8)


def drone2():
    """RobotDrone: the robot chassis on four rotors, a flying collector."""
    from chars import Fr, sph
    m = bot('RobotDrone', '8a4ad8', 'f2c230', 'f2c230', wheels=False, prop=False, arms='RobotCollector', lite=True)
    m.box((.4, .06, .34), '4b515b', 'Metal', (0, .29, 0), bevel=.02)
    for s in (-1, 1):
        for z in (-.13, .13): m.tube([(s * .14, .29, z), (s * .2, .14, z * 1.2), (s * .22, .06, z * 1.3)], .016, STEELD, 'Metal', 8, exact=True, curve=2)
        m.tube([(s * .22, .05, -.26), (s * .22, .045, .26), (s * .22, .07, .34)], .02, 'f2c230', 'Plastic', 8, exact=True, curve=2)
    for i, (sx, sz) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        a, b = Vector((sx * .25, .82, sz * .2)), Vector((sx * .56, .86, sz * .5))
        m.tube([a, a.lerp(b, .5) + Vector((0, .03, 0)), b], [.03, .024, .024], STEELD, 'Metal', 8, exact=True, curve=2)
        m.lathe([(0, -.05), (.05, -.05), (.055, -.04), (.055, .03), (.045, .05), (0, .05)], '8a4ad8', 'Plastic', b, seg=14, exact=True)
        m.torus(.3, .012, CREAM, 'Plastic', b + Vector((0, .07, 0)), seg=32, rs=5, exact=True)
        for k in range(3):
            q = Fr(tuple(b + Vector((0, .07, 0)))) @ Vector((math.cos(k * 2.09 + .5) * .3, -.0, math.sin(k * 2.09 + .5) * .3))
            m.beam(b + Vector((0, .02, 0)), q, .006, CREAM, 'Plastic', seg=6)
        sph(m, .012, ('3ae06a', 'e0403a')[sz < 0], 'Emit', pos=tuple(b + Vector((0, -.05, 0))), seg=8)
        r = m.part(f'Rotor{i}', tuple(b + Vector((0, .075, 0))))
        r.lathe([(.022, 0), (.026, .02), (.012, .04), (0, .042)], BRASS, 'Metal', tuple(b + Vector((0, .055, 0))), seg=12, exact=True)
        for k in (-1, 1):
            r.tube([b + Vector((k * .02, .085, 0)), b + Vector((k * .12, .087, 0)), b + Vector((k * .27, .088, 0))], [.02, .03, .012], 'ee8430', 'Plastic', 10, flat=.16, exact=True, curve=2,
                   colorfn=lambda c, bb, B=b: hexc(CREAM) if abs(c.x - B.x) > .22 else bb)


def sequel():
    for f in (zaphoe, gustfan, scythe, lasso, magnet, watercannon, molebot, boombox, tornadojar, pogo, tractor, thunderrod, tornado, drone2): f()
    m = Model('Mole', 'Tools', aodist=.2); mole(m)


if __name__ == '__main__':
    reset(); tools(); robots(); sequel()
    finish_all(os.path.join(ROOT, 'blender', 'tools.blend'), sys.argv[-1] if sys.argv[-1].endswith('.png') else None)
