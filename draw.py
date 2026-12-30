"""Draws the banner (2560x1440) in the style of the current season.

To preview any count:

    python draw.py --subs 312 --change 50
    python draw.py --subs 312 --season summer
    python draw.py --subs 503 --goal 500      the day a goal is reached

Winter's ice is poured in from parts by _pour_ice. The other seasons have a scene
with an empty bar and a picture of the full bar, and _reveal shows as much of the
full one as needed. site/pour.js has a copy of both functions for the website.
Change them together: tests/test_pour.py fails if they stop matching.
"""
import argparse
import json
import tomllib
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
ASSETS, FONTS = ROOT / "assets", ROOT / "fonts"

SETTINGS = tomllib.loads((ROOT / "settings.toml").read_text(encoding="utf-8"))
HANDLE = SETTINGS["handle"]
TIMEZONE = SETTINGS["timezone"]
GOALS = sorted(SETTINGS["goals"])
SEASONS = SETTINGS["seasons"]          # season: the month-day it starts
LOOKS = json.loads((ASSETS / "looks.json").read_text(encoding="utf-8"))

# Bar geometry in pixels, measured from the original artwork.
BAR_LEFT, BAR_RIGHT = 684, 1872
TOP, RIM_TOP = 701, 694
STRAIGHT_LEFT, STRAIGHT_RIGHT = 720, 1837
CAP = 36                      # corner radius of the ice
MIN_FILL = 2 * CAP
# The other seasons: the picture of the full bar starts here, and the tube has this shape.
FULL_X, FULL_Y = 560, 560
MIDDLE, RADIUS, MIN_REVEAL = 739, 38.5, 77

# Everything lines up with the ends of the bar, inside the centered 1544x423 area
# that YouTube shows on every device (x 508 to 2052, y 509 to 931).
TEXT_LEFT, TEXT_RIGHT = 692, 1868

GREEN, RED, NEUTRAL = (74, 222, 128), (255, 107, 107), (196, 208, 221)
MINUS = "\u2212"


def goal_for(subs, before=None):
    """The goal to show. Pass the previous count as `before`, so the day a goal
    is reached shows it as a full bar. The next goal takes over the day after."""
    if before is not None:
        reached = [g for g in GOALS if before < g <= subs]
        if reached:
            return reached[-1]
    return next((g for g in GOALS if g > subs), GOALS[-1])


def season_for(day):
    """The season on this date. Early January still belongs to the last one of the year before."""
    started = [(start, name) for name, start in SEASONS.items() if start <= f"{day:%m-%d}"]
    return max(started or [(start, name) for name, start in SEASONS.items()])[1]


def _load(name):
    return np.asarray(Image.open(ASSETS / name)).astype(np.float32)


def _smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def _reveal(img, season, fraction):
    """Show the full bar up to a rounded tip. Both pictures already share everything
    around the bar, so only the tip needs its own light."""
    full = _load(f"{season}/full.webp")
    seen = full[..., 3] / 255          # less where leaves and shadows cover the bar
    h, w = seen.shape
    area = img[FULL_Y:FULL_Y + h, FULL_X:FULL_X + w]
    glow, edge = (np.array(LOOKS[season][k], np.float32) for k in ("glow", "edge"))
    tip = BAR_LEFT + max(round((BAR_RIGHT - BAR_LEFT) * min(max(fraction, 0), 1)), MIN_REVEAL)

    y, x = np.mgrid[FULL_Y:FULL_Y + h, FULL_X:FULL_X + w].astype(np.float32)
    tube = np.hypot(x - np.clip(x, BAR_LEFT + RADIUS, BAR_RIGHT - RADIUS), y - MIDDLE) - RADIUS
    fill = np.hypot(x - np.clip(x, BAR_LEFT + RADIUS, tip - RADIUS), y - MIDDLE) - RADIUS
    in_tube, in_fill = np.clip(0.5 - tube, 0, 1), np.clip(0.5 - fill, 0, 1)
    show = in_fill * in_tube + _smooth(tip + 45, tip - 45, x) * (1 - in_tube)
    area += (full[..., :3] - area) * show[..., None]
    if fraction >= 1:                  # the picture of the full bar has its own end
        return
    at_tip = in_tube * seen * np.clip((x - (tip - RADIUS)) / 20, 0, 1)
    height = np.abs(y - MIDDLE) / RADIUS
    area *= (1 - 0.42 * np.exp(np.minimum(fill, 0) / 7) * at_tip * in_fill)[..., None]
    rim = 0.8 * np.exp(-((fill + 1.4) / 1.25) ** 2) * at_tip * (1 - 0.35 * height)
    area += (edge - area) * rim[..., None]
    ahead = 0.5 * np.exp(-np.maximum(x - tip, 0) / 34) * _smooth(1.05, 0.2, height) * (1 - in_fill)
    area += glow * (ahead * at_tip)[..., None]
    np.clip(img, 0, 255, out=img)


