"""Beetsburg: the Shed, town hall, Beet Rail, substation and all the street furniture.

Run: blender -b -P blender/town.py  (writes game/Assets/Models/Town/*.fbx, town.blend and a preview sheet if a .png is
the last argument). Every model stands on y=0 with its front facing +Z.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *
import beets

WOOD, WOODL, WOODD, STEEL, STEELD = 'a8703c', 'c99a5f', '6b4527', 'a9b0ba', '4b515b'
BEET, TEAL, CREAM, BRASS, DARK = 'a3205a', '22a79b', 'efe0c0', 'd9a441', '2b2d35'
RED, WHITE, STONE, STONEL, HAY = 'b5342c', 'efe6d2', '9c978c', 'c4beb0', 'dcb868'
IRON, IRONL, GOLD, INK, BRICK = '2f3a3a', '45524f', 'f2c230', '2a1a12', 'a8503a'
SHEDG, SHEDGL, TIN, TINL, RUST = '3f7f72', '5a9a88', '8d949c', 'a9b0b6', '9a5532'
FOLDER = 'Town'


# ---- shared helpers (landmarks.py uses these too) -------------------------------------------------------------------
def M4(pos=(0, 0, 0), rot=(0, 0, 0)):
    return Matrix.Translation(Vector(pos)) @ Euler([math.radians(a) for a in rot], 'YXZ').to_matrix().to_4x4()


def merge(dst, src, M=None):
    """Copy every face of Part src (colours, uvs, materials) into Part dst, through matrix M. src is freed."""
    M = M or Matrix()
    vm = {}
    for v in src.bm.verts: vm[v] = dst.bm.verts.new(M @ v.co)
    remap = [dst._mat(n) for n in src.mats]
    flip = M.to_3x3().determinant() < 0
    for f in src.bm.faces:
        vs = [vm[v] for v in f.verts]
        ls = list(f.loops)
        if flip: vs, ls = vs[::-1], ls[::-1]
        try: nf = dst.bm.faces.new(vs)
        except ValueError: continue
        nf.material_index, nf.smooth = remap[f.material_index], f.smooth
        for nl, l in zip(nf.loops, ls): nl[dst.col] = l[src.col]; nl[dst.uv].uv = l[src.uv].uv
    src.bm.free()


def tmp():
    return Part('tmp')


class keep_rng:
    """Lane L2: geometry added inside `with keep_rng(p):` doesn't move p's colour-jitter stream, so every later piece
    of the part keeps its colour (p is a Part or a Model)."""
    def __init__(self, p): self.p = p.parts[0] if hasattr(p, 'parts') else p
    def __enter__(self): self.s = self.p.rng.getstate()
    def __exit__(self, *a): self.p.rng.setstate(self.s)


_adv = {}


def advance(ch, size, font='Fredoka-SemiBold.ttf'):
    """Width of one glyph, for hand-spaced lettering."""
    if ch == ' ': return size * .32
    k = (ch, font)
    if k not in _adv:
        cu = bpy.data.curves.new('m', 'FONT'); cu.body, cu.size = ch, 1
        cu.font = bpy.data.fonts.load(os.path.join(ROOT, 'game', 'Assets', 'Fonts', font), check_existing=True)
        ob = bpy.data.objects.new('m', cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
        _adv[k] = ob.dimensions.x; bpy.data.objects.remove(ob)
    return _adv[k] * size


def painted(p, txt, size, color, M, jitter=.04, depth=0, seed=1, shadow=None, font='Fredoka-SemiBold.ttf', track=.06, shz=-.004):
    """Hand-painted lettering centred on M's origin, reading from +Z of M. Each letter wobbles a little. shz: the drop
    shadow's depth behind the letters (L2: pass -.0015 to keep both within 2 mm of the surface they're painted on)."""
    r = random.Random(seed)
    ws = [advance(c, size, font) for c in txt]
    tot = sum(ws) + track * size * (len(txt) - 1)
    x = tot / 2
    for c, w in zip(txt, ws):
        if c != ' ':
            cx = x - w / 2
            a, dy, k = r.uniform(-1, 1) * jitter * 60, r.uniform(-1, 1) * jitter * size, 1 + r.uniform(-1, 1) * jitter
            for (cc, off) in ([(shadow, (-.05 * size, -.05 * size, shz))] if shadow else []) + [(color, (0, 0, 0))]:
                t = tmp(); t.text(c, size, cc, (0, 0, 0), (0, 0, 0), depth, 'Paint', font)
                if not depth: bmesh.ops.reverse_faces(t.bm, faces=t.bm.faces[:])      # flat paint faces the reader
                merge(p, t, M @ M4((cx + off[0], dy + off[1], off[2]), (0, 180, a)) @ Matrix.Diagonal((k, k, 1, 1)))
        x -= w + track * size


def corrugated(p, L, Wd, M, color=TIN, amp=.034, wave=.3, rust=.0, seed=0, mat='Metal', tone=.05):
    """One double-sided corrugated sheet, L along local X, Wd across local Z, ridges along X, top facing +Y."""
    r = random.Random(seed)
    n = max(4, int(round(Wd / wave * 4)))
    vs, fs = [], []
    for side, dy in ((0, 0), (1, -.012)):
        for i in range(n + 1):
            z = -Wd / 2 + Wd * i / n
            y = amp * math.sin(i / 4 * math.tau) + dy
            vs += [(-L / 2, y, z), (L / 2, y, z)]
        b = side * (n + 1) * 2
        for i in range(n):
            q = (b + i * 2, b + i * 2 + 1, b + i * 2 + 3, b + i * 2 + 2)
            fs.append(q if side == 0 else q[::-1])
    base = mixc(hexc(color), hexc(TINL), r.uniform(-tone, tone) + tone)
    ph = r.uniform(0, 100)
    def cf(c, b):
        if not rust: return b
        w = noise.noise(Vector((c.x * .9 + ph, c.z * 3.1, 1.3)))
        e = max(0, min(1, (abs(c.x) - L * .3) / (L * .2)))      # rust creeps in from the sheet ends
        return mixc(b, hexc(RUST), max(0, min(1, (w * .9 + e * .7 - .35) * 1.6)) * rust)
    # lane AA: 'Tin' sheets carry the sheet's flat normal and uv (metres along the ridges, waves across); Prop.shader draws the
    # ripple and fades it before it beats against the pixels (moire in slow turns). Other materials keep the modelled ripple.
    uvl = [((-L / 2, L / 2)[k % 2] + ph, (k // 2) % (n + 1) / 4) for k in range(len(vs))] if mat == 'Tin' else None
    if mat == 'Tin': tin_normals(p.parts[0] if hasattr(p, 'parts') else p)
    p.poly(vs, fs, base, mat, matrix=M, recalc=False, vary=0, colorfn=cf, grain=0, smooth=True, uvl=uvl)


def tin_normals(part, angle=60):
    """Lane AA: export each corrugated 'Tin' sheet with its sheet's flat normal (the area-weighted mean over the connected sheet
    side, whole waves, so the ripple averages out); everything else in the part keeps the usual weighted normals."""
    if getattr(part, 'tin', False): return
    part.tin = True
    def setn(me):
        bm = part.bm
        weighted(me, bm, angle)
        if 'Tin' not in part.mats: return
        ti = part.mats.index('Tin')
        out = [me.corner_normals[i].vector.copy() for i in range(len(me.loops))]
        bm.verts.index_update(); bm.faces.index_update()
        up = {}
        def find(a):
            while up.get(a, a) != a:
                up[a] = up.get(up[a], up[a]); a = up[a]
            return a
        faces = [f for f in bm.faces if f.material_index == ti]
        for f in faces:
            r0 = find(f.verts[0].index)
            for v in f.verts[1:]:
                r1 = find(v.index)
                if r1 != r0: up[r1] = r0
        acc = {}
        for f in faces:
            k = find(f.verts[0].index); acc[k] = acc.get(k, Vector()) + f.normal * f.calc_area()
        for f in faces:
            nn = acc[find(f.verts[0].index)].normalized()
            for li in me.polygons[f.index].loop_indices: out[li] = nn
        me.normals_split_custom_set(out)
    part.normals = setn


def clapboard(p, w, h, M, color, holes=(), gable=None, board=.28, th=.035, seed=0, tone=.08, maxlen=9):
    """Horizontal lapped weatherboards, centred in x, base at y=0, facing +Z of M. gable=(eave, ridge) tapers the top."""
    r = random.Random(seed)
    y = 0
    while y < (gable[1] if gable else h) - .02:
        top = min(y + board, gable[1] if gable else h)
        segs = [(-w / 2, w / 2)]
        if gable and top > gable[0]:
            hw = w / 2 * (gable[1] - top) / (gable[1] - gable[0])
            segs = [(-hw, hw)] if hw > .05 else []
        for hx, hy, hw, hh in holes:
            if top > hy and y < hy + hh:
                ns = []
                for a, b in segs:
                    if hx - hw / 2 > a: ns.append((a, min(b, hx - hw / 2)))
                    if hx + hw / 2 < b: ns.append((max(a, hx + hw / 2), b))
                segs = ns
        for a, b in segs:
            # split long runs at staggered joints so the boards read as boards
            cuts = [a]
            x = a + r.uniform(2.5, maxlen)
            while x < b - 1.0: cuts.append(x); x += r.uniform(2.5, maxlen)
            cuts.append(b)
            for x0, x1 in zip(cuts, cuts[1:]):
                k = r.uniform(-tone, tone)
                c = tuple(max(0, min(1, v * (1 + k))) for v in hexc(color))
                p.box((x1 - x0 - .012, board + .03, th), c, 'Wood', matrix=M @ M4(((x0 + x1) / 2, y + board / 2, 0), (-5, 0, 0)), bevel=0, vary=.03, grain=0)
        y += board


def vplanks(p, w, h, M, color, holes=(), gable=None, pw=.34, th=.06, seed=0, bev=.01, tone=.12):
    """Vertical boards, centred in x, base y=0, facing +Z of M; gable=(eave, ridge)."""
    r = random.Random(seed)
    n = max(1, round(w / pw)); pw = w / n
    for i in range(n):
        x = -w / 2 + (i + .5) * pw
        top = h if not gable else gable[0] + (gable[1] - gable[0]) * (1 - abs(x) / (w / 2))
        segs = [(0, top)]
        for hx, hy, hw, hh in holes:
            if abs(x - hx) < hw / 2 + pw * .3:
                ns = []
                for a, b in segs:
                    if hy > a: ns.append((a, min(b, hy)))
                    if hy + hh < b: ns.append((max(a, hy + hh), b))
                segs = [s for s in ns if s[1] - s[0] > .05]
        for a, b in segs:
            k = r.uniform(-tone, tone)
            c = tuple(max(0, min(1, v * (1 + k))) for v in hexc(color))
            p.box((pw * .975, b - a, th), c, 'Wood', matrix=M @ M4((x, (a + b) / 2, r.uniform(-.008, .008))), bevel=bev, vary=.02, grain=1)


def window(p, M, w, h, frame=CREAM, panes=(2, 2), sill=True, glass='35485a', depth=.12, mat='Window', fw=.09, arch=False, bev=.012):
    """A framed window centred on M's origin (bottom edge at y=0) facing +Z: frame, glazing bars, glass, sill.
    'Window' glass (the default; Window.shader lights a room behind it at night) is one two-sided quad on the glass's
    outer face whose UVs carry the pane: integer part = width/height in 5 cm steps, fraction = place across it."""
    streak = lambda c, b: mixc(b, hexc('c4dcea'), .55 if (c.x * .7 + c.y * .9) % .9 < .12 else 0)
    if mat == 'Window':
        gw, gh, z = w - fw, h - fw, -depth * .6 + .015
        K, J = round(gw * 20), round(gh * 20)
        p.poly([(-gw / 2, h / 2 - gh / 2, z), (gw / 2, h / 2 - gh / 2, z), (gw / 2, h / 2 + gh / 2, z), (-gw / 2, h / 2 + gh / 2, z)], [(0, 1, 2, 3)],
               glass, mat, matrix=M, recalc=False, vary=0, colorfn=streak, uvl=[(K, J), (K + .999, J), (K + .999, J + .999), (K, J + .999)])
    else:
        p.box((w - fw, h - fw, .03), glass, mat, matrix=M @ M4((0, h / 2, -depth * .6)), bevel=0, vary=0, colorfn=streak)
    for s in (-1, 1):       # L2: the rails run between the stiles (1 cm into them, 3 mm shy of their faces): no coplanar corners
        p.box((fw, h + fw - .006, depth), frame, 'Paint', matrix=M @ M4((s * w / 2, h / 2, -depth / 2 + .02)), bevel=bev)
        p.box((w - fw + .02, fw, depth - .006), frame, 'Paint', matrix=M @ M4((0, h / 2 + s * h / 2, -depth / 2 + .02)), bevel=bev)
    nx, ny = panes
    for i in range(1, nx): p.box((.04, h, .04), frame, 'Paint', matrix=M @ M4((-w / 2 + w * i / nx, h / 2, -depth * .5)), bevel=0)
    for j in range(1, ny): p.box((w, .04, .036), frame, 'Paint', matrix=M @ M4((0, h * j / ny, -depth * .5)), bevel=0)
    if sill: p.box((w + .26, .07, .16), frame, 'Paint', matrix=M @ M4((0, -.06, .03)), bevel=.015)


def blob(p, r, color, mat='Paint', pos=(0, 0, 0), scale=(1, 1, 1), seg=10, rot=(0, 0, 0), **kw):
    """A cheap sphere (lathe) for small round things; ball() always uses 320+ triangles above 3 cm."""
    n = max(3, seg // 2)
    prof = [(math.sin(i / n * math.pi) * r, -math.cos(i / n * math.pi) * r) for i in range(n + 1)]
    p.lathe(prof, color, mat, pos, rot, seg=seg, exact=True, scale=scale, **kw)


def card(p, vs, color, mat='Cloth', **kw):
    """A two-sided flat polygon (flags, cloth)."""
    n = list(range(len(vs)))
    p.poly(vs, [n], color, mat, recalc=False, vary=0, **kw)
    p.poly(vs, [n[::-1]], color, mat, recalc=False, vary=0, **kw)


def rivets(p, pts, r=.02, color=STEELD, mat='Metal'):
    for q in pts: p.ball(r, color, mat, q, scale=(1, 1, 1), sub=1)


def lantern_head(p, at, k=1.0, glass='ffd37a', metal=IRON):
    """Victorian four-sided lantern: cap, finial, glass box, base cup. Returns nothing; emissive glass on p."""
    x, y, z = at
    for i in range(4):
        a = i * 90 + 45
        q = M4((x, y, z), (0, a, 0))
        p.poly([(-.13 * k, .02 * k, .13 * k), (.13 * k, .02 * k, .13 * k), (.17 * k, .40 * k, .17 * k), (-.17 * k, .40 * k, .17 * k)], [(0, 1, 2, 3)], glass, 'Emit', matrix=q, vary=0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.beam((x + sx * .135 * k, y + .01 * k, z + sz * .135 * k), (x + sx * .175 * k, y + .41 * k, z + sz * .175 * k), .016 * k, metal, 'Metal', seg=6)
    p.lathe([(.0, -.06), (.07, -.06), (.15, .0), (.15, .03), (0, .03)], metal, 'Metal', (x, y, z), seg=4, smooth=False, scale=(k, k, k), rot=(0, 45, 0))
    p.lathe([(.26, 0), (.26, .025), (.20, .07), (.06, .19), (.04, .25), (0, .26)], metal, 'Metal', (x, y + .40 * k, z), seg=4, smooth=False, scale=(k, k, k), rot=(0, 45, 0))
    p.ball(.035 * k, BRASS, 'Metal', (x, y + .69 * k, z))


def _sm(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


SKIPW = {'Emit', 'Glass', 'Water2', 'Water', 'Screen', 'Window', 'WindowPlain'}


def weather(m, h=2.2, dark=.26, top=.07, dirt=.16, freq=.9, moss=None, mossh=.9, mossmat=('Rock', 'Wood', 'Bark', 'RockMoss'),
            rust=None, rusth=1.0, seed=0, y0=None, parts=None, streaks=0.0, mask=None):
    """Weathering in vertex colour only (no triangles): darker toward the ground, a little lighter on top, grime in
    noisy patches, optional moss creeping up rock/wood near the ground and on upward faces, optional rust on metal near
    the ground, and optional vertical rain streaks."""
    ps = parts or m.parts
    ys = [v.co.y for p in ps for v in p.bm.verts]
    if not ys: return
    lo = min(ys) if y0 is None else y0
    H = max(1e-3, max(ys) - lo)
    off = Vector((seed * 7.31, seed * 3.17, seed * 1.9))
    mc = hexc(moss) if moss else None
    rc = hexc(rust) if rust else None
    for p in ps:
        p.bm.normal_update()
        skip = {i for i, n in enumerate(p.mats) if n in SKIPW}
        mm = {i for i, n in enumerate(p.mats) if n in mossmat}
        mt = {i for i, n in enumerate(p.mats) if n == 'Metal'}
        for f in p.bm.faces:
            if f.material_index in skip: continue
            ny = f.normal.y
            for l in f.loops:
                c = l[p.col]
                co = l.vert.co
                y = co.y - lo
                mk = mask(co) if mask else 1.0
                g = 1 - dark * mk * (1 - _sm(y / h))
                g *= 1 + top * (y / H - .5)
                n = noise.noise(co * freq + off)
                g *= 1 - dirt * max(0.0, n) * 1.4
                if streaks:
                    s = noise.noise(Vector((co.x * 3.1 + co.z * 2.3, y * .25, 5.0)) + off)
                    g *= 1 - streaks * _sm(s * 2.5)
                k = [min(1.0, c[i] * g) for i in range(3)]
                if mc and f.material_index in mm:
                    w = (1 - _sm(y / mossh)) * .85 + max(0.0, ny - .6) * .8 * (1 - _sm(y / (mossh * 2.5)))
                    w *= _sm(noise.noise(co * 1.7 + off + Vector((9, 0, 0))) * 2.2 + .55) * mk
                    k = list(mixc(k, mc, min(.85, w)))
                if rc and f.material_index in mt:
                    w = (1 - _sm(y / rusth)) * _sm(noise.noise(co * 2.6 + off) * 2 + .2)
                    k = list(mixc(k, rc, min(.7, w * .8)))
                l[p.col] = (k[0], k[1], k[2], c[3])


def flowerbox(p, M, w=1.2, color='3f6a4a', seed=0, trail=True, d=.26):
    """Window box facing +Z of M (origin at the box's back-bottom centre), stuffed with flowers and trailing ivy."""
    r = random.Random(seed)
    p.box((w, .24, d), color, 'Wood', matrix=M @ M4((0, .12, d / 2)), bevel=.025)
    p.box((w + .06, .04, d + .05), mixc(hexc(color), hexc('ffffff'), .35), 'Paint', matrix=M @ M4((0, .25, d / 2)), bevel=.012)
    for sx in (-1, 1): p.box((.04, .14, .14), IRON, 'Metal', matrix=M @ M4((sx * (w / 2 - .12), -.06, .05)), bevel=.01)
    p.box((w - .06, .03, d - .05), '4a3220', 'Rock', matrix=M @ M4((0, .25, d / 2)), bevel=0)
    n = max(3, int(w / .16))
    for k in range(n):
        x = -w / 2 + .1 + (w - .2) * k / (n - 1)
        blob(p, .1, mixc(hexc('3f7a35'), hexc('6aa84a'), r.random()), 'Leafy', (M @ Vector((x, .3, d / 2 + r.uniform(-.05, .05)))).to_tuple(), scale=(1.2, .75, 1), seg=6)
    cols = ('e0305a', 'f2c230', 'f06aa8', 'ffffff', 'b04ad8', 'ff7a3a')
    for k in range(n + 1):
        c = cols[(k + seed) % len(cols)]
        at = M @ Vector((-w / 2 + .1 + (w - .2) * r.random(), .31 + r.uniform(0, .07), d / 2 + r.uniform(-.06, .08)))   # L2: was .38, floating
        blob(p, .065, c, 'Paint', at.to_tuple(), scale=(1, .5, 1), seg=6, colorfn=lambda q, b: mixc(b, hexc('f2c230'), .8) if q.y > .025 else b)
    if trail:
        for k in range(r.randint(2, 3)):
            x = r.uniform(-w / 2 + .1, w / 2 - .1)
            L = r.uniform(.35, .7)
            pts = [(M @ Vector((x + math.sin(j * 1.3) * .03, .24 - L * j / 4, d + .03 + j * .01))).to_tuple() for j in range(5)]
            p.tube(pts, .02, '3f7a35', 'Leafy', 4, exact=True)
            for j in range(1, 5):
                blob(p, .045, mixc(hexc('3f7a35'), hexc('6aa84a'), r.random()), 'Leafy', pts[j], scale=(1, .5, .7), seg=5)


def crate(p, at, s=(.6, .5, .6), rot=0, color=WOODL, lid=True, mark=None):
    """Slatted wooden crate standing on y=at[1]."""
    M = M4(at, (0, rot, 0))
    W, H, D = s
    for k in range(3):
        y = H * (k + .5) / 3
        for sz in (-1, 1): p.box((W, H / 3 - .03, .025), color, 'Wood', matrix=M @ M4((0, y, sz * D / 2)), bevel=.006, vary=.12)
        for sx in (-1, 1): p.box((.025, H / 3 - .03, D), color, 'Wood', matrix=M @ M4((sx * W / 2, y, 0)), bevel=.006, vary=.12)
    for sx in (-1, 1):
        for sz in (-1, 1): p.box((.06, H, .06), mixc(hexc(color), (0, 0, 0), .25), 'Wood', matrix=M @ M4((sx * (W / 2 - .02), H / 2, sz * (D / 2 - .02))), bevel=.01)
    if lid:
        for k in range(4): p.box((W + .02, .0395, D / 4 - .015), color, 'Wood', matrix=M @ M4((0, H + .00275, -D / 2 + D * (k + .5) / 4)), bevel=.005, vary=.12)   # L2: down onto the slats, same top
    if mark:
        p.box((W * .5, H * .35, .005), mark, 'Paint', matrix=M @ M4((0, H * .5, D / 2 + .014)), bevel=0, vary=0)


def sack(p, at, k=1.0, color='c8b080', rot=0, tie='8a6238'):
    """Lumpy burlap sack, tied at the top."""
    x, y, z = at
    p.lathe([(0, 0), (.2, .01), (.27, .1), (.28, .25), (.24, .4), (.13, .5), (.07, .54), (.09, .6), (.05, .64), (0, .64)],
            color, 'Cloth', (x, y, z), (0, rot, 0), seg=12, exact=True, scale=(k * 1.1, k, k * .9),
            colorfn=lambda c, b: mixc(b, hexc('8a7048'), .25 * max(0, noise.noise(c * 9))))
    p.torus(.07 * k, .016 * k, tie, 'Cloth', (x, y + .54 * k, z), seg=8, rs=4, exact=True)


def barrel(p, at, k=1.0, color=WOOD, band=STEELD, lid=True):
    x, y, z = at
    p.lathe([(.33, 0), (.37, .2), (.4, .45), (.37, .7), (.33, .9), (.3, .9), (.3, .86), (0, .86)], color, 'Wood', (x, y, z), seg=14, exact=True,
            scale=(k, k, k), colorfn=lambda c, b: mixc(b, (0, 0, 0), .18 if int((math.atan2(c.z - z, c.x - x) / math.tau) * 14 + 20) % 2 else 0))
    for yy in (.12, .3, .62, .8): p.torus((.37 if yy in (.3, .62) else .345) * k + .012, .018 * k, band, 'Metal', (x, y + yy * k, z), seg=14, rs=4, exact=True)


def basket(p, at, k=1.0, fill=None, seed=0, n=7, trail=3):
    """Hanging flower basket: chains up to at, wire basket with moss and a spill of flowers below."""
    r = random.Random(seed)
    x, y, z = at
    for a in (0, 2.09, 4.19): p.beam((x, y, z), (x + math.cos(a) * .2 * k, y - .45 * k, z + math.sin(a) * .2 * k), .006, IRON, 'Metal', seg=4)
    p.lathe([(.24, 0), (.2, -.12), (.1, -.2), (0, -.21)], '5a7a3a', 'Leafy', (x, y - .45 * k, z), seg=10, exact=True, scale=(k, k, k))
    p.torus(.245 * k, .012, IRON, 'Metal', (x, y - .45 * k, z), seg=10, rs=4, exact=True)
    for j in range(n):
        a = j / n * math.tau + r.uniform(-.2, .2)
        q = (x + math.cos(a) * .2 * k, y - .42 * k + r.uniform(-.02, .04), z + math.sin(a) * .2 * k)
        blob(p, .09 * k, mixc(hexc('3f7a35'), hexc('6aa84a'), r.random()), 'Leafy', q, scale=(1, .7, 1), seg=6)
        c = (fill or ('e0305a', 'f06aa8', 'ffffff', 'b04ad8', 'f2c230'))[j % 5]
        blob(p, .05 * k, c, 'Paint', (q[0] * 1 + math.cos(a) * .05, q[1] + .05, q[2] + math.sin(a) * .05), scale=(1, .5, 1), seg=5)
    for j in range(trail):
        a = r.uniform(0, math.tau)
        L = r.uniform(.2, .4) * k
        q0 = Vector((x + math.cos(a) * .22 * k, y - .45 * k, z + math.sin(a) * .22 * k))
        p.tube([q0.to_tuple(), (q0 + Vector((math.cos(a) * .05, -L, math.sin(a) * .05))).to_tuple()], .015, '3f7a35', 'Leafy', 4, exact=True)
        blob(p, .04 * k, 'e0305a' if j % 2 else 'ffffff', 'Paint', (q0 + Vector((math.cos(a) * .05, -L, math.sin(a) * .05))).to_tuple(), seg=5)


def potplant(p, at, k=1.0, pot='c0603a', kind=0, seed=0):
    """Terracotta pot with a bushy plant (0), a little topiary ball (1) or a flowering clump (2)."""
    r = random.Random(seed)
    x, y, z = at
    p.lathe([(.16, 0), (.2, .3), (.22, .31), (.22, .36), (.19, .37), (0, .34)], pot, 'Glaze', (x, y, z), seg=12, exact=True, scale=(k, k, k),
            colorfn=lambda c, b: mixc(b, hexc('7a5a3a'), .3 * (1 - _sm((c.y - y) / (.25 * k)))))
    if kind == 1:
        p.tube([(x, y + .3 * k, z), (x, y + .7 * k, z)], .025 * k, '6b4527', 'Wood', 5, exact=True)
        blob(p, .28 * k, '3f7a35', 'Leafy', (x, y + .85 * k, z), seg=10, colorfn=lambda c, b: mixc(b, hexc('7ab84a'), _sm((c.y - y - .75 * k) / (.4 * k))))
    else:
        bush = [(0, .56, 0, .17, 1)]       # L2: (dx, dy, dz, radius, y scale) of each foliage blob, so the flowers sit on it
        for j in range(6):
            a = j / 6 * math.tau + r.uniform(-.3, .3)
            rb = r.uniform(.13, .18); cl = r.random(); hy = .42 + r.uniform(0, .12)
            bush.append((math.cos(a) * .1, hy, math.sin(a) * .1, rb, .85))
            blob(p, rb * k, mixc(hexc('3f7a35'), hexc('6aa84a'), cl), 'Leafy', (x + math.cos(a) * .1 * k, y + hy * k, z + math.sin(a) * .1 * k), scale=(1, .85, 1), seg=6)
        blob(p, .17 * k, '4a8a3a', 'Leafy', (x, y + .56 * k, z), seg=6)
        if kind == 2:
            for j in range(7):
                a = r.uniform(0, math.tau); rr = r.uniform(.05, .2)
                fx, fz = math.cos(a) * rr, math.sin(a) * rr
                fy = r.uniform(.6, .72) - .03
                top = [cy + sy * math.sqrt(R * R - (fx - cx) ** 2 - (fz - cz) ** 2) for cx, cy, cz, R, sy in bush if (fx - cx) ** 2 + (fz - cz) ** 2 < R * R]
                if top: fy = max(top) - .012 + j * .004       # L2: on the foliage surface (some floated up to 3 cm off it)
                blob(p, .05 * k, ('e0305a', 'f2c230', 'f06aa8', 'ffffff')[(j + seed) % 4], 'Paint', (x + fx * k, y + fy * k, z + fz * k), scale=(1, .5, 1), seg=5)


def poster(p, M, w, h, bg, fg, txt=None, seed=0, size=None):
    """A slightly peeling paper poster facing +Z of M: coloured sheet, a beet badge or lettering, a curled corner."""
    p.box((w, h, .006), bg, 'Paint', matrix=M, bevel=0, vary=0)
    p.box((w * .86, h * .08, .004), fg, 'Paint', matrix=M @ M4((0, h * .34, .005)), bevel=0, vary=0)
    if txt: painted(p, txt, size or h * .16, fg, M @ M4((0, -h * .05, .0045)), jitter=.04, seed=seed)     # L2: on the sheet
    p.poly([(w / 2, -h / 2, .004), (w / 2 - w * .18, -h / 2, .004), (w / 2, -h / 2 + h * .14, .004)], [(0, 1, 2)], mixc(hexc(bg), (1, 1, 1), .4), 'Paint', matrix=M @ M4((0, 0, 0)), vary=0)


def frame(a, b, c, d):
    """Matrix whose x runs a->b along a sloped quad (a,b bottom; c,d top above a,b), y is the outward normal."""
    a, b, c, d = Vector(a), Vector(b), Vector(c), Vector(d)
    ex = (b - a).normalized()
    up = ((c + d) / 2 - (a + b) / 2)
    es = (up - ex * up.dot(ex)).normalized()
    n = ex.cross(es)
    if n.y < 0: n = -n; es = -es if False else es
    return ex, es, n


def slates(p, A, B, C, D, colors, row=.55, th=.06, seed=0, piece=(1.8, 3.6)):
    """Rows of overlapping slates on a sloped quad: A,B eave ends, C,D top ends (C above A)."""
    r = random.Random(seed)
    A, B, C, D = Vector(A), Vector(B), Vector(C), Vector(D)
    ex, es, n = frame(A, B, C, D)
    if ex.cross(es).dot(n) < 0: es = -es
    L = ((C + D) / 2 - (A + B) / 2).length
    rows = max(1, int(L / row))
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        tm = (t0 + t1) / 2
        P, Q = A.lerp(C, tm), B.lerp(D, tm)
        wid = (Q - P).length
        cuts = [0]
        while cuts[-1] < wid - piece[0]: cuts.append(min(wid, cuts[-1] + r.uniform(*piece)))
        if wid - cuts[-1] < .3 and len(cuts) > 1: cuts[-1] = wid
        else: cuts.append(wid)
        for u0, u1 in zip(cuts, cuts[1:]):
            c = mixc(hexc(colors[0]), hexc(colors[1]), r.random()) if len(colors) == 2 else hexc(colors[i % len(colors)])
            ctr = P + (Q - P).normalized() * (u0 + u1) / 2 + n * (th / 2 + .01)
            Mx = Matrix((ex, n, es)).transposed().to_4x4()
            Mx.translation = ctr
            p.box((u1 - u0 + .02, th, L / rows * 1.12), c, 'Paint', matrix=Mx @ M4((0, 0, 0), (6, 0, 0)), bevel=0, vary=.04)


def hiproof(p, x0, x1, z0, z1, y0, h, colors, base='4a505a', seed=0, cap=CREAM):
    """Hipped roof over a rectangle (x is the long side). Slates on all four faces, capped hips and ridge."""
    d = (z1 - z0) / 2
    zc = (z0 + z1) / 2
    R0, R1 = (x0 + d, y0 + h, zc), (x1 - d, y0 + h, zc)
    a, b, c_, e = (x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)
    p.poly([a, b, c_, e, R0, R1], [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (3, 2, 1, 0)], base, 'Paint', vary=0)
    slates(p, a, b, R0, R1, colors, seed=seed)
    slates(p, c_, e, R1, R0, colors, seed=seed + 1)
    slates(p, b, c_, R1, R1, colors, seed=seed + 2)
    slates(p, e, a, R0, R0, colors, seed=seed + 3)
    for q, t in ((a, R0), (b, R1), (c_, R1), (e, R0)): p.beam(q, t, .09, cap, 'Paint', square=True, bevel=.02)
    p.beam(R0, R1, .1, cap, 'Paint', square=True, bevel=.02)


def column(p, x, y0, z, h, r=.32, color=CREAM, seg=16):
    """Toy classical column: square plinth, moulded base, swelling shaft, capital with a square abacus."""
    p.box((r * 2.6, .16, r * 2.6), color, 'Rock', (x, y0 + .08, z), bevel=.03)
    p.lathe([(r * 1.15, 0), (r * 1.18, .05), (r * 1.1, .12), (r * 1.0, .16), (r * 1.0, .22)], color, 'Rock', (x, y0 + .16, z), seg=seg, exact=True)
    p.lathe([(r, 0), (r * 1.02, h * .3), (r * .9, h - .5)], color, 'Rock', (x, y0 + .38, z), seg=seg, exact=True)
    p.lathe([(r * .9, 0), (r * .96, .06), (r * .92, .1), (r * 1.25, .26), (r * 1.3, .3)], color, 'Rock', (x, y0 + h - .14, z), seg=seg, exact=True)
    p.box((r * 2.8, .16, r * 2.8), color, 'Rock', (x, y0 + h + .22, z), bevel=.03)


def clockface(p, M, R, hands=None, hpart=None):
    """Clock dial facing +Z of M. hpart (a Part) receives the hands so code can turn them."""
    p.cyl(R, .08, 'f6eedb', 'Paint', matrix=M @ M4((0, 0, .04), (90, 0, 0)) @ Matrix.Diagonal((1, 1, 1, 1)), seg=28)
    q = tmp(); q.torus(R, R * .09, BRASS, 'Metal', (0, 0, 0), (90, 0, 0), seg=28, rs=6, exact=True); merge(p, q, M @ M4((0, 0, .08)))
    for i in range(12):
        a = i / 12 * math.tau
        p.box((R * (.07 if i % 3 else .1), R * (.2 if i % 3 else .26), .03), INK, 'Paint', matrix=M @ M4((math.sin(a) * R * .78, math.cos(a) * R * .78, .09), (0, 0, -math.degrees(a))), bevel=0, vary=0)
    h = hpart or p
    for nm, L, w, ang in (('h', .5, .09, 300), ('m', .78, .06, 60)):
        a = math.radians(ang)
        h.box((R * w, R * L, .03), INK, 'Metal', matrix=M @ M4((math.sin(a) * R * L * .4, math.cos(a) * R * L * .4, .12), (0, 0, -ang)), bevel=0, vary=0)
    blob(h, R * .07, BRASS, 'Metal', M @ Vector((0, 0, .13)), seg=8)


# ---- the Shed ---------------------------------------------------------------------------------------------------------
def shed():
    """Tilly's tool shop. Same footprint as the first game's Barn: 14 x 20 m inside (x +-7, z +-10), 4.4 x 4 m doors at
    both ends (+Z front, -Z back), tool wall on -X, shelf wall on +X, flat inner faces at x = +-6.825 so barn-local
    placements (signs at x -6.68, lamps at 6.72) still sit on the walls. Floor top y 0.09."""
    m = Model('Shed', FOLDER, aodist=1.6, ao=.6)
    W, D, H, R = 14, 20, 4.6, 8.6
    door = (0, 0, 4.4, 4.0)
    cler = [(z, 3.7, 1.9, .62) for z in (-7.5, -2.5, 2.5, 7.5)]
    # stone footing
    r = random.Random(3)
    for sgn in (-1, 1):
        x = -D / 2 - .3
        while x < D / 2 + .2:
            w = r.uniform(1.2, 1.8); w = min(w, D / 2 + .3 - x)
            m.box((.38, .5 + r.uniform(-.05, .04), w - .03), mixc(hexc(STONE), hexc(STONEL), r.random()), 'Rock', (sgn * (W / 2 + .1), .2, x + w / 2), (0, 0, r.uniform(-1.5, 1.5)), bevel=.045, vary=.06)
            x += w
        for half in (-1, 1):
            x = 2.35
            while x < W / 2 + .3:
                w = min(r.uniform(1.0, 1.5), W / 2 + .3 - x)
                m.box((w - .03, .5 + r.uniform(-.05, .04), .38), mixc(hexc(STONE), hexc(STONEL), r.random()), 'Rock', (half * (x + w / 2), .2, sgn * (D / 2 + .1)), bevel=.045, vary=.06)
                x += w
    # walls: green weatherboards outside, warm planks inside
    for z, ry in ((D / 2 + .08, 0), (-D / 2 - .08, 180)):
        hl = [door] + ([(0, 6.4, 1.1, 1.1)] if ry else [])
        clapboard(m, W + .1, H, M4((0, .42, z), (0, ry, 0)), SHEDG, [(0, -.42, 4.4, 4.42)] + ([(0, 5.98, 1.15, 1.15)] if ry else []), gable=(H - .42, R - .42), seed=int(z))
        vplanks(m, W - .3, H, M4((0, 0, z - math.copysign(.22, z)), (0, ry + 180, 0)), 'b98a58', hl, gable=(H, R - .1), seed=7 + int(z), pw=.6, bev=0)
    for x, ry in ((W / 2 + .08, 90), (-W / 2 - .08, -90)):
        clapboard(m, D + .1, H, M4((x, .42, 0), (0, ry, 0)), SHEDG, [(c[0] * (1 if ry > 0 else -1), c[1] - .42, c[2], c[3]) for c in cler], seed=int(x * 3))
        vplanks(m, D - .3, H, M4((x - math.copysign(.22, x), 0, 0), (0, ry + 180, 0)), 'b98a58', [(c[0] * (-1 if ry > 0 else 1), c[1], c[2], c[3]) for c in cler], seed=11 + int(x), pw=.6, bev=0)
    # corner boards, door trims, eave boards
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box((.26, H - .3, .1), CREAM, 'Paint', (sx * (W / 2 + .06), .3 + (H - .3) / 2, sz * (D / 2 + .16)), bevel=.02)
            m.box((.1, H - .31, .26), CREAM, 'Paint', (sx * (W / 2 + .16), .3 + (H - .3) / 2, sz * (D / 2 + .06)), bevel=.02)   # L2: ends 5 mm shy of its pair's
    for z, f in ((D / 2, 1), (-D / 2, -1)):
        for s in (-1, 1):
            m.box((.28, 4.19, .34), CREAM, 'Paint', (s * 2.34, 2.105, z + f * .02), bevel=.03)   # L2: feet 1 cm up, off the planks' (hidden)
            m.box((.12, 3.98, .44), 'b98a58', 'Wood', (s * 2.25, 2.01, z), bevel=.0)      # L2: its foot 2 cm up, not on the trims' and planks'
        m.box((5.0, .3, .34), CREAM, 'Paint', (0, 4.13, z + f * .02), bevel=.03)
        m.box((4.4, .1, .44), 'b98a58', 'Wood', (0, 4.0, z), bevel=0)
        m.box((4.5, .085, .6), '7a5636', 'Wood', (0, .0575, z), bevel=.02)      # threshold (L2: its underside off the planks')
    for x in (-1, 1):
        for i, c in enumerate(cler):
            cz = c[0]
            window(m, M4((x * (W / 2 + .14), c[1], cz), (0, 90 * x, 0)), c[2], c[3], CREAM, (3, 1), sill=True, depth=.3, bev=0)
    # sliding doors, slid open along an iron track
    for z, f in ((D / 2 + .3, 1), (-D / 2 - .3, -1)):
        m.box((10.4, .12, .08), IRON, 'Metal', (0, 4.42, z), bevel=.02)
        for x in (-5.15, 5.15): m.box((.12, .3, .2), IRON, 'Metal', (x, 4.38, z - f * .08), bevel=.02)
        for s in (-1, 1):
            cx = s * 3.55
            vplanks(m, 2.46, 4.1, M4((cx, .1, z), (0, 0 if f > 0 else 180, 0)), BEET, pw=.3, th=.07, seed=20 + s + f, tone=.08)
            M = M4((cx, .1, z + f * .05), (0, 0 if f > 0 else 180, 0))
            for y in (.35, 2.05, 3.75): m.box((2.08, .2, .052), CREAM, 'Paint', matrix=M @ M4((0, y, 0)), bevel=.015)   # L2: rails between the stiles, 4 mm shy
            for k in (-1, 1): m.box((.2, 4.1, .06), CREAM, 'Paint', matrix=M @ M4((k * 1.13, 2.05, 0)), bevel=.015)
            for y0, y1 in ((.45, 1.95), (2.15, 3.65)):
                m.beam((M @ Vector((-1.0, y0, .01))), (M @ Vector((1.0, y1, .01))), .085, CREAM, 'Paint', square=True, bevel=.012)
            for k in (-.7, .7):
                m.cyl(.11, .06, IRON, 'Metal', (cx + k, 4.42, z + f * .08), (90, 0, 0), seg=8)
                m.box((.06, .32, .03), IRON, 'Metal', (cx + k, 4.24, z + f * .07), bevel=.0)
            m.box((.06, .5, .06), IRON, 'Metal', matrix=M @ M4((-s * f * .95, 1.6, .005)), bevel=.012)       # L2: on the planks (it floated 4 cm off)
    # roof: purlins, corrugated sheets with three skylights a side, ridge cap, barge and fascia boards, gutters
    ang = math.degrees(math.atan2(R - H, W / 2))
    Ls = math.hypot(W / 2, R - H) + .75
    for sx in (-1, 1):
        for k in range(5):
            t = (k + .3) / 5.2
            x, y = sx * (W / 2 - t * W / 2), H + t * (R - H)
            m.box((.14, .18, D + .8), WOODD, 'Wood', (x - sx * .03, y - .02, 0), (0, 0, -sx * ang), bevel=.02, vary=.1)
        n = 21
        sw = (D + 1.2) / n
        for i in range(n):
            z = -D / 2 - .6 + (i + .5) * sw
            sky = i in (4, 10, 16)
            Mc = M4((sx * (W / 2 + .75 - Ls / 2) * .985 - sx * .0, H + (R - H) * (1 - (W / 2 + .75 - Ls / 2) / (W / 2)) + .14 + (i % 2) * .02, z), (0, 0, -sx * ang))
            # place sheet centre on the slope
            cx = sx * (W / 2 + .75 - Ls / 2)
            cy = R - abs(cx) * (R - H) / (W / 2) + .16 + (i % 2) * .018
            Mc = M4((cx, cy, z), (0, 0, -sx * ang))
            if sky: corrugated(m, Ls, sw * 1.06, Mc, 'cfe4dc', mat='Glass', seed=i)
            else: corrugated(m, Ls, sw * 1.06, Mc, TIN, rust=.7 if (i * 7 + sx) % 6 == 1 else .12, seed=i * 3 + sx + 5, mat='Tin')
        for z in (-D / 2 - .62, D / 2 + .62):
            m.box((Ls, .3, .07), CREAM, 'Paint', (sx * (W / 2 + .75 - Ls / 2), R - (W / 2 + .75 - Ls / 2) * (R - H) / (W / 2) + .02, z), (0, 0, -sx * ang), bevel=.015)
        m.box((.07, .26, D + 1.3), CREAM, 'Paint', (sx * (W / 2 + .72), H - .36, 0), bevel=.015)
        m.tube([(sx * (W / 2 + .86), H - .42, -D / 2 - .62), (sx * (W / 2 + .86), H - .42, D / 2 + .62)], .11, '9aa2a8', 'Metal', 10, flat=.75, exact=True)
        for z in (-D / 2 - .5, D / 2 + .5):
            m.tube([(sx * (W / 2 + .86), H - .45, z), (sx * (W / 2 + .5), H - .9, z * .985), (sx * (W / 2 + .32), H - 1.3, z * .985), (sx * (W / 2 + .32), .3, z * .985), (sx * (W / 2 + .5), .08, z * .985)], .065, '9aa2a8', 'Metal', 8, curve=2, exact=True)
    for s in (-1, 1): m.box((.55, .05, D + 1.35), TINL, 'Metal', (s * .24, R + .27, 0), (0, 0, -s * 14), bevel=.01)
    # vent cupola with a beet weathervane, and a stove pipe
    cz = 4.5
    m.box((1.5, .25, 1.5), CREAM, 'Paint', (0, R + .35, cz), bevel=.03)
    for s in (-1, 1):
        m.box((1.3, 1.0, .08), SHEDG, 'Wood', (0, R + .95, cz + s * .62), bevel=.015)
        m.box((.086, .99, 1.3), SHEDG, 'Wood', (s * .62, R + .95, cz), bevel=.015)      # L2: tops 5 mm off the other pair's, bevels apart
        for k in range(5):
            m.box((1.0, .05, .1), CREAM, 'Paint', (0, R + .62 + k * .16, cz + s * .66), (s * 30, 0, 0), bevel=0)
            m.box((.1, .05, 1.0), CREAM, 'Paint', (s * .66, R + .62 + k * .16, cz), (0, 0, -s * 30), bevel=0)
    m.lathe([(1.12, 0), (1.12, .06), (.04, .7), (0, .72)], BEET, 'Metal', (0, R + 1.45, cz), seg=4, smooth=False, rot=(0, 45, 0))
    m.tube([(0, R + 2.1, cz), (0, R + 3.1, cz)], .025, IRON, 'Metal', 8)
    for a in (0, 90): m.tube([(-.4, R + 2.5, cz), (.4, R + 2.5, cz)], .012, IRON, 'Metal', 6, rot=(0, a, 0), pos=(0, 0, 0)) if False else m.beam((-.4 * (a == 0), R + 2.5, cz - .4 * (a == 90)), (.4 * (a == 0), R + 2.5, cz + .4 * (a == 90)), .012, IRON, 'Metal', seg=6)
    for x, ch in ((-.45, 'E'), (.45, 'W')): pass
    q = Part('q'); beets.bulb(q, 10, scale=(1.4, 1.4, .5), pos=(0, 0, 0), mat='Metal', fn=lambda c, b: hexc('c8326c'), exact=True); beets.greens(q, 3, 0, .25, .12, 4, (0, .14, 0), 3, 'Metal', .8, across=1)
    merge(m.parts[0], q, M4((.1, R + 2.95, cz), (0, 0, 90)))
    m.tube([(-.4, R + 2.95, cz), (.55, R + 2.95, cz)], .018, IRON, 'Metal', 6)
    m.prism([(0, 0), (.3, .14), (.3, -.14)], .02, IRON, 'Metal', (-.5, R + 2.95, cz), (0, 0, 0))
    sx, sz = 2.6, -6.6
    py = R - abs(sx) * (R - H) / (W / 2)
    m.cyl(.2, R + 1.6 - py, '3a3d42', 'Metal', (sx, (py + R + 1.6) / 2, sz), seg=12)
    m.lathe([(.32, 0), (.34, .05), (.06, .3), (0, .3)], '3a3d42', 'Metal', (sx, R + 1.75, sz), seg=12)
    with keep_rng(m):                                                    # L2: the rain cap stands on three stays (it hovered 15 cm up)
        for a in (30, 150, 270): m.beam((sx + .17 * math.cos(math.radians(a)), R + 1.56, sz + .17 * math.sin(math.radians(a))), (sx + .335 * math.cos(math.radians(a)), R + 1.77, sz + .335 * math.sin(math.radians(a))), .015, '3a3d42', 'Metal', square=True)
    for y in (R + .4, R + 1.2): m.torus(.205, .025, '55585e', 'Metal', (sx, y, sz), seg=12, rs=5, exact=True)
    m.cyl(.45, .06, '55585e', 'Metal', (sx, py + .3, sz), seg=12, rot=(0, 0, -ang))
    # the big hand-painted sign on the front gable
    SM = M4((0, 5.55, D / 2 + .36))
    for i in range(4):
        m.box((8.6 - abs(i - 1.5) * .05, .38, .08), mixc(hexc('f1e2bf'), hexc('e6d2a6'), r.random()), 'Wood', matrix=SM @ M4((r.uniform(-.03, .03), -.57 + i * .38, r.uniform(-.01, .01) * 0)), bevel=.02, vary=.05)   # L2: flush, so the paint sits on every board
    for s in (-1, 1): m.box((.12, 1.75, .1), WOODD, 'Wood', matrix=SM @ M4((s * 3.4, 0, -.08)), bevel=.02)
    for s in (-1, 1):
        m.box((8.73, .09, .05), BEET, 'Paint', matrix=SM @ M4((0, s * .8, .055)), bevel=.012)      # L2: ends 1 cm in from the stiles' outsides
        m.box((.09, 1.69, .044), BEET, 'Paint', matrix=SM @ M4((s * 4.33, 0, .055)), bevel=.012)    # L2: 3 mm inside the rails' faces
    painted(m.parts[0], 'THE SHED', 1.12, 'c2233f', SM @ M4((.3, -.05, .043)), jitter=.05, shadow='3a1a22', seed=4, shz=-.0015)   # L2: on the boards
    bq = Part('bq'); beets.bulb(bq, 14, pos=(0, 0, 0), mat='Paint', exact=True, fn=lambda c, b: mixc(hexc('a3205a'), hexc('d0407a'), max(0, c.x * 3 + .2))); beets.greens(bq, 4, 0, .3, .14, 5, (0, .09, 0), 2, 'Paint', .8, across=1)
    merge(m.parts[0], bq, SM @ M4((-3.55, -.05, .12)) @ Matrix.Diagonal((2.6, 2.6, .5, 1)))
    for s in (-1, 1):      # gooseneck lamps over the sign
        x = s * 2.4
        m.tube([(x, 6.55, D / 2 + .1), (x, 7.0, D / 2 + .35), (x, 6.95, D / 2 + .85)], .03, IRON, 'Metal', 8, curve=3)
        m.lathe([(0, .1), (.06, .09), (.1, 0), (.26, -.16), (.25, -.18), (0, -.06)], SHEDG, 'Metal', (x, 6.88, D / 2 + .88), seg=14, exact=True)
        blob(m, .07, 'ffd37a', 'Emit', (x, 6.75, D / 2 + .88), vary=0)
    # back gable round window
    m.torus(.6, .08, CREAM, 'Paint', (0, 6.55, -D / 2 - .14), (90, 0, 0), seg=20, rs=6, exact=True)
    m.cyl(.56, .03, '35485a', 'WindowPlain', (0, 6.55, -D / 2 - .05), (90, 0, 0), seg=24)
    for a in (0, 90): m.box((1.1, .05, .05), CREAM, 'Paint', (0, 6.55, -D / 2 - .1), (0, 0, a), bevel=0)
    with keep_rng(m): m.box((1.7, .12, .1), 'b98a58', 'Wood', (0, 7.5, -D / 2 + .14), bevel=0)    # L2: a header over the round window carries the short planks
    # inside: floor, wall plates, trusses with knee braces, purlin posts, pendant lamps
    # floor: staggered boards with nail heads, worn paler down the middle where everyone walks
    fr = random.Random(21)
    for i in range(28):
        x = -W / 2 + .25 + i * .5
        cuts = [-D / 2 + .05]
        z = cuts[0] + fr.uniform(1.0, 4.5)
        while z < D / 2 - 1.2: cuts.append(z); z += fr.uniform(2.8, 5.0)
        cuts.append(D / 2 - .05)
        for z0, z1 in zip(cuts, cuts[1:]):
            c = mixc(mixc(hexc('7a5636'), hexc('8f6840'), fr.random()), hexc('a8845a'), math.exp(-(x / 2.6) ** 2) * .3)
            m.box((.48, .12, z1 - z0 - .02), c, 'Wood', (x, .03, (z0 + z1) / 2), bevel=.008, vary=.06)
    m.box((W - .2, .04, D - .2), '2a1e16', 'Wood', (0, -.04, 0), bevel=0)
    # wainscot: painted dado boards and a chair rail round the inside (no deeper than 4 cm, signs sit 15 cm off the wall)
    for x, ry in ((W / 2 - .26, -90), (-W / 2 + .26, 90)):
        m.box((.03, 1.05, D - .6), '4f7a68', 'Paint', (x, .62, 0), bevel=0, colorfn=lambda c, b: mixc(b, hexc('3a5a4c'), .5 if int((c.z + 20) / .3) % 2 == 0 and abs(int((c.z + 20) / .3) * .3 - c.z - 20) < .03 else 0))
        m.box((.05, .07, D - .6), CREAM, 'Paint', (x - math.copysign(.025, x), 1.17, 0), bevel=.012)
        m.box((.05, .12, D - .6), '5a7a6a', 'Paint', (x - math.copysign(.025, x), .15, 0), bevel=.01)
    # string lights zig-zagging between the trusses
    for zA, zB in ((-7.5, -2.5), (-2.5, 2.5), (2.5, 7.5)):
        for sx in (-1, 1):
            a, b_ = Vector((sx * 5.2, H + .05, zA)), Vector((sx * 5.2, H + .05, zB))
            pts = [a.lerp(b_, t) + Vector((0, -.55 * math.sin(t * math.pi), 0)) for t in [j / 8 for j in range(9)]]
            m.tube([q.to_tuple() for q in pts], .01, DARK, 'Rubber', 4, exact=True)
            for j in range(1, 8):
                blob(m, .055, ('ffe08a', 'ff9a7a', '9ae8ff', 'c8ff9a')[(j + int(zA)) % 4], 'Emit', (pts[j] + Vector((0, -.07, 0))).to_tuple(), scale=(1, 1.3, 1), seg=6, vary=0)
    # a pot-bellied stove under the stove pipe, on a brick hearth
    STX, STZ = 2.6, -6.6
    m.box((1.5, .08, 1.5), BRICK, 'Paint', (STX, .13, STZ), bevel=.02, colorfn=lambda c, b: mixc(b, hexc('7a3a2a'), .4 if (int((c.x + 9) / .25) + int((c.z + 20) / .25)) % 2 else 0))
    m.lathe([(.0, 0), (.3, 0), (.34, .06), (.3, .12), (.36, .3), (.42, .55), (.4, .75), (.3, .88), (.32, .92), (.2, .96), (.18, 1.0), (0, 1.0)], '2e3034', 'Metal', (STX, .17, STZ), seg=16, exact=True)
    for a in (45, 135, 225, 315): m.beam((STX + math.cos(math.radians(a)) * .22, .3, STZ + math.sin(math.radians(a)) * .22), (STX + math.cos(math.radians(a)) * .32, .17, STZ + math.sin(math.radians(a)) * .32), .03, '2e3034', 'Metal', seg=5)
    m.box((.3, .26, .05), '1e1f22', 'Metal', (STX, .62, STZ + .41), (-8, 0, 0), bevel=.01)
    m.box((.22, .14, .02), 'ff8a3a', 'Emit', (STX, .6, STZ + .44), (-8, 0, 0), bevel=0, vary=0)
    m.torus(.37, .025, BRASS, 'Metal', (STX, .48, STZ), seg=16, rs=4, exact=True)
    py2 = R - STX * (R - H) / (W / 2) + .2
    m.cyl(.11, py2 - 1.17, '3a3d42', 'Metal', (STX, (1.17 + py2) / 2, STZ), seg=10)
    m.lathe([(.08, 0), (.16, .02), (.17, .14), (.14, .2), (.04, .22), (0, .22)], '5a5e66', 'Metal', (STX + .25, 1.17, STZ + .1), seg=10, exact=True)
    m.tube([(STX + .25, 1.39, STZ + .1), (STX + .34, 1.44, STZ + .19)], .015, '5a5e66', 'Metal', 4, exact=True)
    for s in (-1, 1): m.box((.2, .26, D - .4), WOODD, 'Wood', (s * (W / 2 - .3), H - .1, 0), bevel=.02)
    for z in (-7.5, -2.5, 2.5, 7.5):
        m.box((W - .5, .26, .2), WOODD, 'Wood', (0, H + .05, z), bevel=.02, vary=.1)
        m.box((.18, R - H - .2, .18), WOODD, 'Wood', (0, (H + R) / 2 - .05, z), bevel=.02)
        for s in (-1, 1):
            m.beam((s * (W / 2 - .25), H + .12, z), (s * .1, R - .05, z), .1, WOODD, square=True, bevel=.015)
            m.beam((s * (W / 2 - .3), H - .7, z), (s * (W / 2 - 1.3), H - .02, z), .07, WOODD, square=True, bevel=.012)
            m.beam((s * .08, H + .2, z), (s * 3.3, H + .2 + 3.25 * (R - H) / (W / 2) - .12, z), .07, WOODD, square=True, bevel=.012)
        m.tube([(0, H - .08, z), (0, 3.65, z)], .012, DARK, 'Metal', 6)
        m.lathe([(0, .08), (.05, .07), (.08, .0), (.36, -.22), (.37, -.25), (.33, -.24), (.07, -.04), (0, -.03)], '2f6b55', 'Metal', (0, 3.6, z), seg=10, exact=True)
        blob(m, .08, 'ffe3a0', 'Emit', (0, 3.495, z), vary=0)       # L2: in its socket (it hung 10 cm under the shade)
    m.box((.2, .26, D - .5), WOODD, 'Wood', (0, R - .25, 0), bevel=.02)
    # a rain barrel by the back corner
    m.lathe([(.38, 0), (.42, .3), (.43, .6), (.42, .9), (.38, 1.1), (0, 1.08)], WOOD, 'Wood', (W / 2 + .75, 0, -D / 2 + 1.0))
    for y in (.15, .55, .95): m.torus(.43 - abs(y - .55) * .1, .02, STEELD, 'Metal', (W / 2 + .75, y, -D / 2 + 1.0), seg=14, rs=5, exact=True)
    m.cyl(.36, .02, '2c4a5a', 'Glaze', (W / 2 + .75, 1.06, -D / 2 + 1.0))
    # window boxes under every clerestory window
    for x in (-1, 1):
        for i, c in enumerate(cler):
            flowerbox(m, M4((x * (W / 2 + .2), c[1] - .42, c[0]), (0, 90 * x, 0)), 1.7, ('3f6a4a', BEET, 'c8902a', '3f6a4a')[(i + (x > 0)) % 4], seed=i * 3 + (x > 0), d=.24)
    # front: barrels, crates and sacks on the left of the door, pots and a bench on the right
    FZ = D / 2 + .55
    barrel(m, (-5.3, 0, FZ + .05), 1.0)
    barrel(m, (-6.1, 0, FZ - .1), .9, color='8a5a32')
    crate(m, (-6.4, 0, FZ + .75), (.7, .55, .6), rot=8, mark='c2233f')
    crate(m, (-6.35, .56, FZ + .72), (.6, .45, .5), rot=-6)
    sack(m, (-5.4, 0, FZ + .85), .9, rot=30)
    sack(m, (-4.9, 0, FZ + .55), .75, color='d8c090', rot=-40)
    for k, (x, kind) in enumerate(((5.2, 1), (6.55, 2))):
        potplant(m, (x, 0, FZ), 1.3 if kind == 1 else 1.1, kind=kind, seed=k + 3)
    BZ = M4((5.9, 0, FZ + .2), (0, 180, 0))
    for k in range(3): m.box((1.1, .05, .12), WOODL, 'Wood', matrix=BZ @ M4((0, .44, -.12 + k * .13)), bevel=.012, vary=.12)
    for k in range(2): m.box((1.1, .1, .04), WOODL, 'Wood', matrix=BZ @ M4((0, .62 + k * .14, -.26 - k * .035), (-12, 0, 0)), bevel=.012, vary=.12)   # L2: the top slat on the leaning posts
    for sx in (-1, 1):
        m.box((.06, .44, .06), WOODD, 'Wood', matrix=BZ @ M4((sx * .45, .22, -.05)), bevel=.01)
        m.box((.06, .86, .06), WOODD, 'Wood', matrix=BZ @ M4((sx * .45, .43, -.27), (-8, 0, 0)), bevel=.01)
    # chalkboard of the day's deals, leaning on the wall by the door
    CB = M4((3.3 + 1.9, 0, D / 2 + .32), (-10, -8, 0)) if False else M4((-4.9, 0, D / 2 + .3), (-8, 6, 0))
    for sx in (-1, 1): m.box((.06, 1.25, .05), WOOD, 'Wood', matrix=CB @ M4((sx * .37, .62, 0)), bevel=.01)
    m.box((.68, .8, .03), '2a3a30', 'Paint', matrix=CB @ M4((0, .8, .02)), bevel=.008)
    m.box((.8, .06, .05), WOOD, 'Wood', matrix=CB @ M4((0, 1.22, 0)), bevel=.01)
    painted(m.parts[0], 'OPEN', .2, 'f4f0e4', CB @ M4((0, 1.0, .0365)), jitter=.08, seed=9)       # L2: chalk on the board, not 5 mm off it
    painted(m.parts[0], 'TOOLS', .12, 'f2c230', CB @ M4((0, .72, .0365)), jitter=.08, seed=10)
    for k in range(3): m.box((.4 - k * .08, .02, .005), 'f4f0e4', 'Paint', matrix=CB @ M4((0, .56 - k * .08, .036)), bevel=0, vary=0)
    # a ladder against the -X wall and a woodpile behind it
    for sz in (-1, 1): m.beam((-W / 2 - 1.1, 0, 3.0 + sz * .24), (-W / 2 - .25, 4.2, 3.0 + sz * .24), .04, WOODL, square=True, bevel=.008)
    for k in range(12):
        t = (k + .6) / 12.5
        m.beam((-W / 2 - 1.1 + .85 * t, 4.2 * t, 2.74), (-W / 2 - 1.1 + .85 * t, 4.2 * t, 3.26), .022, WOOD, seg=6)
    wr = random.Random(8)
    for row in range(4):
        for k in range(7 - row):
            z = -6.6 + (k + row * .5) * .36 - 1.0
            y = .18 + row * .31
            rr = wr.uniform(.14, .18)
            L_ = 1.0 + wr.uniform(-.1, .1)
            m.cyl(rr, L_, mixc(hexc('7a5a3a'), hexc('5a3f28'), wr.random()), 'Bark', (-W / 2 - .7, y, z), (0, 0, 90), seg=8)
            m.cyl(rr * .85, .01, 'd8b078', 'Wood', (-W / 2 - .7 - L_ / 2 - .004, y, z), (0, 0, 90), seg=8)
    for sz in (-1, 1): m.box((.08, 1.4, .08), WOODD, 'Wood', (-W / 2 - .7, .7, (-7.77, -5.25)[sz > 0]), bevel=.01)     # L2: stakes at the pile's ends (one stood 1 m off it)
    # weather it: grime toward the ground outside, moss on the stone footing, rain streaks
    inside = lambda co: 0.0 if abs(co.x) < W / 2 - .05 and abs(co.z) < D / 2 - .05 else 1.0
    weather(m, h=1.6, dark=.3, dirt=.12, moss='5f7a3a', mossh=.7, streaks=.05, mask=inside, seed=1)
    return m


# ---- town hall ----------------------------------------------------------------------------------------------------------
def townhall():
    """Two-storey town hall, 16 x 11 m, porch floor y 0.9. The portico (columns, pediment) stands in front at z 5.5-8.6
    and its steps run down to z 10.4. Bobble shelves stand against the facade either side of the door at x +-3.3,
    y 0.9, z 5.55, facing +Z. Front clock in the tower has turnable hands (part ClockHands, pivot at the dial centre)."""
    m = Model('TownHall', FOLDER, aodist=1.6, ao=.6)
    W, Dp, F, H1, H2 = 16, 11, .9, 4.6, 8.4
    z0, z1 = -Dp / 2, Dp / 2
    SAND, SANDL, BR, BRD, SL = 'e4d3b0', 'efe3c8', 'b8604a', '96483a', ('4c5866', '67788a')
    r = random.Random(2)
    # plinth and stone ground floor with rusticated bands, brick upper floor with stone quoins
    m.box((W + .6, F, Dp + .6), STONE, 'Rock', (0, F / 2, 0), bevel=.05)
    m.box((W + .8, .14, Dp + .8), STONEL, 'Rock', (0, F, 0), bevel=.03)
    m.box((W, H1 - F, Dp), SAND, 'Rock', (0, (F + H1) / 2, 0), bevel=.04)
    for k in range(6):
        y = F + .55 + k * .58
        if y < H1 - .3:
            m.box((W + .05, .07, Dp + .05), 'cdbb94', 'Rock', (0, y, 0), bevel=0)      # L2: 6 mm behind the window glass it runs under
    m.box((W + .3, .3, Dp + .3), SANDL, 'Rock', (0, H1 + .1, 0), bevel=.04)
    m.box((W - .2, H2 - H1, Dp - .2), BR, 'Paint', (0, (H1 + H2) / 2, 0), bevel=.03)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for k in range(6):
                y = H1 + .25 + k * .62
                big = k % 2
                m.box((.62 if big else .42, .5, .16), SANDL, 'Rock', (sx * (W / 2 - .2 - (.31 if big else .21)), y + .25, sz * (Dp / 2 - .03)), bevel=.03)   # L2: set 1 cm into the brick
                m.box((.16, .5, .62 if big else .42), SANDL, 'Rock', (sx * (W / 2 - .03), y + .25, sz * (Dp / 2 - .2 - (.31 if big else .21))), bevel=.03)
    # cornice with dentils on the front, parapet
    m.box((W + .7, .32, Dp + .7), SANDL, 'Rock', (0, H2 + .1, 0), bevel=.04)
    m.box((W + .9, .16, Dp + .9), SANDL, 'Rock', (0, H2 + .32, 0), bevel=.03)
    for i in range(int((W + .4) / .6)):
        m.box((.2, .16, .14), SANDL, 'Rock', (-W / 2 - .1 + i * .6, H2 - .13, Dp / 2 + .1), bevel=0)
    hiproof(m, -W / 2 - .4, W / 2 + .4, -Dp / 2 - .4, Dp / 2 + .4, H2 + .4, 2.8, SL, seed=5)
    # windows: arched below, capped above
    def win(M, w, h, arch):
        window(m, M, w, h, 'f6efe0', (2, 3), depth=.14, bev=0)
        if arch:
            m.prism([(math.cos(t) * w / 2, math.sin(t) * w / 2) for t in [i / 10 * math.pi for i in range(11)]], .06, '35485a', 'WindowPlain', matrix=M @ M4((0, h + .04, -.06)))
            m.tube([(math.cos(t) * (w / 2 + .05), h + .04 + math.sin(t) * (w / 2 + .05), .0) for t in [i / 8 * math.pi for i in range(9)]], .06, 'f6efe0', 'Paint', 5, matrix=M, exact=True)
            m.box((.2, .3, .12), SANDL, 'Rock', matrix=M @ M4((0, h + w / 2 + .12, .02)), bevel=.02)
        else:
            m.prism([(-w / 2 - .25, 0), (w / 2 + .25, 0), (0, .45)], .26, SANDL, 'Rock', matrix=M @ M4((0, h + .1, -.07)), bevel=.02)   # L2: back to the brick (same face)
    for x in (-6.4, 6.4):
        win(M4((x, F + .5, z1 + .1)), 1.3, 2.0, True); win(M4((x, H1 + .75, z1 + .1)), 1.3, 1.9, False)
    for x in (-3.3, 0, 3.3): win(M4((x, H1 + .75, z1 + .1)), 1.3, 1.9, False)
    for x in (-5.5, -2, 2, 5.5):
        win(M4((x, F + .5, z0 - .1), (0, 180, 0)), 1.3, 2.0, True); win(M4((x, H1 + .75, z0 - .1), (0, 180, 0)), 1.3, 1.9, False)
    for sx in (-1, 1):
        for z in (-3.0, 0, 3.0):
            win(M4((sx * (W / 2 + .1), F + .5, z), (0, 90 * sx, 0)), 1.3, 2.0, True); win(M4((sx * (W / 2 + .1), H1 + .75, z), (0, 90 * sx, 0)), 1.3, 1.9, False)
    # the front door: panelled double doors under a fanlight
    D0 = M4((0, F, z1))
    m.box((2.6, 3.5, .3), SANDL, 'Rock', matrix=D0 @ M4((0, 1.75, .05)), bevel=.04)
    for s_ in (-1, 1):
        m.box((.98, 2.9, .1), '4a2a1e', 'Wood', matrix=D0 @ M4((s_ * .5, 1.45, .2)), bevel=.02)
        for y in (.75, 2.05): m.box((.66, .9, .06), '5e3826', 'Wood', matrix=D0 @ M4((s_ * .5, y, .26)), bevel=.03)
        blob(m, .05, BRASS, 'Metal', D0 @ Vector((s_ * .12, 1.45, .3)), seg=8)
    m.prism([(math.cos(t) * 1.0, math.sin(t) * .55) for t in [i / 10 * math.pi for i in range(11)]], .05, '35485a', 'WindowPlain', matrix=D0 @ M4((0, 2.95, .22)))
    # bronze plaque and notice board on the porch wall
    m.box((.9, .6, .05), '8a5a2a', 'Metal', matrix=D0 @ M4((-1.7, 3.0, .03)) if False else M4((-1.75, F + 2.95, z1 + .03)), bevel=.02)
    # portico: steps, porch floor, columns, entablature, pediment with the town name
    PZ0, PZ1, PW = z1, 8.6, 11.0
    m.box((PW, F, PZ1 - PZ0), STONE, 'Rock', (0, F / 2, (PZ0 + PZ1) / 2), bevel=.04)
    m.box((PW + .2, .12, PZ1 - PZ0 + .2), STONEL, 'Rock', (0, F - .04, (PZ0 + PZ1) / 2), bevel=.03)
    for i in range(4):
        y = F * (4 - i) / 5
        m.box((PW - 1.6 - i * .0, y, .48), mixc(hexc(STONEL), hexc(STONE), i * .2), 'Rock', (0, y / 2, PZ1 + .24 + i * .46), bevel=.03)
    for sx in (-1, 1):
        m.box((.8, F + .5, 2.3), STONE, 'Rock', (sx * (PW / 2 - .8), (F + .5) / 2, PZ1 + .95), bevel=.05)
        m.lathe([(.36, 0), (.36, .1), (.26, .2), (.3, .55), (.2, .78), (0, .82)], STONEL, 'Rock', (sx * (PW / 2 - .8), F + .5, PZ1 + .95), seg=10, exact=True)
    CH = H2 - F - .9
    for x in (-4.4, -1.5, 1.5, 4.4): column(m, x, F, 8.05, CH, .34, 'f3ead6')
    for x in (-4.4, 4.4): column(m, x, F, 6.0, CH, .3, 'f3ead6')
    EY = F + CH + .3
    m.box((PW - .4, .7, PZ1 - PZ0 + .2), SANDL, 'Rock', (0, EY + .35, (PZ0 + PZ1) / 2 + .1), bevel=.04)
    m.box((PW, .2, PZ1 - PZ0 + .5), SANDL, 'Rock', (0, EY + .78, (PZ0 + PZ1) / 2 + .2), bevel=.03)
    m.box((PW - 1.0, .06, PZ1 - PZ0 - .4), 'e8dcc0', 'Paint', (0, EY - .02, (PZ0 + PZ1) / 2 - .1), bevel=0)
    m.box((PW - 1.2, .4, .06), 'c9a34a', 'Paint', (0, EY + .35, PZ1 + .225), bevel=.01)      # L2: on the frieze (it floated 10 cm off)
    painted(m.parts[0], 'TOWN HALL', .34, '5a2a1a', M4((0, EY + .35, PZ1 + .2565)), jitter=0, seed=3)
    PY = EY + .88
    m.prism([(-PW / 2, 0), (PW / 2, 0), (0, 2.1)], 1.0, 'efe3c8', 'Rock', (0, PY, PZ1 - .2), bevel=.03)
    for s_ in (-1, 1):
        a = math.degrees(math.atan2(2.1, PW / 2))
        m.box((PW / 2 * 1.08 + .3, .22, 1.3), SANDL, 'Rock', (s_ * PW / 4, PY + 1.08, PZ1 - .2), (0, 0, -s_ * a), bevel=.03)
    m.box((PW + .3, .2, 1.3), SANDL, 'Rock', (0, PY + .05, PZ1 - .2), bevel=.03)
    for k in range(6):
        y = PY + 2.1 * (1 - (k + .5) / 6)
        hw = PW / 2 * ((k + .5) / 6)
    bq = Part('bq'); beets.bulb(bq, 14, exact=True, mat='Paint', fn=lambda c, b: mixc(hexc('c8a040'), hexc('f2cf6a'), max(0, min(1, c.x * 4 + .5)))); beets.greens(bq, 5, 0, .3, .13, 5, (0, .09, 0), 2, 'Metal', .8, across=1)
    merge(m.parts[0], bq, M4((0, PY + .95, PZ1 + .32)) @ Matrix.Diagonal((3.2, 3.2, .6, 1)))
    for sx in (-1, 1):      # laurel sprays either side of the beet
        for k in range(9):
            t = k / 8
            x, y = sx * (.6 + t * 2.2), PY + .9 - t * .55 + math.sin(t * 3) * .12
            for q in (-1, 1): blob(m, .13 - t * .05, mixc(hexc('5f8a3a'), hexc('8ab04a'), (k % 3) / 3), 'Paint', (x, y + q * .1, PZ1 + .3), scale=(1.6, .7, .5), rot=(0, 0, sx * q * 35), seg=5)
    # the portico roof, sloping back from the pediment to the main roof
    for sx in (-1, 1):
        a0, b0 = (0, PY + 2.2, PZ1 + .45), (sx * (PW / 2 + .2), PY + .12, PZ1 + .45)
        a1, b1 = (0, PY + 2.2, PZ0 - .2), (sx * (PW / 2 + .2), PY + .12, PZ0 - .2)
        m.poly([a0, b0, b1, a1], [(0, 1, 2, 3)], '4a505a', 'Paint', vary=0)
        slates(m, b1, b0, a1, a0, SL, seed=9 + sx)
    m.beam((0, PY + 2.3, PZ1 + .45), (0, PY + 2.3, PZ0 + 1.6), .1, CREAM, 'Paint', square=True, bevel=.02)
    # tower with clocks, dome, flag
    TY = H2 + 2.0
    m.box((3.4, 3.4, 3.4), SANDL, 'Rock', (0, TY + 1.0, -.5), bevel=.04)
    m.box((3.0, .3, 3.0), SANDL, 'Rock', (0, H2 + 1.5, -.5), bevel=.04)
    m.box((3.7, .3, 3.7), 'e8dcc0', 'Rock', (0, TY + 2.8, -.5), bevel=.04)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.36, 3.4, .36), 'f6efe0', 'Rock', (sx * 1.6, TY + 1.0, -.5 + sz * 1.6), bevel=.03)
    hands = m.part('ClockHands', (0, TY + 1.15, 1.32))
    for k in range(4):
        q = M4((0, TY + 1.15, -.5), (0, k * 90, 0)) @ M4((0, 0, 1.72))
        clockface(m.parts[0], q, .95, hpart=hands if k == 0 else None)
    m.lathe([(1.75, 0), (1.75, .2), (1.6, .3), (1.45, .9), (1.05, 1.6), (.55, 2.0), (.2, 2.2), (.12, 2.6), (.22, 2.7), (0, 2.9)], '3f8a7a', 'Metal', (0, TY + 2.95, -.5), seg=16, exact=True, colorfn=lambda c, b: mixc(b, hexc('5fb0a0'), .35 if int((math.atan2(c.z + .5, c.x) / math.tau * 16) % 2) else 0))
    m.tube([(0, TY + 5.8, -.5), (0, TY + 8.0, -.5)], .05, IRON, 'Metal', 8, exact=True)
    card(m, [(0, 0, 0), (1.5, -.15, .1), (1.5, .65, .1), (0, .75, 0)], BEET, 'Cloth', pos=(.05, TY + 7.1, -.5), colorfn=lambda c, b: hexc('f2c230') if abs(c.y - .3) < .12 else b)
    blob(m, .1, GOLD, 'Metal', (0, TY + 8.05, -.5), seg=8)
    # flower boxes under the upper front windows and two lamps by the door
    for x in (-6.4, 6.4, -3.3, 3.3, 0):
        m.box((1.5, .25, .3), '3f6a4a', 'Wood', (x, H1 + .55, z1 + .25), bevel=.03)
        for k in range(6): blob(m, .1, ('e0305a', 'f2c230', 'f06aa8', 'ffffff')[(k + int(x)) % 4], 'Paint', (x - .6 + k * .24, H1 + .74, z1 + .25 + (k % 2) * .06), seg=6)
    for sx in (-1, 1):
        lantern_head(m, (sx * 1.6, F + 2.55, z1 + .45), .7)
        m.tube([(sx * 1.6, F + 2.5, z1 + .06), (sx * 1.6, F + 2.48, z1 + .45)], .03, IRON, 'Metal', 6, exact=True)
    # flower boxes under the lower side and back windows too
    for sx in (-1, 1):
        for z in (-3.0, 0, 3.0): flowerbox(m, M4((sx * (W / 2 + .12), F + .22, z), (0, 90 * sx, 0)), 1.4, '3f6a4a', seed=int(z) + sx * 5, d=.24)
    # brick chimneys with pots on the back slopes
    for sx in (-1, 1):
        cx, cz = sx * 5.4, -2.4
        m.box((1.0, 3.2, .8), BRD, 'Paint', (cx, 10.6, cz), bevel=.03,
              colorfn=lambda c, b: mixc(b, hexc('7a3a2a'), .35 if (int((c.y + 9) / .18) % 2 == 0) ^ (int((c.x + 9) / .3) % 2 == 0) else 0))
        m.box((1.16, .16, .96), SANDL, 'Rock', (cx, 12.2, cz), bevel=.03)
        for dx in (-.22, .22):
            m.lathe([(.12, 0), (.13, .32), (.16, .36), (.16, .42), (.1, .42)], 'b86a4a', 'Glaze', (cx + dx, 12.28, cz), seg=10, exact=True)
    # banners hanging between the front columns
    for sx in (-1, 1):
        x = sx * 2.95
        BN = M4((x, EY - .1, 8.1))
        m.cyl(.035, 1.3, BRASS, 'Metal', matrix=BN @ M4((0, 0, 0), (0, 0, 90)), seg=8)
        for e in (-1, 1): blob(m, .06, GOLD, 'Metal', (BN @ Vector((e * .67, 0, 0))).to_tuple(), seg=6)
        vs = [(-.5, 0, 0), (.5, 0, 0), (.5, -2.0, 0), (0, -2.35, 0), (-.5, -2.0, 0)]
        card(m, [(BN @ Vector(q)).to_tuple() for q in vs], '8a1a48', 'Cloth', colorfn=lambda c, b: hexc(GOLD) if abs(c.x) > .42 or (-2.0 < c.y < -1.88) else b)
        bq = Part('bq'); beets.bulb(bq, 12, exact=True, mat='Paint', fn=lambda c, b: mixc(hexc('c8a040'), hexc('f2cf6a'), max(0, min(1, c.x * 4 + .5)))); beets.greens(bq, 4, 0, .3, .13, 5, (0, .09, 0), 2, 'Paint', .8, across=1)
        merge(m.parts[0], bq, BN @ M4((0, -.95, .02)) @ Matrix.Diagonal((2.2, 2.2, .3, 1)))
    # topiaries at the top of the steps, pots of geraniums down them
    for sx in (-1, 1):
        potplant(m, (sx * 4.9, F, 8.9), 1.5, kind=1, seed=sx + 4)
        for k in range(2): potplant(m, (sx * (PW / 2 - 1.15 - k * .0), F * (4 - (k * 2 + 1)) / 5, PZ1 + .5 + (k * 2 + 1) * .46 - .2), .9, kind=2, seed=k + sx * 7)
    # a notice board on the porch pier, plastered with posters
    NBm = M4((-PW / 2 + .8, F + .5, PZ1 + 2.12))
    for sx in (-1, 1): m.box((.08, 1.7, .08), WOODD, 'Wood', matrix=NBm @ M4((sx * .5, 1.4, 0)), bevel=.012)
    m.box((1.1, .8, .06), '6b4527', 'Wood', matrix=NBm @ M4((0, 1.9, 0)), bevel=.02)
    m.box((.9, .7, .02), 'c8a070', 'Cloth', matrix=NBm @ M4((0, 1.9, .03)), bevel=0)        # L2: inside the posts
    m.prism([(-.65, 0), (.65, 0), (0, .25)], .1, BEET, 'Paint', matrix=NBm @ M4((0, 2.28, 0)), bevel=.01)
    poster(m.parts[0], NBm @ M4((-.24, 1.95, .045), (0, 0, 4)), .38, .5, 'f6efe0', 'c2233f', 'FAIR', seed=1, size=.09)
    poster(m.parts[0], NBm @ M4((.22, 1.86, .045), (0, 0, -5)), .36, .44, 'f2d27a', '3a6ab0', 'LOST', seed=2, size=.08)
    weather(m, h=1.4, dark=.22, dirt=.1, moss='6a8a4a', mossh=.6, streaks=.05, seed=2)
    return m


