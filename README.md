# Art of Code & Prompt

A collection of **generative coding** and **creative coding** artworks built with Python.
Every frame is calculated by code: no video editors, no 3D software, no stock footage.
Each project renders straight to an Instagram-ready **1080×1920 MP4 Reel**.

## Projects

| Project | Art Form & Description | Tools | Status |
| :--- | :--- | :--- | :--- |
| [**`sudarshan-chakra/`**](./sudarshan-chakra) | **Pointillism (Stipple) Animation.** A fire-only colour palette (`saffron`, `gold`, `ember`, `solar`) Sudarshan Chakra rendered from ~30,000 dots per frame. Floating dust spirals in along a polar path to form a 10-part wheel (core, hub, inner rings, lotus petals, spokes + jewels, beaded ring, rim, 32 extruded saw-tooth blades, flame aura, and a counter-rotating halo), followed by spin physics, rising embers, tangential grinder sparks, bloom glow, and a climax flare. | Python 3.9+, NumPy, pygame-ce, imageio-ffmpeg (H.264 MP4) | Live |
| [**`shadow-blade/`**](./shadow-blade) | **Ink-Wash Stipple Character Animation.** An original hooded swordsman drawn in ~35,000 dots on misty paper (charcoal, paper white, maple orange). A 2D rig with **two-bone IK** arms and legs, a keyframed performance (head lift → sword draw → wind-up → rising cut → follow-through), a rust scarf and long coat that billow and lag behind his motion, and a blade that is hidden while inside the scabbard. The cut leaves a dotted **ink crescent** and **slices falling maple leaves in two**; the halves fly apart and crumble. Camera push-in, impact shake, drifting fog, and a quote that gathers from ink dust: *"When shadow / and blade unite, / no enemy stands."* | Python 3.9+, NumPy, OpenCV, Pillow, pygame-ce, imageio-ffmpeg | Ready |
| [**`cliff_temple/`**](./cliff_temple) | **Particle-Assemble Image Reel.** Turns any image into a four-act Reel: **(1)** ~230,000 glowing particles swirl in on curved Bézier paths and lock into the picture, building outward from a focus point; **(2)** the mosaic melts into the crisp image under a sweep of light; **(3)** the camera pans or zooms across it while sakura petals drift and the light source twinkles; **(4)** the picture dissolves into dust blown toward the light, ending on the opening frame so it **loops seamlessly**. Works in vertical (1080×1920) and full-screen landscape (1920×1080). | Python 3.9+, NumPy, OpenCV, Pillow, imageio-ffmpeg | Ready |
| [**`ascii-garden/`**](./ascii-garden) | **3D ASCII / Text Art.** A night garden where **everything is written in letters**: rose petals spell `rose`, tulips spell `tulip`, sunflowers ring `@ # %` seed discs with `sunflower` rays; plus lavender, marigold borders, daisies, jasmine and water lilies on a `~ -` pond. Stems are sentences climbing from the soil, the path is a sentence written on stones, and the sky is a sentence wrapped round the horizon with an `@ O o` moon. 3D points are projected into a character grid with a **z-buffer**, and the camera walks through the garden as it grows. | Python 3.9+, NumPy, OpenCV, Pillow, imageio-ffmpeg, DejaVu Sans Mono | Ready |
| [**`whale-blow/`**](./whale-blow) | **Pointillism Ocean Animation.** A luminous humpback-shaped whale of ~25,000 dots rises from the moonlit deep, breaks the surface, blows a **V-shaped spout** that drifts into mist, arches its back, then **lifts its flukes** high (rolling to show them broadside, water streaming off the serrated trailing edge) and dives, leaving a column of bubbles. A spine + profile body with throat grooves, wing-like flippers, rim and moon lighting, light shafts, a rippling surface with a moon glint, and one particle pool for white water, spray, mist, drips and bubbles. Themes: `ocean`, `arctic`, `biolum`, `violet`. | Python 3.9+, NumPy, OpenCV, pygame-ce, imageio-ffmpeg | Ready |
| [**`fishes-in-pond/`**](./fishes-in-pond) | **Procedural Realistic-Style Animation (Seamless Loop).** Five koi (**kohaku, showa, ogon, tancho, asagi**) seen from above in a sunlit pebble pond. Each skin texture is **warped onto a swimming spine** that follows its path by arc length, with a travelling S-wave, rounded shading, a wet back highlight, translucent paddling fins and a flowing tail. Moving **caustic light**, soft floor shadows, depth haze, refraction, ripple rings, lily pads with a water lily, drifting petals and sky glints. Every motion completes whole cycles in 20 s, so the last frame **equals the first, pixel for pixel**. | Python 3.9+, NumPy, OpenCV, Pillow, imageio-ffmpeg | Ready |
| [**`trishul/`**](./trishul) | **Pointillism 3D Divine Weapon (Divine Weapons, part 2).** Shiva's Trishul in ~125,000 dots: gold ash spirals in to forge the staff, then the classic head **grows out like molten gold**: a crescent base, two flame-shaped side prongs with outward-curling tips and inner barbs, a tall leaf spear and a ruby at the heart. The head is an **embossed plate** (bright rim, two engraved filigree lines, raised spine, beading, bevelled normals) lit by a key and rim light as it turns. A **damaru** is tied at the middle of the stick with red cloth: hide heads with gold rims, red lacing, three fluttering ribbons, a 50-bead **rudraksha mala** and swinging knockers. Then **lightning strikes the centre prong**: the ruby blazes as the third eye, a shockwave rolls out and the trishul spins once; afterwards the damaru rattles with sound rings, arcs crawl over the blades and blue embers rise. Themes: `swarna`, `kailash`, `neel`, `agni`. | Python 3.9+, NumPy, OpenCV, pygame-ce, imageio-ffmpeg | Ready |
| [**`mountain-day-and-night/`**](./mountain-day-and-night) | **Real-Time 3D Day-Night Cycle (WebGL).** One full day over a mountain lake in 48 s, looping forever: dawn glow, **sunrise behind snowy peaks**, a blue sky with drifting clouds and birds, golden hour, a red-gold **sunset**, dusk, then **night with stars, the Milky Way, a cratered moon and shooting stars**, fireflies and a cabin whose windows light up, and back to dawn. Everything is procedural and driven by one clock: noise-generated ridged mountains, a hand-written GLSL sky and cloud shader, a rippled **mirror lake** (real reflection), instanced pines, bloom, vignette and grain. The camera follows the sun by day and the moon by night. A 24-hour scrubber, speed, free look, a **9:16 Reel frame** and **Record a day** (saves a video). | three.js (r160), GLSL shaders, Reflector, EffectComposer + UnrealBloomPass, MediaRecorder | Live |

