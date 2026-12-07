"""Collectables and pickups: the Mayor's 30 bobbleheads, postcards, tapes, seeds, volt cells, juice boxes, buried
treasure, picnics, the snow goat. Everything lands in Models/Collect, pivot on the ground, facing +Z.

Bobbleheads have a `Head` part on a spring (pivot at the top of the spring): wobble it."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *
import beets, chars, tools
from chars import Fr, sph, bent, stitches, polar, Body, grad, eye, mouth, blush, boot, leg, arm, tuft, leaf2, flower

GOLD, BRASS, STEEL, STEELD, DARK, CREAM, WOOD, WOODD = 'f2c230', 'e0a93e', 'b4bcc7', '4b515b', '2b2d35', 'f3e6c9', 'b07a45', '6e4526'


# ---------------------------------------------------------------- moving geometry between parts
def absorb(dst, src, M, keep=None):
    """Copy src's geometry (colours, uvs, materials) into dst through matrix M. keep(face) filters faces."""
    vm = {}
    for v in src.bm.verts: vm[v] = dst.bm.verts.new(M @ v.co)
    flip = M.to_3x3().determinant() < 0
    for f in src.bm.faces:
        if keep and not keep(f): continue
        vs = [vm[v] for v in f.verts]
        ls = list(f.loops)
        if flip: vs, ls = vs[::-1], ls[::-1]
        try: nf = dst.bm.faces.new(vs)
        except ValueError: continue
        nf.material_index = dst._mat(src.mats[f.material_index])
        nf.smooth = f.smooth
        for nl, l in zip(nf.loops, ls):
            nl[dst.col] = l[src.col]
            nl[dst.uv] = l[src.uv]
    loose = [v for v in vm.values() if not v.link_faces]
    if loose: bmesh.ops.delete(dst.bm, geom=loose, context='VERTS')


def _collapse(p, tris):
    n = sum(len(f.verts) - 2 for f in p.bm.faces)
    if n <= tris: return
    me = bpy.data.meshes.new('d')
    p.bm.to_mesh(me)
    ob = bpy.data.objects.new('d', me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = tris / n
    bpy.context.view_layer.update()
    ev = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    p.bm.clear(); p.bm.from_mesh(ev)
    p.col = p.bm.loops.layers.color.get('Col') or p.bm.loops.layers.color.new('Col')
    p.uv = p.bm.loops.layers.uv.get('UVMap') or p.bm.loops.layers.uv.new('UVMap')
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.meshes.remove(ev)


def decimate(p, tris, protect=('Glaze', 'Emit', 'Eye', 'Iris', 'Catch')):
    """Collapse a part to about `tris` triangles, keeping vertex colours. Faces in `protect` materials (eyes, glints)
    are collapsed separately and gently, so faces stay readable, unless they make up most of the part."""
    n = sum(len(f.verts) - 2 for f in p.bm.faces)
    if n <= tris: return
    keep = {i for i, m_ in enumerate(p.mats) if m_ in protect}
    pn = sum(len(f.verts) - 2 for f in p.bm.faces if f.material_index in keep)
    if not keep or pn > n * .35 or pn > tris * .6:
        return _collapse(p, tris)
    a, b = Part('t'), Part('t')
    absorb(a, p, Matrix(), lambda f: f.material_index in keep)
    absorb(b, p, Matrix(), lambda f: f.material_index not in keep)
    _collapse(b, max(150, tris - pn))
    p.bm.clear()
    p.col = p.bm.loops.layers.color.get('Col') or p.bm.loops.layers.color.new('Col')
    p.uv = p.bm.loops.layers.uv.get('UVMap') or p.bm.loops.layers.uv.new('UVMap')
    absorb(p, a, Matrix()); absorb(p, b, Matrix())
    a.bm.free(); b.bm.free()


def islands(bm):
    seen, out = set(), []
    for f0 in bm.faces:
        if f0 in seen: continue
        isl, st = [], [f0]
        seen.add(f0)
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        out.append(isl)
    return out


def cull(p, size):
    """Drop loose bits smaller than `size` across: at bobble scale stitches, rivets and buttons are under a pixel on
    the shelf, and the collapse turned them into shards (lane L1)."""
    bad = []
    for isl in islands(p.bm):
        vs = [v.co for f in isl for v in f.verts]
        lo = Vector(tuple(min(c[i] for c in vs) for i in range(3)))
        hi = Vector(tuple(max(c[i] for c in vs) for i in range(3)))
        if (hi - lo).length < size: bad += isl
    if bad: bmesh.ops.delete(p.bm, geom=bad, context='FACES')


def mend(p):
    """After a collapse: turn round any closed island the collapse left inside out (lane L1: a folded earflap on
    Bobble_Sven came out as an inverted wedge)."""
    flip = []
    for isl in islands(p.bm):
        if len(isl) < 4 or any(len(e.link_faces) != 2 for f in isl for e in f.edges): continue
        if sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) for f in isl for i in range(1, len(f.verts) - 1)) < 0: flip += isl
    if flip: bmesh.ops.reverse_faces(p.bm, faces=flip, flip_multires=False)


def take(fn):
    """Build a model with someone else's builder and keep it out of the export list."""
    before = len(Model.all)
    r = fn()
    got = Model.all[before:]
    del Model.all[before:]
    return got


def free(models):
    for m in models:
        for p in m.parts: p.bm.free()


# ---------------------------------------------------------------- bobbleheads
def base(m, plate='e0a93e', wood='5a3420'):
    """Turned, lacquered wooden plinth: dark felt foot, a cove, a gold bead, a soft top edge catching the light, a brass name plate."""
    lo, hi = hexc('2e1a10'), mixc(hexc(wood), (1, 1, 1), .12)
    grain = lambda c, b: mixc(mixc(lo, hi, max(0, min(1, c.y / .034)) ** .8), hexc('3a2214'), .25 * (.5 + .5 * math.sin(c.x * 260 + noise.noise(c * 40) * 3)))
    m.lathe([(0, 0), (.088, 0), (.094, .007), (.089, .015), (.094, .024), (.088, .033), (.078, .035), (0, .035)],
            wood, 'Wood', seg=20, exact=True, colorfn=grain)
    m.torus(.0905, .0032, GOLD, 'Metal', (0, .0155, 0), seg=20, rs=3, exact=True)
    bent(m, [(-.032, .0085), (.032, .0085), (.032, -.0085), (-.032, -.0085)], .003, plate, 'Metal', Fr((0, .025, .092), pitch=-4), R=.094, Rv=1e9, bevel=.001,
         colorfn=lambda v, b: mixc(hexc(plate), (1, 1, .9), .35 * max(0, v.y / .0085)))


def spring(m, y0, y1, r=.012):
    tools.helix(m, (0, y0, 0), (0, y1, 0), r, .0022, 4, 'd8dee6', rs=3, n=24)


BOBH = .36
CULL = .002        # lane L1: loose head/body bits smaller than this (bobble size) go before the collapse
FACE = ('Eye', 'Mou', 'Scr')   # parts kept whole, not collapsed


