#!/usr/bin/env python3
"""Render the seasonal channel banner and optionally publish it to YouTube."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from PIL import Image, ImageDraw, ImageFont

import winter

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "banner.png"
W, H = 2560, 1440
SAFE = (507, 508, 2053, 931)  # approximate 1546 x 423 all-device safe area
TZ = ZoneInfo("America/Chicago")
THEMES = {
    "winter": ((13, 31, 39), (76, 111, 103), (205, 226, 225), (35, 59, 59), (93, 77, 67)),
    "spring": ((25, 53, 42), (112, 145, 93), (235, 179, 164), (48, 79, 54), (99, 75, 57)),
    "summer": ((34, 67, 44), (190, 151, 78), (213, 224, 133), (56, 94, 52), (111, 80, 51)),
    "fall": ((46, 34, 29), (145, 81, 48), (228, 154, 68), (101, 60, 40), (82, 57, 47)),
}


def season_for(date: datetime) -> str:
    month = date.month
    return "spring" if 3 <= month <= 5 else "summer" if 6 <= month <= 8 else "fall" if 9 <= month <= 11 else "winter"


def font(size: int, serif: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    choices = (["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"] if mono else
               ["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"] if serif else
               ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for candidate in choices:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def render(config: dict, subscribers: int) -> None:
    now = datetime.now(TZ)
    season = season_for(now)
    if season == "winter":
        goal = winter.goal_for(subscribers, max(1, int(config.get("goal", 500))))
        winter.render(subscribers, goal, now).save(OUT, "PNG", optimize=True)
        print(f"Rendered {OUT} ({W}x{H}); season=winter; subscribers={subscribers}; goal={goal}")
        return
    sky, horizon, accent, foliage, cottage = THEMES[season]
    img = Image.new("RGB", (W, H), sky)
    px = img.load()
    for y in range(H):
        t = y / H
        c = tuple(round(sky[i] * (1 - t) + horizon[i] * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    d = ImageDraw.Draw(img, "RGBA")
    # Soft distant hills give each preset a full illustrated landscape.
    for layer in range(5):
        pts = [(0, int(H * (.53 + layer * .075)))]
        for x in range(0, W + 1, 50):
            yy = int(H * (.53 + layer * .075) + 39 * __import__("math").sin(x * .006 + layer * 1.7))
            pts.append((x, yy))
        pts += [(W, H), (0, H)]
        col = foliage if layer % 2 else accent
        d.polygon(pts, fill=(*col, 85 + layer * 23))
    # Cozy cottage sits outside the safe area so the message remains legible.
    hx, hy = 1940, 705
    d.rectangle((hx, hy, hx + 250, hy + 165), fill=(*cottage, 255))
    d.polygon([(hx - 30, hy), (hx + 120, hy - 105), (hx + 280, hy)], fill=(47, 39, 35, 255))
    for wx in (hx + 42, hx + 175):
        d.rectangle((wx, hy + 40, wx + 35, hy + 87), fill=(245, 192, 111, 255))
    d.rectangle((hx + 100, hy + 95, hx + 145, hy + 165), fill=(45, 38, 32, 255))
    # Framing trees and drifting seasonal particles.
    import random
    rng = random.Random(now.strftime("%Y-%m-%d"))
    for side in (0, W):
        for i in range(12):
            x = side + (i * 43 if side == 0 else -i * 43)
            y = 330 + (i % 4) * 105
            r = 65 + (i % 3) * 16
            d.rectangle((x - 12, y + 35, x + 12, H), fill=(*foliage, 210))
            d.ellipse((x-r, y-r, x+r, y+r), fill=(*foliage, 180))
    for _ in range(95):
        x, y = rng.randrange(W), rng.randrange(H)
        r = rng.choice((3, 4, 5, 7))
        if season == "winter":
            d.ellipse((x-r, y-r, x+r, y+r), fill=(235, 245, 241, rng.randrange(95, 205)))
        else:
            d.ellipse((x-r, y-r*2, x+r, y+r*2), fill=(*accent, rng.randrange(85, 185)))

    design = config.get("design", "capsule")
    goal = winter.goal_for(subscribers, max(1, int(config.get("goal", 500))))
    pct = min(1, max(0, subscribers / goal))
    headline = str(config.get("headline", "Growing together"))[:50]
    font_style = config.get("font", "modern")
    title_font = font(88, serif=font_style == "editorial", mono=font_style == "mono")
    body_font = font(43, mono=font_style == "mono")
    small_font = font(31, mono=True)
    cx = W // 2
    def centered(text: str, y: int, f: ImageFont.ImageFont, fill=(246, 246, 232, 255)) -> None:
        box = d.textbbox((0, 0), text, font=f)
        d.text((cx - (box[2] - box[0]) // 2, y), text, font=f, fill=fill, stroke_width=2, stroke_fill=(14, 25, 19, 100))
    centered(headline, 615, title_font)
    centered(f"{subscribers:,} subscribers", 729, body_font)
    bx, by, bw, bh = 940, 825, 680, 23
    d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=12, fill=(239, 244, 222, 80))
    fillw = int(bw * pct)
    if design == "segments":
        for i in range(24):
            x = bx + i * (bw / 24)
            color = (*accent, 255) if i / 24 < pct else (239, 244, 222, 65)
            d.rounded_rectangle((int(x), by, int(x + bw / 24 - 8), by + bh), radius=6, fill=color)
    elif design == "dots":
        for i in range(35):
            x = bx + int(i * bw / 34)
            color = (*accent, 255) if i / 34 <= pct else (239, 244, 222, 80)
            d.ellipse((x - 8, by + 3, x + 8, by + 19), fill=color)
    elif design == "ring":
        d.arc((cx - 72, by - 95, cx + 72, by + 49), -90, 270, fill=(239, 244, 222, 70), width=13)
        d.arc((cx - 72, by - 95, cx + 72, by + 49), -90, -90 + int(360 * pct), fill=accent, width=13)
        centered(f"{round(pct*100)}%", by - 54, font(37, mono=True))
    else:
        d.rounded_rectangle((bx, by, bx + fillw, by + bh), radius=12, fill=accent)
    if bool(config.get("showGoal", True)):
        # A custom goal name only describes the configured goal, not later ones.
        custom = config.get("goalName") if goal == int(config.get("goal", 500)) else None
        goal_name = str(custom or f"{goal:,} subscribers")[:60]
        centered(f"{goal_name}  ·  {max(0, goal-subscribers):,} to go", 905, small_font, (242, 243, 228, 235))
    centered(f"A LITTLE MORE, EVERY DAY  ·  {season.upper()}", 974, font(26, mono=True), (242, 243, 228, 205))
    img.save(OUT, "PNG", optimize=True)
    print(f"Rendered {OUT} ({W}x{H}); season={season}; subscribers={subscribers}; progress={pct:.1%}")


def fetch_subscribers(channel_id: str) -> int:
    key = os.environ["YOUTUBE_API_KEY"]
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "statistics", "id": channel_id, "key": key}, timeout=30)
    r.raise_for_status()
    items = r.json().get("items", [])
    if not items:
        raise RuntimeError("YouTube API returned no channel for YOUTUBE_CHANNEL_ID")
    return int(items[0]["statistics"]["subscriberCount"])


def api(method: str, url: str, **kwargs) -> dict:
    r = requests.request(method, url, timeout=120, **kwargs)
    if not r.ok:
        hint = ""
        if "invalid_grant" in r.text:
            hint = " The refresh token expired or was revoked: run get_token.py and update YOUTUBE_REFRESH_TOKEN."
        raise RuntimeError(f"{url} returned {r.status_code}: {r.text[:1500]}{hint}")
    return r.json()


def own_branding(headers: dict, channel_id: str) -> dict:
    items = api("GET", "https://www.googleapis.com/youtube/v3/channels", headers=headers,
                params={"part": "brandingSettings", "mine": "true"}).get("items", [])
    match = next((item for item in items if item["id"] == channel_id), None)
    if not match:
        raise RuntimeError("The signed-in Google account is not the channel in YOUTUBE_CHANNEL_ID. Run get_token.py and pick that channel.")
    return match.get("brandingSettings", {})


def upload(channel_id: str) -> None:
    token = api("POST", "https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    })
    headers = {"Authorization": f"Bearer {token['access_token']}"}
    before = own_branding(headers, channel_id).get("image", {}).get("bannerExternalUrl")
    uploaded = api("POST", "https://www.googleapis.com/upload/youtube/v3/channelBanners/insert",
                   params={"uploadType": "media"}, headers={**headers, "Content-Type": "image/png"},
                   data=OUT.read_bytes())
    # The upload is documented to set the banner by itself. Check that it did.
    for _ in range(6):
        time.sleep(5)
        now = own_branding(headers, channel_id).get("image", {}).get("bannerExternalUrl")
        if now and now != before:
            print("YouTube channel banner updated.")
            return
    # Otherwise attach it explicitly. This request clears any channel setting it
    # leaves out (description, keywords...), so send the current ones back too.
    api("PUT", "https://www.googleapis.com/youtube/v3/channels", params={"part": "brandingSettings"},
        headers=headers, json={"id": channel_id, "brandingSettings": {
            "channel": own_branding(headers, channel_id)["channel"],
            "image": {"bannerExternalUrl": uploaded["url"]}}})
    print("YouTube channel banner updated through channel settings.")


def record_history(config: dict, subscribers: int) -> None:
    """Keep one successful scheduled upload entry per Central calendar day."""
    path = ROOT / "site" / "history.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(path.read_text()) if path.exists() else {"updates": []}
    today = datetime.now(TZ).date().isoformat()
    updates = data.setdefault("updates", [])
    entry = {
        "date": today,
        "season": season_for(datetime.now(TZ)),
        "subscribers": subscribers,
        "goal": winter.goal_for(subscribers, max(1, int(config.get("goal", 500)))),
        "result": "success",
    }
    updates[:] = [item for item in updates if item.get("date") != today]
    updates.append(entry)
    updates.sort(key=lambda item: item.get("date", ""), reverse=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def updated_today() -> bool:
    path = ROOT / "site" / "history.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    today = datetime.now(TZ).date().isoformat()
    return any(item.get("date") == today for item in data.get("updates", []))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upload", action="store_true", help="Upload the rendered image to the authorized channel")
    parser.add_argument("--force", action="store_true", help="Upload now, whatever the time (for manual dispatch)")
    args = parser.parse_args()
    now = datetime.now(TZ)
    # GitHub often starts scheduled jobs late, so accept any morning hour, once a day.
    if args.upload and not args.force and (now.hour >= 12 or updated_today()):
        print(f"Skip: it is {now:%H:%M} in America/Chicago, or today's banner is already up.")
        return 0
    config = json.loads((ROOT / "design.json").read_text())
    channel_id = os.environ.get("YOUTUBE_CHANNEL_ID", "").strip()
    if args.upload and not channel_id:
        raise RuntimeError("Set the YOUTUBE_CHANNEL_ID repository variable")
    subscribers = fetch_subscribers(channel_id) if args.upload else int(config.get("subscribers", 144))
    render(config, subscribers)
    if args.upload:
        upload(channel_id)
        record_history(config, subscribers)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
