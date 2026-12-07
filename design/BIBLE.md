# Quadrillion Beets 2: Electric Beetaloo

*The design bible. Everything the game says, plays and builds starts here. The machine-readable parts are
`dialogue.json` (every spoken and written line) and `audio.json` (every music cue, sound effect and voice, with the
exact ElevenLabs prompt and settings). The world generator reads its layout from `world.md`'s numbers.*

## The pitch

> At the end of the first game the robots pulled up one last beet. It was wearing boots. It was you.
>
> Now you're on the mainland. A freak lightning storm, the **Big Zap**, has knocked out the Beetaloo, the giant
> beet-shaped power station that runs the town of Beetsburg. Every volt in the grid has gone into the soil, and the
> soil has done what soil does with free electricity: it has grown **a quarter of a million supercharged beets.**
>
> The town is broke, the lights are off and the Mayor is panicking. Pull up the beets, sell them, buy better ways to
> pull them up, put robots to work, wake the Thunder Stones, raise the Storm Bridge and switch the Beetaloo back on.
>
> What happens when you do is called an **Electric Beetaloo**, and nobody in Beetsburg has ever seen one.

**The joke in the subtitle** is the classic sequel title (*2: Electric Boogaloo*). In the game it's a literal event,
the power-station party that ends the game, and the townsfolk talk about it the whole way through like a legend
nobody quite believes.

## What a sequel owes the first game

Everything from *Quadrillion Beets* comes back and works the same way, so players of the first game feel at home:

| From the first game | In the sequel |
| --- | --- |
| Pull, sell, upgrade loop | Same, with deeper upgrade tracks and two new tools |
| 8 tools (hands, pitchfork, rake, vacuum, launcher, boomerang, airstrike, robo-beacon) | All 8, plus **12 new ones: 20 in all** (see *The arsenal*) |
| Pluckers, collectors, haulers, propellers | All of them, plus the **Drone** (a flying collector that ignores walls) |
| Keys earned by clearing fields, one per gate | Same rule, 8 gates instead of 5 |
| Mandrakes, standing stones, Beet Souls, abilities | Mandrakes wake **Thunder Stones**, souls buy abilities |
| The well, the pylons, the Great Gate | The **Storm Bridge**, the **Volt Pylons**, the **Beetaloo** |
| Mine lift to a cave | Mine lift to **the Underroot**, which is twice the size |
| 5 kinds of pickup (chests, coin piles, 3 fountain buffs, the radio, propellers) | **14 kinds** (see *Pickups*) |
| 26 collectables (10 figurines, 16 bullseyes) | **186 collectables in 7 sets** (see *Collectables*) |
| Boom beets, giant beet, airstrike radio | All of them, plus geysers and lightning strikes |
| Three save slots, NG+ | Same |
| Keyboard, controller, touch, phone portrait layout | Same |
| Windows, Mac, Linux, web, iPhone, iPad, Xbox | Same |

**New in the sequel**

- **People.** Ten characters with voices, faces and opinions. Talk to them with **E**. They give directions, hand
  out errands and react to what you've done.
- **Bolt on the radio.** The robot from the first game's ending calls you on the radio when something happens. This is
  most of the new dialogue, and it means the story keeps moving while you farm.
- **A world 2.6× larger**: 12 areas, 47 fields and 256,000 beets, against the first game's 8 areas, 26 fields
  and 86,000.
- **Beet Rail.** A little train with a station in every area. Ride it once you've walked there.
- **Day and night.** A 24-minute day. Fireflies, lamps, stars and a moon at night. Beets glow faintly after dark,
  because they're full of electricity.
- **Storms.** Sometimes a thunderstorm rolls in. Lightning strikes knock beets loose, and a strike on a Thunder Stone
  is worth seeing.
- **The arsenal**: 20 tools, 2.5× the first game's 8. They include a rideable tractor, a pogo stick, a tornado in a jar
  and a boom box that drops the bass on a field.
