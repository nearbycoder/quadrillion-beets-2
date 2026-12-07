"""Radio Beetsburg: every spoken line of the second trailer, machine-readable (lane TR2-A).

Read by vo.py (voice takes), vo_qa.py (Whisper check) and the stage-2 edit. SCRIPT.md is the readable version.

Timing is on the score's grid: 128 bpm, a bar is 1.875 s, a beat 0.46875 s (score.py, MUSIC.md). `at` is where the first
word should land in the cut (seconds from the first frame), `fit` the room before the next thing that matters. Section
starts: A 0, B 9.375, C 24.375, D 39.375, E 58.125, F 65.625, G 80.625, end of music 90.0.

text      what is sent to eleven_v3, with its audio tags in [brackets]. Written in sentence case: Bolt's capitals are for
          captions only (see `cap`), as in blender/voice.py's spoken().
cap       the caption as it appears on screen (lower-thirds and the site's .vtt); None = same as text without tags
reuse     the in-game line this is cut from or matches (design/dialogue.json key), so the game's own recording
          (game/Assets/Resources/Voice/<key>.mp3) is a fallback take
radio     how the line is heard: 'studio' (Bolt dry, close), 'remote' (the cast down a phone line), 'air' (full band, the drop)
note      delivery notes for the take and the edit
"""
BPM, BAR = 128, 60 / 128 * 4
SECTIONS = [('A', 'DEAD AIR', 0.0), ('B', 'THE BULLETIN', 9.375), ('C', 'LIVE FROM...', 24.375), ('D', 'SURGE', 39.375),
            ('E', 'THE STORM', 58.125), ('F', 'POWER ON', 65.625), ('G', 'SIGN-OFF', 80.625), ('-', 'END', 90.0)]

