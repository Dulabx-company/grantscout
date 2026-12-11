"""The Source filter must be wired end to end in the GrantScout page.

The filter logic lives in filter.js and is covered by node tests; this
pins the DOM contract: index.html ships a #source <select>, app.js reads
it into currentFilters(), listens for changes, clears it, and restores a
shared/remembered value only when that source exists in the data (so a
stale ?source= link falls back to All instead of an empty page).

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
INDEX_HTML = PUBLIC_DIR / "index.html"
APP_JS = PUBLIC_DIR / "app.js"


def test_index_ships_source_select() -> None:
    text = INDEX_HTML.read_text(encoding="utf-8")
    assert re.search(
        r'<label>Source\s*<select id="source">', text
    ), "index.html needs a labelled #source select"


def test_app_wires_source_through_filters() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert 'document.querySelector("#source")' in text
    assert "source: els.source.value" in text, (
        "currentFilters() must include the source pick"
    )
    assert 'els.source.addEventListener("change", render)' in text
    assert 'els.source.value = ""' in text, "clear must reset the source pick"


def test_app_restores_source_only_when_it_exists_in_data() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert 'params.get("source")' in text
    assert "uniqueSources.includes(wantedSource)" in text, (
        "a stale ?source= must fall back to All, not filter to nothing"
    )
    assert "g.source" in text, "options must come from the grant data itself"
