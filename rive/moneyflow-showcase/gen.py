#!/usr/bin/env python3
"""Showcase tiles for the MoneyFlow case study on the Pixelnest site.

Flat tiles (no shadows), the real v10 screens shown frameless with rounded corners, and the UI
doing what it does: the Safe to Spend gauge sweeping up, a slider dragged, a sheet rising, a
button giving under a press, a chart line drawing and sweeping to its new shape, bars filling.
Every image is a 3x export of the MoneyFlow Figma file (see prep.py); live figures are drawn in
Outfit, the app's own font.

    python3 prep.py
    python3 gen.py [keys]    # tiles/<key>/scene.rml -> build -> public/rive/moneyflow-showcase/<key>.riv
    ./sheet.sh tiles/<key> <Artboard> <frames...>

The engine (Tile, camera, pieces, overlays) is the case-study-revamp kit's, from TaxRise. Each
artboard has two state machines: "Tile" plays the loop, "Still" holds a finished pose for
reduced motion. Frames are authored at 60 fps and play 1.6x faster (rml.SPEED).
"""
import json
import os
import shutil
import subprocess
import sys

from rml import FONT, HOLD, INOUT, LINEAR, OUT, Anim, Board, check, circle, grad_rect, group, nid, num, rect, text

sys.path.insert(0, os.environ.get("RIVE_KIT", os.path.expanduser("~/.claude/skills/case-study-revamp/kit/rive-kit")))
from svgicons import rml_paths  # noqa: E402
from prototype import HAND_FILL, HAND_LINE  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(HERE, "..", "..", "public", "rive", os.path.basename(HERE))  # public/rive/<this folder>
MAN = json.load(open(os.path.join(HERE, "img", "manifest.json")))
_BOXES = json.load(open(os.path.join(HERE, "boxes.json")))
BX = _BOXES["box"]  # named boxes, Figma points (see prep.py)
COACH_SCROLL = _BOXES["coach_scroll"]
B = BX

INK = "FF16213A"
WHITE = "FFFFFFFF"
ACCENT = "FF6E3CFF"
GREY = "FF8A93A3"
TRANSPARENT = "00FFFFFF"

FULL = (2400, 1500, 1200)  # frame w, h, artboard w: 16:10 (whole screens sit at BIG = 70% of the width)
SQUARE = (1100, 1100, 600)  # half tiles: square, the card centred with room around it
HALF = (1100, 900, 600)  # half tiles for whole screens: the screen about 70% wide
SOFT = (0.22, 1, 0.36, 1)
SWAY = (0.45, 0, 0.55, 1)