## Repository Structure

```text
Art-of-Code-and-Prompt/
├── sudarshan-chakra/       # Pointillism Sudarshan Chakra engine (Chitrakatha FX)
├── shadow-blade/           # Ink-wash stipple swordsman: IK rig, sword cut, cuttable leaves, quote
├── cliff_temple/           # Particle-assemble Reel of the cliff temple (works on any image)
├── ascii-garden/           # A walk through a 3D garden written in ASCII letters and sentences
├── whale-blow/             # Pointillism whale: rise, spout, fluke-up, dive
├── fishes-in-pond/         # Koi pond from above, procedural shading, seamless 20 s loop
├── trishul/                # Pointillism Trishul: gold head, damaru, ribbons, mala, lightning strike
├── mountain-day-and-night/ # three.js day-night cycle over a mountain lake (one HTML file)
└── README.md               # Repository overview & usage guide
```

## How to Use Projects in This Repository

### 1. Clone the Repository
```bash
git clone https://github.com/rajShekharjoshi/Art-of-Code-and-Prompt.git
cd Art-of-Code-and-Prompt
```

### 2. Install Everything at Once (optional)
Every Python project needs **Python 3.9+** (`mountain-day-and-night` only needs a browser). This single command covers all of them:
```bash
python -m pip install numpy opencv-python pillow pygame-ce imageio-ffmpeg pytest
```
*`imageio-ffmpeg` bundles its own ffmpeg, so nothing else needs installing. Each project's own requirements are listed below.*

