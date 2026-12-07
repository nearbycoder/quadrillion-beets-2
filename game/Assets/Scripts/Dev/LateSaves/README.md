# Late-game test states (lane AB, round 6)

Saves for `FarmBot -continue <save>` and the AutoTest `load <save>` command. In the views files, replace `SAVES`
with this folder's absolute path.

- `story_bridge.json`: the story route (`-play 200`) at 2:03 game time, 8 robots.
- `full_volt.json`: a `-full` run at 3:41 ("Clear every field on Volt Island"), 24 robots fixed, 159 flags.
  `-continue full_volt.json -play 250 -trace` plays the last ~18 game minutes to the ending: the late-game trace.
- `full_end.json`: the end of a `-full` run (4:06:52): 28 robots, every tool, all lands open, every field cleared
  (so the robots stand idle).
- `busy_late.json`: the stress state. It is `full_end` with all 31 robots, every field planted again and the bag at
  990/1000, so every robot works at once.
- `views_busy_late.txt` and `views_full_end.txt`: harness views of the robots' busiest fields (Allotments, Volt Island,
  Peaks, Canyon, the northern field and town), with `stats` (CPU and garbage) and a shot of each.
  Run them with `-batchmode -shots views_x.txt -cpuprobe 120`.
