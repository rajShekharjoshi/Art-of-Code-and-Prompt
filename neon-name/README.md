# Neon Garden Name ✨

Type your name, and Python draws it as a glowing neon sign in a garden of light. It uses only `turtle` and `colorsys`.

The palette is teal and aqua for the name, lavender for the double frame, blush roses and lilac tulips on the corners, sea-green vines with little blossoms, and a gold crescent moon. After the sign powers on, fireflies drift, petals fall and stars twinkle.

```bash
python neon_name.py              # asks: Enter your name:
python neon_name.py Rahul        # or pass the name in
python neon_name.py Rahul --reel # 1080x1920 window, for screen-recording a Reel
```

**How it works**
- Every letter A–Z is a few strokes on a 4 × 6 grid (straight lines plus arcs), stored in `FONT`.
- Each stroke is drawn as a neon tube in 4 passes: three halos that get narrower, then a hot white core. The passes advance together, and each one trails the wider one before it, so a halo never covers a finished core. The tube seems to light up just behind the glowing pen tip.
- `colorsys.hsv_to_rgb` mixes the colours: the name drifts from teal to lavender, and every tube's halos and core come from one hue and saturation.
- The roses are a spiral heart inside a scalloped ring, the tulips are a three-pointed cup on a curved stem, and the vines are sine waves with leaves and five-petal blossoms. Several pieces grow at once, so the vines and flowers bloom together.
- The idle animation runs on its own turtle, which is cleared and redrawn every frame.
- At the end there's a "power on" flash (white-hot cores) and sparks around the frame.

## Making a video for a follower's name (`reel/`)

1. Record the turtle window drawing their name (on Linux with Xvfb, or use any screen recorder):
   ```bash
   Xvfb :99 -screen 0 1080x1920x24 &
   export DISPLAY=:99
   ffmpeg -f x11grab -draw_mouse 0 -video_size 1080x1920 -framerate 30 -i :99 -crf 12 recording.mp4 &
   python neon_name.py Priya --reel --noclick
   ```
2. Set `NAME = "Priya"` in `reel/make_reel.py`, then run:
   ```bash
   cd reel && python make_reel.py ../recording.mp4 priya_reel.mp4
   ```
   This builds the full Reel: the code scrolling under the hook, the terminal typing the name, the turtle window drawing it, and the "comment your name" ending. The music and typing sounds are synthesised.

The script prints `drawn` the moment the sign is finished. If the name is longer or shorter, set `REC_DRAWN` to that time in the recording and move `T_D` and `DUR` so the ending card arrives right after the sign lights up.

Fonts: Poppins (OFL) and DejaVu Sans Mono (free licence).
