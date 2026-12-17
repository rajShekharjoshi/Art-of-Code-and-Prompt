"""ASCII Garden - a walk through a garden written in letters.

  python main.py --export garden.mp4                     1080x1920 Reel
  python main.py --preview 11.2                          save one frame as PNG
  python main.py --export garden.mp4 --quote "line one|line two"
"""
import argparse
import time
import warnings

from garden.config import Config
from garden.recorder import Recorder

warnings.filterwarnings("ignore", category=RuntimeWarning)


def parse():
    ap = argparse.ArgumentParser(description="ASCII Garden")
    ap.add_argument("--export", metavar="FILE.mp4", help="render the video")
    ap.add_argument("--preview", type=float, metavar="SECONDS", help="save one frame as PNG")
    ap.add_argument("--size", default="1080x1920", help="WIDTHxHEIGHT, even numbers")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--cell", default="14x26", help="character cell in pixels (smaller = more detail)")
    ap.add_argument("--quote", default=None, help="optional closing text, '|' = new line")
    ap.add_argument("--path-text", default=None, help="the sentence written along the path")
    ap.add_argument("--command", default=None, help="optional terminal line typed at the start")
    ap.add_argument("--seed", type=int, default=21)
    return ap.parse_args()


def main():
    a = parse()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cw, ch = (int(v) for v in a.cell.lower().split("x"))
    cfg = Config(width=w, height=h, fps=a.fps, cell_w=cw, cell_h=ch, seed=a.seed)
    if a.quote is not None:
        cfg.quote = a.quote
    if a.path_text:
        cfg.path_text = a.path_text.rstrip() + " "
    if a.command:
        cfg.command = a.command
    from garden.render import Scene
    scene = Scene(cfg)

    if a.preview is not None:
        from PIL import Image
        out = f"preview_{a.preview:.1f}s.png"
        Image.fromarray(scene.frame(a.preview)).save(out)
        print("saved", out)
        return

    path = a.export or "garden.mp4"
    rec = Recorder(path, w, h, cfg.fps)
    n, t0 = int(cfg.duration * cfg.fps), time.time()
    try:
        for f in range(n):
            rec.write(scene.frame(f / cfg.fps))
            if f % cfg.fps == 0:
                print(f"\r  rendering {f / cfg.fps:5.1f}s / {cfg.duration:.1f}s", end="", flush=True)
    finally:
        rec.close()
    print(f"\r  done in {time.time() - t0:.0f}s -> {path}            ")


if __name__ == "__main__":
    main()
