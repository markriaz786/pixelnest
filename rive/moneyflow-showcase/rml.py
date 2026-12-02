"""A small RML writer for the MoneyFlow showcase tiles (from the TaxRise kit): shapes, text, keyframed
animations and a state machine per artboard. gen.py describes the tiles with
it; this file knows the format.
"""
import math

_id = [100]


def nid():
    _id[0] += 1
    return f"0:{_id[0]}"


FONT_ID = "0:1"
FONT = f'<FontAsset file="Outfit.ttf" name="Outfit" id="{FONT_ID}"/>'

# Curves (CSS cubic-bezier numbers). OUT is the strong ease-out the site uses.
OUT = (0.23, 1, 0.32, 1)
INOUT = (0.77, 0, 0.175, 1)
LINEAR = "linear"
HOLD = "hold"

# wght, as the integer of its four-byte OpenType tag
WGHT = int.from_bytes(b"wght", "big")


def num(v):
    if isinstance(v, float):
        s = f"{v:.3f}".rstrip("0").rstrip(".")
        return s if s not in ("", "-0") else "0"
    return str(v)


def _attrs(**kw):
    return "".join(f' {k}="{num(v)}"' for k, v in kw.items() if v is not None)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------


class Ids(dict):
    """The ids a drawing hands back, by role: shape, path, fill, stroke."""

    __getattr__ = dict.get


def rect(name, x, y, w, h, fill=None, r=0, stroke=None, sw=1.5, opacity=1):
    ids = Ids(shape=nid(), path=nid(), fill=nid(), stroke=nid())
    paints = ""
    if fill:
        paints += f'<Fill name="F"><SolidColor colorValue="{fill}" name="C" id="{ids.fill}"/></Fill>'
    if stroke:
        paints += f'<Stroke thickness="{num(sw)}" name="S"><SolidColor colorValue="{stroke}" name="C" id="{ids.stroke}"/></Stroke>'
    op = f' opacity="{num(opacity)}"' if opacity != 1 else ""
    xml = (
        f'<Shape name="{name}" x="{num(x)}" y="{num(y)}"{op} id="{ids.shape}">'
        f'<Rectangle width="{num(w)}" height="{num(h)}" originX="0" originY="0" cornerRadiusTL="{num(r)}" name="R" id="{ids.path}"/>'
        f"{paints}</Shape>"
    )
    return xml, ids


def circle(name, cx, cy, d, fill=None, stroke=None, sw=1.5, opacity=1):
    ids = Ids(shape=nid(), path=nid(), fill=nid(), stroke=nid())
    paints = ""
    if fill:
        paints += f'<Fill name="F"><SolidColor colorValue="{fill}" name="C" id="{ids.fill}"/></Fill>'
    if stroke:
        paints += f'<Stroke thickness="{num(sw)}" name="S"><SolidColor colorValue="{stroke}" name="C" id="{ids.stroke}"/></Stroke>'
    op = f' opacity="{num(opacity)}"' if opacity != 1 else ""
    xml = (
        f'<Shape name="{name}" x="{num(cx)}" y="{num(cy)}"{op} id="{ids.shape}">'
        f'<Ellipse width="{num(d)}" height="{num(d)}" name="E" id="{ids.path}"/>'
        f"{paints}</Shape>"
    )
    return xml, ids


def line(name, x1, y1, x2, y2, color, t=2.5):
    """A stroke as a thin rotated bar, round enough at small sizes."""
    ids = Ids(shape=nid(), path=nid(), fill=nid())
    length = math.hypot(x2 - x1, y2 - y1)
    rot = math.atan2(y2 - y1, x2 - x1)
    xml = (
        f'<Shape name="{name}" x="{num(x1)}" y="{num(y1)}" rotation="{rot:.4f}" id="{ids.shape}">'
        f'<Rectangle width="{num(length)}" height="{num(t)}" originX="0" originY="0.5" cornerRadiusTL="{num(t / 2)}" name="R" id="{ids.path}"/>'
        f'<Fill name="F"><SolidColor colorValue="{color}" name="C" id="{ids.fill}"/></Fill></Shape>'
    )
    return xml, ids


def check(name, cx, cy, s, color, t=2.5):
    """A tick centred on (cx, cy), s wide."""
    a = (cx - s * 0.45, cy)
    b = (cx - s * 0.12, cy + s * 0.32)
    c = (cx + s * 0.48, cy - s * 0.34)
    x1, i1 = line(name + " a", *a, *b, color, t)
    x2, i2 = line(name + " b", *b, *c, color, t)
    return x1 + x2, [i1, i2]


