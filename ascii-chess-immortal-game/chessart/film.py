"""The whole film, frame by frame, as a 120 x 120 grid of coloured characters.

  Part 1  THE IMMORTAL GAME   Anderssen vs Kieseritzky, London 1851: the board assembles, all 45 moves
                              are played (pieces slide; captured pieces burst into characters), CHECKMATE.
  Part 2  WORLD CHESS CHAMPIONS  one card per champion, #1 Steinitz (1886) to #19 Sindarov (2026): number,
                              name in big ASCII letters, country, reigns and a 1886-2026 timeline; then the
                              roll call of all nineteen.
"""
import colorsys

import chess
import cv2
import numpy as np

from .bigtext import banner
from .champions import CHAMPIONS, FIDE_SPLIT, reign_text
from .glyphs import Atlas, Grid
from .pieces import KING, SPRITES

COLS = ROWS = 120
SQ_W, SQ_H = 12, 7
BX, BY = (COLS - 8 * SQ_W) // 2, 17
WHITE_P = np.float32([246, 236, 206])
BLACK_P = np.float32([240, 112, 92])
DIM = np.float32([120, 128, 160])
TXT = np.float32([232, 236, 250])
GOLD = np.float32([255, 205, 110])

IMMORTAL = ("e4 e5 f4 exf4 Bc4 Qh4+ Kf1 b5 Bxb5 Nf6 Nf3 Qh6 d3 Nh5 Nh4 Qg5 Nf5 c6 g4 Nf6 Rg1 cxb5 h4 Qg6 "
            "h5 Qg5 Qf3 Ng8 Bxf4 Qf6 Nc3 Bc5 Nd5 Qxb2 Bd6 Bxg1 e5 Qxa1+ Ke2 Na6 Nxg7+ Kd8 Qf6+ Nxf6 Be7#").split()


