"""Radio Beetsburg's look, as code (lane TR2-A): grades, the broadcast package, transitions, the logo reveal and the end slate.

  uv run --with numpy --with pillow python build/trailer2/src/look.py STILLS_DIR [DRAFT_CLIPS_DIR]   # renders build/trailer2/lookdev/*.jpg from real game frames

STILLS_DIR holds 1920x1080 frames named <shot>_<percent>.jpg (from `film.sh <list> look`); DRAFT_CLIPS_DIR the 720p draft
clips (for shots not filmed at 1080p). Everything is drawn at any size: U = width / 1920, so the same calls make the 4K
edit's graphics in stage 2 (an edit.py imports grade_off, grade_on, bug, meter, lower_third, caption, glitch, crt, ...).
BIBLE.md section 4 is the spec; colours and fonts below are the only ones the trailer uses.
"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
FONTS = os.path.join(HERE, '..', 'fonts')
OUT = os.path.join(HERE, '..', 'lookdev')
LOGO = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Icons', 'logo.png')

CYAN, MAGENTA, RED, INK, WHITE, AMBER = (34, 230, 255), (255, 43, 214), (194, 35, 63), (11, 10, 18), (242, 247, 255), (255, 176, 32)
FREQ = '88.8'
URL = 'nearbycoder.github.io/quadrillion-beets-2'
PLATFORMS = 'WINDOWS · MACOS · LINUX · WEB BROWSER'


def font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, {'display': 'ChakraPetch-Bold.ttf', 'semi': 'ChakraPetch-SemiBold.ttf', 'med': 'ChakraPetch-Medium.ttf',
                                                   'mono': 'SpaceMono-Regular.ttf', 'monob': 'SpaceMono-Bold.ttf', 'seg7': 'DSEG7Classic-Bold.ttf',
                                                   'seg14': 'DSEG14Classic-Bold.ttf'}[name]), max(6, int(px)))


def U(im): return im.width / 1920


# ------------------------------------------------------------------ pixels
def arr(im): return np.asarray(im.convert('RGB'), np.float32) / 255
def img(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def lum(a): return a[..., 0] * .2126 + a[..., 1] * .7152 + a[..., 2] * .0722


def saturate(a, s):
    l = lum(a)[..., None]
    return l + (a - l) * s


def shift(ch, dx):
    return np.roll(ch, int(round(dx)), axis=1)


def scanlines(a, u, depth):
    period = max(2, int(round(3 * u)))
    rows = (np.arange(a.shape[0]) % period) < max(1, period // 3)
    a = a.copy(); a[rows] *= 1 - depth
    return a


def vignette(a, k):
    h, w = a.shape[:2]
    y, x = np.ogrid[-1:1:h * 1j, -1:1:w * 1j]
    return a * (1 - k * np.clip((x * x * .8 + y * y) - .25, 0, 1.5))[..., None]


def grade_off(im, amt=1.0, seed=0, flicker=0.0, grain=.022, grain_px=1.0, sat=.35, gain=.86, floor=.045, vig=.55, cold=0.0, rim=0.0, gamma=1.0):
    """No signal: 35% saturation, a cold lift in the shadows and a green-cyan cast in the mids, low contrast on an off-black
    floor, scanlines, grain, a 1 px chroma offset and monitor corner falloff. amt blends from the plain frame.
    grain / grain_px: the noise's strength and its grain size in 1080p pixels (TR2-B: the edit uses a softer, larger grain,
    .015 at 1.5 px, which reads the same on screen but leaves bits for the picture when encoded; the defaults are unchanged).
    TR2-C (all optional, the defaults are the old look): sat, gain and floor (the off-black lift), vig (corner falloff);
    cold tints the mids moonlit blue; rim lifts the highlights (moonlight edges, lit windows) so silhouettes read; gamma
    under 1 opens the mid-tones (a dark frame that still reads on a phone)."""
    a0 = arr(im); u = U(im)
    a = saturate(a0, sat)
    l = lum(a)[..., None]
    a = a + np.array([.0, .025, .06]) * (1 - l) ** 2 + np.array([-.02, .015, .02]) * (4 * l * (1 - l))
    if cold: a = a * (1 + cold * np.array([-.16, -.03, .14]) * (4 * l * (1 - l)))
    if rim: a = a + rim * np.clip(l - .35, 0, 1) ** 1.5 * np.array([.85, .95, 1.1])
    if gamma != 1.0: a = np.clip(a, 0, None) ** gamma
    a = floor + gain * a * (1 + flicker)
    a[..., 0] = shift(a[..., 0], -1.2 * u); a[..., 2] = shift(a[..., 2], 1.2 * u)
    a = scanlines(a, u, .18)
    if grain_px <= 1.0:
        a += np.random.default_rng(seed).normal(0, grain, a.shape[:2])[..., None]
    else:
        h, w = a.shape[:2]; c = grain_px * u
        g = np.random.default_rng(seed).normal(0, grain, (max(1, int(round(h / c))), max(1, int(round(w / c))))).astype(np.float32)
        a += np.asarray(Image.fromarray(g, 'F').resize((w, h), Image.BILINEAR))[..., None]
    a = vignette(a, vig)
    return img(a0 * (1 - amt) + a * amt)


def grade_on(im, amt=1.0, sat=1.22, warm=1.0, bloom=.42, lift=0.0, thresh=.62, black=0.0):
    """Full signal: 120% saturation, warm amber highs and magenta-red mids, an S-curve with deep blacks, bloom on the lights.
    TR2-C (optional, the defaults are the old look): sat, warm (the amber/magenta push), bloom (its strength), thresh (where
    it starts), lift (exposure in stops before the curve: the power-on is the brightest moment of the film), black (a black
    point pulled down, which takes the haze off a golden-hour frame)."""
    a0 = arr(im)
    a = a0 * 2 ** lift if lift else a0
    if black: a = np.clip((a - black) / (1 - black), 0, None)
    a = saturate(a, sat)
    l = lum(a)[..., None]
    a = a * (1 + warm * np.array([.06, .0, -.07]) * l) + warm * np.array([.025, -.01, .015]) * (4 * l * (1 - l))
    a = np.clip(a, 0, 1); a = a * a * (3 - 2 * a) * .35 + a * .65   # gentle S
    hi = img(np.clip((a - thresh) * 2.4, 0, 1)).filter(ImageFilter.GaussianBlur(22 * U(im)))
    a = 1 - (1 - a) * (1 - arr(hi) * bloom)   # screen the bloom
    return img(a0 * (1 - amt) + vignette(a, .25) * amt)


# ------------------------------------------------------------------ type
def text(d, xy, s, f, fill, track=0.0, anchor='la'):
    """Text with tracking (in font px * track). Returns the width drawn."""
    if not track:
        d.text(xy, s, font=f, fill=fill, anchor=anchor); return d.textlength(s, font=f)
    w = sum(d.textlength(c, font=f) for c in s) + track * f.size * (len(s) - 1)
    x = xy[0] - (w if anchor[0] == 'r' else w / 2 if anchor[0] == 'm' else 0)
    for c in s:
        d.text((x, xy[1]), c, font=f, fill=fill, anchor='l' + anchor[1]); x += d.textlength(c, font=f) + track * f.size
    return w


def overlay(base, draw_fn):
    """Draw on a transparent layer (so alpha fills blend) and composite."""
    layer = Image.new('RGBA', base.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), layer)
    out = base.convert('RGBA'); out.alpha_composite(layer)
    return out.convert('RGB')


def seg(d, xy, s, px, col, ghost='8', anchor='la', face='seg7'):
    """A 7- (or 14-) segment readout with its unlit segments showing at 12%."""
    f = font(face, px)
    if ',' in s:   # DSEG has no comma: draw the groups with a gap and a slanted tick between them
        parts = s.split(','); gap = px * .42
        ws = [d.textlength(''.join(c if c in '.: ' else ghost for c in p), font=f) for p in parts]
        total = sum(ws) + gap * (len(parts) - 1)
        x = xy[0] - (total if anchor[0] == 'r' else total / 2 if anchor[0] == 'm' else 0)
        for i, (p, w) in enumerate(zip(parts, ws)):
            seg(d, (x, xy[1]), p, px, col, ghost, 'l' + anchor[1], face)
            x += w
            if i < len(parts) - 1:
                b = xy[1] + px * .86; t = px * .08
                d.polygon([(x + gap * .35, b - t), (x + gap * .35 + t, b - t), (x + gap * .35, b + t * 2.2), (x + gap * .35 - t, b + t * 2.2)], fill=(*col, 255))
                x += gap
        return total
    g = ''.join(c if c in '.: ' else ghost for c in s)
    d.text(xy, g, font=f, fill=(*col, 30), anchor=anchor)
    d.text(xy, s, font=f, fill=(*col, 255), anchor=anchor)
    return d.textlength(g, font=f)


# ------------------------------------------------------------------ the broadcast package
def bug(im, state='on', freq=FREQ):
    """Station bug, top-left: RADIO BEETSBURG, the frequency readout (dead: --.-), FM, and ON AIR from the drop on."""
    u = U(im)
    def f(d, L):
        x, y = 64 * u, 52 * u
        d.rectangle((x - 14 * u, y - 10 * u, x + 420 * u, y + 108 * u), fill=(*INK, 150))
        d.rectangle((x - 14 * u, y - 10 * u, x - 8 * u, y + 108 * u), fill=(*CYAN, 255))
        text(d, (x + 4 * u, y), 'RADIO BEETSBURG', font('display', 30 * u), (*WHITE, 255), track=.12)
        w = seg(d, (x + 4 * u, y + 44 * u), '--.-' if state == 'dead' else freq, 44 * u, CYAN)
        d.text((x + 14 * u + w, y + 66 * u), 'FM', font=font('monob', 18 * u), fill=(*CYAN, 255))
        if state == 'on':
            px, py = x + 60 * u + w, y + 50 * u
            d.rounded_rectangle((px, py, px + 132 * u, py + 40 * u), 6 * u, fill=(*MAGENTA, 255))
            d.ellipse((px + 12 * u, py + 14 * u, px + 24 * u, py + 26 * u), fill=(*WHITE, 255))
            d.text((px + 34 * u, py + 20 * u), 'ON AIR', font=font('display', 24 * u), fill=(*WHITE, 255), anchor='lm')
        elif state == 'dead':
            d.text((x + 60 * u + w, y + 70 * u), 'NO SIGNAL', font=font('monob', 20 * u), fill=(*WHITE, 200), anchor='lm')
    return overlay(im, f)


def meter(im, bars=5, label='SIG'):
    """Signal meter, top-right: five rising bars, lit in cyan."""
    u = U(im)
    def f(d, L):
        x1, y1 = im.width - 64 * u, 52 * u + 96 * u
        bw, gap = 14 * u, 7 * u
        for i in range(5):
            h = (24 + 16 * i) * u; x = x1 - (5 - i) * (bw + gap)
            d.rectangle((x, y1 - h, x + bw, y1), fill=(*CYAN, 255) if i < bars else (*WHITE, 40))
        d.text((x1 - 5 * (bw + gap), y1 + 10 * u), label, font=font('seg14', 16 * u), fill=(*CYAN, 220))
        seg(d, (x1, y1 + 8 * u), f'{bars * 20:3d}', 18 * u, CYAN, anchor='ra')
    return overlay(im, f)


def caption(im, s, xy=None):
    """The caption band: Space Mono on a 70% off-black band, bottom centre (TR2-C: or centred on xy, optional)."""
    u = U(im)
    def f(d, L):
        fo = font('mono', 34 * u)
        w = d.textlength(s, font=fo)
        cx, y = xy or (im.width / 2, im.height - 92 * u)
        d.rectangle((cx - w / 2 - 22 * u, y - 30 * u, cx + w / 2 + 22 * u, y + 30 * u), fill=(*INK, 178))
        d.text((cx, y), s, font=fo, fill=(*WHITE, 255), anchor='mm')
    return overlay(im, f)


def lower_third(im, name, where, tc='LIVE · 03:12:44', wipe=1.0):
    """LIVE FROM tab (magenta), location bar (cyan), name plate (off-black), a cyan rule that wipes in left to right."""
    u = U(im)
    def f(d, L):
        x, y = 64 * u, im.height - 330 * u
        fn, fl = font('semi', 54 * u), font('monob', 24 * u)
        tab = 'LIVE FROM'
        tw = text(d, (0, -999), tab, font('display', 24 * u), (0, 0, 0, 0), track=.14)
        d.rectangle((x, y, x + tw + 28 * u, y + 40 * u), fill=(*MAGENTA, 255))
        text(d, (x + 14 * u, y + 20 * u), tab, font('display', 24 * u), (*WHITE, 255), track=.14, anchor='lm')
        lw = d.textlength(where, font=fl)
        d.rectangle((x + tw + 28 * u, y, x + tw + 56 * u + lw, y + 40 * u), fill=(*CYAN, 255))
        d.text((x + tw + 42 * u, y + 20 * u), where, font=fl, fill=(*INK, 255), anchor='lm')
        nw = max(d.textlength(name, font=fn) + 56 * u, tw + 56 * u + lw)
        d.rectangle((x, y + 40 * u, x + nw, y + 124 * u), fill=(*INK, 220))
        d.text((x + 24 * u, y + 82 * u), name, font=fn, fill=(*WHITE, 255), anchor='lm')
        d.rectangle((x, y + 124 * u, x + nw * wipe, y + 130 * u), fill=(*CYAN, 255))
        d.text((x + nw, y + 138 * u), tc, font=font('mono', 20 * u), fill=(*CYAN, 230), anchor='ra')
    return overlay(im, f)


def counter(im, value, label, xy=None, px=120):
    """A DSEG readout with ghost segments and a Space Mono label, e.g. 256,088 BEETS."""
    u = U(im)
    def f(d, L):
        x, y = xy or (64 * u, im.height - 380 * u)
        w = seg(d, (x, y), value, px * u, CYAN)
        d.text((x, y + px * u * 1.12), label, font=font('monob', 28 * u), fill=(*WHITE, 255))
    return overlay(im, f)


def hazard_band(im, title='POWER SURGE', sub='SURGE'):
    """The only amber in the film: a hazard band across the middle with a warning triangle and a segment ticker."""
    u = U(im)
    def f(d, L):
        h = 230 * u; y0 = im.height / 2 - h / 2
        d.rectangle((0, y0, im.width, y0 + h), fill=(*AMBER, 240))
        for k in range(-4, int(im.width / (60 * u)) + 4):   # stripes on the band's edges
            x = k * 60 * u
            for yy in (y0, y0 + h - 22 * u):
                d.polygon([(x, yy), (x + 30 * u, yy), (x + 52 * u, yy + 22 * u), (x + 22 * u, yy + 22 * u)], fill=(*INK, 255))
        cx, cy = im.width / 2, y0 + h / 2 - 8 * u
        fo = font('display', 120 * u)
        tw = text(d, (0, -999), title, fo, (0, 0, 0, 0), track=.06)
        tx = cx - (tw + 150 * u) / 2
        s = 100 * u; d.polygon([(tx + s / 2, cy - s / 2), (tx + s, cy + s / 2), (tx, cy + s / 2)], fill=(*INK, 255))
        d.polygon([(tx + s / 2, cy - s / 2 + 22 * u), (tx + s - 18 * u, cy + s / 2 - 10 * u), (tx + 18 * u, cy + s / 2 - 10 * u)], fill=(*AMBER, 255))
        d.rectangle((tx + s / 2 - 5 * u, cy - 12 * u, tx + s / 2 + 5 * u, cy + 22 * u), fill=(*INK, 255))
        d.rectangle((tx + s / 2 - 5 * u, cy + 30 * u, tx + s / 2 + 5 * u, cy + 40 * u), fill=(*INK, 255))
        text(d, (tx + 150 * u, cy), title, fo, (*INK, 255), track=.06, anchor='lm')
        tick = ('  ' + sub) * 30
        d.text((-40 * u, y0 + h + 14 * u), tick, font=font('seg14', 26 * u), fill=(*AMBER, 230))
        d.text((-10 * u, y0 - 44 * u), tick, font=font('seg14', 26 * u), fill=(*AMBER, 230))
    return overlay(im, f)


# ------------------------------------------------------------------ transitions
def glitch(im, amt=1.0, seed=1, tint=True):
    """A signal tear: RGB split, horizontal slices offset, a few blocks repeated, magenta/cyan fringes."""
    rng = np.random.default_rng(seed); a = arr(im); h, w = a.shape[:2]; u = U(im)
    a[..., 0] = shift(a[..., 0], 14 * u * amt); a[..., 2] = shift(a[..., 2], -14 * u * amt)
    for _ in range(int(14 * amt)):
        y = rng.integers(0, h - 4); hh = int(rng.integers(4, max(6, int(60 * u * amt))))
        a[y:y + hh] = np.roll(a[y:y + hh], int(rng.normal(0, 90 * u * amt)), axis=1)
        if tint and rng.random() < .4:
            a[y:y + hh] = a[y:y + hh] * .55 + np.array(MAGENTA if rng.random() < .5 else CYAN) / 255 * .45
    for _ in range(int(5 * amt)):
        y, x = rng.integers(0, h - 60), rng.integers(0, w - 200)
        bh, bw = int(rng.integers(12, 60) * u), int(rng.integers(80, 400) * u)
        a[y:y + bh, x:x + bw] = a[max(0, y - bh):max(0, y - bh) + bh, x:x + bw][:bh] if y >= bh else a[y:y + bh, x:x + bw]
    return img(a)


def crt(im, t):
    """The CRT switch-off (t 0..1): the picture squashes to a bright line, the line shrinks to a dot, the dot fades."""
    w, h = im.size; u = U(im)
    out = Image.new('RGB', im.size, INK)
    if t < .4:   # squash
        k = t / .4; hh = max(int(6 * u), int(h * (1 - k) ** 2.2))
        a = arr(im.resize((w, hh)))
        a = 1 - (1 - a) * (1 - k * .9)   # brightens toward white as it squashes
        out.paste(img(a), (0, (h - hh) // 2))
    elif t < .8:   # the line to a dot
        k = (t - .4) / .4; lw = max(int(10 * u), int(w * (1 - k) ** 2))
        d = ImageDraw.Draw(out); d.rectangle(((w - lw) / 2, h / 2 - 3 * u, (w + lw) / 2, h / 2 + 3 * u), fill=WHITE)
    else:
        k = (t - .8) / .2
        d = ImageDraw.Draw(out); r = 8 * u * (1 - k * .5)
        d.ellipse((w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r), fill=tuple(int(c * (1 - k * .7)) for c in WHITE))
    glow = out.filter(ImageFilter.GaussianBlur(18 * u))
    return Image.blend(out, Image.fromarray(np.maximum(np.asarray(out), np.asarray(glow))), .8)


def bloom_in(im, t):
    """Power on (t 0..1): an overexposed flash that settles, chroma fringes calming over the first frames."""
    a = arr(grade_on(im)); u = U(im)
    k = (1 - t) ** 2
    a[..., 0] = shift(a[..., 0], 10 * u * k); a[..., 2] = shift(a[..., 2], -10 * u * k)
    return img(1 - (1 - a) * (1 - k * .85))


# ------------------------------------------------------------------ logo
def logo(width):
    L = Image.open(LOGO).convert('RGBA')
    L = L.resize((int(width), int(width * L.height / L.width)), Image.LANCZOS)
    a = np.asarray(L).astype(np.float32); h, w = a.shape[:2]; e = max(2, int(w * .04))   # the glow touches the file's edges
    rx = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / e, 0, 1); ry = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / e, 0, 1)
    a[..., 3] *= ry[:, None] * rx[None, :]
    return Image.fromarray(a.astype(np.uint8))


def logo_tune(bg, t, seed=3, width=.62):
    """The logo tunes in (t 0..1): slices out of order with a cyan/magenta split, locking clean with a soft cyan halo."""
    u = U(bg); L = logo(bg.width * width); rng = np.random.default_rng(seed)
    x0, y0 = (bg.width - L.width) // 2, int(bg.height * .44 - L.height / 2)
    out = bg.convert('RGBA')
    if t >= 1:
        halo = Image.new('RGBA', bg.size, (0, 0, 0, 0))
        a = np.asarray(L)[..., 3]
        glow = Image.new('RGBA', L.size, (*CYAN, 0)); glow.putalpha(Image.fromarray((a * .55).astype(np.uint8)))
        halo.paste(glow, (x0, y0)); halo = halo.filter(ImageFilter.GaussianBlur(26 * u))
        out.alpha_composite(halo); out.alpha_composite(L, (x0, y0))
        return out.convert('RGB')
    n = 18; sh = L.height / n
    for i in range(n):
        if rng.random() > t * 1.15: continue   # a slice not tuned in yet
        box = (0, int(i * sh), L.width, int((i + 1) * sh))
        sl = L.crop(box)
        off = int(rng.normal(0, 80 * u * (1 - t)))
        for col, dx in ((CYAN, -10 * u * (1 - t)), (MAGENTA, 10 * u * (1 - t))):
            ghost = Image.new('RGBA', sl.size, (*col, 0)); ghost.putalpha(sl.getchannel('A').point(lambda v: int(v * .7)))
            out.alpha_composite(ghost, (int(x0 + off + dx), y0 + box[1]))
        out.alpha_composite(sl, (x0 + off, y0 + box[1]))
    return out.convert('RGB')


# ------------------------------------------------------------------ the end slate
def end_slate(plate, inset=None, size=(1920, 1080), onair=None):
    """Left-aligned broadcast end slate: logo top-left, a beet-red rule, an ON AIR box (OUT NOW / FREE), platforms and URL;
    Bolt's sign-off as an inset monitor on the right.
    TR2-C: onair (0..1, optional) pulses the ON AIR pill and the box's border with a glow, for an animated slate; None draws
    the still slate exactly as before."""
    W, H = size; u = W / 1920
    bg = plate.resize(size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(6 * u))
    a = arr(grade_on(bg)) * .42
    xs = np.linspace(0, 1, W)[None, :, None]
    a = a * (.35 + .65 * np.clip((xs - .15) / .6, 0, 1)) + np.array(INK) / 255 * (1 - np.clip((xs - .15) / .6, 0, 1)) * .6
    out = img(a).convert('RGBA')
    L = logo(W * .40); x = int(110 * u)
    out.alpha_composite(L, (x, int(96 * u)))
    d = ImageDraw.Draw(out)
    y = 96 * u + L.height + 26 * u
    d.rectangle((x, y, x + L.width, y + 8 * u), fill=(*RED, 255))
    y += 54 * u
    bw, bh = 560 * u, 250 * u
    if onair is not None and onair > 0:   # TR2-C: the box glows with the pulse
        gl = Image.new('RGBA', out.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
        gd.rectangle((x - 4 * u, y - 4 * u, x + bw + 4 * u, y + bh + 4 * u), outline=(*MAGENTA, int(200 * onair)), width=int(16 * u))
        out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14 * u))); d = ImageDraw.Draw(out)
    pill = MAGENTA if onair is None else tuple(int(c * (.45 + .55 * onair) + w * .25 * onair ** 3) for c, w in zip(MAGENTA, WHITE))
    d.rectangle((x, y, x + bw, y + bh), outline=(*MAGENTA, 255), width=int(6 * u), fill=(*INK, 200))
    d.rounded_rectangle((x + 24 * u, y - 22 * u, x + 190 * u, y + 22 * u), 6 * u, fill=(*pill, 255))
    d.ellipse((x + 38 * u, y - 7 * u, x + 52 * u, y + 7 * u), fill=(*WHITE, 255))
    d.text((x + 62 * u, y), 'ON AIR', font=font('display', 28 * u), fill=(*WHITE, 255), anchor='lm')
    text(d, (x + 36 * u, y + 52 * u), 'OUT NOW', font('display', 104 * u), (*WHITE, 255), track=.04)
    text(d, (x + 40 * u, y + 168 * u), 'FREE', font('display', 62 * u), (*CYAN, 255), track=.3)
    y += bh + 48 * u
    d.text((x, y), PLATFORMS, font=font('monob', 26 * u), fill=(*WHITE, 255))
    d.text((x, y + 46 * u), URL, font=font('mono', 26 * u), fill=(*CYAN, 255))
    if inset is not None:   # Bolt signing off, as a monitor
        iw = int(640 * u); ih = int(iw * 9 / 16); ix, iy = W - iw - int(110 * u), int(H * .5 - ih / 2)
        mon = bug(grade_on(inset.resize((iw, ih), Image.LANCZOS)), 'on')
        mon = img(scanlines(arr(mon), iw / 1920, .1))
        d.rectangle((ix - 12 * u, iy - 12 * u, ix + iw + 12 * u, iy + ih + 12 * u), fill=(*INK, 255), outline=(*CYAN, 255), width=int(3 * u))
        out.paste(mon, (ix, iy))
        d.text((ix, iy + ih + 26 * u), 'SIGNING OFF · BOLT, RADIO BEETSBURG', font=font('monob', 20 * u), fill=(*CYAN, 255))
    return out.convert('RGB')


# ------------------------------------------------------------------ marketing templates
def cover(im, size):
    w, h = size; s = max(w / im.width, h / im.height)
    r = im.resize((int(im.width * s + .5), int(im.height * s + .5)), Image.LANCZOS)
    return r.crop(((r.width - w) // 2, (r.height - h) // 2, (r.width - w) // 2 + w, (r.height - h) // 2 + h))


def store_shot(frame, head, sub, size=(2868, 1320), bars=5):
    """App Store screenshot (iPhone landscape 2868x1320 by default): the game frame full-bleed and graded on, the station bug,
    a two-line headline on a lower-third plate (Chakra Petch / Space Mono), the signal meter."""
    im = meter(bug(grade_on(cover(frame, size)), 'on'), bars)
    u = U(im)
    def f(d, L):
        x, y = 64 * u, im.height - 300 * u
        fh, fs = font('display', 92 * u), font('mono', 34 * u)
        w = max(text(d, (0, -999), head, fh, (0, 0, 0, 0), track=.04), d.textlength(sub, font=fs)) + 70 * u
        d.rectangle((x, y, x + w, y + 210 * u), fill=(*INK, 215))
        d.rectangle((x, y, x + 10 * u, y + 210 * u), fill=(*MAGENTA, 255))
        text(d, (x + 36 * u, y + 24 * u), head, fh, (*WHITE, 255), track=.04)
        d.text((x + 36 * u, y + 140 * u), sub, font=fs, fill=(*CYAN, 255))
    return overlay(im, f)


def site_still(frame, size=(1920, 1080)):
    """The site's hero / trailer poster: the end-slate layout over a full-bleed power-on frame (no inset)."""
    return end_slate(frame, None, size)