def bobble(name, src, stay=None, head_tris=2250, body_tris=220, lift=.03, hk=1.3, keep=None, top=None, pick=0, extra=None, protect=(), slots=()):
    """A sprung figurine made from another model. Parts named in `stay` (default: the root) stand on the base;
    everything else is the `Head`, scaled up by hk and sprung on top of them."""
    m = Model('Bobble_' + name, 'Collect', aodist=.06, angle=70)
    base(m)
    sm = src[pick]
    orig = set(sm.parts)
    if extra: extra(sm)
    stay = set(stay if stay is not None else (sm.parts[0].name,))
    low = [p for p in sm.parts if p.name in stay]
    high = [p for p in sm.parts if p.name not in stay]
    okf = (lambda f: keep(f)) if keep else None
    OK = lambda p: okf if p in orig else None
    ys = [v.co.y for p in sm.parts for f in p.bm.faces if not OK(p) or okf(f) for v in f.verts]
    lo, hi = min(ys), top or max(ys)
    hys = [v.co.y for p in high for f in p.bm.faces if not OK(p) or okf(f) for v in f.verts]
    hip = max(lo, min(hys))
    k = (BOBH - .034 - lift) / ((hip - lo) + hk * (hi - hip))
    hy = .034 + (hip - lo) * k
    h = m.part('Head', (0, hy + lift, 0))
    for mt in slots: h._mat(mt)     # material slot order to keep, when `extra` rebuilt something (L1)
    L = Matrix.Translation((0, .034 - lo * k, 0)) @ Matrix.Diagonal((k, k, k, 1))
    HM = Matrix.Translation((0, hy + lift, 0)) @ Matrix.Diagonal((k * hk,) * 3 + (1,)) @ Matrix.Translation((0, -hip, 0))
    face = [p for p in high if p.name[:3] in FACE]
    for p in high:
        if p not in face: absorb(h, p, HM, OK(p))
    fn = sum(len(f.verts) - 2 for p in face for f in p.bm.faces)
    cull(h, CULL)
    decimate(h, max(300, head_tris - fn), protect=protect)
    mend(h)
    for p in face: absorb(h, p, HM, OK(p))
    if low:
        t = Part('t')
        for p in low: absorb(t, p, L, OK(p))
        cull(t, CULL)
        decimate(t, body_tris)
        mend(t)
        absorb(m.parts[0], t, Matrix())
        t.bm.free()
    spring(m, hy - .012, hy + lift + .012, .013)
    free(src)
    return m


# ---------------------------------------------------------------- little creatures for the shelf
def goat(m=None, name='Goat'):
    """A round, fluffy snow goat about 0.8 m tall. `Head` turns and nods."""
    m = Model(name, 'Collect', aodist=.25, angle=70)
    lite0, chars.LITE = chars.LITE, min(chars.LITE, .75)
    wool = lambda c, b: mixc(b, col('e6e0d6'), .5 * max(0, noise.noise(c * 22)))
    m.blend([('ball', (0, .48, -.04), .24, (1, .9, 1.25)), ('ball', (0, .52, .16), .17), ('ball', (0, .5, -.24), .16)] +
            [('ball', (math.cos(k) * .2, .55 + math.sin(k * 2.7) * .08, math.sin(k) * .26 - .03), .1) for k in range(9)],
            'f6f3ec', 'Cloth', voxel=.012, smooth=2, tris=1800, colorfn=wool)   # L1: was .014/1200, read blocky
    for x in (-1, 1):
        for z in (-.2, .17):
            m.tube([(x * .1, .38, z), (x * .11, .2, z + .01), (x * .11, .035, z)], [.04, .03, .028], 'ece6dc', 'Paint', 8, exact=True, curve=1)   # L1: ended at the hoof rim, 5 mm clear of it
            m.lathe([(.034, .06), (.036, .02), (.03, 0), (0, 0)], '3a3038', 'Glaze', (x * .11, 0, z), seg=10, exact=True)
            m.torus(.032, .006, 'f6f3ec', 'Cloth', (x * .11, .07, z), seg=10, rs=3, exact=True)
    m.tube([(0, .58, -.36), (0, .64, -.42), (0, .62, -.46)], [.03, .03, .015], 'f6f3ec', 'Cloth', 6, exact=True)
    m.torus(.11, .016, 'c8342c', 'Cloth', matrix=Fr((0, .62, .26), pitch=60), seg=16, rs=4, exact=True)
    m.lathe([(.02, .0), (.04, -.01), (.045, -.05), (.035, -.065), (0, -.068)], GOLD, 'Metal', (0, .56, .35), seg=12, exact=True)
    h = m.part('Head', (0, .68, .3))
    H = Body([(0, .92), (.07, .915), (.11, .88), (.125, .82), (.12, .76), (.1, .71), (.075, .68), (0, .67)], sz=1.15, z=.36)
    H.mesh(h, 'f8f6f0', 'Paint', grad([(.67, 'efe6da'), (.8, 'faf8f2')]), 18)
    sph(h, .07, 'f4e4dc', 'Paint', pos=(0, .72, .47), scale=(1, .8, .9), seg=12)
    for s_ in (-1, 1):
        sph(h, .012, '6a3a40', 'Paint', pos=(s_ * .028, .73, .53), scale=(1, .7, .5), seg=6, rings=3)
        eye(m, h, 'EyeL' if s_ < 0 else 'EyeR', H.at(.82, s_ * 42, aim=.55), .036, '7a5a2a')
        h.tube([(s_ * .07, .88, .36), (s_ * .13, .93, .32), (s_ * .17, .9, .25), (s_ * .15, .84, .24)], [.022, .019, .014, .006], 'c8b89a', 'Glaze', 7, exact=True, curve=3, colorfn=lambda c, b: mixc(b, col('8a7a60'), .4 * (.5 + .5 * math.sin(c.y * 300))))
        h.tube([(s_ * .1, .84, .33), (s_ * .19, .82, .3), (s_ * .23, .8, .28)], [.022, .026, .006], 'f4ece4', 'Paint', 7, flat=.4, exact=True, curve=2)
        sph(h, .015, 'f0b0b8', 'Paint', pos=(s_ * .175, .815, .302), scale=(1, .5, .3), seg=6, rings=3)
    h.blend([('limb', [(0, .7, .44), (0, .63, .44), (0, .58, .42)], [.035, .025, .008])], 'f4f0e8', 'Cloth', voxel=.006, tris=120)
    mouth(m, h, Fr((0, .675, .505), pitch=20), .045, .018, .1, .3, teeth=False)
    tuft(h, (0, .9, .33), 0, .1, .05, 'c0d8a0', '6a9a4a', 'a8d070')
    h.blend([('ball', (0, .92, .36), .05, (1.2, .6, 1))] + [('ball', (math.cos(k * 2) * .04, .93, .36 + math.sin(k * 2) * .03), .03) for k in range(4)], 'faf8f2', 'Cloth', voxel=.008, tris=150, colorfn=wool)
    chars.LITE = lite0
    return chars.flat(m)


def mini_mandrake():
    m = Model('_mand', 'Collect')
    B = Body([(0, .62), (.08, .6), (.14, .55), (.16, .48), (.15, .4), (.12, .33), (.07, .28), (0, .26)])
    hd = m.part('Head', (0, .3, 0))
    B.mesh(hd, 'a3205a', 'Paint', chars.beetskin(1.1, .48, .14), 16)
    beets.greens(hd, 6, 0, .32, .15, 7, (0, .6, 0), 5, 'Leafy', .9)
    for s_ in (-1, 1):
        eye(m, hd, 'EyeL' if s_ < 0 else 'EyeR', B.at(.49, s_ * 22, aim=.5), .04, '3a0a1e', look=(0, .3))
        hd.tube([B.at(.54, s_ * 22, out=.004, aim=.5) @ Vector(q) for q in ((-.03 * s_, .012, 0), (0, 0, 0), (.03 * s_, -.012, 0))], .006, '3a0a1e', 'Paint', 5, exact=True)
    mouth(m, hd, B.at(.42, 0, out=.002), .07, .07, .16, -.1, teeth=False)
    for s_ in (-1, 1):
        leg(m, (s_ * .05, .3, 0), (s_ * .07, .06, .02), .03, '8a1a48')
        sph(m, .035, '7a1240', 'Paint', pos=(s_ * .07, .035, .04), scale=(1, .7, 1.4), seg=10)
        arm(m, hd, 'ArmL' if s_ < 0 else 'ArmR', [(s_ * .14, .42, 0), (s_ * .24, .52, .02), (s_ * .28, .64, .03)], [.025, .02, .018], 'a8285a', mitt=.028)
    return m


