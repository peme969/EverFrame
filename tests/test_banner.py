"""The daily run, with YouTube replaced by a stand-in."""
import io
import json
from datetime import date, datetime

import pytest
from PIL import Image

import banner
import draw


class Reply:
    def __init__(self, data=None, content=b""):
        self.ok, self.status_code, self.text, self.data, self.content = True, 200, "", data, content

    def json(self):
        return self.data

    def raise_for_status(self):
        pass


class YouTube:
    """Remembers every call and serves whichever banner was uploaded last."""

    def __init__(self, subscribers, sets_banner_itself=True):
        self.subscribers, self.by_itself = subscribers, sets_banner_itself
        self.headers, self.calls, self.banner, self.image = {}, [], "https://img/old", b""

    def request(self, method, url, **kwargs):
        self.calls.append((method, url))
        if "oauth2" in url:
            return Reply({"access_token": "t"})
        if "channelBanners" in url:
            self.image = kwargs["data"]
            if self.by_itself:
                self.banner = "https://img/new"
            return Reply({"url": "https://img/new"})
        if method == "PUT":
            assert kwargs["json"]["brandingSettings"]["channel"] == {"title": "peme969", "description": "keep me"}
            self.banner = kwargs["json"]["brandingSettings"]["image"]["bannerExternalUrl"]
            return Reply({})
        assert kwargs["params"]["mine"] == "true" and "key" not in kwargs["params"]
        return Reply({"items": [{
            "id": "UC1", "snippet": {"title": "peme969"}, "statistics": {"subscriberCount": str(self.subscribers)},
            "brandingSettings": {"channel": {"title": "peme969", "description": "keep me"}, "image": {"bannerExternalUrl": self.banner}}}]})


@pytest.fixture
def run(tmp_path, monkeypatch):
    out = tmp_path / "out"
    for name, value in {"HISTORY": tmp_path / "history.json", "OUT_DIR": out, "OUT": out / "banner-full.png",
                        "LIVE": out / "youtube-live.png", "REPORT": out / "report.json"}.items():
        monkeypatch.setattr(banner, name, value)
    for name in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"):
        monkeypatch.setenv(name, "x")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setattr(banner.time, "sleep", lambda _: None)

    def go(youtube, history, when="2026-12-30T00:20", *flags):
        banner.HISTORY.write_text(json.dumps(history))

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime.fromisoformat(when).replace(tzinfo=tz)

        monkeypatch.setattr(banner, "datetime", Clock)
        monkeypatch.setattr(banner, "connect", lambda: youtube)
        monkeypatch.setattr(banner.requests, "get", lambda url, **_: Reply(content=youtube.image))
        monkeypatch.setattr("sys.argv", ["banner.py", "--upload", *flags])
        assert banner.main() == 0
        report = json.loads(banner.REPORT.read_text()) if banner.REPORT.exists() else None
        return report, json.loads(banner.HISTORY.read_text())
    return go


YESTERDAY = [{"date": "2026-12-29", "subscribers": 143, "goal": 500}]


def test_normal_day(run):
    report, history = run(YouTube(144), YESTERDAY)
    assert report["published"] and report["live_check"] is True and not report["goal_reached"]
    assert history == [{"date": "2026-12-30", "subscribers": 144, "goal": 500}, *YESTERDAY]
    assert Image.open(banner.OUT).size == (2560, 1440)


def test_late_start_still_updates(run):
    report, _ = run(YouTube(144), YESTERDAY, "2026-12-30T19:05")
    assert report["published"]


def test_second_run_of_the_day_does_nothing(run):
    youtube = YouTube(150)
    _, history = run(youtube, [{"date": "2026-12-30", "subscribers": 144, "goal": 500}, *YESTERDAY])
    assert youtube.calls == [] and history[0]["subscribers"] == 144


def test_forced_run_replaces_today(run):
    _, history = run(YouTube(150), [{"date": "2026-12-30", "subscribers": 144, "goal": 500}, *YESTERDAY],
                     "2026-12-30T15:00", "--force")
    assert [e["subscribers"] for e in history] == [150, 143]


