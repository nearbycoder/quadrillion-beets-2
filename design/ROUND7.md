# Round 7 (final): last spikes, long-session soak, final polish

Owner's standing ask: four rounds of quality and performance passes after round 3, "making sure that this is like the
smoothest gameplay that we can get". This is the last of the four. Round 6 (`ROUND6.md`) is integrated:
- Combined build 262 MB, 0 errors.
- `-play 30 -trace`: median 10.7 ms, p99 15.7, **max 48.8 ms**, **GC 0**, 51 frames >33 ms, 0 exceptions.
- Story route `-play 200 -checks`: finished 2:48:19, all 10 checks OK, 0 warps.
- Sheet: `/private/tmp/claude-501/-Users-nearby--t3-projects-beets-2/c824e3d4-b4ea-4143-8f38-23acb5f303d2/scratchpad/shots/r6/sheet.jpg`;
  trace: `.../scratchpad/r6trace/trace.csv`.

Of the 51 frames over 33 ms, most are GPU waits from machine load. About 20 are main-thread frames of 25–32 ms, every
30–60 s of game time with no label (e.g. gt 118, 206, 220, 234, 325, 538, 567, 609, 661, 889, 997, 1167, 1447, 1460,
1493, 1528).

Read first: `design/ENGINEERING.md`, `design/ROUND3.md` (harness, gotchas), `design/ROUND6.md` (rules, gates,
clean-up), and the **end** of `design/integration-notes.md` (lanes Y, Z, AA, AB and the lead's round-7 notes).

Same rules as round 6:
- Never run Unity on `game/`; build in your own APFS clone.
- No git.
- Own your files; make surgical edits to shared files.
- One MonoBehaviour per file.
- Up to three Mac builds each.
- Interleave before/after runs.
- Kill only by your own build's path or PID.
- `world.py` nav/blocked edits go at the end.
- **Clean up after yourself**: at most 2 game instances at a time; nothing of yours running when you report; delete
  app copies, clones, browser profiles and simulators (keep only the logs and images you cite).
- The lead re-records the PSO files after this round. Don't re-record them.

## Lanes and ownership
| Lane | Owns | May touch surgically |
| --- | --- | --- |
| AC. Last CPU spikes | the periodic 25–32 ms main-thread frames above (dev build with the profiler, or deep trace labels: find what runs then: autosave, census, story checks, robots' path searches, LayerCull, CropMap, UI); lane Z's unexplained +0.3 ms main-thread CPU; every remaining per-frame `GraphicsBuffer.SetData`/`Texture.Apply` in hot paths moved to `LockBufferForWrite`-style writes (GrassField first; then Critters, AirLife, WaterLife, CropMap, anything else); the last GC sources (autosave, census, story moments, `BeetWorld.Pack`); menu-open restyles (Tools after buying, Awards) to one normal frame; Mac start-up single frames of 1–3 s (scene load, PSO file load) spread or moved off the main thread | `World/*`, `Game/*`, `UI/*`, `Dev/*` |
| AD. Final visual polish | the Underroot: brighter, more colourful cave light like the original's vivid cave, keep the hanging stalactites' silhouettes against the dome, make the veins read as roots (organic, branching, tapering) rather than cracked glass; town High +0.4 ms GPU from lane AA's far-crop maths (skip it where there's no crop); verify the credits-orbit fix, ease the ending-party cuts (~200°/s) and the post-talk lens widening; then a final beauty sheet: one hero shot per land at its best hour plus the fly-over, three-way against the original, and fix anything that still reads weaker than the original | shaders, `BeetsBuild.cs` materials, `blender/*` art (not nav), `Story/Scenes.cs`, `Game/Ending.cs`, `Game/Cine.cs` (camera easing only) |
| AE. Long-session soak & robustness | a multi-hour soak: a traced `-full` run (≈4 game hours) on Low and High; plot frame time, CPU, memory (managed and native), GC, object/robot/crate/particle counts over the whole run and prove there is no growth or slowdown over time; save/quit/load round-trips at a dozen points across the story (every land, mid-cutscene, on the lift, on the rail, on Volt Island) resume correctly; the FarmBot stall (29 min in Turbine Ridge outside any scene in one of lane Y's story runs; logs in lane Y's scratchpad) found and fixed; New Game+ starts and plays cleanly | `Dev/*` (soak tools), `Game/Game.cs` (save/load fixes), `Dev/FarmBot.cs` |

## Gates (every lane)
- No new hitches: interleaved `-play 30 -trace` before/after; report median, p99, max, hitch count, GC and the worst five
  with causes. A change that raises p99 or adds stalls doesn't merge.
- GPU timing with `sync` (p10) for shader changes; Low not slower; fly-over High ≤ 11.1 ms.
- Story route `-play 200 -checks` finishes with 0 warps if you touch gameplay, cutscenes or saves.
- Report what changed, files touched, numbers, image paths, notes, what's left, and confirm the clean-up. Append to
  `design/integration-notes.md`. Keep the owner's personal details out of everything. No ElevenLabs; list any changed
  voiced line for sign-off.
