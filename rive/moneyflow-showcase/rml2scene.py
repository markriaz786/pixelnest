#!/usr/bin/env python3
"""Turn each tile's RML (tiles/<key>/scene.rml, written by gen.py) into a JSON scene the site
draws as SVG and plays with GSAP (src/components/showcase/scene-tile.tsx). Same layers, same
keyframes and eases as the Rive build, with no Rive runtime and no Rive splash screen.

    python3 gen.py              # writes tiles/<key>/scene.rml
    python3 rml2scene.py [keys] # -> public/showcase/<project>/<key>.json and the images they use

What the scene holds:
  w, h, fps, duration          the artboard and the loop (frames at fps)
  images                       asset id -> {src, w, h}
  tree                         drawing order back to front (SVG order); each item:
     {t: "g", id, x, y, r, op, clip?, kids}       a Node (rotation in radians)
     {t: "shape", id, x, y, op, geom, fill?, rule?}   geom: rect | ellipse | path
     {t: "image", id, asset, x, y, sx, sy}
     {t: "text", id, x, y, op, w, align, runs: [{s, size, weight, color, ls, lh}]}
  clips                        clip id -> {shape: shape id, chain: [node ids between]}
  anims.loop / anims.still     [{id, p, k: [[frame, value, kind, [x1, y1, x2, y2]?], ...]}]

RML conventions it relies on: the first child draws on top (so children are reversed), a
ClippingShape clips its node's whole subtree to a shape elsewhere in the tree, a keyframe's
interpolation shapes the segment that leaves it.
"""
import json
import math
import os
import shutil
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.basename(HERE).removesuffix("-showcase")  # rive/<project>-showcase
OUT = os.path.join(HERE, "..", "..", "public", "showcase", PROJECT)
WEB = f"/showcase/{PROJECT}"
MAN = json.load(open(os.path.join(HERE, "img", "manifest.json")))


def f(el, k, d=0.0):
    v = el.attrib.get(k)
    return float(v) if v is not None else d


def color(argb):
    a = int(argb[0:2], 16) / 255
    return f"rgba({int(argb[2:4], 16)},{int(argb[4:6], 16)},{int(argb[6:8], 16)},{a:.3f})"


def path_d(pp):
    """A PointsPath's vertices as SVG path data (cubic handles from rotation + distance)."""
    pts = []
    for v in pp:
        x, y = f(v, "x"), f(v, "y")
        if v.tag == "CubicDetachedVertex":
            ir, idist, orr, od = f(v, "inRotation"), f(v, "inDistance"), f(v, "outRotation"), f(v, "outDistance")
            pts.append((x, y, (x + math.cos(ir) * idist, y + math.sin(ir) * idist), (x + math.cos(orr) * od, y + math.sin(orr) * od)))
        else:
            pts.append((x, y, (x, y), (x, y)))
    if not pts:
        return ""
    d = f"M{pts[0][0]:.2f},{pts[0][1]:.2f}"
    n = len(pts)
    closed = pp.attrib.get("isClosed", "true") != "false"
    for i in range(1, n + (1 if closed else 0)):
        a, b = pts[i - 1], pts[i % n]
        d += f"C{a[3][0]:.2f},{a[3][1]:.2f} {b[2][0]:.2f},{b[2][1]:.2f} {b[0]:.2f},{b[1]:.2f}"
    return d + ("Z" if closed else "")


