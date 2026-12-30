# Hello, World 🌍

**24,000 hellos in 142 languages build the Earth, country by country, each in its own script.**

A 34-second 1080×1920 reel made entirely from code: no stock footage, no 3D software, no AI images.

| time | what happens |
|---|---|
| 0–1 s | a storm of greetings hangs in space around a night-lit Earth |
| 1–11.6 s | a golden wave starts in India and travels around the planet; each hello flies to a country that speaks it and lands with a flash, while the Earth turns a full circle and live counters tick up |
| 11.6–16.9 s | the camera dives low over India: नमस्ते, नमस्कार, வணக்கம், నమస్కారం, ನಮಸ್ಕಾರ, നമസ്കാരം, নমস্কার, ਸਤ ਸ੍ਰੀ ਅਕਾਲ… each state in its own script |
| 16.9–24 s | glowing great-circle arcs carry a hello between continents: India→USA, Brazil→Japan, Kenya→UK, Australia→France… |
| 24–29 s | the sun rises over the edge of the Earth |
| 29–34 s | the screen types `Hello, World.` |

## How it works

- **Real map**: country shapes come from Natural Earth (world-atlas TopoJSON), decoded and rasterised to a 4096×2048 country map (`hello/geo.py`). The map is cached to `data/country_map.npz` after the first run.
- **Real languages**: 143 greetings with the right fonts (`hello/greetings.py`), mapped to all 241 countries, with regional overrides for Indian states, Tibet, Xinjiang, Quebec, Catalonia, Wales, Hawaii, Navajo Nation, Nunavut, Yoruba and Igbo regions and more. 24,000 points are sampled evenly on the sphere inside countries, so each hello lands where its language is spoken.
- **Photographic globe** (`hello/earth.py`, `hello/film.py`): a per-pixel ray-sphere renderer with a procedural surface (deserts, forests, tundra, ice, ocean shelves), streaked fractal clouds, a soft day/night terminator, ocean sun glint, Fresnel atmosphere rim and an outer halo that turns gold at sunrise.
- **Words on a curved surface**: every hello is an affine sprite in C (`hello/c/sprites.c`, OpenMP). The text axes follow east and south on the sphere, projected through the camera's Jacobian, so words foreshorten correctly toward the edge of the globe. A mip-mapped multi-script atlas keeps tiny and huge words sharp.
- **Glow-ups**: landing flashes, amber city-light colour on the night side, the golden wave ring, bloom, filmic tone mapping, great-circle arcs with occlusion behind the planet, a sunrise flare with lens ghosts.
- **Sound** (`hello/audio.py`): everything is synthesised: space pad chords, a rising shimmer and tiny landing ticks during the wave, whooshes for the dive, a pentatonic chime for each arc, a sunrise swell, and keyboard clicks for the final line.

## Run it

```bash
pip install -r requirements.txt     # also needs ffmpeg and gcc on your PATH
python main.py                      # -> out/hello_world_earth_reel.mp4 (about 12 minutes)
python main.py --scale 0.5          # half-size preview
python main.py --still 2 14 31      # stills at those seconds
python main.py --silent             # no soundtrack
python -m pytest -q tests           # 6 tests
```

The C sprite drawer is compiled on first run; if OpenMP isn't available it falls back to a single-thread build.

## Credits

- Country shapes: Natural Earth via [world-atlas](https://github.com/topojson/world-atlas) (public domain data, ISC-licensed package, see `data/LICENSE-world-atlas.txt`)
- Fonts: Noto (SIL Open Font License), Poppins (OFL), DejaVu Sans Mono (free licence); licence files are in `fonts/`
