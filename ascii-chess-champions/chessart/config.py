from dataclasses import dataclass


@dataclass
class Config:
    width: int = 540
    height: int = 960
    cell_w: int = 9               # one character cell at 1080 wide (120 columns)
    cell_h: int = 16
    fps: int = 60
    fullscreen: bool = False
    theme: str = "color"          # color | phosphor | amber
    glow: float = 0.5
    ply_time: float = 0.62        # seconds per move in the game
    card_time: float = 2.5        # seconds per champion
    seed: int = 3
    part: str = "champions"     # this project renders the World Champions
