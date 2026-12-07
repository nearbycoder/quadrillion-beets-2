"""Designs one ElevenLabs voice per character and picks the best of three previews.

  ELEVENLABS_API_KEY=... uv run --with numpy --with librosa python blender/voice_design.py [who ...] [--pick]

Each character auditions with lines of their own (so the preview is the character, not a generic hello). The three
previews go to build/voice-previews/<who>_<n>.mp3. --pick then measures each preview's pitch and brightness, and keeps the
one nearest the character's target that is also furthest from the voices already chosen, so no two characters sound
alike; it saves that voice and writes its id to build/voice-ids.json, which blender/voice.py uses.
"""
import base64, json, os, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = json.load(open(os.path.join(ROOT, 'design', 'audio.json')))
PREV = os.path.join(ROOT, 'build', 'voice-previews')
IDS = os.path.join(ROOT, 'build', 'voice-ids.json')
API = 'https://api.elevenlabs.io/v1'
CLEAN = ' Studio-quality recording, close microphone, clean audio, no background noise.'
# Target median pitch (Hz) and how bright/airy (spectral centroid, Hz) each character should be.
TARGET = {'bolt': (150, 2600), 'trix': (240, 2900), 'mayor': (105, 1700), 'tilly': (185, 2000), 'prof': (165, 2700),
          'mother': (95, 1500), 'captain': (95, 1800), 'sven': (110, 1600), 'dusty': (130, 2300), 'dj': (90, 1500)}


def call(path, body):
    q = urllib.request.Request(API + path, json.dumps(body).encode(),
                               {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(q, timeout=300) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read()[:400]
            if e.code in (429, 500, 502, 503) and attempt < 3: time.sleep(5 * (attempt + 1)); continue
            raise SystemExit(f'ElevenLabs {path}: {e.code} {msg!r}')


def lines_of(who):
    d = json.load(open(os.path.join(ROOT, 'design', 'dialogue.json')))
    ls = [l[1] for t in d['talks'] for l in t['lines'] if l[0] == who]
    ls += [l[1] for r in d['radio'] for l in r['lines'] if l[0] == who]
    ls += [l[1] for c in d['cutscenes'].values() for l in c if l[0] == who]
    ls += [x if isinstance(x, str) else x[1] for x in d['barks'].get(who, [])]
    text = ''
    for l in sorted(set(ls), key=len, reverse=True):
        if len(text) + len(l) > 420: continue
        text += (' ' if text else '') + l
    while len(text) < 120: text += ' ' + text   # the design call wants 100+ characters
    return text[:1000]


def design(who):
    cfg = AUDIO['voices'][who]
    body = dict(voice_description=cfg['design'] + CLEAN, text=lines_of(who), auto_generate_text=False,
                model_id='eleven_ttv_v3', guidance_scale=5, loudness=0.5)
    try:
        r = call('/text-to-voice/design', body)
    except SystemExit as e:
        print('design v3 failed, falling back:', e)
        r = call('/text-to-voice/create-previews', dict(voice_description=cfg['design'] + CLEAN, text=lines_of(who)))
    os.makedirs(PREV, exist_ok=True)
    meta = []
    for n, p in enumerate(r['previews']):
        f = os.path.join(PREV, f'{who}_{n}.mp3')
        open(f, 'wb').write(base64.b64decode(p['audio_base_64']))
        meta.append(dict(file=f, id=p['generated_voice_id']))
    json.dump(meta, open(os.path.join(PREV, f'{who}.json'), 'w'), indent=1)
    print(f'{who}: {len(meta)} previews')


def features(f):
    import librosa, numpy as np
    y, sr = librosa.load(f, sr=22050)
    f0 = librosa.pyin(y, fmin=60, fmax=500, sr=sr)[0]
    f0 = float(np.nanmedian(f0)) if np.any(~np.isnan(f0)) else 0
    c = float(np.median(librosa.feature.spectral_centroid(y=y, sr=sr)))
    return f0, c


def pick(whos):
    import math
    ids = json.load(open(IDS)) if os.path.exists(IDS) else {}
    chosen = json.load(open(os.path.join(PREV, 'chosen.json'))) if os.path.exists(os.path.join(PREV, 'chosen.json')) else {}
    for who in whos:
        meta = json.load(open(os.path.join(PREV, f'{who}.json')))
        tf, tc = TARGET[who]
        best = None
        for m in meta:
            f0, c = features(m['file'])
            near = abs(math.log2(max(f0, 1) / tf)) + .5 * abs(math.log2(c / tc))
            far = min([abs(math.log2(max(f0, 1) / v[0])) + .5 * abs(math.log2(c / v[1])) for k, v in chosen.items() if k != who] or [1])
            score = near - .6 * min(far, .5)
            print(f'  {who} {os.path.basename(m["file"])}: pitch {f0:.0f} Hz, brightness {c:.0f} Hz, score {score:.2f}')
            if best is None or score < best[0]: best = (score, m, f0, c)
        _, m, f0, c = best
        v = None
        for path, body in (('/text-to-voice', dict(voice_name=f'Beets2 {who}', voice_description=AUDIO['voices'][who]['design'],
                                                    generated_voice_id=m['id'])),
                           ('/text-to-voice/create-voice-from-preview', dict(voice_name=f'Beets2 {who}',
                                                                             voice_description=AUDIO['voices'][who]['design'],
                                                                             generated_voice_id=m['id']))):
            try:
                v = call(path, body); break
            except SystemExit as e:
                print('  create failed on', path, e)
        if not v: raise SystemExit(f'could not save a voice for {who}')
        ids[who] = v['voice_id']; chosen[who] = (f0, c)
        json.dump(ids, open(IDS, 'w'), indent=1); json.dump(chosen, open(os.path.join(PREV, 'chosen.json'), 'w'), indent=1)
        print(f'{who}: kept {os.path.basename(m["file"])} -> {v["voice_id"]}')


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    whos = args or list(AUDIO['voices'])
    if '--pick' in sys.argv: pick(whos)
    else:
        for w in whos: design(w)
