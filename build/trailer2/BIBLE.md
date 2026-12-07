# Radio Beetsburg — the trailer bible

*Quadrillion Beets 2: Electric Beetaloo · launch trailer · lane TR2-A pre-production, 2026-12-07*

The words are in `SCRIPT.md` (made from `src/lines.py`), the music in `MUSIC.md` (`src/score.py`) and the shots in `shots/` (`src/shots.py`). The frames under `lookdev/` show this document as pictures. Every timing here sits on the score's grid: **128 bpm, one bar = 1.875 s, one beat = 0.469 s**.

---

## 1. Concept

> **The Big Zap knocked Beetsburg off the grid. The only thing still on air is Bolt.**

The trailer is an emergency broadcast. Bolt, the town's robot, is now a radio host by default. He reads the news to a dark, dead island in a voice with no feelings about it:
- what happened;
- how many beets came up (he counted them twice);
- reports from around the island;
- a surge warning that turns into the gameplay.

Then the plan: wake the Thunder Stones and raise the Storm Bridge. The picture collapses like an old TV being switched off. At the drop the power comes back across the island, ring by ring, and the colour floods in. The logo crackles on like a test card, and Bolt signs off: *out now, free, go pull something.* After the music has gone he recounts the beets, and one more has turned up.

Why this concept works:
- **Bolt has the presence the owner asked for.** He's a character, so the trailer has a host and isn't a list of features. His comedy is flat delivery against huge events, so every line works under picture.
- **Off → on is the sequel's own story.** Electric Beetaloo is about putting the power back. The trailer's grade, sound and type all follow one dial, from *no signal* to *full signal*. That gives the edit a shape the first trailer didn't have.
- **It owns a new look.** Broadcast graphics, 7-segment readouts and CRT behaviour are nothing like the first game's warm storybook titles. The sequel looks two years newer.

### What it must not be (the first trailer, for contrast)

