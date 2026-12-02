# MoneyFlow case study

Page: `/case-studies/moneyflow`. Content: the `moneyflow` entry in `src/content/work.ts` (chapters).
Figma: https://www.figma.com/design/FZ3H0jS1cCkoRwF9utTfsW/Moneyflow-App?node-id=4209-2 (page "Moneyflow · v10 Flows").

## How it's built

- **Hero.** A Rive overview, `cover` in `rive/moneyflow-showcase/gen.py` (artboard "Cover", 4:3):
  one steady shot of a centred phone, no zoom, a hand tapping Home -> Safe to Spend (the gauge
  fills) -> 30-day forecast (the line draws, Review, Move transfer, toast) -> Pay tab -> Review
  payment -> Send -> Done -> Home. Screens slide in as groups clipped by the phone; a clip nested
  inside that one makes the renderer draw a moving group small, so screen layers there are bare images.
- **Photos.** Four product photos from the Figma page (left of the flows, "image 3" to "image 6"),
  1447 px wide at source. `public/images/work/moneyflow-v10-*.jpg`. The card cover is the open folding
  phone, widened to the site's lead-card frame (1216/620) by extending its backdrop at the sides, so the
  phone is never cropped. Originals in `assets/projects/moneyflow/covers/`.
- **Tiles.** Nine Rive tiles in `rive/moneyflow-showcase/` (the case-study-revamp kit's engine):
  `prep.py` turns the 3x Figma exports in `assets/projects/moneyflow/figma/` into WebP phones (2x) and
  cards (3x; the raw exports are git-ignored, 41 MB, so re-export from Figma on another machine); `gen.py` lays out and animates each tile; `sheet.sh` renders a contact sheet.
  The site plays them as SVG scenes run by GSAP (`public/showcase/moneyflow/<key>.json` plus the
  images they use and a `-poster.webp`), converted from the same RML by `rml2scene.py` (Round 4).
- **Site.** `src/components/showcase/scene-tile.tsx` (SceneTile) and `showcase.css`. The poster
  shows at once; the scene loads a screen ahead, plays when half the tile is on screen, pauses and
  rewinds when it leaves, and holds the "Still" pose under reduced motion. In development,
  `window.__scenes["/showcase/moneyflow/<key>"].seek(frame)` holds a scene on one frame, to compare
  with `./sheet.sh` renders.

## Building the tiles

```bash
cd rive/moneyflow-showcase
python3 prep.py
python3 gen.py              # all tiles, or name them: gen.py home pay
./sheet.sh tiles/pay Pay 0 120 240 360    # contact sheet from the Rive CLI (local, no login)
python3 rml2scene.py        # -> public/showcase/moneyflow/<key>.json + images
python3 render.py --posters # -> public/showcase/moneyflow/<key>-poster.webp
```

`python3 render.py [keys]` (without `--posters`) also writes MP4s to `video/` (git-ignored), for social
clips. Never `PUBLISH=1`: a free Rive Workspace stamps its splash screen into every `.riv`.

States the Figma file doesn't export on its own were made from the same layers: the gauge unlit,
the chart line hidden, the health bars empty, "Too risky" picked (chip style borrowed from
onboarding's selected chip), and the $50 amount on the Send screen (matching the review sheet).
Hiding layers inside auto-layout closes gaps, so the coach card without bars and the confirmation
without its check are painted out in `prep.py` instead.

## Round 1 (2 Dec 2026)

Full revamp from the v10 flows. The user then asked to replace the hero image with an overview
video in Rive: the Cover above (the iPhone photo moved to the first photo break). New copy (problem statement, then Home, Safe to Spend, Forecast,
Coach, Pay & Transfer, Grow), nine animated tiles, the four v10 photos as hero, breaks and cover.
The old entry is backed up in `docs/projects/backups/moneyflow-2026-11-work-entry.ts.txt`; its images
stay in `public/images/work/moneyflow-*.jpg`. Results figures are carried over from the old study.

## Round 2 (2 Dec 2026)

Rive CLI 1.9+ (now 1.12) writes a `.riv` only with `--publish`, which signs it to the logged-in
account's Workspace; a free Workspace puts the Rive splash screen (black, Rive logo) at the start of
every file, and older CLIs that wrote plain files with `--once` are refused by a minimum-version
check. So the tiles and the hero now ship as MP4 rendered from the same Rive source with the CLI's
own renderer, which is clean: `VIDEO=1 python3 gen.py` paints each tile's colour into its artboard,
`render.py` renders every frame at 60 fps (`--commands`, `fit contain`) and encodes H.264
(crf 20): 12 MB for all ten. The `.riv` files, `rive.wasm` and `@rive-app/react-canvas` are gone.
A paid Rive Workspace would bring `.riv` back (Cadet, about $108 a year, per Rive's docs).

## Round 3 (2 Dec 2026): GSAP trial

The Safe to Spend tile is rebuilt in the DOM with GSAP (`src/components/showcase/safe-to-spend-tile.tsx`)
as a trial against the videos: the screen's own layers (`public/images/work/moneyflow-gsap/`, 175 KB),
the lit arc revealed by a turning conic mask, the knob on an arm about the gauge's centre, and the
figure counting as live text in Outfit. Every layer is placed in the screen's points through `--pt`
(container units), so it stays sharp at any size. Same timing as the Rive tile; it starts in view,
rewinds when it leaves and shows the finished pose under reduced motion. `code: "safe-to-spend"` on the
tile in `work.ts` switches it on; the video files stay as the fallback.

## Round 4 (2 Dec 2026): GSAP

After a one-tile GSAP trial the user asked for every tile and the hero in GSAP. Instead of writing
each animation again, `rml2scene.py` converts each tile's RML into a JSON scene (layers, clips,
keyframes with their eases) and `SceneTile` draws it as SVG and plays it with a GSAP timeline, so the
web version is frame-for-frame the Rive source (checked tile by tile with `seek` against `sheet.sh`).
2.4 MB for all ten (the MP4s were 12 MB), sharp at any size, live Outfit text, 60 fps. The MP4s and
the hand-built Safe to Spend component are gone.
