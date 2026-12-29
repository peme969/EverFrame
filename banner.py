#!/usr/bin/env python3
"""Draw the channel banner with the live subscriber count and publish it.

    python banner.py --upload           once per Central day (used by the schedule)
    python banner.py --upload --force   right now
"""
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

import winter

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "banner.png"
HISTORY = ROOT / "history.json"
TZ = ZoneInfo(winter.TIMEZONE)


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


def load_history() -> list[dict]:
    return json.loads(HISTORY.read_text()) if HISTORY.exists() else []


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
    channel_id = os.environ.get("YOUTUBE_CHANNEL_ID", "").strip()
    if not channel_id:
        raise RuntimeError("Set the YOUTUBE_CHANNEL_ID repository variable")
    subscribers = fetch_subscribers(channel_id)
    goal = winter.goal_for(subscribers)
    winter.render(subscribers, goal, now).save(OUT, "PNG", optimize=True)
    print(f"Rendered banner: {subscribers:,} / {goal:,}")
    upload(channel_id)
    record_history(now, subscribers, goal)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
