# Strategy guide

This folder makes [`site/strategy-guide.pdf`](../site/strategy-guide.pdf), the complete guide to Quadrillion Beets 2: Electric Beetaloo, and the website's preview pictures `site/img/guide.webp`, `guide2.webp` and `guide3.webp`. Prices, counts, directions and map pins come straight from the game's own files (`world.bytes`, `placements.json`, `meta.json`, `design/dialogue.json`, the upgrade and award tables), so they stay right when the game changes.

You need [uv](https://docs.astral.sh/uv/), Google Chrome, `pdftoppm` (poppler) and the Mac test app that `macos/test-app.sh WORK` builds into `WORK/app/Quadrillion Beets 2.app`.

## One command

```sh
macos/test-app.sh WORK                      # once, or whenever the game changes
guide/all.sh "WORK/app/Quadrillion Beets 2.app"
```

`all.sh` runs these steps in order. Set `BEETS_LOCK` to a folder path to wait for other game runs that share the lock.

1. `guide/shotlist.py` writes `shots.txt`, the AutoTest shot list (237 pictures): a map of every land from straight above, a photo of every collectible, chapter openers, set pieces from the late-game test saves in `game/Assets/Scripts/Dev/LateSaves`, and the covers.
2. `macos/run-shots.sh` plays that list in the test app, which writes the pictures to `build/guide/shots` and quits. It takes about 15 minutes.
3. `guide/maps.py` paints the maps into `build/guide/img`.
4. `guide/make.sh` builds the pages (`build.py` runs `pages.py`) and prints them to the PDF with Chrome. `finish.py` packs the pictures, adds the outline and the title, and writes `site/strategy-guide.pdf`. Only this step is needed after changing words or layout.
5. `guide/check.sh` lists anything that runs off a page or is cut off, and how much room each page has left at the bottom.
6. `guide/previews.py` makes the preview pictures from pages 1, 6 and 14 of the PDF.

To look at pages by eye: `uv run --with pillow python guide/sheet.py 5 8` puts pages 5 to 8 side by side in `build/guide/sheet.jpg`.

## Files

| File | What |
| --- | --- |
| `pages.py` | The words and layout of every page |
| `build.py` | Game data, page parts, and the directions to every collectible |
| `kit.py` | Lettering, pictures, maps with pins, the QR code and the barcode |
| `style.css` | The look |
| `shotlist.py` | Where to stand for each screenshot (writes `shots.txt`) |
| `maps.py` | Paints the land maps from the screenshots |
| `art.py` | Renders the cut-out pictures in `art/` from the game's Blender files (`blender -b -P guide/art.py`). It opens them read-only and never saves them. |
| `art/` | Cut-out pictures: Bolt, the folk, robots, Mandrakes, special beets and all 20 tools |
| `previews.py` | The website's preview pictures |