def boom_beet():
    m = Model('_boom', 'Collect')
    hot = lambda c, b: mixc(mixc(col('2b0b16'), col('6b1230'), .5 + noise.noise(c * 14)), col('b8401e'), max(0, min(1, (.15 - c.y) / .25)) * .5)
    B = Body([(0, .52), (.1, .5), (.19, .44), (.22, .34), (.2, .22), (.14, .12), (.06, .05), (0, .0)])
    hd = m.part('Head', (0, .02, 0))
    B.mesh(hd, '4a0a1e', 'Glaze', hot, 20)
    r = random.Random(4)
    for i in range(6):
        a = 40 + i * 52
        hd.tube([B.at(.45 - j * .07, a + r.uniform(-8, 8), out=.002) @ Vector((0, 0, 0)) for j in range(5)], [.004, .008, .01, .008, .003], 'ff8a1e', 'Emit', 5, exact=True, vary=0)
    hd.cyl(.035, .05, '4a4d57', 'Metal', (0, .53, 0), seg=10)
    hd.tube([(0, .55, 0), (.02, .6, .01), (-.02, .66, .02), (.03, .71, 0)], .011, 'd8c49a', 'Cloth', 6, curve=2, exact=True)
    sph(hd, .025, 'ffe27a', 'Emit', pos=(.03, .73, 0))
    for k in range(5): a = k * 1.25; hd.tube([(.03 + math.cos(a) * .02, .73, math.sin(a) * .02), (.03 + math.cos(a) * .055, .745 + .02 * (k % 2), math.sin(a) * .055)], [.007, .001], 'ffb33a', 'Emit', 4, exact=True, vary=0)
    for s_ in (-1, 1):
        eye(m, hd, 'EyeL' if s_ < 0 else 'EyeR', B.at(.35, s_ * 22, aim=.5), .05, 'e03020')
        hd.tube([B.at(.42, s_ * 22, out=.006, aim=.5) @ Vector(q) for q in ((-.035 * s_, .02, 0), (0, .005, 0), (.035 * s_, -.012, 0))], .008, '1a0610', 'Paint', 5, exact=True)
    mouth(m, hd, B.at(.25, 0, out=.002), .1, .035, .2, -.25, tongue=False)
    return m


def scarecrow():
    m = Model('_scare', 'Collect')
    m.tube([(0, 0, 0), (0, .8, 0)], .025, '8a5a30', 'Wood', 8, exact=True, grain=1)
    hd = m.part('Head', (0, .5, 0))
    plaid = lambda c, b: mixc(b, col('2a3a6a'), .5 if (math.sin(c.x * 60) > .6 or math.sin(c.y * 60) > .6) else 0)
    hd.blend([('ball', (0, .58, 0), .12, (1.2, 1, .8)), ('limb', [(-.28, .64, 0), (0, .66, 0), (.28, .64, 0)], [.05, .06, .05])], 'c83a2a', 'Cloth', voxel=.012, tris=500, colorfn=plaid)
    for s_ in (-1, 1):
        for k in range(4): hd.tube([(s_ * .3, .64, 0), (s_ * (.36 + k * .01), .6 + k * .025, (k - 1.5) * .02)], [.008, .002], 'e6c062', 'Hay', 4, exact=True)
    S = Body([(0, .98), (.09, .96), (.13, .9), (.13, .8), (.1, .74), (0, .72)])
    S.mesh(hd, 'd8c08a', 'Cloth', lambda c, b: mixc(b, col('a88a5a'), .4 * max(0, noise.noise(c * 30))), 16)
    hd.tube([S.at(.75, a, out=.004) @ Vector((0, 0, 0)) for a in range(0, 360, 20)], .012, 'a8843a', 'Cloth', 4, exact=True, closed=True)
    for s_ in (-1, 1):
        F = S.at(.87, s_ * 25, out=.004, aim=.5)
        hd.lathe([(0, .004), (.022, .004), (.024, 0), (0, 0)], '2a2a34', 'Plastic', matrix=F @ Fr(pitch=90), seg=10, exact=True)
        for q in ((-.008, -.008), (.008, .008)): hd.box((.02, .003, .003), 'f4efe2', 'Cloth', matrix=F @ Fr((0, 0, .006), roll=45 * (1 if q[0] < 0 else -1)), bevel=0)
    m_ = m.part('Mouth', S.at(.8, 0).translation, hd)
    stitches(m_, [S.at(.8 + .01 * math.cos(math.radians(a * 3)), a, out=.002) @ Vector((0, 0, 0)) for a in range(-35, 36, 7)], '3a2a20', .012, (.004, .004, .012))
    # lane L1: the brim's return (.13, .014) -> (0, .01) cut back through the crown, so the profile crossed itself and the
    # hat came out inside out (rendered hollow). Brim top then underside, same crown, same extent
    hd.lathe([(0, .1), (.07, .095), (.1, .07), (.11, .02), (.13, .014), (.21, .006), (.2, .0), (.12, .004), (0, .004)], 'e6bb62', 'Hay', (0, .94, 0), (-6, 0, 5), seg=18, exact=True)
    hd.lathe([(.111, .012), (.114, .014), (.113, .036), (.105, .04)], 'b5342c', 'Cloth', (0, .94, 0), (-6, 0, 5), seg=18, exact=True)
    return m


def bee():
    m = Model('_bee', 'Collect')
    m.tube([(0, 0, 0), (0, .3, 0)], .01, '6e4526', 'Wood', 6, exact=True)
    hd = m.part('Head', (0, .3, 0))
    stripes = lambda c, b: col('2a2228') if math.sin((c.z + .05) * 52) > .3 and c.z < .1 else b
    hd.blend([('ball', (0, .5, -.06), .17, (1, .95, 1.15)), ('ball', (0, .55, .12), .13)], 'f2c230', 'Paint', voxel=.012, tris=700, colorfn=stripes)
    hd.lathe([(0, 0), (.03, .01), (0, .07)], '2a2228', 'Glaze', (0, .48, -.24), (-95, 0, 0), seg=8, exact=True)
    for s_ in (-1, 1):
        sph(hd, .15, 'e8f6ff', 'Glass', Fr((s_ * .14, .68, -.08), yaw=s_ * 20, roll=s_ * 40, scale=(1, .22, .6)), 12)
        hd.tube([(s_ * .04, .66, .18), (s_ * .07, .78, .2), (s_ * .1, .82, .18)], .006, '2a2228', 'Paint', 5, exact=True, curve=2)
        sph(hd, .018, '2a2228', 'Glaze', pos=(s_ * .1, .825, .18), seg=8)
    B = Body([(0, .68), (.08, .665), (.12, .62), (.13, .55), (.12, .48), (.08, .43), (0, .42)], z=.12)
    for s_ in (-1, 1): eye(m, hd, 'EyeL' if s_ < 0 else 'EyeR', B.at(.57, s_ * 24, aim=.5), .04, '3a2a1e')
    mouth(m, hd, B.at(.5, 0, out=.002), .05, .025, .13, .3)
    return m


def snowbeet():
    m = Model('_snow', 'Collect')
    snow = lambda c, b: mixc(b, col('c8dcf0'), .35 * max(0, noise.noise(c * 14)))
    m.blend([('ball', (0, .16, 0), .16, (1, .9, 1))], 'f6f8fc', 'Paint', voxel=.012, tris=500, colorfn=snow)
    hd = m.part('Head', (0, .28, 0))
    B = Body([(0, .52), (.07, .51), (.11, .48), (.125, .41), (.11, .34), (.07, .3), (0, .29)])
    B.mesh(hd, 'f6f8fc', 'Paint', snow, 18)
    beets.bulb(hd, 10, pos=tuple(B.at(.4, 0, out=-.01).translation + Vector((0, 0, .01))), rot=(-95, 0, 0), scale=(.22, .3, .22), mat='Paint', exact=True)
    for s_ in (-1, 1):
        eye(m, hd, 'EyeL' if s_ < 0 else 'EyeR', B.at(.44, s_ * 24, aim=.5), .028, '1a1a24')
        hd.tube([(s_ * .1, .2, 0), (s_ * .2, .28, .02), (s_ * .26, .34, 0)], [.008, .006, .003], '6e4526', 'Wood', 5, exact=True)
    for k in range(5): sph(hd, .007, '1a1a24', 'Glaze', B.at(.36 - .006 * (k - 2) ** 2, (k - 2) * 9, out=.002) @ Fr(scale=(1, 1, .5)), 6, 3)
    B.ring(hd, .3, 'c8303a', 'Cloth', .018, 1.2, .0, rs=5, colorfn=lambda c, b: col('f4f0e6') if abs(c.y - .3) < .006 else b)
    hd.tube([B.at(.3, 30, out=.03) @ Vector((0, 0, 0)), B.at(.22, 34, out=.04) @ Vector((0, 0, 0)), B.at(.16, 36, out=.05) @ Vector((0, 0, 0))], .02, 'c8303a', 'Cloth', 5, flat=.4, exact=True)
    tuft(hd, (0, .51, 0), 4, .14, .07, 'c21f5c', '21691f', '7cc83c', seed=4, spread=.4)
    return m