def cross(name, cx, cy, s, color, t=2.5):
    h = s / 2
    x1, i1 = line(name + " a", cx - h, cy - h, cx + h, cy + h, color, t)
    x2, i2 = line(name + " b", cx - h, cy + h, cx + h, cy - h, color, t)
    return x1 + x2, [i1, i2]


def text(name, x, y, s, size, color, weight=400, w=None, align="left", opacity=1, lh=None, ls=0, runs=None):
    """A live text line in Outfit (the app's own font). `runs` = [(string, color, weight)] for
    mixed styles in one line; otherwise `s` in `color`/`weight`."""
    ids = Ids(text=nid(), style=nid(), fill=nid())
    sizing = f' width="{num(w)}" sizingValue="autoHeight" wrapValue="wrap"' if w else ' sizingValue="autoWidth"'
    al = f' alignValue="{align}"' if align != "left" else ""
    op = f' opacity="{num(opacity)}"' if opacity != 1 else ""
    lhs = f' lineHeight="{num(lh)}"' if lh else ""
    lss = f' letterSpacing="{num(ls)}"' if ls else ""
    esc = lambda v: v.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
    runs = runs or [(s, color, weight)]
    styles, vals = "", ""
    for i, (rs, rc, rw) in enumerate(runs):
        sid, fid = (ids.style, ids.fill) if i == 0 else (nid(), nid())
        styles += (
            f'<TextStylePaint fontSize="{num(size)}" fontAssetId="{FONT_ID}" familyName="Outfit"{lhs}{lss} name="Style{i}" id="{sid}">'
            f'<TextStyleAxis tag="{WGHT}" axisValue="{rw}" name="wght"/>'
            f'<Fill name="F"><SolidColor colorValue="{rc}" name="C" id="{fid}"/></Fill>'
            f"</TextStylePaint>"
        )
        vals += f'<TextValueRun styleId="{sid}" text="{esc(rs)}" name="Run{i}"/>'
    xml = f'<Text name="{name}" x="{num(x)}" y="{num(y)}"{sizing}{al}{op} id="{ids.text}">{styles}{vals}</Text>'
    return xml, ids


def grad_rect(name, x, y, w, h, stops, r=0):
    """A rectangle with a left-to-right gradient; key `ids.path` width and `ids.grad` endX together."""
    ids = Ids(shape=nid(), path=nid(), grad=nid())
    st = "".join(f'<GradientStop colorValue="{c}" position="{num(p)}"/>' for p, c in stops)
    xml = (
        f'<Shape name="{name}" x="{num(x)}" y="{num(y)}" id="{ids.shape}">'
        f'<Rectangle width="{num(w)}" height="{num(h)}" originX="0" originY="0" cornerRadiusTL="{num(r)}" name="R" id="{ids.path}"/>'
        f'<Fill name="F"><LinearGradient startX="0" startY="0" endX="{num(w)}" endY="0" name="G" id="{ids.grad}">{st}</LinearGradient></Fill></Shape>'
    )
    return xml, ids


def group(name, children_back_to_front, x=0, y=0, opacity=1, scale=1):
    gid = nid()
    op = f' opacity="{num(opacity)}"' if opacity != 1 else ""
    sc = f' scaleX="{num(scale)}" scaleY="{num(scale)}"' if scale != 1 else ""
    body = "".join(reversed(children_back_to_front))  # RML draws the first sibling on top
    return f'<Node name="{name}" x="{num(x)}" y="{num(y)}"{op}{sc} id="{gid}">{body}</Node>', gid


# ---------------------------------------------------------------------------
# Animation
# ---------------------------------------------------------------------------


# Playback speed for every animation. Frames are authored at 60 fps; raising the fps plays the same
# keyframes faster, so rests, holds and transitions all shrink together (Oct 2026: tiles felt slow).
SPEED = 1.6


