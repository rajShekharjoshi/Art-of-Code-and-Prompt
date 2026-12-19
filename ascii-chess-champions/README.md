# 👑 ASCII Chess: the 19 World Chess Champions

Every **undisputed World Chess Champion**, from **#1 Wilhelm Steinitz (1886)** to **#19 Javokhir Sindarov (2026)**,
as ASCII honour cards in **coloured characters** (a 120 × 120 grid at 1080 × 1920, about 57 s).

It opens on a big "WORLD CHAMPIONS" title. Each card then **decodes in from scrambled characters**: a king emblem,
the champion's number, the name in **big ASCII letters**, full name, country, reign(s), and a **1886–2026 timeline**
that highlights that reign. It ends with the **roll call** of all nineteen and a note on the 1993–2006 split title.

Part of **Art of Code & Prompt**. Companion project: `ascii-chess-immortal-game`.

## ✨ Details

| Feature | Details |
|---|---|
| **Champions data** | `chessart/champions.py`: number, name, country and every reign (Alekhine, Botvinnik with several). Current as of December 2026. |
| **Big lettering** | Names typeset with a real font, then turned into `#`, `*`, `.` by coverage. |
| **Decode reveal** | Each card resolves from random glyphs into place. |
| **Timeline** | 1886–2026 strip with that champion's reign drawn in `=`. |
| **Themes** | `color` (default), `phosphor` (green terminal), `amber` (CRT). |

## 🚀 Run it

```bash
pip install numpy opencv-python pillow chess pygame-ce imageio-ffmpeg
python main.py                                                 # interactive window
python main.py --export world_champions.mp4 --size 1080x1920    # the Reel (~57 s)
python main.py --export champions_amber.mp4 --theme amber
```

| Flag | Default | Meaning |
|---|---|---|
| `--size` | `1080x1920` | Output size |
| `--theme` | `color` | `color`, `phosphor`, `amber` |
| `--glow` | `0.5` | Glow round bright characters |
| `--card-time` | `2.5` | Seconds per champion card |
| `--export FILE` | – | Render to MP4, no window |
| `--seconds` | whole film | Export length |

### Window controls

`SPACE` pause · `ENTER` restart · `←` `→` skip 3 s · `T` theme · `R` record · `S` screenshot · `F` fullscreen · `ESC` quit

Tests: `python -m pytest tests` (19 champions in order, Sindarov current; every part renders).