def convert(key):
    root = ET.parse(os.path.join(HERE, "tiles", key, "scene.rml")).getroot()
    art = root.find("Artboard")
    assets = {a.attrib["id"]: os.path.splitext(os.path.basename(a.attrib["file"]))[0] for a in root.iter("ImageAsset")}
    parent = {}
    for p in art.iter():
        for c in p:
            parent[c] = p
    byid = {el.attrib["id"]: el for el in art.iter() if "id" in el.attrib}
    images, clips, used = {}, {}, set()

    def kids(el):
        # RML draws the first child on top; SVG draws the last on top.
        out = []
        for c in reversed(list(el)):
            item = node(c)
            if item:
                out.append(item)
        return out

    def node(el):
        tag = el.tag
        if tag == "Node":
            g = {"t": "g", "id": el.attrib.get("id"), "x": f(el, "x"), "y": f(el, "y"), "r": f(el, "rotation"), "op": f(el, "opacity", 1)}
            cs = el.find("ClippingShape")
            if cs is not None:
                src = byid[cs.attrib["sourceId"]]
                # the nodes between this node's parent and the source shape (their transforms move the clip)
                chain, p = [], parent[src]
                while p is not parent[el]:
                    chain.append(p.attrib.get("id"))
                    p = parent[p]
                cid = f"c{len(clips)}"
                clips[cid] = {"shape": src.attrib["id"], "chain": list(reversed(chain))}
                g["clip"] = cid
            g["kids"] = kids(el)
            return g
        if tag == "Shape":
            s = {"t": "shape", "id": el.attrib.get("id"), "x": f(el, "x"), "y": f(el, "y"), "op": f(el, "opacity", 1)}
            rect, ell, pps = el.find("Rectangle"), el.find("Ellipse"), el.findall("PointsPath")
            if rect is not None:
                link = rect.attrib.get("linkCornerRadius", "true") != "false"
                tl = f(rect, "cornerRadiusTL")
                rs = [tl, tl, tl, tl] if link else [tl, f(rect, "cornerRadiusTR"), f(rect, "cornerRadiusBR"), f(rect, "cornerRadiusBL")]
                s["geom"] = {"kind": "rect", "id": rect.attrib.get("id"), "w": f(rect, "width"), "h": f(rect, "height"),
                             "ox": f(rect, "originX", 0.5), "oy": f(rect, "originY", 0.5), "px": f(rect, "x"), "py": f(rect, "y"), "r": rs}
            elif ell is not None:
                s["geom"] = {"kind": "ellipse", "w": f(ell, "width"), "h": f(ell, "height"), "ox": f(ell, "originX", 0.5), "oy": f(ell, "originY", 0.5)}
            elif pps:
                s["geom"] = {"kind": "path", "d": "".join(path_d(pp) for pp in pps)}
            else:
                return None
            fill = el.find("Fill")
            if fill is not None:
                sc, lg = fill.find("SolidColor"), fill.find("LinearGradient")
                if sc is not None:
                    s["fill"] = color(sc.attrib["colorValue"])
                elif lg is not None:
                    s["fill"] = {"grad": lg.attrib["id"], "x1": f(lg, "startX"), "y1": f(lg, "startY"), "x2": f(lg, "endX"), "y2": f(lg, "endY"),
                                 "stops": [[f(st, "position"), color(st.attrib["colorValue"])] for st in lg.findall("GradientStop")]}
                if fill.attrib.get("fillRule") == "evenOdd":
                    s["rule"] = "evenodd"
            return s
        if tag == "Image":
            name = assets[el.attrib["assetId"]]
            used.add(name)
            images[el.attrib["assetId"]] = {"src": f"{WEB}/{name}.webp", "w": MAN[name]["w"], "h": MAN[name]["h"]}
            return {"t": "image", "id": el.attrib.get("id"), "asset": el.attrib["assetId"], "x": f(el, "x"), "y": f(el, "y"), "sx": f(el, "scaleX", 1), "sy": f(el, "scaleY", 1)}
        if tag == "Text":
            styles = {sp.attrib["id"]: sp for sp in el.findall("TextStylePaint")}
            runs = []
            for run in el.findall("TextValueRun"):
                sp = styles[run.attrib["styleId"]]
                ax = sp.find("TextStyleAxis")
                runs.append({"s": run.attrib["text"], "size": f(sp, "fontSize"), "weight": f(ax, "axisValue", 400) if ax is not None else 400,
                             "color": color(sp.find("Fill/SolidColor").attrib["colorValue"]), "ls": f(sp, "letterSpacing"), "lh": f(sp, "lineHeight", -1)})
            return {"t": "text", "id": el.attrib.get("id"), "x": f(el, "x"), "y": f(el, "y"), "op": f(el, "opacity", 1),
                    "w": f(el, "width"), "align": el.attrib.get("alignValue", "left"), "runs": runs}
        return None

    tree = kids(art)
    anims = {}
    for la in art.findall("LinearAnimation"):
        tracks = []
        for ko in la.findall("KeyedObject"):
            for kp in ko.findall("KeyedProperty"):
                ks = []
                for kf in kp.findall("KeyFrameDouble"):
                    e = kf.find("CubicEaseInterpolator")
                    k = [int(kf.attrib["frame"]), float(kf.attrib["value"]), kf.attrib.get("interpolationType", "linear")]
                    if e is not None:
                        k.append([float(e.attrib[c]) for c in ("x1", "y1", "x2", "y2")])
                    ks.append(k)
                tracks.append({"id": ko.attrib["objectId"], "p": kp.attrib["property"], "k": ks})
        anims[la.attrib["name"].lower()] = {"fps": float(la.attrib["fps"]), "duration": int(la.attrib["duration"]), "tracks": tracks}
    loop = anims["loop"]
    scene = {"w": f(art, "width"), "h": f(art, "height"), "fps": loop["fps"], "duration": loop["duration"],
             "images": images, "tree": tree, "clips": clips, "anims": {"loop": loop["tracks"], "still": anims["still"]["tracks"]}}
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{key}.json")
    json.dump(scene, open(path, "w"), separators=(",", ":"))
    for name in used:
        shutil.copyfile(os.path.join(HERE, "img", name + ".webp"), os.path.join(OUT, name + ".webp"))
    print(f"{key}: {os.path.getsize(path) // 1024} KB json, {len(used)} images, {len(clips)} clips, {len(loop['tracks'])} tracks")


if __name__ == "__main__":
    keys = sys.argv[1:] or sorted(k for k in os.listdir(os.path.join(HERE, "tiles")) if os.path.exists(os.path.join(HERE, "tiles", k, "scene.rml")))
    for k in keys:
        convert(k)