def beet_in_boots():
    m = Model('_boots', 'Collect')
    B = Body([(0, .66), (.08, .655), (.16, .62), (.215, .55), (.235, .46), (.225, .37), (.18, .29), (.1, .24), (0, .22)])
    hd = m.part('Head', (0, .26, 0))
    B.mesh(hd, 'c23a6b', 'Paint', chars.beetskin(1.55, .52), 20)
    tuft(hd, (0, .65, 0), 6, .3, .14, 'c21f5c', '21691f', '7cc83c', seed=8, spread=.5)
    for s_ in (-1, 1):
        eye(m, hd, 'EyeL' if s_ < 0 else 'EyeR', B.at(.48, s_ * 20, aim=.5), .055, '2a6a3a', look=(0, .2))
        blush(hd, B.at(.4, s_ * 33, aim=.6), .025)
        leg(m, (s_ * .07, .28, 0), (s_ * .09, .12, .01), .04, '7a1240')
        boot(m, s_ * .095, '8a4a22', '2a1a12', None, None, toe='a86a3a', len_=.2, h=.18, w=.12, heel=.02)
        m.box((.05, .02, .012), GOLD, 'Metal', (s_ * .095, .12, .07), bevel=.004)
        m.lathe([(.058, 0), (.066, .03), (.064, .05)], 'a86a3a', 'Cloth', (s_ * .095, .15, -.01), seg=12, exact=True)
        arm(m, hd, 'ArmL' if s_ < 0 else 'ArmR', [(s_ * .2, .44, 0), (s_ * .27, .36, .04), (s_ * .27, .28, .1)], [.03, .025, .024], 'c23a6b', mitt=.036)
    mouth(m, hd, B.at(.4, 0, out=.002), .09, .05, .23, .35)
    return m


EYES = [Vector((s_ * .052 * 1.12, .19, .134)) for s_ in (-1, 1)]


def figkeep(f):
    """Drop the old figurine's base and its heavy icosphere eyes (new light ones go in their place)."""
    c = f.calc_center_median()
    return c.y > .032 and all((c - e).length > .036 for e in EYES)


def figeyes(m):
    hd = m.parts[0]
    for e, nm in zip(EYES, ('EyeL', 'EyeR')):
        s_ = 1 if e.x > 0 else -1
        eye(m, hd, nm, Fr(e + Vector((0, 0, -.004)), yaw=s_ * 18), .03, '1a0f1e')


def glass(f):
    return f.parts[0].mats.index('Glass') if 'Glass' in f.parts[0].mats else -1


def helmet(m):
    """The Astronaut's bubble, rebuilt as a light UV sphere and kept out of the collapse: the old one was a 5,120-tri
    icosphere that figkeep holed in front of the eyes and the collapse crumpled (lane L1)."""
    figeyes(m)
    p = m.parts[0]
    gi = glass(m)
    old = [f for f in p.bm.faces if f.material_index == gi]
    bmesh.ops.delete(p.bm, geom=old, context='FACES')
    sph(p, .172, 'dff2fa', 'Glass', pos=(0, .205, 0), seg=24, rings=12)


# the old tops: Tilly's hat dots floated 9 mm proud and set her bobble's scale; keep that scale and the Head pivot
TOP = {'Tilly': .916}


def build_bobbles():
    import tools as T
    chars.LITE = .8      # lane L1: was .6; with the larger head budget the heads lose their facets and shards
    for nm, fn in (('Trix', chars.trix), ('Mayor', chars.mayor), ('Tilly', chars.tilly), ('Professor', chars.prof),
                   ('Captain', chars.captain), ('Sven', chars.sven), ('Dusty', chars.dusty), ('DJShallot', chars.dj)):
        bobble(nm, take(fn), top=TOP.get(nm))
    bobble('MotherMandrake', take(chars.mother), hk=1.15)
    for nm, fn, stay in (('Bolt', chars.bolt, ('Wheel0', 'Wheel1', 'Wheel2', 'Wheel3')),
                         ('Plucker', lambda: T.bot('RobotPlucker', 'e06a2c', '8a3018', 'ffd27a', lite=True), ('Wheel0', 'Wheel1', 'Wheel2', 'Wheel3', 'Propeller')),
                         ('Collector', lambda: T.bot('RobotCollector', '2f7db4', 'e8b040', 'e8b040', lite=True), ('Wheel0', 'Wheel1', 'Wheel2', 'Wheel3', 'Propeller')),
                         ('Hauler', lambda: T.bot('RobotHauler', '78a83e', 'f3e6c9', 'f3e6c9', lite=True), ('Wheel0', 'Wheel1', 'Wheel2', 'Wheel3', 'Propeller'))):
        src = take(fn)
        for p in src[0].parts:
            if p.name == 'Propeller': p.bm.clear()
        bobble(nm, src, stay=stay, hk=1.15, head_tris=950, body_tris=380)
    bobble('Drone', take(T.drone2), stay=(), hk=1.0, head_tris=1000)
    chars.LITE = .6      # the goat's own fleece and face at .75 collapse into overlapping shells (87 z-fight pairs)
    bobble('Goat', take(goat), stay=(), hk=1.0, head_tris=1700)
    chars.LITE = .8
    bobble('Mandrake', take(mini_mandrake))
    bobble('BoomBeet', take(boom_beet), stay=())
    bobble('Scarecrow', take(scarecrow))
    bobble('Bee', take(bee))
    bobble('Snowbeet', take(snowbeet))
    bobble('BeetInBoots', take(beet_in_boots))
    figs = take(beets.figurines)
    for nm, fig in (('Chef', 'Chef'), ('Cactus', 'Cactus'), ('Pirate', 'Pirate'), ('Viking', 'Viking'), ('Ninja', 'Ninja'), ('Wizard', 'Wizard'),
                    ('Astronaut', 'Astronaut'), ('King', 'King'), ('GoldenBeet', 'Golden')):
        f = next(q for q in figs if q.name == 'Fig_' + fig)
        if nm == 'Astronaut': bobble(nm, [f], stay=(), hk=1.0, keep=lambda q: figkeep(q) or q.material_index == glass(f), head_tris=1700, extra=helmet, protect=('Glass',), slots=('Paint', 'Glaze', 'Glass', 'Metal', 'Emit'))
        else: bobble(nm, [f], stay=(), hk=1.0, keep=figkeep, head_tris=1700, extra=figeyes)
        figs.remove(f)
    free(figs)
    chars.LITE = 1.0


# ---------------------------------------------------------------- pickups
def star(r, ri, n=4, rot=0):
    return [(math.cos(t) * (r if i % 2 == 0 else ri), math.sin(t) * (r if i % 2 == 0 else ri)) for i, t in enumerate([j / (2 * n) * math.tau + rot for j in range(2 * n)])]


def sparkle(m, pos, r, c='fff4b0'):
    """A 3D twinkle: three crossed four-point stars so it reads from any side."""
    for rot in ((0, 0, 0), (0, 90, 0), (90, 0, 0)):
        m.prism(star(r, r * .22), r * .06, c, 'Emit', pos, rot, vary=0)


