"""Voices every spoken line in design/dialogue.json.

    python3 blender/voice.py --sync                 # only refresh the game's copy of dialogue.json (adds the voice keys)
    python3 blender/voice.py --placeholder          # macOS `say` + ffmpeg: the whole game voiced in a minute, for testing
    python3 blender/voice.py --elevenlabs           # ElevenLabs: prints the bill and stops
    ELEVENLABS_API_KEY=... python3 blender/voice.py --elevenlabs --yes [--only bolt,trix] [--limit 20] [--force]

Every run first writes game/Assets/Resources/Story/dialogue.json: design/dialogue.json with a third element on each
spoken line, its voice key. THE KEY SCHEME LIVES HERE AND ONLY HERE; the game reads the keys from that file and plays
Resources/Voice/<key>.mp3:

    talk line      <talk id>_<n>          n = index of the line in its talk ('you' lines get no key, but count)
    radio line     radio_<on>_<n>         n counts every line of every call with that "on", in file order
    cutscene line  cut_<cutscene id>_<n>
    gate line      gate_<zone>_<n>
    bark           bark_<npc>_<n>         barks are rewritten as lines [npc, text, key] like everything else

build/voice-manifest.json remembers which text and which backend made each file, so changed lines are re-voiced and
an ElevenLabs run replaces placeholders but never pays twice for the same line.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'design', 'dialogue.json')
AUDIO = os.path.join(ROOT, 'design', 'audio.json')
COPY = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Story', 'dialogue.json')
OUT = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Voice')
MANIFEST = os.path.join(ROOT, 'build', 'voice-manifest.json')
IDS = os.path.join(ROOT, 'build', 'voice-ids.json')
SR = 22050
MUTE = {'you', 'town'}  # written, never spoken


# ---------------------------------------------------------------------------------------------------- keys
def keyed():
    """design/dialogue.json with voice keys added; also writes the game's copy. Returns (data, [(key, who, text)])."""
    d = json.load(open(SRC))
    lines = []
    def tag(ls, prefix):
        for n, l in enumerate(ls):
            who, text = l[0], l[1]
            k = None if who in MUTE else f'{prefix}_{n}'
            l[2:] = [k]
            if k: lines.append((k, who, text))
    for t in d['talks']: tag(t['lines'], t['id'])
    count = {}
    for r in d['radio']:
        on = r['on']
        for l in r['lines']:
            n = count.get(on, 0); count[on] = n + 1
            k = f'radio_{on}_{n}'
            l[2:] = [k]
            lines.append((k, l[0], l[1]))
    for cid, ls in d['cutscenes'].items(): tag(ls, 'cut_' + cid)
    for z, ls in d['gates'].items(): tag(ls, 'gate_' + z)
    d['barks'] = {npc: [[npc, x] if isinstance(x, str) else x for x in b] for npc, b in d['barks'].items()}
    for npc, ls in d['barks'].items(): tag(ls, 'bark_' + npc)
    d['voice'] = 'Resources/Voice/<key>; keys made by blender/voice.py, see its docstring'
    bad = [k for k, _, _ in lines if not re.fullmatch(r'[A-Za-z0-9_]+', k)]
    if bad: sys.exit(f'bad voice keys: {bad[:5]}')
    if len({k for k, _, _ in lines}) != len(lines): sys.exit('duplicate voice keys')
    os.makedirs(os.path.dirname(COPY), exist_ok=True)
    s = json.dumps(d, indent=1, ensure_ascii=False)
    if not os.path.exists(COPY) or open(COPY, encoding='utf-8').read() != s:
        open(COPY, 'w', encoding='utf-8').write(s)
        print('wrote', os.path.relpath(COPY, ROOT))
    return d, lines


def h(who, text): return hashlib.sha1(f'{who}|{text}'.encode()).hexdigest()[:12]
def load(p, d):
    try: return json.load(open(p))
    except Exception: return d
def save(p, v):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(v, open(p, 'w'), indent=1, sort_keys=True)


def spoken(text):
    """What the voice should actually say: Bolt's capitals read as words, ellipses as pauses."""
    t = text.replace('...', '… ')
    if t.isupper() or sum(c.isupper() for c in t) > .7 * sum(c.isalpha() for c in t): t = t.lower().capitalize()
    return re.sub(r'\s+', ' ', t).strip() or '...'


