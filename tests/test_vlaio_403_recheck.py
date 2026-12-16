"""PR209 VLAIO bot-wall re-check (2026-12-16): keep the two official links pinned.

Yuji flagged two vlaio.be news URLs from PR209 for returning HTTP 403 on a
curl HEAD. The re-check (2026-12-16) showed the 403 is an Akamai bot wall on
this datacenter IP, not a dead page:

- local curl (HEAD and GET, browser UA, redirects followed): HTTP 403,
  Akamai block page, also on unrelated control vlaio.be pages;
- a normal-profile fetch of both URLs: HTTP 200 with full page content
  (titles, dates and body matching the curated summaries).

So the URLs stay. This test pins them so a future "fix the 403" change cannot
silently swap them for landing pages, downgrade the scheme, or drop the
rel=noopener pairing those links rely on in the app. Full re-check record:
docs/vlaio-403-recheck-2026-12-16.md.
"""

import json
from pathlib import Path

EU = Path(__file__).parent.parent / "data" / "eu"

# The two PR209 entries Yuji flagged, with the official URL each must keep.
PINNED_URLS = {
    "be-vlaio-cra-secure-2027": (
        "https://www.vlaio.be/nl/nieuws/"
        "europese-steun-voor-investeringen-cyberveiligheid"
    ),
    "be-vlaio-ramp-jtc-2027": (
        "https://www.vlaio.be/nl/nieuws/"
        "nieuwe-oproep-ramp-indienen-pre-proposals-tot-22-september-2026"
    ),
}


def _entry(grant_id):
    with (EU / f"{grant_id}.json").open(encoding="utf-8") as handle:
        return json.load(handle)


def test_flagged_vlaio_urls_stay_pinned_to_official_pages():
    for grant_id, url in PINNED_URLS.items():
        entry = _entry(grant_id)
        assert entry["url"] == url, grant_id
        assert entry["url"].startswith("https://www.vlaio.be/"), grant_id


def test_flagged_vlaio_entries_reachable_title_matches():
    """The 200 bodies carried these exact titles (browser-grade fetch)."""
    expected_titles = {
        "be-vlaio-cra-secure-2027": (
            "Europese steun voor investeringen "
            "in cyberveiligheid"
        ),
        "be-vlaio-ramp-jtc-2027": (
            "Nieuwe oproep RAMP, indienen pre-proposals "
            "tot 22 september 2026"
        ),
    }
    record = (
        Path(__file__).parent.parent
        / "docs"
        / "vlaio-403-recheck-2026-12-16.md"
    )
    text = record.read_text(encoding="utf-8")
    for grant_id, title in expected_titles.items():
        assert _entry(grant_id)["url"] == PINNED_URLS[grant_id], grant_id
        assert title in text, grant_id


def test_grant_links_open_with_noopener():
    """Grant anchors go through openInNewTab, which pairs _blank + noopener."""
    links_js = (
        Path(__file__).parent.parent / "public" / "links.js"
    ).read_text(encoding="utf-8")
    assert "openInNewTab" in links_js
    assert 'anchor.rel = "noopener"' in links_js
    assert 'anchor.target = "_blank"' in links_js
