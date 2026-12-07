# Fidelity round 2

The six upgrade lanes (`design/UPGRADE.md`) have landed and been integrated; read the results in
`design/integration-notes.md`. The owner asked: "tackle all that you feel like we should to increase the fidelity of the
game". This round goes after the weak spots the combined build showed and lifts the whole image one more notch. The bar
is the same as `UPGRADE.md` ("The bar"): put the first game next to the sequel and nobody should have to ask which is
newer, **especially in daytime and from the air**, where the gain is smallest today.

Read first: `design/ENGINEERING.md` (rules: never run Unity on `game/`, no git, own your files, surgical edits to shared
files, one MonoBehaviour per file), `design/BIBLE.md` (Look), `design/UPGRADE.md` (reference app, harness, perf bar),
`design/integration-notes.md` (what every lane did), and this file.

## Where we are (lead review of the combined build)
Combined-build shots: `/private/tmp/claude-501/-Users-nearby--t3-projects-beets-2/c824e3d4-b4ea-4143-8f38-23acb5f303d2/scratchpad/shots/final/`
(`sheet_day.jpg`, `sheet_mood.jpg`, single PNGs) and `.../shots/fix2/`. Golden hour, night, storm and close-ups now read
as a new generation. Weak:
- **Daytime from the air / at range**: the island fly-over reads flat. Fields are round brown blobs on even green,
  the ground has little large-scale variation, distance has little aerial perspective, the sea is plain.
- **Water features**: the waterfall is a flat translucent sheet; streams/fountains/pools lack churn, foam and mist.
- **Interiors and lit windows**: no skylight beams in the Shed, buildings don't glow from within at night, interiors
  have no reflections.
- **Characters**: skin and eyes use the generic Paint/Glaze materials; faces lack wrap/subsurface warmth, eye wetness
  and catchlights. Birds read as tan cardboard cards in sun. Thin white palm trunks stand by the waterfall.
- **Image quality**: shimmer on grass and thin geometry in motion, LOD pop, texture filtering at grazing angles.

## Lanes and ownership
| Lane | Owns | Shared files it may touch surgically |
| --- | --- | --- |
| G. Daytime & aerial | `Shaders/Terrain.shader`, `Sky.shader`, `Water.shader` (the sea, ponds), `Scripts/Game/Post.cs` (grade), `DayNight.cs`, `Weather.cs` (cloud shadows/haze), the **splat section** of `blender/world.py` (`# ---- splat` block: soil/path/sand/grass masks, field-edge shapes in the splat only) | `BeetsCommon.hlsl` (fog/aerial helpers), `BeetsBuild.cs` (terrain/sky/water material setup) |
| H. Water features | `Shaders/Flow.shader`, `Glass.shader`, `waterfall()` in `blender/landmarks.py`, the frozen waterfall in `blender/nature.py`, fountains' water parts; mist/spray emitters (new `Scripts/World/WaterLife.cs` or similar) | `Fx.cs` (append new effect functions only), the stream section of `world.py` (stream mesh only), `BeetsBuild.cs` (flow/glass materials, new placement kinds) |
| I. Interiors & night light | `Scripts/Game/SunShafts.cs`, `Shaders/Shafts.shader`, `Env.cs` lamps/lights, reflection/light probes, window glow at night (e.g. a `Window` material or emissive window parts) | `BeetsBuild.cs` (lights/probes/materials section), `town.py`/`props.py`/`landmarks.py` for window parts and material names only, `Prop.shader` (append emissive-window/night hooks only) |
| J. Image quality & tiers | `UI/Settings.cs` (quality), URP assets in `Assets/Settings`, AA (try URP TAA on High/Ultra, compare SMAA/MSAA), shadow filtering/softness, anisotropic filtering, mip bias, LOD fade / pop-in, specular/alpha AA on `Plants.shader`/`Foliage.shader` (AA only), Low/phone/web cost checks | `BeetsBuild.cs` (pipeline/texture import settings) |
| K. Characters & creatures | New `Shaders/Character.shader` (or Prop variant) with `Skin`, `Eye`, `Hair` materials; material names in `blender/chars.py`; `Shaders/Critter.shader` (bird/butterfly look); palm trunks in `blender/nature.py`; robot face screens' look (`Screen.shader`) | `BeetsBuild.cs` (new materials), `Story/Npc.cs` (material hooks only, e.g. blush/eye shine, not animation) |

If you need something in another lane, write it in your report for the lead; don't edit their files. Gameplay data
(beet positions, field totals, item placements, reach chain) must not change: `world.py` art changes must leave
`WORLD beets 256088 fields 48` and the placements of gameplay items identical (diff `Editor/placements.json`).

## Verification (same as UPGRADE.md, plus)
- Harness: `/private/tmp/claude-501/-Users-nearby--t3-projects-beets-2/c824e3d4-b4ea-4143-8f38-23acb5f303d2/scratchpad/harness`
  (copy to your scratch, fix paths). Views used for the combined build:
  `.../scratchpad/views_final.txt` and `views_fix.txt`.
- **Gotcha**: if you `rsync --delete` Assets into a clone, run `BeetsBuild.All` before `BeetsBuild.Mac`, or the player
  ships without the generated world (≈228 MB instead of ≈294 MB).
- Up to three Mac builds each; five workers share one machine. Measure fps by alternating before/after runs and taking
  medians (single runs swing ±30% under shared load).
- Show three-way comparisons (first game / sequel now / sequel after) where the first game has a comparable view;
  otherwise before/after. Targets: Prairie High ≥ 144 fps, fly-over High ≥ 90, Low no slower than now.
- Report: what changed, files touched, fps, image paths, notes for other lanes, what's left. Keep the owner's personal
  details out of everything.
