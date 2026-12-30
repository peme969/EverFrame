"""The website preview must draw the same ice as the real banner."""
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

import winter

FRACTIONS = ["0", "0.05", "0.0607", "0.288", "0.5", "0.83", "0.95", "0.99", "1"]
X, Y, W, H = 684, 694, 1278, 106  # REGION in site/pour.js


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_website_matches_renderer(tmp_path):
    scene = Image.open(winter.ASSETS / "scene.png")
    (tmp_path / "empty.raw").write_bytes(scene.crop((X, Y, X + W, Y + H)).convert("RGBA").tobytes())
    (tmp_path / "ice.raw").write_bytes(Image.open(winter.ASSETS / "ice.png").convert("RGBA").tobytes())
    subprocess.run(["node", Path(__file__).with_name("pour_runner.mjs"), tmp_path, *FRACTIONS], check=True)
    for f in FRACTIONS:
        img = np.asarray(scene).astype(np.float32)
        winter._draw_fill(img, float(f))
        ours = np.frombuffer((tmp_path / f"{f}.raw").read_bytes(), np.uint8).reshape(H, W, 4)[..., :3]
        assert np.abs(ours - img[Y:Y + H, X:X + W]).max() <= 1, f"different at {f}"
        img[Y:Y + H, X:X + W] = np.asarray(scene)[Y:Y + H, X:X + W]
        assert (img == np.asarray(scene)).all(), "the ice reaches outside REGION"
