"""Particle-assemble Reel - turn an image into a vertical Instagram Reel.

  python main.py examples/cliff_temple.jpg --export reel.mp4
  python main.py my_photo.jpg --export reel.mp4 --start 0.0 --end 1.0 --focus 0.5,0.4
  python main.py examples/cliff_temple.jpg --preview 6.2           # save one frame as PNG
"""
import argparse
import time

from reel.engine import Config, Reel
from reel.recorder import Recorder


def parse():
    ap = argparse.ArgumentParser(description="Particle-assemble Reel")
    ap.add_argument("image", help="path to the image")
    ap.add_argument("--export", metavar="FILE.mp4", help="render the Reel to this file")
    ap.add_argument("--preview", type=float, metavar="SECONDS", help="save a single frame at this time as PNG")
    ap.add_argument("--size", default="1080x1920", help="WIDTHxHEIGHT, even numbers")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--step", type=int, default=3, help="pixels per particle (2 = denser, 4 = faster)")
    ap.add_argument("--start", type=float, default=0.066, help="camera position at the start (0 = left edge)")
    ap.add_argument("--end", type=float, default=1.0, help="camera position at the end (1 = right edge)")
    ap.add_argument("--zoom", type=float, default=1.0, help="slow zoom during the journey (1.1 = 10%% closer)")
    ap.add_argument("--focus", default="0.59,0.28", help="where assembly begins, x,y as fractions of the frame")
    ap.add_argument("--sun", default="0.735,0.165", help="light source in image fractions x,y, or 'none'")
    ap.add_argument("--petals", type=int, default=90, help="number of drifting petals (0 = none)")
    ap.add_argument("--quote", default="", help="optional text, '|' for new lines")
    ap.add_argument("--font", default="", help="path to a .ttf font for the quote")
    ap.add_argument("--seed", type=int, default=3)
    return ap.parse_args()


def main():
    a = parse()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, fps=a.fps, step=a.step, start=a.start, end=a.end, zoom=a.zoom,
                 focus=tuple(float(v) for v in a.focus.split(",")),
                 sun=None if a.sun.lower() == "none" else tuple(float(v) for v in a.sun.split(",")),
                 petal_count=a.petals, quote=a.quote, font=a.font, seed=a.seed)
    reel = Reel(a.image, cfg)

    if a.preview is not None:
        from PIL import Image
        out = f"preview_{a.preview:.1f}s.png"
        Image.fromarray(reel.frame(a.preview)).save(out)
        print("saved", out)
        return

    path = a.export or "reel.mp4"
    rec = Recorder(path, w, h, cfg.fps)
    frames, t0 = int(cfg.duration * cfg.fps), time.time()
    try:
        for f in range(frames):
            rec.write(reel.frame(f / cfg.fps))
            if f % cfg.fps == 0:
                print(f"\r  rendering {f / cfg.fps:5.1f}s / {cfg.duration:.1f}s", end="", flush=True)
    finally:
        rec.close()
    print(f"\r  done in {time.time() - t0:.0f}s -> {path}            ")


if __name__ == "__main__":
    main()
