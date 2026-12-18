from dataclasses import dataclass


@dataclass
class Config:
    # window / output
    width: int = 540
    height: int = 960
    fps: int = 60
    fullscreen: bool = False

    # look
    theme: str = "swarna"
    bloom: bool = True
    hud: bool = True
    span: float = 0.84            # screen width covered by 2 world units
    y_anchor: float = 0.0         # world y shown at screen centre
    trail: float = 0.32           # 0 = crisp dots, 0.9 = long smears
    exposure: float = 0.62

    # trishul
    seed: int = 11
    density: float = 1.0          # dot count multiplier
    time_scale: float = 1.0       # 1 = the story below in real seconds, 2 = twice as fast
    loop: bool = False            # after the hold: dissolve back to ash and form again
    sparks: int = 2500            # spark / ember pool size
    ember_rate: float = 45.0      # rising motes per second once it is awake
    arcs: int = 5                 # max crawling lightning arcs at full power


# The story (seconds at time_scale 1):
#   0.0 - 1.5   ash drifts in the dark
#   1.0 - 5.6   the shaft gathers from the ash vortex, bottom to top
#   5.6 - 9.2   the fork and the three prongs grow out like molten metal
#   8.6 - 11.8  the ruby and the damaru gather; red ribbons unfurl, the rudraksha mala appears
#  11.0 - 12.2  charge: arcs crawl over the prongs, the trishul trembles
#  12.2         STRIKE: lightning hits the centre prong, the ruby (third eye) blazes, a shockwave,
#               the trishul turns one full circle
#  13.5 - end   awake: the damaru rattles, sound rings, arcs and blue embers
T_STRIKE = 12.2
T_AWAKE = 14.0
T_DISSOLVE = 24.0             # loop mode only