- **Pickups and collectables**: 14 kinds of pickup and 186 collectables, against the first game's 5 kinds and 26.
- **Cutscenes** for the arrival, every gate, the Storm Bridge and the ending, with skippable, smooth camera work.

## The cast

Every character is a vegetable except Bolt. They're built in Blender from the same parts as the beets, with big eyes
and simple mouths that move when they talk. Voice notes are in `audio.json`.

| Who | What | Where | Voice |
| --- | --- | --- | --- |
| **Bolt (B0-LT)** | The Plucker robot that pulled you up in the first game. Literal, loyal, speaks in capitals, very proud of you. Your guide on the radio | Charging dock in the town square, then the radio | Flat, upbeat robot, deadpan comic timing |
| **Trix Volt** | Beet electrician with a hard hat and a tool belt. Fast-talking, excitable, a bit reckless. Wants the Beetaloo back on more than anyone | The substation in town, then Turbine Ridge, then Volt Island | Young, bright, quick, slightly scratchy |
| **Mayor Parsnip Puddleworth** | Long, pale and pompous. Lost his bobblehead collection in the Big Zap. Takes credit for everything you do | Town hall steps | Plummy, theatrical, self-important |
| **Tilly Turnip** | Runs the Shed, the tool shop. Grandmotherly, dry, has seen it all, sells you everything | The Shed | Warm older woman, deadpan |
| **Professor Kohlrabi** | Tiny scientist with goggles and wild leaves. Builds the robots and the Beet Rail. Talks too much about science | His lab on Turbine Ridge | Excitable, nasal, fast |
| **Mother Mandrake** | The oldest mandrake. Huge, mossy and ancient. Whispers, then screams | Deep in Soggy Bottom Bog | Whispery, ancient, sudden loud screech |
| **Captain Radish Redbeard** | A small round radish with a huge beard. Pirate. Very bad at being a pirate | The docks on Brine Beach | Gravelly sea-dog, over the top |
| **Sven Swede** | A rutabaga (a "swede") mountaineer. Calm, wise, extremely Scandinavian about the cold | Frostbeet Peaks base camp | Calm, slow, Nordic accent |
| **Dusty Rhubarb** | A prospector in Borscht Canyon. Thinks the beets are gold. Isn't entirely wrong | The canyon | Old western prospector, cackling |
| **DJ Shallot** | Only appears at the end. Plays the Electric Beetaloo | Volt Island | Smooth radio DJ |

## The world

The full layout with coordinates is in `world.md`. In short: a big round island, **Beetsburg** in the middle, an inner
ring of four areas around the town, an outer ring of four bigger areas beyond them, a cave underneath, a secret cove,
a summit patch and **Volt Island** out to the east.

| # | Area | Feel | Fields | Beets | Gate opened by |
| --- | --- | --- | --- | --- | --- |
| 0 | **The Allotments** | Walled vegetable garden, where the train crashes | 1 | 300 | Clearing it opens the garden gate from inside |
| — | **Beetsburg** | Town square, cobbles, market stalls, the Shed, town hall, station, substation | — | — | — |
| 1 | **Sugarbeet Prairie** | Golden rolling grassland, windpumps, hay | 6 | 10,700 | Prairie key (on its pedestal in the Shed) |
| 2 | **Wobbly Orchard** | Hills of crooked fruit trees, beehives, a cider press | 5 | 16,000 | Prairie key |
| 3 | **Soggy Bottom Bog** | Boardwalks, reeds, fireflies, willow trees, ponds | 6 | 26,400 | Orchard key |
| 4 | **Turbine Ridge** | High windy plateau, wind turbines, the Professor's lab, the mine lift | 5 | 27,500 | Bog key |
| 5 | **Brine Beach** | Sand, docks, a lighthouse, pickle barrels, the Captain's ship | 6 | 35,000 | Ridge key |
| 6 | **Frostbeet Peaks** | Snowy mountain shelves, pine trees, ice, base camp | 5 | 36,800 | Beach key |
| 7 | **Borscht Canyon** | Red rock canyon, mesas, geysers, mine carts | 6 | 46,500 | Peaks key |
| 8 | **The Underroot** | A vast cave of glowing roots and crystals | 3 | 24,000 | Mine lift on Turbine Ridge (pay to fix it) |
| 9 | **Volt Island** | Storm-blasted island with the Beetaloo in the middle | 3 | 31,000 | The Storm Bridge (wake all 8 Thunder Stones) |
| 10 | **Smuggler's Cove** | Secret beach behind a waterfall on Brine Beach | 1 | 777 | Find it |
| 11 | **Summit Patch** | Secret patch on the highest peak | 1 | 1,111 | Climb it |
| | **Total** | | **47** | **≈256,000** | |

