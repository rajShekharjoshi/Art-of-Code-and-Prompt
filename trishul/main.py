"""Trishul - entry point.

  python main.py                                              interactive window
  python main.py --export trishul_reel.mp4 --size 1080x1920   render a Reel (20 s, 30 fps)
"""
import argparse

from trishulfx.config import Config
from trishulfx.palette import THEMES


def parse():
    ap = argparse.ArgumentParser(description="Trishul - pointillism trident of lightning")
    ap.add_argument("--size", default="540x960", help="WIDTHxHEIGHT, even numbers (default 540x960)")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--seed", type=int, default=11, help="different seed = different ash, arcs and sparks")
    ap.add_argument("--theme", default="swarna", choices=list(THEMES))
    ap.add_argument("--time-scale", type=float, default=1.0, help="2 = the whole story twice as fast")
    ap.add_argument("--density", type=float, default=1.0, help="dot count multiplier (0.6 = faster)")
    ap.add_argument("--arcs", type=int, default=5, help="max crawling lightning arcs")
    ap.add_argument("--no-bloom", action="store_true", help="disable the glow pass")
    ap.add_argument("--fullscreen", action="store_true")
    ap.add_argument("--export", metavar="FILE.mp4", help="render to video, no window")
    ap.add_argument("--seconds", type=float, default=20.0, help="export length")
    return ap.parse_args()


def main():
    a = parse()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, seed=a.seed, theme=a.theme, time_scale=a.time_scale,
                 density=a.density, arcs=a.arcs, bloom=not a.no_bloom, fullscreen=a.fullscreen)
    cfg.fps = a.fps or (30 if a.export else 60)
    from trishulfx import app
    if a.export:
        app.export_video(cfg, a.export, a.seconds)
    else:
        app.run(cfg)


if __name__ == "__main__":
    main()
