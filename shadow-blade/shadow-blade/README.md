# 🗡️ Shadow & Blade: Ink-Stipple Swordsman

An **original wandering swordsman** drawn entirely in dots, in an ink-wash palette:
misty paper white, charcoal greys and maple orange. He stands in the fog, lifts his head,
draws his sword, and makes one rising cut that leaves a **crescent of ink** in the air and
**slices falling maple leaves in two**. Then he settles, and the quote gathers out of
drifting ink dust on the right:

> *When shadow / and blade unite, / **no enemy stands.***

Everything is calculated every frame: no images, no 3D models, no footage. **numpy** places
the dots, **OpenCV** handles the camera and fog, **Pillow** draws the quote, **pygame-ce** runs
the live window, and **ffmpeg** writes the MP4.

---

## ✨ What's in it

| Part | How it's made |
|---|---|
| **Swordsman** | A 2D rig: pelvis, torso, hooded head, mantle, 2-bone **IK** arms and legs, long coat with a slit, sword and scabbard. ~35,000 dots. |
| **Choreography** | Keyframed poses (`choreo.py`) with easing. The cut uses a sharp ease, so it feels explosive. |
| **Scarf** | Two rust-red tails, waving in the wind and lagging behind his movement. |
| **Coat** | Billows in the wind and trails behind when he lunges. |
| **Sword draw** | The blade is hidden while it's inside the scabbard and appears as it slides out. |
| **Ink slash** | The outer part of the blade leaves dotted brush lanes behind it, which hold for a moment and then blow away. |
| **Leaf cuts** | Leaves touched by the blade split along the blade line into two halves that fly apart and crumble. Four "hero" leaves are steered so they meet the blade exactly. |
| **Motion blur** | When the blade moves fast it is drawn at several in-between positions. |
| **Camera** | Slow push-in plus a short shake on impact. |
| **World** | Misty paper, a faint pagoda, a stippled tree line, dark foliage on the left, a big trunk with bare branches on the right, and drifting fog in front of his feet. |
| **Quote** | Dust drifts in from the right, gathers into the words, then crisp text settles in (last line in rust red, thin brush rule underneath). |

---

## 🚀 Install

Requires Python 3.9+.

```bash
python -m pip install numpy opencv-python pillow pygame-ce imageio-ffmpeg
```

(or, inside the project folder: `python -m pip install -e .`)

## ▶️ Run

```bash
python main.py
```

| Key / Mouse | Action |
|---|---|
| **Left click** | Gust of wind (coat, scarf and leaves) |
| **SPACE** | Replay from the start |
| **L** | Loop on/off |
| **P** | Pause |
| **S** | Screenshot → `screenshots/` |
| **R** | Recording start/stop → `recordings/` |
| **H** | HUD on/off |
| **F** | Fullscreen |
| **ESC / Q** | Quit |

## 🎬 Instagram Reel export

```bash
python main.py --export reel.mp4 --seconds 20 --size 1080x1920 --fps 30
```

Your own quote (`|` = new line; the last line is drawn in rust red):

```bash
python main.py --export reel.mp4 --size 1080x1920 --quote "Steel remembers|what the hand forgets."
```

```
--size 1080x1920     output size (even numbers)
--fps 30             frames per second
--seconds 20         video length
--seed 11            different leaves and mist
--quote "...|..."    quote text ('' = no quote)
--font path.ttf      another font for the quote (default: bundled Cardo Italic)
--leaves 70          number of maple leaves
--fog 1.0            fog strength (0 = none)
--loop               replay the performance forever
```

Export is deterministic: the same seed always produces the same video. At 1080p it takes roughly **0.2 s/frame**
(a 20-second Reel ≈ 2 minutes; your machine may differ).

---

## 🧠 How it works

**Choreography.** `choreo.py` is a list of keyframes: time, easing and pose. A pose holds the
pelvis position, torso lean, head angle, hand targets (relative to the pelvis), feet positions,
sword angle `sw` and `attach` (scabbard or hand). Missing values carry forward. The sword angle
is unwrapped, so 205° → 395° is one continuous rising cut.

**Rig.** `figure.solve()` turns a pose into joints. Arms and legs use **two-bone IK**: given the
shoulder and the hand target, the elbow is found with the law of cosines, choosing the bend
closest to the previous frame so it never flips.

**Body parts.** Each part is a fixed cloud of dots in `(u, v)` coordinates (u = along the part,
v = across it). Every frame they're placed on the bones as rounded capsules, and the side facing
the top-right light gets the lighter colour.

**Layers.** Far leaves → back limbs → body → sword arm → near leaves → ink and debris → fog → quote.
Each layer is splatted and composited over the previous one, so the sword arm really passes in
front of the coat.

**Renderer.** Each dot is splatted bilinearly into an alpha buffer and a colour buffer. Coverage
`1 - exp(-ink·alpha)` mixes the paper towards the dots' colour. Only each layer's bounding box is
processed, which is why 1080×1920 stays fast.

**The cut.** During the slash window, the area swept by the outer quarter of the blade between two
frames is filled with dots in brush "lanes". Leaves whose centre comes within reach of the blade
segment are cut: their dots are split by which side of the blade line they're on and turned into
particles flying apart.

## 📁 Structure

```
shadow-blade/
├── main.py              CLI entry point
├── pyproject.toml
├── README.md
├── fonts/               Cardo (SIL Open Font License, see OFL-Cardo.txt)
├── inkblade/
│   ├── config.py        all settings
│   ├── palette.py       ink-wash colours
│   ├── choreo.py        the performance (keyframes + easing)
│   ├── figure.py        rig, IK, body-part dot clouds, sword
│   ├── effects.py       maple leaves (cuttable) + particle pool
│   ├── quote.py         quote layout, dust gathering, crisp text
│   ├── background.py    misty forest (built once) + drifting fog
│   ├── renderer.py      colour stipple splatting + layer compositing
│   ├── scene.py         everything together, slash logic, camera
│   ├── app.py           pygame window + video export
│   └── recorder.py      ffmpeg pipe (H.264 MP4)
└── tests/test_core.py
```

## 🎭 Make him do something else

Edit `FRAMES` in `inkblade/choreo.py`. Each line is `(time, ease, {changed values})`.
For example, to add a second cut, copy the wind-up and cut lines with later times and use
`sw` going the other way (e.g. 395 → 200). If you move the cut, update `CUT_START` / `CUT_END`
as well, since the ink stroke and the leaf cuts follow that window.

## ✅ Tests

```bash
python -m pip install pytest
python -m pytest tests
```

Checks: limbs keep their length, the sword is sheathed then drawn, the cut is fast, the slash
really cuts leaves and leaves ink, frames are deterministic, the quote appears, replay resets.

## 🛠️ Troubleshooting

- **`No module named cv2`** → `python -m pip install opencv-python`
- **`No module named pygame`** → `python -m pip install pygame-ce`
- **`ffmpeg not found`** → `python -m pip install imageio-ffmpeg`
- **Low FPS in the window** → that's normal at full size; use the default 540x960 window and export at 1080x1920
- **Video size error** → width/height must be **even**
