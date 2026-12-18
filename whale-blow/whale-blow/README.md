# 🐋 Whale: a pointillism whale rises, blows and dives

A glowing whale made of ~25,000 dots glides up out of the deep at night. It breaks the
surface and blows a V-shaped spout that drifts away as mist, then arches its back, lifts
its flukes high out of the water (dripping), and slides back down, leaving a column of bubbles.

Every frame is calculated: no images, no 3D models, no footage. **numpy** places and draws
the dots, **OpenCV** handles the sky/sea backdrop and glow, **pygame-ce** runs the live window,
and **ffmpeg** writes the MP4. It uses the same engine as the Sudarshan Chakra piece.

## 🎬 The performance

| Time | What happens |
|---|---|
| 0–4.5 s | Glides in from the left, deep under water, tail beating slowly |
| 4.5–9 s | Turns upward and rises towards the moonlit surface |
| 9–10.4 s | The head breaks the surface; white water where the body cuts the waterline |
| 9.5–11.2 s | **The blow**: a bushy V of spray that becomes drifting mist |
| 10.4–12 s | The head dips and the back rolls up into a hump |
| 12–14.5 s | **Fluke-up**: the tail rises and the whale rolls to show its flukes broadside, water streaming off them |
| 14.5–19 s | Slides under, flukes last; bubbles rise and pop at the surface |

---

## 🚀 Install

Requires Python 3.9+.

```bash
python -m pip install numpy opencv-python pygame-ce imageio-ffmpeg
```

## ▶️ Run

```bash
python main.py
```

| Key / Mouse | Action |
|---|---|
| **Left click** | Splash at the surface |
| **SPACE** | Replay from the start |
| **L** | Loop on/off |
| **+ / -** | Faster / slower |
| **T** | Theme: ocean → arctic → biolum → violet |
| **B** | Glow on/off |
| **P** | Pause |
| **S** | Screenshot → `screenshots/` |
| **R** | Recording start/stop → `recordings/` |
| **H** | HUD on/off |
| **F** | Fullscreen |
| **ESC / Q** | Quit |

## 🎬 Instagram Reel export

```bash
python main.py --export whale.mp4 --size 1080x1920 --seconds 20
```

About 1 minute at 1080×1920 (your machine may differ).

```
--size 1080x1920     output size (even numbers; 1920x1080 for landscape)
--theme biolum       ocean | arctic | biolum | violet
--speed 0.8          slower, more majestic (remember to raise --seconds)
--density 0.6        fewer dots, faster render
--seed 7             different stars, plankton and spray
--loop               repeat the performance
```

---

## 🧠 How it works

**The body.** The whale is a **spine** of length L, described by just three numbers: the head
position, the head's pitch, and a **bend** (how much the spine curls from head to tail).
The spine is built by walking backwards from the head, turning a little at every step.
A travelling wave makes the tail beat up and down. Around the spine is an elliptical
cross-section whose radius follows a whale profile (big head, tapering to the tail).

**The dots.** Skin dots live in `(s, θ)` coordinates: `s` along the body, `θ` around it. There are
also bright throat grooves on the belly, a ridge along the back, a small dorsal fin, two long
wing-like pectoral flippers with knobbly leading edges, and wide flukes with a serrated trailing edge.

**The performance.** `whale.py → KEYS` is a list of `(time, x, y, pitch, bend, wave)` keyframes
joined by a Catmull-Rom spline. A positive bend with the head pitched down gives the hump at the
surface. A steep head-down pitch puts the tail in the air. As the tail rises the flukes roll
(`fluke_roll`), so you see them broadside, the classic fluke-up silhouette.

**Light.** Each dot gets brighter towards the body's outline (rim light) and on its upper side
(moonlight from above). Under water it fades with depth, and above the surface it shines a little
brighter and whiter.

**The sea.** A backdrop (night sky, moon, water darkening with depth) plus slowly moving light
shafts. The surface is a band of dots on summed sine waves, with expanding ripple rings wherever the
whale breaks through and a glint path under the moon.

**Particles.** One pool handles everything wet:
- white water where the body cuts the waterline (more when it moves fast)
- the spout (two jets in a V plus slow mist)
- drips off the raised flukes
- bubbles that wobble upward and burst into tiny sprays at the top

## 📁 Structure

```
whale-blow/
├── main.py              CLI entry point
├── whalefx/
│   ├── config.py        settings
│   ├── palette.py       ocean colour themes + backdrops
│   ├── whale.py         body, fins, flukes, keyframed performance
│   ├── ocean.py         backdrop + light shafts, surface + ripples, particles, stars and plankton
│   ├── scene.py         white water, blow, drips, bubbles, lighting, compositing
│   ├── renderer.py      dot splatting, trails, bloom, colour lookup (from the Chakra engine)
│   ├── app.py           pygame window + video export
│   └── recorder.py      ffmpeg pipe (H.264 MP4)
└── tests/test_whale.py
```

## ✅ Tests

```bash
python -m pip install pytest
python -m pytest tests
```

These check that colours stay in the blue family, that the spine keeps its length, the story beats
(deep → surface → tail in the air → deep), that the blow sprays above the surface, that frames are
deterministic, and that replay resets.