class Anim:
    def __init__(self, name, duration, loop=False):
        self.name, self.duration, self.loop, self.id = name, duration, loop, nid()
        self.keys = {}  # (object id, property, kind) -> {frame: (value, ease)}

    def key(self, oid, prop, frames, kind="Double", ease=OUT):
        """frames: [(frame, value)] or [(frame, value, ease)]; the ease shapes the segment that leaves the key."""
        track = self.keys.setdefault((oid, prop, kind), {})
        for f in frames:
            fr, v = f[0], f[1]
            track[fr] = (v, f[2] if len(f) > 2 else (ease if kind == "Double" else LINEAR))

    def tween(self, oid, prop, a, b, start, end, kind="Double", ease=OUT, hold_from=0):
        """Hold `a` from `hold_from`, ease to `b` between start and end."""
        frames = []
        if hold_from < start:
            frames.append((hold_from, a, HOLD))
        frames += [(start, a, ease if kind == "Double" else LINEAR), (end, b, HOLD)]
        self.key(oid, prop, frames, kind)

    def emit(self):
        objs = {}
        for (oid, prop, kind), track in self.keys.items():
            kfs = ""
            for fr, (v, ease) in sorted(track.items()):
                if isinstance(ease, tuple):
                    x1, y1, x2, y2 = ease
                    kfs += (
                        f'<KeyFrame{kind} value="{num(v)}" frame="{fr}" interpolationType="cubic">'
                        f'<CubicEaseInterpolator x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/></KeyFrame{kind}>'
                    )
                else:
                    kfs += f'<KeyFrame{kind} value="{num(v)}" frame="{fr}" interpolationType="{ease}"/>'
            objs.setdefault(oid, []).append(f'<KeyedProperty property="{prop}">{kfs}</KeyedProperty>')
        keyed = "".join(f'<KeyedObject objectId="{o}">{"".join(p)}</KeyedObject>' for o, p in objs.items())
        loop = ' loopValue="loop"' if self.loop else ""
        return f'<LinearAnimation{loop} fps="{round(60 * SPEED)}" duration="{self.duration}" name="{self.name}" id="{self.id}">{keyed}</LinearAnimation>'


# ---------------------------------------------------------------------------
# Artboard and state machine
# ---------------------------------------------------------------------------


class Board:
    def __init__(self, name, w, h, bg, at):
        self.name, self.w, self.h, self.at = name, w, h, at
        self.items = []
        self.anims = []
        self.inputs = []  # xml
        self.layers = []  # xml
        self.listeners = []  # xml
        bgxml, self.bg = rect("Background", 0, 0, w, h, fill=bg)
        self.items.append(bgxml)

    def add(self, *xmls):
        self.items.extend(xmls)

    def anim(self, name, duration, loop=False):
        a = Anim(name, duration, loop)
        self.anims.append(a)
        return a

    def number(self, name, value=0):
        i = nid()
        self.inputs.append(f'<StateMachineNumber name="{name}" value="{num(value)}" id="{i}"/>')
        return i

    def on(self, target, kind, input_id, value):
        self.listeners.append(
            f'<StateMachineListenerSingle targetId="{target}" listenerTypeValue="{kind}" name="{kind} {target}" id="{nid()}">'
            f'<ListenerNumberChange inputId="{input_id}" value="{num(value)}"/></StateMachineListenerSingle>'
        )

    def layer(self, name, states, start, transitions):
        """states: {key: anim}; transitions: [(from, to, input id or None, op, value, blend ms, exit pct)]."""
        sid = {k: nid() for k in states}
        out = {k: "" for k in states}
        for frm, to, inp, op, val, ms, exit_pct in transitions:
            cond = f'<TransitionNumberCondition inputId="{inp}" opValue="{op}" value="{num(val)}"/>' if inp else ""
            ex = f' enableExitTime="true" exitTimeIsPercetange="true" exitTime="{exit_pct}"' if exit_pct is not None else ""
            out[frm] += f'<StateTransition stateToId="{sid[to]}" duration="{ms}"{ex}>{cond}</StateTransition>'
        body = "".join(
            f'<AnimationState x="{200 + 180 * n}" y="{120 * (n % 2)}" animationId="{a.id}" id="{sid[k]}">{out[k]}</AnimationState>'
            for n, (k, a) in enumerate(states.items())
        )
        self.layers.append(
            f'<StateMachineLayer name="{name}" id="{nid()}">'
            f'<AnyState x="200" y="-160"/><ExitState x="560" y="-160"/>'
            f'<EntryState x="0" y="0"><StateTransition stateToId="{sid[start]}"/></EntryState>{body}</StateMachineLayer>'
        )

    def loop(self, anim):
        """A layer that just plays one looping animation forever."""
        self.layer("Loop", {"loop": anim}, "loop", [])

    def emit(self):
        art, sm, style = nid(), nid(), nid()
        body = "".join(reversed(self.items))
        return (
            f'<Artboard defaultStateMachineId="{sm}" clip="true" x="{self.at * 1100}" y="0" width="{self.w}" height="{self.h}" styleId="{style}" name="{self.name}" id="{art}">'
            f'<LayoutComponentStyle name="Artboard Style" id="{style}"/>'
            f"{body}"
            f'<StateMachine name="Tile" id="{sm}">{"".join(self.inputs)}{"".join(self.layers)}{"".join(self.listeners)}</StateMachine>'
            f'{"".join(a.emit() for a in self.anims)}'
            "</Artboard>"
        )
