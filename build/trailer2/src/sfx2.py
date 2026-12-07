"""Radio Beetsburg's sound design, made from nothing (lane TR2-B). BIBLE.md section 6 is the brief.

Every sound here is synthesised with numpy/scipy: static, the tuning sweep, mains hum, relay clacks, the dial-tone blip,
the SURGE klaxon, signal glitches, the power-down whine, the CRT switching off, breaker thunks, the transformer coming
up, the degauss wobble and the carrier dropping out. The game's own recordings (game/Assets/Resources/Audio and the
clips' own WAVs) are used by mix2.py beside these; nothing comes from the first trailer or from ElevenLabs.

All functions return float32 stereo arrays (n, 2) at R = 48 kHz, peaking near 1 before the mix sets their level.
  uv run --with numpy --with scipy python build/trailer2/src/sfx2.py OUT_DIR    # writes every sound as a WAV to audition
"""
import os, sys
import numpy as np
from scipy import signal

R = 48000


def _n(sec): return max(1, int(round(sec * R)))
def _t(sec): return np.arange(_n(sec)) / R
def st(x, width=0.0, seed=0):
    """Mono to stereo; width > 0 decorrelates the sides a little (a short, different delay on each)."""
    x = np.asarray(x, np.float32)
    if width <= 0: return np.stack([x, x], 1)
    d = int(R * .0007 * width) + 1
    l = np.concatenate([x, np.zeros(d)])[:len(x)]; r = np.concatenate([np.zeros(d), x])[:len(x)]
    return np.stack([x * (1 - width * .3) + l * width * .3, x * (1 - width * .3) + r * width * .3], 1).astype(np.float32)
def norm(x, peak=.9):
    m = np.abs(x).max()
    return (x / m * peak).astype(np.float32) if m > 0 else x.astype(np.float32)
def bp(x, lo, hi, order=4):
    return signal.sosfilt(signal.butter(order, [lo, hi], 'bandpass', fs=R, output='sos'), x, axis=0)
def lp(x, f, order=4): return signal.sosfilt(signal.butter(order, f, 'lowpass', fs=R, output='sos'), x, axis=0)
def hp(x, f, order=4): return signal.sosfilt(signal.butter(order, f, 'highpass', fs=R, output='sos'), x, axis=0)
def env(n, a=.004, r=.02):
    e = np.ones(n); na, nr = min(n, _n(a)), min(n, _n(r))
    e[:na] = np.linspace(0, 1, na); e[n - nr:] *= np.linspace(1, 0, nr)
    return e
def decay(sec, tau): return np.exp(-_t(sec) / tau)
def sweep_bp(x, centres, q=8.0, block=256):
    """A narrow band-pass whose centre follows `centres` (one value per sample), block by block."""
    out = np.zeros_like(x); zi = None
    for i in range(0, len(x), block):
        c = float(np.clip(centres[min(i, len(centres) - 1)], 60, R / 2 - 2000))
        sos = signal.butter(2, [c / (1 + .5 / q), c * (1 + .5 / q)], 'bandpass', fs=R, output='sos')
        if zi is None: zi = np.zeros((sos.shape[0], 2))
        out[i:i + block], zi = signal.sosfilt(sos, x[i:i + block], zi=zi)
    return out


# ------------------------------------------------------------------ the radio
def static(sec, seed=0, crackle=1.0):
    """Radio static: hissing band-passed noise with a slow flutter, and crackle (sparse, uneven impulses)."""
    g = np.random.default_rng(seed); n = _n(sec)
    hiss = bp(g.normal(0, 1, n), 700, 7500, 2) * (1 + .25 * np.sin(2 * np.pi * _t(sec) * g.uniform(3, 6)))
    imp = np.zeros(n)
    k = g.random(n) < 22 * crackle / R
    imp[k] = g.choice([-1, 1], k.sum()) * g.pareto(2.2, k.sum())
    crk = bp(np.convolve(imp, np.exp(-np.arange(90) / 14), 'same'), 900, 9000, 2)
    return st(norm(hiss * .55 + crk * .9, .8), .6)


def tune(sec=1.2, seed=1, lock=1000.0):
    """A tuning sweep: a heterodyne whistle and voices of other stations through a moving narrow band-pass, sliding past
    and landing on the carrier (a 1 kHz blip, then quiet)."""
    g = np.random.default_rng(seed); t = _t(sec); n = len(t); u = t / sec
    path = lock * (1 + 1.6 * np.sin(np.pi * u * 2.6) * (1 - u) ** 1.4 + .25 * np.sin(2 * np.pi * u * 9) * (1 - u) ** 2)
    whistle = np.sin(2 * np.pi * np.cumsum(path * 1.7) / R) * (1 - u) ** .6 * .35
    chatter = bp(g.normal(0, 1, n), 200, 3000) * (np.sin(2 * np.pi * t * 7) > .2) * .6   # syllable-ish bursts: someone else's station
    noise = g.normal(0, 1, n)
    swept = sweep_bp(noise + chatter, path, q=6) * 1.4
    x = swept * (1 - u ** 4) + whistle
    b = _n(.09); s0 = n - _n(.16)
    x[s0:s0 + b] += np.sin(2 * np.pi * lock * t[:b]) * env(b, .003, .03) * .7   # the carrier blip: locked
    return st(norm(x, .85), .3)