def _pour_ice(img, fraction):
    """Pour ice into the empty tube, with its glow and rim tint."""
    ice = _load("winter/ice.png")
    glow = np.load(ASSETS / "winter" / "glow.npz")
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
    ice = _load("winter/icicles.png")
    h, w = ice.shape[:2]
    a = ice[..., 3:] / 255
    area = img[TOP:TOP + h, 1696:1696 + w]
    area[:] = area * (1 - a) + ice[..., :3] * a


def _font(draw, text, name, size, max_width):
    """The font at this size, or smaller if the text would be too wide."""
    f = ImageFont.truetype(str(FONTS / name), size)
    while draw.textlength(text, font=f) > max_width:
        size -= 1
        f = ImageFont.truetype(str(FONTS / name), size)
    return f


def _draw_change(draw, change, since, when):
    """Subscribers gained or lost since the last update, above the bar's right end.

    Returns how much width it used.
    """
    color = GREEN if change > 0 else RED if change < 0 else NEUTRAL
    number = f"{'+' if change > 0 else MINUS if change < 0 else ''}{abs(change):,}"
    days = (when.date() - since).days
    label = "SINCE YESTERDAY" if days == 1 else f"SINCE {since:%b} {since.day}".upper()
    big = _font(draw, number, "Lato-Medium.ttf", 84, 300)
    small = _font(draw, label, "Lato-Medium.ttf", 29, 300)
    draw.text((TEXT_RIGHT, 592), number, font=big, fill=color, anchor="rs")
    draw.text((TEXT_RIGHT, 632), label, font=small, fill=(196, 208, 221), anchor="rs")
    return max(draw.textlength(number, font=big), draw.textlength(label, font=small))


def render(subs, goal=None, when=None, change=None, since=None, season=None):
    """Draw the banner. Leave out change and since when there is no earlier count,
    and season to use the one for the date."""
    goal = goal or goal_for(subs)
    when = when or datetime.now(ZoneInfo(TIMEZONE))
    season = season or season_for(when)
    if season == "winter":
        img = _load("winter/scene.png")
        _pour_ice(img, subs / goal)
        _draw_icicles(img)
    else:
        img = _load(f"{season}/scene.webp")
        _reveal(img, season, subs / goal)

    out = Image.fromarray(img.round().astype(np.uint8))
    badge = Image.open(ASSETS / "badge.png").convert("RGBA")
    out.paste(badge, (TEXT_RIGHT - badge.width, 803), badge)

    d = ImageDraw.Draw(out)
    room = TEXT_RIGHT - TEXT_LEFT
    if change is not None:
        room -= _draw_change(d, change, since, when) + 50
    pct = min(subs / goal * 100, 100)
    # Round down, so the bar never claims 100% before the goal is reached.
    progress = f"SUBSCRIBERS  ·  {int(pct * 10) / 10:.1f}%"
    if subs >= goal:
        progress = f"GOAL REACHED  ·  NEXT: {goal_for(subs):,}" if subs < GOALS[-1] else "GOAL REACHED"
    date = f"{when:%b} {when.day}, {when.year}".upper()
    for y, text, font, size, color, width in [
        (626, f"{subs:,} / {goal:,}", "DejaVuSerif.ttf", 132, (248, 250, 252), room),
        (840, progress, "Lato-Medium.ttf", 37, (232, 238, 244), 660),
        (888, f"{HANDLE}  ·  UPDATED DAILY  ·  {date}", "Lato-Medium.ttf", 30, tuple(LOOKS[season]["small"]), 660),
    ]:
        d.text((TEXT_LEFT, y), text, font=_font(d, text, font, size, width), fill=color, anchor="ls")
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--subs", type=int, required=True)
    p.add_argument("--goal", type=int)
    p.add_argument("--change", type=int, help="Subscribers gained since yesterday, e.g. 50 or -3")
    p.add_argument("--date", help="YYYY-MM-DD, defaults to today")
    p.add_argument("--season", choices=LOOKS, help="Defaults to the season on that date")
    p.add_argument("--out", default="banner.png")
    a = p.parse_args()
    when = datetime.strptime(a.date, "%Y-%m-%d") if a.date else datetime.now(ZoneInfo(TIMEZONE))
    yesterday = when.date() - timedelta(days=1)
    render(a.subs, a.goal, when, a.change, yesterday, a.season).save(a.out, optimize=True)
    print(f"Saved {a.out}")
