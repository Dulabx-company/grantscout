"""Sector pills must be keyboard-operable buttons in a valid container.

PR128 left two defects: the ``.sector-tags`` opener was lost so its
declarations sat orphaned at top level (invalid CSS, container never
styled), and each pill was a ``<span>`` with only a click listener, so
keyboard and screen-reader users could not activate it. The container
``<div>`` was also appended inside the ``<p class=meta>``, invalid nesting.

This test pins: the ``.sector-tags`` rule is restored, pills are
``<button type="button">``, and the container is appended to the article,
not to meta. Run: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
INDEX_HTML = PUBLIC_DIR / "index.html"
APP_JS = PUBLIC_DIR / "app.js"


def test_sector_tags_rule_restored() -> None:
    text = INDEX_HTML.read_text(encoding="utf-8")
    assert re.search(r"\.sector-tags\s*\{[^}]*font-size:\s*0\.85rem", text), (
        ".sector-tags opening rule must be restored before its declarations"
    )
    assert re.search(r"\.sector-tag\s*\{", text), (
        "the .sector-tag pill rule must remain"
    )


def test_no_orphan_top_level_declarations() -> None:
    text = INDEX_HTML.read_text(encoding="utf-8")
    style = re.search(r"<style>(.*?)</style>", text, re.S)
    assert style, "index.html must ship an inline <style> block"
    css = style.group(1)
    stripped = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    depth = 0
    for line in stripped.splitlines():
        opens = line.count("{")
        closes = line.count("}")
        if depth == 0 and line.strip() and not line.strip().endswith("{") and opens == 0 and ":" in line and "}" not in line:
            raise AssertionError(f"orphan declaration at top level: {line.strip()!r}")
        depth += opens - closes
        assert depth >= 0, f"CSS braces unbalanced at line: {line.strip()!r}"
    assert depth == 0, "CSS braces must balance"


def test_sector_pill_is_button() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert 'document.createElement("button")' in text, (
        "sector pills must be <button> so they are keyboard-operable"
    )
    assert not re.search(r'createElement\(\s*["\']span["\']\s*\)[^;]*sector-tag', text), (
        "sector pills must not be <span>s"
    )
    # The pill creation site (near className sector-tag) uses a button.
    m = re.search(r'createElement\("(\w+)"\)\s*;\s*\n\s*tag\.type\s*=\s*"button"|\btag\.type\s*=\s*"button"', text)
    assert re.search(r'tag\.type\s*=\s*"button"', text), (
        'sector pill button must set type="button"'
    )
    assert m is not None or 'tag.type = "button"' in text


def test_tag_container_not_inside_meta() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    assert "meta.appendChild(tagContainer)" not in text, (
        "the <div> sector-tags container must not be appended inside <p class=meta>"
    )
    assert re.search(r"article\.append\(a,\s*meta\)", text), (
        "article must append title and meta directly"
    )
    assert re.search(r"if\s*\(tagContainer\)\s*article\.append\(tagContainer\)", text), (
        "tag container must be appended to the article after meta"
    )


def test_sector_pill_announces_toggle_state() -> None:
    text = APP_JS.read_text(encoding="utf-8")
    # The pill is a filter toggle: it must announce pressed/unpressed like
    # the Watch button does (aria-pressed), mirrored from the sector
    # <select> option, recomputed on every render().
    assert 'tag.setAttribute("aria-pressed"' in text, (
        'sector pills must set aria-pressed="" so assistive tech announces '
        "whether the sector filter is active"
    )
    assert re.search(
        r'tag\.setAttribute\("aria-pressed",\s*String\(pillPressed\(',
        text,
    ), "aria-pressed must be derived from the matching sector option's selected state (via pillPressed)"
    # The pressed state must also be visible, not conveyed by colour alone
    # to sighted users.
    html = INDEX_HTML.read_text(encoding="utf-8")
    assert '.sector-tag[aria-pressed="true"]' in html, (
        'a pressed sector pill needs a visible [aria-pressed="true"] style'
    )


def test_sector_pill_touch_target() -> None:
    # Pills are the primary touch filter on mobile: WCAG 2.5.8 (AA) needs
    # a 24px minimum target; the old 2px 6px padding gave ~22px tall,
    # cramped targets. Pin a real min-height and breathing room.
    html = INDEX_HTML.read_text(encoding="utf-8")
    m = re.search(r"\.sector-tag\s*\{(.*?)\}", html, re.S)
    assert m, "the .sector-tag pill rule must remain"
    rule = m.group(1)
    mm = re.search(r"min-height:\s*([\d.]+)rem", rule)
    assert mm and float(mm.group(1)) >= 1.5, (
        ".sector-tag needs min-height >= 1.5rem (24px) for touch use"
    )
    assert re.search(r"\.sector-tags\s*\{[^}]*gap:\s*0\.35rem", html, re.S), (
        "pills need flex-wrap gap so adjacent targets do not touch"
    )


def test_sector_pill_focus_restored_after_toggle() -> None:
    # A pill click calls render(), which rebuilds the results list and
    # destroys the clicked button. Without focus management a keyboard
    # user is dumped on <body> after every toggle. app.js must record
    # the clicked pill, then restore focus via pillFocusTarget() —
    # same pill if its card survived, else the sector <select>.
    text = APP_JS.read_text(encoding="utf-8")
    assert "pendingPillFocus = { grantId: g.id, sector: s }" in text, (
        "pill click must record the clicked grant/sector for focus restore"
    )
    assert "pillFocusTarget(pills, clicked)" in text, (
        "render() must resolve the focus target via pillFocusTarget()"
    )
    assert 'querySelectorAll(".sector-tag")' in text, (
        "render() must inventory the pills it just rendered"
    )
    assert "el.focus()" in text, "the surviving pill must be re-focused"
    assert "els.sector.focus()" in text, (
        "when the card is filtered out, focus must land on the sector <select>"
    )