# ------------------------------------------------------------------ look-dev
def strip(frames, labels, w=640):
    h = int(w * 9 / 16); lab = 40
    out = Image.new('RGB', (w * len(frames) + 8 * (len(frames) - 1), h + lab), INK)
    d = ImageDraw.Draw(out)
    for i, (f, s) in enumerate(zip(frames, labels)):
        out.paste(f.resize((w, h), Image.LANCZOS), (i * (w + 8), lab))
        d.text((i * (w + 8) + 6, 8), s, font=font('monob', 20), fill=CYAN)
    return out


def main(stills, clips=None):
    os.makedirs(OUT, exist_ok=True)
    S = lambda n: Image.open(os.path.join(stills, n + '.jpg')).convert('RGB')
    def draft(shot, t):   # a frame of a 720p draft clip, upscaled (for shots not filmed at 1080p for look-dev)
        p = os.path.join(clips, shot + '.mp4')
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', p, '-frames:v', '1', '-vf', 'scale=1920:1080:flags=lanczos',
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
        return Image.frombytes('RGB', (1920, 1080), raw)
    done = []
    def save(im, name):
        p = os.path.join(OUT, name); im.save(p, quality=90); done.append(name); print(p, im.size)

    a01, f01, c01, c03, g01, b01 = S('A01_50'), S('F01_90'), S('C01_50'), S('C03_50'), S('G01_50'), S('B01_20')
    # 1-2: the grade, off and on
    save(caption(meter(bug(grade_off(a01, seed=1), 'dead'), 1), 'THIS IS RADIO BEETSBURG. IF YOU CAN HEAR THIS... YOU HAVE ELECTRICITY.'), '01_power_off.jpg')
    save(caption(meter(bug(grade_on(f01), 'on'), 5), 'POWER LEVEL: ONE HUNDRED AND TEN PERCENT. PLEASE STAND BACK.'), '02_power_on.jpg')
    save(strip([a01, grade_off(a01, seed=1), f01, grade_on(f01)], ['A01 RAW', 'A01 POWER OFF', 'F01 RAW', 'F01 POWER ON'], 600), '02b_grade_before_after.jpg')
    # 3: a lower-third (the Mayor's remote)
    lt = lower_third(grade_off(c01, .55, seed=2), 'Mayor Parsnip Puddleworth', 'TOWN HALL STEPS')
    save(caption(meter(bug(lt, 'live'), 3), 'The council is furious. I am the council.'), '03_lower_third.jpg')
    # 4: transitions, as strips (signal drop C03 -> surge D05, and the CRT collapse into the power-on bloom)
    d05 = S('D05_50'); e02 = S('E02_90')
    tear = [grade_off(c03, .55, seed=3), glitch(grade_off(c03, .55, seed=3), .5, 4), glitch(grade_off(c03, .55), 1.3, 5),
            glitch(hazard_band(grade_on(d05, .6)), 1.0, 6), glitch(hazard_band(grade_on(d05, .6)), .35, 7), hazard_band(grade_on(d05, .6))]
    save(strip(tear, ['C06 SCREAM 38.9', '+1f TEAR', '+2f PINNED', '39.375 SURGE', '+2f', '+4f HELD'], 480), '04a_glitch_tear_strip.jpg')
    e = grade_off(e02, seed=4)
    col = [e, crt(e, .2), crt(e, .38), crt(e, .6), crt(e, .9), bloom_in(f01, .05), bloom_in(f01, .4), bloom_in(f01, 1)]
    save(strip(col, ['64.70 E', 'SQUASH', 'LINE', 'DOT', '65.50', '65.625 DROP', '+5f', '+12f ON'], 400), '04b_crt_collapse_strip.jpg')
    # 5: the LIVE FROM card (a throw: big type on the slate, the picture in a monitor)
    card = Image.new('RGB', (1920, 1080), INK); d = ImageDraw.Draw(card)
    for yy in range(0, 1080, 4): d.line((0, yy, 1920, yy), fill=(16, 15, 26))
    mon = bug(grade_off(c03, .45, seed=5), 'live').resize((1040, 585), Image.LANCZOS)
    d.rectangle((786, 236, 1846, 841), fill=INK, outline=CYAN, width=4); card.paste(mon, (796, 246))
    d.rectangle((96, 300, 112, 700), fill=MAGENTA)
    text(d, (150, 300), 'LIVE', font('display', 190), WHITE, track=.04)
    text(d, (154, 500), 'FROM', font('display', 118), CYAN, track=.22)
    d.text((154, 650), 'THE SUBSTATION', font=font('monob', 40), fill=WHITE)
    d.text((154, 702), 'TRIX · CHIEF ENGINEER (SELF-APPOINTED)', font=font('mono', 26), fill=CYAN)
    card = overlay(card, lambda dd, L: seg(dd, (154, 790), '03:12:44', 40, CYAN))
    save(card, '05_live_from_card.jpg')
    # 6: the logo tuning in over the darkened end plate
    plate = img(arr(grade_on(g01)) * .42)
    save(strip([logo_tune(plate, t) for t in (.15, .45, .75, .95, 1)], ['80.625', '+4f', '+7f', '+9f', '82.0 LOCK'], 480), '06a_logo_reveal_strip.jpg')
    save(meter(bug(logo_tune(plate, 1), 'on'), 5), '06b_logo_locked.jpg')
    # 7: the end slate
    save(end_slate(g01, b01), '07_end_slate.jpg')
    # 8: the section idents: POWER SURGE, and the 12 LANDS counter
    save(meter(bug(hazard_band(grade_on(d05, .6)), 'live'), 4), '08a_surge_ident.jpg')
    d15 = S('D15_50')
    l12 = counter(meter(bug(grade_on(d15, .7), 'live'), 4), '03', 'OF 12 LANDS · WOBBLY ORCHARD', px=150)
    save(l12, '08b_twelve_lands.jpg')
    # 9: the bulletin: Bolt's studio, and the 256,088 counter over the dawn crane (draft frame)
    st = caption(meter(bug(grade_off(S('B01_50'), .7, seed=6), 'live'), 3), 'I COUNTED THEM. TWICE.')
    save(st, '09a_studio.jpg')
    if clips:
        b04 = draft('B04', 3.6)
        save(caption(counter(meter(bug(grade_off(b04, .5, seed=7), 'live'), 3), '256,088', 'BEETS · COUNTED TWICE', px=130),
                     'TWO HUNDRED AND FIFTY-SIX THOUSAND AND EIGHTY-EIGHT OF THEM.'), '09b_counter.jpg')
        b02 = draft('B02', 1.6)
        arch = overlay(grade_off(b02, seed=8), lambda dd, L: dd.text((1920 - 64, 200), 'ARCHIVE · 3 NIGHTS AGO', font=font('monob', 26), fill=(*WHITE, 230), anchor='ra'))
        save(meter(bug(arch, 'live'), 2), '09c_archive.jpg')
    # 10-11: marketing templates
    save(store_shot(S('F07_50'), 'ROBOTS. DRONES.', 'Some of them owe Bolt money.'), '10_appstore_template_2868x1320.jpg')
    save(store_shot(d05, 'TWENTY TOOLS.', 'One of them is a water cannon.'), '10b_appstore_template_tools.jpg')
    save(site_still(g01), '11_site_still_template_1920x1080.jpg')
    # overview
    thumbs = [Image.open(os.path.join(OUT, n)) for n in done]
    cols, tw = 3, 620
    rows = []
    for t in thumbs:
        th = int(tw * t.height / t.width); rows.append(t.resize((tw, th), Image.LANCZOS))
    H = 0; xs = [0] * cols; ys = [70] * cols
    ov_items = []
    for i, t in enumerate(rows):
        c = int(np.argmin(ys)); ov_items.append((t, c * (tw + 10), ys[c], done[i])); ys[c] += t.height + 40
    ov = Image.new('RGB', (cols * (tw + 10), max(ys)), INK); d = ImageDraw.Draw(ov)
    d.text((10, 16), 'RADIO BEETSBURG · LOOK-DEV', font=font('display', 36), fill=CYAN)
    for t, x, y, n in ov_items:
        ov.paste(t, (x, y + 30)); d.text((x + 4, y + 4), n, font=font('monob', 18), fill=WHITE)
    ov.save(os.path.join(OUT, '00_overview.jpg'), quality=86); print('overview', ov.size)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
