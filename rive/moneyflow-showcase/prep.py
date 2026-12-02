#!/usr/bin/env python3
"""Images for the MoneyFlow showcase tiles, as WebP in img/ with a manifest of sizes.

Every export is a 3x render of a real v10 screen from the MoneyFlow Figma file
(assets/projects/moneyflow/figma), cut to an iPhone viewport (390x844) with the
status bar and tab bar pinned where the phone draws them. States that the file
doesn't export on their own (gauge unlit, chart line hidden, bars empty, the
"Too risky" chip picked) were made from the same layers with parts hidden.

Phones are saved at 2x (780 wide); cards pulled out of a screen stay at 3x so
they hold up at reading size.

    python3 prep.py
"""
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "assets", "projects", "moneyflow", "figma")
OUT = os.path.join(HERE, "img")
os.makedirs(OUT, exist_ok=True)

# Boxes in Figma points (1x), relative to the source frame. gen.py reads these.
BOX = {
    "home s2s": (20, 442, 206.8, 705.8),
    "home perday": (216.8, 442, 370, 577.3),
    "home brief": (216.8, 587.3, 370, 705.8),
    "home bills": (20, 766.8, 370, 1058.8),
    "s2s knob": (110.4, 225.5, 132.4, 247.5),
    "s2s num": (120.5, 290.3, 269.5, 332.3),
    "cush track": (18, 678.3, 372, 682.3),
    "cush fill": (18, 678.3, 139.3, 682.3),
    "cush knob": (129.3, 670.3, 149.3, 690.3),
    "cush amount": (166.5, 617.3, 223.5, 652.3),
    "cush would": (59, 720.3, 248, 739.3),
    "cush save": (18, 765, 372, 811),
    "fc card": (20, 165, 370, 542.7),
    "fc chart": (35, 251, 355, 453),
    "fc review": (280, 708.6, 353, 744.6),
    "fc7 move": (18, 704.7, 372, 750.7),
    "fc7 sheet": (0, 295.4, 390, 844),
    "fc8 toast": (16, 675.8, 374, 741.8),
    "coach cat": (37, 454, 353, 758),
    "coach notnow": (209, 1060, 290, 1096),
    "rej sheet": (0, 563.2, 390, 844),
    "rej risky": (162.3, 716.2, 243.3, 750.2),
    "rej btn": (18, 764.2, 372, 810.2),
    "pay jason": (37, 209, 353, 273),
    "pay review": (20, 502.2, 370, 548.2),
    "pay3 sheet": (0, 321.75, 390, 844),
    "pay3 send": (18, 735.8, 372, 781.8),
    "pay4 check": (167, 574.7, 223, 630.7),
    "goal knob2": (82.5, 405, 102.5, 425),
    "goal knob3": (125.8, 405, 145.8, 425),
    "goal track": (37, 413, 353, 417),
    "health bars": [(39, 203, 351, 221), (37, 372, 353, 390), (37, 487, 353, 505), (37, 602, 353, 620), (37, 717, 353, 735), (37, 832, 353, 850)],
    # the category bars of the coach answer: (oct, nov) per row
    "coach bars": [(51, 527, 118.1, 532), (51, 535, 337.3, 540), (51, 578, 180.9, 583), (51, 586, 268.4, 591), (51, 629, 279.1, 634),
                   (51, 637, 292.3, 642), (51, 680, 139.4, 685), (51, 688, 142.9, 693), (51, 731, 90.5, 736), (51, 739, 86.1, 744)],
}
COACH_SCROLL = 1389 - 844  # the reject tile shows the coach answer scrolled to its end

PHONES = ["home-vp", "fc6-noline", "s2s", "s2s-unlit", "s2s-noknob", "s2s-orig", "cush", "cush-clean", "fc6", "fc7", "fc8", "fc8-notoast",
          "rej", "rej-risky", "pay1", "pay2", "pay3", "pay4", "pay4-nocheck", "goal2", "goal3", "health", "health-empty"]


def src(name):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGBA")


def k3(box):
    return tuple(round(v * 3) for v in box)


man = {}


def save(name, im, q=90):
    p = os.path.join(OUT, name + ".webp")
    im.save(p, "WEBP", quality=q, method=6)
    man[name] = {"w": im.width, "h": im.height, "bytes": os.path.getsize(p)}


def half(im):
    return im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.LANCZOS)


for n in PHONES:
    if n != "pay4-nocheck":
        save(n, half(src(n)))

