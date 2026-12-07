"""The island of Quadrillion Beets 2: heightfield, areas, fields, props. Exports terrain tiles, splat, map and world data.

Layout and numbers come from design/world.md. BEETS_QUICK=1 skips the terrain mesh, BEETS_CHECK=<png> writes a
colour-coded top-down check image (zones, fields, barriers, placements) for looking at the layout."""
import sys, os, math, random, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from beetlib import *

QUICK, CHECK = os.environ.get('BEETS_QUICK'), os.environ.get('BEETS_CHECK')
X0, X1, Z0, Z1 = -440, 440, -420, 380
W, H = X1 - X0 + 1, Z1 - Z0 + 1
xs, zs = np.arange(X0, X1 + 1, dtype=np.float32), np.arange(Z0, Z1 + 1, dtype=np.float32)
X, Z = np.meshgrid(xs, zs)
rng = random.Random(22)
nrg = np.random.default_rng(22)
D2R = math.pi / 180


def P(r, deg):
    return (r * math.cos(deg * D2R), r * math.sin(deg * D2R))


def add(a, b, k=1):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(x, z, scale, seed=0, oct=4):
    """Cheap smooth value noise, about -1..1."""
    out, amp, tot = 0, 1, 0
    for o in range(oct):
        g = np.random.default_rng(seed * 31 + o).uniform(-1, 1, (64, 64)).astype(np.float32)
        u, v = x / scale * 2 ** o + 700.3, z / scale * 2 ** o + 700.7
        iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - iu, v - iv
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        a, b, c, d = g[iv % 64, iu % 64], g[iv % 64, (iu + 1) % 64], g[(iv + 1) % 64, iu % 64], g[(iv + 1) % 64, (iu + 1) % 64]
        out = out + amp * ((a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv)
        tot += amp
        amp *= .5
    return out / tot


def seg(x, z, a, b):
    """distance to segment, and 0..1 along it"""
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz + 1e-9), 0, 1)
    return np.hypot(x - a[0] - t * dx, z - a[1] - t * dz), t


def ang(x, z):
    return (np.degrees(np.arctan2(z, x)) + 360) % 360


def face_to(x, z, tx, tz):
    return math.degrees(math.atan2(tx - x, tz - z))


def local(c, yaw, lx, lz):
    """Building-local (door is +Z) to world."""
    a = yaw * D2R
    return c[0] + lx * math.cos(a) + lz * math.sin(a), c[1] - lx * math.sin(a) + lz * math.cos(a)


# ---- layout ----------------------------------------------------------------------------------------------
ZK = ['Allotments', 'Prairie', 'Orchard', 'Bog', 'Ridge', 'Beach', 'Peaks', 'Canyon', 'Underroot', 'Volt', 'Cove', 'Summit', 'Woods']
ZT = ['The Allotments', 'Sugarbeet Prairie', 'Wobbly Orchard', 'Soggy Bottom Bog', 'Turbine Ridge', 'Brine Beach', 'Frostbeet Peaks',
      'Borscht Canyon', 'The Underroot', 'Volt Island', "Smuggler's Cove", 'Summit Patch', 'Whispering Woods']
WOODS, HUBZ = 12, 255
HUB_R, HUB_Y = 50, 4.0
AL, AL_R, AL_A = P(86, 205), 24, 25                    # the Allotments, and which way their lane runs to the hub
CAVE, CAVE_FR, CAVE_Y = (-320, -320), 64, -45.0
VOLT, VOLT_R, BEETALOO = (365, 10), 64, (372, 10)
COVE, COVE_R, HEAD = P(228, 248), 13, P(230, 248)
SUMMIT = P(300, 175)
RIM = {4: 187, 6: 192, 7: 188}                         # the cliff edge each outer area stands behind
SEC = {4: (40, 130), 6: (130, 220), 7: (286, 349)}
HUBGATES = {0: 205, 1: 0, 2: 65, 3: 135, 5: 270}
GATEPOS = {z: P(HUB_R, a) for z, a in HUBGATES.items()}
GATEPOS.update({4: P(185, 95), 6: P(192, 170), 7: P(188, 320)})
LIFT = (-119.5, 225.5)                                 # P(255, 118), on the grid so the shaft lines up
LIFT_Y = 18.0
CAMP = P(207, 166)
BRIDGE = ((272, 10), (306, 10))
OPENS = {-1: 1, 0: 0, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7}
MESAS = [(P(236, 316), 9, 20.0), (P(272, 304), 11, 24.0), (P(300, 333), 8, 17.0), (P(232, 290), 7, 16.0), (P(252, 342), 7, 21.0)]
PONDS = [(P(108, 140), 9), (P(72, 168), 6), (P(150, 112), 8), (P(112, 104), 6), (P(176, 136), 7), (P(118, 178), 7), (P(150, 182), 6)]
# the waterfall hiding Smuggler's Cove: 18 m of rock with a pool in front; Beach field 6 grows round it, not into it
WF = P(201.5, 248)
FN = (-WF[0] / math.hypot(*WF), -WF[1] / math.hypot(*WF))        # out of the cliff face, towards the town
FT = (FN[1], -FN[0])


def wf_uv(x, z):
    """Across the waterfall face (u) and out from it (s)."""
    return (x - WF[0]) * FT[0] + (z - WF[1]) * FT[1], (x - WF[0]) * FN[0] + (z - WF[1]) * FN[1]

# ---- coast: a polar outline round the town plus Volt Island ----------------------------------------------
CP = [(0, 279), (12, 274), (26, 262), (36, 236), (43, 214), (47, 222), (53, 300), (70, 312), (90, 314), (110, 312), (126, 318),
      (134, 338), (150, 346), (175, 349), (200, 344), (213, 336), (218, 300), (223, 238), (232, 226), (240, 240), (248, 256),
      (256, 242), (264, 230), (276, 226), (283, 236), (290, 318), (300, 334), (320, 338), (340, 330), (347, 300), (353, 284), (360, 279)]
CPA, CPR = np.array([c[0] for c in CP], np.float32), np.array([c[1] for c in CP], np.float32)


def coastR(a):
    return np.interp(a, CPA, CPR)


def coast(x, z):
    c = np.hypot(x, z) - coastR(ang(x, z)) + fbm(x, z, 26, 3) * 5
    return np.minimum(c, np.hypot(x - VOLT[0], z - VOLT[1]) - VOLT_R + fbm(x, z, 14, 4) * 2.5)


# ---- barriers (cliff lines, the town wall, the garden wall) ----------------------------------------------
bar = []        # (a, b, style): cliff | wall | brick | none


def arc(c, r, a0, a1, style='cliff', step=6, gaps=()):
    """Arc a0..a1 (deg) round c, leaving a 8.2 m gap at each angle in gaps."""
    n = max(1, int(abs(a1 - a0) * D2R * r / step))
    pts = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    cut = [(g, 4.1 / r / D2R) for g in gaps]
    for p, q in zip(pts, pts[1:]):
        lo, hi = min(p, q), max(p, q)
        for g, w in cut:
            for gg in (g, g - 360, g + 360):
                if lo < gg + w and hi > gg - w:
                    if lo < gg - w: hi = gg - w
                    else: lo = gg + w
        if hi - lo > .05: bar.append(((c[0] + r * math.cos(lo * D2R), c[1] + r * math.sin(lo * D2R)), (c[0] + r * math.cos(hi * D2R), c[1] + r * math.sin(hi * D2R)), style))


def line(*pts, style='cliff', step=12):
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(math.dist(a, b) / step))
        for i in range(n):
            bar.append(((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n), (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n), style))


arc((0, 0), HUB_R, 0, 360, 'wall', 4, HUBGATES.values())
# the Allotments: a walled garden whose lane meets the town wall at its gate
ag = math.degrees(math.asin(4.2 / AL_R))
arc(AL, AL_R, AL_A + ag, AL_A - ag + 360, 'brick', 4)
lu = P(1, AL_A)
for s in (-1, 1):
    e = add(AL, P(AL_R, AL_A + s * ag))
    g = add(GATEPOS[0], (-lu[1] * s * 4.2, lu[0] * s * 4.2))
    line(e, add(g, lu, -.3), style='brick', step=4)
# separators between the inner areas
line(P(HUB_R, 40), P(240, 40))
line(P(HUB_R, 95), P(120, 95), P(RIM[4], 88))
line(P(HUB_R, 225), P(250, 225))
line(P(HUB_R, 320), P(150, 320), P(RIM[7], 327))
# outer rims, each with its gate, and the walls between the outer areas
arc((0, 0), RIM[4], 40, 130, gaps=[95])
line(P(RIM[4], 130), P(RIM[6], 130), P(360, 130))
arc((0, 0), RIM[6], 130, 220, gaps=[170])
line(P(RIM[6], 220), P(330, 220))
arc((0, 0), RIM[7], 286, 349, gaps=[320])
line(P(RIM[7], 286), P(345, 286))
line(P(RIM[7], 349), P(345, 349))
# Smuggler's Cove: a ring of cliff with one narrow gap, behind the waterfall
cg = math.degrees(math.asin(3.4 / (COVE_R + .5)))
arc(COVE, COVE_R + .5, 68 + cg, 68 - cg + 360, step=5)
COVE_GAP = add(COVE, P(COVE_R + .5, 68))
SLIM_AT = list(GATEPOS.values()) + [COVE_GAP]            # cliffs beside these stay slim, so the way through stays open


def bdist(styles):
    """Distance to the nearest barrier of these styles, only computed near each one."""
    D = np.full(X.shape, 99, np.float32)
    for a, b, s in bar:
        if s not in styles: continue
        i0, i1 = int(max(0, min(a[0], b[0]) - 16 - X0)), int(min(W, max(a[0], b[0]) + 17 - X0))
        j0, j1 = int(max(0, min(a[1], b[1]) - 16 - Z0)), int(min(H, max(a[1], b[1]) + 17 - Z0))
        if i1 <= i0 or j1 <= j0: continue
        D[j0:j1, i0:i1] = np.minimum(D[j0:j1, i0:i1], seg(X[j0:j1, i0:i1], Z[j0:j1, i0:i1], a, b)[0])
    return D


BD = bdist(('cliff', 'wall', 'brick'))
BDC = bdist(('cliff',))

# ---- height ------------------------------------------------------------------------------------------------
C = coast(X, Z)
inl = -C
Rr = np.hypot(X, Z)
A = ang(X, Z)


def sector_w(a0, a1, soft=6):
    d0 = (A - a0 + 180) % 360 - 180
    d1 = (a1 - A + 180) % 360 - 180
    return sm(-soft, soft, d0) * sm(-soft, soft, d1)


f17, f46 = fbm(X, Z, 17, 12), fbm(X, Z, 46, 11)
wts = [sector_w(320, 40), sector_w(40, 95), sector_w(95, 185), sector_w(185, 225), sector_w(225, 320)]
hts = [4.6 + 1.7 * f46 + .7 * f17,                                       # Prairie: rolling
       8.4 + 4.4 * fbm(X, Z, 34, 14) + 1.0 * f17,                        # Orchard: hills
       2.1 + .5 * fbm(X, Z, 30, 13),                                     # Bog: low and wet
       4.4 + 1.5 * f46,                                                  # Woods
       3.4 + 1.2 * fbm(X, Z, 20, 16)]                                    # Beach: dunes
T = sum(w * t for w, t in zip(wts, hts)) / sum(wts)
T = T * sm(52, 82, Rr) + HUB_Y * (1 - sm(52, 82, Rr))
wbe = wts[4] / sum(wts)
h = np.where(inl < 0, np.maximum(-7, inl * .22), 2.8 * sm(0, 16, inl))
roll = sm(8, 30 + 22 * wbe, inl)
h = h + roll * (T - 2.8)


def flat(cx, cz, r, y, soft=8):
    global h
    w = 1 - sm(r, r + soft, np.hypot(X - cx, Z - cz))
    h = h * (1 - w) + y * w


def ramp(a, b, width, ya, yb, soft=1.2):
    global h
    d, t = seg(X, Z, a, b)
    w = 1 - sm(width / 2, width / 2 + soft, d)
    h = h * (1 - w) + (ya + (yb - ya) * t) * w


def raise_to(w, y):
    """Outer areas stand behind cliffs and fall to the sea in cliffs."""
    global h
    w = w * sm(-2, 5, inl)
    h = h * (1 - w) + y * w


# the bog's ponds sit below the sea level, so the sea plane fills them
for (px, pz), pr in PONDS:
    pw = 1 - sm(pr * .45, pr, np.hypot(X - px, Z - pz) + fbm(X, Z, 6, 30) * 1.6)
    h = h * (1 - pw) + -1.2 * pw
flat(0, 0, HUB_R + 2, HUB_Y, 8)
flat(*AL, AL_R + 2, HUB_Y, 5)
ramp(GATEPOS[0], add(AL, P(AL_R - 3, AL_A)), 9, HUB_Y, HUB_Y)
# Turbine Ridge: a windy plateau with one ramp up from the bog
raise_to(sector_w(43, 131, 1.2) * sm(RIM[4] - 1, RIM[4] + 4, Rr + fbm(X, Z, 8, 20) * 1.2), 18 + .7 * fbm(X, Z, 40, 21) + .25 * f17)
RAMP4 = (P(136, 106), P(184.5, 95.6))
ramp(*RAMP4, 7.5, 2.4, 18)
flat(*LIFT, 5, LIFT_Y, 3)
# Frostbeet Peaks: three shelves and a peak; a pass from the bog climbs out of base camp
rp = Rr + fbm(X, Z, 20, 22) * 2.5
raise_to(sector_w(130, 221, 1.2) * sm(RIM[6] - 1, RIM[6] + 4, Rr + fbm(X, Z, 8, 23) * 1.2), 20 + 8 * sm(254, 259, rp) + 8 * sm(281, 286, rp) + .45 * f17)
for a in (142, 212):
    ramp(P(250, a), P(266, a), 6.5, 20, 28)
for a in (150, 196):
    ramp(P(277, a), P(293, a), 6.5, 28, 36)
dS = np.hypot(X - SUMMIT[0], Z - SUMMIT[1])
cone = np.where(dS < 10.5, 55 + fbm(X, Z, 5, 24) * .25, 55 - (dS - 10.5) * 1.55 + fbm(X, Z, 6, 25) * .8)
h = np.where((dS < 34) & (h > 15), np.maximum(h, cone), h)
SPIRAL = [add(SUMMIT, P(21 - 9.5 * t, 180 + 250 * t)) for t in np.linspace(0, 1, 13)]
TOP = SPIRAL[-1]
for i, (p, q) in enumerate(zip(SPIRAL, SPIRAL[1:])):
    ramp(p, q, 2.6, 36 + 19 * i / 12, 36 + 19 * (i + 1) / 12, .6)
flat(*CAMP, 14, 3.2, 3)
ramp(GATEPOS[6], CAMP, 9, 3.0, 3.2)
CLIMB = (add(CAMP, P(13, 172)), P(250, 171))
ramp(*CLIMB, 8, 3.2, 20)
# Borscht Canyon: a floor below red walls, with flat-topped mesas
wc = sector_w(286, 349, 1.2) * sm(RIM[7] - 1, RIM[7] + 3, Rr)
Rc = coastR(A)
dside = np.minimum((A - 286) % 360, (349 - A) % 360) * D2R * Rr
cwall = np.maximum(sm(Rc - 26, Rc - 15, Rr), 1 - sm(4, 12, dside))
raise_to(wc, 2.0 + .45 * f17 + cwall * (24 + 6 * fbm(X, Z, 9, 26)))
for (mx, mz), mr, my in MESAS:
    w = (1 - sm(mr, mr + 2.2, np.hypot(X - mx, Z - mz) + fbm(X, Z, 7, 27) * 1.5)) * wc
    h = h * (1 - w) + (my + fbm(X, Z, 11, 28) * .4) * w
# the canyon rim is a lip of rock, open at the mouth
lip = (1 - sm(2, 7, BDC)) * sector_w(286, 349, 1) * sm(150, 180, Rr) * sm(7, 12, np.hypot(X - GATEPOS[7][0], Z - GATEPOS[7][1]))
h = h + 5 * lip
# Volt Island: flat, with the Beetaloo on a rise
dV, dB = np.hypot(X - VOLT[0], Z - VOLT[1]), np.hypot(X - BEETALOO[0], Z - BEETALOO[1])
raise_to((1 - sm(VOLT_R - 10, VOLT_R - 4, dV + fbm(X, Z, 9, 29) * 2)), 5 + .3 * f17 + 3 * (1 - sm(11, 18, dB)))
flat(266, 10, 6, 2.6, 4)
flat(310, 10, 5, 4.4, 4)
# Smuggler's Cove: a headland with a hollow inside, a passage behind the waterfall and an inlet from the sea
dH = np.hypot(X - HEAD[0], Z - HEAD[1])
raise_to(1 - sm(22, 27, dH + fbm(X, Z, 8, 31) * 2), 13 + fbm(X, Z, 7, 32) * 1.5)
dC = np.hypot(X - COVE[0], Z - COVE[1])
w = 1 - sm(COVE_R - 1, COVE_R + 1.5, dC + fbm(X, Z, 5, 33) * .8)
h = h * (1 - w) + (1.6 + .1 * f17) * w
ramp(P(200, 248), P(228 - COVE_R + 3, 248), 5.0, 2.4, 1.7, .8)
ramp(add(COVE, P(6, 248)), add(COVE, P(32, 246)), 7, -1.6, -3, 2)
# cliffs sit on a low ridge so nothing shows through underneath
h = h + 2.2 * (1 - sm(.6, 2.6, BDC)) * sm(-6, 2, inl)
# the Underroot: a cave under the sea
CR = np.hypot(X - CAVE[0], Z - CAVE[1]) + fbm(X, Z, 12, 14) * 2.5
cv = CR < CAVE_FR + 26
h = np.where(cv, CAVE_Y + fbm(X, Z, 14, 15) * .9 + np.maximum(0, CR - CAVE_FR) * 2.2, h)
RAILS = add(CAVE, P(46, 90))
flat(*RAILS, 4, CAVE_Y, 3)
h = h.astype(np.float32)


def hat(x, z):
    u, v = x - X0, z - Z0
    i, j = int(min(W - 2, max(0, math.floor(u)))), int(min(H - 2, max(0, math.floor(v))))
    fu, fv = u - i, v - j
    return float((h[j, i] * (1 - fu) + h[j, i + 1] * fu) * (1 - fv) + (h[j + 1, i] * (1 - fu) + h[j + 1, i + 1] * fu) * fv)


def mask_at(M, x, z):
    return M[np.clip(np.round(z - Z0).astype(int), 0, H - 1), np.clip(np.round(x - X0).astype(int), 0, W - 1)]


# ---- zones: which area every metre belongs to (255 = the town, or nowhere) ----------------------------
def zone_map(x, z):
    r, a = np.hypot(x, z), ang(x, z)
    s95 = np.interp(r, [0, 120, RIM[4], 999], [95, 95, 88, 88])
    s320 = np.interp(r, [0, 150, RIM[7], 999], [320, 320, 327, 327])
    zm = np.full(np.shape(x), WOODS, np.uint8)
    zm[(a >= s320) | (a < 40)] = 1
    zm[(a >= 40) & (a < s95)] = 2
    zm[(a >= s95) & (a < 185)] = 3
    zm[(a >= 225) & (a < s320)] = 5
    for zi in (4, 6, 7):
        zm[(r >= RIM[zi]) & (a >= SEC[zi][0]) & (a < SEC[zi][1])] = zi
    lane = seg(x, z, GATEPOS[0], AL)[0]
    zm[(np.hypot(x - AL[0], z - AL[1]) < AL_R + .5) | ((lane < 4.3) & (r >= HUB_R))] = 0
    zm[np.hypot(x - COVE[0], z - COVE[1]) < COVE_R + 1] = 10
    zm[np.hypot(x - SUMMIT[0], z - SUMMIT[1]) < 11] = 11
    zm[r < HUB_R] = HUBZ
    zm[coast(x, z) > 1.5] = HUBZ
    zm[np.hypot(x - VOLT[0], z - VOLT[1]) < VOLT_R + 6] = 9
    zm[np.hypot(x - CAVE[0], z - CAVE[1]) < CAVE_FR + 20] = 8
    return zm


ZM = zone_map(X, Z)
ZM[(h < -.2) & (ZM != 8) & (ZM != 9)] = HUBZ

# ---- placements --------------------------------------------------------------------------------------------
items, excl, solid, foot = [], [], [], []


def place(model, x, z, yaw=0, y=None, s=1.0, kind='', clear=0, block=0, pitch=0, roll=0, dy=0, **kw):
    it = dict(m=model, x=round(x, 3), y=round((hat(x, z) if y is None else y) + dy, 3), z=round(z, 3), yaw=round(yaw, 1), pitch=round(pitch, 1), roll=round(roll, 1), s=round(s, 3), k=kind, p={k: v for k, v in kw.items()})
    items.append(it)
    if clear: excl.append((x, z, clear))
    if block: solid.append((x, z, block))
    return it


def building(model, c, yaw, hw, hd, kind='barn', door=None, y=None, **kw):
    """A building with a rectangular footprint that robots walk round; door=(half width) leaves its +Z wall open."""
    place(model, *c, yaw, y=y, kind=kind, clear=math.hypot(hw, hd) + 1.5, **kw)
    foot.append((c, yaw, hw, hd, door))


def target(x, z, tx, tz, dy):
    """A bullseye on a post, or hanging from a balloon when it is high up or over the water."""
    g = hat(x, z)
    # lane P2: in the Underroot the floor is ~45 m below the sea, so max(g, .4) floated its balloons above the cave roof
    floor = g if math.hypot(x - CAVE[0], z - CAVE[1]) < CAVE_FR + 26 else max(g, .4)
    if dy < 3.2 and g > .8: place('TargetPost', x, z, face_to(x, z, tx, tz), dy=-.05, kind='target', clear=.6)
    else: place('TargetBalloon', x, z, face_to(x, z, tx, tz), y=floor + max(3.2, min(dy, 9)), kind='target')


stations, npcspots = [], []


def station(i, zone, x, z, title, yaw=None):
    yaw = face_to(x, z, 0, 0) if yaw is None else yaw
    place('Station', x, z, yaw, kind='station', id=i, zone=zone, clear=8, block=0)
    foot.append(((x, z), yaw, 6.5, 2.6, None))
    stations.append(dict(id=i, zone=zone, x=round(x, 2), z=round(z, 2), yaw=round(yaw, 1), title=title))


def npc(i, x, z, yaw, stage='', model=None, real=True, dy=0):
    if real: place(model or 'Npc' + i.capitalize(), x, z, yaw, kind='npc', id=i, clear=1.6, dy=dy)
    npcspots.append(dict(id=i, stage=stage, x=round(x, 2), z=round(z, 2), yaw=round(yaw, 1)))


# ---- Beetsburg ----------------------------------------------------------------------------------------------
place('StormDrain', 0, 0, 0, kind='drain', clear=2.5, block=1.2)
for i in range(8):
    x, z = P(20, 22.5 + i * 45)
    place(f'ThunderStone{i % 3}', x, z, face_to(x, z, 0, 0), kind='stone', id=i, clear=2.2, block=1, dy=-.05)
place('ChargingDock', 6.6, 6.6, face_to(6.6, 6.6, 0, 0), kind='solid', clear=1.6, block=.6)
npc('bolt', 6, 6, face_to(6, 6, 0, 0), 'hub', 'NpcBolt')
for i in range(8):
    x, z = P(12.5, i * 45)
    place('Bench', x, z, face_to(x, z, 0, 0) + 180, kind='solid', clear=1.4, block=.5)