def bobbleshelf():
    """The Mayor's display case, 2.2 m wide. 15 slots: shelf tops at y 0.86, 1.46, 2.06, slot x = -0.8 .. 0.8 step 0.4,
    slot z 0.0 (the shelves are 0.36 deep, centred on z 0). Front faces +Z."""
    m = Model('BobbleShelf', FOLDER, aodist=.5)
    DW = '5a3422'
    for s in (-1, 1): m.box((.1, 2.5, .44), DW, 'Wood', (s * 1.1, 1.25, 0), bevel=.02)
    m.box((2.3, .14, .5), DW, 'Wood', (0, 2.55, 0), bevel=.025)
    m.box((2.4, .08, .56), BRASS, 'Metal', (0, 2.65, 0), bevel=.015)
    m.box((2.2, .4, .4), DW, 'Wood', (0, .2, 0), bevel=.02)
    m.box((2.1, 2.2, .04), '7a1838', 'Cloth', (0, 1.4, -.19), bevel=0)
    for y in (.86, 1.46, 2.06):
        m.box((2.1, .05, .38), 'c99a5f', 'Wood', (0, y - .025, 0), bevel=.01)
        m.box((2.1, .05, .03), BRASS, 'Metal', (0, y - .03, .19), bevel=0)
        for k in range(5):
            x = -.8 + k * .4
            m.cyl(.11, .02, 'e8d6a8', 'Paint', (x, y + .01, 0), seg=10)
    m.box((1.3, .22, .03), BRASS, 'Metal', (0, .26, .215), bevel=.01)
    painted(m.parts[0], "MAYOR'S COLLECTION", .11, INK, M4((0, .26, .232)), jitter=0, seed=1)
    m.prism([(-1.15, 0), (1.15, 0), (0, .35)], .1, DW, 'Wood', (0, 2.69, 0), bevel=.02)
    blob(m, .07, GOLD, 'Metal', (0, 3.05, 0), seg=8)
    return m


