# 🔱 Trishul: Pointillism Trident of Lightning (Chitrakatha FX)

Part 2 of the *Divine Weapons* series, after the **Sudarshan Chakra**. Shiva's **Trishul**
is drawn entirely in glowing dots, in the classic shape: a crescent base, two **flame-shaped
side prongs** with outward-curling tips, and a tall **leaf spear**, with a **ruby** at the heart.
Ash swirls in the dark and **spirals in to forge the gold staff** from the bottom up. The head
**grows out like molten metal** from the fork. The **damaru** gathers on the middle of the
stick, tied with **red cloth** whose **ribbons unfurl** and flutter, and a **rudraksha mala**
appears bead by bead. Arcs crawl over the blades, the trishul trembles, and then **lightning
strikes the centre prong**: the ruby blazes as the third eye, a shockwave rolls out and the
trishul turns one full circle. Afterwards it stays awake, with the damaru rattling round the
staff, sound rings pulsing, arcs crackling and blue embers rising.

It uses the same engine as the chakra: **numpy** dot splatting (about 100,000 dots per frame),
bloom, a material + intensity colour table, **pygame-ce** for the window, and **ffmpeg** for MP4.

---

## ✨ Features

| Feature | Details |
|---|---|
| **Embossed head** | The head silhouette is drawn into a fine mask; its distance field gives the bright rim, two engraved filigree contours, a raised spine, beading along the crescent and bevelled normals, so it shades like beaten metal. |
| **3D dot model** | Gold staff, ferrule spike, bead rings, wrapped grip, kalash collar, ruby, and a wooden damaru with hide heads, gold rims, red lacing and a cloth knot. |
| **Cloth + mala** | Three red ribbons flutter from the knot (travelling waves, twisting faces); 50 rudraksha beads hang in a swaying loop. |
| **Real lighting** | Every dot has a surface normal: key light + rim light, so the steel shades correctly as it turns. |
| **Ash → staff formation** | Ash specks swirl round the axis and spiral into place in order, bottom to top. |
| **Molten growth** | The prongs grow behind a white-hot front instead of gathering. |
| **Lightning** | Midpoint-displacement bolts: crawling arcs on the blades (they turn with the trishul) and a branched sky strike that flickers. |
| **Strike moment** | Flash, camera punch, shake, two shockwave rings, a spark burst, the third eye opening, and a full 360° turn. |
| **Damaru rig** | Tied at the middle of the stick, it twists round the staff in rhythmic bursts. Its knocker beads swing and each knock sends out a sound ring. |
| **4 themes** | `swarna` (gold + red cloth, default), `kailash` (silver), `neel` (indigo), `agni` (fire, matching the chakra). |
| **Export** | 1080x1920 MP4 for Reels, deterministic (same seed = same video). |
| **Tests** | `pytest`: themes, determinism, ash gathering, head growth, head silhouette, damaru placement, curves, bolts, strike, replay. |

## 📅 The story (20 s at `--time-scale 1`)

| Time | What happens |
|---|---|
| 0 – 1.5 s | Ash drifts in the dark |
| 1 – 5.6 s | The shaft gathers from the ash vortex, bottom to top |
| 5.6 – 9.4 s | The collar gathers and the head grows out from the fork like molten metal |
| 8.6 – 11.8 s | The ruby and the damaru gather; red ribbons unfurl; the mala appears bead by bead |
| 11 – 12.2 s | Charge: arcs crawl over the blades, the trishul trembles |
| **12.2 s** | **STRIKE**: lightning hits the centre prong, the ruby blazes, shockwave, full turn |
| 14 s → | Awake: damaru rattles, sound rings, arcs, rising blue embers |

---

## 🚀 Run it

```bash
pip install numpy opencv-python pygame-ce imageio-ffmpeg
python main.py                                                          # interactive window
python main.py --export trishul_reel.mp4 --size 1080x1920 --seconds 20  # Instagram Reel
```

### Options

| Flag | Default | Meaning |
|---|---|---|
| `--size` | `540x960` | Output size (even numbers). Use `1080x1920` for Reels. |
| `--theme` | `swarna` | `swarna`, `kailash`, `neel`, `agni` |
| `--seed` | `11` | Different ash, arcs and sparks |
| `--time-scale` | `1.0` | `2` = everything twice as fast (use `--seconds 10`) |
| `--density` | `1.0` | Dot count multiplier (`0.6` = faster on slow PCs) |
| `--arcs` | `5` | Max crawling lightning arcs |
| `--no-bloom` | off | Disable the glow pass |
| `--export FILE` | – | Render to MP4 with no window |
| `--seconds` | `20` | Export length |

### Window controls

| Key | Action |
|---|---|
| `SPACE` | Pause |
| `ENTER` | Replay from the ash |
| `L` | Call another lightning strike (once formed) |
| `T` | Next theme |
| `N` | New seed |
| `←` `→` | Turn the trishul (`Shift+→` skips 2 s) |
| `R` | Start/stop recording MP4 |
| `S` | Screenshot |
| `H` / `F` / `ESC` | HUD / fullscreen / quit |

## 🗂 Structure

```
trishul/
├── main.py                 CLI (window or export)
├── trishulfx/
│   ├── config.py           settings + story timings
│   ├── palette.py          4 themes, material × intensity colour table
│   ├── geometry.py         easing, Catmull-Rom curves, rotation, projection
│   ├── head.py             head silhouette → mask, distance field, engraving, bevel
│   ├── trishul.py          the 3D dot model, formation, lighting, damaru, ribbons, mala
│   ├── effects.py          lightning, shock/sound rings, sparks, sky
│   ├── scene.py            timeline, camera, strike, ties everything together
│   ├── renderer.py         numpy dot splatting, trails, bloom, tone map
│   ├── recorder.py         ffmpeg pipe → H.264 MP4
│   └── app.py              pygame window + headless export
└── tests/test_core.py
```

## 🧠 How it works

1. **Model**: every part is a set of 3D points with normals. The head outline is Catmull-Rom curves
   filled into a mask; `cv2.distanceTransform` gives the rim, engraved contours, ridge and bevel.
   The staff, collar and damaru are surfaces of revolution; the ribbons and mala move every frame.
2. **Formation**: each dot has a time window and an order. *Gather* dots spiral in along a cylindrical
   path (radius, angle and height blend to the target); *grow* dots appear behind a hot front.
3. **Camera**: yaw/tilt rotation → perspective → zoom/shake. Normals rotate too, for lighting.
4. **Lightning**: recursive midpoint displacement; each bolt is drawn as a white core plus a blue glow.
5. **Render**: dots are splatted with `np.bincount`, then trails, `1 − e^(−x)` tone map, bloom,
   and a lookup table turns (material, brightness) into colour.
