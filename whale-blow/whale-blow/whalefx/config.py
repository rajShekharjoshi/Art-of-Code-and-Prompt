from dataclasses import dataclass


@dataclass
class Config:
    width: int = 540
    height: int = 960
    fps: int = 60
    fullscreen: bool = False

    theme: str = "ocean"
    bloom: bool = True
    hud: bool = True
    span: float = 1.0             # screen width covered by 2 world units
    y_anchor: float = 0.0
    trail: float = 0.35           # soft motion trails
    exposure: float = 1.25

    seed: int = 5
    density: float = 1.0          # dot count multiplier
    surface: float = 0.55         # height of the sea surface in world units (screen centre = 0)
    duration: float = 22.0        # one performance: glide, surface, blow, fluke, dive
    loop: bool = False
    speed: float = 1.0            # time scale of the performance
    yaw: float = 0.38             # how much we see the whale from the side (radians)
