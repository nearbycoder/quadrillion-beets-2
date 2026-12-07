"""Radio Beetsburg's sound (lane TR2-B): the score re-cut on its bars, the voices, the sound design, the clips' own game
sound, ducking and loudness. Everything is placed by tl2.py.

  uv run --with numpy --with scipy --with pyloudnorm python build/trailer2/src/mix2.py CLIPS_DIR [OUT.wav]

  score   score/raw/filterdisco_37.mp3, bars rearranged by tl2.SCORE (equal-gain 8 ms joins), cut dead at the CRT
          collapse; B is a narrow mono-ish radio opening to full width through C; after the outro a radio-thin reprise
          of the opening groove fades under Bolt's sign-off until the carrier drops
  voices  work/vo/<id>.wav (vo2.py). Bolt in the studio: dry with a small room; the cast down the phone line: 320-3300 Hz,
          a little saturation and line hiss; from the drop on, everyone on air: full band, a touch of width
  ducking the score dips 7-10.5 dB (tl2.DUCK) under any voice (20 ms attack, 350 ms release)
  design  sfx2.py's synthesised sounds and the game's own recordings (game/Assets/Resources/Audio) at tl2.cues()/BEDS;
          the clips' own sound (Film.cs records it with each clip) under the shots in tl2.CLIP_GAIN
  master  -14 LUFS integrated, a true-peak limiter at CEIL = -2.4 dBTP (4x oversampled), checked again after: AAC adds
          up to ~.8 dB of overshoot, and every encode must stay at or under -1.5 dBTP
Writes OUT (default work/mix.wav, 48 kHz stereo float) and work/mix.json (levels).
"""
import json, os, subprocess, sys
import numpy as np
from scipy import signal
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl2, sfx2
from sfx2 import R, bp, lp, hp, st
GAME = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'game', 'Assets', 'Resources', 'Audio'))
N = int((tl2.END + .5) * R)
def db(x): return 10 ** (x / 20)


def load(p, ch=2):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ar', str(R), '-ac', str(ch), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    return a.reshape(-1, ch) if ch > 1 else a


def add(bus, a, t, g=1.0, fi=.004, fo=.02):
    i = int(round(t * R))
    if i < 0: a, i = a[-i:], 0
    a = a[:max(0, len(bus) - i)].astype(np.float32).copy()
    if not len(a): return
    if a.ndim == 1: a = np.stack([a, a], 1)
    nfi, nfo = min(len(a), int(fi * R)), min(len(a), int(fo * R))
    if nfi: a[:nfi] *= np.linspace(0, 1, nfi)[:, None]
    if nfo: a[-nfo:] *= np.linspace(1, 0, nfo)[:, None]
    bus[i:i + len(a)] += a * g


def width(x, w):
    m = (x[:, 0] + x[:, 1]) / 2; s = (x[:, 0] - x[:, 1]) / 2
    w = np.broadcast_to(np.asarray(w, np.float32), m.shape) if np.ndim(w) else w
    return np.stack([m + s * w, m - s * w], 1)


# ---------------------------------------------------------------- score
def score():
    src = load(tl2.SCORE_FILE)
    out = np.zeros((N, 2), np.float32)
    xf = int(.008 * R)
    for k, b in enumerate(tl2.SCORE):
        s0 = int(round((tl2.SCORE_T0 + b * tl2.BAR) * R)); n = int(round(tl2.BAR * R))
        d0 = int(round((tl2.SCORE_AT + k * tl2.BAR) * R))
        seg = src[max(0, s0 - xf):s0 + n + xf].copy()
        if len(seg) < n + 2 * xf: seg = np.pad(seg, ((0, n + 2 * xf - len(seg)), (0, 0)))
        ramp = np.linspace(0, 1, 2 * xf)[:, None]
        seg[:2 * xf] *= ramp; seg[-2 * xf:] *= ramp[::-1]
        out[d0 - xf:d0 - xf + len(seg)] += seg[:len(out) - (d0 - xf)]
    # the radio: B narrow and thin at the bottom, opening through C to full
    t = np.arange(N) / R
    w = np.interp(t, [tl2.SEC['B'], tl2.SEC['C'], tl2.SEC['D'] - 1.875, tl2.SEC['D']], [.2, .35, .85, 1.0])
    thin = hp(out, 170, 2)
    k = np.interp(t, [tl2.SEC['B'], tl2.SEC['C'], tl2.SEC['D'] - 1.875, tl2.SEC['D']], [1, .8, .2, 0])[:, None]
    out = width(out * (1 - k) + thin * k, w).astype(np.float32)
    # level by section: the thin radio groove of B would sit ~17 dB under Bolt, so lift it; the rest near unity
    gk = np.interp(t, [tl2.SEC['B'], tl2.SEC['C'] - 1, tl2.SEC['C'] + 1, tl2.SEC['D'] - .5, tl2.SEC['D']], [5, 5, 2, 2, 0])
    out *= db(gk)[:, None].astype(np.float32)
    # F a touch wider: the power is back
    f = (t >= tl2.SEC['F']) & (t < tl2.SEC['G'] + 3.75)
    out[f] = width(out[f], 1.18)
    # the sacred stop
    i = int(tl2.SCORE_STOP * R); j = int(tl2.SEC['F'] * R); fo = int(.012 * R)
    out[i - fo:i] *= np.linspace(1, 0, fo)[:, None]; out[i:j] = 0
    # after the outro: the opening groove again, radio-thin, fading under the sign-off, gone with the carrier
    g0 = tl2.SEC['G'] + 3 * tl2.BAR                                      # 86.25
    rep = np.concatenate([src[int((tl2.SCORE_T0 + b * tl2.BAR) * R):int((tl2.SCORE_T0 + (b + 1) * tl2.BAR) * R)] for b in (0, 1, 2)])
    rep = sfx2.radioize(rep, 350, 2600, 1.8)
    n = min(len(rep), int((tl2.CARRIER_OFF - g0 + 1.0) * R))
    rep = rep[:n] * np.interp(np.arange(n) / R, [0, 1.2, tl2.CARRIER_OFF - g0 - .01, tl2.CARRIER_OFF - g0], [0, 1, .8, 0])[:, None]
    add(out, rep, g0 - .9, db(-15), fi=0, fo=0)
    return out


