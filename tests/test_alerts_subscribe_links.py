"""Each subscribe row must also link the grant-alerts ICS builder for its region.

The standing per-region ``calendar-<slug>.ics`` feeds (covered by
test_calendar_subscribe.py) cover a fixed full-dated set. The Labs
grant-alerts page (https://dulabx-company.github.io/labs/grant-alerts/)
builds a custom window (7-365 days) .ics in the browser and reads
``?region=<name>`` (regionFromUrl) to preselect its digest, so a
GrantScout region row links ``?region=<region>#ics-builder`` there —
the region section's own subscribe path to the builder. The subscribe
intro must also point at the early-access section below (PR202) so the
teams path (sector alerts / deadline reminders) is one click away.

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, urlsplit

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT / "public"
INDEX_HTML = PUBLIC_DIR / "index.html"
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

SECTION = re.compile(r'id="subscribe-calendars".*?</section>', re.S)
ALERTS_BASE = "https://dulabx-company.github.io/labs/grant-alerts/"


def _section() -> str:
    m = SECTION.search(INDEX_HTML.read_text(encoding="utf-8"))
    assert m, "index.html needs a #subscribe-calendars subscribe section"
    return m.group(0)


def test_every_region_row_links_the_alerts_builder_for_its_region() -> None:
    section = _section()
    feeds = dict(
        re.findall(r'<a href="(calendar-[^"]+\.ics)" data-region-calendar="([^"]+)"', section)
    )
    builders = dict(
        (region, href)
        for href, region in re.findall(
            r'<a href="(https://dulabx-company\.github\.io/labs/grant-alerts/\?[^"]+)" '
            r'data-alerts-region="([^"]+)"',
            section,
        )
    )
    assert len(builders) >= 8, f"expected builder links for all live regions, got: {sorted(builders)}"
    assert set(builders) == set(feeds.values()), (
        f"every region row needs both links; feed-only={sorted(set(feeds.values()) - set(builders))} "
        f"builder-only={sorted(set(builders) - set(feeds.values()))}"
    )
    for region, href in builders.items():
        parts = urlsplit(href)
        assert f"{parts.scheme}://{parts.netloc}{parts.path}" == ALERTS_BASE, href
        assert parse_qs(parts.query).get("region") == [region], (
            f"builder link for {region} must preselect that region, got {href}"
        )
        assert parts.fragment == "ics-builder", f"builder link must anchor the ICS builder, got {href}"
        assert f"?region={quote_plus(region)}#ics-builder" in href, href


def test_subscribe_intro_links_builder_and_early_access() -> None:
    section = _section()
    assert ALERTS_BASE in section, "subscribe intro must link the grant-alerts builder"
    assert 'href="#early-access"' in section, (
        "subscribe section must point at the early-access section below (PR202)"
    )
    assert "7–365 days" in section, "builder window range must be stated honestly (clampWindowDays 7-365)"


def test_builder_links_cover_every_live_region() -> None:
    section = _section()
    linked = set(
        re.findall(
            r'<a href="https://dulabx-company\.github\.io/labs/grant-alerts/\?[^"]+" '
            r'data-alerts-region="([^"]+)"',
            section,
        )
    )
    live_regions = {entry["region"] for entry in build.collect(ROOT)}
    assert live_regions <= linked, (
        f"regions with a builder link missing: {sorted(live_regions - linked)}"
    )
    for region in live_regions:
        assert build.ics_region_filename(region) in section, region