# ---------------------------------------------------------------------------------------------------- placeholder
# Built-in macOS voices: (voice, words per minute, pitch factor, extra ffmpeg filter)
SAY = {
    'bolt':    ('Ralph', 175, 1.06, 'acrusher=bits=7:mode=log:aa=1:samples=2,vibrato=f=55:d=0.35,aecho=0.8:0.6:6:0.35'),
    'trix':    ('Samantha (English (US))', 215, 1.10, None),
    'mayor':   ('Daniel (English (UK))', 165, 0.93, None),
    'tilly':   ('Grandma (English (UK))', 150, 1.0, None),
    'prof':    ('Rocko (English (UK))', 230, 1.15, None),
    'mother':  ('Whisper', 125, 0.85, 'aecho=0.8:0.7:90|160:0.35|0.25'),
    'captain': ('Grandpa (English (UK))', 170, 0.88, None),
    'sven':    ('Alva', 140, 0.95, None),
    'dusty':   ('Grandpa (English (US))', 205, 1.08, None),
    'dj':      ('Eddy (English (US))', 165, 0.82, None),
}
def voices_installed():
    try: out = subprocess.run(['say', '-v', '?'], capture_output=True, text=True).stdout
    except FileNotFoundError: sys.exit('--placeholder needs macOS `say`')
    return {m.group(1) for m in re.finditer(r'^(.*?)\s+[a-z]{2,3}_[A-Z0-9]{2,3}\s+#', out, re.M)}
def placeholder(lines, man, force):
    have = voices_installed()
    if not shutil.which('ffmpeg'): sys.exit('--placeholder needs ffmpeg')
    done = 0
    with tempfile.TemporaryDirectory() as tmp:
        for k, who, text in lines:
            f = os.path.join(OUT, k + '.mp3')
            m = man.get(k)
            if not force and m and m['hash'] == h(who, text) and os.path.exists(f): continue
            v, rate, pitch, fx = SAY.get(who, ('Samantha (English (US))', 180, 1.0, None))
            if v not in have: v = 'Samantha (English (US))'
            aiff = os.path.join(tmp, 'l.aiff')
            subprocess.run(['say', '-v', v, '-r', str(rate), '-o', aiff, spoken(text)], check=True)
            # pitch without changing speed: play faster, then stretch back
            af = [f'asetrate={SR}*{pitch}', f'aresample={SR}', f'atempo={1 / pitch:.4f}'] if pitch != 1 else []
            if fx: af.append(fx)
            af += ['silenceremove=start_periods=1:start_threshold=-50dB', 'loudnorm=I=-18:TP=-2:LRA=9']
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', aiff, '-af', ','.join(af), '-ac', '1', '-ar', str(SR),
                            '-c:a', 'libmp3lame', '-b:a', '40k', f], check=True)
            man[k] = dict(who=who, text=text, hash=h(who, text), backend='placeholder')
            done += 1
            if done % 25 == 0: print(done, 'lines'); save(MANIFEST, man)
    return done


