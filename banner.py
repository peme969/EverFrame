#!/usr/bin/env python3
"""Draw the channel banner with the live subscriber count and publish it.

    python banner.py --upload           once per Central day (used by the schedule)
    python banner.py --upload --force   right now

Each run leaves three files in out/ for the workflow to publish: the full banner,
the banner YouTube is serving afterwards, and a short report for the dashboard.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import requests
from PIL import Image

import winter

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "out"
OUT = OUT_DIR / "banner-full.png"
LIVE = OUT_DIR / "youtube-live.png"
REPORT = OUT_DIR / "report.json"
HISTORY = ROOT / "history.json"
TZ = ZoneInfo(winter.TIMEZONE)


def debug(message: str) -> None:
    """Shown only when the run has GitHub's debug logging turned on."""
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::debug::{message}", flush=True)


def fetch_channel(channel_id: str) -> dict:
    key = os.environ["YOUTUBE_API_KEY"]
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet,statistics", "id": channel_id, "key": key}, timeout=30)
    r.raise_for_status()
    items = r.json().get("items", [])
    if not items:
        raise RuntimeError("YouTube API returned no channel for YOUTUBE_CHANNEL_ID")
    return items[0]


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


def upload(channel_id: str) -> str | None:
    """Publish out/banner-full.png and return the address YouTube serves it from."""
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
    for attempt in range(6):
        time.sleep(5)
        now = own_branding(headers, channel_id).get("image", {}).get("bannerExternalUrl")
        if now and now != before:
            print("YouTube channel banner updated.")
            return now
        debug(f"Check {attempt + 1}: YouTube still shows the old banner address")
    # Otherwise attach it explicitly. This request clears any channel setting it
    # leaves out (description, keywords...), so send the current ones back too.
    api("PUT", "https://www.googleapis.com/youtube/v3/channels", params={"part": "brandingSettings"},
        headers=headers, json={"id": channel_id, "brandingSettings": {
            "channel": own_branding(headers, channel_id)["channel"],
            "image": {"bannerExternalUrl": uploaded["url"]}}})
    print("YouTube channel banner updated through channel settings.")
    return own_branding(headers, channel_id).get("image", {}).get("bannerExternalUrl")


def check_live(url: str | None, rendered: Image.Image, previous: Image.Image) -> bool | None:
    """Download the banner YouTube is serving and see which render it looks like.

    True means today's banner, False means the previous one or something else,
    None means it could not be checked.
    """
    if not url:
        return None
    r = requests.get(f"{url}=w2560", timeout=60)
    if not r.ok:
        r = requests.get(url, timeout=60)
    r.raise_for_status()
    live = Image.open(io.BytesIO(r.content)).convert("RGB")
    live.save(LIVE, "PNG", optimize=True)
    debug(f"YouTube served a {live.width}x{live.height} banner")
    if abs(live.width / live.height - 16 / 9) > 0.03:
        return None

    def text_area(image: Image.Image) -> np.ndarray:
        area = image.convert("L").resize((2560, 1440)).crop((680, 500, 1880, 900))
        return np.asarray(area, dtype=np.float32)

    shown, today, before = text_area(live), text_area(rendered), text_area(previous)
    # Compare only where the two banners differ (the digits, the change and the date), so
    # YouTube's compression of the rest doesn't hide a one-digit change.
    changed = np.abs(today - before) > 40
    if not changed.any():
        changed[:] = True
    to_today = float(np.abs(shown - today)[changed].mean())
    to_previous = float(np.abs(shown - before)[changed].mean())
    debug(f"Difference from today's render {to_today:.1f}, from the previous one {to_previous:.1f}")
    return to_today < 50 and to_today <= to_previous


def write_report(**fields) -> None:
    """Facts for the dashboard. The file is public, so never put error text in it:
    GitHub hides secrets in logs, but not in published files."""
    OUT_DIR.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(fields, indent=2) + "\n")


