# Round 6: cutscenes and transitions, late-game load, UI and web stalls, the last visual flaws

Owner's standing ask: four rounds of quality and performance passes after round 3, "making sure that this is like the
smoothest gameplay that we can get". Round 5 (`ROUND5.md`) is integrated. Combined build: 262 MB, 0 errors.
- `-play 30 -trace`: median 11.9 ms, p99 22.0, max 166 ms (the first frame, under the fade), 31 frames >33 ms (GPU waits
  from machine load), **GC 6** (was 37).
- Story route `-play 200 -checks`: finished at 2:39:31, all 10 checks OK, 0 warps, 0 exceptions.
- Sheet: `/private/tmp/claude-501/-Users-nearby--t3-projects-beets-2/c824e3d4-b4ea-4143-8f38-23acb5f303d2/scratchpad/shots/r5/sheet.jpg`.

Read first: `design/ENGINEERING.md`, `design/BIBLE.md`, `design/ROUND3.md` (harness, gotchas), `design/ROUND5.md` (gates
and the clean-up rule), and the **end** of `design/integration-notes.md` (lanes U, V, W, X and the lead's round-6 notes).

Rules: never run Unity on `game/`, build in your own APFS clone, no git, own your files, surgical edits to shared files,
one MonoBehaviour per file, up to three Mac builds each, interleave before/after runs, kill only by your own build's
path or PID, `world.py` nav/blocked edits go at the end of the script. PSO files are re-recorded by the lead at the end of
round 7; don't re-record them.

**Clean up after yourself** (owner's request): at most 2 game instances at a time; every game, Unity, simulator, browser
and local-server process you start must be gone when you report; delete your app copies and clones (keep the logs and
images your report cites); shut down and delete any simulator you booted.

## Lanes and ownership
| Lane | Owns | May touch surgically |
| --- | --- | --- |
| Y. Cutscenes & transitions | every cutscene (`Story/Scenes.cs`, `Game/Cine.cs`, `Game/Ending.cs`, `Story/Director.cs`): watch each one as frame sequences (the bot skips them), fix camera jerks and snaps, pops, timing, staging, lighting (Tilly's close-up in the dark Shed), skip behaviour; in-world transitions: gates opening, the mine lift, the Beet Rail ride, the Storm Bridge rising, entering and leaving the Shed and the Underroot (fades, camera, no hitch); music and ambience crossfades and ducking, no clicks or pops (`Sfx.cs` music/ambience paths) | `StormBridge.cs`, `Elevator.cs`, `Gate.cs`/`GreatGate.cs` (transition feel only), `Player.cs` (a talk-lens field for the conversation FOV that lane W noted) |
| Z. UI, web & Mac refresh | Awards tab (25–60 ms per open) and Tools tab first open (20 + 56 ms after buying): build quietly and update in place; the Mac player at 120 Hz on ProMotion (windowed and fullscreen); web: add the Prairie-key and first-stone-wake set-ups to the warm-up sweep (1.14 s and 225 ms stalls on web), verify Esc → pause → resume in headed Chrome (and Safari/Firefox if you can); the last GC sources (6 per 30 min → 0); loading screen polish | `UI/*`, `Game/Prewarm.cs`, `UI/Settings.cs`, `Plugins/WebGL/*`, WebGL `index.html` |
| AA. Visual flaws | fields from altitude still read as even ovals (break them up: edges, rows, growth patches, colour variation per field); the Shed's corrugated roof moiré in slow turns; far fences and wires crawling in 1-pixel turns; verify lane W's prop shrink-not-pop by eye (prairie walk: props 63–73 m away shrink rather than blink at 75 m); then a three-way ground-level beauty check of every land against the original and fix the weakest land | shaders, `BeetsBuild.cs` materials, `blender/*` art (not nav), `BeetsCommon.hlsl` |
| AB. Late-game load | the late game: 31 robots cost 4–6 ms per frame (0.15 ms each), haulers, many tools, a full bag, all lands open; build a late-game save (the end state of a `-full` run) and a harness view of the busiest spots; profile and cut: robots (batch their updates, jobs/Burst, LOD their logic by distance), `BeetWorld.Draw` (1.4 ms; Burst job), crates, flung beets, Hud/goal updates with many items; target the late game no slower than the early game on every tier | `Actors/*`, `World/BeetWorld.cs`, `Game/Game.cs` (hot paths only), `Dev/*` (save/harness tools) |

## Gates (every lane)
- No new hitches: interleaved `-play 30 -trace` before/after; report median, p99, hitch count, GC and the worst five with
  causes. A change that raises p99 or adds stalls doesn't merge.
- GPU timing with `sync` (p10) for any shader change; Low must not get slower; fly-over High stays ≤ 11.1 ms.
- Story route must still finish (`-play 200 -checks`, 0 warps) if you touch gameplay, cutscenes or transitions.
- Report: what changed, files touched, numbers, image paths, notes for other lanes, what's left, and confirm the clean-up.
  Append to `design/integration-notes.md`. Keep the owner's personal details out of everything. No ElevenLabs; list any
  changed voiced line for sign-off.
