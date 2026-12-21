# 🔤 ASCII Image Generator

Turn **any image into coloured ASCII art**, saved as a **PNG** that keeps the original's
**background colour** and **colours**, at the **same size** as the input, or as an **animated GIF** or a **sticker**.

| Input | ASCII | Edges | Your own text | Blocks |
|---|---|---|---|---|
| ![](examples/flower.png) | ![](examples/flower_ascii.png) | ![](examples/flower_edges.png) | ![](examples/flower_text.png) | ![](examples/flower_blocks.png) |

Part of **Art of Code & Prompt**.

---

## ✨ How it works

1. **Finds the background.** It takes the most common colour round the border of the image (this still works when
   the subject touches an edge). Transparent PNGs stay transparent.
2. **Picks a mode automatically.**
   * **Subject mode** (plain background: logos, artwork, product shots, your Reel frames). Ink depends on how far
     each part is from the background colour, and background cells stay empty, so the **background colour is kept
     exactly**.
   * **Photo mode** (busy background: landscapes, portraits). Ink depends on brightness, with auto levels, on a dark
     canvas, which is the classic ASCII photo look. Use `--bg` for any other canvas colour, or `--under 0.2` to show
     the photo dimmed under the characters.
3. **Builds a character grid.** Each cell averages the pixels underneath it, weighted towards the subject so edges
   don't get muddy. Then it picks the character whose **measured ink coverage** matches. Coverage is measured from
   the font itself, so any set of characters you give is sorted correctly.
4. **Colours each character** with its cell's colour, slightly boosted because a character only covers part of
   its cell.
5. **Renders** with anti-aliased DejaVu Sans Mono glyphs, at exactly the input size. Small images are scaled up so
   each character is at least 7 px wide and stays readable.

---

## 🖥 The interface

Run **`python main.py`** with no image and the interface opens in your browser, served from your own computer
(nothing is uploaded; press Ctrl+C in the terminal to stop it). Choose, drop or paste an image, adjust the settings
with a live preview, and export:

| Export | What you get |
|---|---|
| **Save PNG** | The ASCII art at the same size, with the same background colour and colours |
| **Save .txt** / **Copy text** | The characters as plain text |
| **Save GIF** | An animated GIF: **Reveal** (characters sweep in), **Decode** (random characters settle), **Shimmer** (a light wave, loops) or **Rain** (falling light, loops), at 480, 720 or 1080 px. Transparent images stay transparent. |
| **Save sticker PNG / WebP** | A 512 × 512 sticker: the art cut to its shape on its own background colour, with a white border and a transparent outside. The WebP is kept under 100 KB, WhatsApp's limit. |

Every file is written straight into your **Downloads** folder (`C:\Users\<you>\Downloads` on Windows), and the path
is shown under the preview. Existing files are never overwritten: a second save becomes `name (2).png`.

It also has presets (Classic, Fine detail, Outlines, Blocks, Terminal, Matrix, Glow photo) and a hold-to-compare
button that shows the original.

### Adding a sticker to your keyboard

* **iPhone (iOS 17+):** open the sticker PNG in Photos, touch and hold the picture, tap **Add Sticker**. It appears
  in the emoji keyboard's sticker tab.
* **WhatsApp:** stickers are added in packs of three or more through a sticker-maker app (for example Sticker.ly or
  Personal Stickers). Import the WebP files there.
* **Telegram:** send the WebP to the **@Stickers** bot to make a pack.
* **Gboard (Android):** sticker packs come from apps, so use one of the above. GIFs can be sent from your gallery.

## 🚀 Use it (Python)

```bash
pip install numpy opencv-python pillow
python main.py                                            # opens the interface in your browser
python main.py --pick                                     # choose image(s) in a file window
python main.py photo.jpg                                  # -> photo_ascii.png next to it
python main.py photo.jpg -o art.png --cols 200            # more detail
python main.py logo.png --edges                           # outlines drawn with / \ | -
python main.py cat.png --text "MEOW "                     # fill the picture with your words
python main.py sunset.jpg --under 0.2                     # photo dimmed under the characters
python main.py art.png --charset blocks                   # ░▒▓█ shading
python main.py art.png --color mono --fg "#33ff66"        # one-colour terminal look
python main.py images/ -o out/ --txt                      # a whole folder, plus .txt copies
```

### Options

| Flag | Default | Meaning |
|---|---|---|
| `--cols` | `150` | Characters across (more = more detail) |
| `--charset` | `detailed` | `standard`, `detailed`, `blocks`, `binary`, `dots`, `minimal`, `letters`, or your own characters, e.g. `" .oO@"` |
| `--text` | – | Fill the shape with this text instead (word mode) |
| `--color` | `color` | `color` (image colours), `mono`, `gray` |
| `--fg` | auto | Character colour for `mono` |
| `--bg` | `auto` | `auto` (detected), `transparent`, or a colour like `#101820` |
| `--mode` | `auto` | `subject` (plain background kept) or `photo` (ink from brightness) |
| `--fill` | `0.3` | Subject mode: least ink inside the subject, so pale parts still read as solid |
| `--under` | `0` | Show the picture dimmed under the characters (e.g. `0.2`) |
| `--edges` | off | Draw outlines with `/ \ | - ` |
| `--gamma` | `0.8` | Below 1 = more ink in faint areas |
| `--contrast` | `1.0` | How strongly the subject separates from the background |
| `--boost` | `1.15` | Colour boost (`1` = exact colours) |
| `--threshold` | `0.06` | Cells fainter than this stay background |
| `--scale` | auto | Output size ÷ input size |
| `--regular` | off | Regular-weight font instead of bold |
| `--txt` | off | Also save the characters as a `.txt` file |

### In your own code

```python
from PIL import Image
from asciigen import Options, convert

png, lines = convert(Image.open("photo.jpg"), Options(cols=160, edges=True))
png.save("photo_ascii.png")
print("\n".join(lines))
```

## 🗂 Structure

```
ascii-image-generator/
├── main.py              CLI: files or folders in, PNGs out
├── asciigen/core.py     background detection, cell sampling, character choice, rendering
├── asciigen/app.py      serves the interface locally, opens your browser, saves into Downloads
├── fonts/               DejaVu Sans Mono (+ licence)
├── web/index.html       the interface: preview, settings, PNG / GIF / sticker export
├── web/gifenc.esm.js    GIF encoder (gifenc 1.0.3, MIT licence in web/gifenc-LICENSE.md)
├── examples/            sample input and outputs
└── tests/test_core.py   background kept exactly, colours kept, transparency, photo mode, every charset
```