def write_summary(text: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")

def load_history() -> list[dict]:
    return json.loads(HISTORY.read_text()) if HISTORY.exists() else []


def last_change(subscribers: int, day: str) -> dict:
    """How the count moved since the newest entry before this day, for winter.render."""
    last = next((e for e in load_history() if e["date"] < day), None)
    if not last:
        return {}
    return {"change": subscribers - last["subscribers"], "since": date.fromisoformat(last["date"])}


def record_history(now: datetime, subscribers: int, goal: int) -> None:
    """Keep one entry per Central calendar day, newest first."""
    today = now.date().isoformat()
    entries = [e for e in load_history() if e["date"] != today]
    entries.insert(0, {"date": today, "subscribers": subscribers, "goal": goal})
    HISTORY.write_text(json.dumps(entries, indent=2) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upload", action="store_true", required=True, help="Publish to the channel")
    parser.add_argument("--force", action="store_true", help="Upload now, whatever the time")
    args = parser.parse_args()
    now = datetime.now(TZ)
    # GitHub often starts scheduled jobs late, so accept any morning hour, once a day.
    done = any(e["date"] == now.date().isoformat() for e in load_history())
    if not args.force and (now.hour >= 12 or done):
        print(f"Skip: it is {now:%H:%M} in Central time, or today's banner is already up.")
        return 0
    report = {"date": now.date().isoformat(), "started_at": now.isoformat(timespec="seconds"),
              "published": False, "live_check": None}
    stage = "reading the subscriber count"
    try:
        channel_id = os.environ.get("YOUTUBE_CHANNEL_ID", "").strip()
        if not channel_id:
            raise RuntimeError("Set the YOUTUBE_CHANNEL_ID repository variable")
        channel = fetch_channel(channel_id)
        subscribers = int(channel["statistics"]["subscriberCount"])
        goal = winter.goal_for(subscribers)
        snippet = channel.get("snippet", {})
        report.update(subscribers=subscribers, goal=goal, handle=winter.HANDLE,
                      channel_title=snippet.get("title"),
                      avatar=snippet.get("thumbnails", {}).get("medium", {}).get("url"))

        stage = "drawing the banner"
        OUT_DIR.mkdir(exist_ok=True)
        moved = last_change(subscribers, report["date"])
        rendered = winter.render(subscribers, goal, now, **moved)
        rendered.save(OUT, "PNG", optimize=True)
        change = f"{moved['change']:+,} since {moved['since']}" if moved else "no earlier count"
        print(f"Rendered banner: {subscribers:,} / {goal:,} ({change})")

        stage = "publishing to YouTube"
        url = upload(channel_id)
        report["published"] = True
    except Exception:
        write_report(**report, failed_while=stage)
        write_summary(f"### Banner update failed\n\nIt stopped while {stage}. The log has the details.")
        raise

    # The banner is up. A problem while checking it must not fail the run.
    try:
        last = next((e for e in load_history() if e["date"] != report["date"]), None)
        previous = (winter.render(last["subscribers"], last["goal"], datetime.fromisoformat(last["date"]),
                                  **last_change(last["subscribers"], last["date"]))
                    if last else winter.render(max(subscribers - 1, 0), goal, now - timedelta(days=1)))
        report["live_check"] = check_live(url, rendered, previous)
    except Exception as exc:
        print(f"::warning::Could not check the live banner ({type(exc).__name__}).")
    if report["live_check"]:
        print("Checked: YouTube is serving today's banner.")
    elif report["live_check"] is False:
        print("::warning::YouTube accepted the banner but is not serving it yet.")
    record_history(now, subscribers, goal)
    write_report(**report)
    seen = {True: "Yes", False: "Not yet", None: "Could not check"}[report["live_check"]]
    write_summary(f"### Banner updated\n\n| Subscribers | Change | Goal | Live on YouTube |\n| --- | --- | --- | --- |\n"
                  f"| {subscribers:,} | {change} | {goal:,} | {seen} |\n\nThe full 2560x1440 image is `banner-full.png` under Artifacts.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
