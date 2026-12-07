"""Records the soundtrack with ElevenLabs Music and cuts each track into a seamless loop.

  ELEVENLABS_API_KEY=... uv run --with numpy --with librosa --with soundfile python blender/music.py record farm cave
  uv run --with numpy --with librosa --with soundfile python blender/music.py loop

Takes are kept in build/music-source. The loops go to game/Assets/Score, which is not in the repository: ElevenLabs allows
its music in the game, but not as files for other people to reuse. Without them the game plays the two tracks from audio.py."""
import glob, json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(ROOT, 'build', 'music-source'), os.path.join(ROOT, 'game', 'Assets', 'Score', 'Resources', 'Score')
SR = 44100
# The sequel's cues, styles and parts live in design/audio.json (written by design/src/audio.py).
AUDIO = json.load(open(os.path.join(ROOT, 'design', 'audio.json')))['music']
STYLE, AVOID = AUDIO['style'], AUDIO['avoid']
TRACKS = {k: (c['styles'], c['parts'], c.get('loop', True)) for k, c in AUDIO['cues'].items()}
MODEL = os.environ.get('MUSIC_MODEL', 'music_v1')
# The marketing trailer's score (not a game cue: it stays in build/music-source). Sections are timed for the edit.
TRAILER = (['C major', '118 bpm', 'cinematic trailer music for a joyful farming adventure game', 'full orchestra', 'brass section',
            'banjo', 'accordion', 'taiko drums', 'analog synth arpeggios', 'big confident hits on the downbeats', 'a bright, catchy four-note signature motif'],
           [('Cold Open', 10000, 'mysterious electric hum, sparse single plucked banjo notes, soft crackles of static, a held breath'),
            ('Hometown', 20000, 'a warm cozy accordion and banjo tune, bouncy and charming, pizzicato strings, light percussion'),
            ('Adventure', 28000, 'driving full orchestra with banjo and taiko, the signature motif on brass, energy rising section by section'),
            ('Storm Build', 10000, 'tension build, timpani roll, rising strings and a wordless choir, a huge riser into a stop'),
            ('Big Drop', 16000, 'triumphant euphoric full theme, brass and soaring strings, synth arpeggios, banjo, big hits on every bar'),
            ('Logo Sting', 8000, 'one final huge hit then a sparkling electric shimmer that rings out to silence')])
QUALITY = ['high-fidelity studio production', 'polished professional mix', 'rich stereo image']


def unname(t):
    for a, b in (('the sequel\'s signature: a bright four-note \\"Bee-ta-loo\\" motif', 'a bright, catchy four-note signature motif'),
                 ('four-note \\"Bee-ta-loo\\" motif', 'four-note signature motif'), ('\\"Bee-ta-loo\\" motif', 'signature motif'), ('a crowd chant of \\"Bee-ta-loo!\\"', 'a joyful crowd chant'),
                 ('\\"Bee-ta-loo!\\"', 'a joyful chant'), ('Bee-ta-loo', 'signature'), ('Beetaloo', 'the party')):
        t = t.replace(a, b)
    return t


def record(name, seed):
    if name == 'trailer':
        body = dict(model_id=MODEL, seed=seed, composition_plan=dict(
            positive_global_styles=[x for x in STYLE if 'background' not in x and 'leaves space' not in x] + QUALITY + TRAILER[0],
            negative_global_styles=AVOID,
            sections=[dict(section_name=n, positive_local_styles=[p], negative_local_styles=[], duration_ms=ms, lines=[])
                      for n, ms, p in TRAILER[1]]))
        return send(name, seed, body)
    styles, parts, looped = TRACKS[name]
    avoid = AVOID
    if name == 'party':   # the one track with voices: a group chant of the word only (design/audio.json party_vocal)
        avoid = [a for a in AVOID if a not in ('vocals', 'singing')] + ['solo singer', 'verses', 'words other than Beetaloo']
    ms = 36000 if looped else 7500   # looped cues: 4 x 36 s, cut to a loop later; the bridge is a 30 s one-shot
    sec = ('Theme', 'Variation', 'Interlude', 'Theme Return') if looped else ('Storm', 'Rise', 'Triumph', 'Hold')
    body = dict(model_id=MODEL, seed=seed, composition_plan=dict(
        positive_global_styles=STYLE + QUALITY + styles, negative_global_styles=avoid,
        sections=[dict(section_name=n, positive_local_styles=[p], negative_local_styles=[], duration_ms=ms, lines=[])
                  for n, p in zip(sec, parts)]))
    if os.environ.get('PLAIN'): body = json.loads(unname(json.dumps(body)))   # start without the motif's name
    return send(name, seed, body)


