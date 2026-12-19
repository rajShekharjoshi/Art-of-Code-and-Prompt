from dataclasses import dataclass


@dataclass
class Config:
    # window / output
    width: int = 540
    height: int = 960
    fps: int = 60
    fullscreen: bool = False

    # look
    theme: str = "surya"
    bloom: bool = True
    hud: bool = True
    span: float = 0.66            # screen width covered by 2 world units (the medallion is ~2.6 wide)
    y_anchor: float = 0.0         # world y shown at screen centre
    trail: float = 0.30           # 0 = crisp dots, 0.9 = long smears
    exposure: float = 0.48

    # medallion
    seed: int = 11
    density: float = 1.0          # dot count multiplier
    time_scale: float = 1.0       # 1 = the story below in real seconds, 2 = twice as fast
    sparks: int = 3000            # spark / ember pool size
    ember_rate: float = 60.0      # rising embers per second off the flames once awake
    chant: float = 1.6            # seconds between Om pulses once awake


# The story (seconds at time_scale 1):
#   0.0 - 1.5   ash drifts in the dark
#   1.0 - 4.6   the sun ring gathers from a swirling vortex of ash, sweeping round the circle
#   4.2 - 7.6   flames ignite and grow outward from the ring like molten fire
#   6.4 - 10.0  the Om gathers from the ash, left to right, as if written in light
#   9.8 - 11.0  the chandrabindu (crescent and dot) forms last, with a flash
#  11.0 - 12.2  resonance: the Om hums, sound rings ripple out, everything trembles
#  12.2         AWAKENING: the bindu blazes, a shockwave, god rays burst, the medallion turns once
#  14.0 - end   alive: the sun wheel turns, flames flicker, the Om pulses with every chant
T_AWAKE = 12.2
T_ALIVE = 14.0
