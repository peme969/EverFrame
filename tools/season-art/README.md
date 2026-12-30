# Season artwork

The 3D scenes behind the spring, summer and autumn banners. Nothing here runs in the daily update:
`draw.py` only uses the finished pictures in `assets/`.

| File | What it does |
| --- | --- |
| `textures.py`, `textures2.py` | Leaf and petal textures |
| `art.py` | Falling petals and leaves |
| `bars.py`, `lib.py` | What lies on the bar and what fills it |
| `compose.py`, `compose2.py` | Skies, glass, light and shadow |
| `layers.py` | Writes `scene.webp` and `full.webp` for each season |

`run.sh` does all of it. Two more finished designs are here but unused: `spring_meadow` and
`summer_ocean`. To use one, swap its name in `run.sh` and `layers.py`.
