"""The GrantScout zero-results path must explain itself, not show an empty page.

The soft spot is the next refactor of ``public/app.js``: rendering an empty
``#results`` div leaves a user who over-filtered with no way back. This test
pins the contract: the page ships a hidden empty-state block, ``render()``
toggles it whenever the filtered list is empty, and the block's own clear
button reuses the same handler as the toolbar's Clear filters.

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
INDEX_HTML = PUBLIC_DIR / "index.html"
APP_JS = PUBLIC_DIR / "app.js"

# app.js must toggle the empty state in render(), not in some other function.
TOGGLE = re.compile(r"\bempty\.hidden\s*=\s*(?:filtered\.length\s*)?")


def test_index_ships_hidden_empty_state() -> None:
    text = INDEX_HTML.read_text(encoding="utf-8")
    assert re.search(r'id="empty"[^>]*\bhidden\b', text), (
        "index.html needs a hidden #empty block that starts collapsed"
    )
    assert 'id="empty-clear"' in text, (
        "the empty state needs its own clear-filters button (#empty-clear)"
    )
    assert "No grants to show" in text or "No grants match" in text, (
        "the empty state needs an actual message, not a blank box"
    )


def test_render_toggles_empty_state() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert TOGGLE.search(text), (
        "app.js must set empty.hidden from the filtered result count (e.g. "
        "els.empty.hidden = filtered.length > 0) so the block appears on zero matches"
    )


def test_empty_clear_button_resets_filters() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert "emptyClear" in text, "app.js must look up #empty-clear"
    assert re.search(r"emptyClear\.addEventListener\(\s*[\"']click[\"']", text), (
        "the empty-state clear button must have a click handler"
    )
    assert "emptyClear.addEventListener(\"click\", clearAllFilters)" in text, (
        "the empty-state clear button must call the same clearAllFilters as the toolbar"
    )


def test_empty_state_is_styled() -> None:
    text = INDEX_HTML.read_text(encoding="utf-8")
    assert re.search(r"#empty\s*\{[^}]*\bpadding\b", text), (
        "#empty must be styled as a visible box, not raw text"
    )
