"use client";

import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { Pause, Play } from "lucide-react";
import { Outfit } from "next/font/google";
import { useEffect, useId, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import "./showcase.css";

gsap.registerPlugin(useGSAP);

// The app's own typeface, for the figures that count and update in the scenes.
const outfit = Outfit({ subsets: ["latin"], weight: ["300", "400", "500"] });

/* ---- The scene format (written by rive/<project>-showcase/rml2scene.py) ---------------------- */

type Key = [number, number, string, [number, number, number, number]?];
type Track = { id: string; p: string; k: Key[] };
type Geom =
  | { kind: "rect"; id?: string; w: number; h: number; ox: number; oy: number; px: number; py: number; r: number[] }
  | { kind: "ellipse"; w: number; h: number; ox: number; oy: number }
  | { kind: "path"; d: string };
type Fill = string | { grad: string; x1: number; y1: number; x2: number; y2: number; stops: [number, string][] };
type Item =
  | { t: "g"; id?: string; x: number; y: number; r: number; op: number; clip?: string; kids: Item[] }
  | { t: "shape"; id?: string; x: number; y: number; op: number; geom: Geom; fill?: Fill; rule?: string }
  | { t: "image"; id?: string; asset: string; x: number; y: number; sx: number; sy: number }
  | { t: "text"; id?: string; x: number; y: number; op: number; w: number; align: string; runs: { s: string; size: number; weight: number; color: string; ls: number; lh: number }[] };
type Scene = {
  w: number;
  h: number;
  fps: number;
  duration: number;
  images: Record<string, { src: string; w: number; h: number }>;
  tree: Item[];
  clips: Record<string, { shape: string; chain: string[] }>;
  anims: { loop: Track[]; still: Track[] };
};

/* ---- Geometry and easing --------------------------------------------------------------------- */

function rectPath(g: Extract<Geom, { kind: "rect" }>, w = g.w, h = g.h) {
  const x = g.px - g.ox * w;
  const y = g.py - g.oy * h;
  const m = Math.max(0, Math.min(w, h) / 2);
  const [tl, tr, br, bl] = g.r.map((r) => Math.min(r, m));
  return (
    `M${x + tl},${y}H${x + w - tr}A${tr},${tr} 0 0 1 ${x + w},${y + tr}V${y + h - br}A${br},${br} 0 0 1 ${x + w - br},${y + h}` +
    `H${x + bl}A${bl},${bl} 0 0 1 ${x},${y + h - bl}V${y + tl}A${tl},${tl} 0 0 1 ${x + tl},${y}Z`
  );
}

// CSS-style cubic-bezier: y at x, by bisection on the curve's parameter.
function bezier([x1, y1, x2, y2]: number[], x: number) {
  let lo = 0;
  let hi = 1;
  for (let i = 0; i < 24; i++) {
    const s = (lo + hi) / 2;
    const bx = 3 * x1 * s * (1 - s) ** 2 + 3 * x2 * s * s * (1 - s) + s ** 3;
    if (bx < x) lo = s;
    else hi = s;
  }
  const s = (lo + hi) / 2;
  return 3 * y1 * s * (1 - s) ** 2 + 3 * y2 * s * s * (1 - s) + s ** 3;
}

// A track's value at a frame. A keyframe's interpolation shapes the segment that leaves it.
function valueAt(k: Key[], f: number) {
  if (f <= k[0][0]) return k[0][1];
  for (let i = 0; i < k.length - 1; i++) {
    const [f0, v0, kind, e] = k[i];
    const [f1, v1] = k[i + 1];
    if (f < f1) {
      if (kind === "hold" || f1 === f0) return v0;
      const u = (f - f0) / (f1 - f0);
      return v0 + (v1 - v0) * (kind === "cubic" && e ? bezier(e, u) : u);
    }
  }
  return k[k.length - 1][1];
}

// Outfit's vertical metrics (hhea, per em): text sits in its line box the way CSS sets it.
const ASC = 1.0;
const DESC = 0.26;

/* ---- Drawing ----------------------------------------------------------------------------------- */

function SvgItem({ it, uid, scene }: { it: Item; uid: string; scene: Scene }) {
  const ref = (id?: string) => (id ? { "data-id": id } : {});
  if (it.t === "g") {
    const inner = (
      <g {...ref(it.id)} transform={`translate(${it.x} ${it.y}) rotate(${(it.r * 180) / Math.PI})`} opacity={it.op}>
        {it.kids.map((c, i) => (
          <SvgItem key={i} it={c} uid={uid} scene={scene} />
        ))}
      </g>
    );
    return it.clip ? <g clipPath={`url(#${uid}-${it.clip})`}>{inner}</g> : inner;
  }
  if (it.t === "shape") {
    const g = it.geom;
    let fill = "none";
    let grad = null;
    if (typeof it.fill === "string") fill = it.fill;
    else if (it.fill) {
      const gid = `${uid}-${it.fill.grad}`;
      fill = `url(#${gid})`;
      grad = (
        <linearGradient id={gid} data-id={it.fill.grad} gradientUnits="userSpaceOnUse" x1={it.fill.x1} y1={it.fill.y1} x2={it.fill.x2} y2={it.fill.y2}>
          {it.fill.stops.map(([p, c]) => (
            <stop key={p} offset={p} stopColor={c} />
          ))}
        </linearGradient>
      );
    }
    const common = { ...ref(it.id), id: it.id ? `${uid}-${it.id}` : undefined, transform: `translate(${it.x} ${it.y})`, opacity: it.op, fill, fillRule: it.rule as "evenodd" | undefined };
    let el;
    if (g.kind === "rect") el = <path {...common} d={rectPath(g)} />;
    else if (g.kind === "ellipse") el = <ellipse {...common} cx={(0.5 - g.ox) * g.w} cy={(0.5 - g.oy) * g.h} rx={g.w / 2} ry={g.h / 2} />;
    else el = <path {...common} d={g.d} />;
    return grad ? (
      <>
        <defs>{grad}</defs>
        {el}
      </>
    ) : (
      el
    );
  }
  if (it.t === "image") {
    const a = scene.images[it.asset];
    return <image {...ref(it.id)} href={a.src} width={a.w} height={a.h} preserveAspectRatio="none" transform={`translate(${it.x} ${it.y}) scale(${it.sx} ${it.sy})`} />;
  }
  const lh = it.runs[0].lh > 0 ? it.runs[0].lh : it.runs[0].size * (ASC + DESC);
  const size = it.runs[0].size;
  const base = it.y + (lh - (ASC + DESC) * size) / 2 + ASC * size;
  const center = it.align === "center";
  return (
    <text {...ref(it.id)} x={center ? it.x + it.w / 2 : it.x} y={base} textAnchor={center ? "middle" : "start"} opacity={it.op}>
      {it.runs.map((r, i) => (
        <tspan key={i} fontSize={r.size} fontWeight={r.weight} fill={r.color} style={{ letterSpacing: `${r.ls}px` }}>
          {r.s}
        </tspan>
      ))}
    </text>
  );
}

/* ---- Playing ----------------------------------------------------------------------------------- */

type Obj = { el: Element; kind: string; s: Record<string, number>; item?: Item; geom?: Extract<Geom, { kind: "rect" }>; last?: string };

/** Find each animated object's element and its starting values, so a frame can be applied. */
function rig(svg: SVGSVGElement, scene: Scene, uid: string) {
  const items = new Map<string, Item>();
  const rects = new Map<string, { item: Item; geom: Extract<Geom, { kind: "rect" }> }>();
  const walk = (list: Item[]) =>
    list.forEach((it) => {
      if (it.id) items.set(it.id, it);
      if (it.t === "shape" && it.geom.kind === "rect" && it.geom.id) rects.set(it.geom.id, { item: it, geom: it.geom });
      if (it.t === "g") walk(it.kids);
    });
  walk(scene.tree);
  const objs = new Map<string, Obj>();
  const get = (id: string): Obj | undefined => {
    if (objs.has(id)) return objs.get(id);
    let o: Obj | undefined;
    const it = items.get(id);
    if (it) {
      const el = svg.querySelector(`[data-id="${id}"]`);
      if (!el) return undefined;
      const s: Record<string, number> = { opacity: "op" in it ? it.op : 1 };
      if (it.t === "g" || it.t === "shape" || it.t === "image") Object.assign(s, { x: it.x, y: it.y, rotation: it.t === "g" ? it.r : 0, scaleX: it.t === "image" ? it.sx : 1, scaleY: it.t === "image" ? it.sy : 1 });
      o = { el, kind: it.t, s, item: it };
    } else if (rects.has(id)) {
      const { item, geom } = rects.get(id)!;
      const el = svg.querySelector(`[data-id="${item.id}"]`);
      if (el) o = { el, kind: "rect", s: { width: geom.w, height: geom.h }, geom };
    } else {
      const el = svg.querySelector(`[data-id="${id}"]`);
      if (el && el.tagName === "linearGradient") o = { el, kind: "grad", s: {} };
    }
    if (o) objs.set(id, o);
    return o;
  };
  const clipUses = Object.entries(scene.clips)
    .filter(([, c]) => c.chain.length)
    .map(([cid, c]) => ({ el: svg.querySelector(`#${CSS.escape(`${uid}-${cid}`)} use`), chain: c.chain.map((n) => get(n)).filter(Boolean) as Obj[] }));

  const tf = (s: Record<string, number>) => `translate(${s.x} ${s.y}) rotate(${(s.rotation * 180) / Math.PI}) scale(${s.scaleX} ${s.scaleY})`;
  const set = (o: Obj, attr: string, v: string) => {
    if (o.el.getAttribute(attr) !== v) o.el.setAttribute(attr, v);
  };

  return (tracks: Track[], frame: number) => {
    const touched = new Set<Obj>();
    for (const tr of tracks) {
      const o = get(tr.id);
      if (!o) continue;
      o.s[tr.p] = valueAt(tr.k, frame);
      touched.add(o);
    }
    for (const o of touched) {
      if (o.kind === "rect" && o.geom) set(o, "d", rectPath(o.geom, o.s.width, o.s.height));
      else if (o.kind === "grad") {
        if (o.s.endX !== undefined) set(o, "x2", String(o.s.endX));
      } else {
        if ("x" in o.s) set(o, "transform", tf(o.s));
        set(o, "opacity", String(o.s.opacity));
      }
    }
    for (const c of clipUses) c.el?.setAttribute("transform", c.chain.map((o) => tf(o.s)).join(" "));
  };
}

/**
 * One tile of a case study showcase, played in the page: the real UI layers drawn as SVG from a
 * scene file and run by a GSAP timeline, with the same keyframes and eases as the Rive source in
 * rive/<project>-showcase. Sharp at any size, figures are live text, and there's no video.
 *
 * The poster (the loop's first frame) shows straight away. The scene loads when the reader
 * nears the tile and starts once half of it is on screen (or most of a short screen); off screen
 * it pauses and rewinds. Under reduced motion it holds the finished pose. A button pauses it.
 */
export function SceneTile({
  media,
  ratio,
  alt,
  tone = "light",
  start = 0.5,
}: {
  /** Path without extension: <media>.json (the scene) and <media>-poster.webp (its first frame). */
  media: string;
  ratio: string;
  alt: string;
  tone?: "light" | "deep" | "brand";
  start?: number;
}) {
  const uid = "s" + useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const src = `${media}.json`;
  const poster = `${media}-poster.webp`;
  const box = useRef<HTMLDivElement>(null);
  const svg = useRef<SVGSVGElement>(null);
  const tl = useRef<gsap.core.Timeline | null>(null);
  const [near, setNear] = useState(false);
  const [there, setThere] = useState(false);
  const [scene, setScene] = useState<Scene | null>(null);
  const [reduce, setReduce] = useState(false);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    const r = window.matchMedia("(prefers-reduced-motion: reduce)");
    const on = () => setReduce(r.matches);
    on();
    r.addEventListener("change", on);
    return () => r.removeEventListener("change", on);
  }, []);

  // Load a screen ahead; play once enough of the tile is on screen.
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const ahead = new IntersectionObserver(([e]) => e.isIntersecting && setNear(true), { rootMargin: "100% 0px" });
    const io = new IntersectionObserver(
      ([e]) => {
        if (!e.isIntersecting) setThere(false);
        else if (e.intersectionRatio >= start || e.intersectionRect.height >= window.innerHeight * 0.6) setThere(true);
      },
      { threshold: [0, 0.25, 0.5, 0.75, 1] },
    );
    ahead.observe(el);
    io.observe(el);
    return () => {
      ahead.disconnect();
      io.disconnect();
    };
  }, [start]);

  // The scene and every image it draws, decoded before it replaces the poster.
  useEffect(() => {
    if (!near || scene) return;
    let off = false;
    (async () => {
      const s: Scene = await (await fetch(src)).json();
      await Promise.all(
        Object.values(s.images).map((a) => {
          const im = new Image();
          im.src = a.src;
          return im.decode().catch(() => {});
        }),
      );
      if (!off) setScene(s);
    })();
    return () => {
      off = true;
    };
  }, [near, scene, src]);

  // Rig the drawn scene and build its timeline: GSAP runs the clock, each tick applies the
  // scene's keyframes at that frame.
  useGSAP(
    () => {
      if (!scene || !svg.current) return;
      const apply = rig(svg.current, scene, uid);
      if (reduce) {
        apply(scene.anims.still, 0);
        return;
      }
      const clock = { f: 0 };
      apply(scene.anims.loop, 0);
      const t = gsap.timeline({ paused: true, repeat: -1 });
      t.to(clock, { f: scene.duration, duration: scene.duration / scene.fps, ease: "none", onUpdate: () => apply(scene.anims.loop, clock.f) });
      tl.current = t;
      // In development, window.__scenes[media].seek(frame) holds a scene on one frame (for
      // comparing against the Rive renders in rive/<project>-showcase).
      if (process.env.NODE_ENV !== "production") {
        const w = window as unknown as { __scenes?: Record<string, { seek: (f: number) => void }> };
        w.__scenes = { ...w.__scenes, [media]: { seek: (f: number) => (t.pause(), apply(scene.anims.loop, f)) } };
      }
      return () => {
        t.kill();
        tl.current = null;
      };
    },
    { dependencies: [scene, reduce], scope: box },
  );

  useLayoutEffect(() => {
    const t = tl.current;
    if (!t) return;
    if (there && !paused) t.play();
    else {
      t.pause();
      if (!there) t.progress(0);
    }
  }, [there, paused, scene, reduce]);

  return (
    <div
      ref={box}
      className={`showcase-tile${tone === "light" ? "" : ` is-${tone}`}`}
      style={{ "--ratio": ratio } as CSSProperties}
      role="img"
      aria-label={alt}
    >
      {!scene && (
        // eslint-disable-next-line @next/next/no-img-element -- the scene's first frame, until it has loaded
        <img src={poster} alt="" className="showcase-media" />
      )}
      {scene && (
        <svg ref={svg} viewBox={`0 0 ${scene.w} ${scene.h}`} className={`showcase-media ${outfit.className}`} aria-hidden>
          <defs>
            {Object.entries(scene.clips).map(([cid, c]) => (
              <clipPath key={cid} id={`${uid}-${cid}`} clipPathUnits="userSpaceOnUse">
                <use href={`#${uid}-${c.shape}`} />
              </clipPath>
            ))}
          </defs>
          {scene.tree.map((it, i) => (
            <SvgItem key={i} it={it} uid={uid} scene={scene} />
          ))}
        </svg>
      )}
      {!reduce && (
        <button
          type="button"
          className="showcase-pause"
          onClick={() => setPaused(!paused)}
          aria-label={paused ? "Play the animation" : "Pause the animation"}
          aria-pressed={paused}
        >
          {paused ? <Play size={14} aria-hidden /> : <Pause size={14} aria-hidden />}
        </button>
      )}
    </div>
  );
}
