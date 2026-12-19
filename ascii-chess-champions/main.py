"""ASCII Chess: the 19 World Chess Champions - entry point.

  python main.py                                                   interactive window
  python main.py --export world_champions.mp4 --size 1080x1920         render the whole film
"""
import argparse

from chessart.config import Config
from chessart.glyphs import THEMES


def main():
    ap = argparse.ArgumentParser(description="ASCII Chess: the 19 World Chess Champions")
    ap.add_argument("--size", default="1080x1920", help="WIDTHxHEIGHT (default 1080x1920 = 120 x 120 characters)")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--theme", default="color", choices=list(THEMES), help="color, phosphor (green) or amber")
    ap.add_argument("--glow", type=float, default=0.5)
    ap.add_argument("--card-time", type=float, default=2.5, help="seconds per champion card")
    ap.add_argument("--fullscreen", action="store_true")
    ap.add_argument("--export", metavar="FILE.mp4", help="render to video, no window")
    ap.add_argument("--seconds", type=float, default=None, help="export length (default: the whole film)")
    a = ap.parse_args()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, theme=a.theme, glow=a.glow, ply_time=a.ply_time, card_time=a.card_time, fullscreen=a.fullscreen)
    cfg.fps = a.fps or (30 if a.export else 60)
    from chessart import app
    if a.export:
        app.export_video(cfg, a.export, a.seconds)
    else:
        app.run(cfg)


if __name__ == "__main__":
    main()
