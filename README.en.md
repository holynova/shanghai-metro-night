<p align="right"><a href="README.md">中文</a></p>

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="Metro Night — Shanghai first and last trains">
</p>

<p align="center">
  <a href="https://xiaosang.cc/shanghai-metro-night/">▶ Try Online (Shanghai)</a>
  ·
  <a href="https://xiaosang.cc/shanghai-metro-night/?city=beijing">▶ Beijing Subway</a>
  ·
  <a href="https://xiaosang.cc/shanghai-metro-night/?city=guangzhou">▶ Guangzhou Metro</a>
  ·
  <a href="https://github.com/holynova/shanghai-metro-night">GitHub Repository</a>
  ·
  <a href="./UPDATE_PROMPT.md">AI Data Update Prompt</a>
</p>

**Shanghai, Beijing & Guangzhou Metro Night** is an interactive first/last-train time map covering **Shanghai Metro** (14 lines, 338 stations, 836 directed segments; collected `2026-11-16`), **Beijing Subway** (27 lines, 411 stations including 1 suspended station, 1,001 directed segments; collected `2026-12-22`), and **Guangzhou Metro** (23 lines including Guangfo & Foshan Line 2, 333 stations including 1 suspended station, 790 directed segments; collected `2026-12-25`). A full-screen schematic paired with a whisper-light capsule HUD and Canvas 2D wavefront animations shows at a glance whether you can still board in each direction at any minute of the day.

## Morning Opening & Evening Closing Demo

Select **Morning** or **Evening** and press play to watch service start or end across the network. Choose **Full Day** to explore any time on the same timeline.

<p align="center">
  <img src="./assets/demo-transitions.gif" width="100%" alt="Morning opening and evening closing transitions demo">
</p>

<p align="center">
  <a href="./assets/demo-transitions.mp4">Watch 1280×800 HD Demo Video (MP4)</a>
  ·
  <a href="./assets/guangzhou-original-60fps.mp4">Guangzhou morning and evening screen recording (1080×1920, 60 fps, 32.3 s)</a>
</p>

## Screenshots

<p align="center">
  <img src="./assets/readme/screenshot-desktop.png" width="100%" alt="Desktop dark mode: Shanghai schematic with whisper-pill HUD, station label toggle, and bottom-right zoom pill">
</p>

| Beijing Subway (27 lines · 411 stations) | Guangzhou playback and line log |
| --- | --- |
| ![Beijing Subway](./assets/screenshot-beijing.png) | ![Line log](./assets/screenshot-cinema.png) |

<p align="center">
  <img src="./assets/readme/screenshot-mobile.png" width="260" alt="Mobile compact capsule UI with morning/evening/full-day presets, label toggle, and pinch zoom">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="./assets/qr.png" width="150" alt="Scan to open Metro Night">
</p>

## Highlights

- **Shanghai, Beijing & Guangzhou official timetables and schematics**: covers loop lines, short-working termini, Shanghai Lines 2/10 Hongqiao extra trains, Beijing Capital Airport Express one-way loop, Guangzhou Line 11 loop & Line 12 east/west segments, and suspended station markers (Bajiaoyouleyuan & Airport South).
- **Smooth Canvas 2D wavefront sweep**: viewport-sized DPR Canvas animates opening trains sweeping along real curved tracks and closing trains receding from origin, paired with pixel-aligned vector SVG station markers and labels.
- **Whisper-pill HUD & station label toggle**: clutter-free frosted capsules on both desktop and mobile, one-tap station label show/hide (default on), and **Zen mode** (`Z`) for a pure map canvas.
- **Natural zoom & auto-fit**: auto-fits the full network on load and city switch; supports mobile two-finger pinch, trackpad pinch / `Ctrl+wheel`, double-click zoom, keyboard `+`/`-`/`0`, and the subtle `− Fit +` zoom capsule.
- **Timeline** — Select Morning, Evening or Full Day, then drag, play or pause. Return to Now restores the live clock.
- **Line log and scrolling captions** — The timeline’s 提示 button cycles from off to a right-side log, then scrolling captions, then off again. Route colours match the map. Switching keeps playback running.
- **Data freshness & copyable AI update prompt**: visible collection dates and a one-click prompt ([UPDATE_PROMPT.md](./UPDATE_PROMPT.md)) to refresh official timetables and schematics with AI.

## About the Data

- First/last times come from official Shanghai Metro, Beijing Subway, and Guangzhou Metro sources, archived under `sources/`, `sources/beijing/`, and `sources/guangzhou/`; Guangzhou schematic layout references Amap subway geometry (excluding temporary service disruptions).
- Gray only means no later boarding service in that direction at the selected minute — not that tracks are empty or transfers are guaranteed.
- An independent project, not affiliated with Shanghai Metro, Beijing Subway, or Guangzhou Metro. See `sources.html` for full provenance.

## Run Locally

Requires Node.js and Python 3:

```bash
pnpm test     # 53 tests, all passing
pnpm run build
pnpm run dev  # open http://localhost:5179 (?city=beijing / ?city=guangzhou)
```

## Architecture

Zero-framework vanilla ES modules + Canvas 2D route sweeps + SVG station labels:

```
dist/index.html        Entry: full-screen map + whisper-pill HUD
dist/app.mjs           Interaction state, pinch/wheel zoom, timeline playback, label toggle
dist/route-canvas.mjs  Viewport Canvas 2D route rendering & wavefront sweep
dist/cities.mjs        Shanghai / Beijing / Guangzhou city registry
dist/map-data.mjs      Shanghai 338 stations & 836 directed paths
dist/official-data.mjs Shanghai 14-line official timetables
dist/beijing-data.mjs  Beijing 27-line 411-station geometry & timetables
dist/guangzhou-data.mjs Guangzhou 23-line 333-station geometry & timetables
dist/schedule.mjs      Timetable, overnight extension, ring & short-working rules
dist/show-plan.mjs     Time ranges and line events
tests/                 53 automated tests
```
