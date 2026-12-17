"""Koi Pond - koi swimming in a sunlit pond, seen from above, as a seamless loop.

  python main.py --export koi.mp4                  1080x1920, 20 s, loops perfectly
  python main.py --preview 9                       save one frame as PNG
  python main.py --export koi.mp4 --loops 3        60 s (the same 20 s loop three times)
"""
import argparse
import time

from koipond.recorder import Recorder
from koipond.scene import Config, Pond


def parse():
    ap = argparse.ArgumentParser(description="Koi Pond")
    ap.add_argument("--export", metavar="FILE.mp4", help="render the video")
    ap.add_argument("--preview", type=float, metavar="SECONDS", help="save one frame as PNG")
    ap.add_argument("--size", default="1080x1920", help="WIDTHxHEIGHT, even numbers (1920x1080 for landscape)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--fish", type=int, default=5, help="how many koi (1-5)")
    ap.add_argument("--no-pads", action="store_true", help="no lily pads, flower or petals")
    ap.add_argument("--loops", type=int, default=1, help="repeat the 20 s loop this many times")
    ap.add_argument("--seed", type=int, default=4, help="different pebbles, patterns and petals")
    return ap.parse_args()


def main():
    a = parse()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, fps=a.fps, seed=a.seed, fish=max(1, min(5, a.fish)), pads=not a.no_pads)
    pond = Pond(cfg)

    if a.preview is not None:
        from PIL import Image
        out = f"preview_{a.preview:.1f}s.png"
        Image.fromarray(pond.frame(a.preview)).save(out)
        print("saved", out)
        return

    path = a.export or "koi_pond.mp4"
    n = int(round(cfg.period * cfg.fps))
    rec = Recorder(path, w, h, cfg.fps)
    t0 = time.time()
    try:
        frames = [None] * n if a.loops > 1 else None
        for rep in range(a.loops):
            for f in range(n):
                if rep == 0:
                    img = pond.frame(f / cfg.fps)
                    if frames is not None:
                        frames[f] = img
                else:
                    img = frames[f]
                rec.write(img)
                if f % cfg.fps == 0:
                    print(f"\r  rendering loop {rep + 1}/{a.loops}  {f / cfg.fps:5.1f}s / {cfg.period:.0f}s", end="", flush=True)
    finally:
        rec.close()
    print(f"\r  done in {time.time() - t0:.0f}s -> {path}                    ")


if __name__ == "__main__":
    main()
