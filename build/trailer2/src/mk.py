"""Radio Beetsburg's marketing kit (lane MK): App Store screenshots, site stills, poster, social card, installer background
and the trailer's poster frame, all in look.py's identity (BIBLE.md section 7). look.py stays the one source of the look:
colours, fonts, grades, bug, meter, lower-third, logo, end slate. This module only adds layouts on top of it.

  uv run --with numpy --with pillow python build/trailer2/src/mk.py KEYS_DIR [what ...]

KEYS_DIR holds the 3840x2160 key-art takes filmed from build/trailer2/mk/shots/mk_town.txt and mk_late.txt with
build/trailer2/mk/film.sh (one static camera per take; PICK below says which moment of each take is used).
what: appstore site card poster installer trailerposter contact (default: all of them).
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look
from look import CYAN, MAGENTA, RED, INK, WHITE, font, text, seg, overlay, arr, img, cover, logo, grade_on, grade_off

ROOT = look.ROOT
ICONS = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Icons')
OUT = os.path.join(look.HERE, '..', 'out')
sys.path.insert(0, os.path.join(ROOT, 'app-store'))
from shots import DEVICES, TITLE   # app-store/shots.py: device folders, store kinds and sizes

# which moment (seconds) of each take is the still
PICK = {
    'K_bolt': .5, 'K_mayor': 1.0, 'K_tilly': .9, 'K_trix': 1.0, 'K_prof': .5, 'K_mother': .8, 'K_captain': 1.0, 'K_sven': 1.0,
    'K_dusty': .9, 'K_dj': 1.95, 'K_townon': .9, 'K_square': .44, 'K_dark': .9, 'K_plate': .9, 'K_stones': 1.75, 'K_zap': .56,
    'T_thunder': 1.62, 'T_tractor': 1.0, 'T_water': .7, 'T_zaphoe': 1.0, 'T_boombox': 1.0,
    'R_robots': 1.85, 'R_column': 1.3, 'R_flood': 1.5, 'R_drones': 1.55, 'M_mandrakes': .8, 'B_rise': 4.2, 'V_beetaloo': .81, 'V_below': 3.94,
}
LANDS = [('allotments', 'The Allotments'), ('prairie', 'Sugarbeet Prairie'), ('orchard', 'Wobbly Orchard'), ('bog', 'Soggy Bottom Bog'),
         ('ridge', 'Turbine Ridge'), ('beach', 'Brine Beach'), ('peaks', 'Frostbeet Peaks'), ('canyon', 'Borscht Canyon'),
         ('underroot', 'The Underroot'), ('volt', 'Volt Island'), ('cove', "Smuggler's Cove"), ('summit', 'Summit Patch')]
CAST = [('bolt', 'Bolt', 'THE CHARGING DOCK'), ('mayor', 'Mayor Puddleworth', 'TOWN HALL STEPS'), ('trix', 'Trix Volt', 'THE SUBSTATION'),
        ('tilly', 'Tilly Turnip', 'THE SHED'), ('prof', 'Prof. Kohlrabi', 'TURBINE RIDGE'), ('mother', 'Mother Mandrake', 'SOGGY BOTTOM BOG'),
        ('captain', 'Capt. Redbeard', 'BRINE BEACH'), ('sven', 'Sven Swede', 'FROSTBEET PEAKS'), ('dusty', 'Dusty Rhubarb', 'BORSCHT CANYON'),
        ('dj', 'DJ Shallot', 'VOLT ISLAND')]
KEYS = None
_cache = {}


def key(name, t=None):
    """A frame of a key-art take (3840x2160)."""
    t = PICK.get(name, .5) if t is None else t
    if (name, t) in _cache: return _cache[(name, t)]
    p = os.path.join(KEYS, name + '.mp4')
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', p, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    w, h = (3840, 2160) if len(raw) == 3840 * 2160 * 3 else (1280, 720)
    im = Image.frombytes('RGB', (w, h), raw)
    _cache[(name, t)] = im
    return im


def lift(im, k=1.0, gamma=1.0):
    """Exposure for night frames before the grade (the S-curve deepens blacks)."""
    if k == 1 and gamma == 1: return im
    return img(np.clip(arr(im) * k, 0, 1) ** gamma)


def crop_at(im, size, fx=.5, fy=.5):
    """cover() with the crop window placed at (fx, fy) of the spare room instead of the centre."""
    w, h = size; s = max(w / im.width, h / im.height)
    r = im.resize((int(im.width * s + .5), int(im.height * s + .5)), Image.LANCZOS)
    x, y = int((r.width - w) * fx), int((r.height - h) * fy)
    return r.crop((x, y, x + w, y + h))


def unit(W, H):
    """Type scale for a canvas: look.py's u = W/1920 on wide screens, a bit bigger on squarer and upright ones."""
    a = W / H
    return W / 1920 * (1.0 if a > 1.6 else 1.18 if a > 1 else 1.9)


