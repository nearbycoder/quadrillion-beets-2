"""Radio Beetsburg: the trailer's original score, from ElevenLabs Music (lane TR2-A). MUSIC.md is the brief in prose.

  python3 build/trailer2/src/score.py --dry-run                     # the plans, the request count and their size; nothing sent
  ELEVENLABS_API_KEY=... python3 build/trailer2/src/score.py        # record every variant not yet recorded (one at a time)
  ELEVENLABS_API_KEY=... python3 build/trailer2/src/score.py synthfunk --seed 7
  uv run --with numpy --with librosa python build/trailer2/src/score.py analyze   # tempo, beat grid and section check per take

One 90-second cue, seven sections on a 128 bpm grid (a bar is 1.875 s, so every section is a whole number of bars and the
edit can cut on the music). It starts as a thin, detuned, mono "radio" sound and ends in a full-band electro-funk drop
when the power comes back. Three variants of the same plan in different styles, for the lead and the owner to pick from:
  electro      electro-funk: analog bass synth, drum machine, synth stabs (the default)
  synthfunk    synth-funk with gated drums and a funky clavinet
  filterdisco  filtered disco house: a four-on-the-floor kick under filter sweeps and chopped funk guitar

Prompts name no song, artist, band, film, game or motif (the account's copyright filter refuses those), and nothing of
the first trailer's score: no orchestra, brass, banjo, accordion or taiko, and no vocals. "Beetaloo" never appears in
a prompt (blender/music.py found the filter reads the game's motif name as a song).
The key comes only from ELEVENLABS_API_KEY. Requests go one at a time, which leaves the account's second slot free for
vo.py. Takes land in build/trailer2/score/raw/<variant>_<seed>.mp3; a take that exists is never requested again.
"""
import argparse, glob, json, os, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'score')
RAW = os.path.join(OUT, 'raw')
MODEL = os.environ.get('MUSIC_MODEL', 'music_v1')
BPM = 128
BAR = 60 / BPM * 4   # 1.875 s

# (name, bars, what happens). 5 + 8 + 8 + 10 + 4 + 8 + 5 = 48 bars = 90.0 s. Same map as lines.py's SECTIONS.
SECTIONS = [
    ('Dead Air', 5, 'near silence: a thin detuned mono synth drone through a cheap transistor radio, AM static and crackle, '
                    'a slow tuning sweep that finds a carrier tone, a lonely sub pulse, no drums yet'),
    ('Bulletin', 8, 'a dry news-desk groove: a muted rimshot and a closed hi-hat pattern, a filtered bassline, the band still narrow '
                    'and band-limited like it is playing down a phone line, small analog blips, steady and deadpan'),
    ('Live Reports', 8, 'the groove opens up a little each two bars, quirky synth stabs answer each other, a playful funky bass, '
                        'short stops and restarts as if the signal keeps dropping out, comic timing'),
    ('Surge', 10, 'high energy: a driving funky bassline, punchy drums, fast arpeggios and stabs, an alarm-like synth riff, '
                  'a fill every two bars, rushing forward, one hit per bar to cut picture on'),
    ('Storm', 4, 'everything drops away to a low pulsing heartbeat bass and a rising filtered noise riser, tension building, '
                 'then a hard stop into one bar of near silence with a power-down whine'),
    ('Power On', 8, 'the drop: full band at full width and brightness, a huge celebratory electro-funk groove, big bassline, '
                    'bright synth leads and stabs, wide stereo, euphoric, a hit on every bar'),
    ('Sign Off', 5, 'the groove resolves to a big final chord hit, then a sparkly synth shimmer that is filtered back down to a '
                    'thin radio sound and a soft crackle, ending in near silence'),
]
VARIANTS = {
    'electro': (11, ['electro-funk', 'analog bass synth', 'drum machine', 'funky synth stabs', 'retro-futuristic', 'playful and witty']),
    'synthfunk': (23, ['synth-funk', 'gated reverb drums', 'funky clavinet', 'slap-style synth bass', 'bright polysynth chords', 'cheeky and upbeat']),
    'filterdisco': (37, ['filtered disco house', 'four-on-the-floor kick', 'sidechain pumping', 'chopped funk guitar', 'resonant filter sweeps', 'joyful']),
}
GLOBAL = [f'{BPM} bpm', 'A minor', 'instrumental', 'trailer music for a comedy video game about a robot radio host',
          'starts thin, lo-fi and detuned and ends huge and polished', 'tight edits on the bar lines',
          'high-fidelity studio production', 'polished professional mix']
AVOID = ['vocals', 'singing', 'spoken word', 'rap', 'lyrics', 'choir', 'orchestra', 'strings section', 'brass section', 'banjo',
         'accordion', 'taiko drums', 'acoustic guitar', 'country', 'cinematic epic', 'dubstep wobble', 'piano ballad']


def plan(variant):
    seed, styles = VARIANTS[variant]
    return seed, dict(positive_global_styles=GLOBAL + styles, negative_global_styles=AVOID,
                      sections=[dict(section_name=n, positive_local_styles=[p], negative_local_styles=[],
                                     duration_ms=int(round(bars * BAR * 1000)), lines=[]) for n, bars, p in SECTIONS])


def path(variant, seed): return os.path.join(RAW, f'{variant}_{seed}.mp3')


