#!/bin/bash
# guide/all.sh APP [timeout seconds]: the whole strategy guide in one go.
# Writes the shot list, takes every screenshot with the Mac test app APP (made by macos/test-app.sh), paints the maps,
# builds site/strategy-guide.pdf, checks every page and makes the website's preview pictures (site/img/guide*.webp).
# Set BEETS_LOCK to a folder path to wait for any other game run that uses the same lock.
set -e
cd "$(dirname "$0")/.."
APP=${1:?usage: guide/all.sh APP [timeout]}
PY="uv run -q --with numpy --with pillow --with scipy --with fonttools --with brotli --with pikepdf --with segno python"
$PY guide/shotlist.py
mkdir -p build/guide/shots
macos/run-shots.sh "$APP" guide/shots.txt build/guide/shots "${2:-1800}"
$PY guide/maps.py
guide/make.sh
guide/check.sh
$PY guide/previews.py