def meter_plate(im):
    """A 59% off-black plate under look.meter, matching the bug's, so the bars read over busy stills (video has motion; stills don't)."""
    u = look.U(im); x1 = im.width - 64 * u
    return overlay(im, lambda d, L: d.rectangle((x1 - 5 * 21 * u - 14 * u, 38 * u, x1 + 14 * u, 52 * u + 96 * u + 40 * u), fill=(*INK, 150)))


def package(im, state='on', bars=5):
    """The station bug and signal meter at this canvas's type scale. look.py sizes them by width/1920, so on squarer and upright
    canvases they are drawn on a wider scratch canvas (1920 * u) holding this image's corner at 1:1, and the corners copied back."""
    W, H = im.size; u = unit(W, H); BW = int(1920 * u)
    if BW <= W + 2: return look.meter(meter_plate(look.bug(im, state)), bars)
    out = im.copy(); ch = min(H, int(230 * u))
    left = Image.new('RGB', (BW, H)); left.paste(im, (0, 0))
    left = look.bug(left, state); cw = min(W, int(520 * u))
    out.paste(left.crop((0, 0, cw, ch)), (0, 0))
    right = Image.new('RGB', (BW, H)); right.paste(im, (BW - W, 0))
    right = look.meter(meter_plate(right), bars); rw = min(W, int(230 * u))
    out.paste(right.crop((BW - rw, 0, BW, ch)), (W - rw, 0))
    return out


def headline(im, head, sub, xy=None, u=None, maxw=None, tag=None):
    """The two-line broadcast headline (look.store_shot's plate): Chakra Petch caps on an off-black plate with a magenta edge,
    a Space Mono sub-line in cyan. Shrinks the type to fit maxw. tag: a small Space Mono label above the plate."""
    W, H = im.size; u = u or unit(W, H)
    maxw = maxw or W - 2 * 64 * u
    def f(d, L):
        s = u
        while True:
            fh, fs = font('display', 92 * s), font('mono', 34 * s)
            hw = text(d, (0, -999), head, fh, (0, 0, 0, 0), track=.04); sw = d.textlength(sub, font=fs)
            w = max(hw, sw) + 70 * s
            if w <= maxw or s < u * .5: break
            s *= .96
        x, y = xy if xy else (64 * u, H - 300 * u)
        y = y + (210 * u - 210 * s)  # keep the plate's bottom where it was when the type shrinks
        if tag:
            ft = font('display', 24 * s); tw = text(d, (0, -999), tag, ft, (0, 0, 0, 0), track=.14)
            d.rectangle((x, y - 40 * s, x + tw + 28 * s, y), fill=(*MAGENTA, 255))
            text(d, (x + 14 * s, y - 20 * s), tag, ft, (*WHITE, 255), track=.14, anchor='lm')
        d.rectangle((x, y, x + w, y + 210 * s), fill=(*INK, 222))
        d.rectangle((x, y, x + 10 * s, y + 210 * s), fill=(*MAGENTA, 255))
        text(d, (x + 36 * s, y + 24 * s), head, fh, (*WHITE, 255), track=.04)
        d.text((x + 36 * s, y + 140 * s), sub, font=fs, fill=(*CYAN, 255))
    return overlay(im, f)


def chip(im, xy, label, u, anchor='ra', col=CYAN):
    """A small Space Mono readout on an off-black chip, e.g. TOOL 14/20 · WATER CANNON."""
    def f(d, L):
        fo = font('monob', 24 * u); w = d.textlength(label, font=fo)
        x = xy[0] - (w + 28 * u if anchor[0] == 'r' else 0); y = xy[1]
        d.rectangle((x, y, x + w + 28 * u, y + 44 * u), fill=(*INK, 200))
        d.rectangle((x, y + 40 * u, x + w + 28 * u, y + 44 * u), fill=(*col, 255))
        d.text((x + 14 * u, y + 22 * u), label, font=fo, fill=(*WHITE, 255), anchor='lm')
    return overlay(im, f)