# ---- Beet Rail -----------------------------------------------------------------------------------------------------------
GAUGE = 1.2      # rail centres; the train's y 0 is the rail top


def wheelset(P, z, r, color=RED, spokes=8):
    """An axle with two spoked wheels, centred at (0, r, z), turning about X."""
    for sx in (-1, 1):
        x = sx * GAUGE / 2
        # TR2-A: the tyre's flange (the r + .05 lip) on the inside of each rail, as on a real wheel. Both tyres were turned
        # the same way, so the -X wheels had theirs outside the rail, hanging 5 cm down over its outer face: from that side
        # (the arrival's camera) every wheel looked as if it ran beside the rail instead of on it
        P.lathe([(r - .07, -.06), (r, -.06), (r, .04), (r + .05, .05), (r + .05, .08), (r - .07, .08)], '5a5e66', 'Metal', (x, r, z), (0, 0, 90 * sx), seg=18, exact=True, smooth=True)
        P.lathe([(r - .06, -.02), (r * .3, -.02), (r * .2, -.07), (0, -.07)], color, 'Paint', (x, r, z), (0, 0, 90 * sx), seg=12, exact=True)
        for k in range(spokes):
            a = k / spokes * 360
            P.box((.05, r - .1, .07), color, 'Paint', matrix=M4((x, r, z), (a, 0, 0)) @ M4((0, (r - .1) / 2 + .05, 0)), bevel=0)
        P.lathe([(0, -.1), (.1, -.1), (.12, -.06), (.12, .04), (0, .04)], BRASS, 'Metal', (x - sx * .02, r, z), (0, 0, -90 * sx), seg=10, exact=True)
        P.prism([(math.cos(t) * (r - .08), math.sin(t) * (r - .08)) for t in [math.pi * (1.15 + i / 8 * .7) for i in range(9)]], .06, color, 'Paint', matrix=M4((x, r, z), (0, 90, 0)))   # L2: proud of the spokes
    P.cyl(.06, GAUGE, '3a3d44', 'Metal', (0, r, z), (0, 0, 90), seg=8)


