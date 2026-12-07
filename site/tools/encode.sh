#!/bin/bash
# Turns the filmed clips ($WEB_WORK/clips, 2560x1440 near-lossless) into the website's media. Run by capture.sh, or:
#   WEB_WORK=/scratch/folder site/tools/encode.sh [hero] [clips] [stills]
# Hero: H.264 1080p + 720p and AV1 1080p, seamless (the last 1.5 s cross-fade into the start), poster from frame one.
# Clips: H.264 540p loops with posters. Stills: 1280 px and 480 px WebP, and 1920 px JPEG for the press kit.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd); site=$repo/site
W=${WEB_WORK:-$repo/build/site}; C=$W/clips; T=$W/tmp; M=$site/media
mkdir -p "$T" "$M/shots" "$site/press/shots"
ff() { SVT_LOG=1 ffmpeg -v error -y "$@"; }
len() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
h264() { ff -i "$1" -an -vf "scale=$3:-2:flags=lanczos,format=yuv420p" -c:v libx264 -preset slow -crf "$4" -profile:v high \
           -g 60 -movflags +faststart "$2"; }

# ---- hero: a seamless loop --------------------------------------------------------------------------------------------
hero() {
src=$C/hero.mp4; X=2; S=0.2; D=$(len "$src")
read -r A B <<< "$(python3 -c "print($S+$X, $D-$X)")"
ff -i "$src" -filter_complex \
  "[0:v]split=3[a][b][c];[a]trim=$A:$B,setpts=PTS-STARTPTS[body];[b]trim=$B:$D,setpts=PTS-STARTPTS[tail];\
[c]trim=$S:$A,setpts=PTS-STARTPTS[head];[tail][head]xfade=transition=fade:duration=$X:offset=0[seam];[body][seam]concat=n=2:v=1[v]" \
  -map "[v]" -c:v libx264 -crf 10 -preset veryfast -pix_fmt yuv420p "$T/hero_loop.mp4"
h264 "$T/hero_loop.mp4" "$M/hero-1080.mp4" 1920 29
h264 "$T/hero_loop.mp4" "$M/hero-720.mp4" 1280 31
ff -i "$T/hero_loop.mp4" -an -vf "scale=1920:-2:flags=lanczos,format=yuv420p" -c:v libsvtav1 -preset 5 -crf 44 -g 60 \
   -movflags +faststart "$M/hero-1080.av1.mp4"
ff -i "$T/hero_loop.mp4" -frames:v 1 -vf scale=1920:-2 "$T/hero.png"
cwebp -quiet -q 74 "$T/hero.png" -o "$M/hero.webp"
}

# ---- clips: short loops (montages are joined first) -------------------------------------------------------------------
join() { # out, clips...: each clip without its first $SKIP s (0.2), $DUR s long (all of it), joined
  local out=$1; shift; local list=$T/$out.txt; : > "$list"
  for c in "$@"; do ff -ss "${SKIP:-0.2}" ${DUR:+-t $DUR} -i "$C/$c.mp4" -an -c:v libx264 -crf 10 -preset veryfast -pix_fmt yuv420p "$T/$c.mp4"; echo "file '$T/$c.mp4'" >> "$list"; done
  ff -f concat -safe 0 -i "$list" -c copy "$T/$out.mp4"
}
clips() {
SKIP=0.6 DUR=2.2 join tools c_zaphoe c_scythe c_lasso c_boombox c_thunder   # (the Tornado Jar take shows no tornado yet)
join robots c_robots c_drones
for c in mandrakes rail daynight bridge; do join $c c_$c; done
for c in tools robots mandrakes rail daynight bridge; do
  q=28 w=960; [[ $c == tools || $c == robots ]] && q=33 w=854   # close-up grass is expensive: these two run softer
  h264 "$T/$c.mp4" "$M/$c.mp4" $w $q
  at=$(python3 -c "print(min(1.0, $(len "$T/$c.mp4") / 3))"); [[ $c == bridge ]] && at=$(python3 -c "print($(len "$T/$c.mp4") * .85)")
  ff -ss "$at" -i "$T/$c.mp4" -frames:v 1 -vf scale=960:-2 "$T/$c.png"
  cwebp -quiet -q 70 "$T/$c.png" -o "$M/$c.webp"
done
}

# ---- stills: one frame of each take ----------------------------------------------------------------------------------
still() { # name, seconds into the take
  ff -ss "$2" -i "$C/$1.mp4" -frames:v 1 "$T/$1.png"
  cwebp -quiet -q 76 -resize 1280 0 "$T/$1.png" -o "$M/shots/$1.webp"
  cwebp -quiet -q 68 -resize 480 0 "$T/$1.png" -o "$M/shots/$1-s.webp"
  ff -i "$T/$1.png" -vf scale=1920:-2 -q:v 3 "$site/press/shots/$1.jpg"
}
stills() {
for a in town allotments prairie orchard bog ridge beach peaks canyon underroot volt cove summit; do still "a_$a" 0.5; done
still z_beetaloo 2
still z_stones 6.6
still z_storm 6.5
}

parts=("$@"); [[ ${#parts[@]} -gt 0 ]] || parts=(hero clips stills)   # encode.sh [hero] [clips] [stills]
for p in "${parts[@]}"; do $p; done
du -sh "$M"/*.mp4 "$M/hero.webp" "$M/shots" "$site/press/shots" | sort -k2
