"""Builds the 'Neon Name' Reel (1080x1920, 30 fps):

  A  0.0 - 4.8 s   the code, scrolling in an editor, under the hook
  B  4.8 - 9.0 s   a terminal: `python neon_name.py`, then "Enter your name: Rahul"
  C  9.0 - 18.6 s  the real turtle window (a screen recording) drawing RAHUL in neon
  D 18.6 - 25.5 s  the call to action: comment your name for your own code and video

    python make_reel.py recording.mp4 out.mp4
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, String, Token

import sfx as S

HERE = Path(__file__).resolve().parent
FONTS = HERE / "fonts"
W, H, FPS = 1080, 1920, 30
T_B, T_C, T_D, DUR = 4.8, 9.0, 24.3, 31.2
REC_START, REC_DRAWN = 0.55, 14.46          # seconds into the screen recording
NAME = "Rahul"

mono = ImageFont.truetype(str(FONTS / "DejaVuSansMono.ttf"), 25)
mono_b = ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), 25)
term = ImageFont.truetype(str(FONTS / "DejaVuSansMono.ttf"), 34)
pop_b = lambda s: ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), s)
pop_r = lambda s: ImageFont.truetype(str(FONTS / "Poppins-Regular.ttf"), s)

BG = (10, 8, 18)
PANEL = (22, 20, 34)
PALETTE = {Keyword: (255, 121, 198), Name.Function: (80, 250, 123), Name.Builtin: (139, 233, 253),
           String: (241, 250, 140), Number: (189, 147, 249), Comment: (98, 114, 164), Operator: (255, 121, 198),
           Name.Class: (80, 250, 123)}


def colour(tok):
    while tok not in PALETTE and tok.parent is not None:
        tok = tok.parent
    return PALETTE.get(tok, (230, 230, 240))


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ the code, rendered once
CODE = (HERE.parent / "neon_name.py").read_text()
LH = 36


def render_code():
    lines = CODE.splitlines()
    img = Image.new("RGB", (1000, LH * (len(lines) + 2)), PANEL)
    d = ImageDraw.Draw(img)
    x, y = 70, 8
    for i in range(len(lines)):
        d.text((8, 8 + i * LH), f"{i + 1:>3}", font=mono, fill=(90, 90, 115))
    for tok, val in lex(CODE, PythonLexer()):
        parts = val.split("\n")
        for k, part in enumerate(parts):
            if k:
                y += LH
                x = 70
            if part:
                f = mono_b if tok in Keyword else mono
                d.text((x, y), part, font=f, fill=colour(tok))
                x += d.textlength(part, font=f)
    return img


CODE_IMG = render_code()
LINE_OF = {s: i for i, s in enumerate(CODE.splitlines())}


def find_line(snippet):
    for i, s in enumerate(CODE.splitlines()):
        if snippet in s:
            return i
    return 0


SCROLL = [(0.0, 0), (1.4, find_line("FONT = {") - 2), (2.8, find_line("def rose(") - 3),
          (4.6, find_line("5. the name, letter by letter") - 4)]


def scroll_at(t):
    for (t0, l0), (t1, l1) in zip(SCROLL, SCROLL[1:]):
        if t <= t1:
            return (l0 + (l1 - l0) * smooth((t - t0) / (t1 - t0))) * LH
    return SCROLL[-1][1] * LH


# ------------------------------------------------------------------ helpers
def centred(d, y, text, font, fill, shadow=True):
    w = d.textlength(text, font=font)
    if shadow:
        d.text(((W - w) / 2 + 3, y + 3), text, font=font, fill=(0, 0, 0))
    d.text(((W - w) / 2, y), text, font=font, fill=fill)


def glow_text(img, xy, text, font, fill, radius=14, strength=2):
    layer = Image.new("RGB", img.size, (0, 0, 0))
    ImageDraw.Draw(layer).text(xy, text, font=font, fill=fill)
    g = layer.filter(ImageFilter.GaussianBlur(radius))
    base = np.asarray(img).astype(np.int32) + np.asarray(g).astype(np.int32) * strength + np.asarray(layer).astype(np.int32)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


def hook(d, t, alpha=1.0):
    c = lambda v: tuple(int(x * alpha) for x in v)
    centred(d, 92, "Type your name.", pop_b(66), c((255, 255, 255)))
    centred(d, 176, "Python draws it in neon.", pop_b(66), c((90, 235, 215)))


def editor(t, term_h):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    hook(d, t)
    x0, y0, x1, y1 = 30, 320, 1050, 1640
    d.rounded_rectangle([x0, y0, x1, y1], 22, fill=PANEL, outline=(60, 55, 90), width=2)
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse([x0 + 24 + i * 34, y0 + 20, x0 + 44 + i * 34, y0 + 40], fill=c)
    d.rounded_rectangle([x0 + 140, y0 + 12, x0 + 380, y0 + 50], 10, fill=(40, 36, 60))
    d.text((x0 + 162, y0 + 17), "neon_name.py", font=mono, fill=(240, 240, 250))
    code_h = int(y1 - y0 - 70 - term_h)
    sy = int(scroll_at(t))
    crop = CODE_IMG.crop((0, sy, 1000, sy + code_h))
    img.paste(crop, (x0 + 10, y0 + 62))
    d.line([x0, y0 + 58, x1, y0 + 58], fill=(60, 55, 90), width=2)
    centred(d, 1680, "just 2 imports:  turtle + colorsys", pop_r(36), (170, 165, 200), shadow=False)
    return img, d, (x0, y1 - term_h, x1, y1)


TYPED = "python neon_name.py"


def terminal(img, d, box, t):
    x0, y0, x1, y1 = box
    if y1 - y0 < 10:
        return
    d.rectangle([x0 + 2, y0, x1 - 2, y1 - 2], fill=(8, 7, 14))
    d.line([x0, y0, x1, y0], fill=(90, 80, 140), width=3)
    d.text((x0 + 24, y0 + 14), "TERMINAL", font=mono_b, fill=(150, 140, 190))
    ty = y0 + 70
    tt = t - T_B - 0.35
    n = int(np.clip(tt / 0.055, 0, len(TYPED)))
    caret = int(t * 2.5) % 2 == 0
    d.text((x0 + 24, ty), "$ ", font=term, fill=(80, 250, 123))
    d.text((x0 + 24 + d.textlength("$ ", font=term), ty), TYPED[:n], font=term, fill=(240, 240, 250))
    t_enter = T_B + 0.35 + len(TYPED) * 0.055 + 0.25
    if t < t_enter:
        if caret:
            cx = x0 + 24 + d.textlength("$ " + TYPED[:n], font=term)
            d.rectangle([cx + 2, ty + 4, cx + 20, ty + 40], fill=(240, 240, 250))
        return
    ty2 = ty + 56
    prompt = "Enter your name: "
    d.text((x0 + 24, ty2), prompt, font=term, fill=(139, 233, 253))
    t_name = t_enter + 0.5
    m = int(np.clip((t - t_name) / 0.16, 0, len(NAME)))
    px = x0 + 24 + d.textlength(prompt, font=term)
    d.text((px, ty2), NAME[:m], font=term, fill=(255, 121, 198))
    if m < len(NAME) or t < t_name + len(NAME) * 0.16 + 0.35:
        if caret:
            cx = px + d.textlength(NAME[:m], font=term)
            d.rectangle([cx + 2, ty2 + 4, cx + 20, ty2 + 40], fill=(240, 240, 250))
    else:
        d.text((x0 + 24, ty2 + 56), "drawing RAHUL in neon ...", font=term, fill=(150, 140, 190))


def typing_times():
    ts = [T_B + 0.35 + k * 0.055 for k in range(len(TYPED))]
    t_enter = T_B + 0.35 + len(TYPED) * 0.055 + 0.25
    t_name = t_enter + 0.5
    names = [t_name + k * 0.16 for k in range(len(NAME))]
    return ts, t_enter, names, t_name + len(NAME) * 0.16 + 0.35


# ------------------------------------------------------------------ the turtle window
class Recording:
    def __init__(self, path):
        self.cap = cv2.VideoCapture(str(path))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.cache = {}

    def at(self, sec):
        i = int(min(max(sec * self.fps, 0), self.n - 1))
        if i not in self.cache:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, fr = self.cap.read()
            if not ok:
                return self.cache[max(self.cache)]
            self.cache = {i: cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)}
        return self.cache[i]


def turtle_window(rec, t):
    sec = REC_START + (t - T_C)
    fr = rec.at(min(sec, rec.n / rec.fps - 0.1))
    img = Image.fromarray(fr)
    img = img.crop((3, 83, W - 3, H - 3)).resize((W, H - 80), Image.LANCZOS)
    out = Image.new("RGB", (W, H), (30, 28, 44))
    out.paste(img, (0, 80))
    d = ImageDraw.Draw(out)
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse([24 + i * 34, 30, 44 + i * 34, 50], fill=c)
    d.text((W / 2 - 230, 26), "Python Turtle Graphics · Neon Garden", font=mono, fill=(220, 220, 235))
    return out, d


def end_card(img, d, t):
    k = smooth((t - T_D) / 0.7)
    a = np.asarray(img).astype(np.float32)
    yy = np.arange(H)[:, None]
    band = np.clip(1 - np.abs(yy - 1000) / 380, 0, 1) ** 0.5          # keep the sign bright
    a *= (1 - 0.55 * k * (1 - band))[..., None]
    img = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(img)
    c = lambda v, f=1.0: tuple(int(x * k * f) for x in v)
    centred(d, 430, "Want YOUR name", pop_b(76), c((255, 255, 255)))
    centred(d, 520, "in neon?", pop_b(76), c((255, 255, 255)))
    k2 = smooth((t - T_D - 0.8) / 0.6)
    if k2 > 0:
        f = pop_b(80)
        txt = "Comment your name"
        w = d.textlength(txt, font=f)
        img = glow_text(img, ((W - w) / 2, 1420), txt, f, tuple(int(v * k2) for v in (185, 150, 255)), 16, 2)
        d = ImageDraw.Draw(img)
        bob = 10 * np.sin((t - T_D) * 5)
        ax, ay = W / 2, 1550 + bob
        d.polygon([(ax - 34, ay), (ax + 34, ay), (ax, ay + 40)], fill=tuple(int(v * k2) for v in (90, 235, 215)))
    k3 = smooth((t - T_D - 1.6) / 0.6)
    if k3 > 0:
        centred(d, 1630, "I'll reply with your code", pop_r(44), tuple(int(v * k3) for v in (235, 230, 255)))
        centred(d, 1690, "+ your own neon video", pop_r(44), tuple(int(v * k3) for v in (235, 230, 255)))
    return img


# ------------------------------------------------------------------ frames
def frame(rec, t):
    if t < T_C:
        th = 0 if t < T_B else int(470 * smooth((t - T_B) / 0.45))
        img, d, box = editor(t, th)
        terminal(img, d, box, t)
        # a quick flash into the turtle window
        if t > T_C - 0.25:
            a = np.asarray(img).astype(np.float32) * (1 - (t - (T_C - 0.25)) / 0.25 * 0.9)
            img = Image.fromarray(a.astype(np.uint8))
    else:
        img, d = turtle_window(rec, t)
        if t < T_C + 0.3:
            a = np.asarray(img).astype(np.float32) * ((t - T_C) / 0.3)
            img = Image.fromarray(a.astype(np.uint8))
        if t < T_C + 2.6:
            k = smooth((t - T_C) / 0.4) * (1 - smooth((t - T_C - 2.1) / 0.5))
            centred(d, 300, "it draws itself,", pop_b(54), tuple(int(v * k) for v in (255, 255, 255)))
            centred(d, 370, "stroke by stroke", pop_b(54), tuple(int(v * k) for v in (90, 235, 215)))
        if t >= T_D:
            img = end_card(img, d, t)
    a = np.asarray(img)
    if t > DUR - 0.5:
        a = (a.astype(np.float32) * (DUR - t) / 0.5).astype(np.uint8)
    return a


# ------------------------------------------------------------------ sound
def soundtrack(path):
    rng = np.random.default_rng(2)
    m = S.Mix(DUR + 1)
    SR = S.SR
    bpm = 92
    beat = 60 / bpm
    A = 220.0
    chords = [(A, A * 1.19, A * 1.5, A * 1.78), (A * 0.8, A * 1.0, A * 1.2, A * 1.5),
              (A * 0.89, A * 1.12, A * 1.33, A * 1.68), (A * 0.75, A * 0.94, A * 1.12, A * 1.5)]
    t = 0.0
    k = 0
    while t < DUR:
        ch = chords[k % 4]
        d = beat * 4
        tt = S.tt(d + 1)
        pad = sum(np.sin(2 * np.pi * f * tt + rng.uniform(0, 6)) + 0.3 * np.sin(4 * np.pi * f * tt) for f in ch) / 6
        m.add(t, S.low(pad, 1800) * S.env(d + 1, 0.3, 0.8), 0.32)
        for b in range(4):
            tb = t + b * beat
            kt = S.tt(0.35)
            kick = np.sin(2 * np.pi * np.cumsum(50 * (1 + 2 * np.exp(-kt / 0.03))) / SR) * np.exp(-kt / 0.12)
            if b in (0, 2) and tb > 0.4:
                m.add(tb, kick, 0.55)
            if b in (1, 3):
                m.add(tb, S.band(rng.normal(0, 1, int(0.2 * SR)), 1500, 6000) * np.exp(-S.tt(0.2) / 0.05), 0.25)
            ht = S.tt(0.06)
            m.add(tb + beat / 2, S.band(rng.normal(0, 1, len(ht)), 6000, 12000) * np.exp(-ht / 0.012), 0.18)
        t += d
        k += 1
    # typing
    ts, t_enter, names, t_done = typing_times()
    for tk in ts + names:
        ct = S.tt(0.05)
        m.add(tk, S.band(rng.normal(0, 1, len(ct)), 1500, 7000) * np.exp(-ct / 0.007) * 0.6, 0.6, pan=rng.uniform(-0.2, 0.2))
    for te in (t_enter, t_done):
        ct = S.tt(0.12)
        m.add(te, (S.band(rng.normal(0, 1, len(ct)), 400, 3000) * np.exp(-ct / 0.02)
                   + np.sin(2 * np.pi * 120 * ct) * np.exp(-ct / 0.03)) * 0.8, 0.7)
    # into the turtle window
    m.add(T_C - 0.6, S.whoosh(1.4, rng), 0.5)
    # neon hum while it draws; a shimmer for the frame and vines, bells as the flowers bloom, a chime per letter
    dd = T_D - T_C
    ht = S.tt(dd)
    hum = (np.sin(2 * np.pi * 100 * ht) + 0.4 * np.sin(2 * np.pi * 200 * ht) + 0.15 * np.sin(2 * np.pi * 300 * ht)) * 0.025
    m.add(T_C, hum * S.env(dd, 0.5, 1.0), 0.6)
    off = T_C - REC_START
    sh = S.tt(4.5)
    shimmer = S.band(rng.normal(0, 1, len(sh)), 4000, 11000) * np.sin(np.pi * sh / 4.5) ** 2 * 0.05
    m.add(off + 1.6, shimmer, 0.6)
    for i, tb_ in enumerate(np.linspace(off + 6.0, off + 9.0, 6)):
        m.add(tb_, S.bell([660, 784, 880, 988, 1175, 1320][i], 2.0) * 0.5, 0.35, pan=(i - 2.5) * 0.2)
    penta = np.array([1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2]) * 880
    for i, tl in enumerate(np.linspace(off + 9.4, off + 13.2, len(NAME))):
        m.add(tl, S.bell(penta[i % 6], 1.5) * 0.5, 0.35, pan=(i - 2) * 0.15)
        cr = S.tt(0.08)
        m.add(tl - 0.05, rng.normal(0, 1, len(cr)) * np.exp(-cr / 0.01) * 0.25, 0.3)
    # power on
    zt = S.tt(0.6)
    zap = (S.band(rng.normal(0, 1, len(zt)), 200, 5000) * np.exp(-zt / 0.08) + np.sin(2 * np.pi * 80 * zt) * np.exp(-zt / 0.2))
    m.add(T_C + REC_DRAWN - REC_START - 0.35, zap * 0.6, 0.7)
    # call to action
    m.add(T_D + 0.8, S.bell(1320, 2.5) * 0.6, 0.5)
    m.add(T_D + 0.8, S.bell(1760, 2.5) * 0.4, 0.4)
    tr = m.master()
    tt = np.arange(len(tr)) / SR
    tr *= np.clip((DUR - tt) / 0.6, 0, 1)[:, None]
    S.write(path, tr[: int(DUR * SR)])


def main():
    rec_path, out = sys.argv[1], Path(sys.argv[2])
    rec = Recording(rec_path)
    wav = out.with_suffix(".wav")
    soundtrack(str(wav))
    if "--still" in sys.argv:
        for s in sys.argv[sys.argv.index("--still") + 1:]:
            Image.fromarray(frame(rec, float(s))).save(out.parent / f"still_{s}.png")
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        p.stdin.write(frame(rec, i / FPS).tobytes())
    p.stdin.close()
    p.wait()
    wav.unlink()
    print("done", out)


if __name__ == "__main__":
    main()