def test_banner_set_through_settings_keeps_the_rest(run):
    report, _ = run(YouTube(144, sets_banner_itself=False), YESTERDAY)
    assert report["published"]


def test_goal_day_then_next_goal(run):
    report, history = run(YouTube(503), [{"date": "2026-12-29", "subscribers": 498, "goal": 500}])
    assert report["goal_reached"] and history[0]["goal"] == 500
    report, history = run(YouTube(504), history, "2026-12-31T00:20")
    assert not report["goal_reached"] and history[0]["goal"] == 1000


def test_failure_leaves_history_alone_and_hides_the_error(run, monkeypatch):
    youtube = YouTube(144)

    def broken(*_, **__):
        raise RuntimeError("secret detail")
    monkeypatch.setattr(banner, "upload", broken)
    with pytest.raises(RuntimeError):
        run(youtube, YESTERDAY)
    report = banner.REPORT.read_text()
    assert "publishing to YouTube" in report and "secret detail" not in report
    assert json.loads(banner.HISTORY.read_text()) == YESTERDAY


def test_wrong_channel_is_refused(run, monkeypatch):
    monkeypatch.setenv("YOUTUBE_CHANNEL_ID", "UC-other")
    youtube = YouTube(144)
    with pytest.raises(RuntimeError, match="not the channel"):
        run(youtube, YESTERDAY)
    assert not any("channelBanners" in url for _, url in youtube.calls)


def test_live_check_spots_yesterdays_banner(monkeypatch, tmp_path):
    monkeypatch.setattr(banner, "LIVE", tmp_path / "live.png")
    today = draw.render(144, 500, datetime(2026, 12, 30), 1, date(2026, 12, 29))
    before = draw.render(143, 500, datetime(2026, 12, 29))
    for served, expected in ((today, True), (before, False)):
        data = io.BytesIO()
        served.save(data, "JPEG", quality=80)
        monkeypatch.setattr(banner.requests, "get", lambda *_, **__: Reply(content=data.getvalue()))
        assert banner.check_live("https://img", today, before) is expected
    assert banner.check_live(None, today, before) is None


@pytest.mark.parametrize("subs, before, goal", [
    (0, None, 500), (499, None, 500), (500, None, 1000), (500, 499, 500), (501, 500, 1000),
    (2600, 400, 2500), (450, 510, 500), (200_000_000, None, 100_000_000)])
def test_goals(subs, before, goal):
    assert draw.goal_for(subs, before) == goal


@pytest.mark.parametrize("day, season", [
    ("2027-01-01", "winter"), ("2027-02-28", "winter"), ("2027-03-01", "spring"), ("2027-05-31", "spring"),
    ("2027-06-01", "summer"), ("2027-09-01", "autumn"), ("2027-11-30", "autumn"), ("2027-12-01", "winter")])
def test_season_by_date(day, season):
    assert draw.season_for(date.fromisoformat(day)) == season


def test_one_season_can_stay_all_year(monkeypatch):
    monkeypatch.setattr(draw, "SEASONS", {"summer": "06-01"})
    assert {draw.season_for(date(2027, m, 1)) for m in range(1, 13)} == {"summer"}


@pytest.mark.parametrize("season", draw.LOOKS)
@pytest.mark.parametrize("subs, change", [(0, 0), (144, 1), (312, -50), (999_000, 12_345), (99_900_000, -1_000_000)])
def test_text_stays_where_every_device_shows_it(season, subs, change):
    """Compare with the bare scene: only the 1544x423 area in the middle may differ."""
    import numpy as np
    scene = np.asarray(Image.open(next((draw.ASSETS / season).glob("scene.*"))).convert("RGB")).astype(int)
    drawn = np.asarray(draw.render(subs, None, datetime(2026, 9, 30), change, date(2026, 9, 29), season)).astype(int)
    rows, columns = np.where(np.abs(drawn - scene).max(2) > 0)
    assert columns.min() >= 508 and columns.max() < 2052 and rows.min() >= 508 and rows.max() < 931
