# Round 5: feel, every platform, zero garbage, last visual misses

Owner's standing ask: four rounds of quality and performance passes after round 3, "making sure that this is like the
smoothest gameplay that we can get". Round 4 (`ROUND4.md`) is integrated: 262 MB Mac build, 0 errors; a 30-minute
traced bot run has **no shader-compile stalls**, max frame 134 ms (the first frame, under the fade), p99 ≈ 24.6 ms, and
every frame over 33 ms is a GPU wait from this shared machine's load. Story pacing is even land to land (lane T).

Read first: `design/ENGINEERING.md`, `design/BIBLE.md`, `design/ROUND3.md` (harness, gotchas), `design/ROUND4.md` (gates),
and the **end** of `design/integration-notes.md` (lanes Q, R, S, T, the bug-fix worker and the lead's notes). Rules as
before: never run Unity on `game/`, build in your own APFS clone, no git, own your files, surgical edits to shared files,
one MonoBehaviour per file, up to three Mac builds each, interleave before/after runs, **only kill processes by your own
build's path or PID** (never `pkill` by app name: other lanes run the same app), `world.py` nav/blocked edits go at the
end of the script (the art pass shares the RNG).

**Clean up after yourself** (owner's request): run at most 2 game instances at a time (one before/after pair); every
game, Unity, simulator, browser and local-server process you start must be gone when you report (kill by your own PID or
path only); delete your app copies (keep the logs and images your report references); shut down any simulator you booted.

Pipeline-state (PSO) files: the lead re-records them once, at the end of round 7. Until then the build warms the old file
and runs the full sweep (correct; ~1–2 s more on a cold start). Don't re-record them in your lane.

## Lanes and ownership
| Lane | Owns | May touch surgically |
| --- | --- | --- |
| U. Feel & responsiveness | input-to-motion latency (measure and cut: input polling, camera in LateUpdate, `Player/*`, `In.cs`), tool and harvest feedback (`Tools/ToolBelt.cs` and tool scripts: anticipation, impact, hit-stop, camera kick, sound sync), Turbo Motor/Vacuum must respect field toughness (`resist`), UI responsiveness (UI Toolkit menus, shop, map: open/close animation, no frame drops when opening, HUD per-frame cost in `UI/Hud.cs`), controller/gamepad feel (dead zones, aim assist on harvest), Frostbeet Peaks pacing (35 min for a spread player: the longest land) | `Sfx.cs`, `Fx.cs` (append), `Game.cs` (Peaks tuning only), `FarmBot.cs` |
| V. Every platform | Windows, Linux, iOS and WebGL player builds from `BeetsBuild` (compile all shader variants for D3D11/D3D12/Vulkan/GLES3 as the targets use, fix errors and warnings), per-platform defaults in `Settings.cs` tier tables, iOS app size and an iOS-simulator smoke run to gameplay, WebGL in a real (headed) browser: load, pointer lock/Esc, audio unlock, frame pacing, and a 10-minute play; gamepad on desktop; Steam Deck class (Linux, 1280x800, Low/Medium) defaults | `Editor/BeetsBuild.cs` (platform sections), `Editor/WebStrip.cs`, `Plugins/WebGL/*`, WebGL `index.html` |
| W. Visual misses | fountains: bright, clear water (light basin floor through shallow blue-cyan water, sky reflection mainly at grazing angles, sparkle; keep the churn) — lane S made them dark and murky; aerial greens warmer (towards the original's yellow-green) and fields from high up reading as crops, not dark ovals; ease the cobalt sea in the south view; image stability in motion (capture short frame sequences while moving: LOD pop, grass/fence shimmer, shadow crawl, specular sparkle) and fix the worst; Prof's and Mother's close-up conversation framing | `BeetsBuild.cs` (materials), `BeetsCommon.hlsl`, `Plants.shader`/`Foliage.shader` (stability only), `Story/Scenes.cs` (conversation camera only) |
| X. Zero garbage & CPU | garbage collections during play (37 per 30-minute run): find every per-frame and per-event allocation (Mono/IL2CPP), aim for 0 GC in steady play; balloon targets bobbing 1 km away (collider sync cost: only near the camera); dusk first-seen mesh stalls (20–100 ms, other mesh shapes per material); check the three mesh-compressed colliders (Log, Snowman, Stalagmite1) behave in play; Burst/jobs for hot loops if they still show (BeetWorld flung beets, GrassField, Critters/AirLife) | `Game/Prewarm.cs` (mesh-shape warm only), `World/*` hot loops, `Game/PhysIdle.cs` |

## Gates (every lane)
- No new hitches: interleaved `-play 30 -trace` before/after; report median, p99, hitch count, GC count and the worst five
  with causes. A change that raises p99 or adds stalls doesn't merge.
- GPU timing with `sync` (p10) for any shader change; Low must not get slower; fly-over High stays ≤ 11.1 ms.
- Story route must still finish (`-play 200 -checks`, 0 warps) if you touch gameplay.
- Report: what changed, files touched, numbers, image paths, notes for other lanes, what's left. Append to
  `design/integration-notes.md`. Keep the owner's personal details out of everything. No ElevenLabs; list any changed
  voiced line for sign-off.
