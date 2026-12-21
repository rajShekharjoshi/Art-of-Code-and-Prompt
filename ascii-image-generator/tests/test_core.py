import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from asciigen import CHARSETS, Options, convert
from asciigen.core import detect_background


def disc(bg=(245, 238, 222), fg=(220, 60, 90), size=600):
    im = Image.new("RGB", (size, size), bg)
    ImageDraw.Draw(im).ellipse([150, 150, 450, 450], fill=fg)
    return im


def test_background_detected_and_kept_exactly():
    out, _ = convert(disc(), Options(cols=80))
    a = np.asarray(out)
    assert out.size == (600, 600)
    assert tuple(a[5, 5]) == (245, 238, 222) and tuple(a[-5, -5]) == (245, 238, 222)


def test_characters_take_the_image_colour():
    out, lines = convert(disc(), Options(cols=80, boost=1.0))
    a = np.asarray(out).reshape(-1, 3).astype(int)
    ink = a[np.abs(a - [245, 238, 222]).sum(1) > 60]
    assert len(ink) > 1000
    r, g, b = ink.mean(0)
    assert r > g + 40 and r > b + 40                       # reddish, like the disc
    assert lines[0].strip() == "" and any(l.strip() for l in lines)


def test_transparent_input_gives_transparent_output():
    im = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([100, 100, 300, 300], fill=(40, 160, 255, 255))
    out, _ = convert(im, Options(cols=60))
    a = np.asarray(out)
    assert out.mode == "RGBA" and a[3, 3, 3] == 0 and a[..., 3].max() == 255


def test_photo_mode_for_busy_backgrounds():
    rng = np.random.default_rng(0)
    im = Image.fromarray(rng.integers(0, 255, (300, 300, 3), dtype=np.uint8))
    assert detect_background(np.asarray(im), with_share=True)[1] < 0.55
    opt = Options(cols=50)
    convert(im, opt)
    assert opt._mode == "photo"


def test_every_charset_and_text_mode_render():
    for name in CHARSETS:
        out, _ = convert(disc(), Options(cols=40, charset=name))
        assert out.size == (600, 600)
    out, lines = convert(disc(), Options(cols=40, text="HELLO "))
    assert set("".join(lines)) <= set("HELO ")


def test_small_images_are_scaled_up_for_readable_characters():
    out, _ = convert(disc(size=200), Options(cols=100))
    assert out.width >= 700