def grid(p, w, h, nx, ny, fn, colfn, mat='Paint', M=None, thick=0.0):
    """A w*h sheet in XY, nx*ny cells, z = fn(x, y); vertex colour colfn(x, y). Optional back face."""
    b = bmesh.new()
    vs = [[b.verts.new((-w / 2 + w * i / nx, -h / 2 + h * j / ny, 0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for row in vs:
        for v in row: v.co.z = fn(v.co.x, v.co.y)
    for j in range(ny):
        for i in range(nx): b.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    if thick: bmesh.ops.solidify(b, geom=b.faces[:], thickness=thick)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    return p.add(b, 'ffffff', mat, matrix=M if M is not None else Matrix(), colorfn=lambda c, k: colfn(c.x, c.y, c.z), vary=0, smooth=False)


def postcard():
    m = Model('Postcard', 'Collect', aodist=.05)
    W, H = .16, .105
    # lane L1: the picture was a stack of layers 0.2-0.4 mm apart (sky on card, three hills on each other, sun and birds on
    # the sky) and flickered. Now the sky is a print 1.3 mm thick on the card, the hills are three strips side by side
    # that never overlap, 1.1 mm over the sky, and the sun and birds sit beside them at that height. Same outer size.
    m.box((W, H, .0011), 'fbf6e8', 'Paint', (0, 0, -.00065), bevel=.0004)
    F = Fr((0, 0, .001))
    sky = lambda x, y, z: mixc(hexc('ffb870'), hexc('6ac0f0'), max(0, min(1, (y / H + .5 - .35) * 1.8)))
    grid(m, W * .9, H * .86, 1, 6, lambda x, y: .0002, sky, 'Paint', F, thick=.0013)   # a print glued on, down to the card
    P = F @ Fr((0, 0, .00115))
    m.cyl(.011, .0003, 'ffe066', 'Emit', matrix=P @ Fr((-.045, .025, 0), pitch=90), seg=14)
    hills = (('8ac85a', -.01, 9, 0), ('5a9a3a', -.022, 6, 2), ('3a7a2a', -.034, 11, 4))
    tops = [[(-W * .45 + W * .9 * i / 16, y0 + .008 * math.sin(i / 16 * f + ph)) for i in range(17)] for _, y0, f, ph in hills]
    for k in (1, 0):    # a hill further back always shows at least 1.5 mm over the one in front of it
        tops[k] = [(x, max(y, tops[k + 1][i][1] + .0015)) for i, (x, y) in enumerate(tops[k])]
    for k, (c, *_r) in enumerate(hills):   # each band a strip of quads: as one concave n-gon it fanned over itself
        low = tops[k + 1] if k < 2 else [(x, -H * .43) for x, _ in tops[k]]
        vs = [tuple(F @ Vector((x, y, .0013))) for x, y in low + tops[k]]
        m.poly(vs, [(i, i + 1, 18 + i, 17 + i) for i in range(16)], c, 'Paint', recalc=False, vary=0, smooth=False)
    B = F @ Fr((.035, -.005, .0024))
    m.prism([(math.sin(t) * .016 * (1 - .5 * max(0, -math.cos(t))) * (1 if math.cos(t) < .9 else .6), -math.cos(t) * .016 - .006 * max(0, math.cos(t))) for t in [j / 16 * math.tau for j in range(16)]], .0004, 'a3205a', 'Paint', matrix=B, vary=0)
    lf = lambda a_, r_: (-math.sin(math.radians(a_)) * r_, .016 + math.cos(math.radians(a_)) * r_)   # three leaves as one outline: they overlapped
    m.prism([(-.003, .016), lf(30, .018), lf(15, .006), lf(0, .018), lf(-15, .006), lf(-30, .018), (.003, .016)], .0004, '5ab83a', 'Paint', matrix=B, vary=0)
    for k in range(3): m.prism([(-.004, 0), (0, .0015), (.004, 0), (0, -.0005)], .0003, '3a3a4a', 'Paint', matrix=P @ Fr((-.015 + k * .012, .03 + .004 * (k % 2), 0)), vary=0)
    S = Fr((0, 0, -.0011), yaw=180)
    # the back's lines and stamp sit on the card and stand 1.1 mm off it (they were 0.1-0.3 mm); still inside the old depth
    m.box((.002, .08, .0011), 'c8c0b0', 'Paint', matrix=S @ Fr((0, 0, .00065)), bevel=0)
    for k in range(4): m.box((.06, .0025, .0011), '5a6aa0', 'Paint', matrix=S @ Fr((.04, .02 - k * .012, .00065)), bevel=0)
    for k in range(3): m.box((.055, .002, .0011), '7a7a8a', 'Paint', matrix=S @ Fr((-.038, .0 - k * .014, .00065)), bevel=0)
    # the stamp: a red border round the cream face, side by side (they were stacked 0.2 mm apart), the star 1.1 mm proud
    St = S @ Fr((-.055, .03, .00065))
    m.box((.02, .024, .0011), 'f6e6c0', 'Paint', matrix=St, bevel=0)
    for x, y, w, h in ((0, .0135, .026, .003), (0, -.0135, .026, .003), (.0115, 0, .003, .024), (-.0115, 0, .003, .024)):
        m.box((w, h, .0011), 'd8342c', 'Paint', matrix=St @ Fr((x, y, 0)), bevel=0)
    m.prism(star(.007, .003, 5), .0002, 'a3205a', 'Paint', matrix=S @ Fr((-.055, .03, .0013)), vary=0)   # 0.2 mm proud: 1.1 would make the card deeper
    m.torus(.013, .0008, '3a3a5a', 'Paint', matrix=S @ Fr((-.04, .022, .0006), pitch=90), seg=14, rs=3, exact=True)


def cassette():
    m = Model('Cassette', 'Collect', aodist=.04)
    # lane L1: every layer here used to sit 0.1-0.7 mm over the one under it and flickered. Now the label is three
    # bands side by side, and each layer that covers another stands at least 1.1 mm proud of it, hidden faces included
    # (QA counts them): shell .0043, label and window .0054, writing and tape .0065, reel hole .0066, reel face and
    # teeth .0077. The shell is 2.2 mm thinner so all of it still fits the old depth (front .0079, back .0068).
    m.box((.104, .066, .010), '2a2a34', 'Plastic', (0, 0, -.0007), bevel=.003, seg=2)
    for y0, y1, c in ((.004, .016, 'f4ecd8'), (.016, .020, 'f2a020'), (.020, .028, 'e0407a')):
        m.box((.09, y1 - y0, .0022), c, 'Paint', (0, (y0 + y1) / 2, .0043), bevel=0)
    for k in range(3): m.box((.04 - k * .01, .0012, .0021), '7a7a8a', 'Paint', (-.02, .014 - k * .004, .00545), bevel=0)
    m.box((.05, .018, .0022), '8ab0c0', 'Glass', (0, -.006, .0043), bevel=0)
    for s_ in (-1, 1):
        R = Fr((s_ * .019, -.006, 0)) @ Fr(pitch=90)
        m.lathe([(0, .0020), (.011, .0020), (.011, .0065), (.0092, .0065), (.009, .0077), (.0035, .0077), (.0035, .0066), (0, .0066)], 'f4f4f0', 'Plastic', matrix=R, seg=12, exact=True,
                colorfn=lambda c, b: hexc('5a3a2a') if math.hypot(c.x, c.z) > .0091 else b)   # tape wound round the reel
        for k in range(6): a = k / 6 * math.tau; m.box((.0018, .0012, .0015), 'f4f4f0', 'Plastic', matrix=Fr((s_ * .019 + math.cos(a) * .0024, -.006 + math.sin(a) * .0024, .00695)) @ Fr(roll=math.degrees(a)), bevel=0)
    m.prism([(-.035, -.0319), (.035, -.0319), (.028, -.022), (-.028, -.022)], .0122, '3a3a44', 'Plastic', (0, 0, -.0007))   # bottom 1.1 mm up off the shell's
    for x, y in ((-.0475, .027), (.0475, .027), (-.0475, -.027), (.0475, -.027)): m.cyl(.0022, .002, 'c8ccd0', 'Metal', (x, y, .0049), (90, 0, 0), seg=6)   # x .046 -> .0475, off the label's edge


def goldenseed():
    m = Model('GoldenSeed', 'Collect', aodist=.05)
    stripe = lambda c, b: mixc(b, hexc('a8701a'), .45 * (.5 + .5 * math.cos(math.atan2(c.x, c.z) * 5)))
    stripe = lambda c, b: mixc(mixc(mixc(hexc('b07a12'), hexc('ffe27a'), max(0, min(1, c.y / .12))), hexc('a8701a'), .4 * (.5 + .5 * math.cos(math.atan2(c.x, c.z) * 5))),
                               hexc('fff8d0'), .55 * max(0, 1 - abs(math.atan2(c.x, c.z) + .7) * 3) * max(0, math.sin(c.y / .132 * math.pi)))
    m.lathe([(0, 0), (.025, .006), (.04, .03), (.044, .06), (.036, .095), (.02, .12), (0, .132)], 'f2c230', 'Metal', (0, .02, 0), seg=18, exact=True, curve=2, colorfn=stripe, scale=(1, 1, .7))
    m.tube([(math.sin(t) * .0005, .02 + .132 * (.5 - .5 * math.cos(t)), .0005 + .7 * .0445 * math.sin(t) ** .9) for t in [i / 12 * math.pi for i in range(1, 12)]], .0022, 'a8701a', 'Metal', 5, exact=True, curve=2)
    m.tube([(0, .15, 0), (.004, .17, 0), (-.003, .19, .004)], [.004, .0035, .003], '7cc83c', 'Leafy', 5, exact=True, curve=2)
    leaf2(m, 0.4, 1.1, .05, .035, '7cc83c', '3a8a2a', '9ce05a', 5, .4, (-.003, .19, .004), 1, across=1)
    leaf2(m, 3.5, 1.1, .045, .03, '7cc83c', '3a8a2a', '9ce05a', 5, .4, (-.003, .185, .004), 2, across=1)
    for k in range(3):
        a = k * 2.1 + .4
        sparkle(m, (math.cos(a) * .065, .05 + k * .03, math.sin(a) * .065), .012)


def seedbed():
    m = Model('SeedBed', 'Collect', aodist=.3)
    W, D, H = .9, .7, .28
    r = random.Random(3)
    for s_ in (-1, 1):
        for k in range(2):
            m.plank((W + .05, .13, .04), '9a6a3e', (0, .075 + k * .135, s_ * D / 2), (0, 0, r.uniform(-1, 1)), bevel=.01)   # L1: was W+.06, ends flush with the posts (flicker)
            m.plank((.04, .13, D), '8a5a32', (s_ * W / 2, .075 + k * .135, 0), (0, 0, r.uniform(-1, 1)), bevel=.01)
    for x in (-1, 1):
        for z in (-1, 1):
            m.plank((.06, H + .06, .06), '6e4526', (x * W / 2, (H + .06) / 2, z * D / 2), bevel=.012)
            for y in (.08, .21): m.cyl(.006, .006, 'b4bcc7', 'Metal', (x * W / 2 * .93, y, z * (D / 2 + .022)), (90, 0, 0), seg=6)
    grid(m, W - .02, D - .02, 12, 10, lambda x, y: .0, lambda x, y, z: mixc(hexc('3a2418'), hexc('5a3a24'), .5 + noise.noise(Vector((x * 9, y * 9, 0))) * .8), 'Rock',
         Fr((0, H - .03, 0), pitch=90) @ Matrix.Diagonal((1, 1, 1, 1)))
    for k in range(7):
        x, z = r.uniform(-.35, .35), r.uniform(-.25, .25)
        sph(m, .03, '4a2e1e', 'Rock', pos=(x, H - .03, z), scale=(1.3, .5, 1), seg=8, rings=3)
    for i in range(3):
        x = -.25 + i * .25
        m.tube([(x, H - .03, 0), (x, H + .02, 0)], .003, '7cc83c', 'Leafy', 4, exact=True)
        leaf2(m, i * 2.0, .9, .05, .03, '7cc83c', '3a8a2a', '9ce05a', 4, .3, (x, H + .02, 0), i, across=1)
        leaf2(m, i * 2.0 + 3.1, .9, .05, .03, '7cc83c', '3a8a2a', '9ce05a', 4, .3, (x, H + .02, 0), i + 5, across=1)
    m.tube([(.38, H - .03, .25), (.38, H + .22, .25)], .008, 'c8a070', 'Wood', 5, exact=True)
    m.box((.12, .08, .012), 'f4ecd8', 'Wood', (.38, H + .2, .257), bevel=.003)
    m.lathe([(0, 0), (.012, .015), (.008, .04), (0, .045)], 'f2c230', 'Metal', (.38, H + .18, .265), (90, 0, 0), seg=8, exact=True)


def goldenbeet():
    m = Model('GoldenBeet', 'Collect', aodist=.1, angle=80)
    gold = lambda c, b: mixc(mixc(hexc('c88a10'), hexc('ffe27a'), max(0, min(1, (c.y + .2) / .3))), hexc('fff6c0'), .3 * max(0, math.sin(c.y * 120)))
    beets.bulb(m, 14, fn=gold, mat='Metal', pos=(0, .37, 0), exact=True)
    beets.greens(m, 5, 0, .5, .25, 5, (0, .455, 0), 3, 'Leafy')
    for k in range(4):
        a = k * 1.57 + .3
        sparkle(m, (math.cos(a) * .2, .22 + k * .07, math.sin(a) * .2), .025)


def voltcell():
    m = Model('VoltCell', 'Collect', aodist=.08)
    m.lathe([(0, 0), (.055, 0), (.06, .006), (.06, .109), (.0603, .111), (.06, .17), (.055, .176), (0, .176)], '1f8a8c', 'Plastic', (0, .0, 0), seg=20, exact=True,
            colorfn=lambda c, b: mixc(hexc('e0a820'), hexc('ffe06a'), (c.y - .11) / .066) if c.y > .11 else mixc(hexc('125a5e'), hexc('2fb0a8'), c.y / .11))
    m.lathe([(0, .176), (.04, .176), (.043, .179), (.043, .197), (.04, .2), (.026, .2), (.026, .21), (.022, .216), (0, .216)], 'd87a3a', 'Metal', seg=16, exact=True,
            colorfn=lambda c, b: mixc(hexc('a8501e'), hexc('f0a060'), max(0, min(1, (c.y - .176) / .04))))
    for k in range(12): m.box((.003, .016, .004), "b8602a", "Metal", matrix=Fr((0, .188, 0), yaw=k * 30) @ Fr((0, 0, .043)), bevel=0)   # knurled cap
    m.lathe([(0, -.004), (.05, -.004), (.05, .004), (0, .004)], 'c8ccd0', 'Metal', seg=14, exact=True)
    m.box((.022, .1, .006), '2a2a34', 'Plastic', (0, .07, .058), bevel=.002)
    m.box((.016, .07, .006), '7affa0', 'Emit', (0, .062, .06), bevel=.002, colorfn=lambda c, b: mixc(hexc('2ac870'), hexc('d8ffe0'), max(0, 1 - abs(c.x) / .008) * .7))
    for k in range(3): m.box((.02, .0015, .007), '2a2a34', 'Plastic', (0, .04 + k * .022, .0605), bevel=0)
    for s_ in (-1, 1):
        F = Fr((0, .14, 0), yaw=90 * s_ + 90) @ Fr((0, 0, .061))
        bent(m, [(-.012, .03), (.018, .03), (.004, .004), (.02, .004), (-.016, -.034), (-.004, -.006), (-.02, -.006)], .004, '2a2a34', 'Paint', F, .06)
    for y in (.02, .155): m.torus(.061, .004, 'c8ccd0', 'Metal', (0, y, 0), seg=18, rs=3, exact=True)


JUICE = dict(giant=('e8702a', 'arrow'), doublebag=('3aa84a', 'bag'), zaphands=('f2c230', 'bolt'), overclock=('2a7ad8', 'gear'), coinrain=('f0b020', 'coin'))


def juicebox(buff=None):
    c1, icon = JUICE[buff] if buff else ('a3205a', 'beet')
    m = Model('JuiceBox' + ('_' + buff if buff else ''), 'Collect', aodist=.08)
    W, D, H = .1, .07, .15
    m.box((W, H, D), 'f6f2ea', 'Paint', (0, H / 2, 0), bevel=.006, seg=1, colorfn=lambda c, b: mixc(b, hexc('d8d0c0'), max(0, min(1, (-.03 - c.y) * 25))))
    m.box((W + .0026, .088, D + .0026), c1, 'Paint', (0, .077, 0), bevel=.003, seg=1,   # L1: was +.002, 1 mm off the carton (flicker)
          colorfn=lambda c, b: mixc(mixc(hexc(c1), (0, 0, 0), .22), mixc(hexc(c1), (1, 1, 1), .22), max(0, min(1, (c.y + .044) / .088))))
    for x in (-W / 2 - .0005, W / 2 + .0005): m.box((.001, H * .8, .002), 'e2dccc', 'Paint', (x, H * .55, 0), bevel=0)   # carton seams
    m.prism([(-W / 2, 0), (W / 2, 0), (0, .03)], D * .98, 'f6f2ea', 'Paint', (0, H, 0), bevel=.002)
    m.box((W * 1.02, .012, .008), 'e8e2d4', 'Paint', (0, H + .028, 0), bevel=.002)
    F = Fr((0, .078, D / 2 + .001))
    if icon == 'arrow': m.prism([(-.012, -.025), (.012, -.025), (.012, .0), (.025, .0), (0, .028), (-.025, .0), (-.012, .0)], .004, 'ffffff', 'Paint', matrix=F)
    elif icon == 'bag':
        for x, z in ((-.013, 0), (.013, .002)):
            G = F @ Fr((x, -.004, z))
            m.prism([(math.cos(t) * .016, math.sin(t) * .015 - .006) for t in [j / 12 * math.tau for j in range(12)]], .004, 'ffffff', 'Paint', matrix=G)
            m.prism([(-.004, .006), (.004, .006), (.009, .022), (-.009, .022)], .004, 'ffffff', 'Paint', matrix=G)
            m.box((.012, .003, .005), c1, 'Paint', matrix=G @ Fr((0, .009, .0006)), bevel=0)
            m.box((.003, .01, .005), c1, 'Paint', matrix=G @ Fr((0, -.006, .0006)), bevel=0)
    elif icon == 'bolt': m.prism([(-.012, .03), (.018, .03), (.004, .004), (.02, .004), (-.016, -.034), (-.004, -.006), (-.02, -.006)], .004, '2a2a34', 'Paint', matrix=F)
    elif icon == 'gear':
        m.prism([(math.cos(t) * (.026 if (i // 2) % 2 else .02), math.sin(t) * (.026 if (i // 2) % 2 else .02)) for i, t in enumerate([j / 24 * math.tau for j in range(24)])], .004, 'ffffff', 'Paint', matrix=F)
        m.cyl(.008, .006, c1, 'Paint', matrix=F @ Fr(pitch=90), seg=10)
    elif icon == 'coin':
        m.cyl(.022, .005, 'fff0a0', 'Metal', matrix=F @ Fr(pitch=90), seg=16); m.box((.006, .022, .004), 'c89010', 'Metal', matrix=F @ Fr((0, 0, .003)), bevel=0)
    else: beets.bulb(m, 10, pos=(0, .08, D / 2 + .004), rot=(0, 0, 0), scale=(.12, .12, .05), mat='Paint', exact=True)
    m.tube([(.025, H - .005, .0), (.025, H + .08, .0), (.03, H + .1, .0), (.045, H + .105, 0)], .0045, 'f05a8a', 'Plastic', 6, exact=True, curve=2,
           colorfn=lambda c, b: hexc('ffffff') if math.sin(c.y * 300) > 0 else b)


def treasurex():
    m = Model('TreasureX', 'Collect', aodist=.3)
    soil = lambda c, b: mixc(mixc(hexc('4a2e1c'), hexc('8a6040'), max(0, min(1, .5 + noise.noise(c * 8) * .8))), hexc('6a8a3a'), max(0, min(1, (math.hypot(c.x, c.z) - .44) * 8)) * .6)
    prof = [(0, .12), (.12, .11), (.3, .06), (.45, .02), (.55, .0)]
    m.lathe(prof, '6a4a2e', 'Rock', seg=20, exact=True, colorfn=soil)
    hgt = lambda r: next(prof[i][1] + (prof[i + 1][1] - prof[i][1]) * (r - prof[i][0]) / (prof[i + 1][0] - prof[i][0]) for i in range(len(prof) - 1) if r <= prof[i + 1][0])
    # the X: two thick brush strokes of red paint, ragged at the ends, lying on the mound
    for s_ in (-1, 1):
        F = Fr((0, 0, 0), yaw=45 * s_)
        pts = [(x, hgt(abs(x)) + .008 + .004 * s_, .006 * math.sin(x * 20 + s_)) for x in (-.32, -.24, -.12, 0, .12, .24, .32)]
        m.tube([F @ Vector(p_) for p_ in pts], [.022, .038, .042, .044, .042, .038, .024], 'd8282c', 'Paint', 6, flat=.14, exact=True, curve=1,
               colorfn=lambda c, b: mixc(mixc(b, hexc('ff5a4a'), .3 * max(0, noise.noise(c * 50))), hexc('8a1418'), .35 * max(0, noise.noise(c * 22 + Vector((5, 0, 0))))))
        for e in (-1, 1):
            for k in range(2): sph(m, .007 + .002 * k, 'c8221e', 'Paint', F @ Fr((e * (.35 + k * .025), hgt(math.hypot(.35 + k * .025, (k - .5) * .02)) + .001, (k - .5) * .02), scale=(1, .25, 1)), 6, 3)   # L1: sat on the mound's height at .36, floated up to 8 mm
    r = random.Random(2)
    for k in range(6):
        a = r.uniform(0, 6.28); d = r.uniform(.33, .55)
        m.rock((.06, .04, .05), '8a8478', (math.cos(a) * d, .01 + hgt(d) * .5, math.sin(a) * d), seed=k, cuts=8, sub=1, bevel=.008)
    for k in range(5):    # clods of turned earth
        a = r.uniform(0, 6.28); d = r.uniform(.1, .42)
        sph(m, r.uniform(.018, .03), '5a3a24', 'Rock', pos=(math.cos(a) * d, hgt(d) + .006, math.sin(a) * d), scale=(1.2, .6, 1), seg=6, rings=3)
    for k in range(7):   # grass creeping back at the edge
        a = k / 7 * 6.28 + r.uniform(-.2, .2); d = .52 + r.uniform(-.03, .04)
        for j in range(3):
            b_ = a + (j - 1) * .05
            m.tube([(math.cos(a) * d, 0, math.sin(a) * d), (math.cos(b_) * (d + .02), .05 + .02 * j, math.sin(b_) * (d + .02))], [.006, .001], '5a9a3a', 'Leafy', 3, exact=True)
    sparkle(m, (0, .34, 0), .06)
    # a spade stuck in the mound, handle up
    S_ = Fr((.24, .07, .12), yaw=-30, roll=-14)
    m.tube([S_ @ Vector((0, .02, 0)), S_ @ Vector((0, .5, 0))], .013, 'a8743e', 'Wood', 6, exact=True, grain=1,
           colorfn=lambda c, b: mixc(b, hexc('6e4526'), .3 * (.5 + .5 * math.sin(c.y * 90))))
    m.tube([S_ @ Vector((-.045, .5, 0)), S_ @ Vector((-.04, .58, 0)), S_ @ Vector((.04, .58, 0)), S_ @ Vector((.045, .5, 0))], .009, '7a4a26', 'Wood', 6, exact=True, curve=2)
    m.box((.1, .015, .016), '7a4a26', 'Wood', matrix=S_ @ Fr((0, .5, 0)), bevel=.005)
    m.cyl(.017, .05, STEELD, 'Metal', matrix=S_ @ Fr((0, .03, 0)), seg=10, bevel=.003)
    m.prism([(-.055, .0), (.055, .0), (.05, -.1), (0, -.13), (-.05, -.1)], .006, 'a8b0ba', 'Metal', matrix=S_, bevel=.002,
            colorfn=lambda c, b: mixc(b, hexc('6a4a30'), max(0, min(1, (-c.y - .05) * 12))))
    bmesh.ops.dissolve_degenerate(m.parts[0].bm, dist=.0002, edges=m.parts[0].bm.edges[:])   # L1: a rock bevel left a zero-area face


def picnic():
    m = Model('Picnic', 'Collect', aodist=.2)
    W, D = 1.2, .9
    # gingham: each cell its own quad so the checks stay crisp; red where stripes cross, pink where one runs, cream between
    nx, ny = 20, 15
    hz = lambda x, z: .01 + .008 * math.sin(x * 9) * math.cos(z * 7) + .012 * max(0, abs(x) / (W / 2) - .85) * 6
    vs, fs = [], []
    for j in range(ny):
        for i in range(nx):
            x0, z0 = -W / 2 + W * i / nx, -D / 2 + D * j / ny
            n = len(vs)
            vs += [(x, hz(x, z), z) for x, z in ((x0, z0), (x0 + W / nx, z0), (x0 + W / nx, z0 + D / ny), (x0, z0 + D / ny))]
            fs.append((n, n + 3, n + 2, n + 1))
    pk = m.parts[0]
    n0 = len(pk.bm.faces)
    m.poly(vs, fs, 'ffffff', 'Cloth', recalc=False, vary=0, smooth=False)
    for f in list(pk.bm.faces)[n0:]:
        ctr = f.calc_center_median()
        i, j = int((ctr.x + W / 2) / W * nx), int((ctr.z + D / 2) / D * ny)
        c = mixc(hexc(('f6f0e6', 'ec8a88', 'd23630')[(i % 2) + (j % 2)]), (0, 0, 0), .08 * (.5 + .5 * noise.noise(ctr * 5)))
        for l in f.loops: l[pk.col] = (*c, 1)
    for s_ in (-1, 1):   # fringe along the short ends
        for k in range(10):   # L1: tied on at the cloth's (lifted) hem; they started at .012 and hung 2-11 mm clear of it
            z_ = -D / 2 + D * (k + .5) / 10
            m.tube([(s_ * (W / 2 - .004), hz(s_ * (W / 2 - .004), z_) - .002, z_), (s_ * (W / 2 + .03), .002, z_ + .005)], [.004, .002], 'e8dcc8', 'Cloth', 3, exact=True)
    # a wicker basket with a lid and a bent-cane handle
    wk = lambda c, b: mixc(hexc('a8743a'), hexc('e0b070'), .5 + .5 * math.sin(math.atan2(c.x, c.z) * 18 + (1 if int(c.y * 60) % 2 else 0) * math.pi / 2) * .8)
    m.lathe([(0, 0), (.16, 0), (.175, .02), (.18, .14), (.185, .15), (.175, .155), (.17, .02), (0, .02)], 'c08a48', 'Hay', (-.38, .012, .2), seg=18, exact=True, colorfn=wk, scale=(1, 1, .7))
    m.lathe([(0, .17), (.12, .168), (.18, .155), (.19, .15), (.19, .14), (0, .14)], 'b07a3a', 'Hay', (-.38, .012, .2), (0, 0, -8), seg=18, exact=True, colorfn=wk, scale=(1, 1, .7))
    m.tube([(-.38 - .17 * math.cos(t), .17 + .14 * math.sin(t), .2) for t in [i / 10 * math.pi for i in range(11)]], .009, '8a5a2a', 'Wood', 6, exact=True, curve=2)
    m.box((.07, .03, .01), 'd8342c', 'Cloth', (-.38, .12, .2 + .126), bevel=.004)
    # bread, cheese, pickles, an apple
    m.blend([('ball', (-.25, .07, -.1), .08, (1.7, .8, 1))], 'c8843a', 'Paint', voxel=.012, tris=200, colorfn=lambda c, b: mixc(b, hexc('e8b060'), max(0, min(1, (c.y - .09) * 20))))
    for k in range(3): m.box((.012, .02, .1), 'a8642a', 'Paint', (-.33 + k * .07, .13, -.1), (0, 0, 20), bevel=.004)
    # L1: the wedge was turned point-down, 11 cm into the ground with a sliver showing; now it lies on its side on the cloth
    m.prism([(0, 0), (.18, 0), (0, .1)], .09, 'f2c844', 'Paint', (.05, .006, .08), (0, 30, 0), bevel=.006)
    for k in range(3):   # crumbs on the cloth beside it (they hung in the air)
        x_, z_ = .2 + k * .03, -.06 + .025 * (k % 2)
        sph(m, .012 - .002 * k, 'd8a830', 'Paint', pos=(x_, hz(x_, z_) + .004, z_), scale=(1, .6, 1), seg=6, rings=3)
    m.lathe([(0, 0), (.06, 0), (.065, .01), (.065, .16), (.05, .175), (.05, .19), (0, .19)], 'd8f0e0', 'Glass', (.3, .01, -.12), seg=14, exact=True)
    for k in range(4): m.lathe([(0, 0), (.018, .02), (.02, .09), (.012, .12), (0, .125)], '5a8a2a', 'Paint', (.3 + math.cos(k * 1.6) * .03, .02, -.12 + math.sin(k * 1.6) * .03), (0, 0, 8), seg=6, exact=True)
    m.lathe([(0, 0), (.058, 0), (.06, .025), (0, .03)], 'd8342c', 'Metal', (.3, .19, -.12), seg=14, exact=True, colorfn=lambda c, b: (1, 1, 1) if noise.noise(c * 90) > .3 else b)
    sph(m, .045, 'c83a2a', 'Glaze', pos=(-.05, .055, .22), seg=10)
    m.tube([(-.05, .1, .22), (-.045, .12, .22)], .004, '6e4526', 'Wood', 4, exact=True)
    m.cyl(.12, .015, 'f4f0e8', 'Paint', (.0, .02, -.25), seg=16)


def batterypack():
    m = Model('BatteryPack', 'Collect', aodist=.15)
    m.box((.3, .2, .18), 'f2c230', 'Plastic', (0, .13, 0), bevel=.03, seg=2)
    m.box((.31, .04, .19), '2b2d35', 'Rubber', (0, .02, 0), bevel=.01)
    for k in range(5): m.box((.04, .008, .004), '2b2d35', 'Paint', (-.12 + k * .06, .045, .091), (0, 0, 35), bevel=0)
    m.box((.31, .03, .19), '2b2d35', 'Rubber', (0, .2, 0), bevel=.008)
    for s_ in (-1, 1):
        m.cyl(.025, .03, ('d8342c', '2a2a34')[s_ > 0], 'Plastic', (s_ * .09, .255, 0), seg=12, bevel=.005)
        m.cyl(.012, .025, 'd87a3a', 'Metal', (s_ * .09, .28, 0), seg=10)
    m.tube([(-.07, .22, -.05), (-.065, .3, -.05), (-.03, .335, -.05), (.03, .335, -.05), (.065, .3, -.05), (.07, .22, -.05)], .015, '2b2d35', 'Rubber', 8, exact=True, curve=3)
    for k in range(3): m.box((.006, .11, .012), 'e0a820', 'Plastic', (-.152, .13, -.04 + k * .04), bevel=0)
    m.box((.07, .045, .004), 'f4f0e6', 'Paint', (.09, .17, -.091), bevel=.001)
    m.prism([(-.012, -.01), (.012, -.01), (0, .012)], .003, 'd8342c', 'Paint', (.09, .17, -.094))
    m.box((.12, .07, .008), '2a2a34', 'Plastic', (0, .13, .091), bevel=.003)
    for k in range(4): m.box((.022, .05, .006), ('3ae06a', '3ae06a', 'f2c230', '444444')[k], 'Emit' if k < 3 else 'Paint', (-.039 + k * .026, .13, .094), bevel=.001)
    bent(m, [(-.024, .06), (.036, .06), (.008, .008), (.04, .008), (-.032, -.068), (-.008, -.012), (-.04, -.012)], .006, '2b2d35', 'Paint', Fr((.155, .12, 0), yaw=90), 1e9)
    m.tube([(.09, .29, 0), (.12, .335, .03), (.17, .34, .07), (.21, .29, .1), (.22, .2, .1), (.22, .155, .1)], .007, 'd8342c', 'Rubber', 6, exact=True, curve=3)
    for k in range(3): m.box((.004, .006, .022), 'b4bcc7', 'Metal', (.214 + k * .006, .105, .1), bevel=0)
    m.box((.03, .05, .02), 'd8342c', 'Plastic', (.22, .13, .1), bevel=.005)


def build_pickups():
    postcard(); cassette(); goldenseed(); seedbed(); goldenbeet(); voltcell(); treasurex(); picnic(); batterypack(); goat()
    juicebox()
    for b in JUICE: juicebox(b)


def build():
    build_bobbles(); build_pickups()


if __name__ == '__main__':
    reset(); build()
    finish_all(os.path.join(ROOT, 'blender', 'collect.blend'), sys.argv[-1] if sys.argv[-1].endswith('.png') else None)