def loco(P, wheels):
    """Little tank engine, front +Z, 5.2 m long. wheels(i, z, r) returns the Part each wheelset goes into."""
    BO, BOL = 'b02a5e', 'd04a7e'
    for i, z in enumerate((1.45, .25, -.95)): wheelset(wheels(i, z, .55), z, .55)
    for sx in (-1, 1):
        P.box((.08, .55, 4.6), '2f3238', 'Metal', (sx * .42, .78, .2), bevel=.01)
        P.box((2.1, .1, 5.0), '2f3238', 'Metal', (0, 1.12, .15), bevel=.02) if sx > 0 else None
        P.box((.05, .25, 4.9), BO, 'Paint', (sx * 1.05, 1.0, .15), bevel=.01)
        P.box((.04, .04, 4.9), CREAM, 'Paint', (sx * 1.075, 1.0, .15), bevel=0)
        P.cyl(.26, .9, '2f6b55', 'Metal', (sx * .9, .72, 2.1), (90, 0, 0), seg=12, bevel=.03)
        P.box((.3, .3, .5), '2f3238', 'Metal', (sx * .9, 1.32, 1.0), bevel=.04)      # sand boxes
        P.tube([(sx * .62, 2.0, -.55), (sx * .74, 2.0, 1.9)], .02, BRASS, 'Metal', 6, exact=True)
        for z in (-.2, .6, 1.4): P.tube([(sx * .62, 2.0, z), (sx * .7, 1.97, z)], .015, BRASS, 'Metal', 4, exact=True)
    P.box((2.2, .4, .16), RED, 'Paint', (0, .95, 2.68), bevel=.03)
    for sx in (-1, 1):
        P.lathe([(.06, 0), (.06, .2), (.16, .22), (.16, .3), (0, .31)], '3a3d44', 'Metal', (sx * .72, .95, 2.76), (90, 0, 0), seg=10, exact=True)
        P.lathe([(.06, 0), (.06, .2), (.16, .22), (.16, .3), (0, .31)], '3a3d44', 'Metal', (sx * .72, .95, -2.42), (-90, 0, 0), seg=10, exact=True)
    P.box((2.1, .3, .14), RED, 'Paint', (0, .95, -2.38), bevel=.03)
    for sx in (-1, 1):      # cowcatcher: a slatted wedge
        P.poly([(0, .14, 3.3), (sx * 1.0, .14, 2.78), (sx * 1.0, .78, 2.76), (0, .78, 2.92)], [(0, 1, 2, 3)], '3a3d44', 'Metal', vary=0)
        for k in range(4):
            t = (k + .5) / 4
            P.beam((sx * t * 1.0, .14, 3.3 - t * .52), (sx * t * 1.0, .8, 2.92 - t * .16), .03, RED, 'Paint', square=True)
    P.beam((-1.0, .14, 2.78), (1.0, .14, 2.78), .04, RED, 'Paint', square=True)
    # boiler, smokebox, chimney, dome
    P.lathe([(.72, 0), (.72, 2.6)], BO, 'Paint', (0, 1.9, -.6), (90, 0, 0), seg=20, exact=True, colorfn=lambda c, b: mixc(b, hexc(BOL), max(0, c.y - 2.1) * .8))
    for z in (-.35, .45, 1.25, 1.95): P.torus(.73, .035, BRASS, 'Metal', (0, 1.9, z), (90, 0, 0), seg=20, rs=6, exact=True)
    P.lathe([(.78, 0), (.78, .62), (.7, .66), (0, .66)], '34363c', 'Metal', (0, 1.9, 2.0), (90, 0, 0), seg=20, exact=True)
    P.lathe([(.6, 0), (.62, .04), (.5, .1), (0, .12)], '45484f', 'Metal', (0, 1.9, 2.66), (90, 0, 0), seg=16, exact=True)
    P.box((.5, .05, .06), BRASS, 'Metal', (0, 1.9, 2.8), bevel=0)
    for y in (1.6, 2.2): P.box((.9, .06, .04), '2a2b30', 'Metal', (-.1, y, 2.78), bevel=0)
    P.lathe([(.28, 0), (.24, .3), (.22, .7), (.3, .92), (.42, 1.05), (.44, 1.12), (.32, 1.12), (.28, 1.0)], '2c2e33', 'Metal', (0, 2.5, 2.3), seg=14, exact=True)
    P.torus(.43, .03, 'c07a3a', 'Metal', (0, 3.6, 2.3), seg=14, rs=5, exact=True)
    P.lathe([(.42, 0), (.38, .2), (.28, .42), (.12, .52), (0, .54)], BRASS, 'Metal', (0, 2.45, .75), seg=14, exact=True)
    P.lathe([(.22, 0), (.22, .25), (.12, .3), (.05, .5), (0, .5)], BRASS, 'Metal', (0, 2.5, -.25), seg=10, exact=True)
    lantern_head(P, (0, 2.75, 2.6), .55, 'fff0b0', '2c2e33')
    for sx in (-1, 1):
        q = M4((sx * .74, 1.85, .6), (0, 90 * sx, 0))
        P.box((1.4, .3, .04), BRASS, 'Metal', matrix=q, bevel=.01)
        painted(P, 'BEET EXPRESS', .17, '3a1020', q @ M4((0, 0, .0215)), jitter=0, seed=2)
    # cab
    CZ0, CZ1 = -2.45, -.55
    for sx in (-1, 1):
        P.box((.08, .8, CZ1 - CZ0), BO, 'Paint', (sx * 1.0, 1.55, (CZ0 + CZ1) / 2), bevel=.02)
        P.box((.1, .06, CZ1 - CZ0 + .04), CREAM, 'Paint', (sx * 1.0, 1.95, (CZ0 + CZ1) / 2), bevel=0)
        for z in (CZ0 + .1, CZ1 - .1): P.box((.1, 1.35, .2), BO, 'Paint', (sx * 1.0, 2.62, z), bevel=.02)     # L2: 1 cm proud of the cab side
        P.box((.08, .3, CZ1 - CZ0), BO, 'Paint', (sx * 1.0, 3.15, (CZ0 + CZ1) / 2), bevel=.02)
        P.tube([(sx * 1.05, 1.3, CZ0 + .32), (sx * 1.05, 2.6, CZ0 + .32)], .025, BRASS, 'Metal', 6, exact=True)
    for z in (CZ1, CZ0):
        P.box((2.08, 1.95, .1), BO, 'Paint', (0, 2.25, z), bevel=.02) if z == CZ0 else None
        if z == CZ1:
            P.box((2.08, .5, .1), BO, 'Paint', (0, 3.05, z), bevel=.02)
            for sx in (-1, 1): P.box((.45, 1.0, .1), BO, 'Paint', (sx * .82, 2.4, z), bevel=.02)
    for sx in (-1, 1):
        P.torus(.2, .045, BRASS, 'Metal', (sx * .55, 2.85, CZ1 + .06), (90, 0, 0), seg=14, rs=5, exact=True)
        P.cyl(.18, .02, '35485a', 'WindowPlain', (sx * .55, 2.85, CZ1 + .05), (90, 0, 0), seg=14)
        P.torus(.18, .04, BRASS, 'Metal', (sx * .5, 2.65, CZ0 - .06), (90, 0, 0), seg=14, rs=5, exact=True)
    P.prism([(math.sin(t) * 1.2, math.cos(t) * .28) for t in [-math.pi / 2 + i / 10 * math.pi for i in range(11)]] + [(1.2, -.08), (-1.2, -.08)], 2.3, '2f6b55', 'Paint', (0, 3.32, (CZ0 + CZ1) / 2), bevel=.02)
    P.box((1.9, .4, .5), '1e1e22', 'Rock', (0, 1.5, CZ0 - .3), bevel=.05, jit=.0)      # coal
    r = random.Random(3)
    for k in range(10): blob(P, .14, '1e1e22', 'Rock', (r.uniform(-.8, .8), 1.75, CZ0 - .3 + r.uniform(-.15, .15)), seg=5)
    P.box((2.0, .5, .08), BO, 'Paint', (0, 1.5, CZ0 - .58), bevel=.02)
    P.tube([(.25, 3.0, -.75), (.25, 3.3, -.75)], .04, BRASS, 'Metal', 6, exact=True)
    P.lathe([(.05, 0), (.08, .15), (.06, .2), (0, .22)], BRASS, 'Metal', (.25, 3.3, -.75), seg=8, exact=True)


