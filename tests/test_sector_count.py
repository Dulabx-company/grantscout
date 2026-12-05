"""The multi-select sector filter must say how many sectors are picked.

Picking several sectors with Cmd/Ctrl in a 10-row ``<select multiple>``
used to leave users guessing how many options were highlighted. This
test pins the contract: index.html ships a live ``#sector-count`` hint
next to the selector, ``render()`` updates it from the same source of
truth as the filter (``selectedSectors()``), and shows nothing when
nothing is selected.

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
INDEX_HTML = PUBLIC_DIR / "index.html"
APP_JS = PUBLIC_DIR / "app.js"


def test_index_ships_live_sector_count_hint() -> None:
    text = INDEX_HTML.read_text(encoding="utf-8")
    assert re.search(
        r'id="sector-count"[^>]*aria-live="polite"', text
    ), "index.html needs a live #sector-count hint so screen readers hear selections"
    # The multi-select must stay scrollable-tall enough to browse many sectors.
    assert re.search(r'id="sector"\s+multiple\s+size="\d{2}"', text) or re.search(
        r'id="sector"\s+multiple\s+size="\d+"', text
    ), "the sector selector must stay multi-select"


def test_render_updates_sector_count_from_selected_sectors() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert re.search(
        r'sc\.textContent\s*=\s*sel\s*\?\s*`?\$\{sel\}\s*selected`?\s*:\s*"?"', text
    ), (
        "render() must write the selected-sector count into #sector-count and "
        "clear it (empty string) when nothing is selected"
    )
    assert "selectedSectors().length" in text, (
        "the count must come from selectedSectors() so the hint never "
        "diverges from the filter"
    )


def test_hint_is_styled() -> None:
    text = INDEX_HTML.read_text(encoding="utf-8")
    assert re.search(r"\.hint\s*\{[^}]*font-size", text), (
        ".hint must be styled so the selection count stays readable"
    )
