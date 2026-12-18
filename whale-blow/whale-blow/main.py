"""Whale - a pointillism whale rises, blows, lifts its flukes and dives.

  python main.py                                              interactive window
  python main.py --export reel.mp4 --size 1080x1920           Instagram Reel
"""
import argparse

from whalefx.config import Config
from whalefx.palette import THEMES


def parse():
    ap = argparse.ArgumentParser(description="Whale - pointillism ocean")
    ap.add_argument("--size", default="540x960", help="WIDTHxHEIGHT, even numbers (default 540x960)")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--theme", default="ocean", choices=list(THEMES))
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--density", type=float, default=1.0, help="dot count multiplier (0.6 = faster)")
    ap.add_argument("--speed", type=float, default=1.0, help="speed of the performance (0.8 = slower)")
    ap.add_argument("--loop", action="store_true", help="repeat the performance forever")
    ap.add_argument("--no-bloom", action="store_true")
    ap.add_argument("--fullscreen", action="store_true")
    ap.add_argument("--export", metavar="FILE.mp4", help="render to video, no window")
    ap.add_argument("--seconds", type=float, default=20.0, help="export length")
    return ap.parse_args()


def main():
    a = parse()
    w, h = (int(v) for v in a.size.lower().split("x"))
    cfg = Config(width=w, height=h, theme=a.theme, seed=a.seed, density=a.density, speed=a.speed,
                 loop=a.loop, bloom=not a.no_bloom, fullscreen=a.fullscreen)
    cfg.fps = a.fps or (30 if a.export else 60)
    from whalefx import app
    if a.export:
        app.export_video(cfg, a.export, a.seconds)
    else:
        app.run(cfg)


if __name__ == "__main__":
    main()
