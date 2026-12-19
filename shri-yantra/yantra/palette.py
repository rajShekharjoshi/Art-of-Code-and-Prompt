"""Cool, calm colour themes (RGB 0..255)."""
import numpy as np

THEMES = {
    # rose at the bindu, through violet and periwinkle, to cyan; mint and sky lotuses (default)
    "aurora": dict(
        bg=((5, 8, 22), (14, 18, 48)), lines=(232, 242, 255), bindu=(255, 228, 248),
        chambers=[(0.0, (255, 122, 196)), (0.32, (196, 118, 255)), (0.62, (110, 146, 255)), (1.0, (64, 214, 232))],
        circle=(196, 178, 255), lotus8=((126, 242, 214), (58, 186, 168)), lotus16=((120, 186, 255), (62, 112, 214)),
        trivritta=((206, 186, 255), (156, 210, 255), (124, 240, 222)), bhupura=(112, 222, 255), marma=(255, 255, 255)),
    # deep sea: aqua, teal and blue
    "ocean": dict(
        bg=((2, 10, 20), (6, 26, 44)), lines=(224, 248, 255), bindu=(220, 255, 255),
        chambers=[(0.0, (120, 255, 240)), (0.35, (70, 210, 240)), (0.7, (60, 140, 240)), (1.0, (70, 90, 220))],
        circle=(140, 220, 255), lotus8=((110, 250, 220), (40, 170, 170)), lotus16=((100, 170, 255), (40, 90, 200)),
        trivritta=((150, 230, 255), (110, 200, 255), (90, 160, 240)), bhupura=(90, 210, 240), marma=(230, 255, 255)),
    # lotus: blush, lilac and pearl
    "lotus": dict(
        bg=((14, 6, 20), (34, 14, 44)), lines=(255, 240, 250), bindu=(255, 250, 255),
        chambers=[(0.0, (255, 150, 200)), (0.35, (240, 140, 240)), (0.7, (190, 150, 255)), (1.0, (150, 180, 255))],
        circle=(240, 190, 255), lotus8=((255, 190, 225), (200, 100, 170)), lotus16=((210, 180, 255), (130, 100, 210)),
        trivritta=((255, 200, 235), (230, 190, 255), (200, 200, 255)), bhupura=(240, 180, 255), marma=(255, 255, 255)),
    # emerald: jade, mint and a touch of gold
    "emerald": dict(
        bg=((2, 14, 10), (8, 32, 26)), lines=(236, 255, 240), bindu=(255, 246, 200),
        chambers=[(0.0, (255, 226, 130)), (0.3, (170, 240, 140)), (0.65, (70, 220, 170)), (1.0, (40, 180, 200))],
        circle=(160, 240, 200), lotus8=((150, 255, 200), (50, 170, 120)), lotus16=((120, 230, 230), (40, 140, 150)),
        trivritta=((200, 255, 210), (150, 240, 220), (120, 220, 240)), bhupura=(120, 240, 200), marma=(255, 250, 220)),
}


def gradient(stops, u):
    """Colour along a list of (position, rgb) stops; u in 0..1 (array)."""
    u = np.clip(np.asarray(u, float), 0, 1)
    pos = np.array([s[0] for s in stops])
    cols = np.array([s[1] for s in stops], float)
    return np.stack([np.interp(u, pos, cols[:, c]) for c in range(3)], -1)
