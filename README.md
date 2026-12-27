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
| [**`om/`**](./om) | **Pointillism Sun Medallion (Divine series, part 3).** A sacred **ॐ** (set in Noto Sans Devanagari Black, the true letterform) inside a sun ring of **24 curling flame tongues**, drawn in ~165,000 dots. Ash swirls into the ring, the flames **ignite and grow outward**, and the Om is **written in light** left to right, with the chandrabindu forming last. The medallion resonates (sound rings, trembling) and then **awakens**: the bindu blazes, a shockwave rolls out, god rays burst and it spins once. Afterwards the sun wheel turns, flames flicker, embers rise and the Om **pulses with every chant**. Every shape is an **embossed plate** from OpenCV distance fields (rim, engraved filigree, raised spines, bevel lighting), with a 60-bead ring and a lotus mandala behind. Themes: `surya`, `chandra`, `neel`, `agni`. | Python 3.9+, NumPy, OpenCV, Pillow, pygame-ce, imageio-ffmpeg | Ready |
| [**`ascii-solarsystem/`**](./ascii-solarsystem) | **Ray-Traced ASCII Art.** The whole solar system written in **coloured characters**: one ray per character (120 × 120 grid) picks a symbol from a 69-step density ramp. The Sun boils with granulation, sunspots and a corona; Earth has continents, clouds, polar ice, **city lights on its night side** and the Moon; Jupiter has its bands, the **Great Red Spot** and four Galilean moons; Saturn's rings show the **Cassini gap** and the planet's shadow; Uranus spins on its side. Plus a 3,200-rock asteroid belt, a comet whose tail points away from the Sun, orbit lines, stars and the Milky Way. An 8-shot camera tour follows each planet from its lit side while a terminal panel types out **real facts**. Themes: `color`, `phosphor`, `amber`. | Python 3.9+, NumPy, OpenCV, Pillow, pygame-ce, imageio-ffmpeg, DejaVu Sans Mono | Ready |
| [**`floating-temple-island/`**](./floating-temple-island) | **Cinematic 3D Scene (WebGL).** A Hindu temple on a sky island: a curved shikhara with kalash and a fluttering saffron flag, a pillared porch with a glowing doorway, a stepped plinth ringed by **15 flickering diyas**, trees, a pond and a stream that pours off the rim as a **2,600-drop waterfall**, hanging roots, clouds, orbiting rocks, birds and fireflies. **Four times of day** (dawn, day, sunset, night with stars and moon) blend through one clock; soft shadows follow the sun or moon. Three camera modes: **Cinematic** (a 9-shot tour through every practical angle: fly-in, low angle, detail, push-in, tilt-up, bird's-eye, orbit, silhouette, wide reveal), **Orbit** and **Free look**. A 9:16 Reel frame, in-browser recording, and a frame-perfect `?film` mode for rendering MP4s. | three.js (r160), ES modules, OrbitControls, PCF soft shadows, MediaRecorder | Ready |
| [**`shri-yantra/`**](./shri-yantra) | **Sacred-Geometry Dot Art (Divine series, part 4).** The **Shri Yantra** built from its **exact geometry** (the published five-parameter construction: nine interlocking triangles, four upward and five downward, meeting in triple points) and drawn in evenly spaced dots of cool light. A pen of light draws the triangles from the bindu outward, the chambers fill with colour in a wave, the **8-petal and 16-petal lotuses** unfold, the **trivritta** sweeps round and the **bhupura** is drawn from its four gates. Lines are bead chains and fills sit on a **hexagonal lattice** with a clear margin, so **no dot ever overlaps another**; the yantra stays square-on so the bhupura is a true square. Then it breathes: light waves ripple from the bindu, the **marma points** twinkle, the lotus rings counter-rotate and श्री यन्त्र appears. Themes: `aurora`, `ocean`, `lotus`, `emerald`. | Python 3.9+, NumPy, OpenCV, Pillow, pygame-ce, imageio-ffmpeg | Ready |
| [**`ascii-chess-immortal-game/`**](./ascii-chess-immortal-game) | **ASCII Chess Animation (Chess, part 1).** **The Immortal Game** (Anderssen vs Kieseritzky, London 1851) played move by move in **coloured characters** on a 120 × 120 grid. The checkered board sweeps in (blue hatching on dark squares, dots on light), hand-drawn **9 × 5 ASCII pieces** drop into place, and all **45 moves** are played: pieces slide and lift, the last move is highlighted, **captured pieces burst into characters**, checks flash on the king and the move list types itself. It ends on a big **CHECKMATE** banner: White sacrifices both rooks, a bishop and the queen and mates with three minor pieces (23. Be7#). Every move is **verified by python-chess**. Themes: `color`, `phosphor`, `amber`. | Python 3.9+, NumPy, OpenCV, Pillow, python-chess, pygame-ce, imageio-ffmpeg, DejaVu fonts | Ready |
| [**`ascii-chess-champions/`**](./ascii-chess-champions) | **ASCII Honour Cards (Chess, part 2).** All **19 undisputed World Chess Champions**, from **#1 Wilhelm Steinitz (1886)** to **#19 Javokhir Sindarov (2026)**, in coloured characters. A "WORLD CHAMPIONS" title opens it, then each card **decodes in from scrambled glyphs**: a king emblem, the champion's number, the name in **big ASCII letters** (typeset with a real font, then turned into `#`, `*`, `.`), full name, country, every reign, and a **1886–2026 timeline** that highlights that reign. It ends with a **roll call** of all nineteen and a note on the 1993–2006 split title. Themes: `color`, `phosphor`, `amber`. | Python 3.9+, NumPy, OpenCV, Pillow, pygame-ce, imageio-ffmpeg, DejaVu fonts | Ready |
| [**`ascii-image-generator/`**](./ascii-image-generator) | **Image → ASCII Art Tool.** Turns **any picture into coloured ASCII art**, saved as a PNG at the **same size**, with the **same background colour** and **image colours**. It finds the background from the border (transparent PNGs stay transparent), picks **subject mode** (plain backgrounds kept exactly) or **photo mode** (ink from brightness) automatically, and chooses each character by its **measured ink coverage**. Extras: outlines drawn with `/ \ \| -`, word-fill with your own text, 7 character sets, presets. **`python main.py` opens an interface in your browser** with a live preview and exports to **PNG, TXT, animated GIF** (Reveal / Decode / Shimmer / Rain) and **512 × 512 stickers** (PNG / WebP, die-cut with a white border). Files go straight into your Downloads folder. | Python 3.9+, NumPy, OpenCV, Pillow; HTML/JS interface with gifenc | Ready |
| [**`samudra-manthan/`**](./samudra-manthan) | **ASCII Mythology Film.** The **Churning of the Ocean** from the Puranas, told in coloured ASCII on a 135 × 137 character grid. **Mount Mandara** rises from the sea, **Kurma** the tortoise holds it, **Vasuki** coils round it while the **Devas** (gold) and **Asuras** (red) pull, a whirlpool turns the ocean to **milk**, **Halahala** rises and is drawn into Shiva's blue light, then the treasures take their places in the sky (**Chandra**, **Kaustubha**, **Kalpavriksha**, **Lakshmi** on a lotus) before the **Amrit kalash** rises in golden rays. Scenery is built from mathematical fields (wave phase, spiral arms, ridge angles) with depth layering; readable captions are drawn in a larger character layer placed above Instagram's caption area. | Python 3.9+, NumPy, OpenCV, Pillow, pygame-ce, imageio-ffmpeg, DejaVu fonts | Ready |
| [**`shiva-line-art/`**](./shiva-line-art) | **Animated Line Art.** Turns a picture into a **detailed ink line drawing** (CLAHE contrast, bilateral smoothing, **XDoG** ink filter, speck removal) and animates it as **941 gold pen strokes that bloom outward from the third eye**. Each stroke is a traced skeleton path that reveals the real ink line beneath it, so every detail and line weight is kept. At the end the painting's colours glow in under the lines with the title **HAR HAR MAHADEV**, then it fades for a clean loop. Also saves three stills (black-on-white paper, gold on dark, colour). Works with any image via `--image`. | Python 3.9+, NumPy, OpenCV, Pillow, scikit-image, cairocffi, imageio-ffmpeg | Ready |
| [**`brahma-kamal/`**](./brahma-kamal) | **3D Glyph-Particle Bloom (Seamless Loop).** The night-blooming **Brahma Kamal** drawn with **43,449 glowing text characters in real 3D**. At midnight over a moonlit pond, an amber bud on a long curved stem lifts its head and **blooms**: 18 amber sepals fold back, **three layers of white petals (14, 12, 10) spring open** one after another on damped springs, 70 gold-tipped stamens fan out and the 9-ray stigma opens. Every character knows its petal and position, so the petals truly unfold in 3D. Moonlight on each surface normal picks the character (`.:-=+*o%#@`); fireflies, rising fragrance glints and a pond reflection, then the flower closes so the Reel loops. | Python 3.9+, NumPy, OpenCV, Pillow, imageio-ffmpeg, DejaVu fonts | Ready |
| [**`city-snowfall/`**](./city-snowfall) | **Procedural Night Scene (Seamless Loop).** Snow over a city at night: a winter-blue sky with a hazy moon, **three layers of buildings** with warm lit windows and snow on the rooftops, fog between the layers, and street lamps whose light cones warm the flakes drifting through them. Snow falls at **three depths** (fine distant flakes, mid flakes, big soft flakes past the lens). Every flake travels a whole number of screen heights per loop and the windows switch on the same cycle, so the 15 s Reel **loops seamlessly**. | Python 3.9+, NumPy, OpenCV, imageio-ffmpeg | Ready |
| [**`mayura-peacock/`**](./mayura-peacock) | **Glyph-Particle Morph (Loop).** **43,366 text characters** gather from drifting gold dust into a peacock whose tail **springs open into a fan of ~100 feathers** with real eyespots (navy `@`, teal `O`, green `o`, gold `*`, copper `+`) and barbs drawn as direction strokes (`- \ \| /`). A shimmer rolls across the eyes, the feathers rattle, then everything **swirls into a vortex and reforms as a lotus** on still water, matched particle to particle by angle. Iridescent cobalt-to-teal body, crest, a long reflection and the title. | Python 3.9+, NumPy, OpenCV, Pillow, imageio-ffmpeg, DejaVu fonts | Ready |
| [**`vasuki-naag/`**](./vasuki-naag) | **3D Surfel Particle Formation.** **Vasuki, King of the Nagas**, a pearl-white serpent with **seven crowned cobra hoods**, built as a full 3D model of **~2 million surface particles** and rendered by a small **C engine** (OpenMP). Golden dust swirls through a dark temple and gathers grain by grain: tail → coils → trunk → central hood → six side hoods → jewelled collars → crowns → eyes. Then the **awakening**: all hoods flare, the heads rear up, sparks fly and an aureole blazes. Overlapping scales, belly plates, head shields, gold filigree, ruby/emerald/pearl crowns, ambient occlusion, soft shadows, a **mirror reflection** in the polished floor, swaying heads, **forked tongues that flick**, light sweeps, and a synthesised score (drone, heartbeat, conch, serpent hiss, bells). Ends on **वासुकि · Vasuki, King of the Nagas**. | Python 3.9+, NumPy, SciPy, OpenCV, Pillow, gcc (C + OpenMP), ffmpeg | Ready |

## Repository Structure

```text
Art-of-Code-and-Prompt/
├── sudarshan-chakra/         # Pointillism Sudarshan Chakra engine (Chitrakatha FX)
├── shadow-blade/             # Ink-wash stipple swordsman: IK rig, sword cut, cuttable leaves, quote
├── cliff_temple/             # Particle-assemble Reel of the cliff temple (works on any image)
├── ascii-garden/             # A walk through a 3D garden written in ASCII letters and sentences
├── whale-blow/               # Pointillism whale: rise, spout, fluke-up, dive
├── fishes-in-pond/           # Koi pond from above, procedural shading, seamless 20 s loop
├── trishul/                  # Pointillism Trishul: gold head, damaru, ribbons, mala, lightning strike
├── mountain-day-and-night/   # three.js day-night cycle over a mountain lake (one HTML file)
├── om/                       # Pointillism Om sun medallion: written in light, awakening, chant pulses
├── ascii-solarsystem/        # Ray-traced solar system in coloured ASCII characters, 8-shot tour
├── floating-temple-island/   # three.js temple on a sky island: 4 times of day, cinematic shot list
├── shri-yantra/              # Exact-geometry Shri Yantra in evenly spaced dots of cool light
├── ascii-chess-immortal-game/  # The Immortal Game (1851), all 45 moves in coloured ASCII
├── ascii-chess-champions/    # All 19 World Chess Champions as ASCII honour cards
├── ascii-image-generator/    # Any image -> coloured ASCII art (PNG / GIF / sticker), with a browser interface
├── samudra-manthan/          # The Churning of the Ocean, told in coloured ASCII
├── shiva-line-art/           # Detailed line art drawn by pen strokes blooming from the third eye
├── brahma-kamal/             # Brahma Kamal blooming at midnight, 43k glowing characters in 3D
├── city-snowfall/            # Snow over a city at night, three depths of flakes, seamless loop
├── mayura-peacock/           # Glyph peacock: fan opens, shimmers, swirls into a lotus
├── vasuki-naag/              # Seven-hooded Vasuki from ~2M particles, C surfel renderer, with sound
└── README.md                 # Repository overview & usage guide
```

## How to Use Projects in This Repository

### 1. Clone the Repository
```bash
git clone https://github.com/rajShekharjoshi/Art-of-Code-and-Prompt.git
cd Art-of-Code-and-Prompt
```

### 2. Install Everything at Once (optional)
Every Python project needs **Python 3.9+** (`mountain-day-and-night` and `floating-temple-island` only need a browser). This single command covers all of them:
```bash
python -m pip install numpy scipy opencv-python pillow pygame-ce imageio-ffmpeg chess scikit-image cairocffi pytest
```
*`imageio-ffmpeg` bundles its own ffmpeg, so nothing else needs installing, except for `vasuki-naag`, which also needs **gcc** and **ffmpeg** on your PATH (see its section). Each project's own requirements are listed below.*

Every project except `city-snowfall` has tests: run `python -m pytest tests` inside its folder.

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

### ॐ `om`

```bash
cd om
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow pygame-ce imageio-ffmpeg
```
*The Om font (Noto Sans Devanagari Black, SIL Open Font License) is bundled in `fonts/`.*

#### Commands
* **Interactive Window:**
  ```bash
  python main.py
  ```
* **Export the Instagram Reel (1080×1920, 22 s):**
  ```bash
  python main.py --export om_reel.mp4 --size 1080x1920 --seconds 22
  ```
* **Silver Moon Version:**
  ```bash
  python main.py --export om_chandra.mp4 --size 1080x1920 --seconds 22 --theme chandra
  ```

#### Common CLI Options
`--size 1080x1920` · `--fps 30` · `--seconds 22` · `--seed 11` · `--theme surya|chandra|neel|agni` · `--time-scale 1.0` · `--density 1.0` (0.6 = faster) · `--chant 1.6` (seconds between Om pulses) · `--no-bloom` · `--fullscreen`

#### Interactive Controls
* **ENTER:** Replay from the ash · **A:** Awaken again (once formed) · **N:** New seed
* **← / →:** Turn the medallion · **Shift + →:** Skip 2 s · **T:** Change theme · **SPACE:** Pause
* **S:** Screenshot → `screenshots/` · **R:** Start/stop recording → `recordings/` · **H:** HUD · **F:** Fullscreen · **ESC:** Quit

*Timeline: ash 0–1.5 s → ring forms 1–4.6 s → flames grow 4.2–7.6 s → Om written 6.4–10 s → chandrabindu 9.8–11 s → resonance 11–12.2 s → **awakening 12.2 s** → alive from 14 s. The artwork (glyph, ring, flame shape, number of flames) lives in `omfx/plate.py`.*

---

### 🪐 `ascii-solarsystem`

```bash
cd ascii-solarsystem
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
* **Export the Instagram Reel (1080×1920, one full 36 s tour):**
  ```bash
  python main.py --export solar_reel.mp4 --size 1080x1920
  ```
* **Green Terminal Version:**
  ```bash
  python main.py --export solar_green.mp4 --size 1080x1920 --theme phosphor
  ```

#### Common CLI Options
`--size 1080x1920` (= 120 × 120 characters) · `--fps 30` · `--seconds` (default one tour) · `--theme color|phosphor|amber` · `--glow 0.55` (0 = pure text) · `--orbit-speed 1.0` · `--time-scale 1.0` · `--no-hud` · `--seed 7` · `--fullscreen`

#### Interactive Controls
* **SPACE:** Pause · **ENTER:** Restart the tour · **← / →:** Skip back / forward 3 s
* **T:** Theme (colour → phosphor → amber) · **H:** HUD on/off · **S:** Screenshot · **R:** Record · **F:** Fullscreen · **ESC:** Quit

*Tour: whole system → inner planets → Earth and the Moon → Mars → Jupiter and its moons → Saturn and its rings → the ice giants → pull-back. Shots are in `solar/camera.py`; planets, surfaces and facts in `solar/bodies.py`. Distances and sizes are squeezed to fit, but order, colours, relative speeds, tilts and the facts are real.*

---

### 🛕 `floating-temple-island`

```bash
cd floating-temple-island
```

#### Required Packages
None: it runs in the browser and loads three.js from the jsDelivr CDN (internet needed on first load). It uses ES modules, so **serve the folder** instead of double-clicking:

#### Commands
* **Open it:**
  ```bash
  npx serve .
  # or
  python -m http.server 8000      # then open http://localhost:8000
  ```
* **Render a frame-perfect MP4:** open `index.html?film`; the page exposes `window.film.render(t)` (returns the exact frame at time `t` as a JPEG), which a headless browser can call at 30 fps and pipe to ffmpeg.

#### Controls
* **Camera:** `Cinematic` / `Orbit` / `Free look` (keys **1 2 3**); in Free look drag to rotate, scroll to zoom, right-drag to pan
* **Time of day:** `Dawn` · `Day` · `Sunset` · `Night` · `Cycle` (lets the day pass)
* **Pause** (**SPACE**) · **9:16 Reel** (exact 1080×1920 frame) · **Record Reel** (films the cinematic tour and saves it)

*Cinematic tour (36 s): fly-in through clouds (day) → beneath the island → waterfall → push-in to the door (golden hour) → tilt-up the shikhara (sunset) → bird's-eye (dusk) → orbit (night) → silhouette (dawn) → wide reveal (morning). Edit the shots in `js/cinema.js` and the looks in `js/time.js`.*

---

### 🔯 `shri-yantra`

```bash
cd shri-yantra
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow pygame-ce imageio-ffmpeg
```
*The title font (Noto Sans Devanagari, SIL Open Font License) and DejaVu Sans are bundled in `fonts/`.*

#### Commands
* **Interactive Window:**
  ```bash
  python main.py
  ```
* **Export the Instagram Reel (1080×1920, 26 s):**
  ```bash
  python main.py --export shri_yantra.mp4 --size 1080x1920
  ```
* **Lotus (blush and lilac) Version:**
  ```bash
  python main.py --export shri_yantra_lotus.mp4 --size 1080x1920 --theme lotus
  ```

#### Common CLI Options
`--size 1080x1920` (default 540x960) · `--fps 30` · `--seconds 26` · `--theme aurora|ocean|lotus|emerald` · `--glow 0.6` (0 = none) · `--time-scale 1.0` (2 = twice as fast, use `--seconds 13`) · `--no-title` · `--fullscreen`

#### Interactive Controls
* **SPACE:** Pause · **ENTER:** Replay from the bindu · **← / →:** Skip back / forward 2 s
* **T:** Next theme · **H:** Title on/off · **R:** Start/stop recording · **S:** Screenshot · **F:** Fullscreen · **ESC:** Quit

*Timeline: bindu 0–2 s → nine triangles drawn 2–7 s → chambers fill 7–9.6 s → circle, 8-petal lotus, beads, 16-petal lotus 9.4–14 s → trivritta 13.6–15.2 s → bhupura from its four gates 14.6–17 s → alive from 17 s. The construction is in `yantra/geometry.py` (A = 0.63295, B = 0.22896, C = 0.13113, D = 0.44115, E = 0.68517 on a unit circle); the tests check that no dots overlap and that the bhupura is symmetric and square on screen.*

---

### ♟️ `ascii-chess-immortal-game`

```bash
cd ascii-chess-immortal-game
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow chess pygame-ce imageio-ffmpeg
```
*DejaVu fonts are bundled in `fonts/`.*

#### Commands
* **Interactive Window:**
  ```bash
  python main.py
  ```
* **Export the Instagram Reel (1080×1920, ~35 s):**
  ```bash
  python main.py --export immortal_game.mp4 --size 1080x1920
  ```
* **Green Terminal Version:**
  ```bash
  python main.py --export immortal_green.mp4 --size 1080x1920 --theme phosphor
  ```

#### Common CLI Options
`--size 1080x1920` (= 120 × 120 characters) · `--fps 30` · `--seconds` (default the whole game) · `--theme color|phosphor|amber` · `--glow 0.5` · `--ply-time 0.62` (seconds per move) · `--fullscreen`

#### Interactive Controls
* **SPACE:** Pause · **ENTER:** Restart · **← / →:** Skip back / forward 3 s
* **T:** Theme (colour → phosphor → amber) · **S:** Screenshot · **R:** Record · **F:** Fullscreen · **ESC:** Quit

*Timeline: title and board 0–3.4 s → 45 moves at 0.62 s each (to ~31.3 s) → CHECKMATE banner to ~35 s. The moves are in `chessart/film.py` (`IMMORTAL`), the piece sprites in `chessart/pieces.py`; the tests replay the game with python-chess and check it ends in mate (1-0).*

---

### 👑 `ascii-chess-champions`

```bash
cd ascii-chess-champions
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow chess pygame-ce imageio-ffmpeg
```
*DejaVu fonts are bundled in `fonts/`.*

#### Commands
* **Interactive Window:**
  ```bash
  python main.py
  ```
* **Export the Instagram Reel (1080×1920, ~57 s):**
  ```bash
  python main.py --export world_champions.mp4 --size 1080x1920
  ```
* **Amber CRT Version:**
  ```bash
  python main.py --export champions_amber.mp4 --size 1080x1920 --theme amber
  ```

#### Common CLI Options
`--size 1080x1920` (= 120 × 120 characters) · `--fps 30` · `--seconds` (default the whole film) · `--theme color|phosphor|amber` · `--glow 0.5` · `--card-time 2.5` (seconds per champion) · `--fullscreen`

#### Interactive Controls
* **SPACE:** Pause · **ENTER:** Restart · **← / →:** Skip back / forward 3 s
* **T:** Theme (colour → phosphor → amber) · **S:** Screenshot · **R:** Record · **F:** Fullscreen · **ESC:** Quit

*Timeline: "WORLD CHAMPIONS" title 0–2.2 s → 19 cards at 2.5 s each (to ~49.7 s) → roll call to ~57 s. The champions (number, name, country, reigns) are in `chessart/champions.py`: add a line there when the title changes hands.*

---

### 🔤 `ascii-image-generator`

```bash
cd ascii-image-generator
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow
```
*DejaVu Sans Mono is bundled in `fonts/`; the GIF encoder (gifenc, MIT) is bundled in `web/`.*

#### Commands
* **Open the Interface (browser, served from your own computer):**
  ```bash
  python main.py
  ```
  Choose, drop or paste an image, adjust it with a live preview, then **Save PNG / .txt / GIF / sticker**. Files go to your **Downloads** folder. Press **Ctrl+C** in the terminal to stop.
* **Convert Directly (no interface):**
  ```bash
  python main.py photo.jpg                          # -> photo_ascii.png next to it
  python main.py logo.png --edges --cols 200        # more detail, outlines
  python main.py art.png --text "OM NAMAH SHIVAYA "  # fill with your own words
  python main.py images/ -o out/ --txt              # a whole folder, plus .txt copies
  python main.py --pick                             # choose images in a file window
  ```

#### Common CLI Options
`--cols 150` · `--charset detailed|standard|minimal|blocks|binary|dots|letters|"your chars"` · `--text "..."` · `--color color|mono|gray` · `--fg #33ff66` · `--bg auto|transparent|#101820` · `--mode auto|subject|photo` · `--edges` · `--under 0.2` · `--fill 0.3` · `--gamma 0.8` · `--boost 1.15` · `--scale` · `--txt`

*Stickers: on iPhone (iOS 17+), open the PNG in Photos, touch and hold, and tap **Add Sticker**. WhatsApp adds stickers in packs of 3+ through a sticker-maker app (use the WebP files). Telegram: send the WebP to the @Stickers bot.*

---

### 🌊 `samudra-manthan`

```bash
cd samudra-manthan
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
* **Export the Instagram Reel (1080×1920, ~47 s):**
  ```bash
  python main.py --export samudra_manthan.mp4
  ```
* **Green Terminal Version:**
  ```bash
  python main.py --export manthan_green.mp4 --theme phosphor
  ```

#### Common CLI Options
`--size 1080x1920` (= 135 × 137 characters) · `--fps 30` · `--theme color|phosphor|amber` · `--glow 0.55` · `--seconds` · `--fullscreen`

#### Interactive Controls
* **SPACE:** Pause · **ENTER:** Restart · **← / →:** Skip 3 s · **T:** Theme · **R:** Record · **S:** Screenshot · **F:** Fullscreen · **ESC:** Quit

*Timeline: title 0–4.6 s → Mandara rises 4.2–9 s → Kurma 8.6–12 s → Vasuki, Devas and Asuras 11.6–16 s → the churning, the ocean turns to milk 15.4–21 s → Halahala 21–27 s → Chandra, Kaustubha, Kalpavriksha, Lakshmi 27–38 s → Amrit kalash and the AMRIT title 38.6–47 s.*

---

### 🔱 `shiva-line-art`

```bash
cd shiva-line-art
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow scikit-image cairocffi imageio-ffmpeg
```

#### Commands
* **Export the Instagram Reel (1080×1920, ~18 s):**
  ```bash
  python main.py --export shiva_line_art.mp4
  ```
* **Save the Line Art as Images:**
  ```bash
  python main.py --stills      # line_art_paper.png, line_art_gold.png, line_art_colour.png
  ```
* **Use Your Own Image:**
  ```bash
  python main.py --image your_picture.png --export my_reel.mp4
  ```

#### Common CLI Options
`--image shiva.png` · `--size 1080x1920` · `--fps 30` · `--export FILE.mp4` · `--stills`

*Higher-resolution source images give finer lines. Pipeline: upscale → CLAHE → bilateral filter → XDoG ink → speck removal → skeleton → traced strokes → timed reveal from the third eye.*

---

### 🌸 `brahma-kamal`

```bash
cd brahma-kamal
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow imageio-ffmpeg
```

#### Commands
* **Export the Instagram Reel (1080×1920, 22 s, loops):**
  ```bash
  python main.py --export brahma_kamal.mp4
  ```
* **Save a Still at Full Bloom:**
  ```bash
  python main.py --still 12.5      # brahma_kamal_still.png
  ```

#### Common CLI Options
`--size 1080x1920` · `--fps 30` · `--export FILE.mp4` · `--still SECONDS`

*How it works: each character stores its petal layer, petal and position on the petal; every frame the 3D flower is rebuilt from each layer's opening angle (damped springs: overshoot, then settle), viewed by a slowly turning perspective camera and lit by the moon. Brightness picks the character, petal edges use stroke characters, and glyphs are splatted additively with `np.bincount`.*

---

### ❄️ `city-snowfall`

```bash
cd city-snowfall
```

#### Required Packages
```bash
python -m pip install numpy opencv-python imageio-ffmpeg
```

#### Commands
* **Export the Instagram Reel (1080×1920, 15 s, seamless loop):**
  ```bash
  python snowfall.py --export city_snowfall.mp4
  ```
* **Save One Frame:**
  ```bash
  python snowfall.py --still snowfall.png
  ```

#### Common CLI Options
`--export FILE.mp4` · `--still FILE.png`

*Why it loops: every flake travels a whole number of screen heights in 15 s, and the few windows that switch on and off follow the same cycle, so the last frame leads straight into the first.*

---

### 🦚 `mayura-peacock`

```bash
cd mayura-peacock
```

#### Required Packages
```bash
python -m pip install numpy opencv-python pillow imageio-ffmpeg
```

#### Commands
* **Export the Instagram Reel (1080×1920, 20 s, loops):**
  ```bash
  python main.py --export mayura.mp4
  ```
* **Save a Still with the Fan Fully Open:**
  ```bash
  python main.py --still 10.5      # mayura_still.png
  ```

#### Common CLI Options
`--size 1080x1920` · `--fps 30` · `--export FILE.mp4` · `--still SECONDS`

*Timeline: gold dust gathers into the peacock (body first, then outward) → the tail springs open, middle feathers first → shimmer across the eyespots and a feather rattle → vortex → the lotus forms on still water. The peacock and the lotus use the same number of particles, mapped one to one by angle.*

---

### 🐍 `vasuki-naag`

```bash
cd vasuki-naag
```

#### Required Packages
```bash
python -m pip install -r requirements.txt      # numpy, scipy, opencv-python, pillow, pytest
```
Also needs **gcc** (the renderer `vasuki/surfel.c` is compiled automatically on first run) and **ffmpeg** on your PATH.
* Linux / macOS: `gcc` and `ffmpeg` from your package manager (or Xcode command-line tools).
* Windows: install **MinGW-w64** for `gcc` and add **ffmpeg** to PATH, or use **WSL**.

#### Commands
* **Export the Instagram Reel with Sound (1080×1920, 32 s):**
  ```bash
  python main.py                                # -> out/vasuki_naag_reel.mp4
  ```
* **Save Stills:**
  ```bash
  python main.py --still 14.7 20 24             # out/still_14.70.png, ...
  ```
* **Quick Half-Size Preview of a Section:**
  ```bash
  python main.py --scale 0.5 --preview 10 16
  ```

#### Common CLI Options
`--out FILE.mp4` · `--still SECONDS ...` · `--preview START END` · `--scale 0.5` · `--fps 30` · `--crf 16` · `--silent`

*Timeline: dust in the dark temple 0–2 s → tail and coils 2–6 s → trunk, central hood, then six side hoods 6–11 s → collars, crowns and eyes 11–13.9 s → **awakening** at 14.3 s (hoods flare, sparks, conch) → alive: swaying heads, tongue flicks, light sweeps, camera push-in 15–26 s → title 26.6–32 s.*

*Pipeline: `geometry.py` samples every part evenly by arc length → `patterns.py` bakes scales, plates, shields and gold into normals and colours → `bake.py` computes ambient occlusion and soft shadows once → `surfel.c` animates, lights and splats the particles (depth pass, then Gaussian blending on the visible surface) → `scene.py` adds the ray-cast temple, floor reflection, sparks, bloom and title → `audio.py` writes the score.*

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
| `om` | 22 s | ~1–2 min |
| `ascii-solarsystem` | 36 s | ~1.5 min |
| `floating-temple-island` | 36 s tour (real time) | records live in the browser, or ~7 min frame by frame with `?film` |
| `shri-yantra` | 26 s | ~4–5 min |
| `ascii-chess-immortal-game` | ~35 s | ~1 min |
| `ascii-chess-champions` | ~57 s | ~1.5 min |
| `ascii-image-generator` | still image / GIF | instant / a few seconds |
| `samudra-manthan` | ~47 s | ~1.5–2 min |
| `shiva-line-art` | ~18 s | ~45 s |
| `brahma-kamal` | 22 s loop | ~2.5 min |
| `city-snowfall` | 15 s loop | ~5 min |
| `mayura-peacock` | 20 s loop | ~1.5 min |
| `vasuki-naag` | 32 s (with sound) | ~20 min |

\*Measured on a 2-core CPU with no GPU; most machines will be faster.

## Connect

Follow **Art of Code & Prompt** on Instagram for renders and generative coding drops.