Every project has tests: run `python -m pytest tests` inside its folder.

---

### 🔱 `sudarshan-chakra`

```bash
cd sudarshan-chakra
```

#### Required Packages
```bash
python -m pip install numpy pygame-ce imageio-ffmpeg
```

#### Commands
* **Interactive Window:**
  ```bash
  python main.py
  ```
* **Export MP4 Video (no window):**
  ```bash
  python main.py --export reel.mp4 --seconds 20 --size 1080x1920 --fps 30
  ```
* **Loop Reel with Custom Theme:**
  ```bash
  python main.py --export reel_loop.mp4 --seconds 35 --size 1080x1920 --fps 30 --loop --theme gold
  ```

#### Common CLI Options
`--size 1080x1920` (even width/height) · `--fps 30` · `--seconds 20` · `--seed 7` · `--theme saffron|gold|ember|solar` · `--time-scale 1.5` · `--density 1.0` · `--spokes 16` · `--teeth 32` · `--max-spin 2.4` · `--loop` · `--no-bloom` · `--fullscreen`

#### Interactive Controls
* **Left Click:** Flare + spark burst
* **Right-Drag:** Tilt the chakra in 3D
* **SPACE:** Reform from the start · **N:** New chakra (next seed) · **L:** Toggle loop mode
* **← / →:** Scrub timeline ±2 s · **+ / -:** Adjust formation speed
* **T:** Change theme · **A:** Auto orbit · **B:** Toggle glow · **P:** Pause · **H:** Toggle HUD
* **S:** Screenshot → `screenshots/` · **R:** Start/stop recording → `recordings/` · **F:** Fullscreen · **ESC / Q:** Quit

---

### 🗡️ `shadow-blade`

```bash
cd shadow-blade
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow pygame-ce imageio-ffmpeg
```

#### Commands
* **Interactive Window:**
  ```bash
  python main.py
  ```
* **Export MP4 Reel:**
  ```bash
  python main.py --export reel.mp4 --seconds 20 --size 1080x1920 --fps 30
  ```
* **Your Own Quote** (`|` = new line; the last line is drawn in rust red):
  ```bash
  python main.py --export reel.mp4 --size 1080x1920 --quote "Steel remembers|what the hand forgets."
  ```

#### Common CLI Options
`--size 1080x1920` · `--fps 30` · `--seconds 20` · `--seed 11` · `--quote "line one|line two"` (`""` = no quote) · `--font path.ttf` · `--leaves 70` · `--fog 1.0` · `--loop` · `--fullscreen`

#### Interactive Controls
* **Left Click:** Gust of wind (coat, scarf and leaves)
* **SPACE:** Replay · **L:** Toggle loop · **P:** Pause · **H:** Toggle HUD
* **S:** Screenshot → `screenshots/` · **R:** Start/stop recording → `recordings/` · **F:** Fullscreen · **ESC / Q:** Quit

*Choreography lives in `inkblade/choreo.py` as keyframes: edit `FRAMES` to give him new moves.*
*Quote font: Cardo (SIL Open Font License, bundled in `fonts/`).*

---

### ✨ `cliff_temple`

```bash
cd cliff_temple
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow imageio-ffmpeg
```

#### Commands
* **Vertical Reel (1080×1920):**
  ```bash
  python main.py examples/cliff_temple.jpg --export reel.mp4
  ```
* **Full-Screen Landscape (1920×1080, whole image, slow push-in):**
  ```bash
  python main.py examples/cliff_temple.jpg --export fullscreen.mp4 --size 1920x1080 --start 0.5 --end 0.5 --zoom 1.12 --focus 0.24,0.29
  ```
* **Preview One Frame as PNG:**
  ```bash
  python main.py examples/cliff_temple.jpg --preview 6.2
  ```
