"""The interfaces themselves: small rules that were once broken on screen."""

import json
import re
from pathlib import Path

import pytest

from picturehouse.themes.engine import TOKENS
from picturehouse.web.lite import item_card

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "src/picturehouse/web/static"
BUILTIN = ROOT / "src/picturehouse/themes/builtin"

SOURCES = [
    p
    for folder in ("src/picturehouse", "Android APK/app/src/main", "Smart TV Apps", "desktop/ui")
    for p in (ROOT / folder).rglob("*")
    if p.suffix in {".py", ".js", ".css", ".html", ".kt", ".xml", ".json"} and p.is_file()
]


def test_no_garbled_punctuation():
    """UTF-8 read as Windows-1252 and saved again ("Wi-Fi…" became garbage
    on the Android app's connect screen)."""
    garbled = "\u00e2\u20ac"  # how the first two bytes of … ’ – — come out
    bad = [str(p) for p in SOURCES if garbled in p.read_text(encoding="utf-8", errors="ignore")]
    assert bad == []


def _rgb(value: str, over: tuple[float, ...]) -> tuple[float, ...]:
    if value.startswith("#"):
        return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))
    r, g, b, a = (float(x) for x in re.findall(r"[\d.]+", value))
    return tuple(c * a + o * (1 - a) for c, o in zip((r, g, b), over, strict=True))


def _luminance(rgb: tuple[float, ...]) -> float:
    parts = [c / 255 for c in rgb]
    parts = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


@pytest.mark.parametrize("theme", ["picturehouse", "istream"])
@pytest.mark.parametrize("token", ["color.text-muted", "color.text-faint"])
def test_small_text_is_readable(theme, token):
    """WCAG AA (4.5:1) against the page background."""
    path = BUILTIN / theme / "theme.json"
    tokens = json.loads(path.read_text(encoding="utf-8")).get("tokens", {}) if path.exists() else {}
    bg = _rgb(tokens.get("color.background", TOKENS["color.background"].default), (0, 0, 0))
    text = _rgb(tokens.get(token, TOKENS[token].default), bg)
    hi, lo = sorted((_luminance(text), _luminance(bg)), reverse=True)
    assert (hi + 0.05) / (lo + 0.05) >= 4.5


def test_glass_theme_shows_its_ambient_colours():
    """The colours sit at z-index -1: a background on <body> would cover them."""
    css = (BUILTIN / "istream/theme.css").read_text(encoding="utf-8")
    assert "body { background: transparent; }" in css


def test_player_offers_no_control_that_does_nothing():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "coming soon" not in html and 'id="psub"' not in html


def test_lite_home_videos_show_a_frame():
    """They have no poster, so the card was an empty box."""
    video = {"id": 7, "kind": "home_video", "title": "Beach",
             "art": {"poster": "/api/items/7/art/poster", "thumb": "/api/items/7/art/thumb"}}  # fmt: skip
    assert "/art/thumb" in item_card(video)
    assert "/art/poster" in item_card(video | {"kind": "film"})