# ---------------------------------------------------------------------------------------------------- ElevenLabs
API = 'https://api.elevenlabs.io/v1'
def call(path, body=None, raw=False):
    q = urllib.request.Request(API + path, json.dumps(body).encode() if body is not None else None,
                               {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(q, timeout=300) as r:
                data = r.read()
                return data if raw else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(4 * (attempt + 1)); continue
            sys.exit(f'ElevenLabs {path}: {e.code} {e.read()[:300]!r}')
def voice_id(who, cfg, ids):
    """Voice Design once per character: describe, take the first preview, save it as a voice. Cached in build/voice-ids.json."""
    if who in ids: return ids[who]
    sample = ('Hello there! This is how I sound when I talk to you. Isn\'t it a lovely day for pulling up beets? '
              'I think so. I really, truly think so, and I hope you do too.')
    r = call('/text-to-voice/create-previews', dict(voice_description=cfg['design'], text=sample))
    gen = r['previews'][0]['generated_voice_id']
    v = call('/text-to-voice/create-voice-from-preview',
             dict(voice_name=f'Beets2 {who}', voice_description=cfg['design'], generated_voice_id=gen))
    ids[who] = v['voice_id']
    save(IDS, ids)
    print(f'designed voice for {who}: {ids[who]}')
    return ids[who]
def elevenlabs(lines, man, model, voices, force):
    ids = load(IDS, {})
    done = 0
    with tempfile.TemporaryDirectory() as tmp:
        for k, who, text in lines:
            f = os.path.join(OUT, k + '.mp3')
            if not re.search(r'[A-Za-z0-9]', text):   # a pause ("..."): nothing to say, a short silence keeps the beat
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'anullsrc=r={SR}:cl=mono', '-t', '1.2',
                                '-c:a', 'libmp3lame', '-b:a', '48k', f], check=True)
                man[k] = dict(who=who, text=text, hash=h(who, text), backend='elevenlabs')
                save(MANIFEST, man); done += 1; print(f'{done}/{len(lines)} {k} (pause)'); continue
            vid = voice_id(who, voices[who], ids)
            s = voices[who].get('settings', {})
            if model == 'eleven_v3':   # v3 takes three stabilities: 0 creative, .5 natural, 1 robust (steady voices: Bolt, Sven)
                body = dict(text=text, model_id=model,
                            voice_settings=dict(stability=1.0 if s.get('stability', .5) >= .7 else .5,
                                                similarity_boost=s.get('similarity_boost', .75)))
            else:
                body = dict(text=text, model_id=model,
                            voice_settings=dict(stability=s.get('stability', .5), similarity_boost=s.get('similarity_boost', .75),
                                                style=s.get('style', 0), use_speaker_boost=True))
            mp3 = os.path.join(tmp, 'l.mp3')
            open(mp3, 'wb').write(call(f'/text-to-speech/{vid}?output_format=mp3_44100_128', body, raw=True))
            post = {'bolt': 'acrusher=bits=9:mode=log:aa=1:samples=1,vibrato=f=55:d=0.15',
                    'mother': 'aecho=0.8:0.7:90|160:0.3|0.2'}.get(who)
            af = ([post] if post else []) + ['silenceremove=start_periods=1:start_threshold=-50dB', 'loudnorm=I=-18:TP=-2:LRA=9']
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp3, '-af', ','.join(af), '-ac', '1', '-ar', str(SR),
                            '-c:a', 'libmp3lame', '-b:a', '48k', f], check=True)
            man[k] = dict(who=who, text=text, hash=h(who, text), backend='elevenlabs')
            save(MANIFEST, man)
            done += 1
            print(f'{done}/{len(lines)} {k}')
    return done


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--sync', action='store_true', help='only write the game copy of dialogue.json')
    a.add_argument('--placeholder', action='store_true')
    a.add_argument('--elevenlabs', action='store_true')
    a.add_argument('--yes', action='store_true', help='actually spend ElevenLabs credits')
    a.add_argument('--only', help='comma-separated speakers or key prefixes')
    a.add_argument('--limit', type=int, default=0)
    a.add_argument('--force', action='store_true', help='redo lines that are already up to date')
    o = a.parse_args()
    _, lines = keyed()
    live = {k for k, _, _ in lines}
    if o.sync or not (o.placeholder or o.elevenlabs): return
    if o.only:
        want = o.only.split(',')
        lines = [l for l in lines if l[1] in want or any(l[0].startswith(w) for w in want)]
    os.makedirs(OUT, exist_ok=True)
    man = load(MANIFEST, {})
    # files for lines that no longer exist
    for f in os.listdir(OUT):
        k, ext = os.path.splitext(f)
        if ext == '.mp3' and k not in live:
            os.remove(os.path.join(OUT, f))
            if os.path.exists(os.path.join(OUT, f + '.meta')): os.remove(os.path.join(OUT, f + '.meta'))
            man.pop(k, None)
    if o.placeholder:
        n = placeholder(lines, man, o.force)
        save(MANIFEST, man)
        print(f'placeholder: {n} new lines, {len(lines)} in all, in {os.path.relpath(OUT, ROOT)}')
        return
    audio = json.load(open(AUDIO))
    todo = [l for l in lines if o.force or man.get(l[0], {}).get('backend') != 'elevenlabs'
            or man[l[0]]['hash'] != h(l[1], l[2]) or not os.path.exists(os.path.join(OUT, l[0] + '.mp3'))]
    missing = sorted({w for _, w, _ in todo if w not in audio['voices']})
    if missing: sys.exit(f'no voice in design/audio.json for: {missing}')
    if o.limit: todo = todo[:o.limit]
    chars = sum(len(t) for _, _, t in todo)
    by = {}
    for _, w, t in todo: by[w] = by.get(w, 0) + len(t)
    designs = sorted({w for _, w, _ in todo} - set(load(IDS, {})))
    print(f'{len(todo)} lines to voice ({len(lines) - len(todo)} already done), {chars:,} characters')
    for w, n in sorted(by.items(), key=lambda x: -x[1]): print(f'  {w:8} {n:6,}')
    print(f'{len(designs)} voices to design first: {", ".join(designs) or "none"}')
    # eleven_v3 and eleven_multilingual_v2 bill one credit per character. Creator plan: 100k credits for $22, so about $0.22 per 1,000.
    print(f'cost: about {chars:,} credits, roughly ${chars * 0.22 / 1000:.2f} at the Creator plan rate')
    if not todo: return
    if not o.yes: return print('nothing spent. Run again with --yes to record.')
    if 'ELEVENLABS_API_KEY' not in os.environ: sys.exit('set ELEVENLABS_API_KEY')
    n = elevenlabs(todo, man, audio.get('tts_model', 'eleven_multilingual_v2'), audio['voices'], o.force)
    print(f'elevenlabs: {n} lines recorded')


if __name__ == '__main__':
    main()