def hum(sec, f0=50.0, seed=2, bright=1.0):
    """Mains hum: 50 Hz and its harmonics, a little unsteady."""
    t = _t(sec); g = np.random.default_rng(seed)
    wob = 1 + .002 * np.sin(2 * np.pi * t * .7)
    x = sum(a * np.sin(2 * np.pi * f0 * k * np.cumsum(wob) / R + g.uniform(0, 6)) for k, a in
            ((1, 1), (2, .55 * bright), (3, .38 * bright), (4, .2 * bright), (5, .14 * bright), (7, .06 * bright)))
    return st(norm(x, .8))


def drone(sec, seed=3):
    """The detuned AM drone under DEAD AIR: two slightly detuned A-minor sawtooths, band-limited like a cheap speaker,
    pumped by the radio's fading."""
    t = _t(sec); g = np.random.default_rng(seed)
    x = np.zeros(len(t))
    for f, a in ((110, 1), (110 * 1.0067, .8), (164.8, .45), (130.8 * 1.004, .35)):
        x += a * signal.sawtooth(2 * np.pi * f * t + g.uniform(0, 6))
    x = bp(x, 300, 2600, 2)
    fade = .65 + .35 * np.sin(2 * np.pi * t * .23 + 1) * np.sin(2 * np.pi * t * .61)
    return st(norm(x * fade, .7), .2)


def radioize(x, lo=320, hi=3300, drive=2.2):
    """The phone line / transistor radio: band-limited, a little saturated, mono."""
    m = x.mean(1) if x.ndim == 2 else x
    y = bp(m, lo, hi, 4)
    y = np.tanh(y * drive) / np.tanh(drive)
    return st(y)


# ------------------------------------------------------------------ studio furniture
def clack(seed=4):
    """A relay: two hard little clicks 28 ms apart, each with a 2.4 kHz ping and a low knock."""
    g = np.random.default_rng(seed); n = _n(.09); x = np.zeros(n)
    for k, (off, a) in enumerate(((0, 1), (.028, .7))):
        i = _n(off); m = _n(.03); t = _t(.03)
        burst = hp(g.normal(0, 1, m), 1500, 2) * np.exp(-t / .002)
        ping = np.sin(2 * np.pi * 2400 * t) * np.exp(-t / .006) * .5
        knock = np.sin(2 * np.pi * 180 * t) * np.exp(-t / .008) * .8
        x[i:i + m] += a * (burst + ping + knock)
    return st(norm(x, .9))


def blip():
    """The throw to a remote: a two-tone phone-patch blip (1.4 then 2.1 kHz, 60 ms each)."""
    x = np.concatenate([np.sin(2 * np.pi * 1400 * _t(.06)) * env(_n(.06), .004, .01),
                        np.sin(2 * np.pi * 2100 * _t(.06)) * env(_n(.06), .004, .015)])
    return st(norm(x, .8))


