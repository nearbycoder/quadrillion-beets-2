# The world of Quadrillion Beets 2

`blender/world.py` builds this. Coordinates are metres, +X east, +Z north, 0 at the town square; the same convention
as the first game. Angles are degrees anticlockwise from east, as `P(r, deg)` in the generator.

## Size

| | First game | Sequel |
| --- | --- | --- |
| Heightfield | X −150…330, Z −300…150 (481 × 451) | X −440…440, Z −420…380 (881 × 801) |
| Walkable land | ≈ 95,000 m² | ≈ 250,000 m² |
| Areas | 8 | 12 |
| Fields | 26 | 47 |
| Beets | 86,396 | ≈ 256,000 |

## Layout

```
                          N (90°)
                 FROSTBEET     TURBINE
                   PEAKS        RIDGE  (plateau, y≈18)
                 (y 20–55)   ┌──────────┐
                     \       │  lab  ⛏ lift
             SOGGY    \      └────┬─────┘
             BOTTOM    gate       gate        WOBBLY
              BOG ─────────────────────────── ORCHARD
                 \          BEETSBURG          /
   WHISPERING     gate     (town, r≈50)    gate
     WOODS     ALLOTMENTS ◯  ⚡ 8 stones  ◯ ───── SUGARBEET PRAIRIE ─── Storm Bridge ── VOLT ISLAND
                 (start)          gate                 \                              (the Beetaloo)
                              BRINE BEACH           gate
                         (docks, lighthouse)       BORSCHT CANYON
                      Smuggler's Cove                (mesas, geysers)
                                  S

         THE UNDERROOT: a separate cave under the sea in the south-west corner, reached by the lift on the Ridge.
```

## Areas, in the order they open

`id` is the zone index the game uses. Gate positions are where the gate stands; it opens into the area.

| id | Key | Title | Where | Ground | Gate | Key from |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | Allotments | The Allotments | Walled pocket at `P(86, 205)`, r 24 | Flat, y 4 | On the hub wall at 205°, faces the hub, opens from inside | Clearing field 1 |
| 1 | Prairie | Sugarbeet Prairie | Sector −40°…40°, r 58…250, east coast at x≈275 | Rolling, y 3–7 | Hub wall at 0° | Prairie key (on its pedestal in the Shed) |
| 2 | Orchard | Wobbly Orchard | Sector 40°…95°, r 58…185 | Hilly, y 4–14 | Hub wall at 65° | Prairie field 3 |
| 3 | Bog | Soggy Bottom Bog | Sector 95°…185°, r 58…190 | Low and wet, y 1.2–3, ponds | Hub wall at 135° | Orchard field 3 |
| 4 | Ridge | Turbine Ridge | Sector 50°…130°, r 190…300 | Plateau y 18, ramps up from the Orchard and the Bog | At the top of the ramp, `P(185, 95)` | Bog field 3 |
| 5 | Beach | Brine Beach | Sector 225°…320°, r 58…215, south coast | Dunes y 2–5, beach, docks | Hub wall at 270° | Ridge field 3 |
| 6 | Peaks | Frostbeet Peaks | Sector 130°…220°, r 195…330 | Shelves y 20, 28, 36, peak 55 | Mountain pass, `P(192, 170)` | Beach field 3 |
| 7 | Canyon | Borscht Canyon | Sector 285°…350°, r 190…320 | Canyon floor y 2, mesas y 16–24 | Canyon mouth, `P(188, 320)` | Peaks field 2 |
| 8 | Underroot | The Underroot | Cave centred `(−320, −320)`, r 75, floor y −45 | Cave | Mine lift on the Ridge at `P(255, 118)` (pay 2,500 to fix) | — |
| 9 | Volt | Volt Island | Island centred `(365, 10)`, r 62 | y 5, the Beetaloo on a rise | Storm Bridge from `(272, 10)` to `(306, 10)` | All 8 Thunder Stones |
| 10 | Cove | Smuggler's Cove | Behind the waterfall at `P(228, 248)` | Sand y 1.6 | A gap behind a waterfall in the cliff | Find it |
| 11 | Summit | Summit Patch | The top of the Peaks, `P(300, 175)` | y 55 | Climb, or the Pogo Stick | Find it |