def send(variant, seed, cp):
    body = dict(model_id=MODEL, seed=seed, composition_plan=cp)
    q = urllib.request.Request('https://api.elevenlabs.io/v1/music?output_format=mp3_48000_192', json.dumps(body).encode(),
                               {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(q, timeout=900) as r: data = r.read()
            break
        except urllib.error.HTTPError as e:
            msg = e.read()
            if e.code == 429 or e.code >= 500:
                time.sleep(15 * (attempt + 1)); continue
            return f'{variant} {seed}: {e.code} {msg[:500]!r}'   # a refused plan: read the reason, fix the words, re-run
    else:
        return f'{variant} {seed}: gave up'
    os.makedirs(RAW, exist_ok=True)
    open(path(variant, seed), 'wb').write(data)
    return f'{variant} {seed}: {len(data) // 1024} KB -> {path(variant, seed)}'


def analyze():
    """Per take: librosa's tempo and beats, the bar grid that fits them best, and where the loudness steps land against the
    plan's section starts. Writes score/<take>.json for the edit (beats, downbeat offset, measured section starts)."""
    import numpy as np, librosa
    starts = np.cumsum([0] + [b * BAR for _, b, _ in SECTIONS])
    for f in sorted(glob.glob(os.path.join(RAW, '*.mp3'))):
        y, sr = librosa.load(f, sr=22050, mono=True)
        tempo, beats = librosa.beat.beat_track(y=y, sr=sr, start_bpm=BPM, units='time')
        tempo = float(np.atleast_1d(tempo)[0])
        if len(beats) > 8:
            step = float(np.median(np.diff(beats))); bpm = 60 / step
        else:
            step, bpm = 60 / BPM, tempo
        # downbeat: the beat phase (0-3) whose beats carry the most low-end onset strength
        on = librosa.onset.onset_strength(y=librosa.effects.preemphasis(y, coef=-.97), sr=sr)
        ot = librosa.times_like(on, sr=sr)
        phase = int(np.argmax([sum(on[np.searchsorted(ot, b)] for b in beats[k::4] if np.searchsorted(ot, b) < len(on)) for k in range(4)])) if len(beats) > 8 else 0
        rms = librosa.feature.rms(y=y, hop_length=512)[0]; rt = librosa.times_like(rms, sr=sr, hop_length=512)
        db = 20 * np.log10(rms + 1e-6)
        found = []
        for t in starts[1:-1]:   # the biggest loudness change within a bar of each planned start
            w = (rt > t - BAR) & (rt < t + BAR)
            if w.sum() < 4: found.append(None); continue
            d = np.abs(np.diff(db[w])); found.append(round(float(rt[w][1:][np.argmax(d)]), 3))
        drop = starts[5]
        w = (rt > drop - 2 * BAR) & (rt < drop + 2 * BAR)
        rise = float(rt[w][np.argmax(np.diff(db[w]))]) if w.sum() > 4 else None
        rep = dict(file=os.path.basename(f), seconds=round(len(y) / sr, 2), bpm=round(bpm, 2), librosa_tempo=round(tempo, 2),
                   beats=[round(float(b), 3) for b in beats], downbeat_phase=phase,
                   first_downbeat=round(float(beats[phase]), 3) if len(beats) > phase else None,
                   planned_starts=[round(float(s), 3) for s in starts], measured_starts=found, drop_measured=rise)
        json.dump(rep, open(os.path.join(OUT, os.path.basename(f)[:-4] + '.json'), 'w'), indent=1)
        off = [None if m is None else round(float(m - p), 2) for m, p in zip(found, starts[1:-1])]
        print(f"{rep['file']:22} {rep['seconds']:6.2f}s  {bpm:6.2f} bpm (asked {BPM})  section starts off by {off}  drop at "
              f"{rise if rise is None else round(rise, 2)} (plan {drop:.3f})")
        if abs(bpm - BPM) > .6: print(f'  tempo is {bpm:.2f}, not {BPM}: retime the edit from this file\'s beats, and Prof\'s '
                                       f'"128 beets per minute" (f04) is then only nearly true')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('what', nargs='*', help='variants (default: all) or "analyze"')
    a.add_argument('--seed', type=int, help='another take of a variant with this seed')
    a.add_argument('--dry-run', action='store_true')
    o = a.parse_args()
    if o.what == ['analyze']: return analyze()
    names = o.what or list(VARIANTS)
    bad = [n for n in names if n not in VARIANTS]
    if bad: sys.exit(f'unknown variants {bad}; have {list(VARIANTS)}')
    todo = []
    for n in names:
        seed, cp = plan(n)
        seed = o.seed if o.seed is not None else seed
        if os.path.exists(path(n, seed)): print(f'{n} {seed}: have it'); continue
        todo.append((n, seed, cp))
    total_ms = sum(s['duration_ms'] for s in plan(names[0])[1]['sections'])
    chars = sum(len(json.dumps(cp)) for _, _, cp in todo)
    print(f'{len(todo)} music requests (one at a time), {total_ms / 1000:.1f} s each = {len(todo) * total_ms / 1000:.0f} s of music; '
          f'plans {chars:,} characters of JSON in all; model {MODEL}')
    for n, seed, cp in todo:
        print(f'  {n:12} seed {seed:3}  ' + ', '.join(cp['positive_global_styles'][len(GLOBAL):]))
    print('  sections: ' + ' | '.join(f"{s['section_name']} {s['duration_ms']}" for s in plan(names[0])[1]['sections']))
    if o.dry_run or not todo: return
    if 'ELEVENLABS_API_KEY' not in os.environ: sys.exit('set ELEVENLABS_API_KEY')
    os.makedirs(RAW, exist_ok=True)
    json.dump({n: dict(seed=s, model_id=MODEL, composition_plan=cp) for n, s, cp in todo}, open(os.path.join(OUT, 'plans.json'), 'w'), indent=1)
    for n, seed, cp in todo: print(send(n, seed, cp), flush=True)


if __name__ == '__main__':
    main()
