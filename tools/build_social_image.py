"""Draws site/img/share.jpg (1200x630), the picture shown when the website is shared:
one full bar that runs through all four seasons.

    python tools/build_social_image.py
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import draw  # noqa: E402

W, H, SCALE = 1200, 630, 2
LEFT, TOP, WIDTH = 585, 353, 1410          # the part of the banner that is used
SLANT = 120                                # the seams lean like the stripe in the logo


def art(season):
    img = draw._load(f"{season}/scene.png" if season == "winter" else f"{season}/scene.webp")[..., :3]
    if season == "winter":
        draw._pour_ice(img, 1)
        draw._draw_icicles(img)
    else:
        draw._reveal(img, season, 1)
    height = round(WIDTH * H / W)
    crop = Image.fromarray(img.clip(0, 255).round().astype(np.uint8)).crop((LEFT, TOP, LEFT + WIDTH, TOP + height))
    return crop.resize((W * SCALE, H * SCALE), Image.LANCZOS)


def main():
    out = art("winter")
    for i, season in enumerate(("spring", "summer", "autumn"), 1):
        x, lean = W * SCALE * i / 4, SLANT * SCALE / 2
        mask = Image.new("L", out.size)
        ImageDraw.Draw(mask).polygon([(x + lean, 0), (out.width, 0), out.size, (x - lean, out.height)], fill=255)
        out.paste(art(season), (0, 0), mask)
        ImageDraw.Draw(out).line([(x + lean, 0), (x - lean, out.height)], fill=(255, 255, 255), width=3 * SCALE)
    # Darken the sky behind the words.
    y = np.linspace(0, 1, out.height)[:, None, None]
    shade = 1 - 0.62 * np.clip((0.46 - y) / 0.12, 0, 1) - 0.55 * np.clip((y - 0.64) / 0.12, 0, 1)
    out = Image.fromarray((np.asarray(out) * shade).astype(np.uint8)).resize((W, H), Image.LANCZOS)

    d = ImageDraw.Draw(out)
    icon = Image.open(ROOT / "assets/brand/everframe-icon.png").convert("RGBA").resize((156, 156), Image.LANCZOS)
    title = ImageFont.truetype(str(ROOT / "fonts/Lato-Medium.ttf"), 104)
    line = ImageFont.truetype(str(ROOT / "fonts/Lato-Medium.ttf"), 47)
    start = (W - icon.width - 28 - d.textlength("EverFrame", font=title)) / 2
    out.paste(icon, (round(start), 72), icon)
    d.text((start + icon.width + 28, 150), "EverFrame", font=title, fill="white", anchor="lm")
    d.text((W / 2, 523), "A YouTube banner that updates itself every day", font=line, fill="white", anchor="mm")
    out.save(ROOT / "site/img/share.jpg", quality=88, optimize=True, progressive=True)


if __name__ == "__main__":
    main()