Between the Allotments and the Bog, sector 185°…225°, is **Whispering Woods**: thick forest with no fields, paths,
collectables and a fountain. It makes the west feel wild and stops the hub being a perfect circle.

## Fields

`reward` is one of `speed`, `harvest`, `income`, `power`, `key`, `propeller`, `bigincome`. Counts are targets; the
generator warns if there isn't room.

| Area | Fields (count, reward) | Total |
| --- | --- | --- |
| Allotments | 300 key | 300 |
| Prairie | 900 speed · 1,200 harvest · 1,600 **key** · 2,000 income · 2,400 power · 2,600 propeller | 10,700 |
| Orchard | 2,500 speed · 3,000 harvest · 3,200 **key** · 3,500 income · 3,800 power | 16,000 |
| Bog | 3,500 speed · 4,000 propeller · 4,200 **key** · 4,500 income · 5,000 harvest · 5,200 power | 26,400 |
| Ridge | 4,500 speed · 5,000 power · 5,500 **key** · 6,000 income · 6,500 harvest | 27,500 |
| Beach | 4,800 speed · 5,200 propeller · 5,600 **key** · 6,000 income · 6,400 harvest · 7,000 power | 35,000 |
| Peaks | 6,000 harvest · 6,800 **key** · 7,500 income · 8,000 power · 8,500 propeller | 36,800 |
| Canyon | 6,500 speed · 7,000 harvest · 7,500 propeller · 8,000 income · 8,500 power · 9,000 harvest | 46,500 |
| Underroot | 7,000 harvest · 8,000 income · 9,000 power | 24,000 |
| Volt Island | 9,000 income · 10,000 propeller · 12,000 power | 31,000 |
| Smuggler's Cove | 777 bigincome | 777 |
| Summit Patch | 1,111 bigincome | 1,111 |

Keys: `OPENS = {-1: 1, 0: 0, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7}` (the zone the key is found in, −1 being the Shed,
maps to the gate it opens).

## Beetsburg (the hub)

Flat at y 4, radius 50, ringed by a low stone wall with five gates. Cobbled paths. In it:

- **Town square** at the centre, with the **Storm Drain** (the sealed manhole that crackles), and the eight **Thunder
  Stones** in a ring of radius 20 around it.
- **The Shed** (replaces the barn): `(18, 14)`, door facing the square. Tool wall with 9 shop tools, the jukebox,
  the Prairie key on its pedestal, the replant lever, the seed counter.
- **Town hall**: `(-16, 22)`, steps facing the square. The Mayor stands on the steps. Bobblehead shelves inside the
  porch (30 slots).
- **Station**: `(-6, -26)`, a platform and a little steam train (Beet Rail).
- **Substation**: `(24, -16)`, fenced transformers, Trix.
- **Bolt's charging dock**: `(6, 6)`.
- **Market stalls**, lamp posts, benches, a bandstand, flower planters, bunting between the lamps.
- One sell chute (free), two fountains (Speed, Luck).

## People

| Kind | Model | Where |
| --- | --- | --- |
| `npc` id `bolt` | `RobotPlucker` with a little antenna (`NpcBolt`) | Hub `(6, 6)` |
| `npc` id `trix` | `NpcTrix` | Hub substation; moves to the Ridge lab after the Ridge opens; Volt Island at the end |
| `npc` id `mayor` | `NpcMayor` | Town hall steps |
| `npc` id `tilly` | `NpcTilly` | Inside the Shed behind the counter |
| `npc` id `prof` | `NpcProf` | Ridge lab, `P(240, 85)` |
| `npc` id `mother` | `NpcMother` | Bog, under the great willow at `P(150, 150)` |
| `npc` id `captain` | `NpcCaptain` | Beach docks, `P(185, 262)` |
| `npc` id `sven` | `NpcSven` | Peaks base camp, `P(205, 165)` |
| `npc` id `dusty` | `NpcDusty` | Canyon mouth, `P(200, 315)` |
| `npc` id `dj` | `NpcDj` | Volt Island, only during the ending |

