"""The website: links that go somewhere, and settings copied into JavaScript."""
import json
import re
from pathlib import Path

import draw

SITE = Path(__file__).resolve().parent.parent / "site"


def test_website_copy_of_the_settings_is_current():
    """If this fails, run tools/build_site_assets.py."""
    data = json.loads(re.search(r"export default (.+);", (SITE / "settings.js").read_text())[1])
    assert data == {"handle": draw.HANDLE, "timezone": draw.TIMEZONE, "goals": draw.GOALS,
                    "seasons": draw.SEASONS, "looks": draw.LOOKS}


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


def test_share_tags():
    from PIL import Image
    size = Image.open(SITE / "img" / "share.jpg").size
    assert size == (1200, 630)
    for name in ("index", "privacy", "terms"):
        html = (SITE / f"{name}.html").read_text()
        tags = dict(re.findall(r'<meta (?:property|name)="([^"]+)" content="([^"]*)"', html))
        assert (int(tags["og:image:width"]), int(tags["og:image:height"])) == size
        assert tags["og:image"] == tags["twitter:image"] and tags["og:image"].endswith("/img/share.jpg")
        assert all(tags[k] for k in ("description", "theme-color", "og:type", "og:locale", "og:image:alt", "twitter:card"))
        assert len(tags["description"]) <= 160 and f'<link rel="canonical" href="{tags["og:url"]}">' in html


def test_manifest_icons_exist():
    from PIL import Image
    for icon in json.loads((SITE / "site.webmanifest").read_text())["icons"]:
        path = SITE / icon["src"].strip("/")
        assert path.exists()
        if path.suffix == ".png":
            assert "x".join(map(str, Image.open(path).size)) == icon["sizes"]