def scan_bg(size):
    """An off-black studio backdrop with faint scanlines, for the monitor walls."""
    W, H = size; bg = Image.new('RGB', size, INK); d = ImageDraw.Draw(bg)
    step = max(3, int(W / 640))
    for y in range(0, H, step): d.line((0, y, W, y), fill=(16, 15, 26))
    a = arr(bg); a = look.vignette(a + np.array([.0, .02, .05]) * np.linspace(1, 0, H)[:, None, None] * .6, .3)
    return img(a)


def monitor(frame, w, h, label=None, num=None, u=1.0, live=None, grade=True):
    """One monitor on a wall: the frame (graded on), a cyan bezel line, a number readout and a Space Mono label strip."""
    f = cover(frame, (w, h))
    if grade: f = grade_on(f)
    f = img(look.scanlines(arr(f), w / 1920, .08))
    out = Image.new('RGBA', (w, h)); out.paste(f, (0, 0))
    d = ImageDraw.Draw(out)
    lh = int(46 * u)
    if label:
        d.rectangle((0, h - lh, w, h), fill=(*INK, 215))
        d.rectangle((0, h - lh, int(6 * u), h), fill=(*CYAN, 255))
        fo = font('monob', 25 * u)
        while d.textlength(label, font=fo) > w - (num and 110 or 30) * u and fo.size > 8: fo = font('monob', fo.size - 1)
        d.text((16 * u, h - lh / 2), label, font=fo, fill=(*WHITE, 255), anchor='lm')
    if num:
        seg(d, (w - 14 * u, h - lh + 6 * u), num, 32 * u, CYAN, anchor='ra')
    if live:
        ft = font('display', 22 * u); tw = text(d, (0, -999), live, ft, (0, 0, 0, 0), track=.14)
        d.rectangle((0, 0, tw + 24 * u, 36 * u), fill=(*MAGENTA, 255))
        text(d, (12 * u, 18 * u), live, ft, (*WHITE, 255), track=.14, anchor='lm')
    d.rectangle((0, 0, w - 1, h - 1), outline=(*CYAN, 140), width=max(1, int(2 * u)))
    return out


def wall(canvas, frames, box, cols, gap, u, labels=(), nums=(), lives=(), aspect=16 / 9, fill=False):
    """Monitors in a grid filling box (x0, y0, x1, y1), centred. fill: squarer monitors (down to 4:3) to use the box's height."""
    x0, y0, x1, y1 = box; n = len(frames); rows = (n + cols - 1) // cols
    w = (x1 - x0 - gap * (cols - 1)) / cols; h = w / aspect
    if fill: h = min(w * 3 / 4, max(h, (y1 - y0 - gap * (rows - 1)) / rows))
    if h * rows + gap * (rows - 1) > y1 - y0:
        h = (y1 - y0 - gap * (rows - 1)) / rows; w = h * aspect
    tw, th = w * cols + gap * (cols - 1), h * rows + gap * (rows - 1)
    ox, oy = x0 + (x1 - x0 - tw) / 2, y0 + (y1 - y0 - th) / 2
    out = canvas.convert('RGBA')
    for i, fr in enumerate(frames):
        r, c = divmod(i, cols)
        short = (n - r * cols) if (r + 1) * cols > n else cols   # a short last row sits in the middle
        sx = ox + (cols - short) * (w + gap) / 2
        m = monitor(fr, int(w), int(h), labels[i] if labels else None, nums[i] if nums else None, u, lives[i] if lives else None)
        out.alpha_composite(m, (int(sx + c * (w + gap)), int(oy + r * (h + gap))))
    return out.convert('RGB'), (ox, oy, ox + tw, oy + th)


# ------------------------------------------------------------------ the App Store
def shot_frame(name, size, fx=.5, fy=.5, k=1.0, gamma=1.0):
    return grade_on(crop_at(lift(key(name), k, gamma), size, fx, fy))


