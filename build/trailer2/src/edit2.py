"""Radio Beetsburg's picture (lane TR2-B): every frame of the trailer, from tl2.py's cut, drawn with look.py.

  uv run --with numpy --with scipy --with pillow python build/trailer2/src/edit2.py CLIPS_DIR render OUT.mp4 [--jobs 10]
  uv run ... edit2.py CLIPS_DIR still OUT_DIR T [T ...] [--clean]      # single frames (JPG; --clean: PNG, graded picture only)
  uv run ... edit2.py - vtt OUT.vtt                                     # the captions as WebVTT

CLIPS_DIR holds the full clips (<shot>.mp4, 2560x1440 at 60 fps, from film.sh full). render splits the 95 s into --jobs
contiguous ranges, each worker draws its frames and pipes them to its own x264 segment (crf 10, an intermediate), and the
segments are joined without re-encoding into OUT (picture only; mux2.sh adds the mix and makes the deliverables).

What is drawn where (times in tl2.py):
  grades   off (A-C), remote (the cast in C: off at 80%), archive (B02: off, colder, gate weave), surge (D: on at 50-72% with 8% scanlines), storm (E: off),
           on (F-G); the 2 Hz flicker on the off grade; the power-on bloom on the first 12 frames of F
  package  station bug (blinking --.- until the tuning locks at 1.15, ON AIR from F) and signal meter (tl2.meter_bars);
           captions (tl2.captions); lower-thirds (tl2.LOWER, 6-frame wipe); the ARCHIVE slug; counters (256,088 with the
           voice; 01-12 LANDS, one a beat; POWER LEVEL 100 -> 110); the POWER SURGE hazard band (2 beats)
  pieces   the tuning open (static, hold roll, readout scroll), the LIVE FROM card with channel flicks, signal drops and the
           scream's tear, insets (tl2.INSETS), the CRT collapse, the logo tuning in and locking with a degauss wobble,
           the end slate with its monitor (tl2.SLATE_INSET), the carrier dropping to static, and the button's counter
"""
import os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl2, look
from look import arr, img, U, font, text, seg, overlay, CYAN, MAGENTA, INK, WHITE, AMBER

W, H = 2560, 1440
FPS = tl2.FPS
NF = int(round(tl2.END * FPS))
u = W / 1920
GRAIN = dict(grain=.015, grain_px=1.5)   # softer, larger grain than look.py's default: same look, far fewer bits
# TR2-C: the power-off grade kept cold but made legible on a phone (moonlit blue, open mid-tones, rim on the highlights,
# a lighter vignette), the cast's remotes clearer still, and the power-on pushed hot: the drop is the brightest, warmest,
# most saturated stretch of the film (look.py's defaults are unchanged; these are its optional arguments)
MOON = dict(sat=.6, gain=1.06, floor=.02, vig=.3, cold=1.4, rim=.35, gamma=.78)
MOONLIT = dict(sat=.6, gain=.9, floor=.02, vig=.34, cold=1.1, rim=0.0, gamma=1.05)   # A, filmed under the "moon" sky: bright enough already
REMOTE = dict(sat=.72, gain=1.04, floor=.02, vig=.28, cold=.5, rim=.15, gamma=.86)
HOT = dict(sat=1.3, warm=.8, bloom=.5, thresh=.6, lift=.1, black=.06)   # with F filmed in the 'golden' sky: rich, not orange
ON_IN = 22                                # frames of the CRT switching back on into F
def hot_lift(t):
    """Extra exposure (stops) on the drop: a punch on the downbeat that settles over the first bar."""
    k = (t - tl2.SEC['F']) / tl2.BAR
    return .45 * (1 - k) ** 2 if 0 <= k < 1 else 0.0


