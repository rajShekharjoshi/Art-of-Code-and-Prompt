"""DOOMSDAY: The Multiverse Is Breaking. A five-scene 1080x1920 reel, every frame computed in code.

    python main.py                         # full reel with sound -> out/doomsday_multiverse.mp4
    python main.py --still 5 14 24 33 45   # stills at those seconds (of the whole film)
    python main.py --scene clock           # just one scene (terminal, worlds, clock, portal, city)
    python main.py --scale 0.5             # half-size quick preview
"""
import argparse
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image

from multiverse.film import DURS, ORDER, START, TOTAL, Film


def encode(film, a0, a1, fps, W, H, path, crf):
    n = int(round((a1 - a0) * fps))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", str(path)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(n):
        t = a0 + i / fps
        ff.stdin.write(film.frame(t).tobytes())
        if i % 30 == 0:
            el = time.time() - t0
            print(f"  t={t:5.1f}s  frame {i}/{n}  {el / (i + 1):.2f}s/frame", flush=True)
    ff.stdin.close()
    ff.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=float, nargs="*")
    ap.add_argument("--scene", choices=ORDER)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=17)
    ap.add_argument("--out", default="out/doomsday_multiverse.mp4")
    ap.add_argument("--silent", action="store_true")
    a = ap.parse_args()
    W, H = int(round(1080 * a.scale / 2) * 2), int(round(1920 * a.scale / 2) * 2)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    only = None
    if a.scene:
        only = [a.scene]
    elif a.still:
        only = sorted({Film.locate(t)[0] for t in a.still})
    film = Film(W, H, only=only)
    print(f"setup {time.time() - t0:.1f}s   total length {TOTAL:.1f}s")
    if a.still:
        for t in a.still:
            p = out.parent / f"still_{t:05.2f}.png"
            Image.fromarray(film.frame(t)).save(p)
            print(p)
        return
    scenes = [a.scene] if a.scene else list(ORDER)
    with tempfile.TemporaryDirectory() as td:
        parts = []
        for name in scenes:
            print(f"scene {name}  ({DURS[name]:.1f}s)")
            p = Path(td) / f"{name}.mp4"
            encode(film, START[name], START[name] + DURS[name], a.fps, W, H, p, a.crf)
            parts.append(p)
        lst = Path(td) / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        video = Path(td) / "video.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)], check=True)
        if a.silent:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
        else:
            from multiverse.audio import score
            wav = Path(td) / "score.wav"
            s0 = START[scenes[0]]
            s1 = START[scenes[-1]] + DURS[scenes[-1]]
            score(wav, s0, s1)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(wav), "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print(f"done {out}  {time.time() - t0:.0f}s")


if __name__ == "__main__":
    sys.exit(main())
