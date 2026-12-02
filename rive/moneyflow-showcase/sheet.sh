#!/bin/sh
# usage: sheet.sh <tile-dir> <artboard> <frame> [frame ...]  -> prints sheet path (frames on the tile colour)
# Frames are 60 fps authoring frames; the CLI advances in seconds of playback (fps = 60 * SPEED).
set -e
dir=$1; art=$2; shift 2
out=$(mktemp -d)
for f in "$@"; do
  s=$(python3 -c "print($f/96)")
  ~/.rive/bin/rive "$dir" --screenshot="$out/f$f.png" --advance="${s}s" --artboard="$art" >/dev/null 2>&1 || echo "failed $f"
done
python3 - "$out" "$@" <<'PY'
import sys
from PIL import Image, ImageDraw
d, frames = sys.argv[1], sys.argv[2:]
ims = []
for f in frames:
    im = Image.open(f"{d}/f{f}.png").convert("RGBA")
    bg = Image.new("RGBA", im.size, (230, 227, 220, 255)); bg.alpha_composite(im); ims.append(bg.convert("RGB"))
w = 560; h = int(w * ims[0].height / ims[0].width); cols = 3
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols + 8 * (cols - 1), (h + 18) * rows + 8 * (rows - 1)), "white")
dr = ImageDraw.Draw(sheet)
for i, (im, f) in enumerate(zip(ims, frames)):
    x, y = (i % cols) * (w + 8), (i // cols) * (h + 26)
    sheet.paste(im.resize((w, h)), (x, y + 18)); dr.text((x + 4, y + 3), f"f{f}", fill="black")
sheet.save(f"{d}/sheet.png"); print(f"{d}/sheet.png")
PY
