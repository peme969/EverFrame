"""Copies the banner artwork into site/banner/ in web formats, for the live preview.

Run it after changing anything in assets/winter/ or fonts/:

    pip install -r requirements.txt fonttools brotli
    python tools/build_site_assets.py
"""
from pathlib import Path

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ART, OUT = ROOT / "assets" / "winter", ROOT / "site" / "banner"


def font(source, target, family, characters):
    f = TTFont(ROOT / "fonts" / source)
    options = subset.Options(flavor="woff2", layout_features=["kern"], name_IDs=[0, 1, 2, 4, 6, 13, 14])
    s = subset.Subsetter(options)
    s.populate(text=characters)
    s.subset(f)
    # Cut-down copies may not keep the original names (see the licenses in fonts/).
    for record in f["name"].names:
        if record.nameID in (1, 4, 6):
            record.string = family.replace(" ", "") if record.nameID == 6 else family
    f.flavor = "woff2"
    f.save(OUT / target)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    Image.open(ART / "scene.png").convert("RGB").save(OUT / "scene.webp", quality=86, method=6)
    for name in ("ice", "icicles", "badge"):
        Image.open(ART / f"{name}.png").save(OUT / f"{name}.webp", lossless=True, method=6)
    # The light layers go below zero, so they are 16-bit numbers and not pictures.
    # Order and sizes must match LAYERS in site/pour.js.
    glow = np.load(ART / "glow.npz")
    (OUT / "glow.bin").write_bytes(b"".join(glow[k].astype("<i2").tobytes() for k in ("tip", "rim", "flake")))
    font("DejaVuSerif.ttf", "count.woff2", "EverFrame Count", "0123456789,/ ")
    font("Lato-Medium.ttf", "label.woff2", "EverFrame Label",
         "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:%+-\u2212\u00b7@_/")
    for f in sorted(OUT.iterdir()):
        print(f"{f.stat().st_size:>8,}  {f.name}")


if __name__ == "__main__":
    main()