def carriage(P, wheels, z0=-3.35):
    """One teal-and-cream carriage behind the engine, 5.8 m long, with a door on each side."""
    L, z1 = 5.8, z0 - 5.8
    zc = (z0 + z1) / 2
    for i, z in enumerate((z0 - 1.1, z1 + 1.1)): wheelset(wheels(3 + i, z, .42), z, .42, '2f3238', 6)
    P.box((2.1, .3, L - .2), '2f3238', 'Metal', (0, .85, zc), bevel=.02)
    for sx in (-1, 1):
        P.box((.1, .4, 1.4), '2f3238', 'Metal', (sx * .78, .55, z0 - 1.1), bevel=.02)
        P.box((.1, .4, 1.4), '2f3238', 'Metal', (sx * .78, .55, z1 + 1.1), bevel=.02)
        for z in (z0 - 1.1, z1 + 1.1):
            for dz in (-.35, .35): P.cyl(.1, .3, '3a3d44', 'Metal', (sx * .78, .62, z + dz), seg=8)
    P.box((2.3, 1.0, L), TEAL, 'Paint', (0, 1.5, zc), bevel=.04)
    P.box((2.3, 1.0, L), CREAM, 'Paint', (0, 2.5, zc), bevel=.04)
    P.box((2.36, .08, L + .04), BRASS, 'Metal', (0, 2.0, zc), bevel=.01)
    for sx in (-1, 1):
        for zz in (z0 - .9, z0 - 2.0, z1 + 2.0, z1 + .9):
            window(P, M4((sx * 1.18, 2.15, zz), (0, 90 * sx, 0)), .85, .65, '2f6b55', (1, 1), sill=False, depth=.08)
        D = M4((sx * 1.18, 1.05, zc), (0, 90 * sx, 0))
        P.box((.8, 1.8, .06), TEAL, 'Paint', matrix=D @ M4((0, .9, .02)), bevel=.02)
        window(P, D @ M4((0, 1.05, .05)), .5, .55, CREAM, (1, 1), sill=False, depth=.06)
        P.box((.06, .2, .06), BRASS, 'Metal', matrix=D @ M4((-.28, .85, .075)), bevel=0)          # L2: on the door
        P.box((.8, .08, .515), '2f3238', 'Metal', matrix=D @ M4((0, -.25, .1175)), bevel=.01)    # L2: the step reaches the frame
        for z in (z0 - .5, z1 + .5, zc - 1.0, zc + 1.0):
            P.box((.03, .7, .03), CREAM, 'Paint', (sx * 1.165, 1.5, z), bevel=0)
        P.box((.03, .03, L - .4), CREAM, 'Paint', (sx * 1.165, 1.88, zc), bevel=0)
        P.box((.03, .03, L - .4), CREAM, 'Paint', (sx * 1.165, 1.12, zc), bevel=0)
    P.prism([(math.sin(t) * 1.3, math.cos(t) * .38) for t in [-math.pi / 2 + i / 12 * math.pi for i in range(13)]] + [(1.3, -.06), (-1.3, -.06)], L + .3, 'd8d4cc', 'Paint', (0, 3.06, zc), bevel=.02)
    for k in range(3): P.lathe([(.12, 0), (.12, .12), (.18, .14), (.16, .2), (0, .2)], '8d949c', 'Metal', (0, 3.4, zc - 1.8 + k * 1.8), seg=8, exact=True)
    for z, f in ((z0, 1), (z1, -1)):
        P.box((2.0, .1, .5), '2f3238', 'Metal', (0, 1.0, z + f * .25), bevel=.02)
        for sx in (-1, 1):
            P.tube([(sx * .95, 1.05, z + f * .48), (sx * .95, 1.85, z + f * .48), (sx * .55, 1.85, z + f * .48)], .025, BRASS, 'Metal', 6, exact=True)
            P.lathe([(.06, 0), (.06, .2), (.15, .22), (.15, .28), (0, .29)], '3a3d44', 'Metal', (sx * .72, .9, z + f * .45), (90 * f, 0, 0), seg=10, exact=True)
        P.box((.8, 1.7, .05), TEAL, 'Paint', (0, 1.95, z + f * .02), bevel=.02)
    P.beam((0, .9, z0 + .95), (0, .9, z0 + .4), .06, '3a3d44', 'Metal', seg=6)


def station():
    """Beet Rail halt: a 16 x 4.5 m platform (top y 0.9), canopy, bench, ticket booth, name board, and a short track at
    the back (rails at z -3.15 / -4.35, rail top y 0.22, along X, buffer stop at x +9). Entrance steps face +Z.
    NameBoard is a blank board (face centre (5.8, 2.35, 3.08), facing +Z, 2.6 x 0.6 m) for the area's name."""
    m = Model('Station', FOLDER, aodist=1.2, ao=.6)
    r = random.Random(5)
    PL, PD, PH = 16, 4.5, .9
    m.box((PL, PH - .1, PD), BRICK, 'Paint', (0, (PH - .1) / 2, 0), bevel=.03)
    for k in range(3): m.box((PL + .02, .04, PD + .02), '8a4030', 'Paint', (0, .2 + k * .22, 0), bevel=0)
    for i in range(16):
        for j in range(4):
            m.box((.98, .1, 1.0), mixc(hexc('b8b2a4'), hexc('d4cfc2'), r.random()), 'Rock', (-PL / 2 + .5 + i, PH - .05, -PD / 2 + .62 + j * 1.0 + .25), bevel=0)
    m.box((PL, .12, .45), STONEL, 'Rock', (0, PH - .04, -PD / 2 + .1), bevel=.02)
    m.box((PL - .1, .02, .14), 'f2c230', 'Paint', (0, PH + .03, -PD / 2 + .22), bevel=0)
    for k in range(3):
        y = PH * (3 - k) / 4
        m.box((4.0, y, .45), mixc(hexc(STONEL), hexc(STONE), k * .3), 'Rock', (0, y / 2, PD / 2 + .22 + k * .44), bevel=.03)
    # track and buffer stop
    for i in range(19): m.box((.24, .124, 2.1), mixc(hexc('6b4a2e'), hexc('4a3220'), r.random()), 'Wood', (-9 + i * 1.0, .062, -3.75), (0, r.uniform(-2, 2), 0), bevel=.02)   # L2: the rails sit 4 mm into them
    for z in (-3.15, -4.35):
        m.box((18.6, .1, .08), '7c8490', 'Metal', (0, .17, z), bevel=.015)
        m.box((18.58, .024, .14), '5a616d', 'Metal', (0, .13, z), bevel=0)        # L2: ends 1 cm in, underside 2 mm below the rail's
    for z in (-3.15, -4.35): m.beam((8.4, .2, z), (9.4, 1.0, z), .06, '5a616d', 'Metal', square=True)
    m.box((.5, .5, 2.2), RED, 'Paint', (9.3, 1.05, -3.75), bevel=.04, colorfn=lambda c, b: hexc(WHITE) if int((c.z + 5) / .44) % 2 else b)
    for z in (-3.15, -4.35): m.box((.2, 1.2, .2), '5a616d', 'Metal', (9.5, .6, z), bevel=.02)
    lantern_head(m, (9.3, 1.35, -3.75), .4, 'ff6a4a', IRON)
    # canopy
    for x in (-5.4, -1.8, 1.8, 5.4):
        m.lathe([(.16, 0), (.16, .25), (.09, .35), (.08, 3.0), (.12, 3.1), (.16, 3.25), (0, 3.26)], '2f6b55', 'Metal', (x, PH, -.3), seg=10, exact=True)
        for sz in (-1, 1): m.tube([(x, PH + 2.5, -.3), (x, PH + 3.0, -.3 + sz * .6), (x, PH + 3.25, -.3 + sz * 1.3)], .035, '2f6b55', 'Metal', 6, curve=2, exact=True)
    m.box((12.6, .25, .25), '2f6b55', 'Metal', (0, PH + 3.3, -.3), bevel=.03)
    ridge, eave = PH + 3.75, PH + 3.3
    for sz, zz in ((-1, -2.75), (1, 2.0)):
        L = math.hypot(abs(zz + .3), ridge - eave)
        ang = math.degrees(math.atan2(ridge - eave, abs(zz + .3)))
        for i in range(13):
            x = -6.3 + (i + .5) * 12.6 / 13
            corrugated(m, L + .1, 12.6 / 13 * 1.04, M4((x, (ridge + eave) / 2 + .03, (zz - .3) / 2), (0, 90, sz * ang)) if False else M4((x, (ridge + eave) / 2 + .03, (zz - .3) / 2), (sz * -ang, 90, 0)), RED if i % 2 else CREAM, mat='Paint', amp=.025, seed=i)
        teeth = [(-6.35, 0)] + [(-6.35 + (k + .5) * .35, -.22 if k % 2 == 0 else 0) for k in range(36)] + [(6.35, 0), (6.35, .3), (-6.35, .3)]
        m.prism([(x, y) for x, y in teeth], .05, CREAM, 'Wood', (0, eave - .25, zz), bevel=0)
    for x in (-6.35, 6.35): m.prism([(2.75, -.25), (-2.0, -.25), (-2.0, .05), (.3, .5), (2.75, .05)], .05, CREAM, 'Wood', (x, eave, 0), (0, 90, 0))
    # clock under the canopy, bench, lamps
    for sz in (-1, 1): clockface(m.parts[0], M4((0, PH + 2.75, -.3), (0, 0 if sz > 0 else 180, 0)) @ M4((0, 0, .1)), .32)
    m.box((.2, .45, .2), '2f6b55', 'Metal', (0, PH + 3.05, -.3), bevel=.02)
    m.cyl(.38, .2, '2f6b55', 'Metal', (0, PH + 2.75, -.3), (90, 0, 0), seg=16)
    for x in (-3.6, 3.6):
        Bm = M4((x, PH, -.2), (0, 180, 0))
        for k in range(4): m.box((1.8, .05, .12), WOODL, 'Wood', matrix=Bm @ M4((0, .46, -.2 + k * .14)), bevel=.012, vary=.1)
        for k in range(3): m.box((1.8, .12, .04), WOODL, 'Wood', matrix=Bm @ M4((0, .62 + k * .15, .222 + k * .043), (16, 0, 0)), bevel=.012, vary=.1)   # L2: on the back frame (floated 30 cm in front)
        for s_ in (-1, 1): m.prism([(-.32, 0), (-.2, 0), (-.15, .4), (.22, .44), (.25, 0), (.32, 0), (.3, .48), (-.28, .95), (-.36, .92), (-.24, .5)], .06, '2f6b55', 'Metal', matrix=Bm @ M4((s_ * .82, 0, 0), (0, 90, 0)))
    for x in (-7.5, 7.5):
        m.lathe([(.12, 0), (.12, .2), (.06, .3), (.05, 2.4), (.08, 2.5), (0, 2.5)], '2f6b55', 'Metal', (x, PH, 1.6), seg=8, exact=True)
        lantern_head(m, (x, PH + 2.5, 1.6), .7)
    # ticket booth
    TB = M4((-6.2, PH, 1.0))
    m.box((2.2, 2.39, 1.8), CREAM, 'Paint', matrix=TB @ M4((0, 1.205, 0)), bevel=.04)     # L2: its foot in the plinth, not on the platform's
    m.box((2.3, .2, 1.9), '2f6b55', 'Paint', matrix=TB @ M4((0, .1, 0)), bevel=.03)
    m.lathe([(1.55, 0), (1.55, .08), (.05, .9), (0, .9)], RED, 'Paint', matrix=TB @ M4((0, 2.4, 0), (0, 45, 0)) if False else None, pos=(-6.2, PH + 2.4, 1.0), rot=(0, 45, 0), seg=4, smooth=False)
    window(m, TB @ M4((0, .95, .96)), 1.1, .8, '2f6b55', (2, 1), depth=.1)
    m.box((1.3, .3, .06), RED, 'Paint', matrix=TB @ M4((0, 2.05, .93)), bevel=.01)
    painted(m.parts[0], 'TICKETS', .2, CREAM, TB @ M4((0, 2.05, .9615)), jitter=.02, seed=7)
    m.box((1.3, .06, .3), '2f6b55', 'Paint', matrix=TB @ M4((0, .95, 1.05)), bevel=.01)
    # name board on its posts, with a Beet Rail badge
    NB = M4((5.8, 0, 3.0))
    for sx in (-1, 1): m.box((.14, 3.2, .14), '2f6b55', 'Metal', matrix=NB @ M4((sx * 1.45, 1.6, 0)), bevel=.03)
    m.box((3.0, .8, .1), '2f6b55', 'Paint', matrix=NB @ M4((0, 2.35, 0)), bevel=.03)
    nb = m.part('NameBoard', (5.8, 2.35, 3.06)); nb.box((2.7, .6, .04), 'f6efe0', 'Paint', (5.8, 2.35, 3.06), bevel=.01, vary=0)
    bq = Part('bq'); beets.bulb(bq, 14, exact=True, mat='Paint', fn=lambda c, b: mixc(hexc('a3205a'), hexc('d0407a'), max(0, c.x * 3 + .2))); beets.greens(bq, 4, 0, .3, .14, 5, (0, .09, 0), 2, 'Paint', .8, across=1)
    merge(m.parts[0], bq, NB @ M4((0, 3.25, 0)) @ Matrix.Diagonal((2.4, 2.4, .9, 1)))
    m.box((1.5, .3, .07), CREAM, 'Paint', matrix=NB @ M4((0, 3.2, .1)), bevel=.01)
    painted(m.parts[0], 'BEET RAIL', .2, BEET, NB @ M4((0, 3.2, .1365)), jitter=0, seed=2)
    # milk churns and a trunk waiting for the train
    for k, (x, z) in enumerate(((-2.8, -1.2), (-2.4, -1.5), (6.8, -1.3))):
        m.lathe([(.18, 0), (.2, .05), (.2, .45), (.12, .6), (.1, .7), (.14, .74), (.14, .78), (0, .78)], 'b9c0ca', 'Metal', (x, PH, z), seg=12, exact=True)
    m.box((.9, .5, .55), '8a4a2a', 'Wood', (5.9, PH + .25, -1.0), (0, 12, 0), bevel=.04)
    for dx in (-.25, .25): m.box((.06, .52, .57), BRASS, 'Metal', (5.9 + dx * .98, PH + .25, -1.0 + dx * .2), (0, 12, 0), bevel=0)
    # hanging baskets under the canopy, pots on the platform, posters on the booth, a luggage trolley
    for x in (-3.6, 3.6): basket(m, (x, PH + 3.2, -.3), 1.0, seed=int(x))
    for x in (-5.4, -1.8, 1.8, 5.4): m.box((.3, .04, .04), '2f6b55', 'Metal', (x, PH + 2.5, -.3), bevel=0)
    for k, (x, z, kind) in enumerate(((-7.4, 1.8, 2), (-3.5, 1.9, 1), (3.0, 1.95, 2), (7.3, -1.5, 1), (-7.5, -1.4, 2))):
        potplant(m, (x, PH, z), 1.0, kind=kind, seed=k + 11)
    poster(m.parts[0], TB @ M4((1.11, 1.3, -.3), (0, 90, 0)), .6, .8, 'f2d27a', BEET, 'BEETS', seed=4, size=.13)
    poster(m.parts[0], TB @ M4((1.11, 1.3, .35), (0, 90, 0)), .5, .66, 'cfe8f0', '2f6b55', 'SEA', seed=5, size=.13)
    poster(m.parts[0], TB @ M4((-1.11, 1.25, 0), (0, -90, 0)), .7, .9, 'f6efe0', 'c2233f', 'FAIR', seed=6, size=.14)
    LT = M4((-1.4, PH, -.9), (0, 20, 0))
    m.box((1.3, .06, .75), WOOD, 'Wood', matrix=LT @ M4((0, .35, 0)), bevel=.012)
    for sz in (-1, 1):
        m.cyl(.15, .06, '2b2d35', 'Rubber', matrix=LT @ M4((0, .15, sz * .3), (0, 0, 90)), seg=10)
    m.tube([(LT @ Vector((-.6, .38, 0))).to_tuple(), (LT @ Vector((-.95, 1.0, 0))).to_tuple()], .025, IRON, 'Metal', 6, exact=True)
    crate(m, (LT @ Vector((.2, .38, 0))).to_tuple(), (.6, .4, .5), rot=24, mark='3a6ab0')
    m.box((.55, .35, .4), '6a3a5a', 'Cloth', matrix=LT @ M4((-.25, .58, .05), (0, 15, 0)), bevel=.06)
    m.box((.4, .28, .3), 'c8902a', 'Cloth', matrix=LT @ M4((.2, .93, -.02), (0, -12, 0)), bevel=.05)
    weather(m, h=1.0, dark=.25, dirt=.12, moss='6a8a4a', mossh=.4, seed=3)
    return m


