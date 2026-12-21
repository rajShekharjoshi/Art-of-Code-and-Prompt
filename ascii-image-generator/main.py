"""ASCII Image Generator

  python main.py photo.jpg                       -> photo_ascii.png  (same size, same background, same colours)
  python main.py photo.jpg --cols 200 --edges    more detail, outlined
  python main.py logo.png --charset blocks       shaded blocks
  python main.py cat.png --text "MEOW "          fill the picture with your own words
  python main.py images/ -o out/                 every image in a folder
  python main.py                                 opens the interface (preview + controls) in your browser
  python main.py --pick                          choose image(s) in a file window instead
"""
import argparse
import sys
import time
from pathlib import Path

from PIL import Image

from asciigen import CHARSETS, Options, convert

EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}


def pick_files():
    """Open a file chooser when no image was given on the command line."""
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        return []
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    paths = filedialog.askopenfilenames(
        title="Choose image(s) to turn into ASCII art",
        filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp *.gif *.tif *.tiff"), ("All files", "*.*")])
    root.destroy()
    return list(paths)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Turn an image into coloured ASCII art (PNG), keeping its background and colours.")
    ap.add_argument("inputs", nargs="*", help="image files or folders (leave out to open the interface)")
    ap.add_argument("--pick", action="store_true", help="choose image(s) in a file window and convert them with these settings")
    ap.add_argument("--port", type=int, default=0, help="port for the interface (default: first free from 8765)")
    ap.add_argument("-o", "--out", help="output file (one input) or folder")
    ap.add_argument("--cols", type=int, default=150, help="characters across (detail). default 150")
    ap.add_argument("--charset", default="detailed", help=f"{', '.join(CHARSETS)} or your own characters, e.g. ' .oO@'")
    ap.add_argument("--text", help="fill the picture with this text instead of a density ramp")
    ap.add_argument("--color", default="color", choices=["color", "mono", "gray"], help="character colours")
    ap.add_argument("--fg", help="character colour for --color mono, e.g. #33ff66")
    ap.add_argument("--bg", default="auto", help="auto (detected), transparent, or a colour like #101820")
    ap.add_argument("--mode", default="auto", choices=["auto", "subject", "photo"],
                    help="subject = plain background kept exactly; photo = ink from brightness on a dark canvas (auto picks)")
    ap.add_argument("--fill", type=float, default=0.3, help="subject mode: least ink inside the subject (0-1)")
    ap.add_argument("--under", type=float, default=0.0, help="show the picture dimmed under the characters, e.g. 0.2")
    ap.add_argument("--edges", action="store_true", help="draw outlines with / \\ | - characters")
    ap.add_argument("--gamma", type=float, default=0.8, help="below 1 = more ink in faint areas")
    ap.add_argument("--contrast", type=float, default=1.0, help="how strongly the subject separates from the background")
    ap.add_argument("--boost", type=float, default=1.15, help="colour saturation boost (1 = exact colours)")
    ap.add_argument("--threshold", type=float, default=0.06, help="cells fainter than this stay background")
    ap.add_argument("--scale", type=float, default=0.0, help="output size / input size (default: same size, larger if needed for readable characters)")
    ap.add_argument("--regular", action="store_true", help="regular weight font instead of bold")
    ap.add_argument("--txt", action="store_true", help="also save the characters as a .txt file")
    a = ap.parse_args(argv)

    if not a.inputs and not a.pick:
        from asciigen import app
        app.run(port=a.port or None)
        return
    if not a.inputs:
        a.inputs = pick_files()
        if not a.inputs:
            sys.exit("No image chosen. Usage: python main.py photo.jpg   (or a folder)")
    files = []
    for p in map(Path, a.inputs):
        files += sorted(f for f in p.iterdir() if f.suffix.lower() in EXTS) if p.is_dir() else [p]
    if not files:
        sys.exit("no images found")

    out = Path(a.out) if a.out else None
    if out and (len(files) > 1 or out.suffix == ""):
        out.mkdir(parents=True, exist_ok=True)

    for f in files:
        if not f.exists():
            print(f"not found: {f}")
            continue
        opt = Options(cols=a.cols, charset=a.charset, text=a.text, color=a.color, fg=a.fg, bg=a.bg, mode=a.mode, fill=a.fill, under=a.under, edges=a.edges,
                      gamma=a.gamma, contrast=a.contrast, boost=a.boost, threshold=a.threshold, scale=a.scale,
                      bold=not a.regular)
        t0 = time.time()
        img, lines = convert(Image.open(f), opt)
        if out and out.suffix and len(files) == 1:
            dst = out
        else:
            dst = (out or f.parent) / f"{f.stem}_ascii.png"
        img.save(dst)
        if a.txt:
            dst.with_suffix(".txt").write_text("\n".join(lines), encoding="utf-8")
        bg = "transparent" if img.mode == "RGBA" else "#%02x%02x%02x" % opt._bg_rgb
        print(f"{f.name} -> {dst}  ({img.width}x{img.height}, {max(map(len, lines), default=0)}x{len(lines)} chars, {opt._mode} mode, bg {bg}, {time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
