#!/usr/bin/env python3
"""Render the tiles' first frames as posters (the site shows them while a scene loads), and,
when wanted, each loop as an MP4 (social clips, or a fallback). Uses the Rive CLI's own local
renderer (`--commands` + `screenshot`), which needs no login and adds no splash screen.

    python3 render.py --posters     # -> public/showcase/<project>/<key>-poster.webp (seconds)
    python3 render.py [keys]        # -> rive/<project>-showcase/video/<key>.mp4 too (minutes)

Frames are authored at 60 fps and play SPEED times faster, so a loop of n authored frames
lasts n / (60 * SPEED) seconds; the video samples it at 60 fps.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

from rml import SPEED

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.basename(HERE).removesuffix("-showcase")
POSTERS = os.path.join(HERE, "..", "..", "public", "showcase", PROJECT)
OUT = os.path.join(HERE, "video")
RIVE = os.path.expanduser("~/.rive/bin/rive")
FPS = 60
# Output width per artboard width: full tiles and the cover at 1920, half tiles at 1200.
WIDTH = {1200: 1920, 600: 1200}


def render(key, posters_only=False):
    d = os.path.join(HERE, "tiles", key)
    meta = json.load(open(os.path.join(d, "meta.json")))
    w = WIDTH[meta["w"]]
    h = round(w * meta["h"] / meta["w"])
    frames = round(meta["loop"] / SPEED)  # authored frames at 60*SPEED fps -> frames at 60 fps
    if posters_only:
        frames = 1
    tmp = tempfile.mkdtemp(prefix=f"mf-{key}-")
    lines = [f"viewport {w}x{h}", "fit contain"]
    for i in range(frames):
        lines.append(f"screenshot {tmp}/f{i:05d}.png")
        lines.append("advance 1")
    lines.append("quit")
    cmd = os.path.join(tmp, "commands.txt")
    open(cmd, "w").write("\n".join(lines) + "\n")
    r = subprocess.run([RIVE, d, f"--commands={cmd}", f"--artboard={meta['artboard']}"], capture_output=True, text=True)
    errs = [ln for ln in r.stdout.splitlines() if ln.startswith("err")]
    if errs:
        sys.exit(f"{key}: {errs[:3]}")
    os.makedirs(POSTERS, exist_ok=True)
    Image.open(f"{tmp}/f00000.png").convert("RGB").save(os.path.join(POSTERS, f"{key}-poster.webp"), "WEBP", quality=88, method=6)
    if posters_only:
        shutil.rmtree(tmp)
        print(f"{key}: poster")
        return
    os.makedirs(OUT, exist_ok=True)
    mp4 = os.path.join(OUT, f"{key}.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%05d.png",
         "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-tune", "animation", "-pix_fmt", "yuv420p",
         "-g", str(FPS * 2), "-movflags", "+faststart", "-an", mp4],
        check=True,
    )
    shutil.rmtree(tmp)
    kb = os.path.getsize(mp4) // 1024
    print(f"{key}: {w}x{h}, {frames} frames ({frames / FPS:.1f}s), {kb} KB")


if __name__ == "__main__":
    only = "--posters" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    keys = args or sorted(k for k in os.listdir(os.path.join(HERE, "tiles")) if os.path.exists(os.path.join(HERE, "tiles", k, "meta.json")))
    # Render from artboards with the tile colour painted in, then put the normal build back
    # (rml2scene.py converts the normal, transparent one).
    gen = [sys.executable, os.path.join(HERE, "gen.py"), *keys]
    subprocess.run(gen, env={**os.environ, "VIDEO": "1"}, check=True, capture_output=True)
    try:
        for k in keys:
            render(k, only)
    finally:
        subprocess.run(gen, env={k: v for k, v in os.environ.items() if k != "VIDEO"}, check=True, capture_output=True)
