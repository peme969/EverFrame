"""Copies the banner artwork and settings to the website, for the live preview.

Run it after changing settings.toml, or anything in assets/ or fonts/:

    pip install -r requirements.txt fonttools brotli
    python tools/build_site_assets.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ART, OUT = ROOT / "assets", ROOT / "site" / "banner"
sys.path.insert(0, str(ROOT))
import draw  # noqa: E402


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


def settings():
    data = {"handle": draw.HANDLE, "timezone": draw.TIMEZONE, "goals": draw.GOALS, "seasons": draw.SEASONS, "looks": draw.LOOKS}
    return ("// Made from settings.toml by tools/build_site_assets.py. Change it there.\n"
            f"export default {json.dumps(data)};\n")


def main():
    for season in draw.LOOKS:
        (OUT / season).mkdir(parents=True, exist_ok=True)
        scene = next((ART / season).glob("scene.*"))
        Image.open(scene).convert("RGB").save(OUT / season / "scene.webp", quality=86, method=6)
        if season != "winter":
            # Browsers change colors under transparency, so the mask is its own picture.
            full = Image.open(ART / season / "full.webp")
            full.convert("RGB").save(OUT / season / "full.webp", quality=90, method=6)
            full.getchannel("A").save(OUT / season / "seen.webp", quality=80, method=6)
    Image.open(ART / "badge.png").save(OUT / "badge.webp", lossless=True, method=6)
    for name in ("ice", "icicles"):
        Image.open(ART / "winter" / f"{name}.png").save(OUT / "winter" / f"{name}.webp", lossless=True, method=6)
    # The light layers go below zero, so they are 16-bit numbers and not pictures.
    # Order and sizes must match readGlow in site/pour.js.
    glow = np.load(ART / "winter" / "glow.npz")
    (OUT / "winter" / "glow.bin").write_bytes(b"".join(glow[k].astype("<i2").tobytes() for k in ("tip", "rim", "flake")))
    (ROOT / "site" / "settings.js").write_text(settings(), encoding="utf-8")
    font("DejaVuSerif.ttf", "count.woff2", "EverFrame Count", "0123456789,/ ")
    font("Lato-Medium.ttf", "label.woff2", "EverFrame Label",
         "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:%+-\u2212\u00b7@_/")
    for f in sorted(p for p in OUT.rglob("*") if p.is_file()):
        print(f"{f.stat().st_size:>8,}  {f.relative_to(OUT)}")


if __name__ == "__main__":
    main()