## The story, step by step

The objective line in the corner always shows one or two of these. Radio calls from Bolt mark each step.

1. **Arrival** (cutscene). The Beet Express rattles in over the hills and stops in the Allotments with a crunch.
   Bolt meets you. *Pull up 5 beets.*
2. **First sale.** Sell at the chute. *Buy an upgrade.*
3. **Clear the Allotments.** The garden key lights up. Open the garden gate into Beetsburg (cutscene: the town
   reveal, dark and powerless, the Beetaloo on the horizon).
4. **Meet the town.** Talk to the Mayor, Tilly and Trix. Tilly points you to the Prairie key on its pedestal in the Shed.
5. **The key chain.** Prairie → Orchard → Bog → Ridge → Beach → Peaks → Canyon. Each key comes from one field in the
   area before. Each gate has a short cutscene.
6. **Mandrakes** start appearing in big fields once the Orchard is open. Mother Mandrake in the Bog explains the
   Thunder Stones: eight stones in a ring around the town square. Feed each one a Mandrake.
7. **The Storm Bridge** (cutscene). The eighth stone wakes, a storm gathers over the town, lightning hits all eight
   stones at once and the Storm Bridge rises out of the sea to Volt Island.
8. **Volt Island.** Four Volt Pylons around the Beetaloo, each wanting a Mandrake. Trix is waiting.
9. **The switch.** Every pylon lit, every field on the island cleared: pull the big lever.
10. **The Electric Beetaloo** (ending cutscene). The Beetaloo lights up, the whole island's lights come on in a wave,
    fireworks, DJ Shallot drops the beat, everyone you met dances, credits roll over the party. NG+ unlocks.

**Errands** (optional, each with its own reward and lines):

- **The Mayor's bobbleheads.** 30 hidden around the world. They go on the shelves in town hall. All 30: a golden
  statue of the Mayor appears in the square (of you, after an argument).
- **The Captain's treasure.** Redbeard has a map with three X marks he can't read. Each X is a buried chest
  (dig it with the pitchfork).
- **Sven's lost goats** (three snow goats on ledges in the Peaks). Push them home.
- **Dusty's gold.** Bring Dusty the giant beet from the canyon (the first game's giant beet, bigger). He's
  disappointed and delighted.
- **The Professor's robots.** Fix one of every robot type, then he builds you the Drone.
- **Bullseyes**: 40 targets, 25 coins each, a Beet Soul for every fifth.

## The arsenal: 20 tools

The first game's eight come back unchanged, so anyone who mastered them can carry on. The twelve new ones each do
something the old ones can't. Each has 3 to 5 upgrade tracks and a Beet Soul ability once maxed, as before. Tools
are bought in the Shed, found in the world, or given by a character.

