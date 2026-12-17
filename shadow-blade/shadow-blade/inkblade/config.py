from dataclasses import dataclass


@dataclass
class Config:
    # window / output
    width: int = 540
    height: int = 960
    fps: int = 60
    fullscreen: bool = False

    # look
    hud: bool = True
    trail: float = 0.22           # motion smear of the ink (0 = crisp)
    ink: float = 1.7              # how strongly dots darken / colour the paper
    fog: float = 1.0              # front fog strength
    leaves: int = 70              # drifting maple leaves
    seed: int = 11

    # story
    duration: float = 20.0        # length of one performance (seconds)
    loop: bool = False            # replay the performance forever
    quote: str = "When shadow|and blade unite,|no enemy stands."   # '|' = line break
    quote_at: float = 12.6        # when the quote starts to gather
    font: str = ""                # path to a .ttf; empty = bundled Cardo Italic