def store(view, W, H):
    u = unit(W, H); upright = H > W
    if view == 'power':      # 01: the Beetaloo powered up at night, from the Storm Bridge
        im = package(shot_frame('V_beetaloo', (W, H), .5, .3, 1.12), 'on', 5)
        im = chip(im, (W - 64 * u, 222 * u), 'LIVE · VOLT ISLAND', u)
        return headline(im, 'BRING THE POWER BACK.', 'Bolt says it is usually on.')
    if view == 'tools':      # 02: the Water Cannon in use: tool and jet whole, beets in the air, the lighthouse and the sea
        im = package(shot_frame('T_water', (W, H), .62, .4), 'on', 5)
        im = chip(im, (W - 64 * u, 222 * u), 'TOOL 14/20 · WATER CANNON', u)
        return headline(im, 'TWENTY TOOLS.', 'Beets float up. Bolt stays indoors.', maxw=W * .56)   # clear of the cannon
    if view == 'robots':     # 03: a crew of robots and drones at work
        im = package(shot_frame('R_robots', (W, H), .5, .55), 'on', 5)
        im = chip(im, (W - 64 * u, 222 * u), 'PLUCKERS · COLLECTORS · HAULERS · DRONES', u)
        return headline(im, 'ROBOTS. DRONES.', 'Some of them owe Bolt money.')
    if view == 'lands':      # 04: a monitor wall of all twelve lands
        im = package(scan_bg((W, H)), 'on', 5)
        cols = 6 if W / H > 1.9 else 4
        top = 236 * u; bottom = H - 330 * u
        frames = [grade_on(key('L_' + a), .0) for a, _ in LANDS]
        im, b = wall(im, frames, (64 * u, top, W - 64 * u, bottom), cols, 16 * u, u * .8,
                     labels=[n.upper() for _, n in LANDS], nums=[f'{i + 1:02d}' for i in range(12)])
        im = headline(im, 'TWELVE LANDS.', '256,088 beets. Bolt counted them. Twice.', xy=(64 * u, H - 290 * u), maxw=W * .55)
        def total(d, L):   # the beet count as a readout, bottom right
            px = (118 if W / H > 1.6 else 92) * u; x1 = W - 64 * u; y = H - 290 * u + 20 * u
            seg(d, (x1, y), '256,088', px, CYAN, anchor='ra')
            d.text((x1, y + px * 1.16), 'BEETS IN THE GROUND · RECOUNTED', font=font('monob', 26 * u), fill=(*WHITE, 255), anchor='ra')
        return overlay(im, total)
    if view == 'cast':       # 05 (upright): ten neighbours, each live from home
        cols = 2 if H / W > 1.8 else 3
        uu = W / 1080 * (.9 if cols == 2 else .62)
        im = package(scan_bg((W, H)), 'on', 5)
        hy = 200 * u + 56 * uu * 1.05          # the plate starts under the bug, its LIVE FROM tag above it
        top = hy + 210 * uu * 1.05 + 48 * uu; bottom = H - 64 * uu
        im, b = wall(im, [key('K_' + c) for c, _, _ in CAST], (48 * uu, top, W - 48 * uu, bottom), cols, 14 * uu, uu * .62,
                     labels=[n.upper() for _, n, _ in CAST], lives=['LIVE'] * 10, fill=True)
        return headline(im, 'TEN NEIGHBOURS.', 'All of them have opinions.', xy=(48 * uu, hy), u=uu * 1.05, maxw=W - 96 * uu,
                        tag='LIVE FROM BEETSBURG')
    raise KeyError(view)