| # | Tool | How you get it | What it does | Soul ability |
| --- | --- | --- | --- | --- |
| 1 | Bare Hands | Start | Tug beets one at a time, grab handfuls | Ground Pound |
| 2 | Pitchfork | Shed, 90 | Stab a patch in front of you | Faultline |
| 3 | Rake | Shed, 240 | Drag a strip of beets loose and towards you | Magnet Tines |
| 4 | Beet Vacuum | Shed, 600 | Suck up loose beets in a cone | Turbo Motor |
| 5 | Beet Launcher | Shed, 1,600 | Fire exploding beets | Cluster Beets |
| 6 | Boomerang | Found in the Orchard | Cuts a path out and back | Triplets |
| 7 | Airstrike | The radio on Turbine Ridge | A plane bombs a strip | Cleanup Crew |
| 8 | Robo-Beacon | Shed, 600 | Calls your robots to you | Overclock |
| 9 | **Zap Hoe** | Trix, after the Prairie | Lightning jumps from beet to beet in a chain | Storm Chain: every jump forks |
| 10 | **Gust Fan** | Shed, 900 | A leaf blower that pushes loose beets into piles, or straight into a chute | Gale: the fan pulls as well as pushes |
| 11 | **Scythe** | Shed, 2,400 | Spin in a full circle and loosen everything round you | Reaper Spin: hold to keep spinning |
| 12 | **Lasso** | Dusty Rhubarb, Borscht Canyon | Rope a row of beets at range and yank them all out; also catches Mandrakes from afar | Stampede: the rope drags you along the row |
| 13 | **Magnet** | Professor Kohlrabi | Held up, pulls every loose beet and coin in a big radius to you | Lodestone: also works while you hold another tool |
| 14 | **Water Cannon** | Captain Redbeard, Brine Beach | A long jet that soaks a line of soil so beets float up out of it | Flood: leaves a puddle that keeps popping beets |
| 15 | **Mole Bot** | Shed, 4,000 | Releases a robot mole that burrows a wiggly path, popping up everything it passes | Mole Family: three moles |
| 16 | **Boom Box** | Bolt, after the first Thunder Stone | Drops the bass: a shockwave ring bursts out across the field | Encore: a second, bigger drop |
| 17 | **Tornado Jar** | Sven Swede, Frostbeet Peaks | Uncork a little tornado that wanders, eats loose beets and spits them into the nearest chute | Twister Twins |
| 18 | **Pogo Stick** | Found on the Summit | Bounce higher than any jump; every landing is a ground pound | Moon Bounce: hold to float |
| 19 | **Tractor** | Shed, 12,000 | Ride it. Harvests a wide strip as you drive and goes twice as fast as you can run | Combine: it bags beets as it goes |
| 20 | **Thunder Rod** | The Storm Bridge | Hold it up and lightning carves a long line through a field | Supercell: three strikes |

## Pickups: 14 kinds

| Pickup | What | Count in the world |
| --- | --- | --- |
| Coin pile | Coins, scaled to the area | 60 |
| Chest | More coins; opens with E | 50 |
| Buried treasure | A glinting X; dig it with the pitchfork, scythe or mole | 12 |
| Fountain | One drink of a timed buff, refills slowly. Now 5 buffs: Speed, Harvest, Income, **Power**, **Luck** | 14 |
| Juice Box | A floating power-up that respawns daily: **Giant** (you grow 3×, so does your reach), **Double Bag**, **Lightning Hands** (every tug zaps), **Overclock** (all robots double speed), **Coin Rain** (every beet drops a coin) | 40 spawn points |
| Golden Beet | A rare beet that sparkles in any field; worth 100× | Random, about 1 in 4,000 |
| Propeller | Lets one robot fly | 7 |
| Volt Cell | Spend at the Professor's lab on robot parts (Drone, Turbo, Solar) | 40 |
| Tool in the world | Boomerang, Airstrike radio, Pogo Stick | 3 |
| Golden Seed | Plant it in the Allotments; it grows into a golden beet that pays out forever (also a collectable set) | 20 |
| Battery Pack | Instantly fills the Thunder Rod and Zap Hoe | At every station |
| Lightning beet | Beets struck in a storm drop a crackling pickup that refills Zap tools and gives coins | During storms |
| Mandrake | As before: chase, tire, catch | Spawn from big fields |
| Snack | Bread, cheese and pickles left out at picnic spots; heals a robot's mood | 24 |

## Collectables: 7 sets, 186 items