# ---------------------------------------------------------------- clips, read in order through ffmpeg pipes
class Clips:
    def __init__(s, d):
        s.d = d; s.r = {}; s.n = {}

    def nframes(s, clip):
        if clip not in s.n:
            out = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries',
                                  'stream=nb_read_packets', '-of', 'csv=p=0', os.path.join(s.d, clip + '.mp4')], capture_output=True, text=True).stdout
            s.n[clip] = int(out.strip())
        return s.n[clip]

    def _open(s, clip, idx):
        old = s.r.pop(clip, None)
        if old: old['p'].kill(); old['p'].wait()
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{idx / FPS:.6f}', '-i', os.path.join(s.d, clip + '.mp4'),
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=W * H * 3)
        s.r[clip] = dict(p=p, next=idx, last=None, li=-1, used=0)

    def frame(s, clip, ct, now=0):
        """The clip's frame at clip time ct (s), clamped to its length."""
        idx = max(0, min(s.nframes(clip) - 1, int(round(ct * FPS))))
        r = s.r.get(clip)
        if r and r['li'] == idx: r['used'] = now; return Image.frombytes('RGB', (W, H), r['last'])
        if r is None or idx < r['next'] or idx > r['next'] + 90:
            s._open(clip, idx); r = s.r[clip]
        while r['next'] <= idx:
            buf = r['p'].stdout.read(W * H * 3)
            if len(buf) < W * H * 3: break                      # past the end: hold the last frame
            r['last'] = buf; r['li'] = r['next']; r['next'] += 1
        r['used'] = now
        if r['last'] is None: raise RuntimeError(f'no frame {clip} {ct}')
        for k in [k for k, v in s.r.items() if now - v['used'] > 120]:   # close readers no longer in use
            s.r[k]['p'].kill(); s.r[k]['p'].wait(); del s.r[k]
        return Image.frombytes('RGB', (W, H), r['last'])

    def blend(s, clip, ct, now=0):
        """A frame between frames (for slowed plates): two neighbours mixed."""
        a = ct * FPS; i = int(a); f = a - i
        A = s.frame(clip, i / FPS, now)
        if f < .02: return A
        B = s.frame(clip, (i + 1) / FPS, now)
        return Image.blend(A, B, f)

    def close(s):
        for v in s.r.values(): v['p'].kill(); v['p'].wait()
        s.r = {}


# ---------------------------------------------------------------- helpers
def rng(*k):
    import zlib
    return np.random.default_rng(zlib.crc32(repr(k).encode()))
def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def shot_at(t):
    for sh in tl2.SHOTS:
        if sh[0] <= t < sh[1]: return sh
    return tl2.SHOTS[-1]
def fr(t): return int(round(t * FPS))