def title_card(W, H):
    """The Duo's inner screen: the end-slate layout without a price: logo, beet-red rule, the ON AIR box with the numbers,
    Bolt on the studio monitor."""
    u = unit(W, H)
    bg = crop_at(key('K_plate'), (W, H)).filter(ImageFilter.GaussianBlur(5 * u))
    a = arr(grade_on(bg)) * .5
    xs = np.linspace(0, 1, W)[None, :, None]
    a = a * (.4 + .6 * np.clip((xs - .1) / .6, 0, 1)) + np.array(INK) / 255 * (1 - np.clip((xs - .1) / .6, 0, 1)) * .6
    out = package(img(a), 'on', 5).convert('RGBA')
    L = logo(W * .44); x = int(96 * u); y = int(250 * u)
    out.alpha_composite(L, (x, y))
    d = ImageDraw.Draw(out)
    y += L.height + 30 * u
    d.rectangle((x, y, x + L.width, y + 8 * u), fill=(*RED, 255))
    y += 64 * u
    bw, bh = L.width, 270 * u
    d.rectangle((x, y, x + bw, y + bh), outline=(*MAGENTA, 255), width=int(6 * u), fill=(*INK, 200))
    d.rounded_rectangle((x + 24 * u, y - 22 * u, x + 190 * u, y + 22 * u), 6 * u, fill=(*MAGENTA, 255))
    d.ellipse((x + 38 * u, y - 7 * u, x + 52 * u, y + 7 * u), fill=(*WHITE, 255))
    d.text((x + 62 * u, y), 'ON AIR', font=font('display', 28 * u), fill=(*WHITE, 255), anchor='lm')
    fo = font('display', 76 * u)
    while text(d, (0, -999), '12 LANDS · 20 TOOLS', fo, (0, 0, 0, 0), track=.04) > bw - 80 * u: fo = font('display', fo.size - 2)
    text(d, (x + 36 * u, y + 46 * u), '12 LANDS · 20 TOOLS', fo, (*WHITE, 255), track=.04)
    ry = y + 150 * u
    def readout(dd, LL):   # through look.overlay, so the unlit segments stay ghosts
        w = seg(dd, (x + 40 * u, ry), '256,088', 72 * u, CYAN)
        dd.text((x + 40 * u + w + 26 * u, ry + 72 * u), 'BEETS', font=font('monob', 30 * u), fill=(*CYAN, 255), anchor='ls')
    # Bolt on the studio monitor
    iw = int(W * .38); ih = int(iw * 9 / 16); ix, iy = W - iw - int(96 * u), int(H * .5 - ih / 2)
    mon = look.bug(grade_on(cover(key('K_bolt'), (iw, ih))), 'on')
    mon = img(look.scanlines(arr(mon), iw / 1920, .1))
    d.rectangle((ix - 12 * u, iy - 12 * u, ix + iw + 12 * u, iy + ih + 12 * u), fill=(*INK, 255), outline=(*CYAN, 255), width=int(3 * u))
    out.paste(mon, (ix, iy))
    d.text((ix, iy + ih + 30 * u), 'THIS IS RADIO BEETSBURG · 88.8 FM', font=font('monob', 26 * u), fill=(*CYAN, 255))
    return overlay(out.convert('RGB'), readout)


VIEWS = [(1, 'power'), (2, 'tools'), (3, 'robots'), (4, 'lands'), (5, 'cast')]


def appstore():
    base = os.path.join(ROOT, 'app-store')
    man = {}
    for d, kind, w, h, _ in DEVICES:
        folder = os.path.join(base, 'screenshots', d); os.makedirs(folder, exist_ok=True)
        for f in os.listdir(folder):
            if f.endswith('.jpg'): os.remove(os.path.join(folder, f))
        for num, v in VIEWS:
            W, H = (h, w) if v == 'cast' else (w, h)
            im = store(v, W, H)
            rel = f'screenshots/{d}/{num:02d}-{d}-{v}.jpg'
            im.save(os.path.join(base, rel), quality=90, subsampling=0, optimize=True)
            man.setdefault(kind, []).append(dict(file=rel, width=W, height=H)); print(rel, im.size)
    d, kind, w, h, _ = TITLE
    folder = os.path.join(base, 'screenshots', d); os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        if f.endswith('.jpg'): os.remove(os.path.join(folder, f))
    rel = f'screenshots/{d}/06-{d}-title.jpg'
    title_card(w, h).save(os.path.join(base, rel), quality=90, subsampling=0, optimize=True)
    man.setdefault(kind, []).append(dict(file=rel, width=w, height=h)); print(rel)
    order = [k for _, k, *_ in DEVICES]
    man = {k: sorted(man[k], key=lambda e: e['file'].split('/')[-1]) for k in order if k in man}
    with open(os.path.join(base, 'screenshot-manifest.json'), 'w') as f:
        json.dump(man, f, indent=2); f.write('\n')


# ------------------------------------------------------------------ the site's stills, card, poster
def save_webp(im, path, q, width=None):
    if width and im.width != width: im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(path, 'WEBP', quality=q, method=6)


