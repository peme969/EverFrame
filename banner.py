#!/usr/bin/env python3
"""Draw the channel banner with the live subscriber count and publish it.

    python banner.py --upload           once per day (used by the schedule)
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
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

import winter

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "out"
OUT = OUT_DIR / "banner-full.png"
LIVE = OUT_DIR / "youtube-live.png"
REPORT = OUT_DIR / "report.json"
HISTORY = ROOT / "history.json"
TZ = ZoneInfo(winter.TIMEZONE)
CHANNELS = "https://www.googleapis.com/youtube/v3/channels"


def debug(message: str) -> None:
    """Shown only when the run has GitHub's debug logging turned on."""
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::debug::{message}", flush=True)


def connect() -> requests.Session:
    """A session that waits and tries again when YouTube is briefly unavailable.

    Sending the same banner twice is harmless, so uploads are retried as well.
    """
    session = requests.Session()
    retry = Retry(total=4, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504),
                  allowed_methods=None, raise_on_status=False)
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def api(session: requests.Session, method: str, url: str, **kwargs) -> dict:
    r = session.request(method, url, timeout=120, **kwargs)
    if not r.ok:
        hint = ""
        if "invalid_grant" in r.text:
            hint = " The refresh token expired or was revoked: run get_token.py and update YOUTUBE_REFRESH_TOKEN."
        raise RuntimeError(f"{url} returned {r.status_code}: {r.text[:1500]}{hint}")
    return r.json()


def sign_in(session: requests.Session) -> None:
    missing = [n for n in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN") if not os.environ.get(n)]
    if missing:
        raise RuntimeError(f"Add these repository secrets: {', '.join(missing)}")
    token = api(session, "POST", "https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    })
    session.headers["Authorization"] = f"Bearer {token['access_token']}"


def own_channel(session: requests.Session, part: str) -> dict:
    """The signed-in channel. YOUTUBE_CHANNEL_ID is optional and guards against
    signing in to the wrong one.

    The count comes from here, not from an API key: YouTube only lets an app keep
    a channel's count for longer than 30 days if its owner has authorized it.
    """
    items = api(session, "GET", CHANNELS, params={"part": part, "mine": "true"}).get("items", [])
    wanted = os.environ.get("YOUTUBE_CHANNEL_ID", "").strip()
    match = next((item for item in items if not wanted or item["id"] == wanted), None)
    if not match:
        raise RuntimeError("The signed-in Google account is not the channel in YOUTUBE_CHANNEL_ID. Run get_token.py and pick that channel."
                           if wanted else "The signed-in Google account has no YouTube channel. Run get_token.py and pick the channel.")
    return match


def banner_url(channel: dict) -> str | None:
    return channel.get("brandingSettings", {}).get("image", {}).get("bannerExternalUrl")


def upload(session: requests.Session, before: str | None) -> str | None:
    """Publish out/banner-full.png and return the address YouTube serves it from."""
    uploaded = api(session, "POST", "https://www.googleapis.com/upload/youtube/v3/channelBanners/insert",
                   params={"uploadType": "media"}, headers={"Content-Type": "image/png"},
                   data=OUT.read_bytes())
    # The upload is documented to set the banner by itself. Check that it did.
    for attempt in range(6):
        time.sleep(5)
        now = banner_url(own_channel(session, "brandingSettings"))
        if now and now != before:
            print("YouTube channel banner updated.")
            return now
        debug(f"Check {attempt + 1}: YouTube still shows the old banner address")
    # Otherwise attach it explicitly. This request clears any channel setting it
    # leaves out (description, keywords...), so send the current ones back too.
    channel = own_channel(session, "brandingSettings")
    api(session, "PUT", CHANNELS, params={"part": "brandingSettings"}, json={
        "id": channel["id"], "brandingSettings": {
            "channel": channel["brandingSettings"]["channel"],
            "image": {"bannerExternalUrl": uploaded["url"]}}})
    print("YouTube channel banner updated through channel settings.")
    return banner_url(own_channel(session, "brandingSettings"))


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


def entry_before(day: str) -> dict | None:
    """The newest entry before this day, whatever order the file is in."""
    return max((e for e in load_history() if e["date"] < day), key=lambda e: e["date"], default=None)


def last_change(subscribers: int, day: str) -> dict:
    """How the count moved since the newest entry before this day, for winter.render."""
    last = entry_before(day)
    if not last:
        return {}
    return {"change": subscribers - last["subscribers"], "since": date.fromisoformat(last["date"])}


def record_history(now: datetime, subscribers: int, goal: int) -> None:
    """Keep one entry per Central calendar day, newest first."""
    today = now.date().isoformat()
    entries = [e for e in load_history() if e["date"] != today]
    entries.append({"date": today, "subscribers": subscribers, "goal": goal})
    entries.sort(key=lambda e: e["date"], reverse=True)
    HISTORY.write_text(json.dumps(entries, indent=2) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--upload", action="store_true", required=True, help="Publish to the channel")
    parser.add_argument("--force", action="store_true", help="Upload now, even if today's banner is already up")
    args = parser.parse_args()
    now = datetime.now(TZ)
    # The schedule tries several times a day, because GitHub often starts jobs hours
    # late. The first run that works records the day, and the others stop here.
    today = now.date().isoformat()
    if not args.force and any(e["date"] == today for e in load_history()):
        print(f"Skip: the banner for {today} is already up.")
        return 0
    report = {"date": today, "started_at": now.isoformat(timespec="seconds"),
              "published": False, "live_check": None}
    stage = "signing in to YouTube"
    try:
        session = connect()
        sign_in(session)

        stage = "reading the subscriber count"
        channel = own_channel(session, "snippet,statistics,brandingSettings")
        subscribers = int(channel["statistics"]["subscriberCount"])
        last = entry_before(today)
        goal = winter.goal_for(subscribers, last and last["subscribers"])
        snippet = channel.get("snippet", {})
        report.update(subscribers=subscribers, goal=goal, goal_reached=subscribers >= goal, handle=winter.HANDLE,
                      channel_title=snippet.get("title"),
                      avatar=snippet.get("thumbnails", {}).get("medium", {}).get("url"))

        stage = "drawing the banner"
        OUT_DIR.mkdir(exist_ok=True)
        moved = last_change(subscribers, today)
        rendered = winter.render(subscribers, goal, now, **moved)
        rendered.save(OUT, "PNG", optimize=True)
        change = f"{moved['change']:+,} since {moved['since']}" if moved else "no earlier count"
        print(f"Rendered banner: {subscribers:,} / {goal:,} ({change})")
        if subscribers >= goal:
            print(f"::notice::Goal reached: {goal:,} subscribers!")

        stage = "publishing to YouTube"
        url = upload(session, banner_url(channel))
        report["published"] = True
    except Exception:
        write_report(**report, failed_while=stage)
        write_summary(f"### Banner update failed\n\nIt stopped while {stage}. The log has the details.")
        raise

    # The banner is up. A problem while checking it must not fail the run.
    try:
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
