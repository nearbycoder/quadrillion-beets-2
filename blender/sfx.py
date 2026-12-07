"""Records the game's sound effects with ElevenLabs (text to sound v2): the first game's set (blender/sfx_prompts.json)
and the sequel's new ones (design/audio.json "sfx").

  uv run --with numpy --with librosa --with soundfile python blender/sfx.py --list          # names, takes, seconds; free
  ELEVENLABS_API_KEY=... uv run --with numpy --with librosa --with soundfile python blender/sfx.py [names...] [--new] [--old]

A sound that already has files is re-recorded take for take and matched in loudness to the file it replaces (the mix was
tuned on those). A new sound gets <name>.wav (one take) or <name>_1.wav... and is levelled to the median of the existing
one-shots, or of the ambience for loops. Raw takes are kept in build/sfx-source.
"""
import glob, json, os, sys, tempfile, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Audio')
RAW = os.path.join(ROOT, 'build', 'sfx-source')
OLD = json.load(open(os.path.join(HERE, 'sfx_prompts.json')))                     # name: [text, seconds, takes]
NEW = json.load(open(os.path.join(ROOT, 'design', 'audio.json')))['sfx']          # name: {prompt, seconds, variants}
SR = 44100
SKIP = {'music_day', 'music_cave'}
LOOP = lambda n: n.startswith('amb_') or n in ('vacuum', 'tractor_loop', 'rain_loop')
CLEAN = ', high quality, clean and crisp, isolated sound effect, no music, no voices'
CLEAN_LOOP = ', high quality, seamless continuous loop, no music, no voices'


def jobs():
    """[(name, prompt, seconds, [files])] for every sound the game has or wants."""
    out = []
    for n, (text, sec, takes) in OLD.items():
        if n in SKIP: continue
        out.append((n, text, sec, takes))
    for n, c in NEW.items():
        if n not in OLD: out.append((n, c['prompt'], c['seconds'], c['variants']))
    res = []
    for n, text, sec, takes in out:
        have = sorted(glob.glob(f'{OUT}/{n}.wav') + glob.glob(f'{OUT}/{n}_[0-9].wav'))
        files = have or ([f'{OUT}/{n}.wav'] if takes == 1 else [f'{OUT}/{n}_{i}.wav' for i in range(1, takes + 1)])
        res.append((n, text, float(sec), files, bool(have)))
    return res


def record(text, seconds, loop):
    body = dict(text=text + (CLEAN_LOOP if loop else CLEAN), duration_seconds=max(.5, min(30, seconds)),
                prompt_influence=.55, model_id='eleven_text_to_sound_v2', loop=loop)
    q = urllib.request.Request('https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_192', json.dumps(body).encode(),
                               {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(q, timeout=300) as r: return r.read()
        except urllib.error.HTTPError as e:
            msg = e.read()[:300]
            if e.code in (429, 500, 502, 503) and attempt < 4: time.sleep(10 * (attempt + 1)); continue
            raise RuntimeError(f'{e.code} {msg!r}')


def trim(y, longest):
    import numpy as np
    env = np.abs(y); y = y[max(0, int(np.argmax(env > env.max() * .06)) - 180):][:longest]
    env = np.abs(y); y = y[:len(y) - int(np.argmax(env[::-1] > env.max() * .006))]
    n = min(len(y) // 2, int(SR * .08)); y[-n:] *= np.linspace(1, 0, n) ** 1.5
    return y


def loud(y):   # the loudest 60 ms
    import numpy as np
    n = int(SR * .06); return float(np.sqrt(np.convolve(y ** 2, np.ones(n) / n, 'same').max()) + 1e-9)


def rms(y):
    import numpy as np
    return float(np.sqrt((y ** 2).mean()) + 1e-9)


def refs():
    """Typical levels of the files the mix was tuned on: one-shots by their loudest 60 ms, loops by RMS."""
    import librosa, numpy as np
    shots, loops = [], []
    for f in glob.glob(f'{OUT}/*.wav'):
        n = os.path.basename(f)[:-4].rstrip('0123456789').rstrip('_')
        if n in SKIP: continue
        y = librosa.load(f, sr=SR)[0]
        (loops if LOOP(n) else shots).append(rms(y) if LOOP(n) else loud(y))
    return float(np.median(shots)), float(np.median(loops)) if loops else .05


def make(job, ref):
    import librosa, numpy as np, soundfile as sf
    n, text, sec, files, existed = job
    os.makedirs(RAW, exist_ok=True)
    done = []
    for i, f in enumerate(files):
        loop = LOOP(n)
        data = record(text, sec, loop)
        raw = os.path.join(RAW, f'{os.path.basename(f)[:-4]}.mp3'); open(raw, 'wb').write(data)
        y = librosa.load(raw, sr=SR)[0]
        if existed and os.path.exists(f):
            old = librosa.load(f, sr=SR)[0]
            if not loop: y = trim(y, int(max(len(old) * 1.25, SR * sec * 1.1)))
            gain = (rms(old) / rms(y)) if loop else (loud(old) / loud(y))
        else:
            if not loop: y = trim(y, int(SR * sec * 1.15))
            gain = (ref[1] / rms(y)) if loop else (ref[0] / loud(y))
        y = y * min(gain, .93 / (np.abs(y).max() + 1e-9))
        sf.write(f, y, SR, subtype='PCM_16')
        done.append(os.path.basename(f))
    return f'{n}: {", ".join(done)}'


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    js = jobs()
    if '--new' in sys.argv: js = [j for j in js if not j[4]]
    if '--old' in sys.argv: js = [j for j in js if j[4]]
    if args: js = [j for j in js if j[0] in args]
    secs = sum(j[2] * len(j[3]) for j in js)
    print(f'{len(js)} sounds, {sum(len(j[3]) for j in js)} takes, {secs:.0f} s of audio '
          f'({sum(1 for j in js if j[4])} replace existing files, {sum(1 for j in js if not j[4])} new)')
    if '--list' in sys.argv:
        for j in js: print(f'  {j[0]:16} {len(j[3])} x {j[2]:.1f}s  {"replace" if j[4] else "NEW"}  {j[1][:70]}')
        sys.exit()
    ref = refs()
    print(f'levels: one-shot peak {ref[0]:.3f}, loop rms {ref[1]:.3f}')
    with ThreadPoolExecutor(int(os.environ.get('SFX_JOBS', 1))) as e:
        for r in e.map(lambda j: (lambda: make(j, ref))() if True else None, js):
            print(r, flush=True)