def flicker(t, i):
    return .035 * np.sin(2 * np.pi * 2 * t) + .012 * rng('fl', i // 3).normal()


def grade(im, lk, t, i):
    if lk == 'off':
        return look.grade_off(im, seed=i, flicker=flicker(t, i), **GRAIN, **MOON)
    if lk == 'moon':     # TR2-C: the re-filmed A shots: the moon does the work, the grade keeps them cold and off-air
        return look.grade_off(im, seed=i, flicker=flicker(t, i), **GRAIN, **MOONLIT)
    if lk == 'remote':   # the cast down the line: clearer than the town, still cold and off-air
        return look.grade_off(im, seed=i, flicker=flicker(t, i) * .7, **GRAIN, **REMOTE)
    if lk == 'storm':
        return look.grade_off(im, .9, seed=i, flicker=flicker(t, i), **GRAIN, **MOON)
    if lk == 'arch':     # found footage: colder still, gate weave, a little more flicker
        g = rng('weave', i // 2)
        dx, dy = g.normal(0, 1.6 * u), g.normal(0, 2.2 * u)
        im = im.transform(im.size, Image.AFFINE, (1, 0, dx, 0, 1, dy), Image.BILINEAR)
        a = arr(look.grade_off(im, seed=i, flicker=flicker(t, i) * 1.6, **GRAIN, **dict(MOON, sat=.3, cold=.6))) * np.array([.9, 1.0, 1.12])
        return img(a)
    if lk == 'surge':
        amt = np.interp(t, [tl2.SEC['D'], tl2.SEC['E']], [.5, .72])
        return img(look.scanlines(arr(look.grade_on(im, amt)), u, .08))
    if lk == 'hot':      # TR2-C: F, the power back on
        return look.grade_on(im, **dict(HOT, lift=HOT['lift'] + hot_lift(t)))
    return look.grade_on(im)


def power_on(im, k):
    """TR2-C: the set switches back on (k = frames into F): the dot bursts into a white line, the line opens into the
    picture top and bottom, blown out white-hot, and the exposure and chroma fringes settle into the hot grade."""
    a = arr(im)
    if k < 2:                                   # the line
        out = np.zeros_like(a) + np.array(look.INK) / 255
        lw = int(W * (.35 + .65 * k)); hh = int((4 + 6 * k) * u)
        out[H // 2 - hh:H // 2 + hh, (W - lw) // 2:(W + lw) // 2] = 1.0
        g = img(out).filter(ImageFilter.GaussianBlur(26 * u))
        return img(np.maximum(out, arr(g) * 1.4))
    if k < 6:                                   # the picture opens out of the line, white-hot
        f = ease((k - 1) / 5); hh = max(int(8 * u), int(H / 2 * f))
        w = .92 - .1 * f
        a = 1 - (1 - a) * (1 - w)
        out = np.zeros_like(a) + np.array(look.INK) / 255
        out[H // 2 - hh:H // 2 + hh] = a[H // 2 - hh:H // 2 + hh]
        out[max(0, H // 2 - hh - int(6 * u)):H // 2 - hh] = 1; out[H // 2 + hh:H // 2 + hh + int(6 * u)] = 1
        return img(out)
    q = (k - 6) / (ON_IN - 6)                   # settling
    w = .8 * (1 - q) ** 2
    a[..., 0] = look.shift(a[..., 0], 12 * u * (1 - q) ** 2); a[..., 2] = look.shift(a[..., 2], -12 * u * (1 - q) ** 2)
    return img(1 - (1 - a) * (1 - w))


def snow(i, amt=1.0, base=None, roll=0.0):
    """TV static: chunky grey noise with brighter streaks; mixed over base (amt 1 = all static)."""
    g = rng('snow', i)
    n = g.random(((H + 2) // 3, (W + 2) // 3)).astype(np.float32)
    n = np.repeat(np.repeat(n, 3, 0), 3, 1)[:H, :W]
    rows = g.random((H + 5) // 6) < .06
    n[np.repeat(rows, 6)[:H]] *= 1.5
    n = n * .78 + .08
    s = np.stack([n * .95, n, n * 1.05], -1)
    if base is None: return img(s)
    b = arr(base)
    if roll: b = np.roll(b, int(roll), 0); b[:int(roll)] *= .15
    return img(b * (1 - amt) + s * amt)


# ---------------------------------------------------------------- the package
def readout(t, i):
    """The bug's frequency: dead (blinking) until 0.75, scrolling to 88.8 by 1.15; during the logo it hunts, then locks."""
    if t < .75: return ('dead', None) if (int(t * 4) % 2 == 0) else ('live', '    ')
    if t < 1.15:
        return 'live', f'{np.interp(t, [.75, 1.15], [86.1, 88.8]) + rng("ro", i // 3).normal(0, .25) * (1.15 - t):.1f}'
    if tl2.LOGO[0] <= t < tl2.LOGO[1]:
        return 'on', f'{rng("hunt", i // 4).uniform(87.6, 89.9):.1f}' if t < tl2.LOGO[1] - .25 else '88.8'
    return tl2.bug_state(t), look.FREQ


def package(im, t, i):
    st, freq = readout(t, i)
    if freq is None: im = look.bug(im, 'dead')
    else: im = look.bug(im, st, freq)
    bars = tl2.meter_bars(t, rng('m', i // 6).random())
    if tl2.LOGO[0] <= t: bars = 5
    return look.meter(im, bars)


def captions_at(t):
    return [c for c in CAPS if c[0] <= t < c[1]]


def lower(im, t):
    for t0, t1, name, where in tl2.LOWER:
        if t0 <= t < t1:
            s = 44 + int(t - 26.0)
            im = look.lower_third(im, name, where, f'LIVE · 03:12:{s % 60:02d}', wipe=ease((t - t0) / (6 / FPS)))
    return im


def archive_slug(im, t):
    def f(d, L):
        x, y = W - 64 * u, 200 * u
        d.text((x, y), 'ARCHIVE · 3 NIGHTS AGO', font=font('monob', 26 * u), fill=(*WHITE, 235), anchor='ra')
        fs = int((t - 11.25) * 24)
        d.text((x, y + 40 * u), f'23:58:{41 + fs // 24:02d}:{fs % 24:02d}', font=font('mono', 24 * u), fill=(*CYAN, 220), anchor='ra')
    return overlay(im, f)


def beets_count(t):
    """256,088 rolls up with b04: to 256,000 over "two hundred and fifty-six thousand", then +88 on "and eighty-eight"."""
    t0 = tl2.LINE_AT['b04']; t1 = t0 + 1.55                            # "...thousand" ends about here
    t2 = tl2.anchor_time('b04', '@last')
    if t < t0: return 0
    if t < t1: return int(256000 * ease((t - t0) / (t1 - t0)) ** .8) // 7 * 7
    if t < t2 + .15: return 256000
    return 256000 + int(88 * ease((t - t2 - .15) / .45))


def tick89():
    return tl2.anchor_time('g05', '@last') + .2


def inset_monitor(im, sub, label, lk, t, i, xy=None, iw=620, glitch_in=0.0):
    """A cast member's remote in a small monitor: LIVE pill and label above, cyan frame."""
    iw = int(iw * u); ih = int(iw * 9 / 16)
    x, y = xy or (int(W - 64 * u - iw), int(H - 160 * u - ih))
    s = sub.resize((iw, ih), Image.LANCZOS)
    s = look.grade_off(s, .55, seed=i, **GRAIN) if lk == 'remote' else look.grade_on(s)
    s = img(look.scanlines(arr(s), iw / 1920, .1))
    if glitch_in > 0: s = look.glitch(s, glitch_in, seed=i)
    out = im.copy(); d = ImageDraw.Draw(out)
    p = int(10 * u)
    d.rectangle((x - p, y - p - 44 * u, x + iw + p, y + ih + p), fill=INK, outline=CYAN, width=max(2, int(3 * u)))
    d.rounded_rectangle((x, y - 40 * u, x + 92 * u, y - 8 * u), 5 * u, fill=MAGENTA)
    d.ellipse((x + 10 * u, y - 30 * u, x + 20 * u, y - 20 * u), fill=WHITE)
    d.text((x + 28 * u, y - 24 * u), 'LIVE', font=font('display', 20 * u), fill=WHITE, anchor='lm')
    d.text((x + 106 * u, y - 24 * u), label.replace('LIVE · ', ''), font=font('monob', 19 * u), fill=CYAN, anchor='lm')
    out.paste(s, (x, y))
    return out


# ---------------------------------------------------------------- special pieces
_card = {}
def card(t, i, clips):
    """LIVE FROM: the station's throw card, the monitor flicking through the remotes to land on the Mayor."""
    if 'bg' not in _card:
        c = Image.new('RGB', (W, H), INK); d = ImageDraw.Draw(c)
        for yy in range(0, H, int(4 * u)): d.line((0, yy, W, yy), fill=(16, 15, 26), width=max(1, int(u)))
        d.rectangle((96 * u, 300 * u, 112 * u, 700 * u), fill=MAGENTA)
        text(d, (150 * u, 300 * u), 'LIVE', font('display', 190 * u), WHITE, track=.04)
        text(d, (154 * u, 500 * u), 'FROM', font('display', 118 * u), CYAN, track=.22)
        d.text((154 * u, 650 * u), 'AROUND THE ISLAND', font=font('monob', 40 * u), fill=WHITE)
        d.text((154 * u, 702 * u), 'REMOTE REPORTS · STAND BY', font=font('mono', 26 * u), fill=CYAN)
        _card['bg'] = c
    c = _card['bg'].copy()
    flicks = [(25.08, 'C04', .8), (25.33, 'C06', .8), (25.58, 'C08', .8), (25.83, 'C01', 0.0)]
    t0, clip, at = [f for f in flicks if f[0] <= t + 1e-6][-1]
    m = clips.frame(clip, at + t - t0, i).resize((int(1040 * u), int(585 * u)), Image.LANCZOS)
    m = look.grade_off(m, .45, seed=i, **GRAIN)
    k = fr(t) - fr(t0)
    if k < 3: m = look.glitch(m, 1.2 - .35 * k, seed=i)
    d = ImageDraw.Draw(c)
    d.rectangle((786 * u, 236 * u, 1846 * u, 841 * u), fill=INK, outline=CYAN, width=int(4 * u))
    c.paste(m, (int(796 * u), int(246 * u)))
    names = dict(C04='CH 4 · THE LAB', C06='CH 6 · THE DOCKS', C08='CH 8 · BORSCHT CANYON', C01='CH 1 · TOWN HALL STEPS')
    d.text((796 * u, 860 * u), names[clip], font=font('monob', 24 * u), fill=(*CYAN,))
    s = int((t - 25.08) * 24)
    c = overlay(c, lambda dd, L: seg(dd, (154 * u, 790 * u), f'03:12:{43 + s // 24:02d}', 40 * u, CYAN))
    return c


def degauss(im, k):
    """The lock: rows swim sideways in a decaying wave (k 0..1 through the wobble)."""
    a = arr(im); amp = 22 * u * (1 - k) ** 2 * np.cos(k * 18)
    ys = np.arange(H)
    off = (amp * np.sin(ys / H * np.pi * 5 + k * 9)).astype(int)
    idx = (np.arange(W)[None, :] - off[:, None]) % W
    a = a[ys[:, None], idx]
    return img(a)


def sweep(im, k):
    """A thin bright scanline band crossing the frame once (k 0..1)."""
    a = arr(im); y = k * (H + 200 * u) - 100 * u
    ys = np.arange(H)[:, None, None]
    a = a + .22 * np.exp(-((ys - y) / (14 * u)) ** 2) * np.array([.6, .95, 1.0])
    return img(a)


def logo_piece(t, i, clips):
    g01 = clips.frame('G01', t - tl2.LOGO[0], i)
    plate = img(arr(look.grade_on(g01)) * .6)   # TR2-C: .42 -> .6, the logo no longer drops back into the dark after the flood
    if t < tl2.LOGO[1]:
        if t < tl2.LOGO[0] + .35: tt, sd = .88 * ease((t - tl2.LOGO[0]) / .35), i // 2
        else: tt, sd = .9 + .07 * rng('lt', i // 3).random(), i // 3
        im = look.logo_tune(plate, tt, seed=sd)
    else:
        im = look.logo_tune(plate, 1)
        k = (t - tl2.LOGO[1]) / .38
        if k < 1: im = degauss(im, k)
        k2 = (t - tl2.LOGO[1]) / .55
        if k2 < 1: im = sweep(im, k2)
    return im


TICKER = ('RADIO BEETSBURG 88.8 FM  ///  POWER RESTORED ACROSS THE ISLAND  ///  QUADRILLION BEETS 2: ELECTRIC BEETALOO  ///  '
          'OUT NOW  ///  FREE  ///  WINDOWS · MACOS · LINUX · WEB BROWSER  ///  BEETS COUNTED: 256,088  ///  ')


def beat_pulse(t):
    """1 on every beat of the score, falling away before the next (the ON AIR light breathing with the music)."""
    k = ((t - tl2.SEC['A']) / tl2.BEAT) % 1
    return float(np.exp(-k * 4.5))


def slate_live(im, t):
    """TR2-C: the slate is on air: the signal meter lit to the beat (top right) and a news ticker along the bottom."""
    tt = t - tl2.SLATE
    bars = min(5, 1 + int(tt / (tl2.BEAT / 2))) if tt < 2 * tl2.BEAT else (5 if beat_pulse(t) > .35 else 4)
    im = look.meter(im, bars)
    def f(d, L):
        y0, y1 = H - 50 * u, H - 8 * u
        d.rectangle((0, y0, W, y1), fill=(*look.INK, 235))
        d.rectangle((0, y0, W, y0 + 3 * u), fill=(*CYAN, 255))
        fo = font('monob', 22 * u); x = 230 * u - (tt * 150 * u) % d.textlength(TICKER, font=fo)
        while x < W:
            d.text((x, (y0 + y1) / 2 + 1 * u), TICKER, font=fo, fill=(*CYAN, 255), anchor='lm'); x += d.textlength(TICKER, font=fo)
        d.rectangle((0, y0 + 3 * u, 210 * u, y1), fill=(*MAGENTA, 255))
        d.text((105 * u, (y0 + y1) / 2 + 1 * u), 'BULLETIN', font=font('display', 24 * u), fill=WHITE, anchor='mm')
    return overlay(im, f)


def slate_piece(t, i, clips, static=False):
    ct = (tl2.SLATE - tl2.LOGO[0]) + (t - tl2.SLATE) * .65            # G01 slowed to fit its 8 s
    plate = clips.blend('G01', ct, i)
    z = 1 + .07 * ease((t - tl2.SLATE) / (tl2.CARRIER_OFF - tl2.SLATE))   # TR2-C: a slow push on the backdrop
    w2, h2 = W / z / 2, H / z / 2
    cx = min(max(W * .55, w2), W - w2)                                  # drift toward the town on the right, inside the frame
    plate = plate.resize((W, H), Image.BICUBIC, box=(cx - w2, H * .5 - h2, cx + w2, H * .5 + h2))
    plate = img(arr(plate) * 1.4)                                       # TR2-C: end_slate darkens to 42%; lifted, it stays in the drop's light
    im = look.end_slate(plate, None, (W, H), onair=0.0 if static else beat_pulse(t))
    t0, t1, clip, at, label = [s for s in tl2.SLATE_INSET if s[0] <= t < s[1]][0] if t < tl2.CARRIER_OFF else tl2.SLATE_INSET[-1]
    iw = int(640 * u); ih = int(iw * 9 / 16); ix, iy = W - iw - int(110 * u), int(H * .5 - ih / 2)
    if static:
        mon = snow(i).resize((iw, ih))
    else:
        mon = clips.frame(clip, at + t - t0, i).resize((iw, ih), Image.LANCZOS)
        if clip == 'G02': mon = look.bug(look.grade_on(mon), 'on')
        else: mon = look.grade_off(mon, .5, seed=i, **GRAIN)
        mon = img(look.scanlines(arr(mon), iw / 1920, .1))
        k = fr(t) - fr(t0)
        if t0 > tl2.SLATE and k < 3: mon = look.glitch(mon, 1.1 - .3 * k, seed=i)
    d = ImageDraw.Draw(im)
    d.rectangle((ix - 12 * u, iy - 12 * u, ix + iw + 12 * u, iy + ih + 12 * u), fill=INK, outline=CYAN, width=int(3 * u))
    im.paste(mon, (ix, iy))
    d.text((ix, iy + ih + 26 * u), label, font=font('monob', 20 * u), fill=CYAN)
    if clip != 'G02' and not static:
        d.rounded_rectangle((ix + 14 * u, iy + 14 * u, ix + 106 * u, iy + 46 * u), 5 * u, fill=MAGENTA)
        d.text((ix + 30 * u, iy + 30 * u), 'LIVE', font=font('display', 20 * u), fill=WHITE, anchor='lm')
    return slate_live(im, t)


def button_piece(t, i):
    im = Image.new('RGB', (W, H), INK)
    v = '256,089' if t >= tick89() else '256,088'
    def f(d, L):
        px = 150 * u
        w = seg(d, (W / 2, H * .44), v, px, CYAN, anchor='ma')
        d.text((W / 2, H * .44 + px * 1.25), 'BEETS · RECOUNTED', font=font('monob', 28 * u), fill=(*WHITE, 255), anchor='ma')
    im = overlay(im, f)
    k = t - tick89()
    if 0 <= k < 2 / FPS: im = look.glitch(im, .5, seed=i, tint=False)
    if t > tl2.END - .45: im = img(arr(im) * np.clip((tl2.END - t) / .45, 0, 1) + np.array(INK) / 255 * (1 - np.clip((tl2.END - t) / .45, 0, 1)))
    return im


# ---------------------------------------------------------------- drops and tears
# (t0, t1, how): 'tear' a moving glitch, 'freeze' the picture held through a glitch (a signal drop), 'hit' the surge slam
DROPS = [(24.98, 25.08, 'tear'), (30.42, tl2.SHOTS[[s[2] for s in tl2.SHOTS].index('C02')][0], 'freeze'),
         (34.17, 34.22, 'freeze'), (38.70, 38.75, 'tear'), (38.95, 39.0, 'tear'), (39.20, tl2.SEC['D'], 'tear'),
         (tl2.SEC['D'], tl2.SEC['D'] + 3 / FPS, 'hit'), (tl2.SLATE, tl2.SLATE + 3 / FPS, 'hit')]


def drop_at(t):
    for d in DROPS:
        if d[0] <= t < d[1]: return d
    return None


# ---------------------------------------------------------------- one frame
def picture(t, i, clips, clean=False):
    """The graded picture of the shot at t with the graphics that belong to the shot (not the station package)."""
    t0, t1, clip, at, lk = shot_at(t)
    dr = drop_at(t)
    if dr and dr[2] == 'freeze': t = dr[0]
    ct = at + t - t0
    im = clips.frame(clip, ct, i)
    if (t0, clip) == (38.2, 'C05'):          # punched in on her face, creeping
        z = np.interp(t, [38.2, 39.375], [1.45, 1.75]); cx, cy = .47 * W, .44 * H
        w2, h2 = W / z / 2, H / z / 2
        im = im.resize((W, H), Image.BICUBIC, box=(cx - w2, cy - h2, cx + w2, cy + h2))
    im = grade(im, lk, t, i)
    if clip == 'F01' and t0 == tl2.SEC['F'] and fr(t) - fr(t0) < ON_IN:
        im = power_on(im, fr(t) - fr(t0))
    if clean: return im
    if clip == 'B02': im = archive_slug(im, t)
    if clip == 'B04' and t >= tl2.LINE_AT['b04'] - .15:
        n = beets_count(t)
        im = look.counter(im, f'{n // 1000:03d},{n % 1000:03d}', 'BEETS', px=130)
    if 52.5 <= t < tl2.SEC['E']:
        k = min(11, int((t - 52.5) / tl2.BEAT + 1e-6))
        im = look.counter(im, f'{k + 1:02d}', f'OF 12 LANDS · {tl2.LANDS[k].upper()}', px=150)
    if clip == 'F01' and t0 == tl2.SEC['F']:
        a100 = tl2.LINE_AT['f01'] + .5                                   # "one hundred percent"
        a110 = tl2.anchor_time('f01', '110')
        if t >= a100:
            v = 100 + int(round(10 * ease((t - a110) / .35))) if t >= a110 else 100
            im = look.counter(im, f'{v:3d}', '% · POWER LEVEL', px=130)
    if tl2.SEC['D'] <= t < tl2.SEC['D'] + 2 * tl2.BEAT:
        im = look.hazard_band(im)
    for c, cat, a, b, label in tl2.INSETS:
        if a <= t < b:
            k = fr(t) - fr(a)
            im = inset_monitor(im, clips.frame(c, cat + t - a, i), label, 'remote', t, i, glitch_in=(1.0 - .3 * k) if k < 3 else 0)
    im = lower(im, t)
    if dr and dr[2] in ('tear', 'freeze'):
        k = fr(t) - fr(dr[0])
        im = look.glitch(im, 1.3 if dr[2] == 'tear' else .9 + .2 * k, seed=i * 7 + k)
    if dr and dr[2] == 'hit':
        im = look.glitch(im, 1.0 - .3 * (fr(t) - fr(dr[0])), seed=i)
    return im


def frame(i, clips, clean=False):
    t = i / FPS
    t0, t1, clip, at, lk = shot_at(t)
    if clip == 'CARD': im = package(card(t, i, clips), t, i)
    elif clip == 'CRT':
        # the whole set switches off: the last E02 frame (live for the squash), with its package, collapses to a dot
        k = fr(t) - fr(tl2.CRT[0])
        e = shot_at(tl2.CRT[0] - .01); ct = e[3] + t - e[0]
        src = package(grade(clips.frame(e[2], ct, i), 'storm', t, i), t, i)
        tt = .4 * k / 5 if k < 5 else .4 + .4 * (k - 5) / 8 if k < 13 else min(1.0, .8 + .2 * (k - 13) / 43)
        return look.crt(src, tt)
    elif clip == 'LOGO':
        im = logo_piece(t, i, clips)
        if not clean: im = package(im, t, i)
    elif clip == 'SLATE':
        im = slate_piece(t, i, clips)
        dr = drop_at(t)
        if dr and dr[2] == 'hit': im = look.glitch(im, 1.0 - .3 * (fr(t) - fr(dr[0])), seed=i)
    elif clip == 'BUTTON':
        k = t - tl2.CARRIER_OFF
        if k < .1: im = slate_piece(t, i, clips, static=True)                # the monitor snaps to static
        elif k < .16: im = snow(i)                                            # then the whole set
        else: im = button_piece(t, i)
    elif t < 1.2:            # the tuning open: static, then the picture rolls into place
        if t < .85: im = snow(i)
        else:
            k = (t - .85) / .35
            base = picture(t, i, clips, clean)
            im = snow(i, (1 - k) ** 1.5 * .9, base, roll=H * .35 * (1 - ease(k)))
        if not clean: im = package(im, t, i)
    else:
        im = picture(t, i, clips, clean)
        if not clean: im = package(im, t, i)
    if not clean:
        for c in captions_at(t):
            if clip == 'CRT': break
            # TR2-C: on the slate the captions sit under Bolt's monitor, clear of the platforms and the URL
            xy = (W - 110 * u - 320 * u, H * .5 + 180 * u + 110 * u) if clip == 'SLATE' else None
            im = look.caption(im, c[2], xy)
    return im


CAPS = tl2.captions()


# ---------------------------------------------------------------- render
def worker(clipdir, a, b, out):
    clips = Clips(clipdir)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'fast', '-crf', '10', '-threads', '3', '-pix_fmt', 'yuv420p',
                            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', out], stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(a, b):
        im = frame(i, clips)
        enc.stdin.write(im.tobytes())
        if (i - a) % 60 == 0: print(f'[{a}-{b}] {i - a}/{b - a} {(time.time() - t0) / max(1, i - a + 1):.2f}s/f', flush=True)
    enc.stdin.close(); enc.wait(); clips.close()


def render(clipdir, out, jobs):
    import multiprocessing as mp
    tmp = out + '.parts'; os.makedirs(tmp, exist_ok=True)
    cuts = np.linspace(0, NF, jobs + 1).astype(int)
    ps = []
    for k in range(jobs):
        p = mp.Process(target=worker, args=(clipdir, cuts[k], cuts[k + 1], os.path.join(tmp, f'{k:02d}.mp4'))); p.start(); ps.append(p)
    for p in ps: p.join()
    bad = [k for k, p in enumerate(ps) if p.exitcode]
    if bad: sys.exit(f'workers failed: {bad}')
    lst = os.path.join(tmp, 'list.txt')
    open(lst, 'w').write(''.join(f"file '{k:02d}.mp4'\n" for k in range(jobs)))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True)
    n = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
                        '-of', 'csv=p=0', out], capture_output=True, text=True).stdout.strip()
    print(out, 'frames', n, 'expected', NF)


if __name__ == '__main__':
    clipdir, mode = sys.argv[1], sys.argv[2]
    if mode == 'render':
        jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 10
        render(clipdir, sys.argv[3], jobs)
    elif mode == 'vtt':                      # edit2.py - vtt OUT.vtt: the burnt-in captions as WebVTT
        def ts(x): return f'{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{x % 60:06.3f}'
        out = ['WEBVTT', '']
        for k, (a, b, txt, lid) in enumerate(CAPS):
            out += [str(k + 1), f'{ts(a)} --> {ts(b)}', txt, '']
        open(sys.argv[3], 'w').write('\n'.join(out)); print(sys.argv[3], len(CAPS), 'cues')
    elif mode == 'still':
        od = sys.argv[3]; os.makedirs(od, exist_ok=True); clean = '--clean' in sys.argv
        clips = Clips(clipdir)
        for a in sys.argv[4:]:
            if a.startswith('--'): continue
            i = fr(float(a)); im = frame(i, clips, clean)
            p = os.path.join(od, f'{i / FPS:07.3f}' + ('.png' if clean else '.jpg'))
            im.save(p, **({} if clean else dict(quality=88))); print(p)
        clips.close()
