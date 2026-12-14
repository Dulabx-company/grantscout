"""The toolbar's region feed links must rank by live grant count.

The toolbar lists one Atom feed per region. With 25+ regions that list is
no longer browsable alphabetically: the busiest regions (EU, Saudi Arabia,
UAE, …) must lead so a viewer sees their feed one glance away, the same
rule already used for the sector feed list. This test pins the contract:
``filter.js`` ships a pure ``rankRegionFeeds`` helper, and ``app.js`` uses
it (with the loaded grants) when it renders the ``#region-feeds`` row.

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
FILTER_JS = PUBLIC_DIR / "filter.js"
APP_JS = PUBLIC_DIR / "app.js"
INDEX_HTML = PUBLIC_DIR / "index.html"


def test_filter_js_ships_rank_region_feeds() -> None:
    text = FILTER_JS.read_text(encoding="utf-8")
    assert "export function rankRegionFeeds" in text, (
        "filter.js must export the pure rankRegionFeeds helper"
    )
    # Ties break A–Z and zero-count regions sink last, like rankSectorFeeds.
    assert "localeCompare" in text


def test_app_js_ranks_region_feed_links() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert "rankRegionFeeds" in text, "app.js must use rankRegionFeeds"
    assert re.search(r"rankRegionFeeds\(\s*map,\s*allGrants\s*\)", text), (
        "the feeds.json block must rank the map against the loaded grants, "
        "so the busiest regions lead instead of the alphabet"
    )
    assert "Object.entries(map).sort()" not in text, (
        "the plain alphabetical sort of the region feeds is superseded"
    )


def test_index_html_still_ships_the_region_feeds_row() -> None:
    text = INDEX_HTML.read_text(encoding="utf-8")
    assert re.search(r'id="region-feeds"', text), (
        "index.html needs the #region-feeds container for the JS row"
    )