def send(name, seed, body):
    q = urllib.request.Request('https://api.elevenlabs.io/v1/music?output_format=mp3_48000_192', json.dumps(body).encode(),
                               {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    data = None
    plain = False
    for attempt in range(8):
        try:
            with urllib.request.urlopen(q, timeout=900) as r: data = r.read(); break
        except urllib.error.HTTPError as e:
            msg = e.read()
            if e.code == 429 or e.code >= 500:
                time.sleep(15 * (attempt + 1)); continue
            try: d = json.loads(msg)['detail']
            except Exception: return f'{name} {seed}: {e.code} {msg[:400]}'
            if isinstance(d, dict) and d.get('status') == 'bad_composition_plan' and not plain:
                # the named motif reads as a reference to an existing song: say what it is instead of what it's called
                print(f'{name}: plan refused ({(d.get("data") or {}).get("reason")}), retrying without the motif name', flush=True)
                plain = True
                body = json.loads(unname(json.dumps(body)))
                q = urllib.request.Request(q.full_url, json.dumps(body).encode(), dict(q.header_items()))
                continue
            return f'{name} {seed}: {e.code} {msg[:400]}'
    if data is None: return f'{name} {seed}: gave up'
    open(f'{RAW}/{name}_{seed}.mp3', 'wb').write(data)
    return f'{name} {seed}: {len(data) // 1024} KB'


def safe(name, seed):
    try: return record(name, seed)
    except Exception as e: return f'{name} {seed}: failed {e!r}'


def oneshot(path):
    """A cue that plays once (the bridge): kept whole, levelled like the loops, with a short fade at the very end."""
    import librosa, numpy as np, soundfile as sf
    y = librosa.load(path, sr=SR, mono=False)[0]
    n = int(.8 * SR); y[:, -n:] *= np.linspace(1, 0, n)
    rms = np.sqrt((y ** 2).mean()); y *= min(.1 / rms, .95 / np.abs(y).max())
    name = os.path.basename(path)[:-4].rsplit('_', 1)[0]
    os.makedirs(OUT, exist_ok=True); sf.write(f'{OUT}/{name}.wav', y.T, SR, subtype='PCM_16')
    return f'{name}: one-shot, {y.shape[1] / SR:.1f}s'


def loop(path):
    """Find two moments, far apart, that sound the same for a few seconds either side, and join the second to the first."""
    import librosa, numpy as np, soundfile as sf
    y = librosa.load(path, sr=SR, mono=False)[0]; m = y.mean(0); hop = 512; fps = SR / hop
    f = np.vstack([librosa.util.normalize(librosa.feature.chroma_cqt(y=m, sr=SR, hop_length=hop), axis=0) * 1.5,
                   librosa.util.normalize(librosa.power_to_db(librosa.feature.melspectrogram(y=m, sr=SR, hop_length=hop, n_mels=40)) + 80, axis=0)])
    f = (f - f.mean(1, keepdims=True)); f /= np.linalg.norm(f, axis=0) + 1e-9
    tempo, beats = librosa.beat.beat_track(y=m, sr=SR, hop_length=hop); n = f.shape[1]
    back, fwd = int(2.5 * fps), int(5 * fps); fade = int(1.2 * SR); best = []
    for a in beats[(beats > back) & (beats < n * .3)]:
        for b in beats[(beats > n * .62) & (beats < n - fwd)]:
            s = (f[:, a - back:a + fwd] * f[:, b - back:b + fwd]).sum(0).mean()
            best.append((s + .5 * min(0, (b - a) / fps - 105) / 105, s, a, b))   # shorter than 105 seconds gets repetitive
    _, s, a, b = max(best); a, b = int(a * hop), int(b * hop)
    w = int(.4 * SR); k = int(.04 * SR); ref = m[a - w:a + w]                      # line the two up to the sample
    c = [np.dot(ref, m[b + d - w:b + d + w]) / (np.linalg.norm(ref) * np.linalg.norm(m[b + d - w:b + d + w]) + 1e-9) for d in range(-k, k, 2)]
    b += int(np.argmax(c)) * 2 - k
    out = y[:, a:b].copy(); t = np.linspace(0, 1, fade)
    out[:, -fade:] = out[:, -fade:] * np.cos(t * np.pi / 2) + y[:, a - fade:a] * np.sin(t * np.pi / 2)
    rms = np.sqrt((out ** 2).mean()); out *= min(.1 / rms, .95 / np.abs(out).max())
    name = os.path.basename(path)[:-4].rsplit('_', 1)[0]
    os.makedirs(OUT, exist_ok=True); sf.write(f'{OUT}/{name}.wav', out.T, SR, subtype='PCM_16')
    return f'{name}: {float(np.atleast_1d(tempo)[0]):.0f} bpm, loops {a / SR:.1f}s to {b / SR:.1f}s ({(b - a) / SR:.0f}s), match {s:.2f}, wave {max(c):.2f}'


if __name__ == '__main__':
    os.makedirs(RAW, exist_ok=True)
    if sys.argv[1] == 'record':
        seed = int(os.environ.get('SEED', 1))
        with ThreadPoolExecutor(1) as e:
            for r in e.map(lambda n: safe(n, seed), sys.argv[2:] or TRACKS): print(r, flush=True)
    else:
        for n in sys.argv[2:] or TRACKS:   # a take such as farm_2, or the newest take of a track
            takes = sorted(glob.glob(f'{RAW}/{n}.mp3') or glob.glob(f'{RAW}/{n}_[0-9]*.mp3'), key=os.path.getmtime)
            if not takes: print(f'{n}: no take yet', flush=True); continue
            base = os.path.basename(takes[-1])[:-4].rsplit('_', 1)[0]
            print((loop if TRACKS.get(base, (0, 0, True))[2] else oneshot)(takes[-1]), flush=True)
