"""Radio Beetsburg's cut, as data (lane TR2-B): where every shot, line, graphic and sound sits. edit2.py draws the picture
from it and mix2.py the sound; both import this file and nothing else decides a time.

The grid is the score's: 128 bpm (filterdisco_37 measures 128.00 against a fixed grid; librosa's "129.2" was its own
tempo quantisation: 60 * 22050 / 512 / 20 = 129.199), one beat 0.46875 s, one bar 1.875 s. The score is re-cut on bar
lines to BIBLE.md's 48-bar map (SCORE below), so the sections land where the bible put them:
  A 0 DEAD AIR   B 9.375 BULLETIN   C 24.375 LIVE FROM   D 39.375 SURGE   E 58.125 STORM   F 65.625 POWER ON
  G 80.625 SIGN-OFF   music ends 90.0; the carrier drops at 90.85 and Bolt's button runs to END.
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
WORK = os.path.join(ROOT, 'work')
BPM, BEAT = 128, 60 / 128
BAR = 4 * BEAT
FPS = 60
def bt(n): return n * BEAT          # n beats in
SEC = dict(A=0.0, B=9.375, C=24.375, D=39.375, E=58.125, F=65.625, G=80.625, MUSIC_END=90.0)
CRT = (64.6875, 65.625)            # the picture collapses to a dot on the last two beats of E
LOGO = (80.625, 82.0)              # the logo tunes in, then locks (degauss)
SLATE = 83.4
CARRIER_OFF = 90.85
END = 95.0

# ---------------------------------------------------------------- the score: source bars of score/raw/filterdisco_37.mp3
# The take is silent for its first 15.0 s (8 bars) and its sections fall 8-9 bars later than asked: bar b of the take
# starts at 15.0 + 1.875 b. Its phrases: b0-7 low-passed groove (the radio), b8-15 opening up (b15 a riser), b16-22 full
# (b23 a fill), b24-30 filtered build (b31 a riser), b32-35 the full drop (b35 a fill), b36-37 the outro, b38 its tail.
SCORE_FILE = os.path.join(ROOT, 'score', 'raw', 'filterdisco_37.mp3')
SCORE_T0 = 15.035                                           # the kick's onset lands 35 ms after the bar line
SCORE = (list(range(0, 8))                                  # B  bulletin: the thin radio groove
         + list(range(8, 16))                               # C  live from: opens up, b15 rises into the scream
         + [16, 17, 18, 19, 20, 21, 20, 21, 22, 23]         # D  surge: full, two bars looped to make ten
         + [24, 25, 30, 31]                                 # E  storm: the drop to the filtered pulse, then the last riser
         + [32, 33, 34, 33, 32, 33, 34, 35]                 # F  power on: the drop, its four bars twice
         + [36, 37, 38])                                    # G  the outro and its tail (then dead air)
SCORE_AT = SEC['B']                                         # where the first of those bars plays
SCORE_STOP = CRT[0]                                         # "the stop at the end of E is sacred": the music cuts here
# how far the score dips under a voice, by section: the full-band sections need more room
DUCK = dict(A=-7, B=-7, C=-7.5, D=-10.5, E=-8, F=-10.5, G=-7)
def duck_depth(t):
    k = max((v, n) for n, v in SEC.items() if n in DUCK and v <= t)[1] if t >= 0 else 'A'
    return DUCK[k]

# ---------------------------------------------------------------- the voice
# Line starts. The lengths are the tightened takes' (work/vo/lines.json); words, Whisper's on them (work/vo/qa2.json).
LINE_AT = dict(a01=1.25, a02=6.1,
               b01=9.42, b02=13.7, b03=16.15, b04=19.95, b05=23.48,
               c00=25.1, c01=26.5, c02=30.7, c05=34.4, c06=38.35,
               d01=39.5, d02=41.3, d03=42.45, d04=45.1, d06=49.4, d07=52.6,
               e01=58.25, e02=61.5, e03=63.55,
               f01=65.85, f02=70.6, f03=73.3, f04=78.8,
               g02=83.55, g03=85.15, g04=87.5, g05=91.3)
def _load(p, d):
    try: return json.load(open(p))
    except (OSError, ValueError): return d
VO = _load(os.path.join(WORK, 'vo', 'lines.json'), dict(lines={})).get('lines', {})
WORDS = {k: v.get('words', []) for k, v in _load(os.path.join(WORK, 'vo', 'qa2.json'), {}).items()}
def line_end(lid): return LINE_AT[lid] + VO.get(lid, {}).get('sec', 2.0)
def word_at(lid, w, k=0):
    """When a word of a line is heard (its k-th match), in trailer time."""
    hits = [x for x in WORDS.get(lid, []) if x[0].strip(',.!?').lower().startswith(w.lower())]
    return LINE_AT[lid] + (hits[k][1] if len(hits) > k else 0)

# ---------------------------------------------------------------- the picture
# (t0, t1, clip, clip time at t0, look). Clips are build/.../final/full/<clip>.mp4, 2560x1440 at 60 fps.
# look: 'off' power-off grade, 'arch' archive (off, colder, gate weave, time code), 'surge' D's in-between grade,
# 'storm' off with storm light, 'remote' the cast's reports (off, at 80%), 'on' power-on grade. Special pieces (cards, idents, the CRT, logo, slate) are in edit2.
SHOTS = [
    # A DEAD AIR: static finds the station, then the dark town
    # TR2-C: re-filmed under a low, cold moon (rim light, silhouettes) with lightning that lights the town for a moment:
    # A01 1.7 s, A02 4.4 s, A04 6.1 s, A03 8.0 s in the cut; look 'moon' (edit2.MOONLIT)
    (0.0, 3.75, 'A01', 0.5, 'moon'),
    (3.75, 5.625, 'A02', 0.9, 'moon'),
    (5.625, 7.5, 'A04', 1.0, 'moon'),
    (7.5, 9.375, 'A03', 2.8, 'moon'),            # up Bolt's radio mast to the moon: where the signal comes from (A05 read as murk)
    # B THE BULLETIN
    (9.375, 11.25, 'B01', 0.2, 'off'),
    (11.25, 14.0625, 'B02', 0.75, 'arch'),
    (14.0625, 18.75, 'B03', 0.0, 'off'),
    (18.75, 23.4375, 'B04', 0.05, 'off'),       # held a beat past the bar so the counter lands on 256,088 on screen
    (23.4375, 25.08, 'B01', 1.95, 'off'),
    # C LIVE FROM...
    (25.08, 26.25, 'CARD', 0.0, 'off'),
    (26.25, 30.47, 'C01', 0.25, 'remote'),
    (30.47, 34.22, 'C02', 0.5, 'remote'),
    (34.22, 38.2, 'C05', 0.3, 'remote'),
    (38.2, 39.375, 'C05', 3.3, 'remote'),          # punched in on her face; the scream blows the line
    # D SURGE. TR2-C: every tool POV is cut inside the moment it reads at phone size: after about 0.7 s of each the
    # harvested beets fly into the lens (the game's magnet) and the frame turns to leaves. The Scythe never read, so it is out;
    # four POVs were re-filmed nearer eye level (D01, D03, D05; D01b is TR2-B's Zap Hoe take, for its lightning chain).
    (39.375, 40.3125, 'D10', 0.75, 'surge'),    # under the POWER SURGE ident: the Tractor's clean wide field
    (40.3125, 41.25, 'D05', 0.2, 'surge'),      # "...power surge": the Water Cannon blows beets out of the ground
    (41.25, 42.1875, 'D03', 0.15, 'surge'),     # "Twenty tools": the Lasso yanks a row
    (42.1875, 42.65625, 'D01', 0.08, 'surge'),  # Trix in an inset from here: "It's a hoe!" (the Zap Hoe sparks)
    (42.65625, 43.125, 'D07', 0.92, 'surge'),   # the Boom Box's pink shockwave (lands at clip 1.25)
    (43.125, 44.0625, 'D09', 0.25, 'surge'),    # "It's a lightning rod!": the Thunder Rod goes up and the bolts land
    (44.0625, 44.53125, 'D01b', 1.05, 'surge'), # "It's a Zap Hoe!": its lightning chains across the beets
    (44.53125, 45.0, 'D04', 0.5, 'surge'),
    (45.0, 47.34375, 'D08', 0.2, 'surge'),      # Sven in an inset: the tornado jar
    (47.34375, 48.75, 'C07', 1.5, 'surge'),     # Sven full frame: "Do not ask how."
    (48.75, 49.21875, 'D06', 0.2, 'surge'),     # TR2-C: the Mole Bot (the Water Cannon now opens D)
    (49.21875, 50.15625, 'D11', 0.6, 'surge'),  # "Robots,"
    (50.15625, 52.5, 'D12', 0.5, 'surge'),      # "drones. Some of them owe me money."
] + [(52.5 + bt(k), 52.5 + bt(k + 1), f'D{13 + k}', 0.05 if k == 10 else 0.45, 'surge') for k in range(12)] + [   # 12 LANDS, one a beat (TR2-C: D23 re-filmed higher, the Cove's sea stacks from above)
    # E THE STORM
    (58.125, 61.40625, 'E01', 0.3, 'storm'),
    (61.40625, CRT[0], 'E02', 2.0, 'storm'),
    (CRT[0], CRT[1], 'CRT', 0.0, 'storm'),
    # F POWER ON. TR2-C: re-filmed so the drop is the brightest, warmest, most colourful stretch of the film. The CRT dot
    # bursts back into a line and the picture (edit2.power_on), mid-flood: F01's night turns to a low golden sun as the power
    # ring goes out (Film "skyto"), done by "one hundred percent"; every shot after it is in that light, graded 'hot'.
    (65.625, 69.375, 'F01', 1.5, 'hot'),        # the ring of lamps blooms out from the square, the crane rises
    (69.375, 70.3125, 'F03', 0.3, 'hot'),       # the Ridge: the lab lights up
    (70.3125, 71.25, 'F02', 0.2, 'hot'),        # A01's square again, lamps on, bunting, sun ("Ladies and gentlemen...")
    (71.25, 73.125, 'F04', 1.6, 'hot'),         # the Beetaloo lights from the bottom up
    (73.125, 76.875, 'F05', 0.15, 'hot'),       # DJ Shallot at sunset
    (76.875, 78.75, 'F06', 1.5, 'hot'),         # the whole island in golden light, the power's light columns racing out
    (78.75, 80.625, 'F07', 1.8, 'hot'),
    # G SIGN-OFF
    (80.625, SLATE, 'LOGO', 0.0, 'on'),
    (SLATE, CARRIER_OFF, 'SLATE', 0.0, 'on'),
    (CARRIER_OFF, END, 'BUTTON', 0.0, 'on'),
]
CLIP_OF = dict(LOGO='G01', SLATE='G01')   # the end plate under the logo and the slate

# insets: a cast member's remote in a small monitor over the action (clip, clip time at t0, t0, t1, label)
INSETS = [('C03', 0.6, 42.3, 44.53125, 'LIVE · TRIX VOLT · THE SUBSTATION'),
          ('C07', 0.4, 45.05, 47.34375, 'LIVE · SVEN SWEDE · FROSTBEET PEAKS')]
# the slate's monitor: Bolt signing off, Tilly cutting in for "Free? Unheard of."
SLATE_INSET = [(SLATE, 85.05, 'G02', 0.0, 'SIGNING OFF · BOLT, RADIO BEETSBURG'),
               (85.05, 87.42, 'C02', 1.6, 'LIVE · TILLY TURNIP · THE SHED'),
               (87.42, CARRIER_OFF, 'G02', 2.0, 'SIGNING OFF · BOLT, RADIO BEETSBURG')]

# lower-thirds: (t0, t1, name, where)
LOWER = [(26.25 + .1, 30.47, 'Mayor Puddleworth', 'TOWN HALL STEPS'),
         (30.47 + .1, 34.22, 'Tilly Turnip', 'THE SHED'),
         (34.22 + .1, 38.2, 'Mother Mandrake', 'SOGGY BOTTOM BOG'),
         (47.34375 + .05, 48.75, 'Sven Swede', 'BASE CAMP, FROSTBEET PEAKS'),
         (73.125 + .1, 76.875, 'DJ Shallot', 'VOLT ISLAND')]
LANDS = ['Allotments', 'Sugarbeet Prairie', 'Wobbly Orchard', 'Soggy Bottom Bog', 'Turbine Ridge', 'Brine Beach',
         'Frostbeet Peaks', 'Borscht Canyon', 'The Underroot', 'Volt Island', "Smuggler's Cove", 'Summit Patch']

# the station bug and the signal meter through the film
def bug_state(t):
    if t < 1.15: return 'dead'
    if t >= SEC['F']: return 'on'
    return 'live'
def meter_bars(t, rnd):
    if t < SEC['B']: return 1 if (t < 1.15 and rnd < .5) or t >= 1.15 else 0
    if t < SEC['D']: return 5 if 38.6 < t else 3
    if t < SEC['E']: return 4 if rnd < .7 else 5
    if t < SEC['F']: return max(0, int(4 * (CRT[0] - t) / (CRT[0] - SEC['E'])) + 1) if t < CRT[0] else 0
    return 5

# ---------------------------------------------------------------- the sound design cues: (t, name, gain dB, args)
def cues():
    c = [(0.0, 'snow', -14, 1.25), (0.0, 'tune', -10, 1.2), (1.05, 'game:radio_on', -10, None)]
    c += [(t, 'clack', -16, None) for t in (11.25, 14.0625, 18.75, 23.4375)]                       # the bulletin's relays
    c += [(t, 'blip', -17, None) for t in (25.08, 26.25, 30.47, 34.22, 42.3, 45.05, 47.34375, 73.125)]   # throws
    c += [(t, 'glitch', -13, s) for s, t in enumerate((24.98, 30.42, 34.17, 38.7, 38.95, 39.2))]   # signal drops / the line breaking up
    c += [(39.3, 'blowout', -9, None), (39.375, 'klaxon', -15, None)]
    c += [(CRT[0] - 2.0, 'whine_down', -14, None), (CRT[0], 'crt_off', -8, None), (CRT[1] - .55, 'surge_up', -12, .55)]
    c += [(SEC['F'] + k * BEAT, 'thunk', -6 - 2.5 * k, 58 - 3 * k) for k in range(5)]           # the lights come back, ring by ring
    c += [(69.375 + .1, 'thunk', -10, 70), (70.3125 + .1, 'thunk', -12, 66)]
    c += [(71.25 + .05, 'game:beetaloo_on', -12, None)]
    c += [(LOGO[1], 'degauss', -10, None), (CARRIER_OFF, 'carrier_off', -12, None)]
    return c
# beds: (t0, t1, name, gain dB, fade in, fade out)
BEDS = [(0.0, SEC['B'] + .5, 'static', -27, .01, 1.0), (1.1, SEC['B'] + 1.0, 'drone', -26, 1.5, 1.6),
        (0.9, CRT[0], 'hum', -34, 1.0, .05),
        (SEC['C'], SEC['D'], 'static', -38, .5, .2), (SEC['E'], CRT[0], 'static', -33, 2.0, .05),
        (CARRIER_OFF, CARRIER_OFF + 1.6, 'static', -30, .01, 1.4)]
# the clips' own sound (the game's): (shot clip, gain dB) - tools, strikes, stones, the bridge, fireworks
# TR2-C: B02 -6 -> -12: its archive thunder at 12.4 s sat on "Beetaloo" (Whisper heard "the beetle at night")
CLIP_GAIN = dict(A01=-11, A02=-11, A03=-11, A04=-11, D06=-9, D07=-9, D10=-9, D01b=-9, F02=-14, F03=-14, F06=-14, B02=-12, B03=-7, D01=-9, D02=-9, D03=-9, D04=-9, D05=-8, D08=-8, D09=-9, D11=-12, D12=-12,
                 E01=-8, E02=-9, F01=-14, F04=-12, F05=-9, F07=-14)


# ---------------------------------------------------------------- captions (burnt in, and the .vtt)
# Each line in chunks a viewer can read: (anchor, text). The anchor is the word the chunk starts on (Whisper's time for it,
# snapped to the voice onset nearest it), (word, k) for its k-th match, '@last' for the onset after the line's last pause,
# None for the line's start. Bolt in capitals, the cast in sentence case, as in the game.
CAPTIONS = {
    'a01': [(None, 'THIS IS RADIO BEETSBURG.'), ('If', 'IF YOU CAN HEAR THIS... YOU HAVE ELECTRICITY.')],
    'a02': [(None, 'PLEASE SEND SOME.')],
    'b01': [(None, 'HERE IS THE NEWS.'), ('Three', 'THREE NIGHTS AGO, THE BIG ZAP HIT THE BEETALOO.')],
    'b02': [(None, 'EVERY VOLT IN THE GRID WENT INTO THE GROUND.')],
    'b03': [(None, 'THE GROUND DID NOT KNOW WHAT TO DO WITH IT.'), ('so', 'SO IT GREW BEETS.')],
    'b04': [(None, 'TWO HUNDRED AND FIFTY-SIX THOUSAND...'), ('@last', '...AND EIGHTY-EIGHT OF THEM.')],
    'b05': [(None, 'I COUNTED THEM. TWICE.')],
    'c00': [(None, 'WE GO LIVE TO THE MAYOR.')],
    'c01': [(None, 'The council is furious.'), ('I', 'I am the council.')],
    'c02': [(None, 'Never seen beets come up like this.'), ('Good', 'Good for business.')],
    'c05': [(None, '...closer, little root... closer...')],
    'c06': [(None, 'AAAAAAAAAAAH!')],
    'd01': [(None, 'WARNING. POWER SURGE.')],
    'd02': [(None, 'TWENTY TOOLS.')],
    'd03': [(None, "It's a hoe! It's a lightning rod!"), (("it's", 2), "It's a Zap Hoe!")],
    'd04': [(None, 'It is a jar with a tornado in it.'), ('do', 'Do not ask how.')],
    'd06': [(None, 'ROBOTS. DRONES.'), ('Some', 'SOME OF THEM OWE ME MONEY.')],
    'd07': [(None, 'TWELVE LANDS.')],
    'e01': [(None, 'TO TURN THE LIGHTS BACK ON:'), ('wake', 'WAKE EIGHT THUNDER STONES...')],
    'e02': [(None, '...AND RAISE A BRIDGE MADE OF STORM.')],
    'e03': [(None, 'Here it comes... here it comes...')],
    'f01': [(None, 'POWER LEVEL: ONE HUNDRED PERCENT.'), ('110', 'ONE HUNDRED AND TEN PERCENT.'), ('Please', 'PLEASE STAND BACK.')],
    'f02': [(None, 'Ladies and gentlemen and vegetables...')],
    'f03': [(None, 'Beetsburg! Are you ready?'), ('This', 'This is... the Electric Beetaloo!')],
    'f04': [(None, 'Exactly one hundred and twenty-eight'), ('beat', 'beets per minute!')],
    'g02': [(None, 'OUT NOW. FREE.')],
    'g03': [(None, 'Free? Unheard of.')],
    'g04': [(None, 'THIS HAS BEEN RADIO BEETSBURG.'), ('Go', 'GO PULL SOMETHING.')],
    'g05': [(None, 'TWO HUNDRED AND FIFTY-SIX THOUSAND...'), ('@last', '...AND EIGHTY-NINE.')],
}
_ON = {}
def onsets(lid):
    """Voice onsets in a processed line (s from its start): loud after at least 70 ms below -36 dB of its peak."""
    if lid in _ON: return _ON[lid]
    import numpy as np
    from scipy.io import wavfile
    sr, x = wavfile.read(os.path.join(WORK, 'vo', lid + '.wav'))
    x = x.astype(np.float64); x = x.mean(1) if x.ndim > 1 else x
    n = sr // 100; e = np.sqrt(np.mean(x[:len(x) // n * n].reshape(-1, n) ** 2, 1)) + 1e-9
    loud = 20 * np.log10(e / e.max()) > -36
    on, q = [], 99
    for k, l in enumerate(loud):
        if l and q >= 7: on.append(k / 100)
        q = 0 if l else q + 1
    _ON[lid] = on
    return on
def anchor_time(lid, a):
    if a is None: return LINE_AT[lid]
    on = onsets(lid)
    if a == '@last': return LINE_AT[lid] + on[-1]
    w, k = a if isinstance(a, tuple) else (a, 0)
    clean = lambda x: x.strip(' ,.!?;:').lower()
    hits = [x[1] for x in WORDS.get(lid, []) if clean(x[0]) == w.lower() or (len(w) > 2 and clean(x[0]).startswith(w.lower()))]
    t = hits[k] if len(hits) > k else 0.0
    near = min(on, key=lambda o: abs(o - t)) if on else t
    return LINE_AT[lid] + (near if abs(near - t) < .35 else t)
def captions():
    """[(t0, t1, text, line id)] for every kept line: each chunk until the next one, or its line's end plus a little."""
    out = []
    ids = [l for l in LINE_AT if l in VO]
    for n, lid in enumerate(ids):
        ch = CAPTIONS[lid]; ts = [anchor_time(lid, a) for a, _ in ch]
        nxt = LINE_AT[ids[n + 1]] - .05 if n + 1 < len(ids) else END
        end = min(max(line_end(lid) + .25, ts[-1] + 1.1), nxt)
        for cut in (SEC['D'], CRT[0], CARRIER_OFF):         # the scream's tear, the CRT, the carrier take the words with them
            if LINE_AT[lid] < cut < end: end = cut
        for k, (a, txt) in enumerate(ch):
            out.append((round(ts[k], 3), round(ts[k + 1] if k + 1 < len(ch) else end, 3), txt, lid))
    return out