def klaxon(sec=1.875, beat=.46875):
    """POWER SURGE: a two-note square-wave alarm, high on the beat, low on the off-beat, band-limited and pushed."""
    t = _t(sec); half = beat / 2
    f = np.where((t // half) % 2 == 0, 880, 622)
    ph = np.cumsum(f) / R
    x = signal.square(2 * np.pi * ph, .5) * .6 + signal.square(2 * np.pi * ph * 1.005, .5) * .4
    x = lp(x, 3800, 2)
    x = np.tanh(x * 1.6) * env(len(t), .005, .15)
    return st(norm(x, .8), .4)


def glitch(sec=.12, seed=5):
    """A signal tear: 10-40 ms slices of buzz, bit-crushed noise and dropouts."""
    g = np.random.default_rng(seed); n = _n(sec); x = np.zeros(n); i = 0
    while i < n:
        m = _n(g.uniform(.008, .04)); t = _t(m / R)[:m]
        kind = g.integers(0, 4)
        if kind == 0: s = signal.square(2 * np.pi * g.uniform(80, 900) * t)
        elif kind == 1: s = np.round(g.normal(0, 1, m) * 3) / 3
        elif kind == 2: s = np.sin(2 * np.pi * g.uniform(1500, 6000) * t)
        else: s = np.zeros(m)
        x[i:i + m] = (s * g.uniform(.4, 1))[:n - i]; i += m
    return st(norm(hp(x, 120, 2) * env(n, .001, .008), .85), .8, seed)


def blowout(sec=.9, seed=6):
    """The line blows: the Mother's scream overloads it into a roar of distorted static that chokes off."""
    g = np.random.default_rng(seed); n = _n(sec); t = _t(sec)
    x = np.tanh(bp(g.normal(0, 1, n), 200, 6000, 2) * 6) * np.exp(-t / .35)
    return st(norm(x, .9), .9)


# ------------------------------------------------------------------ the power
def whine_down(sec=2.0):
    """The power going: a falling sine glide (1.4 kHz to 35 Hz) with a buzz under it."""
    t = _t(sec); u = t / sec
    f = 1400 * (35 / 1400) ** (u ** 1.3)
    ph = np.cumsum(f) / R
    x = np.sin(2 * np.pi * ph) + .25 * signal.sawtooth(2 * np.pi * ph * .5)
    x *= (1 - u ** 6) * (.4 + .6 * u ** .5)
    return st(norm(x, .8), .3)


def crt_off(seed=7):
    """A CRT switching off: the flyback's zip falling away, a sharp tick and the low thump of the degauss coil."""
    g = np.random.default_rng(seed); t = _t(.5)
    zip_ = np.sin(2 * np.pi * np.cumsum(7000 * (200 / 7000) ** np.clip(t / .16, 0, 1)) / R) * np.exp(-t / .09)
    tick = np.zeros(len(t)); tick[:_n(.003)] = g.normal(0, 1, _n(.003))
    thump = np.sin(2 * np.pi * np.cumsum(90 * (40 / 90) ** np.clip(t / .2, 0, 1)) / R) * np.exp(-t / .12)
    return st(norm(zip_ * .5 + hp(tick, 2000, 2) * .9 + thump, .9), .4)


def thunk(seed=8, f=62.0):
    """A breaker closing: a deep, short thump with a metallic click on top (one per ring of lights coming back)."""
    g = np.random.default_rng(seed); t = _t(.6)
    body = np.sin(2 * np.pi * np.cumsum(f * 1.6 * (1 / 1.6) ** np.clip(t / .05, 0, 1)) / R) * np.exp(-t / .16)
    click = hp(g.normal(0, 1, len(t)), 2500, 2) * np.exp(-t / .004) * .6
    clank = sum(np.sin(2 * np.pi * fr * t) * np.exp(-t / .03) for fr in (1830, 2770, 4130)) * .12
    return st(norm(body + click + clank, .95), .2)


def surge_up(sec=2.5):
    """The transformer coming up: hum rising from 25 to 50 Hz, getting louder and brighter, with a rising whir."""
    t = _t(sec); u = t / sec
    f0 = 25 + 25 * (1 - (1 - u) ** 2)
    x = sum(a * np.sin(2 * np.pi * k * np.cumsum(f0) / R) * (u ** (k * .3)) for k, a in ((1, 1), (2, .6), (3, .45), (4, .3), (6, .15)))
    whir = np.sin(2 * np.pi * np.cumsum(300 + 2700 * u ** 1.5) / R) * .12 * u
    return st(norm((x + whir) * np.clip(u * 3, 0, 1), .85), .5)


def degauss(seed=9):
    """The logo locking: a monitor's degauss, a low wobbling boing that settles."""
    t = _t(1.1)
    f = 70 * (1 + .08 * np.exp(-t / .3) * np.sin(2 * np.pi * 9 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / R) * (.5 + .5 * np.sin(2 * np.pi * 13 * t) * np.exp(-t / .4)) * np.exp(-t / .35)
    ring = sum(np.sin(2 * np.pi * fr * t) * np.exp(-t / .12) for fr in (523, 1046 * 1.003)) * .08
    return st(norm(x + ring, .9), .6)


def carrier(sec, f=1000.0):
    """The station's carrier: a faint steady tone under the hiss (only heard when it goes)."""
    return st(norm(np.sin(2 * np.pi * f * _t(sec)), .5))


def carrier_off(seed=10):
    """The carrier drops: a click, a half-second burst of open hiss, then nothing."""
    g = np.random.default_rng(seed); t = _t(.9)
    click = np.zeros(len(t)); click[:_n(.002)] = 1
    hiss = bp(g.normal(0, 1, len(t)), 1000, 8000, 2) * np.exp(-t / .25) * .7
    return st(norm(click + hiss, .9), .7)


def tv_snow(sec, seed=11):
    """Full-picture TV snow's sound: a bright, even white hiss."""
    g = np.random.default_rng(seed)
    return st(norm(hp(g.normal(0, 1, _n(sec)), 900, 2), .8), 1.0)


ALL = dict(static=lambda: static(3), tune=tune, hum=lambda: hum(3), drone=lambda: drone(6), clack=clack, blip=blip, klaxon=klaxon,
           glitch=glitch, blowout=blowout, whine_down=whine_down, crt_off=crt_off, thunk=thunk, surge_up=surge_up,
           degauss=degauss, carrier_off=carrier_off, tv_snow=lambda: tv_snow(1))

if __name__ == '__main__':
    import wave
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for k, f in ALL.items():
        x = (np.clip(f(), -1, 1) * 32767).astype('<i2')
        with wave.open(os.path.join(out, k + '.wav'), 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes(x.tobytes())
        print(k, f'{len(x) / R:.2f} s')
