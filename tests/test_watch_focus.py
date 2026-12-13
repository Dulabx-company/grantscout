"""Watch button must keep keyboard focus across its toggle re-render.

A Watch click saved the grant then called ``render()`` with no focus
management, so the rebuilt list destroyed the focused button and focus
fell back to ``<body>`` — keyboard users lost their place after every
watch/unwatch (same bug class fixed for sector pills in PR136). In the
Watched-only view, unwatching filters the card out, so focus must land
on the Watched-only toggle instead. The watch button also needs a real
touch target, like the sector pills (2.25rem min-height).

This test pins the wiring in app.js and the touch-target CSS.
Run: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
INDEX_HTML = PUBLIC_DIR / "index.html"
APP_JS = PUBLIC_DIR / "app.js"


def test_watch_button_records_grant_for_focus_restore() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert "pendingWatchFocus = g.id" in text, (
        "watch click must record the clicked grant id for focus restore"
    )
    assert "watch.dataset.grant = g.id" in text, (
        "watch button must carry its grant id so it can be re-found after render"
    )


def test_watch_focus_restored_after_toggle() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert "watchFocusTarget(visibleIds, clickedId)" in text, (
        "render() must resolve the watch focus target via watchFocusTarget()"
    )
    assert 'querySelectorAll(".watch")' in text, (
        "render() must inventory the watch buttons it just rendered"
    )
    assert '.watch[data-grant="' in text, (
        "the surviving watch button must be re-found by grant id"
    )
    assert "els.watchedOnly.focus()" in text, (
        "when unwatching filters the card out, focus must land on the "
        "Watched-only toggle"
    )


def test_watch_button_touch_target() -> None:
    html = INDEX_HTML.read_text(encoding="utf-8")
    m = re.search(r"\.grant\s+\.watch\s*\{(.*?)\}", html, re.S)
    assert m, "the .grant .watch rule must remain"
    rule = m.group(1)
    mm = re.search(r"min-height:\s*([\d.]+)rem", rule)
    assert mm and float(mm.group(1)) >= 1.5, (
        ".watch needs min-height >= 1.5rem (24px) for touch use, like the sector pills"
    )