# ---------------------------------------------------------------- voices
def room(x):
    """Bolt's studio: a few early reflections and a short tail, low in the mix."""
    ir = np.zeros(int(.3 * R)); g = np.random.default_rng(12)
    for d, a in ((.009, .5), (.013, .35), (.021, .3), (.029, .2), (.041, .15)): ir[int(d * R)] = a
    ir += g.normal(0, 1, len(ir)) * np.exp(-np.arange(len(ir)) / R / .07) * .05
    wet = signal.fftconvolve(x, ir)[:len(x)]
    return x + lp(wet, 6000, 2) * .22


def voice(lid):
    v = tl2.VO[lid]; x = load(os.path.join(tl2.WORK, 'vo', lid + '.wav'), 1)
    how = v['radio']
    if lid == 'c06':                                  # the scream overloads the line
        y = sfx2.radioize(x, 300, 3600, 6.0) * .9
    elif how == 'remote':
        g = np.random.default_rng(len(lid) * 7 + ord(lid[1]))
        y = sfx2.radioize(x, 320, 3300, 2.0)
        y = y + st(bp(g.normal(0, 1, len(x)), 500, 3000, 2) * db(-42))
    elif how == 'air':
        y = sfx2.st(x, .5) * 1.0
    else:
        y = st(room(x))
    return y.astype(np.float32)


def voices():
    bus = np.zeros((N, 2), np.float32); vad = np.zeros(N, np.float32); caps = []
    for lid, t in tl2.LINE_AT.items():
        if lid not in tl2.VO: continue
        y = voice(lid)
        g = db(1.5) if tl2.VO[lid]['who'] == 'bolt' else 1.0
        if lid == 'c06':                              # the scream is cut off by the tear into the SURGE
            y = y[:int((tl2.SEC['D'] - t) * R)]
        add(bus, y, t, g, fi=.002, fo=.03)
        i = int(t * R); vad[i:i + len(y)] = 1
        caps.append((lid, t, t + len(y) / R))
    return bus, vad, caps


def duck(vad, att=.02, rel=.35):
    """A gain curve for the score: tl2.DUCK dB (by section) under any voice, smooth both ways."""
    g = np.empty_like(vad); cur = 0.0
    a, r = 1 - np.exp(-1 / (att * R)), 1 - np.exp(-1 / (rel * R))
    # run at 1 kHz for speed, then interpolate
    step = R // 1000; v = vad[::step]; out = np.empty(len(v))
    a, r = 1 - np.exp(-1 / (att * 1000)), 1 - np.exp(-1 / (rel * 1000))
    for k, x in enumerate(v):
        cur += (x - cur) * (a if x > cur else r); out[k] = cur
    g = np.interp(np.arange(len(vad)), np.arange(len(v)) * step, out)
    ts = np.arange(0, len(vad) / R + 1, .05); dep = np.array([tl2.duck_depth(x) for x in ts])
    dep = np.convolve(np.pad(dep, 10, mode='edge'), np.ones(21) / 21, 'valid')      # no steps at the section lines
    depth = np.interp(np.arange(len(vad)) / R, ts, dep)
    return db(depth * g).astype(np.float32)