def ease(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def accent(i, n=19):
    r, g, b = colorsys.hsv_to_rgb((0.12 + i / n * 0.85) % 1.0, 0.55, 1.0)
    return np.float32([r * 255, g * 255, b * 255])


class Film:
    def __init__(self, cfg):
        self.cfg = cfg
        self.cw, self.ch = max(3, cfg.width // COLS), max(5, cfg.height // ROWS)
        self.atlas = Atlas(self.cw, self.ch)
        self.rng = np.random.default_rng(cfg.seed)

        # the game, checked move by move by python-chess
        b = chess.Board()
        self.plies = []
        for i, san in enumerate(IMMORTAL):
            mv = b.parse_san(san)
            cap = b.piece_at(mv.to_square)
            before = b.copy()
            b.push(mv)
            self.plies.append(dict(san=san, move=mv, before=before, after=b.copy(), cap=cap,
                                   check=b.is_check(), mate=b.is_checkmate()))
        assert self.plies[-1]["mate"]

        # timeline
        P = cfg.ply_time
        self.G0 = 3.4
        self.G1 = self.G0 + len(self.plies) * P           # last move lands
        self.M1 = self.G1 + 3.6                           # checkmate shown
        self.C0 = self.M1 + 1.8                           # first champion card
        self.C1 = self.C0 + len(CHAMPIONS) * cfg.card_time
        self.END = self.C1 + 7.5
        self.INTRO = 2.2                                  # champions film: title hold before the first card
        self.part = getattr(cfg, "part", "full")
        self.duration = {"game": self.M1 + 0.4, "champions": self.INTRO + self.END - self.C0}.get(self.part, self.END)

        # big lettering, made once
        cw, ch = self.cw, self.ch
        self.title = banner("THE IMMORTAL GAME", 114, 8, cw, ch, font="DejaVuSans-Bold.ttf")
        self.mate = banner("CHECKMATE", 92, 9, cw, ch, font="DejaVuSans-Bold.ttf")
        self.wcc = banner("WORLD CHAMPIONS", 114, 8, cw, ch, font="DejaVuSans-Bold.ttf")
        self.cards = [self._card(i) for i in range(len(CHAMPIONS))]

    # ------------------------------------------------------------------ helpers
    def _paste(self, g, codes, row, col, rgb, cov=None):
        r, c = codes.shape
        rr = slice(max(0, row), min(ROWS, row + r)); cc = slice(max(0, col), min(COLS, col + c))
        sub = codes[rr.start - row: rr.stop - row, cc.start - col: cc.stop - col]
        m = sub != 32
        g.code[rr, cc][m] = sub[m]
        shade = 1.0 if cov is None else (0.55 + 0.6 * np.clip(cov[rr.start - row: rr.stop - row, cc.start - col: cc.stop - col], 0, 1))
        col_ = np.asarray(rgb, np.float32) * (shade[..., None] if cov is not None else 1.0)
        g.rgb[rr, cc][m] = (col_[m] if cov is not None else col_)

    def _center_paste(self, g, big, row, rgb):
        codes, cov = big
        self._paste(g, codes, row, (COLS - codes.shape[1]) // 2, rgb, cov)

    def _sprite(self, g, piece, row, col, rgb):
        for i, line in enumerate(SPRITES[piece.symbol().lower()]):
            ink = [j for j, c_ in enumerate(line) if c_ != " "]
            for j, chr_ in enumerate(line):
                r, c = row + i, col + j
                if not (0 <= r < ROWS and 0 <= c < COLS):
                    continue
                if chr_ != " ":
                    g.code[r, c] = ord(chr_); g.rgb[r, c] = rgb
                elif ink and ink[0] < j < ink[-1]:                # clear the square inside the piece's outline
                    g.code[r, c] = 32

    def _sq_rc(self, sq):
        f, r = chess.square_file(sq), chess.square_rank(sq)
        return BY + (7 - r) * SQ_H, BX + f * SQ_W

    def _type(self, text, secs, cps=40):
        n = int(max(0, secs) * cps)
        return text[:n] + ("_" if n < len(text) and int(secs * 6) % 2 == 0 else "")

    # ------------------------------------------------------------------ part 1: the game
    def _board(self, g, t, appear=1.0, hl=()):
        for sq in chess.SQUARES:
            r0, c0 = self._sq_rc(sq)
            light = (chess.square_file(sq) + chess.square_rank(sq)) % 2 == 1
            d = (chess.square_file(sq) + (7 - chess.square_rank(sq))) / 14
            if appear < 1 and d > appear * 1.2:
                continue
            for i in range(SQ_H):
                for j in range(SQ_W):
                    if light and i % 2 == 1 and j % 3 == 1:
                        g.code[r0 + i, c0 + j] = ord("."); g.rgb[r0 + i, c0 + j] = (96, 88, 70)
                    elif not light:
                        g.code[r0 + i, c0 + j] = ord("/" if (i + j) % 2 == 0 else ":"); g.rgb[r0 + i, c0 + j] = (48, 62, 118)
            if sq in hl:
                g.rgb[r0:r0 + SQ_H, c0:c0 + SQ_W] = g.rgb[r0:r0 + SQ_H, c0:c0 + SQ_W] * 0.3 + np.float32([40, 170, 160])
        r0, c0, r1, c1 = BY - 1, BX - 1, BY + 8 * SQ_H, BX + 8 * SQ_W     # a frame that leaves the squares alone
        g.write(r0, c0, "+" + "-" * (c1 - c0 - 1) + "+", DIM * 0.8)
        g.write(r1, c0, "+" + "-" * (c1 - c0 - 1) + "+", DIM * 0.8)
        for r in range(r0 + 1, r1):
            g.write(r, c0, "|", DIM * 0.8); g.write(r, c1, "|", DIM * 0.8)
        for f in range(8):
            g.write(BY + 8 * SQ_H + 1, BX + f * SQ_W + SQ_W // 2, "abcdefgh"[f], DIM)
        for r in range(8):
            g.write(BY + (7 - r) * SQ_H + SQ_H // 2, BX - 3, str(r + 1), DIM)

    def _pieces(self, g, board, skip=()):
        for sq, pc in board.piece_map().items():
            if sq in skip:
                continue
            r0, c0 = self._sq_rc(sq)
            self._sprite(g, pc, r0 + 1, c0 + 1, WHITE_P if pc.color else BLACK_P)

    def _movelist(self, g, upto):
        lines = []
        for i in range(0, upto, 2):
            w = self.plies[i]["san"]
            bl = self.plies[i + 1]["san"] if i + 1 < upto else ""
            lines.append(f"{i // 2 + 1:>2}. {w:<7}{bl:<7}")
        r0 = BY + 8 * SQ_H + 4
        shown = lines[-24:]
        for k, ln in enumerate(shown):
            colk, rowk = divmod(k, 8)
            g.write(r0 + rowk * 2, BX + colk * 33, ln, TXT * (0.55 + 0.45 * (k == len(shown) - 1)))

    def _game(self, g, t):
        P = self.cfg.ply_time
        a = ease((t - 0.3) / 1.2)
        self._center_paste(g, self.title, 3, GOLD * (0.3 + 0.7 * a))
        g.write(11, 0, self._type("Adolf Anderssen  vs  Lionel Kieseritzky   *   London, 1851", t - 0.9, 50), TXT * 0.85, "center")
        g.write(13, 0, self._type("the most celebrated attacking game in chess history", t - 1.8, 55), DIM, "center")

        if t < self.G0:                                                     # the board assembles, pieces drop in
            self._board(g, t, appear=ease((t - 1.0) / 1.6))
            drop = (t - 2.5) / 0.8
            if drop > 0:
                for sq, pc in chess.Board().piece_map().items():
                    r0, c0 = self._sq_rc(sq)
                    k = ease(drop - (sq % 8) * 0.04)
                    if k > 0:
                        self._sprite(g, pc, int(r0 + 1 - (1 - k) * 4), c0 + 1, (WHITE_P if pc.color else BLACK_P) * k)
            return

        i = min(len(self.plies) - 1, int((t - self.G0) / P))
        local = (t - self.G0) - i * P
        ply = self.plies[i]
        md = 0.48 * P
        k = ease(local / md)
        mv = ply["move"]
        self._board(g, t, hl=(mv.from_square, mv.to_square) if k > 0 else ())
        if k < 1:
            self._pieces(g, ply["before"], skip=(mv.from_square,) + ((mv.to_square,) if k > 0.85 else ()))
            pc = ply["before"].piece_at(mv.from_square)
            (r0, c0), (r1, c1) = self._sq_rc(mv.from_square), self._sq_rc(mv.to_square)
            lift = np.sin(np.pi * k) * 2.0
            self._sprite(g, pc, int(round(r0 + (r1 - r0) * k - lift)) + 1, int(round(c0 + (c1 - c0) * k)) + 1,
                         (WHITE_P if pc.color else BLACK_P) * (1.0 + 0.25 * np.sin(np.pi * k)))
        else:
            self._pieces(g, ply["after"])
        # captured pieces burst into characters
        for j in range(max(0, i - 2), i + 1):
            pj = self.plies[j]
            if pj["cap"] is None:
                continue
            age = (t - self.G0) - j * P - 0.85 * md
            if 0 < age < 1.0:
                self._burst(g, pj["cap"], pj["move"].to_square, age, j)
        # check flash on the king
        after = ply["after"] if k >= 1 else ply["before"]
        if after.is_check():
            ksq = after.king(after.turn)
            r0, c0 = self._sq_rc(ksq)
            if int(t * 8) % 2 == 0 or after.is_checkmate():
                g.rgb[r0:r0 + SQ_H, c0:c0 + SQ_W] = np.maximum(g.rgb[r0:r0 + SQ_H, c0:c0 + SQ_W], np.float32([200, 40, 40]) * 0.6)
        self._movelist(g, i + (1 if k >= 1 else 0))
        side = "Black" if after.turn == chess.BLACK else "White"
        status = "CHECKMATE  1-0" if after.is_checkmate() else (f"{side} to move" + ("   +  CHECK" if after.is_check() else ""))
        g.write(ROWS - 6, 0, status, GOLD if after.is_check() else DIM, "center")

    def _burst(self, g, piece, sq, age, seed):
        rng = np.random.default_rng(seed * 7 + 1)
        r0, c0 = self._sq_rc(sq)
        rgb = WHITE_P if piece.color else BLACK_P
        for i, line in enumerate(SPRITES[piece.symbol().lower()]):
            for j, chr_ in enumerate(line):
                if chr_ == " ":
                    continue
                v = rng.normal(0, 1, 2) * np.array([5.0, 9.0]) + np.array([-3.0, 0.0])
                r = int(round(r0 + 1 + i + v[0] * age + 6 * age * age))
                c = int(round(c0 + 1 + j + v[1] * age))
                if 0 <= r < ROWS and 0 <= c < COLS:
                    g.code[r, c] = ord(chr_ if age < 0.4 else ".*'`"[int(age * 10) % 4])
                    g.rgb[r, c] = rgb * (1 - age) + np.float32([255, 220, 150]) * 0.3 * (1 - age)

    def _checkmate(self, g, t):
        self._game(g, min(t, self.G1 + 0.01))
        k = (t - self.G1 - 0.3) / 0.5
        if k <= 0:
            return
        r0, r1 = 33, 51
        g.box(r0, 8, r1, COLS - 9, GOLD * 0.7)
        flash = 1.0 + 0.6 * max(0.0, 1 - (t - self.G1 - 0.3) / 0.6)
        self._center_paste(g, self.mate, r0 + 2, np.minimum(np.float32([255, 90, 70]) * flash, 255))
        g.write(r0 + 13, 0, self._type("1 - 0   *   23. Be7#   *   Anderssen sacrificed both rooks, a bishop and his queen", t - self.G1 - 1.0, 60), TXT, "center")
        g.write(r0 + 15, 0, self._type("and mated with three minor pieces", t - self.G1 - 2.2, 60), DIM, "center")

    # ------------------------------------------------------------------ part 2: the champions
    def _card(self, i):
        n, short, full, country, reigns = CHAMPIONS[i]
        cw, ch = self.cw, self.ch
        g = Grid(ROWS, COLS)
        acc = accent(i)
        g.write(5, 0, "W O R L D   C H E S S   C H A M P I O N S", DIM, "center")
        g.write(7, 0, "the undisputed line  *  1886 - 2026", DIM * 0.7, "center")
        for k, line in enumerate(KING):                                    # the king emblem
            g.write(12 + k, (COLS - len(line)) // 2, line, acc * 0.9)
        num = banner(f"No. {n}", 60, 8, cw, ch, font="DejaVuSans-Bold.ttf")
        self._center_paste(g, num, 28, acc)
        name = banner(short, 112, 11, cw, ch)
        self._center_paste(g, name, 40, TXT)
        g.write(55, 0, full, TXT, "center")
        g.write(57, 0, country, DIM * 1.1, "center")
        g.write(60, 0, "World Champion  " + reign_text(reigns), acc, "center")
        # timeline 1886 - 2026
        c0, c1, row = 10, 109, 68
        span = lambda y: int(round(c0 + (y - 1886) / (2026 - 1886) * (c1 - c0)))
        g.write(row, c0, "-" * (c1 - c0 + 1), DIM * 0.6)
        for y in range(1890, 2027, 20):
            g.write(row + 1, span(y) - 2, str(y), DIM * 0.7)
            g.write(row, span(y), "+", DIM * 0.8)
        for j, ch_ in enumerate(CHAMPIONS):
            for a, b in ch_[4]:
                x0, x1 = span(a), span(b if b else 2026)
                if j == i:
                    g.write(row, x0, "=" * max(1, x1 - x0 + 1), acc)
                    g.write(row - 1, x0, "v", acc)
                else:
                    for x in range(x0, x1 + 1, 2):
                        g.write(row, x, ".", DIM * 0.9)
        # a chessboard strip at the foot
        for r in range(2):
            for c in range(COLS):
                if ((c // 4) + r) % 2 == 0:
                    g.write(ROWS - 10 + r, c, "#", DIM * 0.35)
        g.write(ROWS - 5, 0, f"{n} / 19", DIM * 0.8, "center")
        return g

    def _cards(self, g, t):
        T = self.cfg.card_time
        i = min(len(CHAMPIONS) - 1, int((t - self.C0) / T))
        local = t - self.C0 - i * T
        card = self.cards[i]
        rng = np.random.default_rng(int(t * 30))
        reveal = 0.05 + (np.arange(COLS)[None, :] / COLS) * 0.45 + np.random.default_rng(i).random((ROWS, COLS)) * 0.2
        shown = local >= reveal
        scramble = (~shown) & (card.code != 32) & (local >= reveal - 0.25)
        g.code[:] = np.where(shown, card.code, 32)
        g.rgb[:] = np.where(shown[..., None], card.rgb, 0)
        n = scramble.sum()
        g.code[scramble] = rng.integers(33, 127, n)
        g.rgb[scramble] = accent(i) * 0.8

    def _rollcall(self, g, t):
        k = t - self.C1
        self._center_paste(g, self.wcc, 4, GOLD * ease(k / 0.8))
        g.write(12, 0, "19 undisputed champions  *  1886 - 2026", TXT * 0.85, "center")
        for i, (n, short, full, country, reigns) in enumerate(CHAMPIONS):
            line = f"{n:>2}  {full:<22}{reign_text(reigns):<32}"
            g.write(17 + i * 4, 0, self._type(line, k - 0.4 - i * 0.16, 90), accent(i) if i == 18 else TXT * 0.9, "center")
        g.write(96, 0, self._type(FIDE_SPLIT, k - 4.0, 90)[:118], DIM * 0.8, "center")
        if k > 5.2:
            g.write(108, 0, "Art of Code & Prompt", GOLD * ease((k - 5.2) / 0.8), "center")

    # ------------------------------------------------------------------ frame
    def render(self, t):
        g = Grid(ROWS, COLS)
        if self.part == "champions":
            if t < self.INTRO:                                             # opening title
                k = t / self.INTRO
                self._center_paste(g, self.wcc, 52, GOLD * ease(k * 2.5))
                g.write(64, 0, self._type("the 19 undisputed world chess champions  *  1886 - 2026", t - 0.5, 60), TXT * 0.85, "center")
                return self._finish(g)
            t = self.C0 + (t - self.INTRO)
        if t < self.G1:
            self._game(g, t)
        elif t < self.M1:
            self._checkmate(g, t)
        elif t < self.C0:                                                  # dissolve into the champions
            self._checkmate(g, self.M1 - 0.01)
            k = (t - self.M1) / (self.C0 - self.M1)
            m = np.random.default_rng(int(t * 30)).random((ROWS, COLS)) < k * 1.2
            g.code[m] = 32
            self._center_paste(g, self.wcc, 56, GOLD * ease(k * 2) * (1 - ease((k - 0.7) / 0.3)))
        elif t < self.C1:
            self._cards(g, t)
        else:
            self._rollcall(g, t)
        return self._finish(g)

    def _finish(self, g):
        img = g.to_image(self.atlas, self.cfg.theme, self.cfg.glow)
        if img.shape[1] != self.cfg.width or img.shape[0] != self.cfg.height:
            img = cv2.resize(img, (self.cfg.width, self.cfg.height), interpolation=cv2.INTER_AREA)
        return img