## Things to place, per area

Counts across the whole world. The generator spreads them so every area has some, harder ones in later areas.

| Kind | Model | Count | Notes |
| --- | --- | --- | --- |
| `sell` | `SellChute` | ≈ 40 | First in each area free, the rest priced up the chain |
| `robot` | `RobotPlucker` / `RobotCollector` / `RobotHauler` / `RobotDrone` | ≈ 30 | 3 per area; drones from the Ridge on |
| `fountain` | `Fountain` | 14 | Buffs `speed`, `harvest`, `income`, `power`, `luck` |
| `chest` | `Chest` | 50 | |
| `coins` | `CoinPile` | 60 | |
| `buried` | `TreasureX` | 12 | Three are the Captain's map |
| `juicebox` | `JuiceBox` | 40 | Buff `giant`, `doublebag`, `zaphands`, `overclock`, `coinrain` |
| `voltcell` | `VoltCell` | 40 | |
| `snack` | `Picnic` | 24 | On picnic blankets |
| `seed` | `GoldenSeed` | 20 | |
| `bobble` | `Bobble_<Name>` | 30 | One per character; see `dialogue.json` for the names |
| `target` | `TargetPost` / `TargetBalloon` | 40 | |
| `postcard` | `Postcard` | 24 | |
| `tape` | `Cassette` | 14 | One per music cue |
| `goat` | `Goat` | 3 | Ledges in the Peaks |
| `keyped` | `Pedestal` | 8 keys + 7 propellers | |
| `stone` | `ThunderStone0..2` | 8 | Ring round the square |
| `pylon` | `VoltPylon` | 4 | Round the Beetaloo |
| `station` | `Station` | 9 | Hub and areas 1–7, 9 |
| `pickup` | `Boomerang`, `Radio`, `Pogo` | 3 | Orchard, Ridge, Summit |
| `giant` | `GiantBeet` | 1 | Canyon, on a mesa |
| `geyser` | `Geyser` | 10 | Canyon; launches you upward |
| `lift` | `Elevator` / `LiftRails` | 1 pair | Ridge ↔ Underroot |
| `bridge` | `StormBridge` | 1 | Hidden under the sea until the stones wake |
| `beetaloo` | `Beetaloo` | 1 | Volt Island centre `(372, 10)` |
| `lever` | `BigLever` | 1 | At the Beetaloo's door |
| `waterfall` | `Waterfall` | 1 | Hides Smuggler's Cove |
| `windturbine` | `WindTurbine` | 12 | Ridge |
| `lighthouse` | `Lighthouse` | 1 | Beach |
| `ship` | `PirateShip` | 1 | Beach docks |

## Scenery, per area

| Area | Trees and scatter | Landmarks |
| --- | --- | --- |
| Beetsburg | Planters, lamp posts, bunting, benches, flower beds | Shed, town hall, station, substation, bandstand |
| Allotments | Brick walls, cold frames, bean poles, a scarecrow, the crashed train | Crashed Beet Express |
| Prairie | Sparse round trees, hay rolls, sunflowers, windpumps | Big windpump, red barn ruin |
| Orchard | Rows of crooked apple and pear trees, beehives, ladders, falling leaves | Cider press, giant crooked tree |
| Bog | Willows, reeds, cattails, lily pads, logs, fireflies at night, boardwalks | The great willow (Mother Mandrake) |
| Ridge | Grass tufts, rocks, wind turbines, power lines | The Professor's lab, the radio mast |
| Beach | Palms, dune grass, shells, driftwood, pickle barrels, rocks | Lighthouse, docks, the pirate ship, waterfall |
| Peaks | Snowy pines, boulders, ice crystals, snowmen | Base camp tents, frozen waterfall |
| Canyon | Cacti, red boulders, dead trees, mine carts, geysers | Mesas, the giant beet, rope bridges |
| Underroot | Glowing roots, crystals, glow mushrooms, stalactites, minecart rails | Root arches |
| Volt Island | Burnt trees, Tesla coils, cables, puddles | The Beetaloo |
