from dataclasses import dataclass


@dataclass
class Config:
    # window / output
    width: int = 540
    height: int = 960
    fps: int = 60
    fullscreen: bool = False

    # look
    theme: str = "saffron"
    bloom: bool = True
    hud: bool = True
    span: float = 0.84            # screen width covered by 2 world units
    y_anchor: float = 0.0         # world y shown at screen centre
    trail: float = 0.30           # 0 = crisp dots, 0.9 = long smears (spin streaks)
    exposure: float = 1.5

    # chakra
    seed: int = 7
    time_scale: float = 1.5       # 1.5 -> fully formed in 16 s (the keyframes span 24 s)
    loop: bool = False            # form -> spin -> dissolve -> reform
    hold_seconds: float = 5.0
    density: float = 1.0          # dot count multiplier
    spokes: int = 16
    teeth: int = 32
    max_spin: float = 2.4         # rad/s at full power
    sparks: int = 1200            # spark pool size
    spark_rate: float = 110.0     # grinder sparks per second at full spin
    ember_rate: float = 30.0      # rising embers per second once flames are lit
