# Round 3: every area matters, runs everywhere, one more notch of polish

The owner asked: "Yes story needs to require every area please. Keep refining and making all of the quality updates as
well as do a performance pass to make sure the game is performant on multiple devices".

Read first: `design/ENGINEERING.md` (rules: never run Unity on `game/`, build in your own APFS clone, no git, own your
files, surgical edits to shared files, one MonoBehaviour per file), `design/BIBLE.md`, `design/UPGRADE.md` (harness, perf
bar), `design/FIDELITY.md`, and the end of `design/integration-notes.md` (what every lane and the lead did, gotchas).

## Why the pacing changes
Today the Thunder Stones need 8 Mandrakes. A Mandrake wakes in any field of 2000+ beets once it drops below 55% planted,
once the Orchard (zone 2) is open. Prairie (3 big fields) + Orchard (5) give exactly 8, so a player can finish the stones
and cross to Volt Island without ever seeing the Bog, Turbine Ridge, Brine Beach, Frostbeet Peaks, Borscht Canyon or the
Underroot. Volt Island has 3 big fields but 4 pylons. The per-zone `resist` (BeetWorld.cs) runs 75..380 by zone while
Prairie beets are the slowest to the player's starter tools; check the curve rises with progression.

Zones (meta.json): 0 Allotments, 1 Sugarbeet Prairie, 2 Wobbly Orchard, 3 Soggy Bottom Bog, 4 Turbine Ridge, 5 Brine
Beach, 6 Frostbeet Peaks, 7 Borscht Canyon, 8 The Underroot, 9 Volt Island, 10 Smuggler's Cove (secret), 11 Summit Patch
(secret), 12 Whispering Woods. Eight stones, eight farm areas 1..8: one stone per area is the natural fit.

## Lanes and ownership
| Lane | Owns | May touch surgically |
| --- | --- | --- |
| L. Pacing & story | `Actors/Mandrake.cs`, `Props/StandingStone.cs`, `Props/SoulPylon.cs`, story/objective code in `Game/Game.cs` (OnUprooted Mandrake block, StoryGoal, save/load of Mandrake state), `design/src/dialogue.py` + regenerated `design/dialogue.json` (stone/Mother/Mayor/Bolt lines), `Dev/FarmBot.cs` | `BeetWorld.cs` (`resist` array only), `UI/Hud.cs` (objective text/markers), `Story/Story.cs` (events) |
| M. Performance across devices | `UI/Settings.cs` (tiers, auto-detect), URP assets in `Assets/Settings`, `Water.shader` phone/depth guards, `_BEETS_LOW` paths of shaders, `Dev/AutoTest.cs` (new device-profile commands), WebGL/iOS build settings in `Editor/BeetsBuild.cs` | any shader's Low/phone variant only (tell lane N when you touch Plants/Foliage) |
| P. Smoothness (hitches & feel) | frame pacing and hitches (any frame > 1.5x the median): shader/PSO prewarm (`ShaderVariantCollection`/warmup at load), area-entry, cutscene, save, first-use effect and audio-load stalls, `Instantiate` spikes (pool them), vsync/target frame rate/frame pacing per platform, camera and player motion smoothing (`Player/*`, camera follow), new `Dev/` frame-time trace command | `UI/Settings.cs` (vsync / frame-rate option only), `Fx.cs` (pooling), `Sfx.cs` (preload) |
| N. Quality | `Plants.shader`/`Foliage.shader` (motion vectors so TAA can be default), BeetWorld render-param hooks for that, fountains (`Fountain.cs`, fountain parts in blender), Prof's leaf hair and Mother's moss materials (`blender/chars.py`, `Character.shader`), dawn grade (`Post.cs`, `DayNight.cs`), sun glitter on the sea, pool close-up brightness | `BeetsBuild.cs` (materials), `Prop.shader` |

**Hands off** (a bug-fix worker owns these until it reports): `blender/world.py`, nav data, `Story/StormBridge.cs`,
`Props/Elevator.cs`, the "fps falls over a long run" leak. If you need a change there, put it in your report.

Gameplay data from `world.py` must stay identical (`WORLD beets 256088 fields 48`, `Editor/placements.json`).

Lane M owns steady-state frame cost (average/p10 GPU and CPU ms per tier); lane P owns spikes, pacing and feel. Track
both every round: median, p99 and the count of hitch frames over a fixed bot route.

## Rounds 4 to 7
The owner asked for four more rounds of quality and performance passes after this one: "making sure that this is like
the smoothest gameplay that we can get". Each round: the lead integrates the last round's lanes into one build, records
GPU ms per view per tier, p99 and hitch counts on the bot route, and a shot sheet; then picks the weakest spots and starts
the next round's lanes (written up as `ROUND4.md` .. `ROUND7.md`). Smoothness is a gate: a round's changes don't merge
if they add hitches or raise p99.

## Verification
- Harness and views: `/private/tmp/claude-501/-Users-nearby--t3-projects-beets-2/c824e3d4-b4ea-4143-8f38-23acb5f303d2/scratchpad/harness`
  and `.../scratchpad/views_final.txt` (copy, fix paths). `sync <name>` logs GPU time (`BEETS sync name med X p10 Y`);
  the AutoTest RT now uses the tier's MSAA; `kw NAME 0|1` toggles a global keyword.
- **Gotcha**: after `rsync --delete` of Assets into a clone run `BeetsBuild.All` before `BeetsBuild.Mac` (a broken player
  is ≈228 MB instead of ≈300 MB).
- The machine is shared and heavily loaded. Alternate before/after runs and use medians or p10; up to three Mac builds
  each. Targets: Prairie High ≥ 144 fps, fly-over High ≥ 90, Low no slower than now, phones 60 at their tier.
- Report: what changed, files touched, numbers, image paths, notes for other lanes, what's left. Append a short section to
  `design/integration-notes.md`. Keep the owner's personal details out of everything. Do not spend ElevenLabs money.