def site_stills():
    """The 13 area stills, the 3 story stills, the press shots: graded on (story chapters 1-2 off), clean of graphics."""
    site = os.path.join(ROOT, 'site')
    shots, press = os.path.join(site, 'media', 'shots'), os.path.join(site, 'press', 'shots')
    plan = {f'a_{a}': ('L_' + a, 'on', 1.0) for a, _ in LANDS}
    plan.update({'a_town': ('K_townon', 'on', 1.25), 'z_storm': ('K_zap', 'off', 1.0), 'z_beetaloo': ('K_dark', 'off', 1.25),
                 'z_stones': ('K_stones', 'on', 1.15)})
    # the press kit / gallery gets the hero compositions too (and keeps the old names so its links stay put)
    extra = {'g_power': ('V_beetaloo', 'on', 1.12), 'g_water': ('T_water', 'on', 1.0), 'g_robots': ('R_robots', 'on', 1.0),
             'g_bridge': ('B_rise', 'on', 1.0), 'g_mandrakes': ('M_mandrakes', 'on', 1.0)}
    made = {}
    for name, (src, g, k) in {**plan, **extra}.items():
        f = lift(key(src), k).resize((1920, 1080), Image.LANCZOS)
        f = grade_on(f, .85) if g == 'on' else grade_off(f, .75, seed=3)
        save_webp(f, os.path.join(shots, name + '.webp'), 78, 1280)
        save_webp(f, os.path.join(shots, name + '-s.webp'), 70, 480)
        f.save(os.path.join(press, name + '.jpg'), quality=86, optimize=True)
        made[name] = f; print('still', name)
    return made


def card():
    """site/img/card.jpg, 1200x630: the end slate cut down to the card: logo, rule, ON AIR / OUT NOW / FREE, platforms."""
    W, H = 1200, 630; u = W / 1920 * 1.25
    bg = crop_at(key('K_plate'), (W, H), .5, .6).filter(ImageFilter.GaussianBlur(4))
    a = arr(grade_on(bg)) * .55
    xs = np.linspace(0, 1, W)[None, :, None]
    a = a * (.35 + .65 * np.clip((xs - .2) / .6, 0, 1)) + np.array(INK) / 255 * (1 - np.clip((xs - .2) / .6, 0, 1)) * .55
    im = img(a).convert('RGBA')
    # Bolt's monitor on the right, half off the frame
    iw = int(W * .44); ih = int(iw * 9 / 16); ix, iy = W - iw - int(40 * u), int(64 * u)
    mon = look.bug(grade_on(cover(key('K_bolt'), (iw, ih))), 'on')
    d = ImageDraw.Draw(im)
    d.rectangle((ix - 6, iy - 6, ix + iw + 6, iy + ih + 6), fill=(*INK, 255), outline=(*CYAN, 255), width=2)
    im.paste(img(look.scanlines(arr(mon), iw / 1920, .1)), (ix, iy))
    d.text((ix, iy + ih + 16), 'SIGNING OFF · BOLT, RADIO BEETSBURG', font=font('monob', 15), fill=(*CYAN, 255))
    L = logo(W * .43); x = int(56 * u)
    im.alpha_composite(L, (x, int(30 * u)))
    y = 30 * u + L.height + 12 * u
    d.rectangle((x, y, x + L.width, y + 6 * u), fill=(*RED, 255))
    y += 36 * u
    bw, bh = 520 * u, 200 * u
    d.rectangle((x, y, x + bw, y + bh), outline=(*MAGENTA, 255), width=int(5 * u), fill=(*INK, 210))
    d.rounded_rectangle((x + 20 * u, y - 18 * u, x + 160 * u, y + 18 * u), 5 * u, fill=(*MAGENTA, 255))
    d.ellipse((x + 32 * u, y - 6 * u, x + 44 * u, y + 6 * u), fill=(*WHITE, 255))
    d.text((x + 52 * u, y), 'ON AIR', font=font('display', 24 * u), fill=(*WHITE, 255), anchor='lm')
    text(d, (x + 30 * u, y + 34 * u), 'OUT NOW', font('display', 92 * u), (*WHITE, 255), track=.04)
    text(d, (x + 33 * u, y + 136 * u), 'FREE', font('display', 50 * u), (*CYAN, 255), track=.3)
    d.text((x + bw + 34 * u, y + bh - 70 * u), look.PLATFORMS, font=font('monob', 21 * u), fill=(*WHITE, 255))
    d.text((x + bw + 34 * u, y + bh - 34 * u), look.URL, font=font('mono', 19 * u), fill=(*CYAN, 255))
    return im.convert('RGB')


def poster():
    """build/trailer2/out/poster.jpg, 2560x1440: look.end_slate over the blue-hour plate with Bolt signing off."""
    return look.end_slate(key('K_plate'), key('K_bolt'), (2560, 1440))


