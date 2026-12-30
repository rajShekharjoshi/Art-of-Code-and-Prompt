"""Hello, World: 24,000 hellos in 142 languages build the Earth, country by country, in their own scripts.

    python main.py                    # 1080x1920 reel with sound -> out/hello_world_earth_reel.mp4
    python main.py --still 2 14 31   # stills
    python main.py --scale 0.5       # half-size preview
"""
import argparse
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image

from hello.film import DUR, FPS, Film


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=float, nargs="*")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default="out/hello_world_earth_reel.mp4")
    ap.add_argument("--crf", type=int, default=17)
    ap.add_argument("--silent", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    reel = Film(scale=a.scale)
    if a.still:
        for t in a.still:
            p = out.parent / f"still_{t:05.2f}.png"
            Image.fromarray(reel.frame(t)).save(p)
            print(p)
        return
    n = int(round(DUR * FPS))
    with tempfile.TemporaryDirectory() as td:
        video = Path(td) / "v.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{reel.W}x{reel.H}",
               "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-pix_fmt", "yuv420p", str(video)]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(n):
            ff.stdin.write(reel.frame(i / FPS).tobytes())
            if i % 60 == 0:
                print(f"frame {i}/{n}  {(time.time() - t0) / (i + 1):.2f}s/frame", flush=True)
        ff.stdin.close()
        ff.wait()
        if a.silent:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
        else:
            from hello.audio import score
            wav = Path(td) / "s.wav"
            score(wav, reel)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(wav), "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print(f"done {out}  {time.time() - t0:.0f}s")


if __name__ == "__main__":
    sys.exit(main())