# the Shed (replaces the barn): door faces the square, tool wall on its left
SHED = P(35, 33)
SY = HUB_Y
SYAW = face_to(*SHED, 0, 0)
building('Shed', SHED, SYAW, 7, 10, door=1.6, y=SY)


def shed(lx, ly, lz, lyaw, model, kind='', **kw):
    """Shed-local placement (door is +Z), the same convention as the first game's barn."""
    x, z = local(SHED, SYAW, lx, lz)
    place(model, x, z, lyaw + SYAW, y=SY + .1 + ly, kind=kind, **kw)


TOOLS = (('Pitchfork', 90, 90), ('Rake', 240, 90), ('Vacuum', 600, 0), ('Beacon', 600, 90), ('GustFan', 900, 0), ('Launcher', 1600, 0),
         ('Scythe', 2400, 90), ('MoleBot', 4000, 0), ('Tractor', 12000, 0))
for i, (t, pr, roll_) in enumerate(TOOLS):
    z = 8.0 - i * 1.9
    shed(-6.68, 2.95, z, 90, 'Sign_' + t)
    shed(-6.6, 1.2, z, 90, f'Price_{pr}', 'price', tool=t)
    if t == 'Tractor': shed(-4.4, 0, z + .3, 90, t, 'shop', tool=t, price=pr, roll=0, yawadd=0)
    else: shed(-6.45, 1.95, z, 90, t, 'shop', tool=t, price=pr, roll=roll_, yawadd=0)
    if i % 2 == 0: shed(-6.72, 3.5, z, 90, 'WallLamp', 'lamp')
shed(0, 0, -5.5, 0, 'Pedestal', 'keyped', field=-1, gate=OPENS[-1])
shed(6.66, 2.9, -5.5, -90, 'Sign_Replant'); shed(6.66, 1.6, -5.5, -90, 'Lever', 'rescue'); shed(6.72, 3.5, -5.5, -90, 'WallLamp', 'lamp')
shed(5.9, 0, 6.2, -90, 'Jukebox', 'jukebox'); shed(6.72, 3.5, 6.2, -90, 'WallLamp', 'lamp')
shed(4.6, 0, 1.6, -90, 'ShedCounter', 'solid'); shed(6.66, 2.9, 1.6, -90, 'Sign_Seeds')  # the seed machine is part of ShedCounter
npc('tilly', *local(SHED, SYAW, 5.9, 1.4), SYAW - 90, 'shed')
for lx, ly, lz, yw in ((5.6, 0, -8.6, 5), (4.6, 0, -8.8, 95), (5.4, .75, -8.7, 20), (-5.6, 0, -8.7, 15)):
    shed(lx, ly, lz, yw, 'HayBale', 'solid')
shed(5.8, 0, -2.4, 0, 'Chest', 'chest', coins=40); shed(-5.4, 0, 9.2, 0, 'Barrel', 'solid')
shed(0, 5.4, -9.25, 0, 'TargetWall', 'target')
# town hall: the Mayor on the steps, his bobblehead shelves inside the porch
HALL = P(37, 106)
HYAW = face_to(*HALL, 0, 0)
building('TownHall', HALL, HYAW, 7.5, 6.5, door=4.6)
npc('mayor', *local(HALL, HYAW, 0, 7.5), HYAW, 'steps', dy=.92)  # on the porch floor (y .9), in front of the columns
for k in range(3):
    x, z = local(HALL, HYAW, 0, 3.25)
    place('Shelf', x, z, HYAW, y=HUB_Y + .45 + .62 + k * .62, s=3.2, kind='shelf')
