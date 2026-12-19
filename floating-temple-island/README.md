# 🛕 Floating Temple Island

A temple on an island adrift in the sky, built with **three.js**. A waterfall pours off the
edge into the void, clouds and broken rocks circle below, birds cross by day, and at night
oil lamps glow around the plinth while stars, the moon and fireflies come out. Watch the
**cinematic tour** (nine shots through a full day), or pick a time of day and look around yourself.

Part of **Art of Code & Prompt**.

---

## ✨ Features

| Feature | Details |
|---|---|
| **The island** | Upside-down rock cone with layered strata and hanging roots, grass top, flowers, trees, a pond and a stream. |
| **The temple** | Stepped plinth, front steps, sanctum with a glowing doorway, four pillars, a curved 8-sided shikhara with rings, kalash and a fluttering saffron flag. |
| **Waterfall** | 2,600 droplets pour from the stream off the rim and fall away below the island. |
| **4 times of day** | `Dawn`, `Day`, `Sunset`, `Night`, plus `Cycle` to blend through them all. The sky, fog, sun or moon, light colour and direction, and shadows all change together. |
| **Night** | 15 diyas (oil lamps) with flickering flames and glow, a lit doorway, stars, the moon and fireflies. |
| **Life** | Birds flapping across by day, drifting clouds, a sea of cloud below, orbiting rocks, a gently bobbing island. |
| **3 camera modes** | `Cinematic` (the shot list), `Orbit` (auto circle), `Free look` (drag, zoom, pan with OrbitControls). |
| **Reel tools** | `9:16 Reel` gives an exact 1080×1920 frame. `Record Reel` films the cinematic tour and saves the video. |

## 🎬 The cinematic shot list (36 s)

| # | Shot | Angle | Time of day |
|---|---|---|---|
| 1 | Fly in through the clouds | Establishing drone fly-in | Day |
| 2 | Beneath the island | Low angle looking up | Day |
| 3 | Waterfall off the edge | Detail, tilting down with the water | Day |
| 4 | Push in to the temple door | Slow dolly push-in | Golden hour (lamps lighting) |
| 5 | Tilt up the shikhara to the flag | Tilt-up | Sunset |
| 6 | Bird's-eye view | Top-down, rotating | Late sunset |
| 7 | Night: lamps, stars and moon | Orbit | Night |
| 8 | Dawn breaks behind the island | Profile / silhouette | Dawn |
| 9 | Wide reveal | Pull-back | Morning |

Edit the list in `js/cinema.js`: each shot has a duration, a time-of-day range, a field of view,
and either a straight camera move (`pos`, `look`) or an orbit (`orbit: {a, r, y}`).

---

## 🚀 Run it

It uses ES modules, so serve the folder instead of double-clicking `index.html`:

```bash
cd floating-temple-island
npx serve .
# or
python -m http.server 8000        # then open http://localhost:8000
```

three.js r160 loads from the jsDelivr CDN, so you need internet on first load.

### Controls

| Control | Action |
|---|---|
| `Cinematic` / `Orbit` / `Free look` (keys `1` `2` `3`) | Camera mode |
| `Dawn` `Day` `Sunset` `Night` | Jump to a time of day (switches to Orbit) |
| `Cycle` | Let the day pass on its own |
| `Pause` (`Space`) | Freeze everything |
| `9:16 Reel` | Exact 1080×1920 vertical frame |
| `Record Reel` | Films the whole cinematic tour and saves it (`.mp4` or `.webm` depending on the browser) |
| Free look | Drag to rotate · scroll to zoom · right-drag to pan |

### Render a perfect MP4 (frame by frame)

Open `index.html?film` and the page exposes `window.film`:
`film.duration` (seconds), `film.shots`, and `film.render(t)`, which draws the exact frame at
time `t` and returns it as a JPEG data URL. A headless browser (Playwright, Puppeteer) can call
it for every frame at 30 fps and pipe the images to ffmpeg. That gives a smooth video with no
dropped frames, however slow the machine.

## 🗂 Structure

```
floating-temple-island/
├── index.html      page, controls, import map
├── css/style.css   layout and the glass control bar
└── js/
    ├── main.js     renderer, camera modes, time controls, Reel frame, recording, film API
    ├── world.js    sky shader, lights, island, temple, lamps, trees, waterfall, clouds, rocks, birds, fireflies
    ├── time.js     the four time-of-day presets and the blend between them
    └── cinema.js   the cinematic shot list and camera sampler
```

## 🧠 How it works

* **One clock, one look**: `time.js` holds four presets (sky colours, fog, hemisphere and sun or moon
  light, exposure, lamps, stars). A single number from 0 to 4 blends between them, and `world.update()`
  applies the result to everything.
* **Sky**: a large inside-out sphere with one shader for the gradient, sun disc and glow, moon and twinkling stars.
* **Shadows**: the directional light follows the sun or moon direction, with soft PCF shadows.
* **Deterministic**: every random choice comes from a seeded generator, so the island and the video are identical every time.