* **Your Own Image:**
  ```bash
  python main.py my_photo.jpg --export reel.mp4 --start 0.0 --end 1.0 --focus 0.5,0.4 --sun none
  ```

#### Common CLI Options
`--size 1080x1920` · `--fps 30` · `--step 3` (pixels per particle: 2 = denser, 4 = faster) · `--start 0.066` / `--end 1.0` (camera pan, 0 = left/top edge, 1 = right/bottom edge) · `--zoom 1.0` · `--focus x,y` (where assembly begins) · `--sun x,y` or `none` · `--petals 90` · `--quote "line one|line two"` · `--font path.ttf` · `--seed 3`

*Timeline: assemble 0–5.5 s → resolve 5.5–6.6 s → journey 6.6–12.4 s → dissolve 12.6–16.5 s (loops).*

> **Example image licence:** `examples/cliff_temple.jpg` is a downloaded stock image. Credit its creator
> as its licence requires (e.g. Freepik free images need attribution), or replace it with your own image
> before publishing this repository.

---

### 🌷 `ascii-garden`

```bash
cd ascii-garden
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow imageio-ffmpeg
```

#### Commands
* **Export MP4 Reel (26 s):**
  ```bash
  python main.py --export garden.mp4
  ```
* **Preview One Frame as PNG:**
  ```bash
  python main.py --preview 11.2
  ```
* **Make It Yours** (optional opening terminal line and closing quote; both are off by default):
  ```bash
  python main.py --export garden.mp4 \
      --command "$ python garden.py" \
      --quote "every flower here|is a sentence." \
      --path-text "walk slowly. every flower here was written in code"
  ```

#### Common CLI Options
`--size 1080x1920` (`1920x1080` for landscape) · `--fps 30` · `--cell 14x26` (character cell in pixels: `10x18` = finer detail, `18x32` = bolder letters) · `--quote "a|b"` · `--path-text "..."` · `--command "..."` · `--seed 21`

*Flower beds, pond and the camera walk (`KEYS`) live in `garden/world.py`; each flower's shape and the word it spells live in `garden/flowers.py`.*
*Font: DejaVu Sans Mono (free licence, bundled in `fonts/`).*

---

### 🐋 `whale-blow`

```bash
cd whale-blow
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pygame-ce imageio-ffmpeg
```

#### Commands
* **Interactive Window:**
  ```bash
  python main.py
  ```
* **Export MP4 Reel:**
  ```bash
  python main.py --export whale.mp4 --size 1080x1920 --seconds 20
  ```
* **Slower, Bioluminescent Version:**
  ```bash
  python main.py --export whale_biolum.mp4 --size 1080x1920 --seconds 25 --speed 0.8 --theme biolum
  ```

#### Common CLI Options
`--size 1080x1920` · `--fps 30` · `--seconds 20` · `--theme ocean|arctic|biolum|violet` · `--speed 1.0` · `--density 1.0` · `--seed 5` · `--loop` · `--no-bloom` · `--fullscreen`

#### Interactive Controls
* **Left Click:** Splash at the surface
* **SPACE:** Replay · **L:** Toggle loop · **+ / -:** Faster / slower
* **T:** Change theme · **B:** Toggle glow · **P:** Pause · **H:** Toggle HUD
* **S:** Screenshot → `screenshots/` · **R:** Start/stop recording → `recordings/` · **F:** Fullscreen · **ESC / Q:** Quit

*The performance is a list of `(time, x, y, pitch, bend, wave)` keyframes in `whalefx/whale.py` → `KEYS`.*

---

### 🐟 `fishes-in-pond`

```bash
cd fishes-in-pond
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow imageio-ffmpeg
```

#### Commands
* **Export the 20 s Seamless Loop:**
  ```bash
  python main.py --export koi.mp4
  ```
* **60 s Version (loop rendered once, written three times):**
  ```bash
  python main.py --export koi_60s.mp4 --loops 3
  ```
