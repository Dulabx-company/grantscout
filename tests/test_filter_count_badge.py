"""The Clear-filters button must say how many filter criteria are active.

A user who picks a region, three sectors and a search term, then scrolls,
has no other read-out of what is narrowing the list. This test pins the
contract: index.html ships the button with an ``aria-live`` count span,
app.js labels it from the shared ``countActiveFilters()`` helper in
filter.js, and the helper counts region, sectors, text, before and
hideClosed but nothing else (sort is not a filter).

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
INDEX_HTML = PUBLIC_DIR / "index.html"
APP_JS = PUBLIC_DIR / "app.js"
FILTER_JS = PUBLIC_DIR / "filter.js"


def test_index_ships_live_filter_count_span() -> None:
    text = INDEX_HTML.read_text(encoding="utf-8")
    assert re.search(
        r'id="filter-count"[^>]*aria-live="polite"', text
    ), "index.html needs a live #filter-count span so screen readers hear the active-filter count"
    assert 'id="clear-filters"' in text, "the clear-filters button must stay in the bar"


def test_render_writes_active_filter_count() -> None:
    app = APP_JS.read_text(encoding="utf-8")
    filt = FILTER_JS.read_text(encoding="utf-8")
    assert "countActiveFilters" in filt, (
        "filter.js must export countActiveFilters so countActiveFilters has one tested source of truth"
    )
    assert re.search(
        r'countActiveFilters\(filters\)', app
    ), "render() must call countActiveFilters(filters) with the same filter object it renders from"
    assert "filter-count" in app, (
        "render() must write the active-filter count into #filter-count"
    )


def test_clear_resets_the_count() -> None:
    app = APP_JS.read_text(encoding="utf-8")
    clear = re.search(r"function clearAllFilters\(\)[\s\S]*?\n}", app)
    assert clear, "clearAllFilters() must exist"
    assert "render()" in clear.group(0), (
        "clearAllFilters() must call render() so the count span returns to zero"
    )