def train():
    """Beet Express: engine (front +Z) and one carriage. y 0 is the rail top, rails 1.2 m apart. Wheel0-2 (engine) and
    Wheel3-4 (carriage) each turn about their local X axis. TR2-A: the carriage is its own part, Carriage, pivoted on its
    front axle (0, 0, -4.45), so the arrival (RailLine.Pose) can bend the train round its curve;
    at the stations it stays in line, as before."""
    m = Model('Train', FOLDER, aodist=.8)
    def wh(i, z, r): return m.part(f'Wheel{i}', (0, r, z))
    loco(m.parts[0], wh)
    car = m.part('Carriage', (0, 0, -4.45))
    car.rng = m.parts[0].rng       # the same dice as when it was built into the engine's part: colours unchanged
    carriage(car, wh)   # Wheel3-4 stay children of the root: the FBX export turns a grandchild's offset 90 degrees
    return m


def crashed_train():
    """The Beet Express after its arrival: engine tipped 22 deg onto its right (+X) side against a wall whose face is at
    x ~ +2.2, carriage slewed off the rails behind it, soil heaped round the nose."""
    m = Model('CrashedTrain', FOLDER, aodist=1)
    L, C = tmp(), tmp()
    loco(L, lambda i, z, r: L); carriage(C, lambda i, z, r: C)
    merge(m.parts[0], L, M4((1.05, -.12, 0), (-3, 8, -22)) @ M4((-.6, 0, 0)))
    merge(m.parts[0], C, M4((-.2, -.18, -.5), (2, -13, 7)))
    r = random.Random(6)
    for k in range(9):
        a = r.uniform(-1, 1)
        m.rock((r.uniform(.8, 1.8), r.uniform(.4, .9), r.uniform(.8, 1.6)), mixc(hexc('6b4a30'), hexc('4a3220'), r.random()), (a * 1.5 + .6, .1, 3.4 + r.uniform(-.6, .9)), (0, r.uniform(0, 360), 0), cuts=8, seed=60 + k, sub=2, bevel=0, mat='Rock')
    for k in range(5): m.plank((2.0, .12, .24), '5a3f28', (r.uniform(-2.5, 0), .06, r.uniform(-9, 2)), (0, r.uniform(0, 180), r.uniform(-8, 8)))
    return m


# ---- substation ---------------------------------------------------------------------------------------------------------
def insulator(p, at, n=5, r=.16, color='8a4a2a', up=True, M=None):
    """Stacked porcelain sheds."""
    x, y, z = at
    for k in range(n):
        yy = y + (k * .13 if up else -k * .13)
        p.lathe([(.05, 0), (r, .02), (r * .9, .05), (.06, .09), (.05, .13)], color, 'Glaze', (x, yy, z), seg=10, exact=True)


def warning(p, M, w=.7):
    """Yellow triangle with a black bolt, on a small plate."""
    p.prism([(-w / 2, 0), (w / 2, 0), (0, w * .87)], .03, 'f2c230', 'Paint', matrix=M, bevel=.01)
    p.prism([(-w / 2 + .07, .04), (w / 2 - .07, .04), (0, w * .87 - .09)], .02, INK, 'Paint', matrix=M @ M4((0, 0, .012)))
    p.prism([(-w / 2 + .12, .07), (w / 2 - .12, .07), (0, w * .87 - .16)], .02, 'f2c230', 'Paint', matrix=M @ M4((0, 0, .018)))
    p.prism([(.04, .48), (-.07, .26), (.0, .26), (-.06, .1), (.08, .3), (.01, .3), (.09, .48)], .02, INK, 'Paint', matrix=M @ M4((0, w * .0 - .0, .024)) @ Matrix.Diagonal((w / .7, w / .7, 1, 1)))


