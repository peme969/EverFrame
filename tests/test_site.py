"""The website: links that go somewhere, and settings copied into JavaScript."""
import re
from pathlib import Path

import winter

SITE = Path(__file__).resolve().parent.parent / "site"


def test_preview_uses_the_same_settings():
    js = (SITE / "home.js").read_text()
    assert [int(n) for n in re.search(r"GOALS = \[([\d, ]+)\]", js)[1].split(",")] == winter.GOALS
    assert re.search(r'HANDLE = "(.+?)"', js)[1] == winter.HANDLE


def test_local_links_exist():
    for page in SITE.glob("*.html"):
        for link in re.findall(r'(?:href|src)="(/[^"#?]*)', page.read_text()):
            target = SITE / link.strip("/")
            assert link == "/" or target.exists() or target.with_suffix(".html").exists(), f"{page.name}: {link}"


def test_pages_have_no_inline_code():
    """site/_headers blocks inline styles and scripts, so they would silently do nothing."""
    for page in SITE.glob("*.html"):
        html = page.read_text()
        assert " style=" not in html and "<style" not in html, page.name
        assert not re.search(r"<script(?![^>]*(src=|ld\+json))", html), page.name
