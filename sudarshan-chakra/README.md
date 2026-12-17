# 🔥 Sudarshan Chakra: Pointillism Fire Wheel (Chitrakatha FX)

A **stipple (pointillism) Sudarshan Chakra** built in Python. Golden dust drifts across the
screen, then **spirals in** to form the chakra: the core ignites, the rings draw themselves,
the lotus petals bloom, the spokes grow outward, and finally **32 saw-tooth blades extrude**
from the rim. The wheel spins up, a flame aura catches fire, **grinder sparks fly off the
blades**, and when it is complete it **flares** with a big burst. Everything uses only
saffron, gold and fire shades.

The whole engine runs on **numpy** (about 30,000 dots per frame), **pygame-ce** draws the window,
and it exports **MP4** directly for Reels.

---

## ✨ Features

| Feature | Details |
|---|---|
| **Fire-only colour system** | 4 themes (`saffron`, `gold`, `ember`, `solar`). Every colour keeps `R ≥ G ≥ B`, and a test checks it. |
| **Dust → chakra formation** | Dots start as dust spread across the screen and follow a spiral path into place. |
| **10-part chakra** | Core, hub, inner rings, lotus petals, spokes + jewels, beaded ring, rim, saw blades, flame aura, counter-rotating halo. |
| **24-second formation timeline** | `--time-scale 1.5` = fully formed in 16 s. |
| **Spin physics** | Spin speed rises with formation. Flames trail behind the spin, and trails turn into motion streaks. |
| **Grinder sparks** | Sparks fly off the blade tips tangentially, then fall under gravity and cool from white-hot to orange. |
| **Rising embers** | Rise slowly from the flame aura. |
| **Climax flare** | When fully formed: a pulse plus a 360-spark burst. |
| **Loop mode** | Form → spin → dissolve → reform. |
| **Interactive** | Click = flare, right-drag = 3D tilt, timeline scrub. |
| **Record / Export** | Live `R` to record, or render a 1080x1920 Reel with no window. |
| **Tests** | `pytest`: fire-only colours, determinism, dust gathering, spin + sparks, timeline loop, reset. |

---

## 🚀 Install

Requires Python 3.9+.

```bash
python -m pip install numpy pygame-ce imageio-ffmpeg
```

(or, inside the project folder: `python -m pip install -e .`)

## ▶️ Run

```bash
python main.py
```

### Controls

| Key / Mouse | Action |
|---|---|
| **Left click** | Flare + spark burst |
| **Right-drag** | Tilt the chakra in 3D |
| **SPACE** | Reform from the start |
| **N** | New chakra (next seed) |
| **L** | Loop mode on/off |
| **← / →** | Move 2 s back / forward in the timeline |
| **+ / -** | Speed up / slow down formation |
| **T** | Change theme |
| **A** | Auto camera orbit on/off |
| **B** | Glow on/off |
| **P** | Pause |
| **H** | HUD on/off |
| **S** | Screenshot → `screenshots/` |
| **R** | Recording start/stop → `recordings/` |
| **F** | Fullscreen |
| **ESC / Q** | Quit |

## 🎬 Instagram Reel export (no window)

```bash
python main.py --export reel.mp4 --seconds 22 --size 1080x1920 --fps 30
```

Loop reel in a different theme:

```bash
python main.py --export reel_loop.mp4 --seconds 35 --size 1080x1920 --fps 30 --loop --theme gold
```

```
--size 1080x1920     output size (even numbers)
--fps 30             frames per second
--seconds 22         video length
--seed 7             different dust and spark pattern
--theme gold         saffron | gold | ember | solar
--time-scale 1.5     1.5 = formed in 16 s, 1 = full 24 s
--spokes 16          number of spokes (and lotus petals)
--teeth 32           number of saw blades
--max-spin 2.4       top spin speed (rad/s)
--density 0.8        fewer dots = faster render
--loop               form, spin, dissolve, reform
--no-bloom           no glow
```

Export is deterministic: the same seed always produces the same video. At 1080p it takes roughly
**0.1 s/frame** (a 22-second Reel ≈ 1 minute; your machine may differ).

---

## 🧠 How it works

**Formation.** The keyframes in `timeline.py` produce a formation value `g` from 0 to 1. Each part of
the chakra has its own **stage window** (core 0–0.08, petals 0.24–0.44, blades 0.60–0.82 …),
and each dot has its own **order `B`** inside that window. That's why rings draw themselves
clockwise and blades appear one after another.

**Dust spiral.** Gathering dots live in polar coordinates. Their radius moves from the dust
radius to the target radius while their angle catches up through about 2 extra radians, so the dust
**spirals** in instead of travelling in straight lines.

**Extrusion.** Blades and flames don't gather. They **grow radially** from the base radius `RB`.

**Spin.** `omega` (spin speed) ramps up with `g`, and `psi` (angle) is its integral. Each dot's
angle is `TH + psi * SPIN`, and the halo has `SPIN = -0.35`, so it counter-rotates.

**Sparks.** Every frame, blade-tip positions are collected. Each spark is born at one of them
with a **tangential velocity** `omega × (-y, x)`, plus a little outward push, then gravity pulls it
down and its material cools from `core` to `flame` (white → orange).

**Rendering.** Same pipeline as Blue Lotus: bilinear dot splat (larger dots use a plus/diagonal/star
kernel), *intensity* + *material* buffers, trails, tone-map `1 - exp(-x)`, bloom, and a colour
LUT from `(material, intensity)`. Exposure scales with resolution, so brightness matches at 540p and 1080p.

## 📁 Structure

```
sudarshan-chakra/
├── main.py              CLI entry point
├── pyproject.toml       dependencies
├── README.md
├── chakrafx/
│   ├── config.py        all settings (dataclass)
│   ├── palette.py       fire-only themes + LUT + material names (M)
│   ├── timeline.py      formation keyframes, loop, scrub
│   ├── chakra.py        geometry: 10 parts, dust spiral, extrusion, flames
│   ├── sparks.py        grinder sparks, embers, bursts
│   ├── renderer.py      sized dot splat, trails, bloom, colour
│   ├── scene.py         chakra + sparks + spin + camera + timeline
│   ├── app.py           pygame window + video export
│   ├── recorder.py      ffmpeg pipe (H.264 MP4)
│   └── hud.py           on-screen help
└── tests/test_core.py
```

## 🛠️ Make your own subject

The engine is generic. To draw something else (a diya, a trishul, a peacock feather), write a
new geometry file using `chakra.py` as the template:

1. Use `_add(part, r, th, stage=..., b=..., mat=..., al=...)` to add each part as dots.
2. Choose `stage` (when it forms) and `b` (the order inside that window).
3. Pick `gather=True` (comes from dust) or `gather=False, rb=...` (grows outward).
4. Use the `scene.py`, `renderer.py` and `recorder.py` files as they are.

## ✅ Tests

```bash
python -m pip install pytest
python -m pytest tests
```

## 🛠️ Troubleshooting

- **`No module named pygame`** → `python -m pip install pygame-ce`
- **`ffmpeg not found`** → `python -m pip install imageio-ffmpeg`
- **Low FPS** → `python main.py --density 0.6` or `--no-bloom`
- **Window too large** → `--size 450x800`
- **Video size error** → width/height must be **even**

*Renderer and recorder adapted from the Blue Lotus engine.*