def substation():
    """Fenced yard 12 x 9 m with two transformers, a gantry and a control box. Gate opening at the front (+Z), x +-1.5."""
    m = Model('Substation', FOLDER, aodist=1.2, ao=.6)
    r = random.Random(4)
    X, Z = 6, 4.5
    m.box((2 * X + .4, .16, 2 * Z + .4), 'b4b0a6', 'Rock', (0, .08, 0), bevel=.03)
    for i in range(6): m.box((.02, .01, 2 * Z), '8a867c', 'Rock', (-X + 2 * X * (i + .5) / 6, .165, 0), bevel=0)
    # palisade fence
    def run(a, b, gap=None):
        a, b = Vector(a), Vector(b)
        L = (b - a).length; d = (b - a).normalized()
        yaw = -math.degrees(math.atan2(d.z, d.x))
        n = int(L / .24)
        for k in range(n + 1):
            t = k / n * L
            pt = a + d * t
            if gap and gap[0] < pt.x < gap[1] and abs(pt.z - Z) < .1: continue
            n0 = len(m.parts[0].bm.faces)
            m.prism([(-.04, 0), (.04, 0), (.04, 2.0), (0, 2.12), (-.04, 2.0)], .03, '2f4a44', 'Metal', (pt.x, .1, pt.z), (0, yaw, 0))
            if k == n:       # L2: the next run's first picket is this one: drop the copy (same dice, so colours hold)
                m.parts[0].bm.faces.ensure_lookup_table()
                bmesh.ops.delete(m.parts[0].bm, geom=m.parts[0].bm.faces[n0:], context='FACES')
        for y in (.4, 1.75):
            segs = [(0, L)]
            if gap and abs(a.z - Z) < .1: segs = [(0, (gap[0] - a.x) / d.x), ((gap[1] - a.x) / d.x, L)] if d.x > 0 else segs
            for s0, s1 in segs: m.beam(a + d * s0 + Vector((0, y, 0)), a + d * s1 + Vector((0, y, 0)), .035, '2f4a44', 'Metal', square=True)
        for k in range(0, n + 1, 8):
            pt = a + d * (k / n * L)
            if gap and gap[0] - .2 < pt.x < gap[1] + .2 and abs(pt.z - Z) < .1: continue
            m.box((.12, 2.2, .12), '2f4a44', 'Metal', (pt.x, 1.15, pt.z), bevel=.02)
    run((-X, 0, Z), (X, 0, Z), (-1.5, 1.5)); run((X, 0, Z), (X, 0, -Z)); run((X, 0, -Z), (-X, 0, -Z)); run((-X, 0, -Z), (-X, 0, Z))
    for sx in (-1, 1):
        m.box((.18, 2.5, .18), '2f4a44', 'Metal', (sx * 1.55, 1.25, Z), bevel=.02)
        G = M4((sx * 1.55, .15, Z), (0, sx * 70, 0))
        for k in range(6): m.box((.05, 1.8, .03), '2f4a44', 'Metal', matrix=G @ M4((-sx * (.15 + k * .25), .95, 0)), bevel=0)
        for y in (.35, 1.65): m.box((1.45, .07, .04), '2f4a44', 'Metal', matrix=G @ M4((-sx * .78, y, 0)), bevel=0)
        warning(m, M4((sx * 3.4, .9, Z + .05)), .6)
        m.box((.9, .3, .03), 'f6efe0', 'Paint', (sx * 3.4, .75, Z + .05), bevel=.01)
        painted(m.parts[0], 'DANGER', .17, 'c2233f', M4((sx * 3.4, .75, Z + .0665)), jitter=0)     # L2: on the board
    # transformers
    for k, x in enumerate((-2.6, 2.4)):
        T = M4((x, .16, -.8), (0, 0, 0))
        m.box((2.0, 1.9, 1.5), '7f8c84', 'Metal', matrix=T @ M4((0, 1.05, 0)), bevel=.05)
        m.box((2.1, .12, 1.6), '6a766f', 'Metal', matrix=T @ M4((0, .055, 0)), bevel=.02)     # L2: bedded in the plinth
        m.box((2.1, .1, 1.6), '6a766f', 'Metal', matrix=T @ M4((0, 2.03, 0)), bevel=.02)
        for sz in (-1, 1):
            for i in range(9): m.box((.05, 1.5, .4), '8f9c94', 'Metal', matrix=T @ M4((-.8 + i * .2, 1.05, sz * .95)), bevel=0)
        m.cyl(.3, 1.3, '7f8c84', 'Metal', matrix=T @ M4((.2, 2.55, -.35), (0, 0, 90)), seg=12, bevel=.03)
        for sx in (-1, 1): m.box((.08, .45, .08), '6a766f', 'Metal', matrix=T @ M4((.2 + sx * .5, 2.25, -.35)), bevel=0)
        for i in range(3):
            q = T @ Vector((-.6 + i * .6, 2.08, .35))
            insulator(m, q, 6, .14, 'efe8dc' if k else '8a4a2a')
            m.tube([q + Vector((0, .76, 0)), q + Vector((0, 1.0, 0))], .025, BRASS, 'Metal', 6, exact=True)    # L2: out of the insulator's cap
        warning(m, T @ M4((-.4, .9, .77)), .5)
        m.box((.5, .3, .03), 'f6efe0', 'Paint', matrix=T @ M4((.5, 1.2, .77)), bevel=.01)
        m.box((.4, .5, .3), '5a6660', 'Metal', matrix=T @ M4((.75, .56, .85)), bevel=.03)     # L2: its foot off the fins'
    # gantry with strain insulators and sagging wires to the transformers
    for x in (-5, 5):
        for dz in (-.3, .3):
            m.beam((x, .16, -3.2 + dz), (x + (.25 if x < 0 else -.25), 5.4, -3.2 + dz * .5), .07, '9aa2a8', 'Metal', square=True)
        leg = lambda dz, yy, x=x: Vector((x, .16, -3.2 + dz)).lerp(Vector((x + (.25 if x < 0 else -.25), 5.4, -3.2 + dz * .5)), (yy - .16) / 5.24)
        for y in range(1, 5): m.beam(leg(-.3, y * 1.1).to_tuple(), leg(.3, y * 1.1 + .9).to_tuple(), .025, '9aa2a8', 'Metal', seg=4)    # L2: leg to leg (the legs lean in; braces missed them by up to 12 cm)
    m.box((10.6, .3, .3), '9aa2a8', 'Metal', (0, 5.45, -3.2), bevel=.03)
    for k in range(6):
        x = -4 + k * 1.6
        insulator(m, (x, 5.25, -3.2), 5, .12, 'efe8dc', up=False)
        tx = -2.6 + (k // 3) * 5.0 - .6 + (k % 3) * .6
        m.tube([(x, 4.65, -3.2), ((x + tx) / 2, 3.8, -2.0), (tx, 3.22, -.45)], .022, '3a3d44', 'Metal', 5, curve=3, exact=True)    # L2: insulator to terminal
    # control box, cable drum and a scorch mark from the Big Zap
    m.box((1.4, 1.8, .9), 'c4bea8', 'Metal', (-4.6, 1.06, 2.6), bevel=.05)
    m.box((1.2, 1.5, .05), 'b4ae98', 'Metal', (-4.6, 1.06, 3.07), bevel=.02)
    for k in range(3): blob(m, .05, ('58e06a', 'f2c230', 'e0403a')[k], 'Emit', (-4.95 + k * .17, 1.65, 3.1), seg=6)
    warning(m, M4((-4.6, .8, 3.1)), .4)
    m.lathe([(.7, -.35), (.7, -.3), (.35, -.28), (.35, .28), (.7, .3), (.7, .35)], WOOD, 'Wood', (3.9, .86, 2.9), (0, 0, 90), seg=14, exact=True)
    m.cyl(.36, .55, '2b2d35', 'Rubber', (3.9, .86, 2.9), (0, 0, 90), seg=14)
    m.prism([(math.cos(t) * (1.0 + .35 * math.sin(t * 5)), math.sin(t) * (1.0 + .35 * math.sin(t * 5))) for t in [i / 16 * math.tau for i in range(16)]], .01, '2a2620', 'Rock', (2.4, .17, .8), (90, 0, 0))
    return m


# ---- bandstand ---------------------------------------------------------------------------------------------------------
def octroof(p, prof, colors, pos, mat='Paint', n=8, rot0=22.5):
    """An n-sided roof from a (radius, y) profile, each facet its own colour (crisp stripes)."""
    x0, y0, z0 = pos
    for k in range(n):
        a0, a1 = math.radians(rot0 + k * 360 / n), math.radians(rot0 + (k + 1) * 360 / n)
        vs, fs = [], []
        for i, (rr, y) in enumerate(prof):
            vs += [(x0 + math.cos(a0) * rr, y0 + y, z0 + math.sin(a0) * rr), (x0 + math.cos(a1) * rr, y0 + y, z0 + math.sin(a1) * rr)]
        for i in range(len(prof) - 1):
            fs.append((i * 2 + 1, i * 2, i * 2 + 2, i * 2 + 3))
        p.poly(vs, fs, colors[k % len(colors)], mat, vary=0, recalc=False, smooth=True)
    return p


def bandstand():
    """Octagonal bandstand, 9 m across, deck y 0.85, steps at +Z."""
    m = Model('Bandstand', FOLDER, aodist=1.2, ao=.6)
    R, DY, CH = 4.4, .85, 3.0
    m.lathe([(R + .15, 0), (R + .15, .1), (R, .15), (R, DY - .12), (R + .2, DY - .1), (R + .2, DY), (0, DY)], BRICK, 'Paint', seg=8, smooth=False, rot=(0, 22.5, 0),
            colorfn=lambda c, b: hexc(CREAM) if c.y > DY - .14 else (hexc(STONE) if c.y < .16 else b))
    for k in range(3):
        y = DY * (3 - k) / 4
        m.box((2.4, y, .42), mixc(hexc(STONEL), hexc(STONE), k * .3), 'Rock', (0, y / 2, R * .92 + .3 + k * .4), bevel=.03)
    for k in range(8):
        a = math.radians(22.5 + k * 45)
        x, z = math.cos(a) * (R - .3), math.sin(a) * (R - .3)
        m.lathe([(.14, 0), (.14, .15), (.08, .25), (.07, CH - .3), (.1, CH - .2), (.16, CH - .05), (.16, CH), (0, CH)], '2f6b55', 'Metal', (x, DY, z), seg=8, exact=True)
        a2 = math.radians(22.5 + (k + 1) * 45)
        x2, z2 = math.cos(a2) * (R - .3), math.sin(a2) * (R - .3)
        mid = ((x + x2) / 2, DY + CH - .35, (z + z2) / 2)
        m.tube([(x, DY + CH - .7, z), ((x * 2 + x2) / 3, DY + CH - .38, (z * 2 + z2) / 3), mid, ((x + x2 * 2) / 3, DY + CH - .38, (z + z2 * 2) / 3), (x2, DY + CH - .7, z2)], .03, '2f6b55', 'Metal', 6, curve=3, exact=True)
        m.beam((x, DY + CH, z), (x2, DY + CH, z2), .06, '2f6b55', 'Metal', square=True)
        front = abs(math.degrees(math.atan2(z + z2, x + x2)) - 90) < 30
        if not front:
            for y in (DY + .1, DY + .95): m.beam((x, y, z), (x2, y, z2), .035, CREAM, 'Paint', square=True)
            for i in range(1, 8):
                t = i / 8
                q = (x + (x2 - x) * t, z + (z2 - z) * t)
                m.lathe([(.035, 0), (.05, .15), (.03, .4), (.05, .7), (.035, .85)], CREAM, 'Paint', (q[0], DY + .1, q[1]), seg=6, exact=True)
    ry = DY + CH
    m.lathe([(R + .25, 0), (R + .25, .18), (0, .18)], CREAM, 'Paint', (0, ry, 0), seg=8, smooth=False, rot=(0, 22.5, 0))
    rprof = [(R + .3, .18), (R - .2, .5), (R - 1.4, 1.1), (R - 2.8, 1.9), (.6, 2.8), (.35, 3.2)]
    octroof(m, rprof, [RED, CREAM], (0, ry, 0))
    for k in range(8):
        a = math.radians(22.5 + k * 45)
        m.tube([(math.cos(a) * (rr + .02), ry + y + .03, math.sin(a) * (rr + .02)) for rr, y in rprof], .06, CREAM, 'Paint', 6, exact=True)    # L2: bedded on the hips (stood 1.6 cm off)
        a0 = math.radians(22.5 + (k + .5) * 45)
        ra = math.cos(math.pi / 8) * (R + .25) - .05       # L2: on the eave (they hung 11 cm out past it)
        blob(m, .1, GOLD, 'Metal', (math.cos(a0) * ra, ry + .32, math.sin(a0) * ra), seg=8)
    for k in range(8):
        a0, a1 = math.radians(22.5 + k * 45), math.radians(22.5 + (k + 1) * 45)
        p0 = Vector((math.cos(a0) * (R + .26), ry, math.sin(a0) * (R + .26))); p1 = Vector((math.cos(a1) * (R + .26), ry, math.sin(a1) * (R + .26)))
        Lk = (p1 - p0).length
        teeth = [(0, 0)] + [((j + .5) / 10 * Lk, -.22 if j % 2 == 0 else 0) for j in range(10)] + [(Lk, 0), (Lk, .05), (0, .05)]
        d = (p1 - p0).normalized()
        m.prism([(x - Lk / 2, y) for x, y in teeth], .04, CREAM, 'Wood', ((p0 + p1) / 2).to_tuple(), (0, -math.degrees(math.atan2(d.z, d.x)), 0))
    m.lathe([(.3, 0), (.25, .3), (.1, .4), (.1, .6)], BRASS, 'Metal', (0, ry + 3.1, 0), seg=10, exact=True)
    bq = Part('bq'); beets.bulb(bq, 12, exact=True, mat='Metal', fn=lambda c, b: hexc('d9a441')); beets.greens(bq, 4, 0, .3, .14, 5, (0, .09, 0), 2, 'Metal', .8, across=1)
    merge(m.parts[0], bq, M4((0, ry + 4.05, 0)) @ Matrix.Diagonal((2.2, 2.2, 2.2, 1)))
    for k, (x, z) in enumerate(((-1.2, -.8), (0, -1.6), (1.3, -.6))):
        m.tube([(x, DY, z), (x, DY + 1.16, z)], .02, IRON, 'Metal', 5, exact=True)
        m.box((.5, .35, .02), IRON, 'Metal', (x, DY + 1.2, z - .03), (-25, 0, 0), bevel=0)     # L2: the desk on its stem (it hung 10 cm in front of it)
        for a in (0, 120, 240): m.beam((x, DY + .3, z), (x + math.cos(math.radians(a)) * .25, DY, z + math.sin(math.radians(a)) * .25), .012, IRON, 'Metal', seg=4)
    # deck boards, bunting swags between the posts, a lantern under each arch, flower beds round the base
    br = random.Random(9)
    for k in range(16):
        a0 = k / 16 * math.tau
        m.poly([(0, DY + .005, 0), (math.cos(a0) * (R - .05), DY + .005, math.sin(a0) * (R - .05)), (math.cos(a0 + math.tau / 16) * (R - .05), DY + .005, math.sin(a0 + math.tau / 16) * (R - .05))],
               [(0, 2, 1)], mixc(hexc('c99a5f'), hexc('a8784a'), br.random()), 'Wood', vary=0)
    cols = ('d8342c', 'f2c230', '22a79b', 'f6efe0', 'a3205a', '3a7ae0')
    for k in range(8):
        a, a2 = math.radians(22.5 + k * 45), math.radians(22.5 + (k + 1) * 45)
        p0 = Vector((math.cos(a) * (R - .3), DY + CH - .2, math.sin(a) * (R - .3)))
        p1 = Vector((math.cos(a2) * (R - .3), DY + CH - .2, math.sin(a2) * (R - .3)))
        pts = [p0.lerp(p1, t) + Vector((0, -.45 * math.sin(t * math.pi), 0)) + (p0 + p1).normalized() * .0 for t in [j / 8 for j in range(9)]]
        m.tube([q.to_tuple() for q in pts], .012, 'e8dcc0', 'Cloth', 4, exact=True)
        d = (p1 - p0).normalized()
        for j in range(1, 8):
            q = pts[j]
            u = d * .13
            card(m, [(q - u).to_tuple(), (q + u).to_tuple(), (q + Vector((0, -.34, 0))).to_tuple()], cols[(j + k) % 6], 'Cloth')
        mid = (p0 + p1) / 2 + Vector((0, .1, 0))
        m.tube([mid.to_tuple(), (mid + Vector((0, -.35, 0))).to_tuple()], .01, IRON, 'Metal', 4, exact=True)
        lantern_head(m, (mid.x, mid.y - .72, mid.z), .5)
    for k in range(8):
        a = math.radians(22.5 + k * 45 + 22.5)
        if abs(math.degrees(a) % 360 - 90) < 30: continue
        x, z = math.cos(a) * (R + .55), math.sin(a) * (R + .55)
        BB = M4((x, 0, z), (0, 90 - math.degrees(a), 0))
        flowerbox(m, BB @ M4((0, 0, -.3)), 1.8, '2f6b55', seed=k, trail=False, d=.5)
    weather(m, h=.9, dark=.22, dirt=.1, moss='6a8a4a', mossh=.5, seed=4)
    return m


# ---- street furniture -----------------------------------------------------------------------------------------------------
PRODUCE = {
    'beet': lambda p, at, r: (beets.bulb(p, 8, pos=at, rot=(r.uniform(60, 110), r.uniform(0, 360), 0), scale=(.9, .9, .9), mat='Paint', exact=True)),
    'turnip': lambda p, at, r: blob(p, .085, 'f2ecf0', 'Paint', at, seg=8, colorfn=lambda c, b: mixc(b, hexc('a04a9a'), max(0, min(1, (c.y - at[1] + .02) * 14)))),
    'apple': lambda p, at, r: blob(p, .07, r.choice(('d8342c', 'e8503a', '8ac040')), 'Glaze', at, seg=8),
    'carrot': lambda p, at, r: p.lathe([(0, 0), (.035, .02), (.03, .1), (0, .2)], 'f08a2a', 'Paint', at, (r.uniform(70, 110), r.uniform(0, 360), 0), seg=6, exact=True),
    'cabbage': lambda p, at, r: blob(p, .13, '7cb84a', 'Paint', at, seg=8, colorfn=lambda c, b: mixc(b, hexc('c8e88a'), max(0, (c.y - at[1]) * 6))),
}


def produce_crate(p, at, kind, n=(4, 3), rot=0, seed=0):
    r = random.Random(seed)
    x, y, z = at
    M = M4(at, (0, rot, 0))
    W, D = .62, .42
    for s_ in (-1, 1):
        p.box((W - .006, .16, .03), WOODL, 'Wood', matrix=M @ M4((0, .08, s_ * D / 2)), bevel=.008, vary=.1)     # L2: corner bevels off the ends' (they lay in one plane: z-fight)
        p.box((.03, .154, D), WOODL, 'Wood', matrix=M @ M4((s_ * W / 2, .08, 0)), bevel=.008, vary=.1)     # L2: tops and feet off the sides' (flush: z-fight)
    p.box((W, .03, D), WOOD, 'Wood', matrix=M @ M4((0, .02, 0)), bevel=0)
    for i in range(n[0]):
        for j in range(n[1]):
            q = M @ Vector((-W / 2 + (i + .5) * W / n[0] + r.uniform(-.02, .02), .14 + r.uniform(0, .04), -D / 2 + (j + .5) * D / n[1]))
            PRODUCE[kind](p, q.to_tuple(), r)


def market_stall(i):
    """Striped-awning market stall, 2.6 x 1.6 m, counter at the front (+Z). Three colourways with different produce."""
    A, B, CL, goods = ((RED, CREAM, 'f6efe0', ('beet', 'turnip', 'beet')), (TEAL, CREAM, 'efe0f0', ('apple', 'carrot', 'apple')), ('e8a828', '3a6ab0', 'f0f4e8', ('cabbage', 'beet', 'turnip')))[i]
    m = Model(f'MarketStall{i}', FOLDER, aodist=.6)
    W, D = 2.6, 1.6
    for sx in (-1, 1):
        for sz, h in ((-1, 2.55), (1, 2.15)): m.box((.09, h, .09), WOOD, 'Wood', (sx * W / 2, h / 2, sz * D / 2), bevel=.015)
    m.box((W + .1, .06, D * .62), WOODL, 'Wood', (0, .88, .25), bevel=.015)
    m.box((W, .05, D * .6), WOOD, 'Wood', (0, .3, .25), bevel=.01)
    m.box((W + .12, .62, .02), CL, 'Cloth', (0, .6, .82), bevel=0, colorfn=lambda c, b: mixc(b, hexc(A), .55 if (int(c.x * 6) + int(c.y * 6)) % 2 else 0))
    for sx in (-1, 1): m.box((.02, .62, D * .62), CL, 'Cloth', (sx * (W / 2 + .06), .6, .25), bevel=0)
    for k, g in enumerate(goods): produce_crate(m, (-.85 + k * .85, .91, .25), g, rot=(k - 1) * 4, seed=i * 10 + k)
    m.box((W, .05, .4), WOOD, 'Wood', (0, 1.3, -.62), bevel=.01)
    for k in range(5): blob(m, .09, ('c8a060', 'a87040', 'e0c890')[k % 3], 'Glaze', (-1.0 + k * .5, 1.42, -.62), scale=(1, 1.4, 1), seg=8)
    # striped awning with a scalloped edge
    n = 10
    for k in range(n):
        x0, x1 = -W / 2 - .1 + k * (W + .2) / n, -W / 2 - .1 + (k + 1) * (W + .2) / n
        card(m, [(x0, 2.62, -D / 2 - .05), (x1, 2.62, -D / 2 - .05), (x1, 2.15, D / 2 + .35), (x0, 2.15, D / 2 + .35)], A if k % 2 else B, 'Cloth')
        card(m, [(x0, 2.15, D / 2 + .35), (x1, 2.15, D / 2 + .35)] + [((x0 + x1) / 2 + math.cos(t) * (x1 - x0) / 2, 2.15 - math.sin(t) * .16, D / 2 + .35) for t in (math.pi * .25, math.pi * .5, math.pi * .75)][::-1] if False else
             [(x0, 2.15, D / 2 + .35), (x1, 2.15, D / 2 + .35), (x1, 2.0, D / 2 + .35), ((x0 + x1) / 2, 1.92, D / 2 + .35), (x0, 2.0, D / 2 + .35)], A if k % 2 else B, 'Cloth')
    m.box((W + .25, .06, .06), WOOD, 'Wood', (0, 2.15, D / 2 + .35), bevel=.01)
    m.box((W + .25, .06, .06), WOOD, 'Wood', (0, 2.62, -D / 2 - .05), bevel=.01)
    # chalkboard price sign
    SB = M4((W / 2 - .2, .92, 1.05), (-12, -15, 0))
    m.box((.5, .38, .03), '2a3a30', 'Paint', matrix=SB @ M4((0, .19, 0)), bevel=.01)
    m.box((.56, .44, .02), WOOD, 'Wood', matrix=SB @ M4((0, .19, -.012)), bevel=.008)
    painted(m.parts[0], ('5c', '3c', '4c')[i], .16, 'f4f0e4', SB @ M4((0, .19, .018)), jitter=.08, seed=i)
    # hanging strings of onions/garlic and a lantern under the awning, sacks and a crate under the counter
    hr = random.Random(30 + i)
    for k, x in enumerate((-.9, -.3, .5)):
        top = Vector((x, 2.3 - (x + 1.3) * .0, D / 2 + .1))
        top.y = 2.62 - (top.z + D / 2 + .05) / (D + .4) * .47 - .06
        m.tube([top.to_tuple(), (top + Vector((0, -.5, 0))).to_tuple()], .01, 'c8a060', 'Cloth', 4, exact=True)
        for j in range(4):
            q = top + Vector((hr.uniform(-.04, .04), -.15 - j * .11, hr.uniform(-.03, .03)))
            c = (('e8dcc0', 'c8a060'), ('a04a2a', 'c86a3a'), ('f0e0a0', 'e0c070'))[(k + i) % 3][j % 2]
            m.lathe([(0, -.05), (.05, -.03), (.055, .01), (.03, .04), (.01, .07), (0, .08)], c, 'Glaze', q.to_tuple(), (hr.uniform(-20, 20), 0, hr.uniform(-20, 20)), seg=7, exact=True)
    m.tube([(1.0, 2.2, D / 2 + .25), (1.0, 2.0, D / 2 + .25)], .01, IRON, 'Metal', 4, exact=True)
    lantern_head(m, (1.0, 1.62, D / 2 + .25), .5)
    sack(m, (-.8, 0, .55), .75, rot=20 + i * 30, color=('c8b080', 'd8c090', 'b8a070')[i])
    sack(m, (-.3, 0, .42), .65, rot=-30 + i * 20)
    crate(m, (.6, 0, .4), (.55, .35, .45), rot=-8 + i * 5, color=WOODL, lid=False)
    for k in range(3):
        q = (.6 + (k - 1) * .15, .36, .4 + (k % 2 - .5) * .1)
        PRODUCE[goods[k]](m, q, hr)
    # a little pennant flag on the back post
    m.tube([(-W / 2, 2.55, -D / 2), (-W / 2, 3.25, -D / 2)], .02, WOOD, 'Wood', 5, exact=True)
    card(m, [(-W / 2, 3.22, -D / 2), (-W / 2, 2.95, -D / 2), (-W / 2 + .55, 3.1, -D / 2 + .05)], A, 'Cloth')
    weather(m, h=.8, dark=.2, dirt=.1, seed=5 + i)
    return m


def lamppost():
    """Victorian street lamp, 4.1 m. Lamp is the glass of the lantern (pivot at its centre, y 3.75) so code can light it.
    Bunting ties on at the crossbar ends, y 3.2, x +-0.45."""
    m = Model('LampPost', FOLDER, aodist=.6)
    G = '26443e'
    m.lathe([(.32, 0), (.32, .12), (.26, .18), (.22, .5), (.15, .62), (.13, .75), (.16, .8), (.11, .85), (0, .85)], G, 'Metal', seg=8, smooth=False, rot=(0, 22.5, 0))   # L2: capped, so the shaft stands on it
    m.lathe([(.1, -.05), (.085, 1.5), (.075, 2.6)], G, 'Metal', (0, .85, 0), seg=8, smooth=False, rot=(0, 22.5, 0))     # L2: down into the base (1 cm clear of it)
    for y in (1.0, 2.1, 3.15): m.torus(.1, .025, BRASS if y > 3 else G, 'Metal', (0, y, 0), seg=10, rs=5, exact=True)
    m.box((1.0, .06, .06), G, 'Metal', (0, 3.2, 0), bevel=.01)
    for sx in (-1, 1):
        blob(m, .045, BRASS, 'Metal', (sx * .5, 3.2, 0), seg=6)
        m.tube([(sx * .05, 3.0, 0), (sx * .25, 3.05, 0), (sx * .35, 3.15, 0), (sx * .3, 3.25, 0), (sx * .22, 3.22, 0)], .015, G, 'Metal', 5, curve=3, exact=True)
    m.lathe([(.09, 0), (.12, .1), (.16, .2), (.17, .3)], G, 'Metal', (0, 3.42, 0), seg=8, exact=True)
    L = m.part('Lamp', (0, 3.75, 0))
    lamp_glass(m, L, (0, 3.52, 0), 1.0, G)
    basket(m, (-.5, 3.17, 0), .8, seed=2, n=5, trail=1)
    return m


def lamp_glass(m, gpart, at, k, metal):
    """Lantern head whose four glass panes (emissive) go into gpart, frame into m."""
    x, y, z = at
    for i in range(4):
        q = M4((x, y, z), (0, i * 90 + 45, 0))
        gpart.poly([(-.13 * k, .02 * k, .13 * k), (.13 * k, .02 * k, .13 * k), (.17 * k, .40 * k, .17 * k), (-.17 * k, .40 * k, .17 * k)], [(0, 1, 2, 3)], 'ffd37a', 'Emit', matrix=q, vary=0)
    gpart.lathe([(0, 0), (.06, .02), (.05, .12), (0, .14)], 'fff0c0', 'Emit', (x, y + .1 * k, z), seg=6, exact=True, scale=(k, k, k))
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.beam((x + sx * .135 * k, y + .01 * k, z + sz * .135 * k), (x + sx * .175 * k, y + .41 * k, z + sz * .175 * k), .016 * k, metal, 'Metal', seg=6)
    m.lathe([(.0, -.06), (.07, -.06), (.15, .0), (.15, .03), (0, .03)], metal, 'Metal', (x, y, z), seg=4, smooth=False, scale=(k, k, k), rot=(0, 45, 0))
    m.lathe([(.26, 0), (.26, .025), (.20, .07), (.06, .19), (.04, .25), (0, .26)], metal, 'Metal', (x, y + .40 * k, z), seg=4, smooth=False, scale=(k, k, k), rot=(0, 45, 0))
    blob(m, .035 * k, BRASS, 'Metal', (x, y + .69 * k, z), seg=6)


def bunting():
    """A 10 m string of flags from (-5, 0, 0) to (5, 0, 0), sagging 0.7 m in the middle. Scale X to fit the gap."""
    m = Model('Bunting', FOLDER, ao=.2, aodist=.2)
    n = 40
    pts = [(-5 + 10 * i / n, -.7 * (1 - (2 * i / n - 1) ** 2), 0) for i in range(n + 1)]
    m.tube(pts, .012, 'e8dcc0', 'Cloth', 4, exact=True)
    cols = ('d8342c', 'f2c230', '22a79b', 'f6efe0', 'a3205a', '3a7ae0')
    r = random.Random(2)
    for k in range(22):
        t = (k + .5) / 22
        x = -5 + 10 * t
        y = -.7 * (1 - (2 * t - 1) ** 2)
        sl = -.7 * -2 * (2 * t - 1) * 2 / 10
        tw = r.uniform(-15, 15)
        card(m, [(-.16, .0, 0), (.16, .0 + sl * .32, 0), (0, -.42 + sl * .16, .0)], cols[k % len(cols)], 'Cloth', matrix=M4((x, y - .01, 0), (0, tw, 0)))
    return m


def planter():
    """Painted wooden planter, 1.6 x 0.6 m, full of flowers."""
    m = Model('Planter', FOLDER, aodist=.4)
    r = random.Random(3)
    m.box((1.6, .55, .6), '2f6b55', 'Wood', (0, .32, 0), bevel=.03)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.12, .7, .12), CREAM, 'Paint', (sx * .78, .35, sz * .28), bevel=.02)
    for sz in (-1, 1): m.box((1.48, .07, .05), CREAM, 'Paint', (0, .58, sz * .31), bevel=.01); m.box((1.3, .3, .02), '3f7f72', 'Wood', (0, .32, sz * .305), bevel=.0)
    for sx in (-1, 1): m.box((.05, .07, .5), CREAM, 'Paint', (sx * .81, .58, 0), bevel=.01)
    m.box((1.5, .05, .5), '4a3220', 'Rock', (0, .6, 0), bevel=0)
    for k in range(11):
        x = -.62 + k * .124
        blob(m, r.uniform(.12, .16), mixc(hexc('2f7a32'), hexc('6ab04a'), r.random()), 'Leafy', (x, .66 + r.uniform(0, .06), r.uniform(-.14, .14)), scale=(1.1, .75, 1), seg=8,
             colorfn=lambda c, b: mixc(b, hexc('9ad05a'), .35 * _sm(c.y / .12)))
    for sz in (-1, 1):
        for k in range(2):
            x = r.uniform(-.6, .6)
            pts = [(x, .62, sz * .3), (x + .03, .55, sz * .36), (x + .05, .38, sz * .37)]
            m.tube(pts, .022, '3f7a35', 'Leafy', 4, exact=True)
            for q in pts[1:]: blob(m, .05, '4f8a3a', 'Leafy', q, scale=(1, .6, .8), seg=5)
    for k in range(12):
        c = ('e0305a', 'f2c230', 'f06aa8', 'ffffff', 'b04ad8')[k % 5]
        at = (-.66 + k * .12 + r.uniform(-.03, .03), r.uniform(.8, .86), r.uniform(-.15, .15))
        for q in range(5): blob(m, .045, c, 'Paint', (at[0] + math.cos(q * 1.257) * .045, at[1], at[2] + math.sin(q * 1.257) * .045), scale=(1, .5, 1), seg=6)
        blob(m, .025, 'f2c230' if c != 'f2c230' else 'a8502a', 'Paint', (at[0], at[1] + .02, at[2]), seg=6)
    return m