# The confirmation without its check (hiding it in Figma closes the gap): the check's square is
# covered with the sheet surface beside it.
p4 = src("pay4")
cb_ = k3((165, 572.7, 225, 632.7))
p4.paste(p4.crop((cb_[0] - 240, cb_[1], cb_[2] - 240, cb_[3])), cb_[:2])
save("pay4-nocheck", half(p4))

# The home screen as one long page for scrolling, with its status bar and tab bar as separate
# layers the phone pins in place. The tab bar's transparency comes from two renders of it, on
# black and on white (see home-nav.png).
save("home-long", half(src("home-long")))
save("home-status", half(src("home-vp").crop((0, 0, 1170, 150))))
save("home-nav", half(src("home-nav")))

# The coach answer scrolled to its end, with the status bar from the top of the screen.
coach = src("coach-long")
cb = coach.crop((0, COACH_SCROLL * 3, 1170, (COACH_SCROLL + 844) * 3))
cb.paste(coach.crop((0, 0, 1170, 150)), (0, 0))
save("coach-bottom", half(cb))

# What a sheet does to the screen behind it, as the design draws it: blurred and dimmed.
# Measured against the Move transfer sheet's own backdrop (about 0.42 of the screen's light).
from PIL import ImageFilter  # noqa: E402


def backdrop(im):
    rgb = im.convert("RGB").filter(ImageFilter.GaussianBlur(24)).point(lambda v: v * 0.42)
    return rgb.convert("RGBA")


save("fc6-blur", half(backdrop(src("fc6"))))
save("pay2-blur", half(backdrop(src("pay2"))))
save("coach-bottom-blur", half(backdrop(cb)))

# The goal screen with its slider knob lifted off (the tile moves the knob itself): the knob's
# square is filled from the $245 state, which has plain card and fill there.
g2, g3 = src("goal2"), src("goal3")
kb = k3((81.5, 404, 103.5, 426))
g2.paste(g3.crop(kb), kb[:2])
save("goal2b", half(g2))

# Cards pulled out of the screens, at 3x.
long = src("home-long")
for k in ("s2s", "perday", "brief", "bills"):
    save("k-" + k, long.crop(k3(BOX["home " + k])))
for n in ("fc6", "fc6-noline", "fc8", "fc8-noline"):
    save("k-" + n, src(n).crop(k3(BOX["fc card"])))
cat = coach.crop(k3(BOX["coach cat"]))
# the 3x render sits a little higher than the Figma box: trim the page showing under the card
_c = np.asarray(cat)[:, cat.width // 2, :3].mean(axis=1)
cat = cat.crop((0, 0, cat.width, int(np.nonzero(_c > 21)[0].max()) + 1))
save("k-cat", cat)
# Without bars. (Hiding them in Figma lets the auto-layout rows close up, so they're painted
# out here instead: each row's pair of bars is covered with the card's own surface from just
# below it, line by line, so the rows keep their places.)
c0 = np.asarray(cat).astype(float).copy()
# Find the bars in the pixels (the 3x render sits a few points off the Figma boxes further down
# the card): every bar starts at the same left edge, so scan that column for bright runs.
col = c0[:, 50, :3].mean(axis=1)
bg = np.median(col)
runs, y = [], 200
while y < cat.height - 20:
    if abs(col[y] - bg) > 18:
        y0 = y
        while y < cat.height and abs(col[y] - bg) > 18:
            y += 1
        if 6 <= y - y0 <= 30:
            row = c0[(y0 + y) // 2, :, :3].mean(axis=1)
            x1 = 50
            while x1 < cat.width - 1 and abs(row[x1] - bg) > 18:
                x1 += 1
            runs.append((40, y0, x1 + 3, y))
    y += 1
assert len(runs) == 10, runs
BOX["coach bars px"] = runs  # (x0, y0, x1, y1) in the 3x card
for oct_, nov in zip(runs[0::2], runs[1::2]):
    x0, y0, x1, y1 = 30, oct_[1] - 6, cat.width - 30, nov[3] + 6
    top, bot = c0[y0 - 1, x0:x1], c0[y1 + 1, x0:x1]
    for y in range(y0, y1 + 1):
        u = (y - y0 + 1) / (y1 - y0 + 2)
        c0[y, x0:x1] = top * (1 - u) + bot * u
save("k-cat-0", Image.fromarray(c0.clip(0, 255).astype(np.uint8), "RGBA"))

json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
json.dump({"box": BOX, "coach_scroll": COACH_SCROLL}, open(os.path.join(HERE, "boxes.json"), "w"), indent=1)
print(len(man), "images,", sum(v["bytes"] for v in man.values()) // 1024, "K")
