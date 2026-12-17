from dataclasses import dataclass


@dataclass
class Config:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    cell_w: int = 14                  # one character cell, in pixels
    cell_h: int = 26
    fov: float = 62.0                 # horizontal field of view (degrees)
    seed: int = 21
    duration: float = 26.0
    glow: float = 0.45                # bloom on bright glyphs

    # words the garden is written with
    path_text: str = ("walk slowly. every flower here was written in code, letter by letter, "
                      "and the wind reads them aloud. ")
    stem_text: str = "grow toward the light and do not hurry "
    sky_text: str = ("the night keeps a diary of everything that blooms "
                     "petal by petal the garden writes itself ")
    command: str = ""                 # optional terminal line typed at the start, e.g. "$ python garden.py"
    status: str = "planting 8 kinds of flowers..."
    quote: str = ""                   # optional closing text, '|' = new line
