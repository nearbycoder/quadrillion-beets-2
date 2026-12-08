<img src="assets/icon.svg" width="64" height="64" alt="">

# Quadrillion Beets 2: Electric Beetaloo

At the end of *Quadrillion Beets* the robots pulled up one last beet, and it was wearing boots. It was you.

Now you're on the mainland. A lightning storm called the Big Zap has knocked out the Beetaloo, the beet-shaped power
station that runs the town of Beetsburg, and every volt in the grid has gone into the soil. The soil has grown
**256,000 supercharged beets**. Pull them up, sell them, buy better ways to pull them up, put robots to work, wake the
Thunder Stones, raise the Storm Bridge and switch the Beetaloo back on.

It is the sequel to [Quadrillion Beets](https://github.com/nearbycoder/quadrillion-beets) and, like the first game,
free and open source.

## What's new

| | First game | The sequel |
| --- | --- | --- |
| World | 8 areas, 26 fields, 86,396 beets | 12 areas, 48 fields, 256,088 beets, 2.6× the land |
| Tools | 8 | 20, including a tractor, a pogo stick, a boom box and a tornado in a jar |
| Pickups | 5 kinds | 14 kinds, including juice-box power-ups, golden beets, volt cells and buried treasure |
| Collectables | 26 | 186 in 7 sets: bobbleheads, bullseyes, postcards, cassette tapes, golden seeds, errands, story stones |
| People | robots | 10 voiced characters, radio calls, errands |
| Getting around | on foot | on foot, the Beet Rail, the tractor |
| Look | one sun, flat light | day and night, storms, fog, clouds, better water and plants |

The full design is in [`design/`](design/): [the bible](design/BIBLE.md), [the world](design/world.md),
[every line of dialogue](design/src/dialogue.py), [the music, sound and voices](design/src/audio.py) and
[the cutscenes](design/cutscenes.md).

## Controls

The game shows the right buttons for a keyboard, an Xbox controller or a touch screen, and you can switch at any time.

| Action | Keyboard and mouse | Controller |
| --- | --- | --- |
| Walk, jump, run | W A S D, Space, Shift | Left stick, A, push the stick all the way |
| Use the tool in your hand | Left mouse button | Right trigger |
| Pick up loose beets | Right mouse button | Left trigger |
| Talk, sell, open, unlock, ride | E | X |
| Switch tool | 1 to 0, or the mouse wheel | Bumpers |
| Upgrades, map | Tab, M | View, D-pad up |
| Beet vision, once you own it | V | Y |
| Pause, settings, scrapbook | Esc | Menu |

On a phone, a tablet or an Android handheld you play with the touch buttons or a connected controller, as in the first
game. Phones play sideways, and an iPad upright too. On Android, Back pauses.

## Change the game

You need [Unity 6000.3.29f1](https://unity.com/releases/editor/archive) and [Blender 5](https://www.blender.org/download/).
Everything in the world is made by scripts, so nothing is placed by hand:

```sh
blender -b -P blender/world.py       # the island, its fields and where everything goes
blender -b -P blender/props.py       # the first game's models
blender -b -P blender/town.py        # Beetsburg's buildings
blender -b -P blender/landmarks.py   # the Beetaloo, the Storm Bridge, turbines, the lighthouse...
blender -b -P blender/chars.py       # the ten characters
blender -b -P blender/tools.py       # all twenty tools
blender -b -P blender/collect.py     # bobbleheads and the other collectables
python3 design/src/dialogue.py       # the script, after editing it
```

Then open the `game` folder in Unity Hub and choose **Beets > 1** and **Beets > 2**, or build with **Beets > 3. Build**.

| Where | What |
| --- | --- |
| `design/` | The design: story, world, script, audio prompts |
| `blender/` | Scripts for every model, the island, textures, icons, buttons, music, sound and voices |
| `game/Assets/Scripts/Game/Game.cs` | Money, progress, the story steps and saves |
| `game/Assets/Scripts/Story/` | Characters, conversations, radio calls and cutscenes |
| `game/Assets/Scripts/Game/Upgrades.cs` | Every upgrade, value and price |
| `game/Assets/Editor/BeetsBuild.cs` | Puts the scene together and builds the game |

## Music, sound and voices

The soundtrack, the new sound effects and the voices are made with ElevenLabs from the prompts in
[`design/src/audio.py`](design/src/audio.py). Until they are recorded the game uses placeholder voices made with the
Mac's built-in speech, and the first game's sounds and music.

```sh
python3 blender/voice.py --placeholder                       # placeholder voices, free
ELEVENLABS_API_KEY=... python3 blender/voice.py --elevenlabs  # shows the cost first; add --yes to record
```

## Release a version

As in the first game: push a tag such as `v2.0` and GitHub builds Windows, Linux, the web and an unsigned Mac app into
a draft release, with the Unity licence secrets `UNITY_LICENSE`, `UNITY_EMAIL` and `UNITY_PASSWORD`. `macos/release.sh`
signs and notarizes the Mac version, **Beets > 3. Build > iPhone and iPad** writes the Xcode project, and
`.github/workflows/xbox.yml` builds the Xbox app on Windows.

**Beets > 3. Build > Android (APK)** builds `QuadrillionBeets2-Android.apk` for installing directly, for 64-bit
Android 7.1 and later. Set `BEETS_ANDROID_KEYSTORE` to the release keystore (PKCS12, alias `release`) and
`BEETS_ANDROID_KEY_PASSWORD` to its password. Sign every release with the same key, or the new APK won't install over the
old one. Attach the APK to each release, because the website links to the latest release's copy.

## Licence

The code is under the [MIT licence](LICENSE). Models, textures and pictures are under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Music, sound effects and voices made with
[ElevenLabs](https://elevenlabs.io/terms-of-use) are for this game and versions of it, not for reuse as separate
files. Fredoka, Nunito and Lilita One are under the [Open Font License](https://openfontlicense.org).