| first trailer (`build/trailer/`) | Radio Beetsburg |
|---|---|
| Desmond the narrator, "Last time…" | Bolt hosts, in his own designed voice; the cast cut in as remote reports |
| shouted tool names in Lilita, centred and bouncing | no shouted words; broadcast lower-thirds and readouts in Chakra Petch / Space Mono / DSEG |
| warm orchestral score with banjo, accordion and brass at 118 bpm | original electro-funk at 128 bpm, from a detuned AM radio to a full drop |
| black beat before the drop | CRT collapse to a dot (64.7–65.6 s), then the power wave |
| centred logo and end card | the logo "tuned in" like a test card; a left-aligned broadcast end slate with an ON AIR box |
| the old trailer SFX (`mix.py`'s `OLD_SFX`) | all new: static, tuning sweeps, hum, relays, degauss, power-down/up (§8) |

Nothing is imported from `build/trailer/`: not its scripts, fonts, music, SFX, captions or rhythm.

---

## 2. Bolt, the host

- **Who he is in the game:** Beetsburg's helper robot at the charging dock by the square. He has a screen face and a crushed, wobbly voice; `voice.py` adds a 9-bit crusher and a 55 Hz vibrato.
- **Who he is here:** the last station on air. He's a newsreader who has read the same bulletin all night and still finds it reasonable.
  - Deadpan. Exact. Gently helpful.
  - Proud of trivial things ("I counted them. Twice.").
  - Mildly put out by large things ("Some of them owe me money.").
- **Comedy rule:** Bolt never jokes on purpose. The joke is the gap between what he says and what's on screen. He's never louder than "please stand back", and never sarcastic or cruel.
- **Voice:** his designed voice (`build/voice-ids.json` → bolt) through the game's post chain. In the cut:
  - *studio*: dry and close, with a touch of room;
  - *on air*: full band from the drop on, as if his signal is restored.
- **On screen:** his screen face is the host shot. That's B01, the studio at his dock lit by a cold monitor light with the power off, and G02, the same frame with the power on and warm lamplight. His face is never covered by graphics. His name appears only in the station ident, never in a lower-third.
- **The cast** are remote reports. Each gets one line down a phone line, with a lower-third and a LIVE FROM tag:
  - Mayor, Tilly, Trix, Prof, Mother Mandrake, Captain, Sven, Dusty, DJ Shallot.
  - Their lines are funny on their own, and where possible they're cut from or match their in-game dialogue (`reuse` in `lines.py`).
  - Mother Mandrake's scream "blows the line" and tears the cut into the SURGE.

---

## 3. Length and structure

**90.0 s of music + a 2.8 s button = 92.8 s.** That's within the 75–95 s brief, and the music ends on a bar line.

| # | section | time (s) | bars | picture | sound | lines |
|---|---|---|---|---|---|---|
| A | **DEAD AIR** | 0.000–9.375 | 1–5 | black → static → the dead square (A01), a lamp dying (A02), the radio mast (A03), dead power lines (A04), the dark Beetaloo far off (A05). Power-off grade. Station bug **88.8** blinks "‑‑.‑" then locks. | white noise; a tuning sweep finds the carrier on bar 1; hum; the detuned radio drone | a01, a02 |
| B | **THE BULLETIN** | 9.375–24.375 | 6–13 | Bolt in the studio (B01). "ARCHIVE" Big Zap strikes graded as found footage (B02). The strike → beets ring (B03). Dawn crane over 256,088 beets with a rolling DSEG counter (B04). | dry news-desk groove; relay clacks on cuts | b01–b05 |
| C | **LIVE FROM…** | 24.375–39.375 | 14–21 | 8 remote reports, about 1.9 s each (C01–C08). Crash zoom in, handheld, subject off-centre; lower-third with a LIVE FROM tag. The signal drops on some cuts. | the groove opens up; phone-line EQ on the cast; a dial-tone blip on each throw | c00–c06 |
| D | **SURGE** | 39.375–58.125 | 22–31 | amber **POWER SURGE** warning ident, then 10 tool POVs joined by whip pans (D01–D10), robots (D11), drones (D12), **12 LANDS** at one land a beat (D13–D24) with a counter 01–12. Grade slowly warms. | full groove, a hit on every bar; electric zaps from the tools | d01–d08 |
| E | **THE STORM** | 58.125–65.625 | 32–35 | Thunder Stones waking (E01), the Storm Bridge rising (E02), Trix "here it comes…". **CRT collapse** 64.7–65.6: the picture squashes to a line, then a dot, then black. | the score drops to a heartbeat and a riser, then a hard stop; the power-down whine | e01–e03 |
| F | **POWER ON** | 65.625–80.625 | 36–43 | the dot explodes into F01: the power wave rings out from the square, lamps and windows stutter on, the crane rises. East road (F02), the Ridge (F03), the Beetaloo lighting from below (F04), DJ Shallot (F05), night → morning timelapse (F06), the colour flood (F07). Power-on grade. Signal meter full; the bug goes ON AIR (magenta). | the drop: full band and wide stereo; power-up thunks on each light ring | f01–f04 |
| G | **SIGN-OFF** | 80.625–90.0 (+2.8) | 44–48 | logo reveal over the darkened blue-hour end plate (G01) at 80.6–82.5. End slate from 83.4. Bolt's sign-off (G02, an inset on the slate). The carrier drops at 89.5. Black. Button (g05) at 89.8 over dead air, with the counter ticking 256,088 → 256,089. | final chord, then the shimmer filters back down to the thin radio; carrier off; static tail | g01–g05 |

Cut rules:
- Cut on bar lines in A–C, on beats in D and F, and on the downbeat of every section.
- The 12-lands run is exactly 12 beats (D13–D24, 52.5–58.1 s), with one number change per beat.
- Use `score.py analyze` to retime to the take's measured beats; if the tempo is off, the grid above moves with it.

---

## 4. Visual language

### 4.1 Type: a new system, nothing shared with the first trailer or the game UI

| role | face | use |
|---|---|---|
| display | **Chakra Petch Bold** (OFL) | station name, LIVE FROM, section idents (POWER SURGE, 12 LANDS), end slate headline. Capitals, tracking +40. |
| broadcast text | **Chakra Petch SemiBold / Medium** | lower-third names, location lines |
| data / captions | **Space Mono Regular / Bold** (OFL) | captions, time codes, coordinates, "ARCHIVE", small labels. Capitals for labels, sentence case for captions. |
| readouts | **DSEG7 Classic Bold**, **DSEG14 Classic Bold** (OFL) | frequency (88.8), counters (256,088; 01–12; power level %), signal meter numbers. Unlit segments show at 12% (the "ghost 8s"). |

The fonts are in `fonts/` with their OFL licence texts. The game's own Fredoka and the old trailer's Lilita aren't used anywhere in the trailer. The logo is the one exception: it's the game's logo, unchanged.

### 4.2 Colour

| name | hex | job |
|---|---|---|
| signal cyan | `#22E6FF` | the station: bug, lower-third bar, readouts, meter (signal = cyan) |
| on-air magenta | `#FF2BD6` | LIVE / ON AIR pills, glitch fringes, the power-on accents |
| beet red | `#C2233F` | the brand: the logo and the end slate's rule. Never used for UI chrome, so it stays the product's colour. |
| off-black | `#0B0A12` | plates, slates, letterbox. Never pure black. |
| phosphor white | `#F2F7FF` | text |
| surge amber | `#FFB020` | only the POWER SURGE warning (one place, so it alarms) |

Cyan and magenta are the broadcast; red is the beet. They meet on the end slate.

### 4.3 The broadcast package (always in the same places; 1920×1080 numbers, scale for 4K)

- **Station bug** (top-left, 64 px margins):
  - "RADIO BEETSBURG" in Chakra Petch Bold 30, with a DSEG7 readout **88.8** in cyan 44 and a small FM.
  - With no signal the readout shows `‑‑.‑` and blinks at 2 Hz.
  - From F onward an **ON AIR** pill (magenta) lights beside it.
- **Signal meter** (top-right): five ascending bars plus a DSEG14 "SIG" label.
  - A: 0–1 bars, flickering. B–C: 3. D: 4, jumping. E: falling to 0. F: 5, locked.
  - It is the trailer's power gauge in miniature.
- **Lower-third** (bottom-left, 64 px margin, above the caption band):
  - a magenta **LIVE FROM** tab;
  - a cyan bar with the location in Space Mono Bold;
  - the name in Chakra Petch SemiBold 54 on an off-black plate;
  - a thin cyan rule that wipes in left to right in 6 frames, plus a time-code tick (Space Mono 22).
  - On: 4 frames in, out on the cut.
- **Captions** (bottom centre, Space Mono Regular 34, on a 70% off-black band):
  - Bolt's lines in capitals and the cast in sentence case, as in the game.
  - On: whole lines, never word-by-word bouncing.
- **ARCHIVE** slug (B02): Space Mono, top-right, under the meter, with a fake date `ARCHIVE · 3 NIGHTS AGO`.
- **Counters**: DSEG7 in cyan with ghost segments.
  - 256,088 rolls up in B04 and recounts to 256,089 in the button.
  - 01–12 runs over the 12-lands beat run.
  - POWER LEVEL 100 → 110 % in F01.
- **POWER SURGE** ident (39.375): an amber hazard band slams across the frame for 2 beats.
  - Chakra Petch Bold 120, "⚠ POWER SURGE", with a DSEG14 `SURGE` repeat ticker under it.
  - It's the only amber in the film.

### 4.4 Transitions

| name | when | what |
|---|---|---|
| **tuning sweep** | open (0–1.2), into C | 6–10 frames of static, a horizontal hold roll and a frequency readout scrolling to 88.8, then lock |
| **signal drop** | inside C (2–3 of the throws) | 3–4 frames: picture freezes, chroma splits ±12 px, slices offset, then the next shot |
| **glitch cut** | B→C, C06→D (the scream) | 2–6 frames of RGB split, block-tearing and a magenta/cyan fringe. The scream version pins the meter and tears for 6 frames. |
| **whip pan** | inside D | the game's own `spin` whip at the end of each tool POV, cut on the motion blur into the next shot's start |
| **relay cut** | bulletin | a plain hard cut with a relay clack in the sound |
| **CRT collapse** | 64.7–65.6 | the picture squeezes vertically to a bright line (5 frames), the line shrinks to a dot (8 frames), the dot holds and fades (to 65.6). No black slate. |
| **power-on bloom** | 65.625 | the dot flashes to full frame with overexposure, chroma fringes settle over 12 frames, then the grade warms |

Rule: transitions are *signal* behaviour (tuning, dropouts, CRT), never page turns, wipes or iris shapes.

### 4.5 Grade: one dial from *no signal* to *full signal*

| | power off (A–E) | power on (F–G) |
|---|---|---|
| saturation | 30–40% | 115–125% |
| white balance | cold: blue lift in the shadows, green-cyan in the mids | warm: amber highs, magenta-red in the mids |
| contrast | low, lifted blacks (off-black floor) | rich, deep blacks, highlights bloom |
| texture | scanlines (2 px at 1080p, 18%), film-grade noise, 2 Hz brightness flicker ±4%, 1 px chroma offset | clean; just a little bloom and halation on lights |
| frame | slight barrel and corner falloff, as on a monitor | flat, full frame |

D (SURGE) is in between: it's late-game daylight, so it uses the on-grade at about 60% with scanlines still at 8%. The point is that the island is wild with energy while the town's grid is still down. E goes back to the off-grade with storm light. *Archive* footage (B02) is the off-grade plus an extra cold tint, gate weave and a timestamp.

Draft frames show the game already supports this: `tr2 power off` gives the dead town, and `tr2 power wave` lets the lights come back in a ring (A01 vs F01 in the contact sheet). The grade only pushes it.

### 4.6 Logo reveal (80.625–82.5)

1. Bar 44, downbeat: the power-on end plate (G01) cuts in at 40% brightness.
2. The logo "tunes in" over 10 frames: horizontal slices of it appear out of order with a cyan/magenta split, while the 88.8 readout sweeps and locks.
3. It locks: the logo is whole and clean with a soft cyan halo, and a thin scanline sweep crosses it once.
4. Bolt reads the title (g01) over it. No other text until 83.4.

### 4.7 End slate (83.4 to the end)

A left-aligned broadcast slate, not a centred logo:
- the logo top-left at 40% of the frame width;
- under it a beet-red rule;
- a magenta-bordered **ON AIR** box holding **OUT NOW** in Chakra Petch Bold;
- **FREE** in the box's second line in DSEG14 style, or in Chakra Petch if DSEG14 reads poorly at size;
- platforms in Space Mono: `WINDOWS · MACOS · LINUX · WEB BROWSER`;
- the URL `nearbycoder.github.io/quadrillion-beets-2`.

On the right sits Bolt's sign-off (G02) as an inset monitor with the station bug. At 89.5 the carrier drops: the inset snaps to static, then everything goes to black except the DSEG counter for the button.

---

## 5. The shots

There are 52 shots in two lists:
- `shots/tr2_town.txt` (27): a new game, the dark town;
- `shots/tr2_late.txt` (25): the late-game save, with every tool, robot and land.

`shots/shots.json` lists each shot with its section and purpose. They were written from world positions, not copied from the first trailer's lists.

Each town shot starts from the same state: `tr2 power on`, `storm 0`, `clear`, and an hour that matches its sky.

New dev commands (`Dev/Trailer2.cs`, `Dev/PowerGrid.cs`; dev and trailer only, they don't change gameplay):
- `tr2 power off | sputter s | wave x z speed [width] | on`: the town's lights dead, dying, or coming back in a ring from a point.
- `tr2 express s0 v0 v1 seconds`, `tr2 expressat s`, `tr2 expressoff`: the Beet Express on its rail line (same train and pose code as the arrival).
- `tr2 railcheck`: logs rail vs wheel geometry.
- `tr2 finished 1|0`: lets the DJ stay out for his live-from shot (in a new game the game hides him until the party).

Draft: all 52 shots filmed at 1280×720p60 → `drafts/contact_sheet.jpg`, clips in `drafts/clips/`. Stage 2 films them at 2560×1440 with `src/film.sh <list> full`.

---

## 6. Sound language (all new)

Everything new is made for this trailer. Nothing from `mix.py`'s `OLD_SFX` or the first trailer's mix is used. Most of it can be synthesised, with no library or API needed.

| sound | where | how |
|---|---|---|
| **static bed** | A, E, every signal drop, the tail | band-passed noise with crackle impulses; gain follows the signal meter |
| **tuning sweep** | 0–1.2, into C | a swept sine plus noise through a moving narrow band-pass, locking onto a 1 kHz carrier blip |
| **mains hum** | A–E under everything | 50 Hz plus harmonics, very low, dies at the CRT collapse |
| **relay clack** | bulletin cuts, lower-thirds on | short filtered click pairs |
| **dial-tone blip** | each LIVE FROM throw | a two-tone 0.12 s blip |
| **line EQ** | the cast's remote lines | 300–3400 Hz band-pass with light saturation. Bolt stays full band. |
| **SURGE alarm** | 39.375 | a two-note square-wave klaxon on the amber ident, one bar |
| **zaps** | the tool POVs | the game's own tool sounds from the clips' WAVs, lifted |
| **power-down whine** | 63.5–65.6 | a falling sine glide with a CRT "tick" and degauss thump at the dot |
| **power-up thunks** | F01–F03 | a low thump per light ring (with the wave's 26 m/s rings) and a rising transformer hum |
| **degauss boing** | the logo lock | a short low wobble at 82.0 |
| **carrier off** | 89.5 | the carrier tone cuts with a click into hiss, then silence for the button |

Mix: VO −18 LUFS integrated as recorded, score ducked −6 dB under VO, final −14 LUFS / −1 dBTP for the web.

Each section has one sound idea, never stacked:
- A is static and hum;
- C is line EQ and blips;
- D is the score and the tools;
- E is the whine;
- F is the score and thunks.

---

## 7. Marketing kit (same identity)

From `src/look.py`, in `lookdev/`:
- **App Store screenshot template**: iPhone landscape 2868×1320, the existing App Store size. A full-bleed game frame, the station bug, a two-line headline in Chakra Petch on a lower-third bar, and a signal meter. `app-store/` itself isn't changed yet.
- **Site still template**: 1920×1080 for the site's hero or the trailer poster. The end-slate layout over a power-on frame. `site/` isn't changed yet.

The site, App Store and guide should switch to this identity once the owner approves the look. That's for the lead to schedule.

---

## 8. Pipeline (stage 2)

1. Build the app as every lane does (APFS clone, rsync --delete, BeetsBuild.All, BeetsBuild.Mac, ~302 MB).
2. Film: `TR2_APP=… TR2_WORK=… src/film.sh shots/tr2_town.txt full` and `… tr2_late.txt full`. Two games at once at most.
3. VO: `python3 src/vo.py --dry-run`, then with the key, then `vo_qa.py` → `vo/picks.json`.
4. Score: `python3 src/score.py --dry-run`, then with the key, then `score.py analyze` → choose a variant and retime the grid.
5. Edit and graphics: an `edit.py` for this trailer, built on `look.py`'s grade and package functions.
6. Mix and mux.
