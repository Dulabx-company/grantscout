"""Every GrantScout link that opens in a new tab must declare rel=noopener.

The soft spot is not the code that is written, but the code that gets written
next: a new anchor created with target="_blank" and no rel hands the target page
a window.opener handle (tabnabbing). public/links.js::openInNewTab is the single
allowed pairing of the two, so this test fails the build for any "_blank" that
sits anywhere else under public/.

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
from pathlib import Path

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"

# The helper that pairs target with rel in one tested place.
LINKS_JS = PUBLIC_DIR / "links.js"

# Where a ``_blank`` is allowed to appear in the scanned sources.
ALLOWED_REGEXES = {
    # html: static anchors that open a new tab
    "index.html": re.compile(r'rel="[^"]*\bnoopener\b[^"]*"\s+target="_blank"'),
    # js: the helper itself, and createAttribute-style calls it does not own
    "app.js": re.compile(r"openInNewTab\("),
}


def _sources() -> list[Path]:
    return sorted(p for p in PUBLIC_DIR.rglob("*") if p.is_file() and p.suffix in {".html", ".js"})


def test_links_js_pairs_target_with_noopener() -> None:
    text = LINKS_JS.read_text(encoding="utf-8")
    assert "openInNewTab" in text
    assert '"_blank"' in text
    assert re.search(r'rel\s*=\s*"[^"]*\bnoopener\b', text), (
        "links.js must set rel=noopener next to target=_blank"
    )


def test_no_target_blank_outside_open_in_new_tab() -> None:
    offenders: list[str] = []
    for path in _sources():
        if path == LINKS_JS:
            continue
        name = path.name
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if "_blank" not in line:
                continue
            if ALLOWED_REGEXES.get(name, re.compile(r"openInNewTab\(")).search(line):
                continue
            offenders.append(f"{path.relative_to(PUBLIC_DIR.parent)}:{lineno}: {line.strip()}")
    assert not offenders, (
        "target=_blank without rel=noopener (use openInNewTab from public/links.js):\n"
        + "\n".join(offenders)
    )


def test_scan_actually_sees_blank_links() -> None:
    """Guard against an empty PUBLIC_DIR silently making the suite pass."""
    count = sum(1 for p in _sources() if "_blank" in p.read_text(encoding="utf-8"))
    assert count > 0, "scanned public/ sources contain no target=_blank at all"