class Tile:
    """An artboard laid out in frame pixels. Everything sits under a camera, so a tile can show
    the whole screen, lean in on one part and ease back out. Intro/Idle tiles play once then
    float; loop tiles loop. A "Still" pose holds the finished picture for reduced motion."""

    def __init__(self, name, kind, at=0, loop=None):
        fw, fh, aw = kind
        self.FW, self.FH = fw, fh
        self.s = aw / fw
        self.W, self.H = aw, round(fh * self.s)
        self.b = Board(name, self.W, self.H, TRANSPARENT, at)
        self.assets = {}
        self.items = []
        self.loop = self.b.anim("Loop", loop, loop=True) if loop else None
        self.intro = None if loop else self.b.anim("Intro", 150)
        self.idle = None if loop else self.b.anim("Idle", 720, loop=True)
        self.still = Anim("Still", 1)
        self.final = {}
        self.cam = nid()
        self.cam_keys = []

    def k(self, v):
        return v * self.s

    def asset(self, n):
        if n not in self.assets:
            self.assets[n] = nid()
        return self.assets[n]

    def image(self, name, x, y, w, r=None, opacity=1):
        iw, ih = MAN[name]["w"], MAN[name]["h"]
        f = w / iw
        h = ih * f
        outer, inner, clip, cpath = nid(), nid(), nid(), nid()
        rr = self.k(r if r is not None else 0)
        sc = self.k(f)
        body = (
            f'<Node name="{name} float" x="0" y="0" id="{inner}">'
            "{over}"
            f'<Shape name="{name} clip" x="0" y="0" id="{clip}"><Rectangle width="{num(self.k(w))}" height="{num(self.k(h))}" originX="0" originY="0" cornerRadiusTL="{num(rr)}" name="R" id="{cpath}"/></Shape>'
            f'<Node name="{name} art" id="{nid()}"><ClippingShape sourceId="{clip}" name="Clip"/>'
            f'<Image assetId="{self.asset(name)}" originX="0" originY="0" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="{name}" id="{nid()}"/>'
            "</Node></Node>"
        )
        node = {"outer": outer, "inner": inner, "cpath": cpath, "f": f, "w": w, "h": h, "x": x, "y": y, "over": [], "body": body, "name": name, "op": opacity}
        self.items.append(node)
        return node

    def over(self, node, name, box, mode="h", opacity=1, fit=False, r=0):
        """Another image over `node`, clipped to `box` (node-image pixels): a reveal ("h" from
        the left, "v" from the bottom) by growing the clip, or a swap ("fade")."""
        f = node["f"]
        x0, y0, x1, y1 = box
        lay, clip, path = nid(), nid(), nid()
        sc = self.k(node["w"] / MAN[name]["w"] if fit else f)
        bw, bh = self.k((x1 - x0) * f), self.k((y1 - y0) * f)
        sx, sy, oy = (self.k(x0 * f), self.k(y1 * f), 1) if mode == "v" else (self.k(x0 * f), self.k(y0 * f), 0)
        node["over"].append(
            f'<Node name="{name} layer" x="0" y="0" opacity="{num(opacity)}" id="{lay}">'
            f'<Shape name="{name} clip" x="{num(sx)}" y="{num(sy)}" id="{clip}"><Rectangle width="{num(bw)}" height="{num(bh)}" originX="0" originY="{oy}" cornerRadiusTL="{num(self.k(r * f))}" name="R" id="{path}"/></Shape>'
            f'<Node name="{name} art" id="{nid()}"><ClippingShape sourceId="{clip}" name="Clip"/>'
            f'<Image assetId="{self.asset(name)}" originX="0" originY="0" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="{name}" id="{nid()}"/></Node>'
            "</Node>"
        )
        return lay, path, bw, bh

    def piece(self, node, box, r=16, name=None, src=None):
        """A copy of part of `node`'s image (box in its image pixels), drawn above everything at
        the same place, so it can lift out while the rest dims. Returns its scale node id."""
        f = node["f"]
        x0, y0, x1, y1 = box
        cx, cy = node["x"] + (x0 + x1) / 2 * f, node["y"] + (y0 + y1) / 2 * f
        w, h = (x1 - x0) * f, (y1 - y0) * f
        pid, clip = nid(), nid()
        sc = self.k(f)
        self.pieces.append(
            f'<Node name="{name or "piece"}" x="{num(self.k(cx))}" y="{num(self.k(cy))}" opacity="0" id="{pid}">'
            f'<Shape name="piece clip" x="{num(-self.k(w / 2))}" y="{num(-self.k(h / 2))}" id="{clip}"><Rectangle width="{num(self.k(w))}" height="{num(self.k(h))}" originX="0" originY="0" cornerRadiusTL="{num(self.k(r))}" name="R"/></Shape>'
            f'<Node name="piece art" id="{nid()}"><ClippingShape sourceId="{clip}" name="Clip"/>'
            f'<Image assetId="{self.asset(src or node["name"])}" originX="0" originY="0" x="{num(-self.k(cx - node["x"]))}" y="{num(-self.k(cy - node["y"]))}" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="piece image"/></Node>'
            "</Node>"
        )
        return pid

    pieces = None
    tops = None  # raw RML drawn above everything, first on top, in artboard pixels

    def sprite(self, name, w, r=0, border=None):
        """An image centred on its node (for things that move freely: a dragged file).
        Returns (xml, outer id, scale id); w and r in frame px."""
        iw, ih = MAN[name]["w"], MAN[name]["h"]
        f = w / iw
        W, H = self.k(w), self.k(ih * f)
        outer, inner, clip = nid(), nid(), nid()
        edge = ""
        if border:
            edge = (f'<Shape name="edge" x="{num(-W / 2)}" y="{num(-H / 2)}"><Rectangle width="{num(W)}" height="{num(H)}" originX="0" originY="0" cornerRadiusTL="{num(self.k(r))}" name="R"/>'
                    f'<Stroke thickness="1" name="S"><SolidColor colorValue="{border}" name="C"/></Stroke></Shape>')
        xml = (
            f'<Node name="{name}" x="0" y="0" opacity="0" id="{outer}"><Node name="{name} scale" id="{inner}">{edge}'
            f'<Shape name="clip" x="{num(-W / 2)}" y="{num(-H / 2)}" id="{clip}"><Rectangle width="{num(W)}" height="{num(H)}" originX="0" originY="0" cornerRadiusTL="{num(self.k(r))}" name="R"/></Shape>'
            f'<Node name="art"><ClippingShape sourceId="{clip}" name="Clip"/>'
            f'<Image assetId="{self.asset(name)}" originX="0" originY="0" x="{num(-W / 2)}" y="{num(-H / 2)}" scaleX="{self.k(f):.5f}" scaleY="{self.k(f):.5f}" name="{name}"/></Node>'
            "</Node></Node>"
        )
        return xml, outer, inner

    # -- camera -------------------------------------------------------------

    def view(self, rect=None, fill=0.84, zmax=2.4):
        """Camera (x, y, scale) that frames frame-rect `rect`, or the whole tile."""
        if rect is None:
            return 0, 0, 1
        x0, y0, x1, y1 = rect
        z = min(self.FW * fill / (x1 - x0), self.FH * fill / (y1 - y0), zmax)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        return self.k(self.FW / 2 - cx * z), self.k(self.FH / 2 - cy * z), z

    screen = None  # (x, y, w, h) of the whole screen, frame px, so a lean never pushes it out

    def soft(self, rect=None, z=1.08, pull=0.35, margin=48):
        """A slight lean towards `rect`: scaled by z, the centre pulled only part of the way
        towards the rect's centre, and clamped so the whole screen stays inside the tile."""
        if rect is None:
            return 0, 0, 1
        cx = self.FW / 2 + ((rect[0] + rect[2]) / 2 - self.FW / 2) * pull
        cy = self.FH / 2 + ((rect[1] + rect[3]) / 2 - self.FH / 2) * pull
        xf, yf = self.FW / 2 - cx * z, self.FH / 2 - cy * z
        if self.screen:
            sx, sy, sw, sh = self.screen
            for v, lo, hi in (("x", margin - sx * z, self.FW - margin - (sx + sw) * z), ("y", margin - sy * z, self.FH - margin - (sy + sh) * z)):
                cur = xf if v == "x" else yf
                cur = (lo + hi) / 2 if lo > hi else min(max(cur, lo), hi)
                if v == "x":
                    xf = cur
                else:
                    yf = cur
        return self.k(xf), self.k(yf), z

    def zoom(self, a, keys, soft=False):
        """keys: [(frame, rect or None, ease)]: the camera eases between framings. With soft,
        it only leans (see soft) instead of filling the tile with the rect."""
        for fr, rect, *e in keys:
            x, y, z = self.soft(rect) if soft else self.view(rect)
            ease = e[0] if e else INOUT
            for prop, v in (("x", x), ("y", y), ("scaleX", z), ("scaleY", z)):
                a.key(self.cam, prop, [(fr, v, ease)])

    def lift(self, a, base, pid, on, off, dim=0.32, grow=1.05):
        """Isolate a card: the screen dims, the card's copy rises a touch above it, then settles."""
        a.key(base["outer"], "opacity", [(0, 1, HOLD), (on, 1, SOFT), (on + 24, dim, HOLD), (off, dim, SOFT), (off + 24, 1, HOLD)])
        a.key(pid, "opacity", [(0, 0, HOLD), (on, 0, LINEAR), (on + 6, 1, HOLD), (off + 18, 1, LINEAR), (off + 24, 0, HOLD)])
        for prop in ("scaleX", "scaleY"):
            a.key(pid, prop, [(0, 1, HOLD), (on, 1, SOFT), (on + 30, grow, HOLD), (off, grow, SOFT), (off + 24, 1, HOLD)])

    # -- motion -------------------------------------------------------------

    def key(self, a, oid, prop, frames, final=None):
        a.key(oid, prop, frames)
        if final is not None:
            self.final[(oid, prop)] = final

    def settle(self, node, f0, dy=26, dur=40):
        y = self.k(node["y"])
        self.key(self.intro, node["outer"], "y", [(0, y + self.k(dy), HOLD), (f0, y + self.k(dy), SOFT), (f0 + dur, y, HOLD)], y)
        self.key(self.intro, node["outer"], "opacity", [(0, 0, HOLD), (f0, 0, LINEAR), (f0 + 18, 1, HOLD)], 1)

    def float(self, node, amp=5, phase=0):
        a, n = self.idle, 720
        a0 = self.k(amp)
        ks = [(0, 0, SWAY), (n // 4, -a0 if phase % 2 == 0 else a0, SWAY), (n // 2, 0, SWAY), (3 * n // 4, a0 if phase % 2 == 0 else -a0, SWAY), (n, 0, HOLD)]
        a.key(node["inner"], "y", ks)

    def grow(self, a, path, prop, size, f0, f1, final=True):
        self.key(a, path, prop, [(0, 0, HOLD), (f0, 0, SOFT), (f1, size, HOLD)], size if final else None)

    def fade(self, a, oid, on, off=None, d=12, final=None):
        ks = [(0, 0, HOLD), (on, 0, LINEAR), (on + d, 1, HOLD)]
        if off is not None:
            ks += [(off, 1, LINEAR), (off + d, 0, HOLD)]
        self.key(a, oid, "opacity", ks, final)

    # -- assembly -----------------------------------------------------------

    def build(self, still_frame=None):
        out = []
        for node in self.items:
            body = node["body"].replace("{over}", "".join(reversed(node["over"])))
            out.append(f'<Node name="{node["name"]}" x="{num(self.k(node["x"]))}" y="{num(self.k(node["y"]))}" opacity="{num(node["op"])}" id="{node["outer"]}">{body}</Node>')
        inside = "".join(self.tops or []) + "".join(reversed(self.pieces or [])) + "".join(reversed(out))
        self.b.add(f'<Node name="Camera" x="0" y="0" id="{self.cam}">{inside}</Node>')
        if self.loop:
            self.b.layer("Loop", {"loop": self.loop}, "loop", [])
            pose = self.pose(self.loop, still_frame or 0)
        else:
            self.b.layer("Intro", {"intro": self.intro}, "intro", [])
            self.b.layer("Idle", {"idle": self.idle}, "idle", [])
            pose = dict(self.final)
        for (oid, prop), v in pose.items():
            self.still.key(oid, prop, [(0, v, HOLD)])
        return self

    @staticmethod
    def pose(a, f):
        out = {}
        for (oid, prop, kind), track in a.keys.items():
            v = None
            for fr, (val, _) in sorted(track.items()):
                if fr <= f:
                    v = val
            if v is not None:
                out[(oid, prop)] = v
        return out

    def emit(self):
        xml = self.b.emit()
        sm, lay, st = nid(), nid(), nid()
        still = (
            f'<StateMachine name="Still" id="{sm}"><StateMachineLayer name="Still" id="{lay}">'
            f'<AnyState x="200" y="-160"/><ExitState x="560" y="-160"/>'
            f'<EntryState x="0" y="0"><StateTransition stateToId="{st}"/></EntryState>'
            f'<AnimationState x="200" y="0" animationId="{self.still.id}" id="{st}"/></StateMachineLayer></StateMachine>'
        )
        return xml.replace("</Artboard>", still + self.still.emit() + "</Artboard>")


def mk(name, kind, loop=None):
    t = Tile(name, kind, loop=loop)
    t.pieces = []
    t.tops = []
    return t


def hand(size):
    """The kit's hand cursor (no shadow), fingertip at the node origin. Returns (xml, node, press)."""
    hid, pid = nid(), nid()
    s = size / 256
    xml = (
        f'<Node name="Hand" x="0" y="0" opacity="0" id="{hid}"><Node name="Press" x="0" y="0" id="{pid}">'
        f'<Shape name="Outline" x="0" y="0">{rml_paths(HAND_LINE, s, 116, 22)}<Fill fillRule="evenOdd" name="F"><SolidColor colorValue="{INK}" name="C"/></Fill></Shape>'
        f'<Shape name="Palm" x="0" y="0">{rml_paths(HAND_FILL, s, 116, 22)}<Fill name="F"><SolidColor colorValue="{WHITE}" name="C"/></Fill></Shape>'
        "</Node></Node>"
    )
    return xml, hid, pid


def press(a, pid, f, hold=8):
    for p in ("scaleX", "scaleY"):
        a.key(pid, p, [(0, 1, HOLD), (f - 6, 1, SOFT), (f, 0.86, HOLD), (f + hold, 0.86, SOFT), (f + hold + 12, 1, HOLD)])


def ebox(key, ox, oy, k=1 / 1.5):
    """A 1.5x-export box from boxes.json, as frame px for a screen placed at (ox, oy) at 1x."""
    x0, y0, x1, y1 = B[key]
    return ox + x0 * k, oy + y0 * k, ox + x1 * k, oy + y1 * k


def ibox(key, k=1.0):
    """A 1.5x-export box, in that export's own pixels (for overlays on a 1.5x screen image)."""
    return tuple(v * k for v in B[key])


def wipe(t, a, base, top_name, f0, f1, back0, back1):
    """top_name over base, swept in from the left by a thin dark line; faded back at back0."""
    lay, path, bw, _ = t.over(base, top_name, (0, 0, MAN[base["name"]]["w"], MAN[base["name"]]["h"]), fit=True)
    a.key(path, "width", [(0, 0, HOLD), (f0, 0, INOUT), (f1, bw, HOLD)])
    a.key(lay, "opacity", [(0, 1, HOLD), (back0, 1, LINEAR), (back1, 0, HOLD)])
    line, lids = rect("Wipe line", 0, 0, 2.5, t.k(base["h"]), fill=INK, opacity=0)
    base["over"].insert(0, line)
    a.key(lids.shape, "x", [(0, 0, HOLD), (f0, 0, INOUT), (f1, bw, HOLD)])
    a.key(lids.shape, "opacity", [(0, 0, HOLD), (f0 - 2, 0, LINEAR), (f0 + 4, 0.9, HOLD), (f1 - 6, 0.9, LINEAR), (f1 + 2, 0, HOLD)])



# ---------------------------------------------------------------------------
# MoneyFlow: phones, sheets, hands
# ---------------------------------------------------------------------------
# Screens are 2x exports of the 390x844 iPhone frames (780 px wide). A phone placed `w` frame px
# wide shows q = w / 390 frame px per Figma point. Boxes in boxes.json are Figma points.

PR = 50  # the screen's corner radius, in points (frameless: rounded corners only)
WHITE_LINE = "E6FFFFFF"


def phone(t, name, x, y, w, opacity=1):
    node = t.image(name, x, y, w, r=PR * w / 390, opacity=opacity)
    node["q"] = w / 390
    return node


def at(node, px, py):
    """Frame px of a point (Figma pt) on a phone or card."""
    return node["x"] + px * node["q"], node["y"] + py * node["q"]


def ipx(box, s=2):
    return tuple(v * s for v in box)


def shade(t, node, color="FF000000"):
    """A dark veil over the whole phone, for the screens that aren't in play. Key its opacity."""
    w, h = t.k(node["w"]), t.k(node["h"])
    xml, ids = rect("Veil", 0, 0, w, h, fill=color, r=t.k(PR * node["q"]), opacity=0)
    node["over"].append(xml)
    return ids.shape


def sheet(t, node, name, y0, r_top=28):
    """A bottom sheet (the part of `name` from y0 pt down) that slides up inside the phone.
    Returns (layer, slide node, travel in artboard px): key slide y from travel to 0."""
    q, f = node["q"], node["f"]
    W, H = t.k(node["w"]), t.k(node["h"])
    top = t.k(y0 * q)
    travel = H - top
    lay, slide, pclip, sclip = nid(), nid(), nid(), nid()
    rt, rb = t.k(r_top * q), t.k(PR * q)
    sc = t.k(f)
    xml = (
        f'<Node name="{name} sheet" opacity="1" id="{lay}">'
        f'<Shape name="phone clip" id="{pclip}"><Rectangle width="{num(W)}" height="{num(H)}" originX="0" originY="0" cornerRadiusTL="{num(rb)}" name="R"/></Shape>'
        f'<Node name="in phone" id="{nid()}"><ClippingShape sourceId="{pclip}" name="Clip"/>'
        f'<Node name="slide" x="0" y="{num(travel)}" id="{slide}">'
        f'<Shape name="sheet clip" id="{sclip}"><Rectangle y="{num(top)}" width="{num(W)}" height="{num(H - top)}" originX="0" originY="0" linkCornerRadius="false" cornerRadiusTL="{num(rt)}" cornerRadiusTR="{num(rt)}" cornerRadiusBL="{num(rb)}" cornerRadiusBR="{num(rb)}" name="R"/></Shape>'
        f'<Node name="art" id="{nid()}"><ClippingShape sourceId="{sclip}" name="Clip"/>'
        f'<Image assetId="{t.asset(name)}" originX="0" originY="0" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="{name}"/></Node>'
        "</Node></Node></Node>"
    )
    node["over"].append(xml)
    return lay, slide, travel


def layer(t, node, name, opacity=0):
    """The whole of another screen over a phone, rounded like it: a state to fade to. Inside a
    screen group the phone's clip already rounds it, and a second clip nested in it makes the
    renderer draw the group small while a sibling moves, so there it's a bare image."""
    W, H = t.k(node["w"]), t.k(node["h"])
    lay, clip = nid(), nid()
    sc = t.k(node["f"])
    if "gid" in node:
        node["over"].append(
            f'<Node name="{name} layer" opacity="{num(opacity)}" id="{lay}">'
            f'<Image assetId="{t.asset(name)}" originX="0" originY="0" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="{name}"/></Node>'
        )
        return lay
    node["over"].append(
        f'<Node name="{name} layer" opacity="{num(opacity)}" id="{lay}">'
        f'<Shape name="clip" id="{clip}"><Rectangle width="{num(W)}" height="{num(H)}" originX="0" originY="0" cornerRadiusTL="{num(t.k(PR * node["q"]))}" name="R"/></Shape>'
        f'<Node name="art" id="{nid()}"><ClippingShape sourceId="{clip}" name="Clip"/>'
        f'<Image assetId="{t.asset(name)}" originX="0" originY="0" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="{name}"/></Node></Node>'
    )
    return lay


def window(t, name, x, y, w, vh=844, pins=()):
    """A phone that scrolls: `name` is the long page, clipped to a vh-point viewport, with `pins`
    ((image, y pt)) held in place above it. Returns the node; key node["scroll"] y."""
    iw, ih = MAN[name]["w"], MAN[name]["h"]
    f = w / iw
    q = w / 390
    h = vh * q
    outer, inner, clip, scroll = nid(), nid(), nid(), nid()
    sc = t.k(f)
    pinned = "".join(
        f'<Image assetId="{t.asset(p)}" originX="0" originY="0" y="{num(t.k(py * q))}" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="{p}"/>'
        for p, py in pins
    )
    body = (
        f'<Node name="{name} float" x="0" y="0" id="{inner}">'
        "{over}"
        f'<Shape name="{name} clip" id="{clip}"><Rectangle width="{num(t.k(w))}" height="{num(t.k(h))}" originX="0" originY="0" cornerRadiusTL="{num(t.k(PR * q))}" name="R"/></Shape>'
        f'<Node name="{name} art" id="{nid()}"><ClippingShape sourceId="{clip}" name="Clip"/>{pinned}'
        f'<Node name="scroll" x="0" y="0" id="{scroll}"><Image assetId="{t.asset(name)}" originX="0" originY="0" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="{name}"/></Node>'
        "</Node></Node>"
    )
    node = {"outer": outer, "inner": inner, "f": f, "q": q, "w": w, "h": h, "x": x, "y": y, "over": [], "body": body, "name": name, "op": 1, "scroll": scroll}
    t.items.append(node)
    return node


def bob(t, node, n, amp=5, phase=0):
    """A slow float over a loop of n frames, on the card's inner node."""
    a0 = t.k(amp) * (1 if phase % 2 == 0 else -1)
    t.loop.key(node["inner"], "y", [(0, 0, SWAY), (n // 4, -a0, SWAY), (n // 2, 0, SWAY), (3 * n // 4, a0, SWAY), (n, 0, HOLD)])


def bump(a, pid, f, to=0.95, d=10):
    """A button giving under a press."""
    for p in ("scaleX", "scaleY"):
        a.key(pid, p, [(0, 1, HOLD), (f - 4, 1, SOFT), (f + 2, to, HOLD), (f + d, to, SOFT), (f + d + 12, 1, HOLD)])


class Hand:
    """The kit's hand cursor. Key points are frame px; the fingertip is the point."""

    def __init__(self, t, size=84):
        self.t = t
        xml, self.id, self.pid = hand(t.k(size))
        t.tops.insert(0, xml)
        self.xs, self.ys, self.ops = [(0, 0, HOLD)], [(0, 0, HOLD)], [(0, 0, HOLD)]

    def go(self, f, x, y, ease=OUT):
        """Be at (x, y) by frame f, leaving the previous point with `ease`."""
        k = self.t.k
        self.xs[-1] = self.xs[-1][:2] + (ease,)
        self.ys[-1] = self.ys[-1][:2] + (ease,)
        self.xs.append((f, k(x), HOLD))
        self.ys.append((f, k(y), HOLD))
        return self

    def hold(self, f):
        """Stay where it is until frame f."""
        self.xs.append((f, self.xs[-1][1], HOLD))
        self.ys.append((f, self.ys[-1][1], HOLD))
        return self

    def show(self, f0, f1):
        self.ops += [(f0, 0, LINEAR), (f1, 1, HOLD)]
        return self

    def hide(self, f0, f1):
        self.ops += [(f0, 1, LINEAR), (f1, 0, HOLD)]
        return self

    def start(self, x, y):
        k = self.t.k
        self.xs, self.ys = [(0, k(x), HOLD)], [(0, k(y), HOLD)]
        return self

    def done(self, a):
        a.key(self.id, "x", self.xs)
        a.key(self.id, "y", self.ys)
        a.key(self.id, "opacity", self.ops)


def piece_at(t, node, box_pt, r_pt, src=None, name="piece"):
    """A bright copy of part of a phone (box in points), above everything. Returns (id, cx, cy) in artboard px."""
    q = node["q"]
    pid = t.piece(node, ipx(box_pt), r=r_pt * q, name=name, src=src)
    cx, cy = at(node, (box_pt[0] + box_pt[2]) / 2, (box_pt[1] + box_pt[3]) / 2)
    return pid, t.k(cx), t.k(cy)


def steps(a, ids, frames, end=None):
    """Show ids[i] from frames[i] (one at a time); `end` hides the last at that frame."""
    for i, oid in enumerate(ids):
        on = frames[i]
        off = frames[i + 1] if i + 1 < len(frames) else end
        ks = [(0, 1 if (i == 0 and on <= 0) else 0, HOLD)]
        if on > 0:
            ks.append((on, 1, HOLD))
        if off is not None:
            ks.append((off, 0, HOLD))
        a.key(oid, "opacity", ks)


def wipe_to(t, a, base, top_name, f0, f1, back0, back1, color=WHITE_LINE):
    """top_name over base, swept in from the left behind a thin light line; faded back at back0."""
    lay, path, bw, _ = t.over(base, top_name, (0, 0, MAN[base["name"]]["w"], MAN[base["name"]]["h"]), fit=True, r=base.get("r_img", 0))
    a.key(path, "width", [(0, 0, HOLD), (f0, 0, INOUT), (f1, bw, HOLD)])
    a.key(lay, "opacity", [(0, 1, HOLD), (back0, 1, LINEAR), (back1, 0, HOLD), (back1 + 2, 0, HOLD)])
    a.key(path, "width", [(back1 + 1, 0, HOLD)])
    ln, lids = rect("Wipe line", 0, 0, t.k(3), t.k(base["h"]), fill=color, opacity=0)
    base["over"].append(ln)
    a.key(lids.shape, "x", [(0, 0, HOLD), (f0, 0, INOUT), (f1, bw, HOLD)])
    a.key(lids.shape, "opacity", [(0, 0, HOLD), (f0 - 2, 0, LINEAR), (f0 + 4, 0.9, HOLD), (f1 - 6, 0.9, LINEAR), (f1 + 2, 0, HOLD)])
    return lay


def card(t, name, x, y, w, r_pt):
    """A card pulled out of a screen (3x export), placed w frame px wide."""
    node = t.image(name, x, y, w, r=None)
    q = w / (MAN[name]["w"] / 3)
    node["q"] = q
    # round it like the card itself
    node["body"] = node["body"].replace('cornerRadiusTL="0"', f'cornerRadiusTL="{num(t.k(r_pt * q))}"')
    node["r_img"] = r_pt * 3
    return node


# ---------------------------------------------------------------------------
# The tiles
# ---------------------------------------------------------------------------


def home():
    """Home, scrolled through, with its cards pulled out beside it at reading size. Safe to
    Spend lights first (in the phone and beside it), then Per day and Today's briefing; then the
    phone scrolls down to Coming up while the bills card lights, and scrolls back."""
    n = 1080
    t = mk("Home", FULL, loop=n)
    a = t.loop
    PW = 600
    q = PW / 390
    X, Y = 430, (1500 - 844 * q) / 2
    ph = window(t, "home-long", X, Y, PW, pins=(("home-nav", 844 - 92), ("home-status", 0)))
    veil = shade(t, ph)
    CS = 2.0
    RX, RY = 1250, (1500 - (263.8 * CS + 40 + 292 * CS)) / 2
    s2s = card(t, "k-s2s", RX, RY, 186.8 * CS, 26)
    per = card(t, "k-perday", RX + 196.8 * CS, RY, 153.2 * CS, 26)
    bri = card(t, "k-brief", RX + 196.8 * CS, RY + 145.3 * CS, 153.2 * CS, 26)
    bil = card(t, "k-bills", RX, RY + 263.8 * CS + 40, 350 * CS, 30)
    cards = (s2s, per, bri, bil)
    for i, c in enumerate(cards):
        bob(t, c, n, amp=5, phase=i)
    # in-phone pieces that stay bright while the screen dims
    p_s2s, _, _ = piece_at(t, ph, BX["home s2s"], 26, src="home-vp", name="S2S in phone")
    p_per, _, _ = piece_at(t, ph, BX["home perday"], 26, src="home-vp", name="Per day in phone")
    p_bri, _, _ = piece_at(t, ph, BX["home brief"], 26, src="home-vp", name="Briefing in phone")
    a.key(veil, "opacity", [(0, 0, HOLD), (60, 0, SOFT), (88, 0.58, HOLD), (490, 0.58, SOFT), (520, 0, HOLD)])
    a.key(p_s2s, "opacity", [(0, 0, HOLD), (60, 0, LINEAR), (64, 1, HOLD), (290, 1, LINEAR), (300, 0, HOLD)])
    for p in (p_per, p_bri):
        a.key(p, "opacity", [(0, 0, HOLD), (290, 0, LINEAR), (300, 1, HOLD), (500, 1, LINEAR), (510, 0, HOLD)])
    spotlight(t, cards, [(s2s, 60, 290), ((per, bri), 290, 500), (bil, 560, 840)], n, dim=0.55)
    # scroll to Coming up and back
    S = t.k(330 * q)
    a.key(ph["scroll"], "y", [(0, 0, HOLD), (540, 0, INOUT), (640, -S, HOLD), (860, -S, INOUT), (960, 0, HOLD)])
    return t


def spotlight(t, cards, tour, n, dim=0.38, d=28):
    """Each (card or cards, on, off) in `tour` stays bright while the others dim; all bright between."""
    for c in cards:
        ks = [(0, 1, HOLD)]
        last = None
        for focus, on, off in tour:
            group = focus if isinstance(focus, tuple) else (focus,)
            v = 1 if c in group else dim
            if last is not None and on > last + d:
                ks += [(last, ks[-1][1], SOFT), (last + d, 1, HOLD)]
            ks += [(on, ks[-1][1], SOFT), (on + d, v, HOLD)]
            last = off
        ks += [(last, ks[-1][1], SOFT), (last + d, 1, HOLD), (n, 1, HOLD)]
        t.loop.key(c["outer"], "opacity", ks)


def gauge(t, a, ph, UP0, UP1, DN0=None, DN1=None, n=None):
    """The Safe to Spend gauge on a phone (or screen group) showing s2s-unlit: the lit arc is
    revealed by a turning edge, the knob rides the arc and the figure counts to $840.00 on the
    same curve; with DN0/DN1 it winds back down (for a loop)."""
    q = ph["q"]
    k, sc = t.k, t.k(ph["f"])
    CX, CY, R = 195, 320.9, 112
    cx, cy = k(CX * q), k(CY * q)
    L = k(400)
    import math
    rad = math.radians
    A0, A1 = 150, 232  # the reveal edge, degrees (y down, clockwise)
    K0, K1 = 160, 228.9  # the knob
    rot, hp, knob, knobr = nid(), nid(), nid(), nid()
    ph["over"].append(
        f'<Node name="Sweep" id="{nid()}">'
        f'<Node name="edge" x="{num(cx)}" y="{num(cy)}" rotation="{rad(A0):.4f}" id="{rot}">'
        f'<Shape name="half plane" id="{hp}"><Rectangle width="{num(2 * L)}" height="{num(L)}" originX="0.5" originY="1" name="R"/></Shape></Node>'
        f'<Node name="lit" id="{nid()}"><ClippingShape sourceId="{hp}" name="Clip"/>'
        f'<Image assetId="{t.asset("s2s-noknob")}" originX="0" originY="0" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="lit"/></Node></Node>'
    )
    kd = k(23 * q)
    kc = nid()
    ph["over"].append(
        f'<Node name="Knob turn" x="{num(cx)}" y="{num(cy)}" rotation="{rad(K0):.4f}" opacity="0" id="{knob}">'
        f'<Node name="Knob" x="{num(k(R * q))}" y="0" rotation="{-rad(K0):.4f}" id="{knobr}">'
        f'<Shape name="knob clip" x="{num(-kd / 2)}" y="{num(-kd / 2)}" id="{kc}"><Ellipse width="{num(kd)}" height="{num(kd)}" originX="0" originY="0" name="E"/></Shape>'
        f'<Node name="art" id="{nid()}"><ClippingShape sourceId="{kc}" name="Clip"/>'
        f'<Image assetId="{t.asset("s2s-orig")}" originX="0" originY="0" x="{num(-k(121.4 * q))}" y="{num(-k(236.5 * q))}" scaleX="{sc:.5f}" scaleY="{sc:.5f}" name="knob"/></Node></Node></Node>'
    )
    back = DN0 is not None
    for oid, sign, v0, v1 in ((rot, 1, A0, A1), (knob, 1, K0, K1), (knobr, -1, K0, K1)):
        ks = [(0, sign * rad(v0), HOLD), (UP0, sign * rad(v0), SOFT), (UP1, sign * rad(v1), HOLD)]
        if back:
            ks += [(DN0, sign * rad(v1), INOUT), (DN1, sign * rad(v0), HOLD)]
        a.key(oid, "rotation", ks)
    ko = [(0, 0, HOLD), (UP0 - 12, 0, LINEAR), (UP0 - 2, 1, HOLD)]
    if back:
        ko += [(DN1, 1, LINEAR), (DN1 + 14, 0, HOLD)]
    a.key(knob, "opacity", ko)
    # the figure counts with the sweep, on the same curve, and back down with it
    m = 14
    seq = [(round(840 * cubic(SOFT, i / m)), UP0 + round((UP1 - UP0) * i / m)) for i in range(m + 1)]
    if back:
        seq += [(round(840 * (1 - cubic(INOUT, i / m))), DN0 + round((DN1 - DN0) * i / m)) for i in range(1, m + 1)]
    for i, (v, f0) in enumerate(seq):
        xml, tid = text(f"${v}", k(95 * q), k(290.3 * q), "", k(40 * q), "FFFFFFFF", weight=300, w=k(200 * q), align="center", lh=k(42 * q), ls=k(-1.6 * q),
                        runs=[(f"${v:,}", "FFFFFFFF", 300), (".00", "FFFFFFFF", 300)])
        ph["over"].append(xml)
        f1 = seq[i + 1][1] if i + 1 < len(seq) else None
        ks = [(0, 1 if i == 0 else 0, HOLD)]
        if i > 0:
            ks.append((f0, 1, HOLD))
        if f1 is not None:
            ks.append((f1, 0, HOLD))
        if i == len(seq) - 1:
            ks = [(0, 1 if i == 0 else 0, HOLD), (f0, 1, HOLD), (n, 1, HOLD)] if back else [(0, 0, HOLD), (f0, 1, HOLD)]
        a.key(tid.text, "opacity", ks)


def safe():
    """Safe to Spend: the gauge sweeps up to its mark while the figure counts to $840.00,
    holds, and winds back. The lit arc is the design's own, revealed by a turning edge; the
    knob rides the arc."""
    n = 600
    t = mk("Safe", SQUARE, loop=n)
    a = t.loop
    PW = 560
    q = PW / 390
    X, Y = (1100 - PW) / 2, 110
    ph = phone(t, "s2s-unlit", X, Y, PW)
    gauge(t, a, ph, 26, 122, 500, 552, n)
    return t


def cushion():
    """The cushion sheet: the hand drags the slider from $200 to $350, the amount and the Safe to
    Spend line update as it goes, then Save is pressed. Later it eases back to $200."""
    n = 600
    t = mk("Cushion", SQUARE, loop=n)
    a = t.loop
    PW = 560
    q = PW / 390
    X, Y = (1100 - PW) / 2, 1010 - 844 * q
    ph = phone(t, "cush-clean", X, Y, PW)
    k = t.k
    W = lambda v: 0.6065 * v  # fill width in points for a cushion of $v
    fx, fy = k(18 * q), k(678.3 * q)
    fill, fids = grad_rect("Fill", fx, fy, k(W(200) * q), k(4 * q), [(0, "FFF3E1C5"), (1, "FFC3D0DD")], r=k(2 * q))
    ph["over"].append(fill)
    # the knob (from the design) as a piece that slides
    kp, kx0, ky0 = piece_at(t, ph, BX["cush knob"], 10, src="cush", name="Knob")
    a.key(kp, "opacity", [(0, 1, HOLD)])
    vals = [200, 225, 250, 275, 300, 325, 350]
    D0, D1, B0, B1 = 118, 196, 500, 560
    kxs = lambda v: kx0 + k((W(v) - W(200)) * q)
    a.key(kp, "x", [(0, kxs(200), HOLD), (D0, kxs(200), INOUT), (D1, kxs(350), HOLD), (B0, kxs(350), INOUT), (B1, kxs(200), HOLD)])
    a.key(fids.path, "width", [(0, k(W(200) * q), HOLD), (D0, k(W(200) * q), INOUT), (D1, k(W(350) * q), HOLD), (B0, k(W(350) * q), INOUT), (B1, k(W(200) * q), HOLD)])
    a.key(fids.grad, "endX", [(0, k(W(200) * q), HOLD), (D0, k(W(200) * q), INOUT), (D1, k(W(350) * q), HOLD), (B0, k(W(350) * q), INOUT), (B1, k(W(200) * q), HOLD)])
    amt, would = [], []
    for v in vals:
        x1, i1 = text(f"amt {v}", k(95 * q), k(617.3 * q), f"${v}", k(24 * q), "FFFFFFFF", weight=400, w=k(200 * q), align="center", lh=k(35 * q), ls=k(-0.8 * q))
        x2, i2 = text(f"would {v}", k(59 * q), k(720.3 * q), "", k(13 * q), "FFFFFFFF", lh=k(19 * q),
                      runs=[("Safe to Spend would be ", "FFFFFFFF", 400), (f"${840 - (v - 200)}.00", "FFFFFFFF", 500)])
        ph["over"] += [x1, x2]
        amt.append(i1.text)
        would.append(i2.text)
    m = len(vals) - 1
    up = {i: round(when(D0, D1, (i - 0.5) / m)) for i in range(1, m + 1)}
    dn = {j: round(when(B0, B1, (m - j + 0.5) / m)) for j in range(1, m + 1)}
    value_steps(a, amt, up, dn)
    value_steps(a, would, up, dn)
    # Save gives under the press
    sp, _, _ = piece_at(t, ph, BX["cush save"], 23, src="cush", name="Save")
    a.key(sp, "opacity", [(0, 0, HOLD), (250, 0, HOLD), (251, 1, HOLD), (290, 1, HOLD), (291, 0, HOLD)])
    bump(a, sp, 270, 0.96)
    hd = Hand(t)
    kxf = lambda v: X + (139.3 + W(v) - W(200)) * q
    ky = Y + 680.3 * q
    hd.start(kxf(200) + 200, ky + 260).show(40, 56).go(100, kxf(200), ky).hold(D0).go(D1, kxf(350), ky, INOUT).hold(212)
    sx, sy = at(ph, 230, 788)
    hd.go(258, sx, sy).hold(290).go(330, sx + 180, sy + 220).hide(304, 330)
    hd.done(a)
    press(a, hd.pid, 108, hold=D1 - 108)
    press(a, hd.pid, 268)
    return t


def when(f0, f1, frac, ease=None):
    """The frame at which an eased move from f0 to f1 has covered `frac` of its way."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if cubic(ease or INOUT, mid) < frac:
            lo = mid
        else:
            hi = mid
    return f0 + (f1 - f0) * (lo + hi) / 2


def value_steps(a, ids, up, dn):
    """ids[i] shows value i. up[i]: frame the value rises to i; dn[j]: frame it falls from j to j-1."""
    m = len(ids) - 1
    for i, oid in enumerate(ids):
        ks = [(0, 1 if i == 0 else 0, HOLD)]
        if i > 0:
            ks.append((up[i], 1, HOLD))
        if i < m:
            ks.append((up[i + 1], 0, HOLD))
            ks.append((dn[i + 1], 1, HOLD))
        if i > 0:
            ks.append((dn[i], 0, HOLD))
        a.key(oid, "opacity", ks)


def cubic(e, x):
    """y of a CSS cubic-bezier at x (for timing steps to an eased motion)."""
    x1, y1, x2, y2 = e
    lo, hi = 0.0, 1.0
    for _ in range(40):
        s = (lo + hi) / 2
        bx = 3 * x1 * s * (1 - s) ** 2 + 3 * x2 * s * s * (1 - s) + s ** 3
        if bx < x:
            lo = s
        else:
            hi = s
    s = (lo + hi) / 2
    return 3 * y1 * s * (1 - s) ** 2 + 3 * y2 * s * s * (1 - s) + s ** 3


def forecast():
    """The forecast, beside its chart pulled out at reading size. The line draws in to a low of
    $83. The hand taps Review, the sheet rises with what changes, Move transfer is pressed; the
    phone comes back with the transfer moved and an undo toast, and the chart beside it sweeps
    to the new line, $233 at its lowest."""
    n = 1200
    t = mk("Forecast", FULL, loop=n)
    a = t.loop
    PW = 600
    q = PW / 390
    X, Y = 370, (1500 - 844 * q) / 2
    ph = phone(t, "fc6", X, Y, PW)
    after = layer(t, ph, "fc8-notoast")
    back = layer(t, ph, "fc6-blur")
    slay, slide, travel = sheet(t, ph, "fc7", 295.4)
    a.key(slay, "opacity", [(0, 1, HOLD)])
    # the card beside it
    CW = 350 * 2.6
    cd = card(t, "k-fc6-noline", X + PW + 170, (1500 - 377.7 * 2.6) / 2, CW, 26)
    cq = cd["q"]
    ch = BX["fc chart"]
    lay, path, bw, _ = t.over(cd, "k-fc6", ((ch[0] - 20) * 3, (ch[1] - 165) * 3, (ch[2] - 20) * 3, (ch[3] - 165) * 3))
    a.key(path, "width", [(0, 0, HOLD), (24, 0, INOUT), (140, bw, HOLD)])
    a.key(lay, "opacity", [(0, 1, HOLD)])
    wipe_to(t, a, cd, "k-fc8", 400, 486, 1060, 1100)
    a.key(path, "width", [(1100, bw, HOLD), (1101, 0, HOLD)])
    # phone: Review, the sheet, Move transfer, back with the toast
    rp, _, _ = piece_at(t, ph, BX["fc review"], 18, src="fc6", name="Review")
    a.key(rp, "opacity", [(0, 0, HOLD), (200, 0, HOLD), (201, 1, HOLD), (232, 1, HOLD), (233, 0, HOLD)])
    bump(a, rp, 212, 0.93)
    a.key(back, "opacity", [(0, 0, HOLD), (226, 0, LINEAR), (242, 1, HOLD), (350, 1, LINEAR), (372, 0, HOLD)])
    a.key(slide, "y", [(0, travel, HOLD), (228, travel, SOFT), (266, 0, HOLD), (346, 0, (0.5, 0, 0.75, 0)), (372, travel, HOLD)])
    mp, _, _ = piece_at(t, ph, BX["fc7 move"], 23, src="fc7", name="Move transfer")
    a.key(mp, "opacity", [(0, 0, HOLD), (318, 0, HOLD), (319, 1, HOLD), (344, 1, LINEAR), (348, 0, HOLD)])
    bump(a, mp, 330, 0.96)
    a.key(after, "opacity", [(0, 0, HOLD), (350, 0, LINEAR), (364, 1, HOLD), (1040, 1, LINEAR), (1070, 0, HOLD)])
    tp, _, ty = piece_at(t, ph, BX["fc8 toast"], 20, src="fc8", name="Toast")
    a.key(tp, "opacity", [(0, 0, HOLD), (380, 0, LINEAR), (392, 1, HOLD), (1030, 1, LINEAR), (1050, 0, HOLD)])
    a.key(tp, "y", [(0, ty + t.k(30), HOLD), (380, ty + t.k(30), SOFT), (412, ty, HOLD)])
    hd = Hand(t)
    rx, ry = at(ph, 316, 727)
    mx, my = at(ph, 220, 728)
    hd.start(rx + 220, ry + 300).show(150, 168).go(200, rx, ry).hold(236).go(316, mx, my).hold(344).go(380, mx + 160, my + 260).hide(350, 376)
    hd.done(a)
    press(a, hd.pid, 212)
    press(a, hd.pid, 330)
    return t


def coach():
    """The coach's answer: the category bars fill, October then November in each row, so the
    difference reads; then they clear and fill again."""
    n = 600
    t = mk("Coach", SQUARE, loop=n)
    a = t.loop
    W = 770
    s = W / 316
    c = card(t, "k-cat-0", (1100 - W) / 2, (1100 - 304 * s) / 2, W, 18)
    bob(t, c, n, amp=4)
    for i, b in enumerate(BX["coach bars px"]):
        row, nov = divmod(i, 2)
        box = (b[0], b[1] - 1, b[2], b[3] + 1)
        lay, path, bw, _ = t.over(c, "k-cat", box, r=6)
        f0 = 40 + 34 * row + 12 * nov
        a.key(path, "width", [(0, 0, HOLD), (f0, 0, SOFT), (f0 + 60, bw, HOLD), (540, bw, HOLD), (541, 0, HOLD)])
        a.key(lay, "opacity", [(0, 1, HOLD), (500, 1, LINEAR), (530, 0, HOLD), (550, 0, LINEAR), (556, 1, HOLD)])
    return t


def reject():
    """Saying no to a suggestion: the hand taps Not now under the coach's proposal, the reason
    sheet rises, Too risky is picked and the recommendation rejected; the sheet goes."""
    n = 720
    t = mk("Reject", SQUARE, loop=n)
    a = t.loop
    PW = 560
    q = PW / 390
    X, Y = (1100 - PW) / 2, 1010 - 844 * q
    ph = phone(t, "coach-bottom", X, Y, PW)
    back = layer(t, ph, "coach-bottom-blur")
    slay, slide, travel = sheet(t, ph, "rej", 563.2)
    sc = (BX["coach notnow"][0], BX["coach notnow"][1] - COACH_SCROLL, BX["coach notnow"][2], BX["coach notnow"][3] - COACH_SCROLL)
    chip = t.over(ph, "rej-risky", ipx(BX["rej risky"]), mode="fade", opacity=0, r=34)[0]
    a.key(back, "opacity", [(0, 0, HOLD), (118, 0, LINEAR), (134, 1, HOLD), (322, 1, LINEAR), (346, 0, HOLD)])
    a.key(slide, "y", [(0, travel, HOLD), (120, travel, SOFT), (158, 0, HOLD), (316, 0, (0.5, 0, 0.75, 0)), (344, travel, HOLD)])
    a.key(chip, "opacity", [(0, 0, HOLD), (222, 0, LINEAR), (230, 1, HOLD), (316, 1, LINEAR), (320, 0, HOLD)])
    np_, _, _ = piece_at(t, ph, sc, 18, src="coach-bottom", name="Not now")
    a.key(np_, "opacity", [(0, 0, HOLD), (100, 0, HOLD), (101, 1, HOLD), (124, 1, HOLD), (125, 0, HOLD)])
    bump(a, np_, 110, 0.92)
    bp, _, _ = piece_at(t, ph, BX["rej btn"], 23, src="rej-risky", name="Reject")
    a.key(bp, "opacity", [(0, 0, HOLD), (290, 0, HOLD), (291, 1, HOLD), (314, 1, LINEAR), (318, 0, HOLD)])
    bump(a, bp, 300, 0.96)
    hd = Hand(t)
    nx, ny = at(ph, (sc[0] + sc[2]) / 2, (sc[1] + sc[3]) / 2)
    cx, cy = at(ph, 202.8, 733.2)
    bx_, by_ = at(ph, 230, 787.2)
    hd.start(nx + 200, ny + 260).show(50, 66).go(100, nx, ny).hold(140).go(212, cx, cy).hold(240).go(290, bx_, by_).hold(316).go(350, bx_ + 170, by_ + 240).hide(320, 348)
    hd.done(a)
    press(a, hd.pid, 110)
    press(a, hd.pid, 220)
    press(a, hd.pid, 300)
    return t


def pay():
    """One Pay & Transfer flow across three phones: pick Jason, review the $50 (the sheet rises
    with the fee and what Safe to Spend becomes), send, and the confirmation's check pops in.
    The phone in play stays bright; the others rest under a veil."""
    n = 1200
    t = mk("Pay", FULL, loop=n)
    a = t.loop
    PW = 560
    q = PW / 390
    Y = (1500 - 844 * q) / 2
    XS = (250, 920, 1590)
    A = phone(t, "pay1", XS[0], Y, PW)
    B = phone(t, "pay2", XS[1], Y, PW)
    C = phone(t, "pay4-nocheck", XS[2], Y, PW)
    back = layer(t, B, "pay2-blur")
    slay, slide, travel = sheet(t, B, "pay3", 321.75)
    va, vb, vc = shade(t, A), shade(t, B), shade(t, C)
    V = 0.62
    a.key(va, "opacity", [(0, 0, HOLD), (150, 0, SOFT), (180, V, HOLD), (1060, V, SOFT), (1100, 0, HOLD)])
    a.key(vb, "opacity", [(0, 0, HOLD), (40, 0, SOFT), (70, V, HOLD), (150, V, SOFT), (180, 0, HOLD), (370, 0, SOFT), (400, V, HOLD), (1060, V, SOFT), (1100, 0, HOLD)])
    a.key(vc, "opacity", [(0, 0, HOLD), (40, 0, SOFT), (70, V, HOLD), (370, V, SOFT), (400, 0, HOLD)])
    jp, _, _ = piece_at(t, A, BX["pay jason"], 0, src="pay1", name="Jason row")
    a.key(jp, "opacity", [(0, 0, HOLD), (110, 0, HOLD), (111, 1, HOLD), (140, 1, HOLD), (141, 0, HOLD)])
    bump(a, jp, 118, 0.97)
    rp, _, _ = piece_at(t, B, BX["pay review"], 23, src="pay2", name="Review payment")
    a.key(rp, "opacity", [(0, 0, HOLD), (220, 0, HOLD), (221, 1, HOLD), (248, 1, HOLD), (249, 0, HOLD)])
    bump(a, rp, 228, 0.96)
    a.key(back, "opacity", [(0, 0, HOLD), (244, 0, LINEAR), (260, 1, HOLD), (1060, 1, LINEAR), (1090, 0, HOLD)])
    a.key(slide, "y", [(0, travel, HOLD), (246, travel, SOFT), (284, 0, HOLD), (1060, 0, INOUT), (1096, travel, HOLD)])
    sp, _, _ = piece_at(t, B, BX["pay3 send"], 23, src="pay3", name="Send")
    a.key(sp, "opacity", [(0, 0, HOLD), (340, 0, HOLD), (341, 1, HOLD), (366, 1, HOLD), (367, 0, HOLD)])
    bump(a, sp, 348, 0.96)
    # the check pops in on the confirmation
    cp, _, _ = piece_at(t, C, BX["pay4 check"], 28, src="pay4", name="Check")
    a.key(cp, "opacity", [(0, 0, HOLD), (412, 0, LINEAR), (420, 1, HOLD), (1060, 1, LINEAR), (1080, 0, HOLD)])
    for p in ("scaleX", "scaleY"):
        a.key(cp, p, [(0, 0.4, HOLD), (412, 0.4, SOFT), (436, 1.14, SOFT), (456, 1, HOLD)])
    hd = Hand(t)
    jx, jy = at(A, 230, 241)
    rx, ry = at(B, 230, 525)
    sx, sy = at(B, 230, 759)
    hd.start(jx + 200, jy + 300).show(60, 76).go(110, jx, jy).hold(150).go(220, rx, ry).hold(256).go(340, sx, sy).hold(366).go(404, sx + 200, sy + 260).hide(372, 400)
    hd.done(a)
    press(a, hd.pid, 118)
    press(a, hd.pid, 228)
    press(a, hd.pid, 348)
    return t


def goal():
    """A goal's monthly amount: the hand drags the slider from $150 to $245; on release the plan
    updates (the target month moves up and the update button lights)."""
    n = 600
    t = mk("Goal", SQUARE, loop=n)
    a = t.loop
    PW = 560
    q = PW / 390
    X, Y = (1100 - PW) / 2, 100
    ph = phone(t, "goal2b", X, Y, PW)
    k = t.k
    flay, fpath, fbw, _ = t.over(ph, "goal3", ipx((37, 411.5, 125.8, 418.5)), r=4)
    f0w = k((92.5 - 37) * q)
    g3 = layer(t, ph, "goal3")
    kp, kx0, _ = piece_at(t, ph, BX["goal knob2"], 10, src="goal2", name="Knob")
    dx = k((135.8 - 92.5) * q)
    D0, D1, R0, R1 = 104, 184, 500, 556
    a.key(fpath, "width", [(0, f0w, HOLD), (D0, f0w, INOUT), (D1, fbw, HOLD), (R0, fbw, INOUT), (R1, f0w, HOLD)])
    a.key(kp, "x", [(0, kx0, HOLD), (D0, kx0, INOUT), (D1, kx0 + dx, HOLD), (R0, kx0 + dx, INOUT), (R1, kx0, HOLD)])
    a.key(kp, "opacity", [(0, 1, HOLD), (194, 1, LINEAR), (200, 0, HOLD), (496, 0, LINEAR), (500, 1, HOLD)])
    a.key(g3, "opacity", [(0, 0, HOLD), (188, 0, LINEAR), (202, 1, HOLD), (500, 1, LINEAR), (516, 0, HOLD)])
    hd = Hand(t)
    hx, hy = at(ph, 92.5, 416)
    hd.start(hx + 220, hy + 280).show(36, 52).go(96, hx, hy).hold(D0).go(D1, hx + t.FW * 0 + (135.8 - 92.5) * q, hy, INOUT).hold(210).go(260, hx + 260, hy + 300).hide(220, 254)
    hd.done(a)
    press(a, hd.pid, 100, hold=D1 - 100)
    return t


def health():
    """The health check's habit bars fill, one after another, then clear and fill again."""
    n = 600
    t = mk("Health", SQUARE, loop=n)
    a = t.loop
    PW = 560
    X, Y = (1100 - PW) / 2, 100
    ph = phone(t, "health-empty", X, Y, PW)
    for i, b in enumerate(BX["health bars"]):
        lay, path, bw, _ = t.over(ph, "health", ipx(b))
        f0 = 40 + 30 * i
        a.key(path, "width", [(0, 0, HOLD), (f0, 0, SOFT), (f0 + 80, bw, HOLD), (540, bw, HOLD), (541, 0, HOLD)])
        a.key(lay, "opacity", [(0, 1, HOLD), (500, 1, LINEAR), (530, 0, HOLD), (550, 0, LINEAR), (556, 1, HOLD)])
    return t


# ---------------------------------------------------------------------------
# The cover: an overview of the app in one continuous shot
# ---------------------------------------------------------------------------

COVER = (2400, 1800, 1200)  # 4:3, the hero frame on the case study page
PUSH_EASE = (0.32, 0.72, 0, 1)


def group(ph):
    """A screen inside the phone: helpers draw into it like a phone, and the whole screen can
    slide or fade as one (key its "gid")."""
    g = dict(ph)
    g["over"] = []
    g["gid"] = nid()
    return g


def stack(t, ph, groups):
    """Put screen groups in the phone, clipped to its shape, later groups on top."""
    W, H = t.k(ph["w"]), t.k(ph["h"])
    pc = nid()
    body = "".join(f'<Node name="Screen {i}" x="0" y="0" id="{g["gid"]}">{"".join(reversed(g["over"]))}</Node>' for i, g in reversed(list(enumerate(groups))))
    ph["over"].append(
        f'<Node name="Screens" id="{nid()}">'
        f'<Shape name="phone clip" id="{pc}"><Rectangle width="{num(W)}" height="{num(H)}" originX="0" originY="0" cornerRadiusTL="{num(t.k(PR * ph["q"]))}" name="R"/></Shape>'
        f'<Node name="in phone" id="{nid()}"><ClippingShape sourceId="{pc}" name="Clip"/>{body}</Node></Node>'
    )


def cover():
    """MoneyFlow at a glance, as one steady shot of a centred phone (no zoom): Home, where the
    hand taps Safe to Spend; the gauge sweeps to $840.00; the 30-day forecast draws its line, a
    low point gets fixed by moving a transfer; the Pay tab, $50 to Jason reviewed and sent; Done
    lands back on Home, the frame the loop starts on."""
    n = 1480
    t = mk("Cover", COVER, loop=n)
    a = t.loop
    q = 1600 / 844
    PW = 390 * q
    X, Y = (2400 - PW) / 2, 100
    ph = phone(t, "home-vp", X, Y, PW)
    W = t.k(PW)
    home, s2s, fc, pay, home2 = (group(ph) for _ in range(5))
    layer(t, home, "home-vp", 1)
    layer(t, home2, "home-vp", 1)
    layer(t, s2s, "s2s-unlit", 1)
    layer(t, fc, "fc6-noline", 1)
    layer(t, pay, "pay2", 1)

    def push_in(g, f):
        a.key(g["gid"], "x", [(0, W, HOLD), (f, W, PUSH_EASE), (f + 36, 0, HOLD)])
        a.key(g["gid"], "opacity", [(0, 0, HOLD), (f, 1, HOLD)])

    def push_out(g, f, keep_x=True):
        a.key(g["gid"], "x", [(f, 0, PUSH_EASE), (f + 36, -0.3 * W, HOLD)])
        a.key(g["gid"], "opacity", [(f + 36, 0, HOLD)])

    # Home -> Safe to Spend
    T1, P1 = 118, 132
    a.key(home["gid"], "x", [(0, 0, HOLD)])
    a.key(home["gid"], "opacity", [(0, 1, HOLD)])
    push_out(home, P1)
    sp, _, _ = piece_at(t, ph, BX["home s2s"], 26, src="home-vp", name="S2S card")
    a.key(sp, "opacity", [(0, 0, HOLD), (T1 - 8, 0, HOLD), (T1 - 7, 1, HOLD), (P1, 1, LINEAR), (P1 + 4, 0, HOLD)])
    bump(a, sp, T1, 0.96)
    push_in(s2s, P1)
    gauge(t, a, s2s, 184, 280)

    # Safe to Spend -> forecast: the line draws in
    T2, P2 = 396, 410
    push_out(s2s, P2)
    push_in(fc, P2)
    ch = (35, 251, 355, 453)
    lay, path, bw, _ = t.over(fc, "fc6", ipx(ch))
    a.key(path, "width", [(0, 0, HOLD), (P2 + 40, 0, INOUT), (P2 + 150, bw, HOLD)])
    # Review, the sheet, Move transfer, the new line and the toast
    T3, T4 = 640, 760
    after = layer(t, fc, "fc8-notoast")
    back = layer(t, fc, "fc6-blur")
    slay, slide, travel = sheet(t, fc, "fc7", 295.4)
    rp, _, _ = piece_at(t, ph, BX["fc review"], 18, src="fc6", name="Review")
    a.key(rp, "opacity", [(0, 0, HOLD), (T3 - 8, 0, HOLD), (T3 - 7, 1, HOLD), (T3 + 16, 1, HOLD), (T3 + 17, 0, HOLD)])
    bump(a, rp, T3, 0.93)
    a.key(back, "opacity", [(0, 0, HOLD), (T3 + 14, 0, LINEAR), (T3 + 30, 1, HOLD), (T4 + 20, 1, LINEAR), (T4 + 42, 0, HOLD)])
    a.key(slide, "y", [(0, travel, HOLD), (T3 + 16, travel, SOFT), (T3 + 54, 0, HOLD), (T4 + 16, 0, (0.5, 0, 0.75, 0)), (T4 + 42, travel, HOLD)])
    mp, _, _ = piece_at(t, ph, BX["fc7 move"], 23, src="fc7", name="Move transfer")
    a.key(mp, "opacity", [(0, 0, HOLD), (T4 - 8, 0, HOLD), (T4 - 7, 1, HOLD), (T4 + 14, 1, LINEAR), (T4 + 18, 0, HOLD)])
    bump(a, mp, T4, 0.96)
    a.key(after, "opacity", [(0, 0, HOLD), (T4 + 20, 0, LINEAR), (T4 + 34, 1, HOLD)])
    tp, _, ty = piece_at(t, ph, BX["fc8 toast"], 20, src="fc8", name="Toast")

    # the Pay tab
    T5, X5 = 960, 970
    a.key(tp, "opacity", [(0, 0, HOLD), (T4 + 50, 0, LINEAR), (T4 + 62, 1, HOLD), (X5, 1, LINEAR), (X5 + 10, 0, HOLD)])
    a.key(tp, "y", [(0, ty + t.k(30), HOLD), (T4 + 50, ty + t.k(30), SOFT), (T4 + 82, ty, HOLD)])
    a.key(pay["gid"], "opacity", [(0, 0, HOLD), (X5, 0, LINEAR), (X5 + 14, 1, HOLD)])
    a.key(fc["gid"], "opacity", [(X5 + 16, 0, HOLD)])
    # Review payment, the sheet, Send, Sent with its check
    T6, T7 = 1050, 1170
    pback = layer(t, pay, "pay2-blur")
    pslay, pslide, ptravel = sheet(t, pay, "pay3", 321.75)
    sent = layer(t, pay, "pay4-nocheck")
    rb, _, _ = piece_at(t, ph, BX["pay review"], 23, src="pay2", name="Review payment")
    a.key(rb, "opacity", [(0, 0, HOLD), (T6 - 8, 0, HOLD), (T6 - 7, 1, HOLD), (T6 + 16, 1, HOLD), (T6 + 17, 0, HOLD)])
    bump(a, rb, T6, 0.96)
    a.key(pback, "opacity", [(0, 0, HOLD), (T6 + 14, 0, LINEAR), (T6 + 30, 1, HOLD)])
    a.key(pslide, "y", [(0, ptravel, HOLD), (T6 + 16, ptravel, SOFT), (T6 + 54, 0, HOLD)])
    sb, _, _ = piece_at(t, ph, BX["pay3 send"], 23, src="pay3", name="Send")
    a.key(sb, "opacity", [(0, 0, HOLD), (T7 - 8, 0, HOLD), (T7 - 7, 1, HOLD), (T7 + 14, 1, LINEAR), (T7 + 18, 0, HOLD)])
    bump(a, sb, T7, 0.96)
    a.key(sent, "opacity", [(0, 0, HOLD), (T7 + 16, 0, LINEAR), (T7 + 32, 1, HOLD)])
    cp, _, _ = piece_at(t, ph, BX["pay4 check"], 28, src="pay4", name="Check")
    T8, X8 = 1340, 1352
    a.key(cp, "opacity", [(0, 0, HOLD), (T7 + 36, 0, LINEAR), (T7 + 44, 1, HOLD), (X8, 1, LINEAR), (X8 + 14, 0, HOLD)])
    for p in ("scaleX", "scaleY"):
        a.key(cp, p, [(0, 0.4, HOLD), (T7 + 36, 0.4, SOFT), (T7 + 60, 1.14, SOFT), (T7 + 80, 1, HOLD)])
    db, _, _ = piece_at(t, ph, (18, 764.7, 372, 810.7), 23, src="pay4", name="Done")
    a.key(db, "opacity", [(0, 0, HOLD), (T8 - 8, 0, HOLD), (T8 - 7, 1, HOLD), (T8 + 14, 1, LINEAR), (T8 + 18, 0, HOLD)])
    bump(a, db, T8, 0.96)
    # Done: back to Home, the frame the loop starts on
    a.key(home2["gid"], "opacity", [(0, 0, HOLD), (X8, 0, LINEAR), (X8 + 20, 1, HOLD)])
    a.key(pay["gid"], "opacity", [(X8 + 22, 0, HOLD)])
    stack(t, ph, [home, s2s, fc, pay, home2])

    hd = Hand(t, size=120)
    taps = [(T1, 113, 574), (T2, 230, 618), (T3, 316, 727), (T4, 230, 728), (T5, 200, 782), (T6, 230, 525), (T7, 230, 759), (T8, 230, 788)]
    x0, y0 = at(ph, taps[0][1], taps[0][2])
    hd.start(x0 + 260, y0 + 320).show(56, 74).go(T1 - 4, x0, y0)
    prev = T1
    for f, px, py in taps[1:]:
        x, y = at(ph, px, py)
        hd.hold(max(prev + 20, f - 60)).go(f - 4, x, y, INOUT)
        prev = f
    hd.hold(T8 + 16).go(T8 + 56, x + 260, y + 320).hide(T8 + 20, T8 + 50)
    hd.done(a)
    for f, _, _ in taps:
        press(a, hd.pid, f)
    return t


TILES = {
    "cover": cover,
    "home": home,
    "safe": safe,
    "cushion": cushion,
    "forecast": forecast,
    "coach": coach,
    "reject": reject,
    "pay": pay,
    "goal": goal,
    "health": health,
}
STILL_AT = {"cover": 30, "home": 200, "safe": 300, "cushion": 230, "forecast": 700, "coach": 400, "reject": 250, "pay": 700, "goal": 300, "health": 400}


# Video mode (VIDEO=1): the tiles ship as rendered MP4 (render.py) instead of .riv, so each
# artboard paints its tile colour (the same tones as showcase.css) and nothing is published.
VIDEO = bool(os.environ.get("VIDEO"))
PUBLISH = bool(os.environ.get("PUBLISH"))  # opt in: .riv via `rive --publish` (login; Rive splash on a free plan)
TONE_ARGB = {"light": "FFE9E6DF", "deep": "FFDEDAD1", "brand": "FFEFE3D8"}
TONES = {"cover": "brand", "home": "deep", "forecast": "brand", "pay": "deep"}


def build(only=None):
    if PUBLISH:
        os.makedirs(PUBLIC, exist_ok=True)
    for key, fn in TILES.items():
        if only and key not in only:
            continue
        t = fn().build(STILL_AT.get(key))
        if VIDEO:
            # The video is the whole tile, so the tile's own colour is painted in.
            t.b.items[0] = rect("Background", 0, 0, t.W, t.H, fill=TONE_ARGB[TONES.get(key, "light")])[0]
        d = os.path.join(HERE, "tiles", key)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "rive.yaml"), "w").write(f"name: {key}\nlogs:\n  file: build/rive.log\n  problems: build/problems.log\n")
        open(os.path.join(d, ".gitignore"), "w").write("build/\n")
        imgs = "".join(f'<ImageAsset file="../../img/{n}.webp" name="{n}" id="{aid}"/>' for n, aid in t.assets.items())
        body = t.emit()
        font = FONT.replace('file="Outfit.ttf"', 'file="../../Outfit.ttf"') if "fontAssetId" in body else ""
        open(os.path.join(d, "scene.rml"), "w").write(f'<Rive version="1" kind="fragment">{font}{imgs}{body}</Rive>')
        rive = os.path.expanduser("~/.rive/bin/rive")
        r = subprocess.run([rive, d, "--verify"], capture_output=True, text=True)
        msg = (r.stdout + r.stderr).strip().splitlines()
        print(key, t.W, "x", t.H, msg[-1] if msg else "")
        json.dump({"artboard": t.b.name, "w": t.W, "h": t.H, "loop": t.loop.duration if t.loop else None, "still": STILL_AT.get(key, 0)},
                  open(os.path.join(d, "meta.json"), "w"))
        if PUBLISH:  # writes build/<key>.riv; needs `rive login`, and a free workspace adds Rive's splash screen
            p = subprocess.run([rive, d, "--publish"], capture_output=True, text=True)
            print("  publish:", ((p.stdout + p.stderr).strip().splitlines() or [""])[-1])
        out = os.path.join(d, "build", f"{key}.riv")
        if PUBLISH and os.path.exists(out):
            shutil.copyfile(out, os.path.join(PUBLIC, f"{key}.riv"))


if __name__ == "__main__":
    build(sys.argv[1:] or None)
