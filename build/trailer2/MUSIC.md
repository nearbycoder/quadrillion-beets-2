# Radio Beetsburg — the score

*An original cue for the trailer, recorded with ElevenLabs Music by `src/score.py`. The plans are in that file and this is the brief in prose. Nothing here comes from the first trailer's score or the game's cues.*

## The idea

The music tells the same story as the picture: **no signal → full signal**.
- It starts as a thin, detuned, mono synth heard through a cheap transistor radio, with AM static, a tuning sweep and a lonely sub pulse.
- It builds through a dry news-desk groove into an electro-funk surge.
- Everything drops out for the storm, cuts dead as the picture collapses, and comes back as a full-width, bright, celebratory drop when the power returns.
- It ends filtered back down to the little radio, then silence for Bolt's button.

Genre: **electro / synth-funk**, all synthesisers, drum machines and funky bass. It deliberately avoids the first trailer's palette: no orchestra, brass, banjo, accordion or taiko, and no vocals of any kind, because Bolt and the cast carry the words.

## Grid

**128 bpm, 4/4. One beat = 0.46875 s, one bar = 1.875 s.**
- 128 because Prof's line f04 is "Exactly one hundred and twenty-eight beets per minute!".
- It's also a natural electro-funk and house tempo, and it gives section lengths in whole bars that land on round milliseconds.
- **Key:** A minor. The drop is asked for at "full band, bright"; the model chooses the voicing.

## Section map (this exact map is sent as the composition plan)

| # | section | bars | start (s) | length (ms) | what the music does | picture / VO it serves |
|---|---|---|---|---|---|---|
| A | **Dead Air** | 1–5 | 0.000 | 9375 | near silence: thin, detuned mono drone through a transistor radio, AM static and crackle, a slow tuning sweep finding a carrier, a lonely sub pulse, no drums | dead town at night, station bug "‑‑.‑" locking to 88.8; a01–a02 |
| B | **Bulletin** | 6–13 | 9.375 | 15000 | dry news-desk groove: muted rimshot, closed hats, a filtered bassline, still narrow and band-limited like a phone line; small analog blips; deadpan | Bolt's studio, archive Big Zap, beets ring, 256,088 counter; b01–b05 |
| C | **Live Reports** | 14–21 | 24.375 | 15000 | the groove opens up a little every two bars; quirky stabs answer each other; playful bass; short stops and restarts as if the signal drops | 8 remote reports and lower-thirds; c00–c06 (the scream at 38.45 is the last thing before D) |
| D | **Surge** | 22–31 | 39.375 | 18750 | high energy: driving funky bassline, punchy drums, fast arps and stabs, an alarm-like synth riff, a fill every two bars, one hit per bar | POWER SURGE ident, 10 tool POVs, robots, drones, 12 lands at one a beat (52.5–58.1); d01–d08 |
| E | **Storm** | 32–35 | 58.125 | 7500 | everything drops to a heartbeat bass and a filtered noise riser, then a hard stop into a bar of near silence with a power-down whine | Thunder Stones, Storm Bridge, CRT collapse 64.7–65.6; e01–e03 |
| F | **Power On** | 36–43 | 65.625 | 15000 | the drop: full band, full width and brightness, huge celebratory electro-funk groove, big bassline, bright leads and stabs, a hit every bar | the power wave, the town lighting up, the Beetaloo, DJ Shallot, the colour flood; f01–f04 |
| G | **Sign Off** | 44–48 | 80.625 | 9375 | a big final chord hit, then a sparkly shimmer filtered back down to the thin radio and a soft crackle, ending near silence | logo tunes in (80.6–82.0), end slate from 83.4, carrier off at 89.5; g01–g04 |
| — | (button) | — | 90.0 | — | no music: dead air and hiss | g05 at 89.8, the recount; out at about 92.8 |

48 bars, 90.000 s. In the plan sent to the API, each section's `positive_local_styles` is the "what the music does" text above, and each `lines` is empty.

Global styles, sent with every variant:
- `128 bpm`, `A minor`, `instrumental`;
- "trailer music for a comedy video game about a robot radio host";
- "starts thin, lo-fi and detuned and ends huge and polished";
- "tight edits on the bar lines";
- "high-fidelity studio production", "polished professional mix".

Negative styles: vocals, singing, spoken word, rap, lyrics, choir, orchestra, strings section, brass section, banjo, accordion, taiko drums, acoustic guitar, country, cinematic epic, dubstep wobble, piano ballad.

## Variants: three takes of the same plan, for the owner to choose

| variant | seed | extra global styles | expected feel |
|---|---|---|---|
| `electro` (default) | 11 | electro-funk, analog bass synth, drum machine, funky synth stabs, retro-futuristic, playful and witty | closest to "robot radio": rubbery bass, drum machine, the funniest of the three |
| `synthfunk` | 23 | synth-funk, gated reverb drums, funky clavinet, slap-style synth bass, bright polysynth chords, cheeky and upbeat | warmer and bouncier, more "band" |
| `filterdisco` | 37 | filtered disco house, four-on-the-floor kick, sidechain pumping, chopped funk guitar, resonant filter sweeps, joyful | the biggest drop: filter sweeps make the radio → full-band idea literal |

## Rules

- The prompts name no song, artist, band, film, game or motif. The account's copyright filter refuses those, and `blender/music.py` found it reads the game's motif name, "Beetaloo", as a song title. That word never appears in a music prompt.
- The key comes only from `ELEVENLABS_API_KEY`. Requests go one at a time, which keeps the account's second concurrent slot free for `vo.py`.
- Takes go to `score/raw/<variant>_<seed>.mp3`, and an existing take is never requested again. For more takes of a variant, use `--seed N`.
- Each plan sent is saved to `score/plans.json`.

```
python3 build/trailer2/src/score.py --dry-run          # 3 requests, 90.0 s each = 270 s of music, plans 8,445 characters of JSON
ELEVENLABS_API_KEY=... python3 build/trailer2/src/score.py
uv run --with numpy --with librosa python build/trailer2/src/score.py analyze
```

## After recording: check the grid

The music model doesn't hold an exact tempo: the first trailer asked for 118 bpm and got 117.45. `score.py analyze` runs librosa on every take and writes `score/<take>.json`, containing:
- the measured bpm and every beat;
- the downbeat phase;
- where the loudness steps land against the planned section starts;
- where the drop really is.

It warns if the tempo is more than 0.6 bpm away from 128. I tested it on the first trailer's score, and it read 117.45 bpm, the same as Lane P5's measurement.

The edit then cuts to **the take's measured beats**, not the ideal grid, and moves `lines.py`'s `at` times by the same mapping. The section table in `BIBLE.md` describes structure, not exact frames.

If the chosen take is far off 128, decide one of:
- use it anyway, so Prof's line is "nearly true";
- record another seed;
- time-stretch it slightly in the mix (`rubberband`, under 2%).

## Mix notes

- The score sits under the VO at about −6 dB with a fast attack and slow release, like the game's own ducking.
- In A–C a 300–3400 Hz band-pass (the "radio") opens gradually toward full band. If the model's A–B is already thin enough, leave it.
- **The stop at the end of E is sacred.** If the take's E doesn't really stop, cut the music at 64.7 and let the power-down whine carry to 65.625.
- F is full width. G's filter-down can be helped with a low-pass sweep from 86.9 to 89.5.
- The final mix is −14 LUFS integrated, −1 dBTP.