def trailer_poster():
    """site/media/trailer.webp: the trailer's own logo lock (BIBLE 4.6) over the darkened end plate, with the package."""
    plate = img(arr(grade_on(key('K_plate').resize((1920, 1080), Image.LANCZOS))) * .42)
    im = look.meter(look.bug(look.logo_tune(plate, 1), 'on'), 5)
    return look.caption(im, 'THIS IS RADIO BEETSBURG. PLEASE STAND BY.')


def installer_bg():
    """art/installer_bg.jpg, 1360x860 (the installer window's 680x430 at 2x, so ImageOps.fit crops nothing): Beetsburg with its
    power on at blue hour. macos/installer.py puts the logo top-centre and its panel over everything below y = 151/430, so the
    package sits in the top corners only."""
    f = grade_on(crop_at(lift(key('K_plate'), 1.1), (1360, 860), .5, .35))
    f = img(look.scanlines(arr(f), 1360 / 1920, .1))
    return look.meter(look.bug(f, 'on'), 5)


def contact(made):
    """build/trailer2/mk_contact.jpg: every App Store shot (the iPhone 6.9" set, the iPad 13" set, the Duo title) and every
    site still / card / poster."""
    base = os.path.join(ROOT, 'app-store', 'screenshots')
    rows = []
    for d in ('iphone-18-pro-max', 'ipad-pro-13', 'duo-outer'):
        rows.append((d, [os.path.join(base, d, f) for f in sorted(os.listdir(os.path.join(base, d)))]))
    rows.append(('duo-inner + card + poster + installer + trailer poster', [os.path.join(base, 'duo-inner', '06-duo-inner-title.jpg'),
                 os.path.join(ROOT, 'site', 'img', 'card.jpg'), os.path.join(OUT, 'poster.jpg'), os.path.join(ROOT, 'art', 'installer_bg.jpg'),
                 os.path.join(ROOT, 'site', 'media', 'trailer.webp')]))
    names = sorted(made)
    for i in range(0, len(names), 6):
        rows.append(('site stills: ' + ' '.join(names[i:i + 6]), [os.path.join(ROOT, 'site', 'media', 'shots', n + '.webp') for n in names[i:i + 6]]))
    H = 300; pad = 12; lab = 34
    built = []
    for title, files in rows:
        ims = [Image.open(f).convert('RGB') for f in files if os.path.exists(f)]
        ims = [i.resize((int(i.width * H / i.height), H), Image.LANCZOS) for i in ims]
        built.append((title, ims))
    Wt = max(sum(i.width + pad for i in ims) + pad for _, ims in built)
    sheet = Image.new('RGB', (Wt, len(built) * (H + lab + pad) + 80), INK); d = ImageDraw.Draw(sheet)
    d.text((pad, 18), 'RADIO BEETSBURG · MARKETING KIT (LANE MK)', font=font('display', 40), fill=CYAN)
    y = 80
    for title, ims in built:
        d.text((pad, y + 4), title.upper(), font=font('monob', 20), fill=WHITE)
        x = pad
        for i in ims: sheet.paste(i, (x, y + lab)); x += i.width + pad
        y += H + lab + pad
    p = os.path.join(look.HERE, '..', 'mk_contact.jpg'); sheet.save(p, quality=86); print(p, sheet.size)


def main():
    global KEYS
    KEYS = sys.argv[1]
    what = sys.argv[2:] or ['appstore', 'site', 'card', 'poster', 'installer', 'trailerposter', 'contact']
    os.makedirs(OUT, exist_ok=True)
    made = {}
    if 'appstore' in what: appstore()
    if 'site' in what or 'contact' in what: made = site_stills() if 'site' in what else {n[:-5]: None for n in os.listdir(os.path.join(ROOT, 'site', 'media', 'shots')) if n.endswith('.webp') and not n.endswith('-s.webp')}
    if 'card' in what: card().save(os.path.join(ROOT, 'site', 'img', 'card.jpg'), quality=86, optimize=True); print('card')
    if 'poster' in what: poster().save(os.path.join(OUT, 'poster.jpg'), quality=90, optimize=True); print('poster')
    if 'installer' in what: installer_bg().save(os.path.join(ROOT, 'art', 'installer_bg.jpg'), quality=90, optimize=True); print('installer')
    if 'trailerposter' in what: save_webp(trailer_poster(), os.path.join(ROOT, 'site', 'media', 'trailer.webp'), 80, 1600); print('trailer poster')
    if 'contact' in what: contact(made)


if __name__ == '__main__':
    main()
