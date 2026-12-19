# ♟ ASCII Chess: The Immortal Game

**Anderssen vs Kieseritzky, London 1851**, the most celebrated attacking game in chess, played move by move in
**coloured ASCII characters** (a 120 × 120 grid at 1080 × 1920, about 35 s).

The checkered board sweeps in and the pieces drop into place. All **45 moves** are played: pieces slide and lift,
captured pieces **burst into characters**, checks flash on the king, and the move list types itself. It ends on a big
**CHECKMATE** banner: White sacrifices both rooks, a bishop and the queen, and mates with three minor pieces (23. Be7#).

Part of **Art of Code & Prompt**. Companion project: `ascii-chess-champions`.

## ✨ Details

| Feature | Details |
|---|---|
| **Verified game** | Every move is checked by **python-chess**; the final position is confirmed as checkmate (1-0). |
| **Hand-drawn pieces** | King, queen, rook, bishop, knight and pawn as 9 × 5 ASCII sprites; white in ivory, black in coral. |
| **Board** | 12 × 7 characters per square: blue hatching on dark squares, sparse dots on light; the last move is highlighted. |
| **Big lettering** | Title and CHECKMATE are typeset with a real font, then turned into `#`, `*`, `.` by coverage. |
| **Themes** | `color` (default), `phosphor` (green terminal), `amber` (CRT). |

## 🚀 Run it

```bash
pip install numpy opencv-python pillow chess pygame-ce imageio-ffmpeg
python main.py                                              # interactive window
python main.py --export immortal_game.mp4 --size 1080x1920   # the Reel (~35 s)
python main.py --export immortal_green.mp4 --theme phosphor
```

| Flag | Default | Meaning |
|---|---|---|
| `--size` | `1080x1920` | Output size |
| `--theme` | `color` | `color`, `phosphor`, `amber` |
| `--glow` | `0.5` | Glow round bright characters |
| `--ply-time` | `0.62` | Seconds per move |
| `--export FILE` | – | Render to MP4, no window |
| `--seconds` | whole film | Export length |

### Window controls

`SPACE` pause · `ENTER` restart · `←` `→` skip 3 s · `T` theme · `R` record · `S` screenshot · `F` fullscreen · `ESC` quit

Tests: `python -m pytest tests` (the game is legal and ends in mate; sprites; every part renders).
