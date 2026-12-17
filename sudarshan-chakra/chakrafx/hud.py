import pygame

TEXT = (255, 200, 120)
DIM = (210, 130, 50)
HELP = ["CLICK flare   RIGHT-DRAG tilt   SPACE reform   N new chakra",
        "L loop   LEFT/RIGHT scrub   +/- speed   T theme   A orbit",
        "B glow   P pause   S shot   R rec   H hud   F full"]


class Hud:
    def __init__(self):
        self.big = pygame.font.Font(None, 22)
        self.small = pygame.font.Font(None, 18)

    def draw(self, screen, fps, dots, seed, theme, recording, percent, loop, speed, omega):
        h = screen.get_height()
        tag = "  [REC]" if recording else ""
        screen.blit(self.big.render(f"SUDARSHAN CHAKRA{tag}", True, TEXT), (12, 10))
        info = (f"{fps:4.0f} fps   {dots:,} dots   seed {seed}   {theme}   "
                f"formed {percent:3.0f}%   spin {omega:3.1f}   x{speed:.1f}")
        if loop:
            info += "   loop"
        screen.blit(self.small.render(info, True, DIM), (12, 30))
        for i, line in enumerate(HELP):
            screen.blit(self.small.render(line, True, DIM), (12, h - 16 * (len(HELP) - i) - 8))
