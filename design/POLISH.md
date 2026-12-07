# Model polish pass (second pass on every model)

The owner wants every model in Quadrillion Beets 2 to look *much* better: a clear step up in quality, not a tweak.
Five workers run at once, each owning one or two Blender scripts. Read `design/ENGINEERING.md` (rules for parallel
work: never run Unity on `game/`, no git), the *Look* section of `design/BIBLE.md`, `design/integration-notes.md`
and `blender/beetlib.py` first.

## What "better" means here
The style is chunky, friendly, hand-made cartoon (think a polished modern stylised farming game), lit by a stylised
URP shader (`game/Assets/Shaders/Prop.shader`, `Foliage.shader`, `Plants.shader`) that reads vertex colour, baked AO in
vertex alpha, and a small fixed set of materials (`Materials()` in `game/Assets/Editor/BeetsBuild.cs`: Paint, Plastic,
Leafy, Wood, Bark, Metal, Cloth, Hay, Rubber, Glaze, Emit, Rock, RockMoss, Glass, Screen, Leaves...). Aim for:
- **Silhouette and proportion first**: appealing, readable shapes at gameplay distance (5–40 m), exaggerated where it
  helps, no stiff box-on-box constructions. Organic things curve and taper; nothing perfectly straight that shouldn't be.
- **Bevels that catch light** on every hard edge; smooth shading where surfaces are soft; no faceted spheres/cylinders
  at close range (enough segments where the camera gets close, fewer where it doesn't).
- **Secondary and tertiary detail** that tells a story: planks with gaps and nails, rivets, seams, stitching, worn
  corners, dents, moss at the base, rust streaks, chipped paint, knots in wood, labels — chosen, not scattered noise.
- **Colour**: rich, harmonious palettes with per-piece variation, gradients (darker toward the ground, lighter on top),
  edge highlights and dirt/grime in crevices via vertex colour. Avoid flat single-colour parts and pure greys.
- **Baked AO** tuned so contact shadows and crevices read (aodist per model).
- Consistency: every model must look like it belongs in the same game as its neighbours.

## Hard constraints (other code depends on these)
- Keep every **model name**, **part/object name** the code looks up, **pivot**, **orientation** (+Z forward, Y up,
  Unity-space authoring), **overall size and footprint**, door/floor/rail heights, and collider-relevant shapes.
  `design/integration-notes.md` lists many (Shed interior, Station rails and NameBoard, Beetaloo door and lever,
  StormBridge segments, Train wheels, WindTurbine/Windpump rotors, Lighthouse lamp, Waterfall passage, ThunderStone and
  VoltPylon cradles, BigLever handle, character parts Head/EyeL/EyeR/BrowL/BrowR/Mouth/ArmL/ArmR, tool parts...). Grep
  the C# (`game/Assets/Scripts`, `game/Assets/Editor/BeetsBuild.cs`) for `Part("`, `Parts.Find(`, `StartsWith("` and
  the model's name before changing any object structure.
- **Triangle budgets**: things placed or instanced in large numbers must not get heavier — `Beet_LOD0..3` (256,000
  instances) within +10% of current, grass/bush/tree/rock/cliff/wall/deco models within +25%. Quality there comes from
  shape, normals and colour, not triangles. One-off hero models (buildings, landmarks, characters, tools in hand) may
  grow up to about 2x, but report before/after counts for everything.
- `beetlib.py` is shared: you may **add new functions**, never change existing ones or their defaults. If you need a
  new material, add one `Prop(...)` line in `Materials()` in BeetsBuild.cs (surgical edit) and say so in your report.
- Only edit and run the scripts you own. Each script writes its own FBX outputs; that's fine.

## How to verify (required)
1. Before changing anything, render a **baseline preview sheet** of your models (`blender -b -P blender/<script>.py -- <out>.png`
   writes a sheet via `finish_all`; check how your script handles args) and keep it.
2. After: render the same sheet and make a **side-by-side before/after** image. Look at it critically, at full size,
   and iterate until the improvement is obvious. Zoom renders of hero models are encouraged.
3. Check them **in the game** at least once: a staged harness is in `/private/tmp/claude-501/-Users-nearby--t3-projects-beets-2/c824e3d4-b4ea-4143-8f38-23acb5f303d2/scratchpad/harness` (copy it to your own scratch dir and fix
   the paths in the scripts). `build.sh <name>` clones `game/` and builds the scene + a Mac player; `shoot.sh` runs the
   player with `-batchmode -shots <views.txt> -out <dir>` and saves PNGs. Views commands (see `Scripts/Dev/AutoTest.cs`):
   `new`, `hud 0`, `wait s`, `hour h`, `walk`, `go x z yaw dist`, `fly x y z yaw dist`, `spot x y z dist height fov [yaw]`,
   `shot name`, `quality n`... Positions of everything are in `game/Assets/Editor/placements.json`. At most two full
   Mac builds each, please — five workers share one machine.
4. Report: what changed per model family, tri counts before/after, paths to the before/after images and in-game
   shots, files touched, anything left undone. Keep the owner's personal details out of everything.