# (id, speaker, text, at, fit, reuse, radio, note, cap)
LINES = [
    # ---- A: DEAD AIR. Static, a tuning sweep finds a carrier; Bolt, close and dry, over a dark, dead Beetsburg
    ('a01', 'bolt', 'This is Radio Beetsburg. [short pause] If you can hear this... you have electricity.', 1.2, 4.2, None, 'studio',
     'Flat, unhurried, a station ident read for the hundredth time. The pause before "you have electricity" is the joke landing.', None),
    ('a02', 'bolt', '[deadpan] Please send some.', 5.9, 2.2, None, 'studio',
     'Deader than a01. Then nothing for a bar: only hum and the sputtering lamp (A02).', None),

    # ---- B: THE BULLETIN. A news-desk read over "archive" of the Big Zap and the beets coming up
    ('b01', 'bolt', 'Here is the news. Three nights ago, the Big Zap hit the Beetaloo.', 9.6, 3.9, 'bolt_hub_1', 'studio',
     'Newsreader cadence, a little brighter: he has been waiting to say "here is the news". Hits "Big Zap" on the lightning (B02).', None),
    ('b02', 'bolt', 'Every volt in the grid went into the ground.', 13.7, 2.4, 'bolt_hub_1', 'studio', 'Straight. The strike into the field (B03) lands on "ground".', None),
    ('b03', 'bolt', 'The ground did not know what to do with it. [short pause] So it grew beets.', 16.3, 3.3, 'bolt_hub_2', 'studio',
     'The beets burst up on "beets". A beat of air before it.', None),
    ('b04', 'bolt', 'Two hundred and fifty-six thousand... and eighty-eight of them.', 19.8, 3.0, 'bolt_hub_2', 'studio',
     'Reading a very long number off a very small display. The on-screen counter rolls to 256,088 with him.', 'TWO HUNDRED AND FIFTY-SIX THOUSAND AND EIGHTY-EIGHT OF THEM.'),
    ('b05', 'bolt', '[proudly] I counted them. Twice.', 22.9, 1.6, 'bolt_hub_3', 'studio', 'Pride, at robot strength (barely any).', None),

    # ---- C: LIVE FROM... Bolt throws to the cast, each a news remote with a lower-third. Mother Mandrake's scream blows the signal
    ('c00', 'bolt', 'We go live to the Mayor.', 24.5, 1.4, None, 'studio', 'The newsreader handing over. Quick.', None),
    ('c01', 'mayor', '[indignant] The council is furious. [beat] I am the council.', 26.0, 2.5, 'mayor_intro_3', 'remote',
     'Pompous, then a smaller, prouder "I am the council". Lower-third: MAYOR PARSNIP PUDDLEWORTH · LIVE FROM TOWN HALL.', None),
    ('c02', 'tilly', 'Never seen beets come up like this. [dry] Good for business.', 28.6, 2.3, 'tilly_intro_2', 'remote',
     'Unimpressed shopkeeper. The second sentence is the smile. LIVE FROM THE SHED.', None),
    ('c03', 'trix', '[excited] It didn\'t explode! It... over-sparkled.', 31.0, 2.3, 'trix_intro_2', 'remote',
     'Too fast, too close to the mic, a hard-hat bump. LIVE FROM THE SUBSTATION.', None),
    ('c04', 'prof', '[excited] Robots! Drones! Over walls! Over water! Over regulations!', 33.4, 2.8, 'prof_drone_0', 'remote',
     'Escalating; "regulations" is a little squeak. LIVE FROM THE LAB, TURBINE RIDGE.', None),
    ('c05', 'mother', '[whispers] ...closer, little root... closer...', 36.4, 1.9, 'mother_intro_0', 'remote',
     'A breathy whisper right on the mic. The picture creeps in on her face. LIVE FROM SOGGY BOTTOM BOG.', None),
    ('c06', 'mother', '[screams] AAAAAAAAAAAH!', 38.45, 1.0, 'mother_intro_1', 'remote',
     'A huge screech that clips the line: the signal blows out, the meter pins and the cut tears into the SURGE on 39.375.', 'AAAAAAAAAAAH!'),

    # ---- D: SURGE. Bolt reads the surge like a traffic report; the cast who live out there shout over their own lands and tools
    ('d01', 'bolt', '[flatly] Warning. Power surge.', 39.5, 1.4, None, 'studio', 'Alarm-flat. The SURGE ident slams on.', None),
    ('d02', 'bolt', 'Twenty tools.', 41.1, 1.0, None, 'studio', 'A list item. No excitement at all.', None),
    ('d03', 'trix', '[excited] It\'s a hoe! It\'s a lightning rod! It\'s a Zap Hoe!', 42.3, 2.5, 'trix_zaphoe_0', 'remote',
     'Building to "Zap Hoe" on the Zap Hoe chain shot. Each "it\'s" faster.', None),
    ('d04', 'sven', 'It is a jar with a tornado in it. [beat] Do not ask how.', 45.0, 2.6, 'sven_intro_3', 'remote',
     'Calm as a lake while a tornado eats a field (D08).', None),
    ('d05', 'captain', 'Nobody\'s ever boarded! [laughs] Use it on the beets!', 47.7, 2.2, 'captain_intro_5', 'remote',
     'Booming, delighted, over the Water Cannon.', None),
    ('d06', 'bolt', 'Robots. Drones. [short pause] Some of them owe me money.', 50.0, 2.3, 'radio_zone1_1', 'studio',
     'Over the robot column and the drones overhead. "Owe me money" slightly aggrieved.', None),
    ('d07', 'bolt', 'Twelve lands.', 52.4, 1.0, None, 'studio', 'Then the 12-land run: one land a beat, 52.5 to 58.1.', None),
    ('d08', 'dusty', '[cackles] Gold in them thar hills! Red gold!', 54.4, 2.0, 'dusty_intro_0', 'remote',
     'On the Borscht Canyon beat. Wheezy cackle at the top.', None),

    # ---- E: THE STORM. The plan, then the town powers down: the picture collapses like an old set switched off
    ('e01', 'bolt', 'To turn the lights back on: wake eight Thunder Stones...', 58.3, 2.7, None, 'studio', 'Slower, the score has dropped out to a pulse.', None),
    ('e02', 'bolt', '...and raise a bridge made of storm.', 61.1, 2.0, None, 'studio', 'The Storm Bridge rises on "storm".', None),
    ('e03', 'trix', '[whispers] Here it comes... here it comes...', 63.2, 1.5, 'cut_storm_bridge_0', 'remote',
     'Held breath. Then the CRT collapse (64.7-65.6): silence but the power-down whine.', None),

    # ---- F: POWER ON. The dot explodes, the score drops, the lights come back across Beetsburg and the colour floods in
    ('f01', 'bolt', 'Power level: one hundred percent. [short pause] One hundred and ten percent. [short pause] Please stand back.', 66.0, 4.6, 'cut_ending_1', 'air',
     'Full-band now (no more phone line): Bolt with the power on. Still flat, slightly faster each time.', None),
    ('f02', 'mayor', '[shouting] Ladies and gentlemen and vegetables of Beetsburg!', 71.3, 2.5, 'cut_ending_2', 'air',
     'Proclaiming from the steps. He has a speech. Nobody lets him finish it.', None),
    ('f03', 'dj', '[excited] Beetsburg! Are you ready? [shouting] This is... the Electric Beetaloo!', 74.1, 3.6, 'cut_ending_3', 'air',
     'DJ Shallot takes the broadcast over: hype-man, the drop\'s second hit lands on "Beetaloo".', None),
    ('f04', 'prof', '[excited] Exactly one hundred and twenty-eight beets per minute!', 78.0, 2.5, 'cut_ending_9', 'air',
     'True: the score is 128 bpm. A nerd\'s triumph.', None),

    # ---- G: SIGN-OFF. The logo crackles on; Bolt reads the title off the card like a station ident
    ('g01', 'bolt', 'Quadrillion Beets Two. [short pause] Electric Beetaloo.', 80.9, 2.7, None, 'air', 'Reading the card, with care, like a new word.', 'QUADRILLION BEETS 2: ELECTRIC BEETALOO.'),
    ('g02', 'bolt', 'Out now. [short pause] Free.', 83.7, 1.5, None, 'air', 'Two facts.', None),
    ('g03', 'tilly', '[incredulous] Free? [beat] Unheard of.', 85.3, 1.5, None, 'remote', 'A shopkeeper offended by the price.', None),
    ('g04', 'bolt', 'This has been Radio Beetsburg. [short pause] Go pull something.', 86.9, 2.6, None, 'studio', 'The sign-off; the carrier drops after "something".', None),
    ('g05', 'bolt', '[deadpan] ...Two hundred and fifty-six thousand... and eighty-nine.', 89.8, 3.0, 'cut_post_credits_2', 'studio',
     'The button, over the dead carrier after the music has gone: he has recounted. One more appeared.', 'TWO HUNDRED AND FIFTY-SIX THOUSAND AND EIGHTY-NINE.'),
]