for i in range(30):
    x, z = local(HALL, HYAW, -4.05 + (i % 10) * .9, 3.3)
    place('FigSlot', x, z, HYAW, y=HUB_Y + .45 + .7 + (i // 10) * .62, kind='bobbleslot', id=i)
station(0, -1, *P(34, 238), 'Beetsburg Central')
SUBST = P(34, 318)
building('Substation', SUBST, face_to(*SUBST, 0, 0), 5.5, 4.5, kind='solid')
npc('trix', *P(26, 316), face_to(*P(26, 316), 0, 0), 'hub')
building('Bandstand', P(33, 170), face_to(*P(33, 170), 0, 0), 4.5, 4.5, kind='solid')
for i_, (r_, a) in enumerate(((39, 150), (39, 190), (37, 282), (40, 300), (38, 345), (39, 120))):
    x, z = P(r_, a); place(f'MarketStall{i_ % 3}', x, z, face_to(x, z, 0, 0), kind='solid', clear=2.6, block=1.4)
LAMPS = [P(26.5, a) for a in (11, 56, 75, 125, 145, 195, 215, 260, 280, 350)] + [P(44, a + s * 6.5) for a in HUBGATES.values() for s in (-1, 1)]
for x, z in LAMPS:
    place('LampPost', x, z, face_to(x, z, 0, 0), kind='lantern', clear=.9, block=.3)
ring = LAMPS[:10]
for a, b in zip(ring, ring[1:] + ring[:1]):
    if math.dist(a, b) < 22:
        place('Bunting', (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, face_to(*a, *b) - 90, y=HUB_Y + 3.6, kind='deco', span=round(math.dist(a, b), 2))
for a in (20, 48, 88, 160, 182, 228, 250, 296, 333, 4):
    x, z = P(30, a); place('Planter', x, z, face_to(x, z, 0, 0), kind='solid', clear=1.2, block=.6)
for a in (40, 100, 230, 300):
    x, z = P(46.5, a); place('FlowerBed', x, z, face_to(x, z, 0, 0), kind='deco', clear=1.8)
place('Fountain', *P(25, 228), 30, kind='fountain', buff='speed', clear=2.2, block=.8)
place('Fountain', *P(25, 88), 0, kind='fountain', buff='luck', clear=2.2, block=.8)
place('SellChute', *P(25, 349), face_to(*P(25, 349), 0, 0), kind='sell', cost=0, zone=-1, clear=2.6, block=1)

# gates, each with its signpost
GATES = []
for zi, (x, z) in sorted(GATEPOS.items()):
    yaw = face_to(x, z, 0, 0) + (180 if zi == 0 else 0)       # the padlock faces whoever arrives with the key
    place('Gate', x, z, yaw, kind='gate', zone=zi, clear=5)
    GATES.append(dict(zone=zi, x=round(x, 2), z=round(z, 2), yaw=round(yaw, 1)))
    if zi:
        a = math.degrees(math.atan2(z, x)); r_ = math.hypot(x, z)
        px, pz = P(r_ - 3.2, a + 7.5 * 50 / r_)
        place('Post_' + ZK[zi], px, pz, face_to(px, pz, 0, 0), kind='solid', block=.3)


def al(u, v):
    """The Allotments' own frame: u runs towards the town gate, v across."""
    return add(add(AL, P(u, AL_A)), P(v, AL_A + 90))


ALG = face_to(*AL, *GATEPOS[0])
# the Allotments: where the Beet Express crashed into the garden wall
train = al(-14.5, 1)
place('CrashedTrain', *train, ALG + 90, roll=4, kind='barn', clear=0)
foot.append((train, ALG + 90, 2.0, 9.5, None))
SPAWN = al(-9.5, -6.5)
npc('bolt', *al(-6.5, -9.5), face_to(*al(-6.5, -9.5), *SPAWN), 'arrival', real=False)
for i in range(20):
    la = (62 + i * 9.5) if i < 10 else (213 + (i - 10) * 9.5)
    x, z = add(AL, P(19.5, AL_A + la))
    place('SeedBed', x, z, face_to(x, z, *AL), kind='seedbed', id=i, clear=1.1)
place('SellChute', *al(9, -10), face_to(*al(9, -10), *AL), kind='sell', cost=0, zone=0, clear=2.4, block=1)
place('Pedestal', *al(10, 8.5), 120, kind='keyped', field=0, gate=OPENS[0], clear=2, block=.6)
place('Scarecrow', *al(1.5, 0), ALG, kind='solid', clear=.8, block=.4)
for u, v, m_ in ((-7, 11, 'ColdFrame'), (-3.5, 13.2, 'ColdFrame'), (-9, -12, 'BeanPoles'), (-5.5, -14, 'BeanPoles'), (12.5, 2, 'BeanPoles')):
    x, z = al(u, v); place(m_, x, z, face_to(x, z, *AL), kind='solid', clear=1.4, block=.6)
place('Chest', *al(-1, 17), 0, kind='chest', coins=3); place('CoinPile', *al(4, -15), kind='coins', coins=1.5); place('CoinPile', *al(-12, 9), kind='coins', coins=1.5)
target(*al(14, -6), *AL, 3.6)

# ---- Sugarbeet Prairie --------------------------------------------------------------------------------------
station(1, 1, *P(64, 14), 'Prairie Halt')
place('Windpump', *P(118, 26), 30, s=1.6, kind='solid', clear=4, block=1.6)
place('BarnRuin', *P(196, 30), 210, kind='barn', clear=10)
foot.append((P(196, 30), 210, 6, 8, None))
for a, r_ in ((340, 175), (15, 236), (35, 140)):
    place('Windpump', *P(r_, a), rng.uniform(0, 360), kind='solid', clear=3, block=1.2)
# six segments along X (blender/landmarks.py storm_bridge), deck rising from the Prairie bank (2.6) to Volt (4.4)
BL = BRIDGE[1][0] - BRIDGE[0][0]
for i in range(6):
    place(f'StormBridge{i}', BRIDGE[0][0] + (i + .5) * BL / 6, 10, 0, y=round(2.65 + (i + .5) / 6 * 1.75, 2), kind='bridge', id=i,
          tilt=round(math.degrees(math.atan2(1.75, BL)), 2), len=round(BL / 6, 2))
excl += [(267, 10, 7), (309, 10, 7)]

# ---- Wobbly Orchard ----------------------------------------------------------------------------------------
station(2, 2, *P(64, 78), 'Orchard Halt')
GT = P(176, 72)
place('TreeCrooked', *GT, 40, s=1.15, kind='tree', clear=6, block=1.6)
place('Boomerang', *add(GT, P(4, 250)), 20, dy=.5, kind='pickup', tool='Boomerang', clear=1.5, s=1.6)
place('CiderPress', *P(120, 72), 180, kind='solid', clear=3.5, block=1.8)

# ---- Soggy Bottom Bog ----------------------------------------------------------------------------------------
station(3, 3, *P(64, 124), 'Bog Halt')
WIL = P(150, 150)
place('Willow', *WIL, 10, s=2.6, kind='tree', clear=11, block=2)
MOM = add(WIL, P(4.5, 330))
npc('mother', *MOM, face_to(*MOM, 0, 0), 'willow')

# ---- Turbine Ridge ---------------------------------------------------------------------------------------------
station(4, 4, *P(203, 101), 'Ridge Top')
LAB = P(242, 85)
building('Lab', LAB, face_to(*LAB, 0, 0), 6.5, 5.5)
npc('prof', *P(232, 85), face_to(*P(232, 85), 0, 0), 'lab')
npc('trix', *P(233, 80), face_to(*P(233, 80), 0, 0), 'ridge', real=False)
place('Elevator', *LIFT, 0, y=LIFT_Y, kind='elevator', to='cave', fix=2500, clear=4.5, block=2.1)
place('LiftRails', *RAILS, 0, y=CAVE_Y, kind='elevator', to='ridge', clear=5, block=1.8)
MAST = P(288, 110)
place('RadioMast', *MAST, 0, kind='solid', clear=3, block=1.4)
place('Radio', *add(MAST, P(4, 270)), 30, dy=.5, kind='pickup', tool='Airstrike', clear=1.5, s=1.8)
TURB = [P(296, a) for a in (54, 62, 70, 78, 88, 98, 118)] + [P(262, a) for a in (50, 107)] + [P(205, 64), P(208, 124), P(246, 125)]
for x, z in TURB:
    place('WindTurbine', x, z, 200 + rng.uniform(-10, 10), kind='windturbine', clear=4, block=1.2)
for a, b in ((GATEPOS[4], LAB), (LAB, LIFT), (LAB, MAST)):
    n = max(1, round(math.dist(a, b) / 24))
    for i in range(1, n + (b != LIFT)):
        x, z = a[0] + (b[0] - a[0]) * i / n + 5, a[1] + (b[1] - a[1]) * i / n + 3
        place('PowerPole', x, z, face_to(*a, *b), kind='solid', clear=1.2, block=.4)

# ---- Brine Beach -------------------------------------------------------------------------------------------------
station(5, 5, *P(64, 284), 'Brine Beach')
DOCK = P(236, 262)
place('Docks', *DOCK, face_to(*DOCK, 0, 0) + 180, y=1.2, kind='barn', clear=6)
place('PirateShip', *P(262, 266), face_to(*P(262, 266), 0, 0) + 90, y=.25, kind='ship', clear=0)
npc('captain', *P(185, 262), face_to(*P(185, 262), 0, 0), 'docks')
LH = P(219, 280)
place('Lighthouse', *LH, 0, kind='lighthouse', clear=5, block=3)
place('Waterfall', *WF, face_to(*WF, 0, 0), kind='waterfall', top=13.5, clear=2.5)

# ---- Frostbeet Peaks -----------------------------------------------------------------------------------------------
station(6, 6, *add(CAMP, P(9, 120)), 'Base Camp')
npc('sven', *P(205, 165), face_to(*P(205, 165), 0, 0), 'camp')
# Sven's camp (blender/landmarks.py base_camp): tents on its -Z side, so face +Z towards the climb out of the hollow
place('BaseCamp', *CAMP, face_to(*CAMP, *P(196, 150)), kind='barn', clear=7)
place('FrozenFall', *P(255.5, 182), face_to(*P(255, 182), 0, 0), y=20, kind='deco', clear=3)
for i, (r_, a) in enumerate(((262, 136), (290, 207), (340, 160))):
    place('Goat', *P(r_, a), rng.uniform(0, 360), kind='goat', id=i, clear=1.4)
place('Pogo', *add(SUMMIT, P(3.5, 300)), 0, dy=.5, kind='pickup', tool='Pogo', clear=1.5, s=1.6)

# ---- Borscht Canyon -------------------------------------------------------------------------------------------------
station(7, 7, *P(203, 327), 'Canyon Junction')
npc('dusty', *P(200, 315), face_to(*P(200, 315), 0, 0), 'mouth')
(gx_, gz_), _, gy_ = MESAS[1]
place('GiantBeet', gx_, gz_, 0, kind='giant', dy=1.1, block=1.4)
GEY = []
for (mx, mz), mr, my in MESAS:
    for k in range(2):
        a = math.degrees(math.atan2(-mz, -mx)) + (k * 2 - 1) * 35       # on the side facing the canyon mouth
        GEY.append(add((mx, mz), P(mr + 5.5, a)))
for i, (x, z) in enumerate(GEY):
    place('Geyser', x, z, 0, kind='geyser', clear=2.6)

# ---- Volt Island -----------------------------------------------------------------------------------------------------
station(8, 9, 318, -6, 'Volt Island', 0)
place('Beetaloo', *BEETALOO, -90, kind='beetaloo', clear=12, block=7)
place('BigLever', BEETALOO[0] - 13, BEETALOO[1] - 3, -90, kind='lever', clear=2, block=.6)
for i, a in enumerate((45, 135, 225, 315)):
    x, z = add(BEETALOO, P(23, a)); place('VoltPylon', x, z, face_to(x, z, *BEETALOO), kind='pylon', id=i, clear=3, block=1.1)
npc('trix', BEETALOO[0] - 15, BEETALOO[1] + 4, -90 + 180, 'volt', real=False)
npc('dj', BEETALOO[0], BEETALOO[1] + 24, 180, 'ending', 'NpcDj')
for i in range(6):
    x, z = add(VOLT, P(54, 25 + i * 60)); place('TeslaCoil', x, z, rng.uniform(0, 360), kind='solid', clear=2, block=.8)

# ---- the Underroot ------------------------------------------------------------------------------------------------------
for i in range(8):
    a = i / 8 * 360 + 22.5
    x, z = add(CAVE, P(CAVE_FR - 4, a)); place('RootArch', x, z, face_to(x, z, *CAVE), dy=-.4, s=1.9, kind='deco')
for i in range(12):
    x, z = add(RAILS, (0, -6 - i * 3.55)); place('Rail', x + 3.2, z, 0, kind='rail', dy=-.02)
place('Minecart', RAILS[0] + 3.2, RAILS[1] - 12, 0, kind='solid', dy=.12, clear=1.4)

# ---- masks ---------------------------------------------------------------------------------------------------------------
gz, gx = np.gradient(h)
slope = np.hypot(gx, gz)


def maxf(M, n=1):
    for _ in range(n):
        M = np.maximum.reduce([np.roll(np.roll(M, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    return M


steep = maxf(slope) > .95
blocked = (BD < 2.4) | (slope > 1.15) | ((h < .35) & ~cv) | (cv & (CR > CAVE_FR - 2))
for zi, (x, z) in GATEPOS.items():                            # gate gaps stay open
    blocked &= ~(np.hypot(X - x, Z - z) < 1.8)
for x, z, r in solid:
    blocked |= np.hypot(X - x, Z - z) < r + .25
for c, yaw, hw, hd, door in foot:
    a = yaw * D2R
    lx = (X - c[0]) * math.cos(a) - (Z - c[1]) * math.sin(a)
    lz = (X - c[0]) * math.sin(a) + (Z - c[1]) * math.cos(a)
    out = (np.abs(lx) < hw + .6) & (np.abs(lz) < hd + .6)
    if door: blocked |= out & ~((np.abs(lx) < hw - 1) & (np.abs(lz) < hd - 1.5)) & ~((np.abs(lx) < door) & (lz > 0))
    else: blocked |= out

# paths: cobbles in town, earth tracks out in the areas
PATHS = [(P(23, a), P(23, a + 36)) for a in range(0, 360, 36)]
for zi, a in HUBGATES.items():
    PATHS += [(P(24, a), P(HUB_R + 3, a))]
PATHS += [(P(24, a), P(28, a)) for a in (33, 106, 238, 318, 170)]
PATHS += [(GATEPOS[0], al(-4, 0)), (al(-4, 0), al(-9.5, -6.5))]
PATHS += [(P(HUB_R, 0), P(100, 3)), (P(100, 3), P(180, 6)), (P(180, 6), (264, 10)), ((306, 10), (BEETALOO[0] - 14, 10))]
PATHS += [(P(HUB_R, 65), P(100, 68)), (P(100, 68), P(160, 72))]
PATHS += [(P(HUB_R, 135), P(100, 130)), (P(100, 130), RAMP4[0]), (RAMP4[0], RAMP4[1]), (P(100, 130), P(140, 148)), (P(140, 148), P(178, 168)), (P(178, 168), CLIMB[1])]
PATHS += [(GATEPOS[4], P(222, 94)), (P(222, 94), LAB), (LAB, LIFT), (LAB, MAST)]
PATHS += [(P(HUB_R, 270), P(120, 268)), (P(120, 268), P(185, 262)), (P(185, 262), DOCK), (P(120, 268), P(168, 300)), (P(168, 300), GATEPOS[7]), (GATEPOS[7], P(230, 316)), (P(120, 268), WF)]
PATHS += [(P(90, 182), P(125, 200)), (P(125, 200), P(150, 212)), (P(150, 212), P(178, 205)), (P(125, 200), P(140, 188))]
PATHS += [(add(CAVE, P(10, a)), add(CAVE, P(50, a))) for a in (90, 210, 330)]


def path_dist(x, z):
    d = np.full(np.shape(x), 99, np.float32)
    for a, b in PATHS:
        d = np.minimum(d, seg(x, z, a, b)[0])
    return d


# ---- can you get everywhere, and only in key order? --------------------------------------------------------------------
def flood(R, walk):
    while True:
        was = R.sum()
        for _ in range(24):
            Q = R.copy()
            Q[1:] |= R[:-1]; Q[:-1] |= R[1:]; Q[:, 1:] |= R[:, :-1]; Q[:, :-1] |= R[:, 1:]
            R = Q & walk
        if R.sum() == was: return R


def cellof(x, z):
    return int(round(z - Z0)), int(round(x - X0))


BRIDGE_CELLS = (X > BRIDGE[0][0] - 8) & (X < BRIDGE[1][0] + 8) & (np.abs(Z - 10) < 3)
reach = np.zeros(X.shape, bool)
reach[cellof(*SPAWN)] = True
shut = np.zeros(X.shape, bool)
for zi, (x, z) in GATEPOS.items(): shut |= np.hypot(X - x, Z - z) < 5.5
walk = ~blocked
names = lambda R: sorted(ZK[z] if z < 13 else 'town' for z in np.unique(ZM[R & walk]))
CHAIN = []
for step in ['start', 0, 1, 2, 3, 4, 5, 6, 7, 'bridge']:
    if step == 'bridge': walk = walk | BRIDGE_CELLS
    elif step != 'start':
        x, z = GATEPOS[step]
        shut &= ~(np.hypot(X - x, Z - z) < 5.5)
    reach = flood(reach, walk & ~shut)
    if reach[cellof(*LIFT)] or reach[cellof(LIFT[0] + 2.5, LIFT[1])] or reach[cellof(LIFT[0], LIFT[1] + 2.5)]:
        reach[cellof(RAILS[0], RAILS[1] - 6)] = True
        reach = flood(reach, walk & ~shut)
    CHAIN.append((step, names(reach)))
    print('WORLD REACH after', step, ':', ', '.join(CHAIN[-1][1]))
REACH = reach

class Hash:
    """Spatial hash of discs, for quick 'is anything here' checks."""
    def __init__(self, cell=16):
        self.c, self.d = cell, {}

    def add(self, x, z, r):
        self.d.setdefault((int(x // self.c), int(z // self.c)), []).append((x, z, r))

    def hit(self, x, z, r):
        i, j = int(x // self.c), int(z // self.c)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for a, b, q in self.d.get((i + di, j + dj), ()):
                    if (x - a) ** 2 + (z - b) ** 2 < (r + q) ** 2: return True
        return False


# ---- cliff rock: the cliffs along the barriers are stood at the very end (their dice come last), so work out now where
# their rock can reach at ground level, and grow no beet inside it
def mesh_cols(blend, names, G_=72):
    """Each model's solid as columns on a 0.25 m grid in model space (G_ cells either side of its origin): the lowest
    and highest surface over each cell."""
    R_ = .25
    out = {}
    with bpy.data.libraries.load(os.path.join(ROOT, 'blender', blend)) as (src, dst):
        dst.meshes = [m for m in src.meshes if m in names]
    for me in dst.meshes:
        V = np.array([(-v.co.x, v.co.z, -v.co.y) for v in me.vertices])          # Blender to Unity space (U2B inverted)
        lo, hi = np.full((2 * G_, 2 * G_), 1e9), np.full((2 * G_, 2 * G_), -1e9)
        me.calc_loop_triangles()
        for t in me.loop_triangles:
            a, b, c = V[list(t.vertices)]
            dd = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(dd) < 1e-9: continue
            ii, jj = np.meshgrid(np.arange(math.floor(min(a[0], b[0], c[0]) / R_), math.ceil(max(a[0], b[0], c[0]) / R_) + 1),
                                 np.arange(math.floor(min(a[2], b[2], c[2]) / R_), math.ceil(max(a[2], b[2], c[2]) / R_) + 1))
            px, pz = ii * R_, jj * R_
            l1 = ((b[2] - c[2]) * (px - c[0]) + (c[0] - b[0]) * (pz - c[2])) / dd
            l2 = ((c[2] - a[2]) * (px - c[0]) + (a[0] - c[0]) * (pz - c[2])) / dd
            l3 = 1 - l1 - l2
            k = np.minimum(np.minimum(l1, l2), l3) > -.02
            y, gi, gj = (l1 * a[1] + l2 * b[1] + l3 * c[1])[k], ii[k] + G_, jj[k] + G_
            k = (gi >= 0) & (gi < 2 * G_) & (gj >= 0) & (gj < 2 * G_)
            np.minimum.at(lo, (gj[k], gi[k]), y[k])
            np.maximum.at(hi, (gj[k], gi[k]), y[k])
        out[me.name] = (lo, hi)
        bpy.data.meshes.remove(me)
    return out


CLIFFC = mesh_cols('nature.blend', ('Cliff0', 'Cliff1', 'Cliff2', 'Cliff3'))
assert len(CLIFFC) == 4, 'run blender/nature.py first: world.py reads the Cliff models from nature.blend'


def beetaloo_body():
    """The nav cells a walker bumps into round the Beetaloo: not just the collar (r 10.5) but its buttresses, door porch
    and the cables to the junction boxes, which leave the collar at head height (it sits on a rise, the cables don't
    follow it down). Walkers stuck on them; robots and beets keep off them too."""
    lo, hi = mesh_cols('landmarks.blend', ('Beetaloo',), 84)['Beetaloo']
    G_, (bx, bz), a = lo.shape[0] // 2, BEETALOO, -90 * D2R                   # as placed: yaw -90 on the ground
    sub = (slice(int(bz - 22 - Z0), int(bz + 23 - Z0)), slice(int(bx - 22 - X0), int(bx + 23 - X0)))
    dx, dz = X[sub] - bx, Z[sub] - bz
    lx, lz, ym = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a), h[sub] - hat(bx, bz)
    hit = np.zeros(dx.shape, bool)
    for di in range(-3, 4):                    # the whole metre cell and the player's radius
        for dj in range(-3, 4):
            ci = np.clip(np.round(lx * 4).astype(int) + G_ + di, 0, 2 * G_ - 1)
            cj = np.clip(np.round(lz * 4).astype(int) + G_ + dj, 0, 2 * G_ - 1)
            hit |= (lo[cj, ci] <= ym + 1.8) & (hi[cj, ci] >= ym + .45)      # above the player's step, below their head
    out = np.zeros(X.shape, bool)
    out[sub] = hit
    return out


BODY = beetaloo_body()


def model_body(blend, name, x, z, yaw, y, R=12):
    """The same for any model stood at x, y, z turned yaw: the nav cells a walker bumps into round it."""
    lo, hi = mesh_cols(blend, (name,))[name]
    G_, a = lo.shape[0] // 2, yaw * D2R
    sub = (slice(int(z - R - Z0), int(z + R + 1 - Z0)), slice(int(x - R - X0), int(x + R + 1 - X0)))
    dx, dz = X[sub] - x, Z[sub] - z
    lx, lz, ym = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a), h[sub] - y
    hit = np.zeros(dx.shape, bool)
    for di in range(-3, 4):
        for dj in range(-3, 4):
            ci = np.clip(np.round(lx * 4).astype(int) + G_ + di, 0, 2 * G_ - 1)
            cj = np.clip(np.round(lz * 4).astype(int) + G_ + dj, 0, 2 * G_ - 1)
            hit |= (lo[cj, ci] <= ym + 1.8) & (hi[cj, ci] >= ym + .45)
    out = np.zeros(X.shape, bool)
    out[sub] = hit
    return out


def in_rock(px, pz, py, x, z, y, yaw, s, model):
    """Which points (on the ground at py) are inside the rock of a Cliff model stood at x, y, z, turned yaw, scaled s."""
    a = yaw * D2R
    dx, dz = px - x, pz - z
    lx, lz, ym = (dx * math.cos(a) - dz * math.sin(a)) / s, (dx * math.sin(a) + dz * math.cos(a)) / s, (py - y) / s
    lo, hi = CLIFFC[model]
    G_ = lo.shape[0] // 2
    out = np.zeros(len(px), bool)
    for di in (-1, 0, 1):                     # a cell of slack all round: the beet's leaves
        for dj in (-1, 0, 1):
            ci = np.clip(np.round(lx * 4).astype(int) + G_ + di, 0, 2 * G_ - 1)
            cj = np.clip(np.round(lz * 4).astype(int) + G_ + dj, 0, 2 * G_ - 1)
            out |= (lo[cj, ci] - .35 / s <= ym) & (ym <= hi[cj, ci])
    return out


def cliff_spots():
    """The barrier cliffs as the end of this script stands them, before their dice: (x, z, yaw, s, lo, slim). The dice
    turn each one up to 9 degrees, scale it .95..1.15 and pick one of four models."""
    out, done_ = [], Hash(8)
    for a, b, style in bar:
        if style in ('wall', 'brick'): continue
        L = math.dist(a, b)
        n = max(1, round(L / 5.6))
        for i in range(n):
            t = (i + .5) / n
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if coast(np.array(x), np.array(z)) > 9 or done_.hit(x, z, 1.8): continue
            done_.add(x, z, 1.8)
            nx_, nz_ = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
            lo, hi = min(hat(x + nx_ * k, z + nz_ * k) for k in (-6, -3, 3, 6)), max(hat(x + nx_ * k, z + nz_ * k) for k in (-6, -3, 3, 6))
            out.append((x, z, face_to(a[0], a[1], b[0], b[1]) + 90 + (180 if len(out) % 2 else 0), float(np.clip((hi - lo + 6) / 11, .62, 2.0)), lo,
                        min(math.dist((x, z), g) for g in SLIM_AT) < 7))
    return out


SPOTS = cliff_spots()


def rock_at(px, pz):
    """Points a barrier cliff would cover, whichever model it gets (the dice can still turn it a little or make it bigger:
    the end of the script shrinks any that would reach a beet)."""
    out = np.zeros(len(px), bool)
    near = np.nonzero(mask_at(BDC, px, pz) < 16)[0]
    if not len(near): return out
    qx, qz = px[near], pz[near]
    qy = mask_at(h, qx, qz)
    hit = np.zeros(len(near), bool)
    for x, z, yaw, s0, lo, slim in SPOTS:
        m = np.nonzero((np.abs(qx - x) < 14 * s0) & (np.abs(qz - z) < 14 * s0))[0]
        if not len(m): continue
        s = .55 if slim else s0 * 1.05
        for model in CLIFFC:
            hit[m] |= in_rock(qx[m], qz[m], qy[m], x, z, lo - 2.6 * min(s, 1), yaw, s, model)
    out[near] = hit
    return out


# ---- beets ----------------------------------------------------------------------------------------------------------------
def al_beds(x, z):
    u = (x - AL[0]) * lu[0] + (z - AL[1]) * lu[1]
    v = -(x - AL[0]) * lu[1] + (z - AL[1]) * lu[0]
    return ((np.abs(u + 1.5) < 2.5) | (np.abs(u - 4.5) < 2.5)) & (np.abs(np.abs(v) - np.where(np.abs(v) > 5, 7.5, 2.5)) < .9)


ZONES = [
    (0, [(*AL, 300, 'key')]),
    (1, [(*P(84, -14), 900, 'speed'), (*P(98, 20), 1200, 'harvest'), (*P(130, -4), 1600, 'key'), (*P(152, -32), 2000, 'income'), (*P(168, 26), 2400, 'power'), (*P(214, -8), 2600, 'propeller')]),
    (2, [(*P(82, 56), 2500, 'speed'), (*P(106, 84), 3000, 'harvest'), (*P(135, 48), 3200, 'key'), (*P(150, 80), 3500, 'income'), (*P(165, 58), 3800, 'power')]),
    (3, [(*P(86, 112), 3500, 'speed'), (*P(90, 160), 4000, 'propeller'), (*P(128, 132), 4200, 'key'), (*P(130, 174), 4500, 'income'), (*P(160, 121), 5000, 'harvest'), (*P(166, 164), 5200, 'power')]),
    (4, [(*P(222, 58), 4500, 'speed'), (*P(272, 68), 5000, 'power'), (*P(282, 96), 5500, 'key'), (*P(272, 124), 6000, 'income'), (*P(218, 110), 6500, 'harvest')]),
    (5, [(*P(86, 247), 4800, 'speed'), (*P(92, 294), 5200, 'propeller'), (*P(138, 232), 5600, 'key'), (*P(148, 272), 6000, 'income'), (*P(150, 307), 6400, 'harvest'), (*P(190, 240), 7000, 'power')]),
    (6, [(*P(222, 146), 6000, 'harvest'), (*P(224, 200), 6800, 'key'), (*P(268, 158), 7500, 'income'), (*P(314, 148), 8000, 'power'), (*P(312, 202), 8500, 'propeller')]),
    (7, [(*P(214, 300), 6500, 'speed'), (*P(212, 340), 7000, 'harvest'), (*P(266, 292), 7500, 'propeller'), (*P(248, 326), 8000, 'income'), (*P(300, 312), 8500, 'power'), (*P(280, 344), 9000, 'harvest')]),
    (8, [(*add(CAVE, P(32, 30)), 7000, 'harvest'), (*add(CAVE, P(32, 150)), 8000, 'income'), (*add(CAVE, P(32, 270)), 9000, 'power')]),
    (9, [(*add(VOLT, P(35, 90)), 9000, 'income'), (*add(VOLT, P(35, 210)), 10000, 'propeller'), (*add(VOLT, P(35, 330)), 12000, 'power')]),
    (10, [(*add(COVE, P(3, 68)), 777, 'bigincome')]),
    (11, [(*SUMMIT, 1111, 'bigincome')]),
]
SPS = {0: .43, 9: .47, 10: .37, 11: .37}
old_picks = {}
mesa_top = np.zeros(X.shape, bool)
for (mx, mz), mr, my in MESAS:
    mesa_top |= np.hypot(X - mx, Z - mz) < mr + 3
fields, beets_out, fidx = [], [], 0
soil = np.zeros((H * 2, W * 2), np.float32)
for zi, fl in ZONES:
    S = np.array([(f[0], f[1]) for f in fl], np.float32)
    cells = np.argwhere(ZM == zi)
    x0_, x1_ = cells[:, 1].min() + X0 - 1, cells[:, 1].max() + X0 + 1
    z0_, z1_ = cells[:, 0].min() + Z0 - 1, cells[:, 0].max() + Z0 + 1
    SP = SPS.get(zi, .52)
    gx_, gz_ = np.meshgrid(np.arange(x0_, x1_, SP), np.arange(z0_, z1_, SP * .92))
    gx_ = gx_ + (np.arange(gx_.shape[0])[:, None] % 2) * SP / 2
    x = (gx_ + nrg.uniform(-.1, .1, gx_.shape)).ravel().astype(np.float32)
    z = (gz_ + nrg.uniform(-.1, .1, gx_.shape)).ravel().astype(np.float32)
    ok = mask_at(ZM, x, z) == zi
    x, z = x[ok], z[ok]
    ok = ~mask_at(blocked, x, z) & ~mask_at(steep, x, z) & (mask_at(BD, x, z) > (2.6 if zi >= 10 else 3.6)) & ~mask_at(mesa_top, x, z) & mask_at(REACH, x, z)
    ok &= path_dist(x, z) > (1.4 if zi == 0 else 2.2)
    if zi == 0: ok &= al_beds(x, z)
    x, z = x[ok], z[ok]
    keep = np.ones(len(x), bool)
    for ex_, ez_, er in excl:
        if abs(ex_ - x.mean()) < 600: keep &= np.hypot(x - ex_, z - ez_) > er
    x, z = x[keep], z[keep]
    rock = rock_at(x, z) if zi != 10 else np.zeros(len(x), bool)       # the cove has no room to give: its ring steps back instead
    rock |= mask_at(BODY, x, z)
    nx, nz = x + fbm(x, z, 9, 21, 2) * 2.2, z + fbm(x, z, 9, 22, 2) * 2.2
    d = np.hypot(nx[:, None] - S[None, :, 0], nz[:, None] - S[None, :, 1])
    if zi == 6:      # each Peaks field keeps to its own shelf
        hc = mask_at(h, x, z)
        d = np.where(np.abs(hc[:, None] - np.array([hat(*q) for q in S])[None, :]) < 3.5, d, 999)
    own = d.argmin(1)
    dm = np.sort(d, 1)
    sep = (dm[:, 1] - dm[:, 0]) if len(fl) > 1 else np.full(len(x), 99)
    for k, f in enumerate(fl):
        sel = np.where((own == k) & (sep > 1.8) & (d[:, k] < 900))[0]
        jitter = fbm(x[sel], z[sel], 6, 30 + k, 2) * 1.5
        pick = sel[np.argsort(d[sel, k] + jitter)][:f[2]]
        wu, ws = wf_uv(x[sel], z[sel])
        inwf = (np.abs(wu) < 11.5) & (ws > -6) & (ws < 11)
        if inwf.any():          # remember the old shape: the finds were spread round it, and they stay put
            old_picks[fidx] = (x[pick], z[pick])
            sel, jitter = sel[~inwf], jitter[~inwf]
            pick = sel[np.argsort(d[sel, k] + jitter)][:f[2]]
        laid = None
        if rock[sel].any():     # none inside a cliff's rock; the old shape keeps the finds, chutes and pedestals where they were
            laid = pick
            old_picks.setdefault(fidx, (x[pick], z[pick]))
            sel, jitter = sel[~rock[sel]], jitter[~rock[sel]]
            pick = sel[np.argsort(d[sel, k] + jitter)][:f[2]]
            if np.array_equal(np.sort(laid), np.sort(pick)): laid = None
        n = len(pick)
        if n < f[2] * .95: print(f'WORLD WARN {ZK[zi]}{k + 1}: only room for {n}/{f[2]}')
        fx, fz = x[pick], z[pick]
        order = np.lexsort((np.floor(fx / 4), np.floor(fz / 4)))
        fx, fz = fx[order], fz[order]
        beets_out.append((np.full(n, fidx, np.uint8), fx, fz))
        u, v = np.clip(((fx - X0) * 2).astype(int), 1, W * 2 - 2), np.clip(((fz - Z0) * 2).astype(int), 1, H * 2 - 2)
        for du in (-1, 0, 1):
            for dv in (-1, 0, 1): soil[v + dv, u + du] = 1
        lx_, lz_ = (fx, fz) if laid is None else (x[laid], z[laid])
        if laid is not None:    # in the same order as the beets were, so the middle comes out to the same bits
            o_ = np.lexsort((np.floor(lx_ / 4), np.floor(lz_ / 4)))
            lx_, lz_ = lx_[o_], lz_[o_]
        fields.append(dict(id=fidx, zone=zi, num=k + 1, count=int(n), reward=f[3], x=float(lx_.mean()), z=float(lz_.mean())))
        fidx += 1
total = sum(len(b[1]) for b in beets_out)
print('WORLD beets', total, 'fields', len(fields))
for zi, fl in ZONES:
    got = [f['count'] for f in fields if f['zone'] == zi]
    print(f'WORLD FIELDS {ZK[zi]:<10} ' + ' '.join(f'{g}/{t[2]}' for g, t in zip(got, fl)) + f'  = {sum(got)}/{sum(t[2] for t in fl)}')

# ---- everything else goes where there are no beets ------------------------------------------------------------------------
beetm = np.zeros(X.shape, bool)
beeto = np.zeros(X.shape, bool)          # the same, with each field's shape before the art pass moved it (for the finds)
for k, (_, fx, fz) in enumerate(beets_out):
    beetm[np.clip(np.round(fz - Z0).astype(int), 0, H - 1), np.clip(np.round(fx - X0).astype(int), 0, W - 1)] = True
    ox, oz = old_picks.get(k, (fx, fz))
    beeto[np.clip(np.round(oz - Z0).astype(int), 0, H - 1), np.clip(np.round(ox - X0).astype(int), 0, W - 1)] = True
beetd = maxf(beeto, 2)
PD = path_dist(X, Z)
FREE = ~blocked & ~steep & ~beetd & (BD > 3) & ((h > .7) | cv) & ~mesa_top & REACH


taken = Hash()
for x, z, r in excl: taken.add(x, z, min(r, 15))
for it in items:
    if it['k'] in ('lantern', 'solid', 'npc', 'sell', 'keyped', 'chest', 'coins', 'target', 'stone', 'pylon', 'seedbed'): taken.add(it['x'], it['z'], 1.2)
(m0, r0, y0), (m4, r4, y4) = MESAS[0], MESAS[4]
taken.add((m0[0] + m4[0]) / 2, (m0[1] + m4[1]) / 2, 1.2)    # where the old mid-air rope bridge stood: the finds were spread round it
ZCELLS = {}


def zcells(zi):
    if zi not in ZCELLS:
        m = FREE & ((ZM == zi) if zi != -1 else ((ZM == HUBZ) & (Rr < HUB_R - 4)))
        j, i = np.nonzero(m)
        ZCELLS[zi] = (i + X0 + nrg.uniform(-.3, .3, len(i)), j + Z0 + nrg.uniform(-.3, .3, len(j)))
    return ZCELLS[zi]


# the cove and the summit are all field, so their finds go round the edge
RINGS = {10: [add(COVE, P(COVE_R - 1.7, a)) for a in (100, 128, 156, 184, 212, 20, 330, 300, 280)],
         11: [add(SUMMIT, P(9.4, a)) for a in (100, 140, 180, 220, 260, 300, 340, 20, 40)]}


def pick(zi, near=None, gap=8.0, r=1.0, tries=400):
    """A free spot in an area: the nearest one to `near`, or a random one well away from everything else."""
    if zi in RINGS: return RINGS[zi].pop(0) if RINGS[zi] else None
    cx, cz = zcells(zi)
    if not len(cx): return None
    if near is not None:
        order = np.argsort(np.hypot(cx - near[0], cz - near[1]))[:tries * 4]
        for k in order:
            if not taken.hit(cx[k], cz[k], r): taken.add(cx[k], cz[k], r); return float(cx[k]), float(cz[k])
        return None
    g = gap
    while g > .5:
        for _ in range(tries):
            k = nrg.integers(len(cx))
            if not taken.hit(cx[k], cz[k], g): taken.add(cx[k], cz[k], r); return float(cx[k]), float(cz[k])
        g *= .7
    return None


def drop(zi, model, kind, near=None, gap=8.0, r=1.0, yaw=None, **kw):
    q = pick(zi, near, gap, r)
    if q is None: print(f'WORLD WARN no room for {model} in {ZK[zi] if zi >= 0 else "town"}'); return None
    return place(model, *q, rng.uniform(0, 360) if yaw is None else yaw, kind=kind, **kw)


FIELDS_OF = {zi: [f for f in fields if f['zone'] == zi] for zi in range(12)}
ENTRY = {1: P(66, 0), 2: P(66, 65), 3: P(66, 135), 4: P(198, 95), 5: P(66, 270), 6: add(CAMP, P(10, 200)), 7: P(205, 320),
         8: add(RAILS, (0, -9)), 9: (316, 4), 10: COVE, 11: SUMMIT}
SELLS = {1: [0, 60, 120, 180], 2: [0, 250, 300, 350], 3: [0, 400, 450, 500, 550], 4: [0, 600, 650, 700], 5: [0, 800, 850, 900, 950],
         6: [0, 1000, 1100, 1200], 7: [0, 1300, 1400, 1500, 1600], 8: [0, 1200, 1400], 9: [0, 1800, 2000], 10: [0], 11: [0]}
BOTS = {1: [('Collector', 150), ('Plucker', 220), ('Hauler', 320)], 2: [('Plucker', 500), ('Collector', 500), ('Hauler', 600)],
        3: [('Plucker', 800), ('Collector', 800), ('Hauler', 900)], 4: [('Plucker', 1000), ('Collector', 1000), ('Drone', 1500)],
        5: [('Plucker', 1200), ('Hauler', 1300), ('Drone', 1700)], 6: [('Collector', 1500), ('Hauler', 1600), ('Drone', 2000), ('Drone', 2200)],
        7: [('Plucker', 1800), ('Hauler', 1900), ('Drone', 2200), ('Drone', 2400)], 8: [('Plucker', 1400), ('Collector', 1400), ('Hauler', 1500)],
        9: [('Plucker', 2500), ('Collector', 2500), ('Drone', 3000), ('Drone', 3000)]}
for zi, costs in SELLS.items():
    fl = sorted(FIELDS_OF[zi], key=lambda f: math.dist((f['x'], f['z']), ENTRY[zi]))
    for k, c in enumerate(costs):
        near = ENTRY[zi] if k == 0 else (fl[k - 1]['x'], fl[k - 1]['z'])
        drop(zi, 'SellChute', 'sell', near, r=3, cost=c, zone=zi, clear=2.6, block=1)
for zi, bots in BOTS.items():
    s0 = next((it['x'], it['z']) for it in items if it['k'] == 'sell' and it['p']['zone'] == zi and it['p']['cost'] == 0)
    for t, c in bots:
        drop(zi, 'Robot' + t, 'robot', add(s0, P(7, rng.uniform(0, 360))), r=2, type=t, cost=c, clear=1.7)
# key and propeller pedestals stand beside their fields
for f in fields:
    if f['reward'] in ('key', 'propeller') and f['zone'] > 0:
        drop(f['zone'], 'Pedestal', 'keyped', (f['x'], f['z']), r=2.2, field=f['id'], reward=f['reward'], gate=OPENS.get(f['zone'], 0), clear=2.2, block=.6)
FOUNT = [(1, 'income'), (1, 'luck'), (2, 'speed'), (3, 'harvest'), (4, 'power'), (5, 'luck'), (5, 'harvest'), (6, 'income'), (7, 'speed'), (8, 'harvest'), (9, 'power')]
for zi, b in FOUNT:
    drop(zi, 'Fountain', 'fountain', gap=30, r=2.4, buff=b, clear=2.4, block=.8)
place('Fountain', *P(152, 210), 0, kind='fountain', buff='luck', clear=2.4, block=.8)

# collectables and pickups, spread so every area has some, more in the later ones
ORDER = [-1, 0, 1, 2, 3, WOODS, 4, 5, 6, 7, 8, 9, 10, 11]
COUNTS = dict(
    chest=[0, 0, 5, 5, 5, 4, 5, 5, 6, 6, 4, 2, 1, 0], coins=[1, 0, 6, 6, 6, 5, 6, 6, 6, 6, 5, 3, 1, 1],
    juicebox=[1, 1, 4, 4, 4, 3, 4, 4, 4, 4, 3, 3, 0, 1], voltcell=[0, 1, 3, 4, 4, 3, 5, 4, 4, 4, 4, 3, 0, 1],
    snack=[2, 1, 3, 3, 2, 3, 2, 3, 2, 2, 0, 0, 1, 0], seed=[0, 0, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 0],
    target=[0, 0, 4, 4, 4, 3, 4, 4, 4, 4, 3, 2, 1, 1], buried=[0, 0, 1, 1, 1, 1, 1, 2, 1, 2, 1, 0, 1, 0])
TIER = {-1: 0, 0: 0, 1: 1, 2: 2, 3: 3, WOODS: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 6, 9: 8, 10: 7, 11: 8}
JUICE = ['giant', 'doublebag', 'zaphands', 'overclock', 'coinrain']
nj = nb = 0
for kind, cs in COUNTS.items():
    for zi, n in zip(ORDER, cs):
        for k in range(n):
            t = TIER[zi]
            if kind == 'chest': drop(zi, 'Chest', 'chest', gap=14, coins=round(20 * 1.75 ** t), clear=1.3)
            elif kind == 'coins': drop(zi, 'CoinPile', 'coins', gap=14, coins=round(10 * 1.7 ** t), clear=.8)
            elif kind == 'juicebox': drop(zi, 'JuiceBox', 'juicebox', gap=16, buff=JUICE[nj % 5], dy=1.0, clear=1); nj += 1
            elif kind == 'voltcell': drop(zi, 'VoltCell', 'voltcell', gap=14, dy=.6, clear=.8)
            elif kind == 'snack': drop(zi, 'Picnic', 'snack', gap=20, r=1.8, clear=1.8)
            elif kind == 'seed': drop(zi, 'GoldenSeed', 'seed', gap=18, id=nb, dy=.5, clear=.8); nb += 1
            elif kind == 'target':
                q = pick(zi, gap=14)
                if q: target(*q, *(q[0] + rng.uniform(-9, 9), q[1] + rng.uniform(-9, 9)), rng.choice((1.5, 2, 4, 6, 8)))
            elif kind == 'buried':
                mp = int(zi == WOODS or (zi in (5, 7) and k == 0))
                drop(zi, 'TreasureX', 'buried', gap=18, id=sum(1 for i in items if i['k'] == 'buried'), coins=round(60 * 1.7 ** t), map=mp, dy=.02, clear=1.2)
BOBBLES = json.load(open(os.path.join(ROOT, 'design', 'dialogue.json')))['bobbleheads']
BZ = [0, 9, -1, 1, 4, 3, 5, 6, 7, 9, 1, 2, 3, 4, 8, 7, 1, 6, 2, 6, WOODS, 7, 10, 5, WOODS, 8, 11, 4, 2, 3]
for i, (n, zi) in enumerate(zip(BOBBLES, BZ)):
    m_ = 'Bobble_' + ''.join(w[:1].upper() + w[1:] for w in n.split())
    drop(zi, m_, 'bobble', gap=20, id=i, clear=.8)
PZ = [-1, 0, -1, 3, 6, 5, 2, 1, 4, 7, 1, 6, 1, 8, 5, 7, 2, WOODS, -1, WOODS, 5, 3, 5, 9]
for i, zi in enumerate(PZ):
    drop(zi, 'Postcard', 'postcard', (264, 14) if i == 10 else None, gap=20, id=i, dy=.4, clear=.8)
TZ = [0, -1, WOODS, 1, 2, 3, 4, 5, 6, 7, 8, 9, 1, 11]

for i, zi in enumerate(TZ):
    drop(zi, 'Cassette', 'tape', (262, 2) if i == 12 else None, gap=20, id=i, dy=.4, clear=.8)

# ---- art direction --------------------------------------------------------------------------------------------------------------
# Everything above is the game: fields, gates, keys, finds, robots. Nothing below moves any of it. The art pass builds the
# waterfall's cliff and stream, the set piece of every area, dressed field edges and paths, then the scenery in clumps and
# groves; it keeps 3 m clear of every beet and clear of everything placed, and at the end world.py floods the finished
# world again to check every field and find can still be reached. It rolls its own dice so it can change freely.
ART0 = len(items)
blocked_pre = blocked.copy()
art = random.Random(2026)
beetn = maxf(beetm, 3)
beet2 = maxf(beetm, 2)
h0 = h.copy()
core = Hash(8)
for it in items: core.add(it['x'], it['z'], .9)
for x, z, r in solid: core.add(x, z, r)
DIRT = []           # (x, z, r, soil, mud): bare ground the splat paints under camps, yards and boardwalks
GLOWS = 0


def disc(M, x, z, r, v=True):
    j0, j1 = max(0, int(z - r - Z0) - 1), min(H, int(z + r - Z0) + 3)
    i0, i1 = max(0, int(x - r - X0) - 1), min(W, int(x + r - X0) + 3)
    if j1 <= j0 or i1 <= i0: return
    M[j0:j1, i0:i1] = np.where(np.hypot(X[j0:j1, i0:i1] - x, Z[j0:j1, i0:i1] - z) <= r, v, M[j0:j1, i0:i1])


guard = beetn.copy()                       # the terrain may not change here
for it in items:
    disc(guard, it['x'], it['z'], 3.0)


def tedit(newh, note):
    global h
    bad = (np.abs(newh - h) > .01) & guard
    if bad.any(): print(f'WORLD WARN art terrain {note}: {int(bad.sum())} cells by beets or finds left as they were')
    h = np.where(bad, h, newh).astype(np.float32)


# the waterfall sits in a cliff: the headland is filled out behind and beside it, with a slot through to the cove
wu, ws = wf_uv(X, Z)
au = np.abs(wu)
side = np.where(wu < 0, 1 - sm(9.4, 10.8, au), 1 - sm(12.5, 16, au))       # Beach field 6 is close on its left
wcl = (1 - sm(-3.5, -2.6, ws)) * side * sm(2.65, 3.2, au) * sm(-13, -10, ws) * sm(COVE_R + 1.5, COVE_R + 3.5, np.hypot(X - COVE[0], Z - COVE[1]))
tedit(np.maximum(h, h * (1 - wcl) + (13.7 + fbm(X, Z, 4, 61) * .5) * wcl), 'waterfall cliff')

# the stream: out of the waterfall's pool, along the foot of the headland and down the beach into the sea
WFY = next(i['y'] for i in items if i['k'] == 'waterfall')
STREAM_PTS = [(WF[0] + FT[0] * 3.6 + FN[0] * 5.4, WF[1] + FT[1] * 3.6 + FN[1] * 5.4), (WF[0] + FT[0] * 7.5 + FN[0] * 6.8, WF[1] + FT[1] * 7.5 + FN[1] * 6.8),
              (-60, -188), (-55, -195), (-51.5, -203), (-49.5, -211), (-48.5, -219), (-47.5, -226), (-46.5, -233), (-46, -240)]


def resample(pts, step):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


SS = resample(STREAM_PTS, .5)
lvl, sw_ = [], WFY + .2
for x, z in SS:                        # the water only ever runs downhill
    sw_ = max(.24, min(sw_, hat(x, z) - .3))
    lvl.append(sw_)
newh = h.copy()
for (x, z), w in zip(SS, lvl):
    j0, j1, i0, i1 = int(z - 3 - Z0), int(z + 4 - Z0), int(x - 3 - X0), int(x + 4 - X0)
    d = np.hypot(X[j0:j1, i0:i1] - x, Z[j0:j1, i0:i1] - z)
    newh[j0:j1, i0:i1] = np.minimum(newh[j0:j1, i0:i1], np.where(d < 2.6, w - .55 + .62 * (d / 1.6) ** 2, 99))
tedit(newh, 'stream')
SD = np.full(X.shape, 99, np.float32)
for a, b in zip(STREAM_PTS, STREAM_PTS[1:]): SD = np.minimum(SD, seg(X, Z, a, b)[0])
STREAM = (SS, lvl)
place('Stream', 0, 0, 0, y=0, kind='stream')          # its mesh is made with the terrain, below
# the edits change the ground: refresh slope, keep the new cliff and its top out of bounds
gz, gx = np.gradient(h)
slope = np.hypot(gx, gz)
steep = maxf(slope) > .95
edited = maxf(np.abs(h - h0) > .02, 1)
blocked |= edited & ((slope > 1.15) | (h - h0 > 1.5))
print('WORLD art terrain cells', int(edited.sum()))

# what the art pass may use: open ground clear of beets, finds, paths and walls
FREEA = ~blocked & ~steep & ~beetn & (BD > 2.2) & ((h > .45) | cv) & (PD > 1.6) & (SD > 2.6)
for it in items: disc(FREEA, it['x'], it['z'], 1.4, False)
ROOM = np.zeros(X.shape, np.uint8)
R_ = FREEA.copy()
for k in range(10):
    ROOM += R_
    R_ = R_ & np.roll(R_, 1, 0) & np.roll(R_, -1, 0) & np.roll(R_, 1, 1) & np.roll(R_, -1, 1)


def spot(near, r, zones=None, maxd=30.0, sandy=None):
    """The nearest open ground to `near` with r metres of room all round (None if there is none within maxd)."""
    x, z = near
    j0, j1, i0, i1 = max(0, int(z - maxd - Z0)), min(H, int(z + maxd - Z0)), max(0, int(x - maxd - X0)), min(W, int(x + maxd - X0))
    ok = ROOM[j0:j1, i0:i1] >= math.ceil(r)
    if zones is not None: ok &= np.isin(ZM[j0:j1, i0:i1], zones)
    jj, ii = np.nonzero(ok)
    if not len(jj): return None
    cx, cz = ii + i0 + X0, jj + j0 + Z0
    d = np.hypot(cx - x, cz - z)
    for k in np.argsort(d)[:60]:
        if sandy is not None and (sand_at(cx[k], cz[k]) > .4) != sandy: continue
        return float(cx[k]), float(cz[k])
    return None


def sand_at(x, z):
    c = float(coast(np.array(x), np.array(z)))
    zi = ZM[int(round(z - Z0)), int(round(x - X0))]
    return float(sm(-9, -5, c) if zi in (5, 10, 9) else 0) if not (zi == 5 and c > -24 and hat(x, z) < 3.6) else 1.0


def ok(x, z, r=.6, pd=1.6, water=False, near=None, zones=None):
    i, j = int(round(x - X0)), int(round(z - Z0))
    if not (2 <= i < W - 2 and 2 <= j < H - 2): return False
    if (beet2 if near else beetn)[j, i] or BD[j, i] < 1.2 + r or (blocked[j, i] and not water) or SD[j, i] < 2.2: return False
    if not water and h[j, i] < .4 and not cv[j, i]: return False
    if PD[j, i] < pd or (zones is not None and ZM[j, i] not in zones): return False
    return not core.hit(x, z, r)


FAR9 = {'Fence', 'Hedge', 'Lantern', 'Scarecrow', 'Irrigation', 'HayRoll', 'HayBale', 'Rowboat', 'Beehive', 'SignPost', 'Snowman', 'Windsock', 'Campfire', 'Cart', 'Cairn',
        'MineCart2', 'Minecart', 'Telescope', 'StoneWall'}      # props seen from 150 m, not 75


def put(model, x, z, yaw=None, kind='prop', s=1.0, r=.6, block=0.0, pd=1.6, water=False, near=None, zones=None, force=False, **kw):
    """Place one piece of scenery if the ground is free; returns the item or None."""
    if not force and not ok(x, z, r, pd, water, near, zones): return None
    if kind == 'prop' and model in FAR9: kw.setdefault('far', 1)
    it = place(model, x, z, art.uniform(0, 360) if yaw is None else yaw, s=s, kind=kind, **kw)
    core.add(x, z, r)
    taken.add(x, z, r)
    disc(FREEA, x, z, r + .4, False)
    disc(ROOM, x, z, r + 1.5, 0)
    if block: disc(blocked, x, z, block)
    return it


def kit(c, yaw, parts, **common):
    """A set piece: parts [(model, lx, lz, lyaw, {opts})] laid out round c, door (+Z) facing yaw."""
    out = []
    for p in parts:
        m_, lx, lz, ly = p[:4]
        o = dict(common, **(p[4] if len(p) > 4 else {}))
        x, z = local(c, yaw, lx, lz)
        out.append(put(m_, x, z, yaw + ly, **o))
    return out


def glow(x, z, y, col, power, rng_, ly=1.0):
    """A warm or cold light with nothing to see (campfires, the grotto, cave clusters); counted to keep them few."""
    global GLOWS
    GLOWS += 1
    place('Light', x, z, 0, y=y, kind='glow', col=col, light=power, range=rng_, ly=ly)


def fence_run(pts, model='Fence', L=3.0, kind='prop', pd=1.6, near=True, gate_at=None, zones=None, wall=False):
    """Fence (or wall, or hedge) panels of length L along a polyline, following the ground; skips where blocked."""
    n = 0
    pts = resample(pts, .25)
    i = 0
    while i < len(pts) - 1:
        a = pts[i]
        k = i + 1
        while k < len(pts) - 1 and math.dist(a, pts[k]) < L: k += 1
        b = pts[k]
        if math.dist(a, b) < L * .8: break
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        good = all(ok(x, z, .35, pd, near=near, zones=zones) for x, z in (a, b, (mx, mz)))
        if good and gate_at is not None and n == gate_at:
            put('FarmGate', mx, mz, face_to(*a, *b) - 90, kind='deco', r=.4, pd=pd, near=near, force=True)
        elif good:
            ha, hb = hat(*a), hat(*b)
            yaw = face_to(*a, *b) - 90
            if wall: put(model, mx, mz, yaw, kind=kind, y=min(ha, hb) - .08, r=.45, near=near, force=True)
            else: put(model, mx, mz, yaw, kind=kind, y=(ha + hb) / 2 - .05, roll=math.degrees(math.atan2(hb - ha, math.dist(a, b))), r=.45, near=near, force=True)
            for t in np.linspace(0, 1, 7): disc(blocked, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, .4)
        n += 1
        i = k
    return n


def outline(fid, off):
    """A field's edge, `off` metres out from its outermost beets, as a closed loop of 72 points round its middle."""
    fx, fz = beets_out[fid][1], beets_out[fid][2]
    cx, cz = float(fx.mean()), float(fz.mean())
    a = np.arctan2(fz - cz, fx - cx)
    rr = np.hypot(fx - cx, fz - cz)
    b = ((a + math.pi) / (2 * math.pi) * 72).astype(int) % 72
    R = np.zeros(72)
    np.maximum.at(R, b, rr)
    R = np.maximum(R, (np.roll(R, 1) + np.roll(R, -1)) * .5)
    R = np.maximum.reduce([R, np.roll(R, 1) * .97, np.roll(R, -1) * .97])
    t = (np.arange(72) + .5) / 72 * 2 * math.pi - math.pi
    return (cx, cz), [(cx + math.cos(q) * (R[k] + off), cz + math.sin(q) * (R[k] + off)) for k, q in enumerate(t)]


def seg_d(x, z, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz + 1e-9)))
    return math.hypot(x - a[0] - t * dx, z - a[1] - t * dz), t


# sight lines kept clear of trees, so the Beetaloo and the landmarks show from the places people stop
VIEWS = [(P(52, 0), BEETALOO, 5), (P(118, 26), BEETALOO, 4), (P(203, 95), BEETALOO, 5), (P(176, 72), BEETALOO, 4), (P(64, 14), BEETALOO, 4),
         (P(185, 262), P(262, 266), 6), (P(120, 268), WF, 6), (P(66, 135), P(150, 150), 5), (P(64, 284), P(219, 280), 4), (GATEPOS[7], MESAS[1][0], 6),
         (CAMP, P(255.5, 182), 5), (P(203, 101), P(242, 85), 4)]


def in_view(x, z):
    for a, b, w in VIEWS:
        d, t = seg_d(x, z, a, b)
        if d < w + t * 4 and math.dist((x, z), a) > 9 and math.dist((x, z), b) > 14: return True
    return False


# ---- set pieces, one per area ------------------------------------------------------------------------------------------------
# the waterfall: its headland is ringed in rock, the slot behind it roofed over, the pool's stream lined with stones and reeds
def rock_hits(pts, x, z, y, yaw, s, model):
    """Whether a cliff stood like this would have any of these points (px, pz, py) inside its rock."""
    px, pz, py = pts
    m = (np.abs(px - x) < 14 * s) & (np.abs(pz - z) < 14 * s)
    return bool(m.any() and in_rock(px[m], pz[m], py[m], x, z, y, yaw, s, model).any())


ALLB = np.concatenate([b[1] for b in beets_out]), np.concatenate([b[2] for b in beets_out])
ALLB = ALLB + (mask_at(h, *ALLB),)
FINDS = [it for it in items[:ART0] if it['k'] not in ('far', 'deco', 'cliff', 'bridge')]   # the game's things, at their own height
FINDS = tuple(np.array([it[c] for it in FINDS]) for c in 'xzy')
su_, ss_ = np.meshgrid(np.arange(-2, 2.01, .5), np.arange(-14, -.99, .5))
SLOT = (WF[0] + FT[0] * su_ + FN[0] * ss_).ravel(), (WF[1] + FT[1] * su_ + FN[1] * ss_).ravel()
SLOT = SLOT + (mask_at(h, *SLOT),)
WAYS = []                                  # each gate's road through its barrier, and the way into the cove: no rock on them
for it in items[:ART0]:
    if it['k'] == 'gate': WAYS.append(((it['x'], it['z']), (math.sin(it['yaw'] * D2R), math.cos(it['yaw'] * D2R))))
WAYS.append((COVE_GAP, ((COVE_GAP[0] - COVE[0]) / COVE_R, (COVE_GAP[1] - COVE[1]) / COVE_R)))
wt_, wu_ = np.meshgrid(np.arange(-8, 8.01, .5), np.arange(-2.5, 2.51, .5))     # the Ridge road climbs ~2 m off its gate's line
WAYS = (np.concatenate([c[0] + f[0] * wt_.ravel() - f[1] * wu_.ravel() for c, f in WAYS]),
        np.concatenate([c[1] + f[1] * wt_.ravel() + f[0] * wu_.ravel() for c, f in WAYS]))
WAYS = WAYS + (mask_at(h, *WAYS),)
HEADR = []
cand = np.argwhere((np.hypot(X - HEAD[0], Z - HEAD[1]) < 33) & (np.hypot(X - COVE[0], Z - COVE[1]) > COVE_R + 4) & (h > 4) & (h < 10) & (slope > .9) & ~guard)
used = Hash(6)
for j, i in sorted(map(tuple, cand), key=lambda q: (q[0] * 7 + q[1] * 13) % 101):
    x, z = i + X0, j + Z0
    u_, s_ = wf_uv(x, z)
    if abs(u_) < 10.5 and s_ > -7: continue                        # the waterfall itself
    if used.hit(x, z, 2.9): continue
    used.add(x, z, 2.9)
    nx_, nz_ = -float(gx[j, i]), -float(gz[j, i])
    L = math.hypot(nx_, nz_) or 1
    nx_, nz_ = nx_ / L, nz_ / L
    lo = min(hat(x + nx_ * k, z + nz_ * k) for k in (2, 4, 6))
    hi = max(hat(x - nx_ * k, z - nz_ * k) for k in (2, 4, 6))
    s = float(np.clip((hi - lo + 3) / 11, .8, 1.5)) * art.uniform(.95, 1.1)
    m_, yw = f'Cliff{art.randrange(4)}', face_to(0, 0, nx_, nz_) + art.uniform(-12, 12)
    cx_, cz_ = x + nx_ * .8, z + nz_ * .8
    keep = not rock_hits(SLOT, cx_, cz_, lo - 1.6, yw, s, m_)           # the slot behind the falls is the way into the cove
    while keep and (rock_hits(ALLB, cx_, cz_, lo - 1.6, yw, s, m_) or rock_hits(FINDS, cx_, cz_, lo - 1.6, yw, s, m_)):   # nor over a beet or a find
        s *= .9
        keep = s > .6
    if keep: place(m_, cx_, cz_, yw, y=lo, s=s, dy=-1.6, kind='cliff')
    HEADR.append((x, z))
    if art.random() < .3:
        dy_, s_ = art.uniform(5, 8) * s, art.uniform(.9, 1.3)
        if keep: place('Ivy', x + nx_ * 2.2 * s, z + nz_ * 2.2 * s, face_to(0, 0, nx_, nz_), y=lo, dy=dy_, s=s_, kind='deco')
print('WORLD art headland cliffs', len(HEADR))
for k, sd in enumerate((-7.0, -12.5)):                          # rock lids over the slot to the cove, so the way in stays hidden
    x, z = WF[0] + FN[0] * sd, WF[1] + FN[1] * sd
    place('Slab', x, z, face_to(*WF, 0, 0) + 8 * k, y=13.2 + k * .3, s=2.7, kind='far')
for k, (x, z) in enumerate(SS[6::7]):                           # the stream's banks
    if k % 2: continue
    ang_ = art.uniform(0, 360)
    for sd in (-1, 1):
        i_ = min(len(SS) - 2, SS.index((x, z)) if (x, z) in SS else 0)
        tx, tz = SS[i_ + 1][0] - x, SS[i_ + 1][1] - z
        L = math.hypot(tx, tz) or 1
        bx, bz = x - tz / L * sd * art.uniform(2.6, 3.4), z + tx / L * sd * art.uniform(2.6, 3.4)
        q = art.random()
        if q < .35: put(art.choice(('Rock0', 'Rock2')), bx, bz, kind='deco', s=art.uniform(.4, .8), r=.5, pd=1.2, near=True, dy=-.15)
        elif q < .75: put(art.choice(('Reeds', 'Cattails', 'Reeds')), bx, bz, kind='deco', s=art.uniform(.8, 1.2), r=.4, pd=1.2, near=True, dy=-.1)
        elif q < .9: put('BushA', bx, bz, kind='deco', s=art.uniform(.7, 1.1), r=.6, pd=1.2, near=True)
DIRT.append((WF[0] + FN[0] * 6, WF[1] + FN[1] * 6, 4.5, .0, .6))

# Beetsburg: a busy market town. Produce by every stall, cafe tables by the bandstand, a yard behind the Shed, trees and
# hedges in the green ring inside the wall
for it in [i for i in items[:ART0] if i['m'].startswith('MarketStall')]:
    c, yw = (it['x'], it['z']), it['yaw']
    kit(c, yw, [('BeetCrate', -2.3, .4, 10), ('Sacks', 2.4, -.2, -20), ('Barrel', 2.1, -1.4, 0, dict(r=.45)), ('AppleCrate', -2.2, -1.2, -15)], r=.7, pd=1.0, near=True)
BAND = P(33, 170)
for k, a in enumerate((-30, -12, 12, 30)):
    x, z = add(BAND, P(9, 180 + 170 + a))
    put('CafeTable', x, z, art.uniform(0, 360), r=1.2, pd=1.2)
for c in (P(36, 52), P(38, 205), P(37, 15)):
    put('CafeTable', *c, art.uniform(0, 360), r=1.2, pd=1.2)
SHEDB = local(SHED, SYAW, 0, -13.5)                               # behind the Shed
kit(SHEDB, SYAW, [('HayBale', -3, 0, 5), ('HayBale', -3, 1.0, 85), ('HayBale', -2.9, .4, 15, dict(dy=.75)), ('Cart', 2.5, .5, 70, dict(r=1.4, kind='solid')),
                  ('Wheelbarrow', 0, 1.8, 160), ('Barrel', -4.6, 1.4, 0, dict(r=.45)), ('Barrel', -4.9, .5, 0, dict(r=.45)), ('Sacks', 4.8, -.6, 30)], r=.8, pd=1.0)
for c, yw in ((P(34, 238), face_to(*P(34, 238), 0, 0)),):            # luggage on the station platform end
    kit(c, yw, [('Crate', 7.6, -1.6, 12), ('Sacks', 8.2, -.2, 40), ('Barrel', -7.6, -1.4, 0)], r=.6, pd=.8)
for a in range(0, 360, 24):                                       # street trees and hedges between the ring road and the wall
    x, z = P(41.5 + art.uniform(-1.5, 1.5), a + art.uniform(-5, 5))
    if art.random() < .45: put(art.choice(('TreeB', 'TreePink', 'TreeB')), x, z, kind='tree', s=art.uniform(.75, .95), r=2.2, pd=2.0, block=.6)
    else: put('Hedge', x, z, face_to(x, z, 0, 0), kind='prop', r=1.4, pd=1.4, block=.5)
for c in (P(17, 300), P(17, 120)):
    put('SignPost', *c, face_to(*c, 0, 0) + 90, kind='prop', r=.6, pd=1.0)

# the Allotments: tools left out between the beds
for u, v, m_, yw in ((-11.5, 4, 'Wheelbarrow', 40), (6, -12, 'Sacks', 0), (-2, 14.5, 'BeetCrate', 70)):
    put(m_, *al(u, v), yw, r=.7, pd=.9, near=True)

# Sugarbeet Prairie: a farmstead round the old barn, and an avenue of trees down the road to the Storm Bridge
BARN = P(196, 30)
kit(BARN, 210, [('Silo', 9.5, -3, 0, dict(kind='solid', r=2.4)), ('HayWall', -9.5, 1.5, 90, dict(kind='solid', r=2.6)), ('Cart', -6.5, 9.5, 30, dict(kind='solid', r=1.5)),
                ('WaterTank', 10, 7, 15, dict(kind='solid', r=1.6)), ('Wheelbarrow', -3, 10.5, -20), ('Sacks', 6.5, 9.5, 0), ('BeetCrate', 4.5, 10.5, 15),
                ('HayRoll', -11, -5, 30, dict(kind='prop', r=1)), ('HayRoll', -12.2, -3.2, 80, dict(kind='prop', r=1)), ('Scarecrow', -14, 8, 200)], r=.8, block=.6)
DIRT.append((*BARN, 13, .35, 0))
road = [P(HUB_R + 8, 0), P(100, 3), P(180, 6), (262, 10)]
for a, b in zip(road, road[1:]):
    L = math.dist(a, b)
    for t in np.arange(8, L - 4, 15.0):
        x, z = a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L
        nx_, nz_ = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        for sd in (-1, 1):
            put(art.choice(('TreeB', 'TreeA')), x + nx_ * sd * 6.5, z + nz_ * sd * 6.5, kind='tree', s=art.uniform(.8, 1.0), r=2.0, pd=3.0, near=True, block=.6)
        if int(t / 15) % 3 == 1:
            sd = 1 if int(t / 45) % 2 else -1
            put('Lantern', x + nx_ * sd * 2.9, z + nz_ * sd * 2.9, face_to(0, 0, -nx_ * sd, -nz_ * sd), kind='prop', r=.4, pd=2.2, near=True)
put('SignPost', *P(103, 7), 90, kind='prop', r=.6, pd=1.2)
for k, (x, z) in enumerate(((258, 15), (258, 5))):                 # the bridgehead
    put('Lantern', x, z, -90, kind='lantern', r=.5, pd=0, near=True, bright=1 if k == 0 else 0)

# Wobbly Orchard: the cider press yard, an apiary and picnic spots under the trees
PRESS = P(120, 72)
kit(PRESS, 180, [('AppleCrate', -3.2, 1.0, 10), ('AppleCrate', -3.4, -.6, -8), ('Barrel', 3.0, 1.2, 0, dict(r=.45)), ('Barrel', 3.6, .3, 0, dict(r=.45)), ('Barrel', 3.2, -.6, 0, dict(r=.45)),
                 ('Ladder', -2.6, -2.6, 20, dict(kind='deco')), ('Sacks', 1.0, 3.4, 30), ('Wheelbarrow', -1.2, 3.6, -40), ('PicnicTable', 5.5, 4.0, 15, dict(r=1.3))], r=.7, pd=1.2, near=True)
DIRT.append((*PRESS, 6.5, .3, 0))
c = spot(P(150, 50), 6, [2])
if c:
    for k in range(5): put('Beehive', *local(c, 30, -4 + k * 2.0, 0), 30 + art.uniform(-8, 8), kind='prop', r=.6, near=True)
    put('Sacks', *local(c, 30, 0, -2.6), r=.6)
for near in (P(98, 66), P(160, 90), P(142, 46), P(178, 60)):
    c = spot(near, 4, [2])
    if c:
        yw = art.uniform(0, 360)
        kit(c, yw, [('PicnicTable', 0, 0, 0, dict(r=1.4)), ('AppleCrate', 1.8, -1.6, 30, dict(r=.6)), ('Parasol', -1.6, 1.0, 0, dict(kind='deco', r=.5))], near=True)

# Soggy Bottom Bog: a shack sunk in the big pond, boardwalks out over the water, a moored rowboat
(px, pz), pr = PONDS[0]
best = None
for a in range(0, 360, 15):
    b = add((px, pz), P(pr + 4, a))
    if ok(*b, 1.5, 1.2) and (best is None or ROOM[int(round(b[1] - Z0)), int(round(b[0] - X0))] > best[1]): best = (a, ROOM[int(round(b[1] - Z0)), int(round(b[0] - X0))])
if best:
    a = best[0]
    sx, sz = add((px, pz), P(pr * .45, a))
    place('SunkenShack', sx, sz, face_to(sx, sz, *add((px, pz), P(pr + 3, a))) + 25, y=-.55, pitch=7, roll=-10, kind='far')
    for k in range(2):
        x, z = add((px, pz), P(pr * .45 + 3.2 + k * 6.6, a))
        place('Boardwalk', x, z, 90 - a, y=.72 - k * .05, kind='solid')
    place('Rowboat', *add((px, pz), P(pr * .2, a + 40)), 90 - a + 70, y=.12, kind='far', roll=4)
    put('Lantern', *add((px, pz), P(pr + 3.5, a + 12)), face_to(0, 0, *P(1, a + 180)), kind='prop', r=.5, pd=1, near=True)
    DIRT.append((*add((px, pz), P(pr + 3, a)), 3.5, 0, .8))
for (px, pz), pr in PONDS[1:]:
    for k in range(int(pr * .5)):
        x, z = add((px, pz), P(pr * art.uniform(.95, 1.25), art.uniform(0, 360)))
        put('FencePost', x, z, art.uniform(0, 360), kind='deco', r=.3, pd=1, near=True, water=True, pitch=art.uniform(-12, 12), roll=art.uniform(-12, 12), dy=-.3)
c = spot(P(140, 120), 3, [3])
if c: kit(c, art.uniform(0, 360), [('Log', 0, 0, 0, dict(kind='solid', r=1.4)), ('Mushroom', .4, .8, 0, dict(kind='deco', r=.2)), ('Mushroom', -.8, -.6, 40, dict(kind='deco', r=.2, s=1.4))])

# Turbine Ridge: the maintenance hut under the turbines, a windsock, spare parts; drystone walls against the wind
c = spot(P(285, 80), 5, [4])
if c:
    yw = face_to(*c, *LAB)
    kit(c, yw, [('MaintHut', 0, 0, 0, dict(kind='solid', r=2.6)), ('Windsock', 3.6, 2.4, 0, dict(kind='prop', r=.4)), ('Crate', -2.6, 2.4, 20), ('Crate', -2.9, 3.1, 50, dict(dy=.0)),
                ('Sacks', 2.6, -2.2, 0), ('Barrel', -2.4, -1.6, 0, dict(r=.45)), ('Barrel', -2.9, -.9, 0, dict(r=.45))], r=.7)
    DIRT.append((*c, 5, .3, 0))
for near in (P(222, 100), P(262, 112)):
    c = spot(near, 2, [4])
    if c: put('Windsock', *c, 0, r=.5)

# Brine Beach: a row of beach huts above the tide line, parasols and deckchairs, rowboats on the sand, a driftwood fire
c = spot(P(203, 272), 4, [5], sandy=True) or spot(P(200, 272), 4, [5])
if c:
    yw = face_to(0, 0, *c)
    tx, tz = math.cos(yw * D2R), -math.sin(yw * D2R)
    for k in range(4): put('BeachHut', c[0] + tx * (k - 1.5) * 4.2, c[1] + tz * (k - 1.5) * 4.2, yw + art.uniform(-4, 4), kind='solid', r=1.8, pd=1.2)
for near in (P(208, 288), P(214, 258), P(196, 252), P(212, 276), P(200, 294)):
    c = spot(near, 2, [5])
    if c:
        yw = face_to(0, 0, *c) + art.uniform(-30, 30)
        kit(c, yw, [('Parasol', 0, 0, 0, dict(kind='deco', r=.6)), ('Deckchair', 1.4, -.4, 15, dict(r=.5)), ('Deckchair', -1.2, -.5, -12, dict(r=.5))], pd=1.2)
for near in (P(222, 268), P(214, 285)):
    c = spot(near, 2, [5])
    if c: put('Rowboat', *c, face_to(0, 0, *c) + art.uniform(-20, 20), kind='prop', r=1.4, pitch=-3, roll=6)
c = spot(P(205, 302), 3, [5])
if c:
    kit(c, 0, [('Campfire', 0, 0, 0, dict(r=1)), ('Driftwood', 1.6, 1.2, 60, dict(kind='deco', r=.6)), ('PickleBarrel', -1.5, 1.4, 0, dict(r=.5))])
    glow(*c, hat(*c), 'ff9a4a', 3.5, 9, .6)
    DIRT.append((*c, 2.5, .4, 0))
c = spot(add(DOCK, P(6, 262 + 180)), 2, [5])
if c: kit(c, 0, [('Crate', 0, 0, 10), ('Crate', .1, .1, 40, dict(dy=.5, r=.2, force=True)), ('Barrel', 1.0, .6, 0), ('Sacks', -1.0, .8, 20)], r=.6, pd=1.0)

# Smuggler's Cove: the grotto, a hoard at the back, lamps, a rowboat in the inlet
for a in (300, 320, 200, 340, 180, 280):
    x, z = add(COVE, P(COVE_R - 2.6, a))
    if put('TreasureHoard', x, z, face_to(x, z, *COVE), kind='solid', r=1.5, pd=0, near=True):
        glow(x, z, hat(x, z), 'ffcf6a', 4, 8, 1.2)
        break
for a in (250, 150, 40, 230):
    x, z = add(COVE, P(COVE_R - 1.4, a))
    put('Lantern', x, z, face_to(x, z, *COVE), kind='prop', r=.4, pd=0, near=True)
place('Rowboat', *add(COVE, P(17, 247)), face_to(*COVE, *add(COVE, P(30, 247))) + 10, y=.08, kind='far', roll=-4)
for a in (220, 270):
    put(art.choice(('Barrel', 'Crate')), *add(COVE, P(COVE_R - 1.5, a)), kind='prop', r=.4, pd=0, near=True)

# Frostbeet Peaks: base camp's clutter, cairns up the climb and the summit spiral, the frozen falls framed by pines
kit(CAMP, face_to(*CAMP, *P(196, 150)), [('Crate', 5.6, 3.5, 20), ('Crate', 6.2, 4.3, 60), ('Sacks', -5.8, 3.4, 0), ('Snowman', -7.5, 6, 160, dict(kind='prop', r=.6)),
                                       ('SignPost', 3, 8.5, 0)], r=.6, pd=1.0)
for k, t in enumerate(np.linspace(.15, .9, 4)):
    a, b = CLIMB
    x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    nx_, nz_ = -(b[1] - a[1]), (b[0] - a[0])
    L = math.hypot(nx_, nz_)
    put('Cairn', x + nx_ / L * 5.2 * (1 if k % 2 else -1), z + nz_ / L * 5.2 * (1 if k % 2 else -1), kind='prop', r=.5, pd=1.0, near=True, s=art.uniform(.8, 1.1))
FF = P(255.5, 182)
for k in range(6):
    put(art.choice(('PineSnow0', 'PineSnow1')), *add(FF, P(art.uniform(6, 10), 180 + face_to(*FF, 0, 0) * 0 + (k - 2.5) * 22 + math.degrees(math.atan2(-FF[1], -FF[0])))), kind='tree', s=art.uniform(.9, 1.25), r=2, pd=1.2, block=.6)
for k in range(4):
    put('IceCrystal', *add(FF, P(art.uniform(3, 6), math.degrees(math.atan2(-FF[1], -FF[0])) + art.uniform(-60, 60))), kind='prop', r=.6, pd=1.0, s=art.uniform(.7, 1.2))

# Summit Patch: a telescope, a cairn and a bench looking out to the Beetaloo
for k, q in enumerate(SPIRAL[-4:-1][::-1]):
    c = add(q, P(1.8, math.degrees(math.atan2(BEETALOO[1] - q[1], BEETALOO[0] - q[0]))))
    if put('Telescope', *c, face_to(*c, *BEETALOO), kind='prop', r=.5, pd=0, near=True): break
put('Cairn', *add(SUMMIT, P(10.2, 40)), kind='prop', r=.5, pd=0, near=True)

# Borscht Canyon: a mine in the foot of a mesa, its rails and carts, and rope bridges out to rock stacks
(mx, mz), mr, my = MESAS[3]
md = math.degrees(math.atan2(GATEPOS[7][1] - mz, GATEPOS[7][0] - mx)) + 25
for a in (md, md - 30, md + 30, md + 60):
    ex, ez = add((mx, mz), P(mr + 1.2, a))
    if ok(*add((mx, mz), P(mr + 6, a)), 2.5, 1.2):
        yw = face_to(mx, mz, ex, ez)
        place('MineEntrance', ex, ez, yw, y=hat(*add((mx, mz), P(mr + 3, a))) - .1, kind='solid')
        foot.append(((ex, ez), yw, 2.3, 2.0, None))
        for k in range(4):
            x, z = add((mx, mz), P(mr + 3.4 + k * 3.55, a))
            place('Rail', x, z, yw, kind='rail', dy=-.02)
        kit((ex, ez), yw, [('Minecart', 0, 7.5, 0, dict(kind='prop', r=1.0, dy=.1, force=True)), ('MineCart2', 3.4, 9, 30, dict(kind='prop', r=1.2)), ('Crate', -3.2, 4.4, 10), ('Crate', -3.6, 5.2, 50),
                            ('Barrel', 3.0, 4.0, 0), ('Lantern', -2.8, 2.2, 180, dict(r=.4)), ('Sacks', 3.4, 5.6, 0), ('WaterTank', -6, 9, 0, dict(kind='solid', r=1.6))], r=.6, pd=1.0, near=True)
        glow(*local((ex, ez), yw, 1.6, .7), hat(ex, ez) + 3.0, 'ffb050', 3, 9, 0)
        DIRT.append((*local((ex, ez), yw, 0, 6), 6, .35, 0))
        break
NBR, STACKS = 0, []
for mi in (0, 1):
    (mx, mz), mr, my = MESAS[mi]
    toward = math.degrees(math.atan2(GATEPOS[7][1] - mz, GATEPOS[7][0] - mx))
    for a in (toward + 110, toward - 110, toward + 150, toward - 150, toward + 180):
        sc = (my - 2.4) / 12.6                                     # a stack as tall as the mesa, from the canyon floor
        hc = add((mx, mz), P(mr + 9.6 + 5.0 * sc / 1.4, a))
        sc = (my - hat(*hc) + .5) / 12.6
        bc = add((mx, mz), P(mr - .4 + 5.2, a))
        if ZM[int(round(hc[1] - Z0)), int(round(hc[0] - X0))] != 7 or not all(ok(*q, 1.0, 1.0) for q in (hc, add(hc, P(4, a)), add(hc, P(4, a + 90)), add(hc, P(4, a - 90)), bc)): continue
        STACKS.append(place('MesaRed', *hc, art.uniform(0, 360), y=hat(*hc) - .6, s=round(sc, 3), kind='solid'))
        disc(blocked, *hc, 5.5 * sc / 1.4)                         # (and its whole foot at the end, see STACKS)
        place('RopeBridge', *bc, face_to(*bc, *hc) - 90, y=my + .1, kind='solid')
        NBR += 1
        break
print('WORLD art rope bridges', NBR)

# Whispering Woods: a woodcutter's clearing with a fire, and a fairy ring of mushrooms
c = spot(P(125, 200), 5, [WOODS])
if c:
    kit(c, art.uniform(0, 360), [('Campfire', 0, 0, 0, dict(r=1.1)), ('Log', 2.6, 1.4, 70, dict(kind='solid', r=1.4)), ('Log', 2.9, 1.5, 75, dict(kind='deco', r=.1, dy=.5, force=True)),
                                 ('Stump', -2.2, 2, 0, dict(kind='solid', r=.8)), ('Stump', -2.8, -1.6, 0, dict(kind='solid', r=.8)), ('Sacks', .4, -2.8, 0), ('Wheelbarrow', -4, 3.8, 40)], r=.6)
    glow(*c, hat(*c), 'ff9a4a', 3.5, 9, .6)
    DIRT.append((*c, 4, .45, 0))
c = spot(P(150, 195), 3, [WOODS])
if c:
    for k in range(11): put('Mushroom', *add(c, P(2.3, k * 360 / 11)), kind='deco', r=.15, s=art.uniform(.9, 1.5))

# Volt Island: puddles, cables and wreckage round the Beetaloo
for k in range(14):
    c = spot(add(BEETALOO, P(art.uniform(14, 40), art.uniform(0, 360))), 1.5, [9], maxd=10)
    if c: put('Puddle', *c, kind='deco', s=art.uniform(.9, 1.8), r=1.2, pd=1.0)
for it in [i for i in items[:ART0] if i['m'] == 'TeslaCoil']:
    c = (it['x'], it['z'])
    m_ = add(c, P(4.5, math.degrees(math.atan2(BEETALOO[1] - c[1], BEETALOO[0] - c[0]))))
    put('Cable', *m_, face_to(*c, *BEETALOO), kind='deco', r=.6, pd=1.0, near=True)
for near in (add(VOLT, P(40, 150)), add(VOLT, P(42, 260))):
    c = spot(near, 2.5, [9])
    if c: kit(c, art.uniform(0, 360), [('Crate', 0, 0, 0), ('Barrel', 1.1, .3, 0, dict(roll=90, dy=.35)), ('Crate', -.8, 1.0, 30)], r=.6)

# ---- field edges: every field gets a farmer's corner by the way in, and a fence, wall or hedge along part of its rim -------------
EDGE = {  # zone: (rim model, length, kind, wall?), the corner kit, extras
    1: ('Fence', 3.0, 'prop', False, [('Wheelbarrow', 0, 0, 30), ('BeetCrate', 1.6, -.4, 10), ('BeetCrate', 1.7, .5, -5), ('Sacks', -1.6, .3, 0)], ['Scarecrow', 'HayRoll', 'Irrigation']),
    2: ('Hedge', 3.0, 'prop', True, [('AppleCrate', 0, 0, 20), ('Ladder', 1.6, .2, 70, dict(kind='deco')), ('Barrel', -1.3, .4, 0)], ['Beehive', 'Scarecrow']),
    3: (None, 0, '', False, [('Sacks', 0, 0, 0), ('BeetCrate', 1.5, .3, 20)], ['Reeds', 'Log']),
    4: ('StoneWall', 2.6, 'deco', True, [('BeetCrate', 0, 0, 10), ('Sacks', 1.5, .2, 0), ('Crate', -1.4, .4, 30)], ['Windsock', 'Irrigation']),
    5: ('Fence', 3.0, 'prop', False, [('PickleBarrel', 0, 0, 0), ('BeetCrate', 1.4, .3, 20), ('Sacks', -1.4, .2, 0)], ['Driftwood', 'Scarecrow']),
    6: ('Fence', 3.0, 'prop', False, [('Crate', 0, 0, 10), ('Sacks', 1.4, .2, 0), ('BeetCrate', -1.4, .3, -15)], ['Snowman', 'Cairn']),
    7: ('Fence', 3.0, 'prop', False, [('Barrel', 0, 0, 0), ('BeetCrate', 1.4, .3, 15), ('Wheelbarrow', -1.6, .3, 40)], ['Scarecrow', 'Irrigation', 'WaterTank']),
    8: (None, 0, '', False, [('Minecart', 0, 0, 0, dict(dy=.1)), ('BeetCrate', 1.6, .3, 20)], ['GlowShroom', 'Crystal0']),
    9: ('Fence', 3.0, 'prop', False, [('Crate', 0, 0, 0), ('Barrel', 1.3, .2, 0)], ['Puddle']),
}
NF = dict(fence=0, corner=0, extra=0)
for f in fields:
    zi = f['zone']
    if zi not in EDGE: continue
    rim, L, rk, wall, corner, extras = EDGE[zi]
    s0 = min((it for it in items[:ART0] if it['k'] == 'sell' and it['p'].get('zone') == zi), key=lambda it: math.dist((it['x'], it['z']), (f['x'], f['z'])), default=None)
    door = (s0['x'], s0['z']) if s0 else ENTRY.get(zi, (0, 0))
    (cx, cz), ring4 = outline(f['id'], 4.2)
    _, ring3 = outline(f['id'], 3.3)
    kd = min(range(72), key=lambda k: math.dist(ring4[k], door))
    # the farmer's corner, on the side the robots and the player come in from
    for dk in (0, 3, -3, 6, -6):
        c = ring4[(kd + dk) % 72]
        yw = face_to(*c, cx, cz)
        got = [g for g in kit(c, yw, corner, r=.6, pd=1.4, near=True) if g]
        if got:
            NF['corner'] += 1
            DIRT.append((*c, 2.6, .3, .5 if zi == 3 else 0))
            break
    # a rim of fence, wall or hedge on the far side, with a gate in it
    if rim:
        span = art.randint(10, 18) if zi != 4 else art.randint(14, 22)
        k0 = (kd + 36 - span // 2 + art.randint(-6, 6)) % 72
        pts = [ring3[(k0 + k) % 72] for k in range(span + 1)]
        NF['fence'] += fence_run(pts, rim, L, rk, wall=wall, gate_at=(span // 3 if rim == 'Fence' else None), zones=[zi])
    # and a few things round the rest of it
    for k in range(art.randint(2, 3)):
        m_ = art.choice(extras)
        q = (kd + art.randint(12, 60)) % 72
        c = ring4[q] if m_ not in ('Irrigation', 'WaterTank') else outline(f['id'], 5.5 if m_ == 'Irrigation' else 7)[1][q]
        a_, b_ = ring4[(q - 1) % 72], ring4[(q + 1) % 72]
        yw = face_to(*a_, *b_) - 90 if m_ == 'Irrigation' else face_to(*c, cx, cz)
        kind = dict(Scarecrow='prop', Irrigation='prop', WaterTank='solid', Reeds='deco', Log='solid', Windsock='prop', Driftwood='deco', Snowman='prop', Cairn='prop',
                    Beehive='prop', HayRoll='prop', GlowShroom='glow', Crystal0='glow', Puddle='deco').get(m_, 'prop')
        rr = dict(Irrigation=3.4, WaterTank=1.7, HayRoll=1.0, Log=1.4).get(m_, .7)
        if put(m_, *c, yw, kind=kind, r=rr, pd=1.4, near=True, block=.5 if kind in ('prop', 'solid') and m_ != 'Irrigation' else 0): NF['extra'] += 1
print('WORLD art field edges', ' '.join(f'{k}={v}' for k, v in NF.items()))

# ---- paths: stones along the edges near the gates and junctions, and signposts where they fork ---------------------------------
nk = 0
for a, b in PATHS:
    L = math.dist(a, b)
    if L < 6 or max(math.hypot(*a), math.hypot(*b)) < HUB_R + 2: continue
    nx_, nz_ = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
    yw = face_to(*a, *b) - 90
    for t in np.arange(2.5, L - 2, 3.4):
        near_end = min(t, L - t) < 11 or art.random() < .06
        if not near_end: continue
        x, z = a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L
        for sd in (-1, 1):
            if art.random() < .55 and put('KerbStones', x + nx_ * sd * 2.35, z + nz_ * sd * 2.35, yw + art.uniform(-6, 6), kind='deco', r=.5, pd=1.9, near=True, y=hat(x + nx_ * sd * 2.35, z + nz_ * sd * 2.35) - .1): nk += 1
print('WORLD art kerb stones', nk)

# ---- splat (2 px/m): R soil, G path, B sand, A grass density ------------------------------------------------------------------
xx, zz = np.meshgrid(np.arange(W * 2) / 2 + X0, np.arange(H * 2) / 2 + Z0)


def blur(a, n=2):
    for _ in range(n):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a


def up2(M):
    return np.repeat(np.repeat(M, 2, 0), 2, 1)[:H * 2, :W * 2]


wob = fbm(xx, zz, 5, 40, 3) * .9
PD2 = up2(PD)
pathm = 1 - sm(1.1, 2.6, PD2 + wob)
# worn margins outside town: the edge frays into trodden grass, with the odd stone kicked out of line
town2 = np.hypot(xx, zz) < HUB_R + 2
fray = fbm(xx, zz, 2.2, 62, 2)
pathm = np.maximum(pathm, (1 - sm(.0, 1.1, np.abs(PD2 + wob * 1.6 - 2.9))) * sm(-.1, .35, fray) * .3 * ~town2)
pathm = np.maximum(pathm, (sm(.42, .5, fbm(xx, zz, .9, 63, 1)) * (1 - sm(2.6, 3.8, PD2)) * sm(2.0, 2.4, PD2)) * .62 * ~town2)
cst = coast(xx, zz)
zm2 = up2(ZM)
hh = up2(h)
sandy = np.isin(zm2, (5, 10)) | ((zm2 == 1) & (xx > 200)) | (zm2 == 9) | ((zm2 == HUBZ) & (hh < 1))
sand = np.maximum(sm(-9, -5, cst + wob * 2) * sandy, sm(-30, -20, cst + wob * 4) * (zm2 == 5) * (hh < 3.6))
sand = np.maximum(sand, (zm2 == 10) * 1.0)
soilb = np.clip(blur(soil, 3) * 1.3, 0, 1)
sl = up2(slope)
grass = np.clip(1 - soilb * 1.6 - pathm * 1.3 - sand * 1.4, 0, 1) * (sl < .9) * (hh > .8)
grass *= np.where(np.isin(zm2, (6, 7, 11)), .25, 1) * np.where(zm2 == 4, 1.2, 1).clip(0, 1)
for c, yaw, hw, hd, door in foot:
    a = yaw * D2R
    lx = (xx - c[0]) * math.cos(a) - (zz - c[1]) * math.sin(a)
    lz = (xx - c[0]) * math.sin(a) + (zz - c[1]) * math.cos(a)
    grass *= ~((np.abs(lx) < hw + .9) & (np.abs(lz) < hd + .9))
grass *= ~((abs(xx - LIFT[0]) < 3.1) & (abs(zz - LIFT[1]) < 3.1))
grass *= (np.hypot(xx, zz) > HUB_R - 1) | (pathm < .1)
cavepx = np.hypot(xx - CAVE[0], zz - CAVE[1]) < CAVE_FR + 26
grass = np.where(cavepx, np.clip(1 - soilb * 1.6, 0, 1) * .25 * (sl < .9), grass)
pathm = np.where(cavepx, .85, pathm)
pathm = np.maximum(pathm, (np.hypot(xx, zz) < HUB_R - 1) * .55 * (1 - sm(.3, .6, grass)))  # the town is cobbled, round its lawns
# bare, trodden ground under the camps and yards, and the stream's wet bed
for x, z, r, so, mu in DIRT:
    j0, j1, i0, i1 = max(0, int((z - r - 3 - Z0) * 2)), int((z + r + 3 - Z0) * 2), max(0, int((x - r - 3 - X0) * 2)), int((x + r + 3 - X0) * 2)
    q = 1 - sm(r * .55, r, np.hypot(xx[j0:j1, i0:i1] - x, zz[j0:j1, i0:i1] - z) + fray[j0:j1, i0:i1] * r * .35)
    soilb[j0:j1, i0:i1] = np.maximum(soilb[j0:j1, i0:i1], q * so)
    pathm[j0:j1, i0:i1] = np.maximum(pathm[j0:j1, i0:i1], q * .3 * (so > 0))
    grass[j0:j1, i0:i1] *= 1 - q * .85
SD2 = up2(SD)
grass *= sm(1.8, 3.0, SD2 + wob)
grass = np.clip(grass, 0, 1)

# Each field's ground, for the look only (soilb, the beets and everything placed stay as they are): a ragged headland of
# tilled earth round the beets instead of a neat disc, furrows at the field's own angle, and a tone of its own, so the
# farm reads as a patchwork from the air. splat3: RG furrow direction (cos 2a, sin 2a), B where beets grow, A field tone.
fid2 = np.full(soil.shape, -1, np.int32)
for k, (_, fx, fz) in enumerate(beets_out):
    fid2[np.clip(((fz - Z0) * 2).astype(int), 0, H * 2 - 1), np.clip(((fx - X0) * 2).astype(int), 0, W * 2 - 1)] = k
bd = np.where(fid2 >= 0, 0., 9.).astype(np.float32)
for it_ in range(1, 9):                                            # grow each field outwards 0.5 m a step, up to 4 m
    g_ = np.maximum.reduce([np.roll(np.roll(fid2, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    new_ = (fid2 < 0) & (g_ >= 0)
    fid2 = np.where(new_, g_, fid2)
    bd = np.where(new_, it_ * .5, bd)
lobe = np.clip(1.2 + fbm(xx, zz, 10, 71, 2) * 2.4 + fbm(xx, zz, 3, 72, 2) * .7, .3, 2.9)       # props keep 3 m clear of beets
head = (1 - sm(lobe - .6, lobe + .3, bd)) * (fid2 >= 0) * (sl < .9) * (1 - sm(.15, .5, pathm)) * ~cavepx * (hh > .3)
soilv = np.maximum(soilb, head)
grass *= 1 - np.clip((soilv - soilb) * 1.6, 0, 1)
fang = np.zeros(max(1, len(beets_out)), np.float32)
for k, (_, fx, fz) in enumerate(beets_out):                   # rows run along a long field, any old way across a round one
    cx_, cz_ = fx - fx.mean(), fz - fz.mean()
    ev, evec = np.linalg.eigh(np.cov(np.stack([cx_, cz_])) + np.eye(2) * 1e-3)
    fang[k] = math.atan2(evec[1, 1], evec[0, 1]) if ev[1] > ev[0] * 1.3 else (k * 2.39996) % math.pi
ftone = ((np.arange(len(fang)) * .618034 + .21) % 1).astype(np.float32)
fk = np.maximum(fid2, 0)
splat3 = np.stack([np.where(fid2 >= 0, .5 + .5 * np.cos(2 * fang[fk]), .5), np.where(fid2 >= 0, .5 + .5 * np.sin(2 * fang[fk]), .5),
                   np.clip(blur(soil, 1), 0, 1), np.where(fid2 >= 0, ftone[fk], .5)], -1)


def save_img(name, rgba, path):
    im = bpy.data.images.new(name, rgba.shape[1], rgba.shape[0], alpha=True, float_buffer=False)
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.ascontiguousarray(rgba, np.float32).ravel())
    im.filepath_raw, im.file_format = path, 'PNG'
    im.save()


RES = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'World')
os.makedirs(RES, exist_ok=True)
for c, yaw, hw, hd, door in foot[:1]:                              # bare earth under the Shed floor
    a = yaw * D2R
    lx = (xx - c[0]) * math.cos(a) - (zz - c[1]) * math.sin(a)
    lz = (xx - c[0]) * math.sin(a) + (zz - c[1]) * math.cos(a)
    soilb = np.where((np.abs(lx) < hw + .3) & (np.abs(lz) < hd + .3), 1, soilb)
save_img('splat', np.stack([np.maximum(soilb, soilv), pathm, sand, grass], -1), os.path.join(RES, 'splat.png'))
save_img('splat3', splat3, os.path.join(RES, 'splat3.png'))
# splat2 (2 px/m): R snow, G red canyon rock, B bog mud, A wet ground
bare = np.clip(1 - soilb * 1.5, 0, 1)
snow = np.isin(zm2, (6, 11)) * sm(11, 19, hh) * bare * (1 - pathm * .5)
A2, R2 = ang(xx, zz), np.hypot(xx, zz)
red = ((A2 > 284) & (A2 < 351) & (R2 > 186) & (hh > -3)) * bare * (1 - pathm * .4)
pondd = np.full(xx.shape, 99., np.float32)
for (px, pz), pr in PONDS: pondd = np.minimum(pondd, np.hypot(xx - px, zz - pz) / pr)
mud = np.maximum((zm2 == 3) * .5, 1 - sm(.9, 1.5, pondd + wob * .2)) * bare * (hh > -1) * (1 - pathm * .6)
wet = np.maximum.reduce([(zm2 == 3) * .3 + (1 - sm(.95, 1.35, pondd)) * .6, (1 - sm(-10, -3, cst + wob * 2)) * (zm2 == 5) * .7 * (hh > .2), (zm2 == 9) * .35 * bare,
                         (1 - sm(1.6, 3.6, SD2 + wob))])
mud = np.maximum(mud, (1 - sm(1.2, 2.8, SD2 + wob)) * .8)
for x, z, r, so, mu in DIRT:
    if mu: mud = np.maximum(mud, (1 - sm(r * .5, r, np.hypot(xx - x, zz - z) + fray * r * .3)) * mu)
save_img('splat2', np.stack([snow, red, mud, np.clip(wet, 0, 1)], -1), os.path.join(RES, 'splat2.png'))

# ---- parchment map ------------------------------------------------------------------------------------------------------------------
MR = dict(x0=-380, z0=-330, x1=440, z1=370)
sj, si = slice((MR['z0'] - Z0) * 2, (MR['z1'] - Z0) * 2), slice((MR['x0'] - X0) * 2, (MR['x1'] - X0) * 2)
land = 1 - sm(-2, 1, cst[sj, si])
paper, ink = np.array([.96, .90, .76]), np.array([.80, .69, .47])
img = paper[None, None] * (1 - land[..., None]) + ink[None, None] * land[..., None]
gy2, gx2 = np.gradient(hh[sj, si])
img = img + np.clip((gx2 - gy2) * .07, -.16, .16)[..., None] * land[..., None]
img = img * (1 - .30 * (soilb * ~cavepx)[sj, si][..., None] * np.array([1.0, .75, 1.1]))       # the Underroot is underground
img = img + pathm[sj, si][..., None] * land[..., None] * .08
img = img * (1 - .34 * ((1 - sm(1.2, 3.2, up2(BD)[sj, si])) * land)[..., None])
img = img * (1 - .35 * np.exp(-(cst[sj, si] / 1.6) ** 2)[..., None])
img = np.where((sand[sj, si] > .5)[..., None] & (land[..., None] > .5), img * np.array([1.04, 1.0, .9]), img)
for c, yaw, hw, hd, door in foot:
    a = yaw * D2R
    lx = (xx[sj, si] - c[0]) * math.cos(a) - (zz[sj, si] - c[1]) * math.sin(a)
    lz = (xx[sj, si] - c[0]) * math.sin(a) + (zz[sj, si] - c[1]) * math.cos(a)
    img[(np.abs(lx) < hw) & (np.abs(lz) < hd)] = (.72, .25, .2)
img = img.reshape(img.shape[0] // 2, 2, img.shape[1] // 2, 2, 3).mean((1, 3))      # 1 px per metre is plenty
save_img('map', np.concatenate([np.clip(img, 0, 1), np.ones(img.shape[:2] + (1,))], -1), os.path.join(RES, 'map.png'))

# ---- nature: in clumps and groves, with sight lines kept open -----------------------------------------------------------------------
FREEN = FREE & (PD > 2.4) & ~edited & (SD > 3.2)
NCELLS = {}


def ncells(zones):
    key = tuple(zones)
    if key not in NCELLS:
        j, i = np.nonzero(FREEN & np.isin(ZM, zones))
        NCELLS[key] = (i + X0, j + Z0)
    return NCELLS[key]


def scatter(models, n, zones, scale, kind='deco', gap=3.0, r=1.0, block=0, cond=None, y=None, per=(2, 5), spread=None, loose=.25, under=None):
    """Scenery in clumps: groves of trees, patches of flowers, families of rocks, a few strays between. Trees keep out of
    the sight lines; `under` plants bushes and flowers round the foot of a grove."""
    cx, cz = ncells(zones)
    spread = spread or max(1.2, gap * 1.4)
    zs_ = set(zones)
    k = t = 0
    while k < n and t < n * 40 and len(cx):
        t += 1
        q = nrg.integers(len(cx))
        ax, az = float(cx[q] + nrg.uniform(-.45, .45)), float(cz[q] + nrg.uniform(-.45, .45))
        m, tries = (1 if art.random() < loose else art.randint(*per)), 0
        while m > 0 and k < n and tries < m * 6:
            x, z = (ax, az) if tries == 0 else (ax + art.gauss(0, spread), az + art.gauss(0, spread))
            tries += 1
            i, j = int(round(x - X0)), int(round(z - Z0))
            if not (0 <= i < W and 0 <= j < H) or not FREEN[j, i] or ZM[j, i] not in zs_: continue
            g = gap * (.8 if tries > 1 else 1)
            if taken.hit(x, z, max(g, r)) or (cond and not cond(x, z)) or (kind == 'tree' and in_view(x, z)): continue
            taken.add(x, z, g if g < 4 else r)
            k += 1
            m -= 1
            m_, yw_ = art.choice(models), art.uniform(0, 360)                  # the dice in the order they always went
            s_ = art.uniform(*scale)
            place(m_, x, z, yw_, y=y, s=s_, kind=kind, dy=-.05 if y is None else 0)
            if block: blocked[j, i] = True
            if block > 1: disc(blocked, x, z, block * s_)                      # wider than its cell (a cactus's arms)
            if under and art.random() < .7:
                ux, uz = x + art.gauss(0, 2.2), z + art.gauss(0, 2.2)
                ui, uj = int(round(ux - X0)), int(round(uz - Z0))
                if 0 <= ui < W and 0 <= uj < H and FREEN[uj, ui] and not taken.hit(ux, uz, .8):
                    taken.add(ux, uz, .8)
                    place(art.choice(under), ux, uz, art.uniform(0, 360), s=art.uniform(.7, 1.3), kind='deco', dy=-.05)
    print('WORLD scatter', models[0], k, '/', n)


def sandat(x, z): return sand[int((z - Z0) * 2), int((x - X0) * 2)]
def hn(x, z): return hat(x, z)


# Whispering Woods: thick, old forest, mossy logs and mushrooms under it
scatter(['Log', 'Stump'], 30, [WOODS], (.8, 1.2), 'solid', 1.6, block=1, per=(1, 3))
scatter(['Rock0', 'Rock1', 'Rock2'], 24, [WOODS], (.6, 1.2), 'solid', 1.2, block=1, per=(2, 4), spread=1.6)
scatter(['TreePink'], 12, [WOODS], (1, 1.3), 'tree', 2.6, block=1, per=(2, 4))
scatter(['TreeA', 'TreeC', 'TreeA', 'TreeB', 'TreeC'], 225, [WOODS], (.9, 1.45), 'tree', 2.3, block=1, per=(4, 9), spread=4, loose=.1, under=['BushA', 'BushB', 'Mushroom'])
scatter(['BushA', 'BushB'], 220, [WOODS], (.8, 1.6), gap=.9, per=(3, 7), spread=1.6)
scatter(['Mushroom'], 70, [WOODS, 3], (.8, 1.8), gap=.5, per=(3, 6), spread=.8)
# Prairie: groves of round trees on the rises, hay in groups, sunflower patches
scatter(['TreeB'], 45, [1], (.9, 1.4), 'tree', 5, block=1, cond=lambda x, z: sandat(x, z) < .3, per=(3, 6), spread=5, loose=.2, under=['BushA', 'BushB', 'BushB'])
scatter(['HayRoll'], 26, [1], (.85, 1.1), 'solid', 2.6, block=1, per=(2, 4), spread=2.2)
scatter(['Sunflower'], 90, [1], (.8, 1.2), 'deco', 1.1, per=(6, 12), spread=2.2, loose=.05)
scatter(['BushA', 'BushB'], 90, [1, 2], (.8, 1.5), gap=1.5, per=(2, 5), spread=2)
scatter(['Rock0', 'Rock2'], 16, [1], (.6, 1.1), 'solid', 2, block=1, per=(2, 4), spread=1.5)
# Orchard: rows of crooked apple and pear trees, hives and ladders
orch = 0
for a in np.arange(0, 1400, 7.0):
    for b in np.arange(-700, 700, 7.0):
        th = 22 * D2R
        x, z = a * math.cos(th) - b * math.sin(th) - 600, a * math.sin(th) + b * math.cos(th)
        if not (-20 < x < 200 and 40 < z < 200): continue
        x += float(nrg.uniform(-.8, .8)); z += float(nrg.uniform(-.8, .8))
        i, j = int(round(x - X0)), int(round(z - Z0))
        if ZM[j, i] != 2 or not FREEN[j, i] or taken.hit(x, z, 1.6) or in_view(x, z): continue
        taken.add(x, z, 2.0); orch += 1
        place('TreeApple' if (int(a / 7) + int(b / 7)) % 3 else 'TreePear', x, z, art.uniform(0, 360), s=art.uniform(.9, 1.2), kind='tree', dy=-.05, pitch=art.uniform(-5, 5), roll=art.uniform(-5, 5))
        blocked[j, i] = True
        if art.random() < .25: place(art.choice(('FlowerWhite', 'BushB', 'Grass')), x + art.uniform(-1.2, 1.2), z + art.uniform(-1.2, 1.2), art.uniform(0, 360), kind='deco', dy=-.05)
print('WORLD orchard trees', orch)
scatter(['Beehive'], 4, [2], (1, 1), 'solid', 4, block=1, per=(1, 2))
scatter(['Ladder'], 4, [2], (1, 1), 'deco', 3, per=(1, 1))
# Bog: willows in stands, reeds round the ponds, lily pads on them, logs and boardwalks
scatter(['Willow'], 50, [3], (.9, 1.4), 'tree', 4, block=1, per=(2, 4), spread=5, under=['Reeds', 'Cattails', 'Mushroom'])
for (px, pz), pr in PONDS:
    for k in range(int(pr * 2.4)):
        a = rng.uniform(0, 360); x, z = add((px, pz), P(pr * rng.uniform(.78, 1.05), a))
        if hat(x, z) > -.1 and not taken.hit(x, z, .6) and ZM[int(round(z - Z0)), int(round(x - X0))] == 3: taken.add(x, z, .6); place(rng.choice(('Reeds', 'Cattails', 'Reeds')), x, z, rng.uniform(0, 360), s=rng.uniform(.8, 1.3), kind='deco', dy=-.1)
    for k in range(int(pr * .9)):
        x, z = add((px, pz), P(pr * rng.uniform(0, .4), rng.uniform(0, 360)))
        if hat(x, z) < -.3: place('LilyPad', x, z, rng.uniform(0, 360), y=.27, s=rng.uniform(.8, 1.4), kind='deco')
    if (px, pz) == PONDS[0][0] and best: continue          # the big pond has the shack's boardwalk instead
    # 7 m boardwalk (nature.py) running radially from the bank out over the water, deck .5 above it
    a = rng.uniform(0, 360); x, z = add((px, pz), P(pr - 2.6, a))
    place('Boardwalk', x, z, 90 - a, y=.75, kind='solid')
scatter(['Reeds', 'Cattails'], 110, [3], (.8, 1.3), gap=1.0, per=(4, 9), spread=1.4)
scatter(['Log'], 24, [3], (.8, 1.2), 'solid', 2, block=1, per=(1, 2))
# Ridge: windswept, rocks in families, low scrub, a few bent trees
scatter(['Rock0', 'Rock1', 'Rock2', 'Boulder1'], 45, [4], (.6, 1.3), 'solid', 2.5, block=1, per=(2, 5), spread=2)
scatter(['BushB'], 50, [4], (.7, 1.2), gap=1.6, per=(3, 6), spread=1.8)
scatter(['TreeB'], 10, [4], (.9, 1.2), 'tree', 6, block=1, per=(2, 3), spread=4)
# Beach: palm groves, dune grass in drifts, shells, driftwood, pickle barrels
scatter(['Palm0', 'Palm1'], 70, [5, 10], (.85, 1.3), 'tree', 3.5, block=1, cond=lambda x, z: sandat(x, z) > .3 or art.random() < .25, per=(3, 6), spread=4)
scatter(['DuneGrass'], 220, [5], (.8, 1.4), gap=.8, cond=lambda x, z: sandat(x, z) > .2 or art.random() < .3, per=(5, 10), spread=1.8)
scatter(['Shell0', 'Shell1'], 80, [5, 10], (.8, 1.6), gap=.7, cond=lambda x, z: sandat(x, z) > .5, per=(3, 6), spread=1.4)
scatter(['Driftwood'], 30, [5], (.8, 1.3), 'solid', 2, cond=lambda x, z: sandat(x, z) > .5, per=(1, 2))
scatter(['PickleBarrel'], 14, [5], (1, 1), 'solid', 1.5, block=1, per=(2, 3), spread=1.2)
scatter(['Rock0', 'Rock1'], 18, [5], (.6, 1.1), 'solid', 2, block=1, per=(2, 4), spread=1.6)
# Peaks: stands of snowy pine, boulders, snow rocks, ice crystals, snowmen
scatter(['PineSnow0', 'PineSnow1', 'PineSnow0'], 190, [6], (.85, 1.35), 'tree', 2.6, block=1, cond=lambda x, z: math.dist((x, z), CAMP) > 15, per=(4, 9), spread=4, loose=.15)  # base camp stays open
scatter(['Boulder0', 'Boulder1'], 40, [6], (.7, 1.3), 'solid', 3, block=1, per=(2, 3), spread=2.5)
scatter(['SnowRock0', 'SnowRock1'], 50, [6, 11], (.7, 1.3), 'solid', 2, block=1, per=(2, 4), spread=1.8)
scatter(['IceCrystal'], 34, [6], (.7, 1.4), 'solid', 2, block=1, per=(2, 4), spread=1.6)
scatter(['Snowman'], 6, [6], (1, 1), 'solid', 4, block=1, per=(1, 1))
for k, (x, z) in enumerate(SPIRAL[:3]):      # boulders hide the foot of the summit path
    place('Boulder0', *add((x, z), P(4.5, 95 + k * 40)), rng.uniform(0, 360), s=1.2, kind='solid')
# Canyon: cactus clumps, red rocks, dead trees, mine carts
scatter(['Cactus0', 'Cactus1'], 110, [7], (.8, 1.3), 'solid', 2.2, block=1.25, per=(2, 5), spread=2.5)  # arms ~1 m out: the bot caught on them
scatter(['RedRock0', 'RedRock1'], 70, [7], (.6, 1.4), 'solid', 2.2, block=1, per=(2, 4), spread=2)
scatter(['DeadTree'], 12, [7], (.8, 1.3), 'tree', 4, block=1, per=(1, 3), spread=3)
scatter(['Minecart'], 6, [7], (1, 1), 'solid', 6, block=1, per=(1, 1))
# Volt Island: burnt trees, cables and puddles
scatter(['BurntTree'], 30, [9], (.8, 1.3), 'tree', 4, block=1, per=(2, 4), spread=3)
scatter(['Cable'], 8, [9], (1, 1), 'deco', 5, per=(1, 1))
scatter(['Puddle'], 12, [9], (.8, 1.5), 'deco', 3, per=(1, 3))
scatter(['Rock0', 'Rock2'], 10, [9], (.6, 1.1), 'solid', 2, block=1, per=(2, 3))
# Cove and Summit
scatter(['Palm1'], 3, [10], (.8, 1), 'tree', 3, block=1, per=(1, 1))


def cave_scatter(models, n, r0, r1, scale, kind='deco', gap=1.0, block=0, roof=False):
    k = t = 0
    while k < n and t < n * 80:
        t += 1
        a, q = rng.uniform(0, 6.283), math.sqrt(rng.uniform(r0 * r0, r1 * r1))
        x, z = CAVE[0] + math.cos(a) * q, CAVE[1] + math.sin(a) * q
        if not roof:
            i, j = int((x - X0) * 2), int((z - Z0) * 2)
            if soilb[max(0, j - 2):j + 3, max(0, i - 2):i + 3].max() > .05 or taken.hit(x, z, gap) or PD[int(round(z - Z0)), int(round(x - X0))] < 2: continue
            if math.dist((x, z), RAILS) < 7: continue
            taken.add(x, z, gap)
        k += 1
        if roof: place(rng.choice(models), x, z, rng.uniform(0, 360), y=CAVE_Y - 2 + 22 * math.sqrt(max(.05, 1 - (q / (CAVE_FR + 14)) ** 2)) + .6, s=rng.uniform(*scale), pitch=180, kind=kind)
        else: place(rng.choice(models), x, z, rng.uniform(0, 360), s=rng.uniform(*scale), kind=kind, dy=-.1)
        if block: blocked[int(round(z - Z0)), int(round(x - X0))] = True
    print('WORLD cave', models[0], k)


TRACK = [(it['x'], it['z']) for it in items if it['k'] == 'rail' or it['m'] == 'Minecart']


def cave_glade(models, n, per, spread, scale, kind, gap, col, power, rng_, ly, block=0):
    """Glowing clusters in the Underroot: each one a family of crystals or mushrooms round one light, not a light each."""
    k = t = 0
    while k < n and t < n * 60:
        t += 1
        a, q = art.uniform(0, 6.283), math.sqrt(art.uniform(8 ** 2, (CAVE_FR - 8) ** 2))
        cx_, cz_ = CAVE[0] + math.cos(a) * q, CAVE[1] + math.sin(a) * q
        if math.dist((cx_, cz_), RAILS) < 9 or taken.hit(cx_, cz_, spread + 1): continue
        got = 0
        for _ in range(per * 4):
            if got >= per: break
            x, z = cx_ + art.gauss(0, spread), cz_ + art.gauss(0, spread)
            i, j = int((x - X0) * 2), int((z - Z0) * 2)
            if soilb[max(0, j - 2):j + 3, max(0, i - 2):i + 3].max() > .05 or taken.hit(x, z, gap) or PD[int(round(z - Z0)), int(round(x - X0))] < 2: continue
            if any(math.dist((x, z), r_) < 3.5 for r_ in TRACK): continue  # keep the minecart line clear
            taken.add(x, z, gap)
            place(art.choice(models), x, z, art.uniform(0, 360), s=art.uniform(*scale) * (1.4 if got == 0 else 1), kind=kind, dy=-.1)
            if block: blocked[int(round(z - Z0)), int(round(x - X0))] = True
            got += 1
        if got:
            glow(cx_, cz_, hat(cx_, cz_), col, power, rng_, ly)
            k += 1
    print('WORLD cave glades', models[0], k)


cave_scatter(['Stalagmite0', 'Stalagmite1'], 40, 44, CAVE_FR - 3, (.7, 1.6), 'solid', 1.7, 1)
cave_glade(['Crystal0', 'Crystal1'], 11, 5, 1.8, (.6, 1.5), 'glow', 1.1, 'b67aff', 7, 14, 1.4, block=1)
cave_glade(['GlowShroom'], 11, 7, 1.6, (.6, 1.5), 'glow', .7, '40ffd8', 5.5, 11, .8)
cave_scatter(['GlowRoot'], 26, 8, CAVE_FR - 4, (.8, 1.6), 'deco', 1.5)
cave_scatter(['Stalagmite0', 'Stalagmite1'], 90, 4, CAVE_FR + 6, (.7, 1.9), 'deco', roof=True)
print('WORLD art lights', GLOWS)

# cliffs along the barriers, stone walls round the town, brick walls round the Allotments
ci = 0
done = Hash(8)
gates_xy = SLIM_AT
shrunk = []
for a, b, style in bar:
    L = math.dist(a, b)
    if style in ('wall', 'brick'):
        step = 2.6 if style == 'wall' else 3.0
        n = max(1, round(L / step))
        for i in range(n):
            t = (i + .5) / n
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            yaw = face_to(*a, *b) - 90
            if style == 'wall':
                for lay in (0, 1): place('StoneWall', x, z, yaw, y=hat(x, z) - .1 + lay * .95, s=1.0, kind='deco')
            else: place('BrickWall', x, z, yaw, y=hat(x, z) - .05, kind='deco')
        continue
    n = max(1, round(L / 5.6))
    for i in range(n):
        t = (i + .5) / n
        x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if coast(np.array(x), np.array(z)) > 9 or done.hit(x, z, 1.8): continue
        done.add(x, z, 1.8)
        nx_, nz_ = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        lo, hi = min(hat(x + nx_ * k, z + nz_ * k) for k in (-6, -3, 3, 6)), max(hat(x + nx_ * k, z + nz_ * k) for k in (-6, -3, 3, 6))
        yaw = face_to(a[0], a[1], b[0], b[1]) + 90 + (180 if ci % 2 else 0) + rng.uniform(-9, 9)
        s = float(np.clip((hi - lo + 6) / 11, .62, 2.0)) * rng.uniform(.95, 1.15)
        if min(math.dist((x, z), g) for g in gates_xy) < 7: s = min(s, .55)       # slim beside gates so the gate reads (and the cove's gap stays walkable)
        m_, s1 = f'Cliff{rng.randrange(4)}', s
        clash = lambda x, z, s: any(rock_hits(Q, x, z, lo - 2.6 * min(s, 1), yaw, s, m_) for Q in (ALLB, FINDS, WAYS))
        if style == 'cliff' and abs(math.dist((x, z), COVE) - COVE_R - .5) < 1:      # the cove's finds sit round its edge: its ring
            for k in range(6):                                                          # steps back from them first
                if not clash(x, z, s): break
                x, z = add((x, z), P(.5, math.degrees(math.atan2(z - COVE[1], x - COVE[0]))))
        while s > .4 and clash(x, z, s): s *= .93                                      # no rock over a beet, a find or a gate's road
        if s < s1: shrunk.append(s / s1)
        place(m_, x, z, yaw, y=lo, s=s, dy=-2.6 * min(s, 1), kind='cliff'); ci += 1
        if rng.random() < .28 and style == 'cliff':
            sd = rng.choice((-1, 1))
            place('Ivy', x + nx_ * sd * 2.5 * s, z + nz_ * sd * 2.5 * s, face_to(0, 0, nx_ * sd, nz_ * sd), y=lo, dy=rng.uniform(5.5, 8) * s, s=rng.uniform(.9, 1.4), kind='deco')
print('WORLD cliffs', ci, 'shrunk off beets, finds and roads', len(shrunk), 'to', f'{min(shrunk, default=1):.2f}..{max(shrunk, default=1):.2f} of their size')
for i in range(26):  # sea stacks on the horizon
    a = i / 26 * 360 + rng.uniform(-6, 6); r_ = rng.uniform(420, 520)
    place('Mesa', r_ * math.cos(a * D2R), r_ * math.sin(a * D2R) - 20, rng.uniform(0, 360), y=-6, s=rng.uniform(1.8, 4.4), kind='far')
for i in range(7):
    a = 292 + i * 8 + rng.uniform(-3, 3); r_ = rng.uniform(352, 380)
    place('MesaRed', *P(r_, a), rng.uniform(0, 360), y=-6, s=rng.uniform(1.6, 3.2), kind='far')

# trees near an edge: let the roots reach the lowest ground around them
for i in items:
    if i['k'] != 'tree' or i['y'] < -10: continue
    lo = min(hat(i['x'] + math.cos(a * .785) * r * i['s'], i['z'] + math.sin(a * .785) * r * i['s']) for a in range(8) for r in (.95, 1.5))
    if i['y'] - lo > 1.3: i['k'] = 'drop'
    i['y'] = round(min(i['y'], lo + .25), 3)
items[:] = [i for i in items if i['k'] != 'drop']

# ---- last of all, after every dice roll so nothing else moves: a Hauler for the Ridge, and the navigation mask round the
# Beetaloo's collar and the cliffs' rock
s0 = next((it['x'], it['z']) for it in items[:ART0] if it['k'] == 'sell' and it['p']['zone'] == 4 and it['p']['cost'] == 0)
q = spot(add(s0, P(7, 200)), 2, zones=[4])
place('RobotHauler', *q, face_to(*q, *s0), kind='robot', type='Hauler', cost=1100)
print('WORLD Ridge Hauler at', tuple(round(v, 1) for v in q))
disc(blocked, *BEETALOO, 11.25)                                       # the concrete collar is r 10.5: walkers keep off it
print('WORLD CHECK Beetaloo: nav cells it adds round the collar', int((BODY & ~blocked).sum()), ' beets in them', int(mask_at(BODY, ALLB[0], ALLB[1]).sum()))
blocked |= BODY                                                       # and its buttresses, porch and head-height cables
for st in STACKS:   # a canyon rock stack's collider is the convex hull of its 9 m foot slab (r 5.42 m x scale): the 5.5 s / 1.4 disc
    ring = np.zeros(X.shape, bool)              # it got when placed fell ~3 m short, and the bot stuck on it at (176, -251.5)
    disc(ring, st['x'], st['z'], 5.42 * st['s'] + .3)
    n_ = int(mask_at(ring, ALLB[0], ALLB[1]).sum())
    ring[np.clip(np.round(ALLB[1] - Z0).astype(int), 0, H - 1), np.clip(np.round(ALLB[0] - X0).astype(int), 0, W - 1)] = False   # a beet's cell stays open
    print('WORLD CHECK canyon rock stack at', (st['x'], st['z']), 'nav cells added', int((ring & ~blocked).sum()), ' beet cells left open', n_)
    blocked |= ring
    # and the pockets it leaves against the cacti round it: Nav steps diagonally only past two open sides, so a pocket that
    # is not side-by-side open to the canyon floor can't be walked into (the bot warped to beets thrown there)
    sub = (slice(int(st['z'] - 18 - Z0), int(st['z'] + 19 - Z0)), slice(int(st['x'] - 18 - X0), int(st['x'] + 19 - X0)))
    free = ~blocked[sub]
    out = np.zeros(free.shape, bool)
    out[0, :], out[-1, :], out[:, 0], out[:, -1] = free[0, :], free[-1, :], free[:, 0], free[:, -1]
    while True:
        nxt = out.copy()
        nxt[1:, :] |= out[:-1, :]; nxt[:-1, :] |= out[1:, :]; nxt[:, 1:] |= out[:, :-1]; nxt[:, :-1] |= out[:, 1:]
        nxt &= free
        if (nxt == out).all(): break
        out = nxt
    pocket = free & ~out
    bc = np.zeros(X.shape, bool)
    bc[np.clip(np.round(ALLB[1] - Z0).astype(int), 0, H - 1), np.clip(np.round(ALLB[0] - X0).astype(int), 0, W - 1)] = True
    pocket &= ~bc[sub]
    print('WORLD CHECK canyon rock stack pockets closed', int(pocket.sum()))
    blocked[sub] |= pocket
for it in items:     # Sven's base camp at the Peaks gate is placed bare (no building footprint): the bot stuck in its tents
    if it['m'] != 'BaseCamp': continue
    cam = model_body('landmarks.blend', 'BaseCamp', it['x'], it['z'], it['yaw'], it['y'])
    n_ = int(mask_at(cam, ALLB[0], ALLB[1]).sum())
    cam[np.clip(np.round(ALLB[1] - Z0).astype(int), 0, H - 1), np.clip(np.round(ALLB[0] - X0).astype(int), 0, W - 1)] = False
    print('WORLD CHECK base camp nav cells added', int((cam & ~blocked).sum()), ' beet cells left open', n_)
    blocked |= cam
for it in items[:ART0]:                         # each gate's posts (x +-1.98) and its doors swung open: walkers squeezed past them
    if it['k'] != 'gate': continue
    a_, sub = it['yaw'] * D2R, (slice(int(it['z'] - 4 - Z0), int(it['z'] + 5 - Z0)), slice(int(it['x'] - 4 - X0), int(it['x'] + 5 - X0)))
    dx, dz = X[sub] - it['x'], Z[sub] - it['z']
    lx, lz = dx * math.cos(a_) - dz * math.sin(a_), dx * math.sin(a_) + dz * math.cos(a_)
    blocked[sub] |= (np.abs(lx) > 1.4) & (np.abs(lx) < 2.6) & (np.abs(lz) <= 2)
rocky, inb, inf, inw = np.zeros(X.shape, bool), 0, 0, 0
for it in items:
    if it['k'] != 'cliff': continue
    s, x, z = it['s'], it['x'], it['z']
    j0, j1, i0, i1 = max(0, int(z - 14 * s - Z0)), min(H, int(z + 14 * s - Z0) + 2), max(0, int(x - 14 * s - X0)), min(W, int(x + 14 * s - X0) + 2)
    sub = (slice(j0, j1), slice(i0, i1))
    rocky[sub] |= in_rock(X[sub].ravel(), Z[sub].ravel(), h[sub].ravel(), x, z, it['y'], it['yaw'], s, it['m']).reshape(j1 - j0, i1 - i0)
    inb += int(rock_hits(ALLB, x, z, it['y'], it['yaw'], s, it['m']))
    inf += int(rock_hits(FINDS, x, z, it['y'], it['yaw'], s, it['m']))
    inw += int(rock_hits(WAYS, x, z, it['y'], it['yaw'], s, it['m']))
print('WORLD CHECK cliffs: with beets in their rock', inb, ' with finds in their rock', inf, ' on a gate road', inw, ' nav cells inside rock', int((rocky & ~blocked).sum()))
spare = np.zeros(X.shape, bool)
spare[np.clip(np.round(ALLB[1] - Z0).astype(int), 0, H - 1), np.clip(np.round(ALLB[0] - X0).astype(int), 0, W - 1)] = True
print('WORLD CHECK cliffs: rock-edge cells left open for the beet in them', int((rocky & spare & ~blocked).sum()))
blocked |= rocky & ~spare                                              # a beet's own spot is clear of rock (checked above): keep its cell
print('WORLD Ridge Hauler on open ground', not blocked[cellof(*q)])

# ---- the Beet Express's line (lane RL) --------------------------------------------------------------------------------------------------
# The train in the opening comes out of a tunnel under the Frostbeet Peaks, runs east through the Whispering Woods (no fields
# there) and swings south for the Allotments, where it ran through the buffer stop and the garden wall into the wreck. All of
# it is placed here, after every dice roll, so nothing else on the island moves: the trees, bushes and rocks on the line are
# taken up, the ground under it is levelled into a bed, and Scenes.ArrivalBody drives the train along meta.json's "rail".
RL_A0, RL_A1, RL_R = 12.0, -35.0, 22.0         # leaves the portal heading 12 deg, bends right to -35 deg (the Bog's fields are 11 m off)
RL_P0 = P(184, 189)                             # the portal's face, at the foot of the cliff (railway.py TunnelPortal)
RL_IN, RL_DEEP = 18.0, 4.6                      # the path starts this far inside the hill; the bore goes dark DEEP m in
RL_FRONT, RL_BACK = 1.45, 8.05                  # Train: front and back axles, from its origin (town.py loco/carriage)
_cw = next(it for it in items if it['m'] == 'CrashedTrain')
RL_CP, RL_D = (_cw['x'], _cw['z']), (math.sin(_cw['yaw'] * D2R), math.cos(_cw['yaw'] * D2R))
RL_END = add(RL_CP, RL_D, -21.5)                # the rails stop at the buffer stop, 3.4 m short of the garden wall
_a0, _a1 = RL_A0 * D2R, RL_A1 * D2R
_u0, _u1 = (math.cos(_a0), math.sin(_a0)), (math.cos(_a1), math.sin(_a1))
_dx = (RL_END[0] - RL_P0[0] - RL_R * (math.sin(_a0) - math.sin(_a1)), RL_END[1] - RL_P0[1] - RL_R * (math.cos(_a1) - math.cos(_a0)))
_det = _u0[0] * _u1[1] - _u1[0] * _u0[1]
RL_L1, RL_L2 = (_dx[0] * _u1[1] - _u1[0] * _dx[1]) / _det, (_u0[0] * _dx[1] - _u0[1] * _dx[0]) / _det
assert RL_L1 > 0 and RL_L2 > 0, (RL_L1, RL_L2)
_raw = [add(RL_P0, _u0, t) for t in np.arange(-RL_IN - 8, RL_L1, .25)]
_c = (RL_P0[0] + _u0[0] * RL_L1 + RL_R * math.sin(_a0), RL_P0[1] + _u0[1] * RL_L1 - RL_R * math.cos(_a0))
_n = int(RL_R * (_a0 - _a1) / .25)
_raw += [(_c[0] - RL_R * math.sin(_a0 + (_a1 - _a0) * k / _n), _c[1] + RL_R * math.cos(_a0 + (_a1 - _a0) * k / _n)) for k in range(_n + 1)]
_raw += [add(_raw[-1], _u1, t) for t in np.arange(.25, RL_L2 + 8, .25)]
_raw = np.array(_raw)
_k = 17                                          # +-4 m running mean: the bend eases in and out instead of starting dead
_sm = np.array([_raw[max(0, i - _k):i + _k + 1].mean(0) for i in range(len(_raw))])
_seg = np.r_[0, np.cumsum(np.hypot(*np.diff(_sm, axis=0).T))]
_s0 = float(np.interp(0, np.r_[0, np.cumsum(np.hypot(*np.diff(_raw, axis=0).T))] - (RL_IN + 8), _seg))      # the face
_s1 = _seg[np.argmin(np.hypot(_sm[:, 0] - RL_END[0], _sm[:, 1] - RL_END[1]))]                                   # the rail end
RL_S = np.arange(_s0 - RL_IN, _s1 + .01, .5)
RLX, RLZ = np.interp(RL_S, _seg, _sm[:, 0]), np.interp(RL_S, _seg, _sm[:, 1])
RL_S = RL_S - RL_S[0]
RL_FACE, RL_ENDS = RL_IN, float(RL_S[-1])
_tx, _tz = np.gradient(RLX), np.gradient(RLZ)
_tl = np.hypot(_tx, _tz)
RL_TX, RL_TZ = _tx / _tl, _tz / _tl
print('WORLD RAIL route: straight', round(RL_L1, 1), 'bend', round(RL_R * (_a0 - _a1), 1), 'straight', round(RL_L2, 1), 'm; end off the plan by',
      round(math.dist((RLX[-1], RLZ[-1]), RL_END), 2), 'face off by', round(math.dist((RLX[int(RL_FACE * 2)], RLZ[int(RL_FACE * 2)]), RL_P0), 2))


def rl_near(px, pz, lo=0.0, hi=1e9):
    """Distance from each point to the line (between arc lengths lo and hi), and the arc length of the nearest point."""
    best, bs = np.full(px.shape, 1e9, np.float32), np.zeros(px.shape, np.float32)
    for k in range(len(RL_S) - 1):
        if RL_S[k + 1] < lo or RL_S[k] > hi: continue
        d, t = seg(px, pz, (RLX[k], RLZ[k]), (RLX[k + 1], RLZ[k + 1]))
        m_ = d < best
        best, bs = np.where(m_, d, best), np.where(m_, RL_S[k] + t * .5, bs)
    return best, bs


# the bed: the ground along the line, smoothed into easy grades, and level into the tunnel
_g = np.array([np.mean([hat(x + RL_TZ[i] * o, z - RL_TX[i] * o) for o in (-1.6, 0, 1.6)]) for i, (x, z) in enumerate(zip(RLX, RLZ))])
_g[RL_S < RL_FACE] = _g[int(RL_FACE * 2)]
_pad = np.r_[np.full(40, _g[0]), _g, np.full(40, _g[-1])]
_w = np.exp(-.5 * (np.arange(-40, 41) / 16.0) ** 2)
RL_BED = (np.convolve(_pad, _w / _w.sum(), 'same')[40:-40]).astype(np.float32)
_open = RL_S >= RL_FACE
print('WORLD RAIL bed: steepest grade over 5 m', f'{np.abs(RL_BED[10:] - RL_BED[:-10]).max() / 5 * 100:.1f}%', 'cut/fill', f'{(RL_BED - _g)[_open].min():.2f}..{(RL_BED - _g)[_open].max():.2f} m')

# take up what stands on the line: trees within 8 m (the camera rides alongside), bushes and stones within 3.5 m, and the
# cliff rock in front of the portal (its own rock and wing walls take that place)
_lyaw = math.degrees(math.atan2(_u0[0], _u0[1]))
_ix, _iz = np.array([it['x'] for it in items]), np.array([it['z'] for it in items])
_di, _si = rl_near(_ix, _iz, RL_FACE - RL_DEEP)
_px, _pz = (_ix - RL_P0[0]) * _u0[1] - (_iz - RL_P0[1]) * _u0[0], (_ix - RL_P0[0]) * _u0[0] + (_iz - RL_P0[1]) * _u0[1]   # across, out of the portal
_gone, _keep = [], []
for k, it in enumerate(items):
    kind, m_ = it['k'], it['m']
    near = (kind == 'tree' and _di[k] < 8) or (kind in ('deco', 'solid', 'prop', 'glow') and m_ not in ('BrickWall', 'StoneWall') and _di[k] < 3.5)
    near |= kind == 'tree' and 0 < _pz[k] < 22 and abs(_px[k]) < 4 + _pz[k] * .45          # the portal seen from down the line
    near |= kind == 'cliff' and abs(_px[k]) < 7.5 and _pz[k] > -14
    if near: _gone.append(k)
    elif _di[k] < 3.5 and kind not in ('far',) and m_ != 'BrickWall': _keep.append(k)
_cliffs = [(items[k]['x'], items[k]['z']) for k in _gone if items[k]['k'] == 'cliff']
for k, it in enumerate(items):      # the ivy that hung on those rocks
    if it['m'] == 'Ivy' and any(math.dist((it['x'], it['z']), c) < 9 for c in _cliffs) and k not in _gone: _gone.append(k)
_pre = [(items[k]['m'], items[k]['k']) for k in _gone if k < ART0]
print('WORLD RAIL cleared', len(_gone), 'things:', ' '.join(f'{m}={n}' for m, n in sorted({m: sum(1 for k in _gone if items[k]['m'] == m) for m in {items[k]['m'] for k in _gone}}.items())))
if _pre: print('WORLD WARN rail clears placed things', _pre)
for k in _keep:                     # a find by the line steps aside, 4.2 m off it, at the same height above the ground
    it = items[k]
    j = int(round(_si[k] * 2))
    sd = 1 if (it['x'] - RLX[j]) * RL_TZ[j] - (it['z'] - RLZ[j]) * RL_TX[j] > 0 else -1
    x, z = RLX[j] + RL_TZ[j] * 4.2 * sd, RLZ[j] - RL_TX[j] * 4.2 * sd
    print('WORLD RAIL moved', it['m'], it['k'], (it['x'], it['z']), 'to', (round(float(x), 2), round(float(z), 2)), 'off the line')
    it['y'], it['x'], it['z'] = round(it['y'] - hat(it['x'], it['z']) + hat(x, z), 3), round(float(x), 3), round(float(z), 3)
_gset = set(_gone)
_unblock = [(items[k]['x'], items[k]['z']) for k in _gone if items[k]['k'] in ('tree', 'solid')]
items[:] = [it for k, it in enumerate(items) if k not in _gset]

# level the bed: flat 2.3 m either side of the line, easing back to the ground by 5.5 m; never inside the garden or by beets
_j0, _j1 = int(min(RLZ) - 8 - Z0), int(max(RLZ) + 9 - Z0)
_i0, _i1 = int(min(RLX) - 8 - X0), int(max(RLX) + 9 - X0)
RL_SUB = (slice(_j0, _j1), slice(_i0, _i1))
_d1, _s1m = rl_near(X[RL_SUB], Z[RL_SUB], RL_FACE)
_wt = (1 - sm(2.3, 5.5, _d1)) * (np.hypot(X[RL_SUB] - AL[0], Z[RL_SUB] - AL[1]) > AL_R + .6) * ~beetn[RL_SUB]
_h0 = h.copy()
h[RL_SUB] = (h[RL_SUB] * (1 - _wt) + np.interp(_s1m, RL_S, RL_BED) * _wt).astype(np.float32)
_bx, _bz = X - RL_P0[0], Z - RL_P0[1]
_bore = (np.abs(_bx * _u0[1] - _bz * _u0[0]) < 2.8) & (_bx * _u0[0] + _bz * _u0[1] > -RL_DEEP - 1) & (_bx * _u0[0] + _bz * _u0[1] < .5)
h = np.where(_bore, np.minimum(h, RL_BED[int(RL_FACE * 2)] - .05), h).astype(np.float32)        # the bore's floor under its ballast
_dh = h - _h0
for it in items:                     # what still stands near it goes up or down with the ground
    j, i = int(round(it['z'] - Z0)), int(round(it['x'] - X0))
    if 0 <= j < H and 0 <= i < W and abs(_dh[j, i]) > .005 and it['k'] not in ('far', 'stream'):
        it['y'] = round(it['y'] + float(_dh[j, i]), 3)
gz, gx = np.gradient(h)
slope = np.hypot(gx, gz)
_on = _d1 < 3.6
for x, z in _unblock: blocked[cellof(x, z)] = BD[cellof(x, z)] < 2.4
blocked[RL_SUB] = np.where(_on, (BD[RL_SUB] < 2.4) | (slope[RL_SUB] > 1.15), blocked[RL_SUB])
print('WORLD RAIL ground: cells levelled', int((np.abs(_dh) > .01).sum()), f'by {_dh.min():.2f}..{_dh.max():.2f} m', ' beet cells by it', int((beetn[RL_SUB] & (_d1 < 6)).sum()))

# the portal, the track (made with the terrain, below), the buffer stop and the hole in the wall
_fy = float(RL_BED[int(RL_FACE * 2)])
place('TunnelPortal', *RL_P0, _lyaw, y=_fy, kind='barn')
blocked |= model_body('railway.blend', 'TunnelPortal', *RL_P0, _lyaw, _fy, R=18)
blocked |= _bore
place('Railway', 0, 0, 0, y=0, kind='barn')
_ey = float(RL_BED[-1])
place('BufferStop', RLX[-1], RLZ[-1], math.degrees(math.atan2(RL_TX[-1], RL_TZ[-1])), y=_ey, kind='barn', block=.8)
blocked[cellof(RLX[-1], RLZ[-1])] = True
# off the end: on round into the garden, then straight on into where the wreck lies (its axles on this line at the end)
_t0, _e0 = np.array((RLX[-1], RLZ[-1])), np.array((RL_TX[-1], RL_TZ[-1]))
_t1 = np.array(add(RL_CP, RL_D, -RL_BACK))
_e1, _L = np.array(RL_D), float(np.linalg.norm(_t1 - _t0))
_hp = []
for u in np.linspace(0, 1, 200):
    a_, b_, c_, d_ = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    _hp.append(a_ * _t0 + b_ * _L * _e0 + c_ * _t1 + d_ * _L * _e1)
_hp += [_t1 + _e1 * t for t in np.arange(.25, RL_BACK + RL_FRONT + .01, .25)]
_hp = np.array(_hp)
_hs = np.r_[0, np.cumsum(np.hypot(*np.diff(_hp, axis=0).T))]
RL_OFF = np.arange(.5, _hs[-1] + .01, .5)
RL_OX, RL_OZ = np.interp(RL_OFF, _hs, _hp[:, 0]), np.interp(RL_OFF, _hs, _hp[:, 1])
# where that goes through the wall: the two wall lengths either side come down (WallBreach, broken towards the hole)
_r = np.hypot(RL_OX - AL[0], RL_OZ - AL[1])
_kx = int(np.argmax(_r < AL_R))
_f = (_r[_kx - 1] - AL_R) / (_r[_kx - 1] - _r[_kx])
_xc = (RL_OX[_kx - 1] + (RL_OX[_kx] - RL_OX[_kx - 1]) * _f, RL_OZ[_kx - 1] + (RL_OZ[_kx] - RL_OZ[_kx - 1]) * _f)
_phi = math.atan2(_xc[1] - AL[1], _xc[0] - AL[0])
_walls = [k for k, it in enumerate(items) if it['m'] == 'BrickWall' and abs(math.hypot(it['x'] - AL[0], it['z'] - AL[1]) - AL_R) < .5
          and abs(((math.atan2(it['z'] - AL[1], it['x'] - AL[0]) - _phi + math.pi) % (2 * math.pi)) - math.pi) * AL_R < 4.6]
print('WORLD RAIL through the garden wall at', tuple(round(v, 1) for v in _xc), 'wall lengths down', len(_walls))
items[:] = [it for k, it in enumerate(items) if k not in set(_walls)]
for sd in (-1, 1):
    ph = _phi + sd * 2.0 / AL_R
    x, z = AL[0] + AL_R * math.cos(ph), AL[1] + AL_R * math.sin(ph)
    place('WallBreach', x, z, face_to(0, 0, -math.sin(ph), math.cos(ph)) - 90 + (180 if sd > 0 else 0), y=hat(x, z) - .05, kind='deco')
# the line on the ground: no grass on the ballast, a trodden cess either side, and the earth the train ploughed up
_d2, _ = rl_near(xx[2 * _j0:2 * _j1, 2 * _i0:2 * _i1], zz[2 * _j0:2 * _j1, 2 * _i0:2 * _i1], RL_FACE)
_sub2 = (slice(2 * _j0, 2 * _j1), slice(2 * _i0, 2 * _i1))
grass[_sub2] *= sm(2.0, 3.6, _d2)
pathm[_sub2] = np.maximum(pathm[_sub2], (1 - sm(1.6, 3.2, _d2 + fbm(xx[_sub2], zz[_sub2], 1.3, 71, 2) * .5)) * .75)
_dp = np.full(_d2.shape, 99., np.float32)
for k in range(min(_kx + 6, len(RL_OX) - 1)):
    _dp = np.minimum(_dp, seg(xx[_sub2], zz[_sub2], (RL_OX[k], RL_OZ[k]), (RL_OX[k + 1], RL_OZ[k + 1]))[0])
_inside = np.hypot(xx[_sub2] - AL[0], zz[_sub2] - AL[1]) < AL_R - .3
_plough = (1 - sm(.7, 1.7, _dp + fbm(xx[_sub2], zz[_sub2], 1.1, 72, 2) * .4)) * ~_inside
soilv[_sub2] = np.maximum(soilv[_sub2], _plough * .85)
grass[_sub2] *= 1 - _plough
save_img('splat', np.stack([np.maximum(soilb, soilv), pathm, sand, grass], -1), os.path.join(RES, 'splat.png'))
# and on the map: a railway line, sleepers across it
for k in range(int(RL_FACE * 2), len(RL_S)):
    i, j = int(round(RLX[k] - MR['x0'])), int(round(RLZ[k] - MR['z0']))
    img[j, i] = (.36, .26, .18)
    if k % 5 == 0:
        for o in (-1, 1):
            img[int(round(RLZ[k] - RL_TX[k] * o * 1.4 - MR['z0'])), int(round(RLX[k] + RL_TZ[k] * o * 1.4 - MR['x0']))] = (.45, .34, .24)
save_img('map', np.concatenate([np.clip(img, 0, 1), np.ones(img.shape[:2] + (1,))], -1), os.path.join(RES, 'map.png'))
# for the arrival: the path the train's front axle takes, x y z every half metre (y the rail top, then the ground)
RL_Y = RL_BED + .40
RL_META = dict(rail=[round(float(v), 3) for k in range(len(RL_S)) for v in (RLX[k], RL_Y[k], RLZ[k])]
                    + [round(float(v), 3) for k in range(len(RL_OFF)) for v in (RL_OX[k], hat(RL_OX[k], RL_OZ[k]), RL_OZ[k])],
               railFace=RL_FACE, railDark=RL_FACE - RL_DEEP, railEnd=RL_ENDS, railStep=.5)
print('WORLD RAIL path', len(RL_S) + len(RL_OFF), 'points:', round(RL_ENDS - RL_FACE, 1), 'm of track from the portal, then', round(float(RL_OFF[-1]), 1), 'm off the end')

# ---- the finished world: can every field and find still be reached? -----------------------------------------------------------------------
def reach_all(B):
    """Everywhere you can walk from the start with every gate open, the bridge up and the lift fixed."""
    wk = ~B | BRIDGE_CELLS
    R = np.zeros(X.shape, bool)
    R[cellof(*SPAWN)] = True
    R = flood(R, wk)
    R[cellof(RAILS[0], RAILS[1] - 6)] = True
    return flood(R, wk)


def reached(R):
    """Share of each field's beets you can reach, and which of the game's things you can get to (within 2.5 m)."""
    fr = [float(R[np.clip(np.round(fz - Z0).astype(int), 0, H - 1), np.clip(np.round(fx - X0).astype(int), 0, W - 1)].mean()) for _, fx, fz in beets_out]
    Rd = maxf(R, 3)
    its = [bool(Rd[cellof(it['x'], it['z'])]) for it in items[:ART0]]
    return fr, its


fr0, it0 = reached(reach_all(blocked_pre))
fr1, it1 = reached(reach_all(blocked))
bad = [(f['zone'], f['num'], round(a, 3), round(b, 3)) for f, a, b in zip(fields, fr0, fr1) if b < a - .002]
lost = [(items[k]['m'], items[k]['k'], round(items[k]['x']), round(items[k]['z'])) for k in range(ART0) if it0[k] and not it1[k] and items[k]['k'] not in ('cliff', 'far', 'deco', 'tree', 'lamp', 'shelf', 'bobbleslot', 'price', 'shop', 'rail', 'bridge')]
print('WORLD CHECK art: fields reachable', f'{min(fr1):.3f}..{max(fr1):.3f}', 'fields worse', bad or 'none', 'finds lost', lost or 'none',
      'short', [(f['zone'], f['num'], round(a, 4), round(b, 4)) for f, a, b in zip(fields, fr0, fr1) if b < 1] or 'none')
if bad or lost: print('WORLD FAIL the art pass cut something off')

# ---- write data ----------------------------------------------------------------------------------------------------------------------
ZMout = ZM.copy()
with open(os.path.join(RES, 'world.bytes'), 'wb') as f:
    f.write(struct.pack('<4siiiii', b'BEET', 2, X0, Z0, W, H))
    f.write(h.astype('<f4').tobytes())
    f.write(blocked.astype(np.uint8).tobytes())
    f.write((np.clip(grass[::2, ::2], 0, 1) * 255).astype(np.uint8).tobytes())
    f.write(struct.pack('<i', total))
    f.write(np.concatenate([b[0] for b in beets_out]).tobytes())
    f.write(np.concatenate([b[1] for b in beets_out]).astype('<f4').tobytes())
    f.write(np.concatenate([b[2] for b in beets_out]).astype('<f4').tobytes())
    f.write(ZMout.astype(np.uint8).tobytes())
meta = dict(zones=[dict(id=i, key=ZK[i], title=ZT[i]) for i in range(13)], fields=fields,
            barriers=[dict(ax=round(a[0], 2), az=round(a[1], 2), bx=round(b[0], 2), bz=round(b[1], 2)) for a, b, s in bar],
            spawn=dict(x=round(SPAWN[0], 2), z=round(SPAWN[1], 2), yaw=round(face_to(*SPAWN, *GATEPOS[0]), 1)),
            cave=dict(x=CAVE[0], z=CAVE[1], r=CAVE_FR, y=CAVE_Y), mapRect=MR, hub=dict(x=0, z=0, r=HUB_R), gates=GATES, stations=stations,
            npcSpots=npcspots, lift=dict(x=LIFT[0], z=LIFT[1], y=LIFT_Y, bx=RAILS[0], bz=RAILS[1], by=CAVE_Y))
meta.update(RL_META)
json.dump(meta, open(os.path.join(RES, 'meta.json'), 'w'))
json.dump(dict(items=[dict(i, p=[dict(k=k, v=str(v)) for k, v in i['p'].items()]) for i in items]), open(os.path.join(ROOT, 'game', 'Assets', 'Editor', 'placements.json'), 'w'))
print('WORLD placements', len(items))
kc = {}
for i in items: kc[i['k']] = kc.get(i['k'], 0) + 1
print('WORLD kinds', ' '.join(f'{k}={v}' for k, v in sorted(kc.items())))

# ---- a check image: areas, fields, barriers and everything placed -----------------------------------------------------------------------
if CHECK:
    PAL = np.array([[.95, .85, .55], [.98, .9, .45], [.7, .9, .45], [.45, .75, .6], [.75, .8, .95], [1, .85, .7], [.92, .95, 1], [.95, .6, .45],
                    [.6, .5, .7], [.6, .95, 1], [1, .7, .85], [1, 1, 1], [.35, .6, .35]] + [[.5, .5, .5]] * 242 + [[.85, .85, .8]])
    S2 = 2
    zc = PAL[up2(ZM)]
    shade = np.clip(1 + np.gradient(hh, axis=1) * .25 - np.gradient(hh, axis=0) * .25, .6, 1.3)
    im = zc * shade[..., None] * np.where((hh > 25)[..., None], .85, 1)
    im = np.where(((hh < .25) & (zm2 != 8))[..., None], np.array([.25, .45, .7]) * (1 + np.clip(hh, -7, 0)[..., None] * .06), im)
    im = np.where(soilb[..., None] > .3, im * np.array([.55, .35, .3]), im)
    im = np.where(pathm[..., None] > .5, im * .8 + .15, im)
    im = np.where((up2(BD) < 1.2)[..., None], np.array([.1, .1, .1]), im)
    im = np.where(up2(blocked & ~(BD < 1.2) & (h > .35))[..., None], im * .8, im)
    KC = dict(sell=(1, 0, 0), robot=(0, 0, 1), keyped=(1, .8, 0), gate=(1, 0, 1), station=(0, 1, 1), npc=(1, 1, 0), chest=(.6, .3, 0), coins=(1, .9, .2),
              bobble=(1, .4, .8), postcard=(1, 1, 1), tape=(.3, .3, .3), fountain=(0, .6, 1), juicebox=(1, .5, 0), voltcell=(.4, 1, 1), tree=(0, .35, 0),
              cliff=(.35, .3, .3), geyser=(1, 1, 1), pickup=(1, 0, .5), target=(.8, 0, 0), prop=(.55, .25, .7), glow=(.3, 1, .9))
    for it in items:
        c = KC.get(it['k'])
        if c is None: continue
        i, j = int((it['x'] - X0) * S2), int((it['z'] - Z0) * S2)
        rr = 1 if it['k'] in ('tree', 'cliff') else 3
        im[max(0, j - rr):j + rr + 1, max(0, i - rr):i + rr + 1] = c
    save_img('check', np.concatenate([np.clip(im, 0, 1), np.ones(im.shape[:2] + (1,))], -1), CHECK)
    print('WORLD check image', CHECK)
if QUICK: sys.exit(0)

# ---- terrain tiles ------------------------------------------------------------------------------------------------------------------------
reset()
_T = 60
vn = np.stack([-gx, np.ones_like(h), -gz], -1)
DOME = CAVE_FR + 14
for tj in range(0, H - 1, _T):
    for ti in range(0, W - 1, _T):
        j1, i1 = min(tj + _T, H - 1), min(ti + _T, W - 1)
        sub_h = h[tj:j1 + 1, ti:i1 + 1]
        if sub_h.max() < -3 and not cv[tj:j1 + 1, ti:i1 + 1].any(): continue
        nj, ni = sub_h.shape
        co = np.stack([-X[tj:j1 + 1, ti:i1 + 1], -Z[tj:j1 + 1, ti:i1 + 1], sub_h], -1).reshape(-1, 3)
        idx = np.arange(nj * ni).reshape(nj, ni)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        keep = ~((sub_h[:-1, :-1] < -4.5) & ~cv[tj:j1, ti:i1]).ravel()
        if cv[tj:j1, ti:i1].any(): keep &= (~cv[tj:j1, ti:i1] | (CR[tj:j1, ti:i1] < DOME)).ravel()
        qx, qz = (X[tj:j1, ti:i1] + .5).ravel(), (Z[tj:j1, ti:i1] + .5).ravel()
        keep &= ~((abs(qx - LIFT[0]) < 1.2) & (abs(qz - LIFT[1]) < 1.2))
        q = q[keep]
        if not len(q): continue
        me = bpy.data.meshes.new(f'Terrain_{ti}_{tj}')
        me.from_pydata(co.tolist(), [], q[:, ::-1].tolist())
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        me.materials.append(material('Terrain'))
        nv = vn[tj:j1 + 1, ti:i1 + 1].reshape(-1, 3)
        me.normals_split_custom_set_from_vertices([(-v[0], -v[2], v[1]) for v in (nv / np.linalg.norm(nv, axis=1)[:, None]).tolist()])
# cave ceiling
b = bmesh.new()
bmesh.ops.create_uvsphere(b, u_segments=48, v_segments=20, radius=1)
for v in b.verts:
    k = 1 + noise.noise(v.co * 5) * .07 + noise.noise(v.co * 13) * .04
    v.co = Vector((-CAVE[0] + v.co.x * DOME * k, -CAVE[1] + v.co.y * DOME * k, CAVE_Y - 2 + max(-.1, v.co.z) * 22 * k))
bmesh.ops.reverse_faces(b, faces=b.faces[:])
me = bpy.data.meshes.new('CaveCeiling'); b.to_mesh(me); ob = bpy.data.objects.new('CaveCeiling', me); bpy.context.scene.collection.objects.link(ob); me.materials.append(material('CaveRock'))
bpy.ops.object.select_all(action='SELECT')
os.makedirs(os.path.join(MODELS, 'World'), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=os.path.join(MODELS, 'World', 'Terrain.fbx'), use_selection=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
                         bake_space_transform=True, object_types={'MESH'}, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False)
print('WORLD terrain tiles', len(bpy.data.objects))
# the waterfall's stream: a ribbon of moving water over the bed carved for it. Stream is the Flow shader (kind 2):
# UV x = width code (whole metres) + 0..1 across, for the foam along both banks; UV y = metres downstream, so the
# ripples and foam run with the current.
SSx, SL = STREAM
st = Model('Stream', 'World', ao=0)
vs, fs, uvl = [], [], []
run, ACROSS = 0.0, (-1, -.5, 0, .5, 1)
for k, ((x, z), w) in enumerate(zip(SSx, SL)):
    a_, b_ = SSx[max(0, k - 1)], SSx[min(len(SSx) - 1, k + 1)]
    tx, tz = b_[0] - a_[0], b_[1] - a_[1]
    L = math.hypot(tx, tz) or 1
    if k: run += math.dist(SSx[k - 1], (x, z))
    hw = 1.55 + .18 * math.sin(k * .37) + .1 * math.sin(k * 1.3)
    for sd in ACROSS:
        vs.append((x - tz / L * hw * sd, w + .02 - .05 * sd * sd, z + tx / L * hw * sd))
        uvl.append((3 + (sd + 1) / 2 * .999, run))
n_ = len(ACROSS)
for k in range(len(SSx) - 1):
    for q in range(n_ - 1): fs.append((k * n_ + q, k * n_ + q + 1, k * n_ + q + 1 + n_, k * n_ + q + n_))
st.poly(vs, fs, '8fd0e2', 'Stream', recalc=False, vary=0, uvl=uvl, colorfn=lambda c, b: mixc(b, hexc('e8fbff'), .35 if c.y > SL[0] - .6 else 0))
st.finish()
# the Beet Express's line (lane RL), along RLX/RLZ from just behind the dark in the bore to the buffer stop: a ballast bank
# whose toes go into the levelled ground, sleepers every 0.6 m and two rails 1.2 m apart (rail top 0.40 above the bed, as
# the Station's track), bent round the curve rather than in straight lengths
rw = Model('Railway', 'World', ao=.5, aodist=.7)
rr = random.Random(77)
k0 = int((RL_FACE - RL_DEEP - .6) * 2)
RK = range(k0, len(RL_S))


def rl_at(k, o, y):
    """o m right of the line at sample k, y above its bed."""
    return (float(RLX[k] + RL_TZ[k] * o), float(RL_BED[k] + y), float(RLZ[k] - RL_TX[k] * o))


def rl_sweep(prof, color, mat, colorfn=None):
    """A profile [(right, up), ...] (right to left over the top) swept along the line."""
    vs, fs, n = [], [], len(prof)
    for a, k in enumerate(RK):
        vs += [rl_at(k, o, y) for o, y in prof]
        if a:
            for q in range(n - 1): fs.append(((a - 1) * n + q, (a - 1) * n + q + 1, a * n + q + 1, a * n + q))
    rw.poly(vs, fs, color, mat, recalc=False, vary=0, colorfn=colorfn)


rl_sweep([(2.1, -.4), (1.4, .23), (1.05, .27), (-1.05, .27), (-1.4, .23), (-2.1, -.4)], '857d72', 'Rock',
         lambda c, b: mixc(b, hexc('5f584f'), .5 + .5 * noise.noise(Vector((c[0] * .9, c[1], c[2] * .9))) * .9))
RAILP = [(.06, 0), (.06, .015), (.015, .03), (.015, .07), (.035, .075), (.035, .1), (-.035, .1), (-.035, .075), (-.015, .07), (-.015, .03), (-.06, .015), (-.06, 0)]
for side in (-.6, .6):
    rl_sweep([(side + o, .30 + y) for o, y in RAILP[:6]], '6a5244', 'Metal')
    rl_sweep([(side + o, .30 + y) for o, y in RAILP[5:7]], 'a3abb4', 'Metal')
    rl_sweep([(side + o, .30 + y) for o, y in RAILP[6:]], '6a5244', 'Metal')
for s in np.arange(RL_S[k0] + .3, RL_S[-1] - .1, .6):
    k = int(s * 2)
    f = s * 2 - k
    x, z = RLX[k] * (1 - f) + RLX[k + 1] * f, RLZ[k] * (1 - f) + RLZ[k + 1] * f
    y = RL_BED[k] * (1 - f) + RL_BED[k + 1] * f
    yaw = math.degrees(math.atan2(RL_TX[k], RL_TZ[k])) + rr.uniform(-2.5, 2.5)
    c = mixc(hexc('6b4a2e'), hexc('4a3220'), rr.random())
    rw.box((2.05, .11, .22), c, 'Wood', (x, y + .245, z), (0, yaw, rr.uniform(-1, 1)), bevel=.02, vary=.08)
    for side in (-.6, .6):
        q = Matrix.Translation((x, y, z)) @ Euler((0, yaw * D2R, 0), 'YXZ').to_matrix().to_4x4() @ Matrix.Translation((side, .31, 0))
        rw.box((.15, .03, .24), '3f444e', 'Metal', matrix=q, bevel=.006)
rw.finish()
print('WORLD RAIL track mesh done')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'blender', 'world.blend'), compress=True)
