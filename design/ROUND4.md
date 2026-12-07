# Round 4: zero stalls, cheaper everywhere, the weak views

Owner's standing ask: four more rounds of quality and performance passes after round 3, "making sure that this is like
the smoothest gameplay that we can get". Round 3 (`ROUND3.md`) is integrated: the combined build compiles clean, the shot
tour and a 30-minute traced bot run have no exceptions.

Read first: `design/ENGINEERING.md`, `design/BIBLE.md`, `design/ROUND3.md` (harness, gotchas, measuring rules), and the
**end** of `design/integration-notes.md` (lanes L, M, N, P and the lead's round-4 notes). Same rules as before: never run
Unity on `game/`, build in your own APFS clone, no git, own your files, surgical edits to shared files, one MonoBehaviour
per file, up to three Mac builds each, interleave before/after runs on this loaded shared machine.

## Where we are (lead, combined round-3 build)
Shots: `/private/tmp/claude-501/-Users-nearby--t3-projects-beets-2/c824e3d4-b4ea-4143-8f38-23acb5f303d2/scratchpad/shots/r3/sheet.jpg`.
Trace (30 game minutes, `-play 30 -trace`): `.../scratchpad/r3trace/` — median 12.5 ms, p99 23.6, 31 hitches >33 ms,
GC 33. Worst: **1.74 s render-submit stall at gt 803 in the Prairie** (no label; same as lane P's gt 812), 109 ms at gt
356 (Prairie key), 80 ms at gt 1157; the rest are GPU waits from machine load.
Weak views: the island fly-over at midday is hazy teal with fields as flat blobs; the waterfall reads as a flat white
sheet; the pool is a white blowout; fountains are a mint slab from normal distance; dawn is milky; hut windows are flat
orange at night.

## Lanes and ownership
| Lane | Owns | May touch surgically |
| --- | --- | --- |
| Q. Stalls & start-up | `Game/Prewarm.cs`, `Dev/FrameTrace.cs`, `Editor/PaceBuild.cs`, `Story/Voice.cs` (async/preloaded voice), loading/progress UI for a cold first-launch prewarm, cutscene-start stalls (`Story/Scenes.cs`, `Game/Cine.cs` start paths only), recorded pipeline-state (GraphicsStateCollection) per tier | `Fx.cs`, `Sfx.cs`, `Settings.cs` (prewarm hooks only), `FarmBot.cs` (label events so stalls name their cause) |
| R. CPU & download | far default-layer objects onto culled layers (`Editor/BeetsBuild.cs` Static/layer assignment, `World/LayerCull.cs` distances, physics masks kept correct), static batching / instancing of repeated props, WebGL download size (texture compression and max sizes per platform, mesh compression, audio compression, Terrain.fbx, logo, portraits), WebGL pointer lock / Esc in a real browser (`Player/In.cs` web paths) | `UI/Settings.cs` (tier tables) |
| S. Weak views | island fly-over at midday (aerial perspective, field read, contrast: `Terrain.shader`, `Post.cs`, `Sky.shader`, `Weather.cs` haze), dawn contrast (keep the cool/rose identity, lose the milk: `DayNight.cs`, `Post.cs`), waterfall sheet and pool (`Flow.shader`, `WaterLife.cs`, `waterfall()` in `blender/landmarks.py`), fountain water at normal distance (`Water.shader` fountain path, `Fountain.cs`), hut windows at night (`Window.shader`) | `BeetsBuild.cs` (materials), `BeetsCommon.hlsl` (fog/aerial helpers) |
| T. Pacing balance & leftovers | `Props/Elevator.cs`, Mandrake wake shares in `Game/Game.cs`, `resist` in `BeetWorld.cs`, `blender/world.py` (nav/placement only), the Beetaloo part of `blender/landmarks.py` (not `waterfall()`), `Dev/FarmBot.cs` | `UI/Tips.cs`, `design/src/dialogue.py` (only if a line must change) |

The playthrough bug-fix worker has reported (see its section in integration-notes.md); the world was regenerated
(beets moved off cliff feet in 9 fields, totals unchanged). Re-sync `game/` before your next build.
Gameplay data must not change (`WORLD beets 256088 fields 48`, `Editor/placements.json`).

## Gates (every lane)
- No new hitches: run `-play 30 -trace` before and after (interleaved, same load) and report median, p99, hitch count
  and the worst five with causes. A change that raises p99 or adds stalls doesn't merge.
- Cold-cache compile stalls need a cold Metal cache: give each test app its own bundle id (see the lane P note).
- GPU timing with `sync` (p10) for any shader change; Low must not get slower; fly-over High stays ≤ 11.1 ms.
- Report: what changed, files touched, numbers, image paths, notes for other lanes, what's left. Append to
  `design/integration-notes.md`. Keep the owner's personal details out of everything. No ElevenLabs.
