# The sequel upgrade: "two years later"

The owner's brief: Quadrillion Beets 2 should feel like it came out two years after a hit original, with the bigger
budget that brings. The graphics must read as a **complete generational upgrade** over the first game, not a remaster.
The models have already had two polish passes (see `design/POLISH.md`, `design/integration-notes.md`). This pass
upgrades everything around them: light, materials, plants, life, motion, presentation.

Six workers run at once, one per lane. Read `design/ENGINEERING.md` (rules: never run Unity on `game/`, no git, own
your files, surgical edits to shared files), `design/BIBLE.md` (Look section), `design/integration-notes.md`, and this.

## The bar
Put the first game next to the sequel and nobody should have to ask which is newer. Concretely:
- **Light feels physical**: soft sky and bounce light, contact shadows, light that wraps, glows that bloom, warm lamps
  that light their surroundings at night, sun shafts and atmosphere that give depth.
- **Surfaces feel made of something**: wood, stone, metal, cloth, leaves, soil and water each respond to light
  differently and have fine detail up close, not flat vertex colour.
- **The world is alive**: plants move with gusts, critters, birds and insects, particles in the air, water that moves,
  people who breathe, look at you and gesture.
- **Every action has juice**: pulling a beet, selling, buying, unlocking, every tool, landing a jump.
- **Presentation is premium**: title screen, menus, HUD, transitions.
- **Still silky smooth**: no hitches, no per-frame allocations. On this Mac (M5 Max) at 1600x900 the High tier must stay
  at or above 144 fps in the Prairie and 90 fps in the island fly-over; Low must be no slower than today's Low (phones,
  web). Anything expensive goes behind the quality tiers in `Scripts/UI/Settings.cs` / `Post.cs`.

## Lanes and ownership
| Lane | Owns | Shared files it may touch surgically |
| --- | --- | --- |
| A. Lighting & materials | `Shaders/BeetsCommon.hlsl`, `Prop`, `Terrain`, `Sky`, `Water`, `Flow`, `Glass`, `Screen` shaders; `Scripts/Game/Post.cs`, `Env.cs`, `DayNight.cs`, `Weather.cs`; `blender/textures.py` | `Editor/BeetsBuild.cs` (pipeline, materials, textures sections), `UI/Settings.cs` (quality options) |
| B. Vegetation & ground | `Shaders/Plants.shader`, `Foliage.shader`; `Scripts/World/GrassField.cs`; beet/grass drawing in `World/BeetWorld.cs` (visuals only, never game logic) | `BeetsCommon.hlsl` (append new functions only), `BeetsBuild.cs` (grass/flower setup), `Settings.cs` |
| C. VFX & game feel | `Scripts/Game/Fx.cs`, `Shaders/FX.shader`, `Beam.shader`, `Vortex.shader`; new ambient-life scripts (e.g. `Scripts/World/Critters.cs`) | Call sites in tools/actors for effects only (one-line `Fx.X(...)` calls), `BeetsBuild.cs` (to add an ambient-life object), `Sfx` calls |
| D. Animation & characters | `Story/Npc.cs` animation, `Actors/Robot.cs` visuals, `Actors/Mandrake.cs`, `BoomBeet.cs`, `Mole.cs`, `Pickups/Goat.cs`; first-person poses and motion in `Player/ToolBelt.cs` / `Arsenal.cs` (motion only, not tool rules) | `Player/Player.cs` (camera motion only) |
| E. World art direction | `blender/world.py` (layout and set dressing), new models appended to `blender/nature.py` | `BeetsBuild.cs` (new placement kinds only) |
| F. UI & presentation | `UI/style.uss`, `Resources/UI/*.uss`, `UI/Hud.cs` and `UI/Menus.cs` (visuals), title screen, `blender/buttons.py`, `ui.py`, `icons.py`, `UI/Art` | `Settings.cs` (layout only) |

If you need something in another lane, write it in your report for the lead; don't edit their files.

## Reference and verification
- The first game's shipped Mac app is at `/Users/nearby/.t3/projects/beets/build/Quadrillion Beets.app`. You may run it
  (read-only) with `-batchmode -shots <views.txt> -out <dir>` for reference shots; its AutoTest commands are in
  `/Users/nearby/.t3/projects/beets/game/Assets/Scripts/Dev/AutoTest.cs`. Earlier "old" shots:
  `/private/tmp/claude-501/-Users-nearby--t3-projects-beets-2/c07d06a8-f7ed-45f3-a8ef-062c26975e36/scratchpad/shots/old/`.
- The sequel's screenshot harness: `/private/tmp/claude-501/-Users-nearby--t3-projects-beets-2/c824e3d4-b4ea-4143-8f38-23acb5f303d2/scratchpad/harness`
  (copy to your own scratch dir and fix paths). `build.sh` clones `game/` and builds the scene + a Mac player;
  `shoot.sh` runs `-shots`. Views commands are in `Scripts/Dev/AutoTest.cs` (`new`, `hud 0`, `hour h`, `storm`,
  `walk`, `go x z yaw dist`, `spot x y z dist height fov [yaw]`, `fly ...`, `shot name`, `quality n`, `fps name`...).
  Positions are in `game/Assets/Editor/placements.json`. Up to three Mac builds each; six workers share one machine.
- Show your lane's change with **three-way comparisons**: first game / sequel before your pass / sequel after, at day,
  golden hour and night where it matters, plus fps before/after at High and Low.
- Report: what you changed, files touched, fps numbers, image paths, anything for other lanes, anything left undone.
  Keep the owner's personal details out of everything.