FIELDS = ('id', 'who', 'text', 'at', 'fit', 'reuse', 'radio', 'note', 'cap')
ROWS = [dict(zip(FIELDS, l)) for l in LINES]
CAST = sorted({r['who'] for r in ROWS})


def caption(r):
    """The on-screen caption: `cap`, or the text without its [tags], Bolt in capitals (as in the game)."""
    import re
    t = r['cap'] or re.sub(r'\s*\[[^\]]+\]\s*', ' ', r['text']).strip()
    t = re.sub(r'\s+', ' ', t)
    return t.upper() if r['who'] == 'bolt' else t


if __name__ == '__main__':
    import json, os, sys
    ids = [r['id'] for r in ROWS]
    assert len(ids) == len(set(ids)), 'duplicate ids'
    for a, b in zip(ROWS, ROWS[1:]):
        if a['at'] + a['fit'] > b['at'] + .05: print(f"overlap: {a['id']} runs to {a['at'] + a['fit']:.2f}, {b['id']} starts {b['at']:.2f}")
    if '--md' in sys.argv:   # SCRIPT.md, the readable version: python3 lines.py --md > ../SCRIPT.md
        NAME = dict(bolt='BOLT', mayor='MAYOR', tilly='TILLY', trix='TRIX', prof='PROF', mother='MOTHER MANDRAKE',
                    captain='CAPTAIN', sven='SVEN', dusty='DUSTY', dj='DJ SHALLOT')
        HOW = dict(studio='studio (dry, close)', remote='remote (phone line)', air='on air (full band)')
        out = ['# Radio Beetsburg: the script', '',
               '*Generated from `src/lines.py` (`python3 src/lines.py --md > SCRIPT.md`); edit the lines there. Concept, look and '
               'sound: `BIBLE.md`. Score and its grid: `MUSIC.md`.*', '',
               f'{len(ROWS)} lines, {len(CAST)} voices, 128 bpm (a bar is 1.875 s). Bolt hosts; the cast come in as remote reports. '
               'Text is what eleven_v3 is sent: the words in [brackets] are v3 audio tags, not spoken. `at` is where the first word lands '
               'in the cut, `fit` the room it has. *Reuse* names the in-game line it is cut from or matches '
               '(`design/dialogue.json`), whose game recording is a fallback take.', '']
        for k, (sid, title, t0) in enumerate(SECTIONS[:-1]):
            t1 = SECTIONS[k + 1][2]
            out += [f'## {sid}. {title}  ({t0:.3f}-{t1:.3f} s, bars {round(t0 / BAR) + 1}-{round(t1 / BAR)})', '']
            rows = [r for r in ROWS if t0 <= r['at'] < t1]
            out += ['| id | at | fit | who | line | heard as | reuse |', '|---|---|---|---|---|---|---|']
            for r in rows:
                out.append(f"| {r['id']} | {r['at']:.2f} | {r['fit']:.1f} | **{NAME[r['who']]}** | {r['text'].replace('|', '/')} | "
                           f"{HOW[r['radio']]} | {r['reuse'] or ''} |")
            out += [''] + [f"- **{r['id']}** {r['note']}" + (f" Caption: *{caption(r)}*" if r['cap'] else '') for r in rows] + ['']
        out += ['## Captions', '', 'Burnt into the lower band and written to the site\'s `.vtt` (Bolt in capitals, as in the game).', '']
        out += [f"- `{r['at']:6.2f}` {caption(r)}" for r in ROWS]
        print('\n'.join(out))
    elif '--json' in sys.argv:
        json.dump([dict(r, caption=caption(r)) for r in ROWS], sys.stdout, indent=1)
    else:
        for r in ROWS: print(f"{r['at']:6.2f} {r['id']} {r['who']:7} {caption(r)}")
        print(len(ROWS), 'lines,', len(CAST), 'voices:', ', '.join(CAST))