* **Preview One Frame as PNG:**
  ```bash
  python main.py --preview 9
  ```

#### Common CLI Options
`--size 1080x1920` (`1920x1080` for landscape) · `--fps 30` · `--fish 5` (1–5) · `--no-pads` (only water and fish) · `--loops 1` · `--seed 4` (different pebbles, koi patterns and petals)

*Swimming paths and depths live in `koipond/scene.py` → `SCHOOL`; swimming, skin warping and fins in `koipond/fish.py`; caustics, refraction and lily pads in `koipond/water.py`.*

---

### 🔱 `trishul`

```bash
cd trishul
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pygame-ce imageio-ffmpeg
```

#### Commands
* **Interactive Window:**
  ```bash
  python main.py
  ```
* **Export the Instagram Reel (1080×1920, 20 s):**
  ```bash
  python main.py --export trishul_reel.mp4 --size 1080x1920 --seconds 20
  ```
* **Silver Version, Twice as Fast:**
  ```bash
  python main.py --export trishul_fast.mp4 --size 1080x1920 --theme kailash --time-scale 2 --seconds 10
  ```

#### Common CLI Options
`--size 1080x1920` · `--fps 30` · `--seconds 20` · `--seed 11` · `--theme swarna|kailash|neel|agni` · `--time-scale 1.0` · `--density 1.0` (0.6 = faster) · `--arcs 5` · `--no-bloom` · `--fullscreen`

#### Interactive Controls
* **ENTER:** Replay from the ash · **L:** Another lightning strike (once formed) · **N:** New seed
* **← / →:** Turn the trishul · **Shift + →:** Skip 2 s · **T:** Change theme · **SPACE:** Pause
* **S:** Screenshot → `screenshots/` · **R:** Start/stop recording → `recordings/` · **H:** HUD · **F:** Fullscreen · **ESC:** Quit

*Timeline: ash 0–1.5 s → staff forms 1–5.6 s → head grows 5.8–9.4 s → damaru, ribbons and mala 8.6–11.8 s → charge 11–12.2 s → **strike 12.2 s** → awake from 14 s. The head outline lives in `trishulfx/head.py` (`OUTER`, `INNER_TOP`, `INNER_LOW`, `spear_polygon`).*

---

### 🌄 `mountain-day-and-night`

```bash
cd mountain-day-and-night
```

#### Required Packages
None: it is a single `index.html` that loads three.js from the jsDelivr CDN (internet needed on first load).

#### Commands
* **Open it:** double-click `index.html` (Chrome or Edge), or serve the folder if the page stays blank:
  ```bash
  npx serve .
  # or
  python -m http.server 8000      # then open http://localhost:8000
  ```

#### Controls
* **Time slider:** jump to any hour · **Play / Pause** (or **SPACE**) · **Speed:** 0.5× / 1× / 2× / 4×
* **Look around:** drag to orbit, scroll to zoom · **9:16 Reel:** exact 1080×1920 frame
* **Record a day:** captures one full sunrise-to-sunrise loop as a video (when the page offers saving)

*Tweak at the top of the script: `DAY = 48` (seconds per day), `KEYS` (sky colours for each sun height), `height()` (mountain shapes; the two `+=` lines are the big peaks).*

---

## Render Times (approximate, 1080×1920 at 30 fps)

| Project | Length | Render time* |
| :--- | :--- | :--- |
| `sudarshan-chakra` | 20–22 s | ~1 min |
| `shadow-blade` | 20 s | ~2 min |
| `cliff_temple` | 16.5 s | ~3 min |
| `ascii-garden` | 26 s | ~2–3 min |
| `whale-blow` | 20 s | ~1 min |
| `fishes-in-pond` | 20 s loop | ~4 min |
| `trishul` | 20 s | ~1–2 min |
| `mountain-day-and-night` | 48 s per day (real time) | records live in the browser |

\*Measured on a 2-core CPU with no GPU; most machines will be faster.

## Connect

Follow **Art of Code & Prompt** on Instagram for renders and generative coding drops.