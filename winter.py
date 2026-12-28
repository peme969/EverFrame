"""Draws the winter banner (2560x1440): snow-capped glass bar filled with ice.

banner.py uses this from December to February. To preview any count:

    python winter.py --subs 312
"""
import argparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
ASSETS, FONTS = ROOT / "assets" / "winter", ROOT / "fonts"

HANDLE = "@peme969"
TIMEZONE = "America/Chicago"

# When a goal is reached, the bar moves on to the next one.
GOALS = [500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000, 100_000,
         250_000, 500_000, 1_000_000, 10_000_000, 100_000_000]

# Bar geometry in pixels, measured from the original artwork.
BAR_LEFT, BAR_RIGHT = 684, 1872
TOP, RIM_TOP = 701, 694
STRAIGHT_LEFT, STRAIGHT_RIGHT = 720, 1837
CAP = 36                      # corner radius of the ice
MIN_FILL = 2 * CAP
CENTER_X = 1280


def goal_for(subs, current=500):
    """The current goal, or the next one up once it has been reached."""
    if subs < current:
        return current
    return next((g for g in GOALS if g > subs), GOALS[-1])


def _load(name):
    return np.asarray(Image.open(ASSETS / name)).astype(np.float32)


def _draw_fill(img, fraction):
    """Pour ice into the empty tube, with its glow and rim tint."""
    ice = _load("ice.png")
    glow = np.load(ASSETS / "glow.npz")
    tip_light = glow["tip"].astype(np.float32)
    rim_light = glow["rim"].astype(np.float32)

    width = round((BAR_RIGHT - BAR_LEFT) * min(max(fraction, 0), 1))
    width = max(width, MIN_FILL)
    tip = BAR_LEFT + width
    body_end = tip - CAP

    empty = img.copy()
    rows = slice(TOP, TOP + ice.shape[0])
    x = np.arange(img.shape[1])

    # Blue tint on the glass rim beside the ice. The snow above stays white.
    span = ((x >= STRAIGHT_LEFT) & (x < body_end)).astype(np.float32)
    span *= np.clip((x - STRAIGHT_LEFT) / 20, 0, 1)
    span *= np.clip((STRAIGHT_RIGHT + 10 - x) / 20, 0, 1)
    # (the scene already has this tint along the top rim up to about x=1050)
    top_span = np.clip((tip + 10 - x) / 50, 0, 1) * np.clip((x - 1010) / 45, 0, 1)
    top_span *= np.clip((STRAIGHT_RIGHT + 10 - x) / 20, 0, 1)
    n_top = TOP - RIM_TOP
    strip = empty[RIM_TOP:TOP]
    not_snow = np.clip((150 - strip.mean(2)) / 30, 0, 1)
    img[RIM_TOP:TOP] += (rim_light[:n_top, None] * top_span[None, :, None]
                         * not_snow[..., None])
    n_bot = len(rim_light) - n_top
    img[TOP:TOP + n_bot] += rim_light[n_top:, None] * span[None, :, None]

    # The ice itself. The round left end is already part of the scene.
    img[rows, STRAIGHT_LEFT:body_end] = \
        ice[:, STRAIGHT_LEFT - BAR_LEFT:body_end - BAR_LEFT]

    # Rounded tip plus the light it throws forward into the glass.
    x0 = tip - CAP
    x1 = min(x0 + tip_light.shape[1], img.shape[1])
    light = tip_light[:, :x1 - x0].copy()
    tip_rows = slice(TOP, TOP + light.shape[0])
    # Fade the forward light where the tube curves shut.
    fade = np.clip((BAR_RIGHT + 4 - np.arange(x0, x1)) / 30, 0, 1)
    fade[:CAP + 1] = 1
    light *= fade[None, :, None]
    # The straight bottom rim does not continue into the curved end.
    cap_x = np.clip((np.arange(x0, x1) - 1825) / 12, 0, 1)
    light[776 - TOP:] *= (1 - cap_x)[None, :, None]
    # In the curved end the glass is brighter, so light the plain tube profile
    # inside the ice instead of stacking light on top of the rim.
    base = empty[tip_rows, x0:x1].copy()
    plain = empty[tip_rows, 1300:1301]
    yy = np.arange(tip_rows.start, tip_rows.stop)[:, None] - 739
    dist = np.hypot(np.maximum(np.arange(x0, x1)[None] - x0, 0), yy)
    inside = np.clip(CAP + 0.5 - dist, 0, 1)[..., None]
    curved = np.clip((np.arange(x0, x1) - 1825) / 10, 0, 1)[None, :, None]
    base = base * (1 - inside * curved) + plain * inside * curved
    img[tip_rows, x0:x1] = base + light

    # A whole snowflake always sits just behind the tip, blended into the ice.
    flake = glow["flake"].astype(np.float32)
    start = max(body_end - flake.shape[1], STRAIGHT_LEFT)
    flake = flake[:, flake.shape[1] - (body_end - start):]
    t = np.clip(np.arange(flake.shape[1]) / 14, 0, 1)[None, :, None]
    img[rows, start:body_end] = img[rows, start:body_end] * (1 - t) + flake * t
    np.clip(img, 0, 255, out=img)


def _draw_icicles(img):
    ice = _load("icicles.png")
    h, w = ice.shape[:2]
    a = ice[..., 3:] / 255
    area = img[TOP:TOP + h, 1696:1696 + w]
    area[:] = area * (1 - a) + ice[..., :3] * a


def _text(draw, y, text, font, size, color, max_width=1200):
    f = ImageFont.truetype(str(FONTS / font), size)
    while draw.textlength(text, font=f) > max_width:
        size -= 1
        f = ImageFont.truetype(str(FONTS / font), size)
    draw.text((CENTER_X, y), text, font=f, fill=color, anchor="ms")


def render(subs, goal=None, when=None):
    goal = goal or goal_for(subs)
    when = when or datetime.now(ZoneInfo(TIMEZONE))
    img = _load("scene.png")
    _draw_fill(img, subs / goal)
    _draw_icicles(img)

    out = Image.fromarray(img.round().astype(np.uint8))
    d = ImageDraw.Draw(out)
    pct = min(subs / goal * 100, 100)
    date = f"{when:%b} {when.day}, {when.year}".upper()
    _text(d, 626, f"{subs:,} / {goal:,}", "DejaVuSerif.ttf", 132, (248, 250, 252))
    _text(d, 837, f"SUBSCRIBERS  ·  {pct:.1f}%", "Lato-Medium.ttf", 35, (232, 238, 244))
    _text(d, 885, f"{HANDLE}  ·  UPDATED DAILY  ·  {date}", "Lato-Medium.ttf", 29,
          (176, 189, 203))
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--subs", type=int, required=True)
    p.add_argument("--goal", type=int)
    p.add_argument("--date", help="YYYY-MM-DD, defaults to today")
    p.add_argument("--out", default="banner.png")
    a = p.parse_args()
    when = datetime.strptime(a.date, "%Y-%m-%d") if a.date else None
    render(a.subs, a.goal, when).save(a.out, optimize=True)
    print(f"Saved {a.out}")
