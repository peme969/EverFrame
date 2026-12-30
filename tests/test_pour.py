"""The website preview must fill the bar the same way as the real banner."""
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

import draw

FRACTIONS = ["0", "0.05", "0.0607", "0.288", "0.5", "0.83", "0.95", "0.99", "1"]
WINTER = (684, 694, 1278, 106)   # REGION in site/pour.js
OTHERS = (560, 560, 1440, 270)   # FULL in site/pour.js


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
@pytest.mark.parametrize("season", draw.LOOKS)
def test_website_matches_renderer(tmp_path, season):
    winter = season == "winter"
    x, y, w, h = WINTER if winter else OTHERS
    scene = Image.open(next((draw.ASSETS / season).glob("scene.*"))).convert("RGB")
    (tmp_path / "empty.raw").write_bytes(scene.crop((x, y, x + w, y + h)).convert("RGBA").tobytes())
    if winter:
        (tmp_path / "ice.raw").write_bytes(Image.open(draw.ASSETS / "winter" / "ice.png").convert("RGBA").tobytes())
    else:
        full = Image.open(draw.ASSETS / season / "full.webp")
        (tmp_path / "full.raw").write_bytes(full.convert("RGBA").tobytes())
        (tmp_path / "seen.raw").write_bytes(full.getchannel("A").tobytes())
    subprocess.run(["node", Path(__file__).with_name("pour_runner.mjs"), tmp_path, season, *FRACTIONS], check=True)
    for f in FRACTIONS:
        img = np.asarray(scene).astype(np.float32)
        if winter:
            draw._pour_ice(img, float(f))
        else:
            draw._reveal(img, season, float(f))
        ours = np.frombuffer((tmp_path / f"{f}.raw").read_bytes(), np.uint8).reshape(h, w, 4)[..., :3]
        assert np.abs(ours - img[y:y + h, x:x + w]).max() <= 1, f"different at {f}"
        img[y:y + h, x:x + w] = np.asarray(scene)[y:y + h, x:x + w]
        assert (img == np.asarray(scene)).all(), "the filling reaches outside its area"