def bench2():
    """Park bench with cast-iron ends, 1.9 m, seat y 0.46, facing +Z."""
    m = Model('Bench2', FOLDER, aodist=.4)
    G = '26443e'
    for sx in (-1, 1):
        m.prism([(-x, y) for x, y in [(.32, 0), (.24, 0), (.2, .38), (-.2, .4), (-.24, 0), (-.32, 0), (-.28, .44), (-.32, .9), (-.38, .95), (-.3, .48), (.25, .5), (.3, .62), (.38, .62), (.36, .5), (.28, .42)]][::-1], .06, G, 'Metal', (sx * .82, 0, 0), (0, 90, 0), bevel=.012)
        m.tube([(sx * .82, .62, .38), (sx * .82, .66, .1), (sx * .82, .62, -.2)], .03, G, 'Metal', 6, exact=True)
    for k in range(4): m.box((1.9, .045, .1), 'c98a4a', 'Wood', (0, .46, .24 - k * .12), bevel=.012, vary=.1)
    for k in range(3): m.box((1.9, .1, .04), 'c98a4a', 'Wood', (0, .62 + k * .13, -.26 - k * .03), (-14, 0, 0), bevel=.012, vary=.1)
    m.box((1.6, .04, .04), G, 'Metal', (0, .2, 0), bevel=0)
    return m


def storm_drain():
    """The sealed iron manhole in the square, 2.6 m across, lid top y 0.06. Glow is the bolt and the cracks round it."""
    m = Model('StormDrain', FOLDER, aodist=.5)
    r = random.Random(7)
    m.lathe([(1.45, 0), (1.45, .03), (1.32, .07), (1.22, .07), (1.2, .02), (1.1, .02)], STONE, 'Rock', seg=24, exact=True)
    for k in range(12):
        a = k / 12 * 360
        m.box((.62, .12, .32), mixc(hexc(STONE), hexc(STONEL), r.random()), 'Rock', (math.sin(math.radians(a)) * 1.6, .03, math.cos(math.radians(a)) * 1.6), (0, a, 0), bevel=.03)
    m.lathe([(1.15, .0), (1.15, .05), (1.1, .07), (0, .07)], '3a3f44', 'Metal', seg=28, exact=True)
    m.torus(.9, .035, '4f565d', 'Metal', (0, .07, 0), seg=24, rs=5, exact=True)
    m.torus(.45, .035, '4f565d', 'Metal', (0, .07, 0), seg=18, rs=5, exact=True)
    for k in range(16):
        a = k / 16 * 360
        m.box((.05, .04, .35), '4f565d', 'Metal', (math.sin(math.radians(a)) * 1.0, .075, math.cos(math.radians(a)) * 1.0), (0, a, 0), bevel=0)
    for k in range(8):
        a = k / 8 * math.tau
        blob(m, .04, '565d64', 'Metal', (math.cos(a) * 1.08, .07, math.sin(a) * 1.08), scale=(1, .5, 1), seg=6)
    m.text('BEETSBURG', .16, '565d64', (0, .072, -.68), (-90, 0, 0), .02)
    g = m.part('Glow', (0, .08, 0))
    bolt = [(.12, .62), (-.18, .05), (.02, .05), (-.14, -.6), (.2, .0), (0, .0), (.16, .62)]
    g.prism(bolt, .03, '9ae8ff', 'Emit', (0, .075, 0), (-90, 0, 0))
    for k in range(6):
        a = k / 6 * math.tau + .3
        R = .5; pts = []
        while R < 1.12: pts.append((math.cos(a) * R, .078, math.sin(a) * R)); R += r.uniform(.12, .2); a += r.uniform(-.25, .25)
        g.tube(pts, .012, '7ad4ff', 'Emit', 4, flat=.4, exact=True, vary=0)
    g.torus(1.13, .018, '9ae8ff', 'Emit', (0, .072, 0), seg=28, rs=4, exact=True, vary=0)
    return m


def brick_wall():
    """Allotment wall, 4 m segment from x -2 to 2, 2.2 m tall, 0.45 thick, coping on top, half a pier at each end."""
    m = Model('BrickWall', FOLDER, aodist=.5)
    r = random.Random(5)
    H, T, L = 2.1, .42, 4.0
    m.box((L - .02, H, T - .06), 'b8a890', 'Rock', (0, H / 2, 0), bevel=0)     # L2: ends inside the piers (flush: z-fight)
    bw, bh = .44, .175
    for sz in (-1, 1):
        for row in range(int(H / bh)):
            x = -L / 2 - (bw / 2 if row % 2 else 0)
            while x < L / 2 - .01:
                x0, x1 = max(x, -L / 2), min(x + bw, L / 2)
                if x1 - x0 > .05:
                    c = mixc(hexc(BRICK), hexc('c86a4a' if r.random() < .5 else '8a3a2a'), r.random() * .6)
                    if row < 2: c = mixc(c, hexc('5a6a3a'), r.uniform(.1, .4))
                    m.box((x1 - x0 - .025, bh - .025, .05), c, 'Paint', (sz * 0 + (x0 + x1) / 2, row * bh + bh / 2, sz * (T / 2 - .02)), bevel=0, vary=.03)
                x += bw
    for k in range(5): m.box((.84, .12, T + .14), mixc(hexc(STONEL), hexc(STONE), r.random()), 'Rock', (-1.6 + k * .8, H + .06, 0), bevel=.025)
    for sx in (-1, 1):
        m.box((.3, H + .1, T + .16), mixc(hexc(BRICK), hexc('8a3a2a'), .3), 'Paint', (sx * (L / 2 - .15), (H + .1) / 2, 0), bevel=.02)
        m.box((.34, .14, T + .24), STONEL, 'Rock', (sx * (L / 2 - .17), H + .17, 0), bevel=.025)
    return m


def cold_frame():
    """Garden cold frame, 1.6 x 1.0 m, glass lid propped open, seedlings inside."""
    m = Model('ColdFrame', FOLDER, aodist=.4)
    r = random.Random(2)
    for i in range(3):
        m.plank((1.6, .16, .04), WOODL, (0, .08 + i * .16, -.5))
        m.plank((1.6, .16, .04), WOODL, (0, .08 + i * .1, .5 - i * .004)) if i < 2 else None     # L2: the lapped boards' faces apart
        for sx in (-1, 1): m.plank((.04, .16, 1.0), WOODL, (sx * .8, .08 + i * .16 - (.0 if i < 2 else .02), 0))
    for sx in (-1, 1): m.prism([(-.5, .4), (.5, .4), (.5, .0), (-.5, .0)], .04, WOODL, 'Wood', (sx * .8, .0, 0), (0, 90, 0)) if False else None
    m.box((1.58, .03, .98), '4a3220', 'Rock', (0, .1, 0), bevel=0)      # L2: soil to the boards (2 cm short all round)
    for k in range(18):
        x, z = -.6 + (k % 6) * .24, -.3 + (k // 6) * .3
        for q in range(3): card(m, [(0, 0, 0), (.05, .1, .02), (0, .14, 0), (-.05, .1, -.02)], mixc(hexc('4a9a3a'), hexc('8ac84a'), r.random()), 'Leafy', matrix=M4((x, .12, z), (0, q * 120 + k * 17, 0)))
    L = M4((0, .52, -.5), (-35, 0, 0))
    for sx in (-1, 1): m.box((.05, .05, 1.05), WOOD, 'Wood', matrix=L @ M4((sx * .78, 0, .52)), bevel=.01)
    for z in (0, 1.04): m.box((1.6, .05, .05), WOOD, 'Wood', matrix=L @ M4((0, 0, z)), bevel=.01)
    m.box((.04, .04, 1.02), WOOD, 'Wood', matrix=L @ M4((0, 0, .52)), bevel=0)     # L2: ends past the glass's
    m.box((1.52, .01, 1.0), 'cfe4dc', 'Glass', matrix=L @ M4((0, .01, .52)), bevel=0)
    m.beam((.6, .25, .5), (.6, .99, .2), .02, WOOD, 'Wood', seg=4)      # L2: the prop from the board to the lid (touched neither)
    return m


def bean_poles():
    """A wigwam of canes with runner beans climbing, 2.4 m."""
    m = Model('BeanPoles', FOLDER, aodist=.4)
    r = random.Random(4)
    top = (0, 2.3, 0)
    for k in range(6):
        a = k / 6 * math.tau
        b = (math.cos(a) * .7, 0, math.sin(a) * .7)
        m.beam(b, (math.cos(a) * .05, 2.45, math.sin(a) * .05), .02, 'c8a860', 'Wood', seg=5)
        pts = []
        for j in range(14):
            t = j / 13
            q = Vector(b).lerp(Vector(top), t * .92)
            pts.append((q.x + math.cos(t * 12 + k) * .05, q.y, q.z + math.sin(t * 12 + k) * .05))
        m.tube(pts, .012, '4a8a2a', 'Leafy', 4, exact=True)
        for j in range(9):
            q = Vector(pts[1 + j])
            for s_ in (-1, 1):
                card(m, [(0, 0, 0), (.08, .05, .04), (.1, .14, .02), (.02, .12, -.02)], mixc(hexc('3f8a2a'), hexc('7ab84a'), r.random()), 'Leafy', matrix=M4(q.to_tuple(), (r.uniform(-30, 30), r.uniform(0, 360), s_ * 30)))
            if j % 3 == 1:
                m.tube([q.to_tuple(), (q.x * 1.08, q.y - .12, q.z * 1.08), (q.x * 1.1, q.y - .26, q.z * 1.1)], [.012, .015, .004], '5aa83a', 'Paint', 5, curve=2, exact=True)
            if j % 3 == 2: blob(m, .03, 'e0402a', 'Paint', (q.x * 1.05, q.y + .03, q.z * 1.05), seg=6)
    m.tube([(.06, 2.3, 0), (0, 2.32, .06), (-.06, 2.3, 0), (0, 2.28, -.06)], .015, 'b89a5a', 'Cloth', 4, closed=True, exact=True)
    return m


def jukebox():
    """Round-topped jukebox, 1.0 x 1.7 m. Glow (the bubble tubes and the arch) is emissive so code can pulse it."""
    m = Model('Jukebox', FOLDER, aodist=.4)
    W, H, D = 1.0, 1.7, .6
    arch = [(math.cos(t) * W / 2, 1.2 + math.sin(t) * .5) for t in [i / 12 * math.pi for i in range(13)]]
    body = [(W / 2, 0)] + arch + [(-W / 2, 0)]
    m.prism(body, D, '7a3a1e', 'Glaze', (0, 0, 0), bevel=.03)
    inner = [(x * .78, 1.2 + (y - 1.2) * .78) for x, y in arch]
    m.prism([(.39, .9)] + inner + [(-.39, .9)], .04, 'efe6d2', 'Glaze', (0, 0, D / 2 + .01))
    m.box((.7, .5, .05), 'b8bec8', 'Metal', (0, .45, D / 2 + .02), bevel=.02)
    for k in range(9): m.box((.6, .025, .03), '6a717d', 'Metal', (0, .26 + k * .045, D / 2 + .05), bevel=0)
    m.box((.66, .28, .04), '1e2a3a', 'Glaze', (0, 1.05, D / 2 + .03), bevel=.02)
    for k in range(10): m.box((.05, .07, .03), ('f6efe0', 'f2c230')[k % 2], 'Plastic', (-.27 + k * .06, .82, D / 2 + .012), bevel=.005)    # L2: set in the cabinet (stood 1 cm off it)
    bq = Part('bq'); beets.bulb(bq, 10, exact=True, mat='Glaze'); beets.greens(bq, 4, 0, .3, .14, 5, (0, .09, 0), 2, 'Glaze', .8, across=1)
    merge(m.parts[0], bq, M4((0, 1.5, D / 2 + .04)) @ Matrix.Diagonal((.9, .9, .3, 1)))
    g = m.part('Glow', (0, 1.0, D / 2))
    for sx in (-1, 1):
        g.tube([(sx * .46, .08, D / 2 + .03), (sx * .46, 1.2, D / 2 + .03)] + [(sx * math.cos(t) * .46, 1.2 + math.sin(t) * .46, D / 2 + .03) for t in (.3, .6, .9, 1.2)], .035, 'ff7ab0', 'Emit', 8, exact=True, vary=0)
        for k in range(5): blob(g, .022, 'fff0a0', 'Emit', (sx * .46, .2 + k * .2, D / 2 + .065), seg=6, vary=0)
    g.tube([(math.cos(t) * .34, 1.2 + math.sin(t) * .34, D / 2 + .035) for t in [i / 10 * math.pi for i in range(11)]], .025, '7ae8ff', 'Emit', 6, exact=True, vary=0)
    m.box((W + .04, .08, D + .04), '3a1a0e', 'Wood', (0, .04, 0), bevel=.02)
    return m


def gold_statue():
    """The hero in gold: a beet in boots, pitchfork aloft, on a stone plinth (statue base at y 1.4). 4.5 m."""
    m = Model('GoldStatue', FOLDER, aodist=.8)
    G, GD = 'f0c040', 'c8902a'
    m.box((2.2, .3, 2.2), STONE, 'Rock', (0, .15, 0), bevel=.04)
    m.box((1.7, .9, 1.7), STONEL, 'Rock', (0, .75, 0), bevel=.05)
    m.box((1.9, .2, 1.9), STONE, 'Rock', (0, 1.3, 0), bevel=.04)
    m.box((1.0, .4, .04), '8a5a2a', 'Metal', (0, .8, .87), bevel=.015)
    painted(m.parts[0], 'OUR HERO', .17, 'f2d27a', M4((0, .8, .895)), jitter=0, seed=2)
    k = 5.6
    def S(x, y, z): return (x * k, 1.4 + y * k, z * k)
    sh = [('ball', S(0, .165, 0), .138 * k, (1.03, .98, 1.0)), ('ball', S(0, .10, 0), .105 * k)]
    sh += [('limb', [S(-.12, .165, .01), S(-.17, .13, .05), S(-.12, .10, .09)], [.021 * k, .017 * k, .016 * k])]
    sh += [('limb', [S(.12, .175, 0), S(.17, .23, .01), S(.19, .29, .02)], [.021 * k, .018 * k, .017 * k]), ('ball', S(.19, .295, .02), .024 * k)]
    sh += [('limb', [S(sx * .05, .06, 0), S(sx * .055, .035, .0)], [.028 * k, .026 * k]) for sx in (-1, 1)]
    m.blend(sh, G, 'Metal', voxel=.04, smooth=4, tris=1800, colorfn=lambda c, b: mixc(hexc(GD), hexc(G), max(0, min(1, (c.y - 1.4) / 1.6))))
    for sx in (-1, 1):
        m.lathe([(0, 0), (.03, .0), (.034, .01), (.032, .06), (.036, .068), (0, .07)], GD, 'Metal', S(sx * .055, 0, 0), seg=12, exact=True, scale=(k * 1.1, k, k * 1.25))
        m.blend([('ball', S(sx * .055, .012, .03), .03 * k, (1, .55, 1.4))], GD, 'Metal', voxel=.04, tris=300)
    for sx in (-1, 1):
        m.ball(.02 * k, '8a6020', 'Metal', S(sx * .05, .19, .128), scale=(1, 1.3, .5), sub=2)
    m.tube([S(-.05, .145, .13), S(0, .132, .14), S(.05, .145, .13)], .006 * k, '8a6020', 'Metal', 6, curve=3, exact=True)
    beets.greens(m, 6, 0, .2 * k, .085 * k, 6, S(0, .29, 0), 9, 'Metal', across=1)
    m.tube([S(.19, .1, .02), S(.19, .52, .02)], .007 * k, GD, 'Metal', 6, exact=True)
    m.box((.1 * k, .012 * k, .012 * k), GD, 'Metal', S(.19, .52, .02), bevel=0)
    for dx in (-.045, 0, .045): m.lathe([(.006, 0), (.005, .08), (0, .1)], GD, 'Metal', S(.19 + dx, .52, .02), seg=6, exact=True, scale=(k, k, k))
    return m


def shed_counter():
    """Tilly's shop counter, 3 m long, 1.05 m tall, customers on +Z. Till, bell, seed jars."""
    m = Model('ShedCounter', FOLDER, aodist=.5)
    m.box((3.0, 1.0, .8), '7a4a2a', 'Wood', (0, .5, 0), bevel=.03)
    vplanks(m, 2.9, .9, M4((0, .05, .41)), 'a87040', pw=.25, th=.03, seed=3, bev=.006)
    m.box((3.2, .07, .95), 'c99a5f', 'Wood', (0, 1.03, 0), bevel=.02)
    T = M4((.8, 1.07, -.1))
    m.box((.5, .3, .4), BRASS, 'Metal', matrix=T @ M4((0, .15, 0)), bevel=.03)
    m.box((.46, .2, .2), 'c8902a', 'Metal', matrix=T @ M4((0, .38, -.08), (-20, 0, 0)), bevel=.03)
    for k in range(6): blob(m, .025, CREAM, 'Plastic', (T @ Vector((-.15 + k * .06, .22, .21))).to_tuple(), seg=6)
    m.box((.35, .15, .1), 'f6efe0', 'Paint', matrix=T @ M4((0, .55, -.15)), bevel=.01)
    m.lathe([(.06, 0), (.08, .02), (.06, .06), (.02, .1), (0, .1)], BRASS, 'Metal', (-.3, 1.07, .15), seg=10, exact=True)
    m.box((.4, .05, .3), '3a6ab0', 'Paint', (-.8, 1.09, 0), (0, 10, 0), bevel=.01)
    for k in range(4):
        x = -1.35 + k * .2
        m.lathe([(.07, 0), (.075, .18), (.05, .22), (.05, .24)], 'cfe4dc', 'Glass', (x, 1.07, -.25), seg=10, exact=True)
        m.cyl(.065, .1, ('a3205a', 'f2c230', '8ac040', 'b08050')[k], 'Paint', (x, 1.13, -.25), seg=10)
        m.cyl(.055, .04, WOOD, 'Wood', (x, 1.33, -.25), seg=10)
    return m


BUILDERS = {}


def builder(*names):
    def deco(f):
        for n in names: BUILDERS[n] = f
        return f
    return deco


builder('Shed')(shed)
builder('TownHall')(townhall)
builder('BobbleShelf')(bobbleshelf)
builder('Station')(station)
builder('Train')(train)
builder('CrashedTrain')(crashed_train)
builder('Substation')(substation)
builder('Bandstand')(bandstand)
for _i in range(3): builder(f'MarketStall{_i}')(lambda _i=_i: market_stall(_i))
builder('LampPost')(lamppost)
builder('Bunting')(bunting)
builder('Planter')(planter)
builder('Bench2')(bench2)
builder('StormDrain')(storm_drain)
builder('BrickWall')(brick_wall)
builder('ColdFrame')(cold_frame)
builder('BeanPoles')(bean_poles)
builder('Jukebox')(jukebox)
builder('GoldStatue')(gold_statue)
builder('ShedCounter')(shed_counter)


# vertex-colour weathering for the models that don't do their own (kwargs for weather())
WEATHER = {
    'Train': dict(h=1.0, dark=.2, dirt=.1, rust='5a3a2a', rusth=.8, seed=1),
    'CrashedTrain': dict(h=1.6, dark=.3, dirt=.22, freq=1.2, rust='6a3a22', rusth=1.4, moss='5a4a30', mossh=.9, streaks=.1, seed=2),
    'Substation': dict(h=1.2, dark=.25, dirt=.14, rust='7a4a2a', rusth=1.0, moss='6a7a4a', mossh=.3, streaks=.08, seed=3),
    'LampPost': dict(h=.9, dark=.22, dirt=.08, rust='6a4a30', rusth=.5, seed=4),
    'Planter': dict(h=.5, dark=.2, dirt=.1, moss='5a7a3a', mossh=.25, seed=5),
    'Bench2': dict(h=.5, dark=.2, dirt=.1, rust='6a4a30', rusth=.3, seed=6),
    'StormDrain': dict(h=.1, dark=.0, dirt=.25, freq=2.0, moss='5a6a3a', mossh=.08, rust='6a4a30', rusth=.1, seed=7),
    'BrickWall': dict(h=.8, dark=.25, dirt=.12, freq=1.1, moss='4f6a32', mossh=.7, streaks=.12, seed=8),
    'ColdFrame': dict(h=.4, dark=.2, dirt=.12, moss='5a7a3a', mossh=.2, seed=9),
    'BeanPoles': dict(h=.6, dark=.15, dirt=.05, seed=10),
    'Jukebox': dict(h=.4, dark=.15, dirt=.06, seed=11),
    'GoldStatue': dict(h=1.4, dark=.18, dirt=.08, moss='5a7a3a', mossh=.5, streaks=.06, seed=12),
    'ShedCounter': dict(h=.4, dark=.15, dirt=.08, seed=13),
    'BobbleShelf': dict(h=.4, dark=.15, dirt=.05, seed=14),
}


def build(names=None):
    done = set()
    for n, f in BUILDERS.items():
        if (names is None or n in names) and f not in done:
            done.add(f)
            m = f()
            if m is not None and m.name in WEATHER: weather(m, **WEATHER[m.name])


if __name__ == '__main__':
    reset(); build()
    finish_all(os.path.join(ROOT, 'blender', 'town.blend'), sys.argv[-1] if sys.argv[-1].endswith('.png') else None)