# ---------------------------------------------------------------- design
def design(clips):
    bus = np.zeros((N, 2), np.float32)
    made = {}
    def get(name, arg):
        key = (name, arg)
        if key in made: return made[key]
        if name.startswith('game:'): a = load(os.path.join(GAME, name[5:] + '.wav'))
        elif name == 'snow': a = sfx2.tv_snow(arg)
        elif name == 'glitch': a = sfx2.glitch(.12, 30 + arg)
        elif name == 'thunk': a = sfx2.thunk(8, arg)
        elif name == 'surge_up': a = sfx2.surge_up(arg + .1)
        else: a = getattr(sfx2, name)()
        made[key] = a
        return a
    for t, name, gdb, arg in tl2.cues():
        add(bus, get(name, arg), t, db(gdb), fi=.001, fo=.01)
    for t0, t1, name, gdb, fi, fo in tl2.BEDS:
        a = {'static': lambda s: sfx2.static(s, int(t0 * 10)), 'drone': sfx2.drone, 'hum': sfx2.hum}[name](t1 - t0)
        add(bus, a, t0, db(gdb), fi=fi, fo=fo)
    # the clips' own sound
    for t0, t1, clip, at, look in tl2.SHOTS:
        if clip not in tl2.CLIP_GAIN: continue
        p = os.path.join(clips, clip + '.wav')
        if not os.path.exists(p): print('no sound for', clip); continue
        a = load(p); a = a[int(at * R):int((at + t1 - t0) * R)]
        add(bus, a, t0, db(tl2.CLIP_GAIN[clip]), fi=.01, fo=.04)
    return bus


# ---------------------------------------------------------------- master
def lufs(x):
    import pyloudnorm
    return pyloudnorm.Meter(R).integrated_loudness(x.astype(np.float64))


def true_peak(x):
    up = signal.resample_poly(x, 4, 1, axis=0)
    return 20 * np.log10(np.abs(up).max() + 1e-12)


CEIL = -2.4


def limit(x, ceiling=CEIL, look=.003, rel=.08):
    """Look-ahead peak limiter on 4x oversampled peaks, so the true peak stays under the ceiling (dBTP)."""
    from scipy.ndimage import minimum_filter1d
    c = db(ceiling)
    up = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(1)
    pk = up[:len(x) * 4].reshape(-1, 4).max(1)
    pk = np.pad(pk, (0, len(x) - len(pk)), constant_values=0)
    need = np.minimum(1, c / np.maximum(pk, 1e-9))
    L = max(2, int(look * R))
    g = minimum_filter1d(need, 2 * L + 1)               # every peak is seen L samples ahead
    B = 64; nb = (len(g) + B - 1) // B                  # release: block by block, never above what a block needs
    gb = np.pad(g, (0, nb * B - len(g)), constant_values=1).reshape(nb, B).min(1)
    r = 1 - np.exp(-B / (rel * R)); cur = 1.0; sm = np.empty(nb)
    for k in range(nb):
        cur = gb[k] if gb[k] < cur else cur + (gb[k] - cur) * r
        sm[k] = cur
    g = np.minimum(g, np.repeat(sm, B)[:len(g)])
    g = np.convolve(g, np.ones(L) / L, 'same')          # smooth the attack (the min filter is wider, so still safe)
    return x * g[:, None]


def main(clips, outp):
    sc = score()
    vo, vad, caps = voices()
    sc *= duck(vad)[:, None]
    de = design(clips)
    mix = sc + vo + de
    t = np.arange(N) / R
    mix[t > tl2.END] = 0
    L0 = lufs(mix); mix *= db(-14 - L0)
    for it in range(4):
        mix = limit(mix, CEIL)
        L1 = lufs(mix)
        if abs(L1 + 14) < .1: break
        mix *= db(-14 - L1)
    mix = limit(mix, CEIL)
    rep = dict(lufs=round(lufs(mix), 2), true_peak=round(true_peak(mix), 2), seconds=tl2.END,
               score_lufs=round(lufs(sc), 2), vo_lufs=round(lufs(vo), 2))
    out = mix[:int(tl2.END * R)].astype(np.float32)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', outp],
                   input=out.tobytes(), check=True)
    for name, bus in (('score', sc), ('vo', vo), ('design', de)):   # stems, for checking
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le',
                        os.path.join(tl2.WORK, f'stem_{name}.wav')], input=np.clip(bus[:int(tl2.END * R)], -1, 1).astype(np.float32).tobytes(), check=True)
    json.dump(dict(rep, captions=caps), open(os.path.join(tl2.WORK, 'mix.json'), 'w'), indent=1)
    print(rep)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(tl2.WORK, 'mix.wav'))