| Set | Count | Reward |
| --- | --- | --- |
| **Bobbleheads** (the Mayor's lost collection, each a different character from both games) | 30 | Town hall shelves fill up; the golden statue |
| **Bullseye targets** | 40 | 25 coins each, a Beet Soul every fifth |
| **Postcards** (written during the Big Zap; each is a joke and a clue) | 24 | A page in the Scrapbook, and the last one marks Smuggler's Cove |
| **Cassette tapes** | 14 | One per music track; plays on the jukebox in the Shed |
| **Golden Seeds** | 20 | Plant them in the Allotments; each grows a golden beet that pays every sunrise |
| **Lost goats, treasure maps, gold** | 8 | Each errand's reward |
| **Thunder Stones and Volt Pylons** | 12 | The story |
| **Achievements** | 72 | (The first game had 32.) |

## Cutscenes

All cutscenes run on the existing `Cine` camera system, extended with eased spline paths, letterbox bars, depth of
field, and voiced subtitles. They're skippable (hold **E** / **A** to speed up, **Esc** / **Menu** to skip) and
never cut the frame rate. The shot lists are in `cutscenes.md`.

1. **Arrival** (≈35 s). Aerial swoop over the island at dawn, then the train, the crunch and Bolt.
2. **Gate opens** (≈6 s each). Padlock zap, gate swings open, a sweep over the new area, its name.
3. **Beetsburg reveal** (≈14 s). Over the garden wall, the dark town, the Beetaloo on the horizon with a lightning
   flicker.
4. **Thunder Stone wakes** (≈4 s). Lightning strike, rune glow.
5. **The Storm Bridge** (≈30 s). The storm gathers, eight strikes, the sea boils and the bridge rises in segments.
6. **The Electric Beetaloo** (≈90 s plus credits). Described above.

## The look (graphics: 2-3× the first game)

The first game had clean flat shading with one sun, bloom and neutral tonemapping. The sequel keeps its chunky,
toy-like charm and adds depth, light and atmosphere:

- **Lighting**: ACES tonemapping with a warm grade per area; soft shadows with four cascades; SSAO; light
  wraps around leaves (subsurface tint on beet leaves and foliage); rim light; a day and night cycle with dawn and
  dusk colour.
- **Sky**: gradient sky with a sun disc and halo, two layers of drifting clouds, stars and a moon at night, storm
  clouds.
- **Atmosphere**: height fog and distance haze that take on the sky's colour, so the bigger world fades softly.
  Light shafts from the sun in the Orchard and the Underroot.
- **Water**: depth colour, shoreline foam, moving normals, sky reflections, sparkles; the bog is murky green with
  lily pads.
- **Plants**: denser grass that bends away from you, wind gusts across fields, beet leaves that sway and glow faintly
  at night, falling leaves in the Orchard, snow on pines in the Peaks.
- **Detail**: bevelled props with baked AO and edge wear, new character models, more scatter (flowers, reeds,
  shells, crystals), and a dust and sparkle pass on everything you pull up.
- **Smoothness**: 60 fps minimum on a five-year-old laptop, 120 on a Mac or Xbox Series X, steady on iPhone with the
  dynamic resolution from the first game. Everything is GPU-instanced and culled by distance, and the far half of the
  world uses lower LODs.

## Music and sound

The full cue sheet, every sound effect and every ElevenLabs prompt are in `audio.json`, explained in `audio.md`.

- **14 music cues**: title theme, Beetsburg by day and by night, one track per area, a storm and Storm Bridge
  stinger, the Electric Beetaloo party track (with a chanted hook), and credits.
- **The first game's 90 sound effects** come back. **50 new ones** cover the new tools, the train, people, weather,
  night, water and each new area's ambience.
- **About 240 voice lines (≈20,000 characters)** for ten characters, plus written postcards and tips.

## Platforms

The same as the first game, kept from its build menu and GitHub workflows: Windows, Mac (notarized DMG), Linux, the
web, iPhone and iPad (with the phone portrait layout), and Xbox (UWP). Saves are kept separately from the first game,
and a finished first-game save unlocks a small thank-you: the first game's golden figurine on the Shed shelf and a
"Returning Farmer" achievement.
