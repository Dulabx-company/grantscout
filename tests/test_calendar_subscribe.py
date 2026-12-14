"""The deadline-calendar subscribe section must link every live region feed.

Per-region ICS feeds are built by ``scripts/build.py`` (``region_calendars``,
one ``calendar-<slug>.ics`` per region in ``data/gulf``). The landing page
ships a plain-anchor subscribe section so teams can subscribe even if JS
fails; ``app.js`` only fills in each region's dated-deadline count, using
the same YYYY-MM-DD rule as ``build._ics_date`` (rolling/undated excluded).

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT / "public"
INDEX_HTML = PUBLIC_DIR / "index.html"
APP_JS = PUBLIC_DIR / "app.js"
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

SECTION = re.compile(r'id="subscribe-calendars".*?</section>', re.S)


def _section() -> str:
    m = SECTION.search(INDEX_HTML.read_text(encoding="utf-8"))
    assert m, "index.html needs a #subscribe-calendars subscribe section"
    return m.group(0)


def test_subscribe_section_links_every_region_calendar() -> None:
    section = _section()
    hrefs = dict(re.findall(r'<a href="(calendar-[^"]+\.ics)" data-region-calendar="([^"]+)"', section))
    regions_note = "regions derived from hrefs; every href must match build.py's filename rule"
    assert len(hrefs) >= 8, f"expected links for all live regions, got: {sorted(hrefs)} ({regions_note})"
    for region, href in [(v, k) for k, v in hrefs.items()]:
        assert href == build.ics_region_filename(region), (
            f"{region} must link its built feed {build.ics_region_filename(region)}, got {href}"
        )
    for slug in ("eu", "gcc", "kuwait", "bahrain", "oman", "qatar", "saudi-arabia", "uae", "norway", "denmark", "finland"):
        assert f"calendar-{slug}.ics" in hrefs, f"missing live feed calendar-{slug}.ics"
    # Every region present in the data must be linked: build.py generates a
    # calendar-<slug>.ics per live region, so a new country batch (e.g.
    # Austria, Estonia) is undiscoverable until its anchor lands here.
    # Note: hrefs maps href -> region (see the findall above).
    live_regions = {entry["region"] for entry in build.collect(ROOT)}
    linked_regions = set(hrefs.values())
    assert live_regions <= linked_regions, (
        f"regions with built calendars but no subscribe link: {sorted(live_regions - linked_regions)}"
    )
    for region in live_regions:
        assert build.ics_region_filename(region) in hrefs, (
            f"{region} must link {build.ics_region_filename(region)}"
        )


def test_every_calendar_count_span_carries_note_class() -> None:
    section = _section()
    rows = re.findall(
        r'<li><a[^>]*data-region-calendar="(?P<region>[^"]+)"[^>]*>.*?</a>\s*<span(?P<attrs>[^>]*)>',
        section,
    )
    assert rows, "subscribe section must list calendar rows with count spans"
    missing = [region for region, attrs in rows if 'class="note"' not in attrs]
    assert not missing, (
        f"count spans missing class=note (render full-size instead of muted .subscribe .note): {missing}"
    )
    with_count = re.findall(r'data-calendar-count="([^"]+)"', section)
    assert {r for r, _ in rows} == set(with_count), "every calendar row needs a data-calendar-count span"


def test_subscribe_section_is_csp_safe_plain_anchors() -> None:
    section = _section()
    assert not re.search(r"<script\b", section), "subscribe section must not add scripts"
    assert not re.search(r"\son\w+\s*=", section), "subscribe section must not use inline handlers"
    assert "Subscribe to deadline calendars" in section
    # Empty/rolling-only regions are marked honestly, not hidden silently.
    assert "rolling" in section


def test_app_js_fills_counts_and_no_longer_fetches_calendar_map() -> None:
    js = APP_JS.read_text(encoding="utf-8")
    assert "updateCalendarCounts" in js, "app.js must fill the per-region counts"
    assert r"/^\d{4}-\d{2}-\d{2}$/" in js, "counts must use the dated-only YYYY-MM-DD rule"
    assert "data-calendar-count" in js
    assert 'fetch("calendar-feeds.json")' not in js, (
        "calendar links are now static anchors; the JS bar fetch is superseded"
    )
    assert 'id="region-calendars"' not in INDEX_HTML.read_text(encoding="utf-8")
