#!/bin/bash
# Makes the website's small assets from the game's own files (no game build needed). Re-run after the portraits,
# icons, map, logo, voices or trailer change:   site/tools/assets.sh
# Needs ffmpeg, cwebp and uv (for fonttools). Everything lands in site/.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd); site=$repo/site; res=$repo/game/Assets/Resources
ic=$res/Icons
mkdir -p "$site"/img/{cast,tools,icons} "$site"/media/voice "$site"/press

# Fonts: Fredoka (the game's UI face) as a Latin subset; Nunito is already in site/fonts. The "Radio Beetsburg" faces
# (Chakra Petch Bold, Space Mono Bold, DSEG7 Classic Bold; lane MK) are subset from build/trailer2/fonts below.
uv run -q --with fonttools --with brotli pyftsubset "$repo/game/Assets/Fonts/Fredoka-SemiBold.ttf" \
  --unicodes="U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+2074,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215" \
  --layout-features='*' --flavor=woff2 --output-file="$site/fonts/Fredoka.woff2"
cp "$repo/game/Assets/Fonts/OFL-Fredoka.txt" "$site/fonts/OFL-Fredoka.txt"
tf=$repo/build/trailer2/fonts; lat="U+0020-007E,U+00A0,U+00B7,U+00D7,U+2013,U+2014,U+2018,U+2019,U+201C,U+201D,U+2026,U+2022"
for f in ChakraPetch-Bold SpaceMono-Bold; do
  uv run -q --with fonttools --with brotli pyftsubset "$tf/$f.ttf" --unicodes="$lat" --layout-features='kern,liga' --flavor=woff2 --output-file="$site/fonts/$f.woff2"
done
uv run -q --with fonttools --with brotli pyftsubset "$tf/DSEG7Classic-Bold.ttf" --unicodes="U+0020,U+002C-003A" --flavor=woff2 --output-file="$site/fonts/DSEG7Classic-Bold.woff2"
cp "$tf"/OFL_ChakraPetch.txt "$tf"/OFL_SpaceMono.txt "$tf"/OFL_DSEG.txt "$site/fonts/"

# Portraits rendered in the game (512 px, transparent) -> 320 px for the cast cards.
for p in bolt trix mayor tilly prof mother captain sven dusty dj; do
  cwebp -quiet -q 82 -alpha_q 90 -resize 320 320 "$ic/p_$p.png" -o "$site/img/cast/$p.webp"
done
# Tools and robots (192 px renders) -> 160 px.
for t in Hand Pitchfork Rake Vacuum Launcher Boomerang Radio Beacon ZapHoe GustFan Scythe Lasso Magnet WaterCannon MoleBot \
         BoomBox TornadoJar Pogo Tractor ThunderRod RobotPlucker RobotCollector RobotHauler RobotDrone; do
  cwebp -quiet -q 82 -alpha_q 90 -resize 160 160 "$ic/t_$t.png" -o "$site/img/tools/$t.webp"
done
# Collectables and pickups.
for c in c_bobble c_postcard c_tape c_seed c_treasure c_goat c_goldenbeet c_voltcell c_juicebox c_juice_giant c_juice_doublebag \
         c_juice_zaphands c_juice_overclock c_juice_coinrain c_picnic c_batterypack c_bobble_Mayor c_bobble_BeetInBoots; do
  cwebp -quiet -q 82 -alpha_q 90 -resize 128 128 "$ic/$c.png" -o "$site/img/icons/${c#c_}.webp"
done

# The island map from the game (1 px = 1 m), cropped to the land.
uv run -q --with pillow python3 - "$res/World/map.png" "$site/img/map.webp" <<'PY'
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert('RGB').crop((30, 40, 820, 700))   # x -350..440, z 330..-330 (see index.html pins)
im.save(sys.argv[2], 'WEBP', quality=80, method=6)
PY

# The logo: two sizes for the page and the full-size PNG for the press kit.
cp "$repo/art/logo.png" "$site/press/logo.png"
for w in 640 1100; do cwebp -quiet -q 86 -alpha_q 90 -resize $w 0 "$repo/art/logo.png" -o "$site/img/logo-$w.webp"; done

# Voice samples: one of each character's own lines, small mono MP3s (the game's recordings, re-encoded, never new audio).
for v in bark_bolt_4 cut_town_reveal_1 bark_trix_0 bark_mayor_3 bark_tilly_1 bark_prof_0 bark_mother_3 bark_captain_1 \
         bark_sven_0 bark_dusty_3 bark_dj_1; do
  ffmpeg -v error -y -i "$res/Voice/$v.mp3" -ac 1 -ar 22050 -b:a 40k -map_metadata -1 "$site/media/voice/$v.mp3"
done

# The trailer's poster, the social card and the stills are lane MK's "Radio Beetsburg" kit, made from key-art takes:
#   MK_KEYS=dir uv run --with numpy --with pillow python build/trailer2/src/mk.py "$MK_KEYS" trailerposter card site
# (the old trailer's "BEET STORM!" frame is no longer used).
echo "assets done"
