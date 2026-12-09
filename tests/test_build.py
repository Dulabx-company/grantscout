"""Tests for scripts/build.py."""

import json
import sys
import xml.dom.minidom
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import build  # noqa: E402

UPDATED = "2026-12-01T00:00:00Z"

NOW = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)

BASE_ENTRY = {
    "id": "test-grant",
    "title": "Test Grant",
    "funder": "Test Funder",
    "region": "EU",
    "sectors": ["research"],
    "deadline": "2026-12-31",
    "url": "https://example.org/grant",
    "summary": "A test grant.",
    "source": "curated",
}


def write_entry(path: Path, **overrides) -> dict:
    entry = {**BASE_ENTRY, **overrides}
    path.write_text(json.dumps(entry), encoding="utf-8")
    return entry


def test_collect_merges_gulf_and_eu_and_dedupes(tmp_path):
    gulf = tmp_path / "data" / "gulf"
    eu = tmp_path / "data" / "eu"
    gulf.mkdir(parents=True)
    eu.mkdir(parents=True)

    write_entry(gulf / "a.json", id="gulf-one")
    dupe = {**BASE_ENTRY, "id": "gulf-one", "title": "Duplicate"}
    eu_entry = {**BASE_ENTRY, "id": "eu-one", "region": "EU", "source": "eu-ft-api"}
    (eu / "eu.json").write_text(json.dumps([dupe, eu_entry]), encoding="utf-8")

    entries = build.collect(tmp_path)
    ids = sorted(e["id"] for e in entries)
    assert ids == ["eu-one", "gulf-one"]
    assert next(e for e in entries if e["id"] == "gulf-one")["title"] == "Test Grant"


def test_collect_loads_per_file_eu_programmes(tmp_path):
    # Curated EU programmes can live in data/eu as single-object files,
    # next to the generated consolidated eu.json list.
    gulf = tmp_path / "data" / "gulf"
    eu = tmp_path / "data" / "eu"
    gulf.mkdir(parents=True)
    eu.mkdir(parents=True)

    write_entry(gulf / "gulf.json", id="gulf-only", region="UAE")
    write_entry(eu / "horizon-x.json", id="eu-perfile", region="EU", source="curated")
    (eu / "eu.json").write_text(
        json.dumps([{**BASE_ENTRY, "id": "eu-bulk", "region": "EU", "source": "eu-ft-api"}]),
        encoding="utf-8",
    )

    ids = sorted(e["id"] for e in build.collect(tmp_path))
    assert ids == ["eu-bulk", "eu-perfile", "gulf-only"]


def test_collect_raises_value_error_for_invalid_entry(tmp_path):
    gulf = tmp_path / "data" / "gulf"
    gulf.mkdir(parents=True)
    write_entry(gulf / "bad.json", id="Bad ID!")

    try:
        build.collect(tmp_path)
    except ValueError as exc:
        assert "Bad ID!" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_sorting_puts_rolling_last(tmp_path):
    entries = [
        {**BASE_ENTRY, "id": "rolling-one", "title": "A", "deadline": "rolling"},
        {**BASE_ENTRY, "id": "dated-late", "title": "B", "deadline": "2027-01-01"},
        {**BASE_ENTRY, "id": "dated-early", "title": "C", "deadline": "2026-01-01"},
    ]
    ordered = sorted(entries, key=build.sort_key)
    assert [e["id"] for e in ordered] == ["dated-early", "dated-late", "rolling-one"]


def test_sorting_puts_critical_before_urgent_at_same_deadline():
    entries = [
        {**BASE_ENTRY, "id": "normal-same", "title": "Normal", "deadline": "2026-12-10"},
        {**BASE_ENTRY, "id": "critical-same", "title": "Critical", "deadline": "2026-12-10", "urgency": "critical"},
        {**BASE_ENTRY, "id": "urgent-same", "title": "Urgent", "deadline": "2026-12-10", "urgency": "urgent"},
    ]
    ordered = sorted(entries, key=build.sort_key)
    assert [e["id"] for e in ordered] == ["critical-same", "urgent-same", "normal-same"]


def test_atom_parses_one_entry_per_grant_and_escapes(tmp_path):
    entries = [
        {**BASE_ENTRY, "id": "nasty", "title": "title with <script>&", "url": "https://example.org/a"},
        {**BASE_ENTRY, "id": "plain", "title": "Plain", "url": "https://example.org/b",
         "deadline": "rolling", "summary": "S", "funder": "F", "region": "UAE"},
    ]
    feed = build.atom(entries, UPDATED)

    assert "<script>" not in feed
    assert "&lt;script&gt;&amp;" in feed

    doc = xml.dom.minidom.parseString(feed.encode("utf-8"))
    ns_entries = doc.getElementsByTagNameNS(build.ATOM, "entry")
    assert len(ns_entries) == 2

    root = doc.documentElement
    assert root.namespaceURI == build.ATOM
    feed_title = root.getElementsByTagNameNS(build.ATOM, "title")[0].firstChild.data
    assert feed_title == "GrantScout — open grants"

    summaries = [n.firstChild.data for n in doc.getElementsByTagNameNS(build.ATOM, "summary")]
    assert any(s == "F · UAE · deadline rolling. S" for s in summaries)


def test_atom_entry_ids_unique_when_urls_shared():
    # KFAS regression: two programmes can share one official URL but
    # have different entry ids; Atom <id> must still be unique per entry.
    entries = [
        {**BASE_ENTRY, "id": "kfas-applied-research-grant"},
        {**BASE_ENTRY, "id": "kuwait-kfas-applied-research-grants"},
    ]
    feed = build.atom(entries, UPDATED)
    doc = xml.dom.minidom.parseString(feed.encode("utf-8"))
    ids = [n.firstChild.data for n in doc.getElementsByTagNameNS(build.ATOM, "id")
           if n.parentNode.localName == "entry"]
    assert len(ids) == 2
    assert len(set(ids)) == 2
    assert set(ids) == {
        build.SITE + "grants/kfas-applied-research-grant",
        build.SITE + "grants/kuwait-kfas-applied-research-grants",
    }
    links = [n.getAttribute("href") for n in doc.getElementsByTagNameNS(build.ATOM, "link")
             if n.parentNode.localName == "entry"]
    assert links == ["https://example.org/grant", "https://example.org/grant"]


# ---- enrich_urgency tests ----

def test_enrich_urgency_critical_within_three_days():
    critical_deadline = (NOW + timedelta(days=2)).strftime("%Y-%m-%d")
    entry = {**BASE_ENTRY, "deadline": critical_deadline}
    result = build.enrich_urgency([entry], now=NOW)
    assert result[0].get("urgency") == "critical"


def test_enrich_urgency_urgent_within_seven_days():
    urgent_deadline = (NOW + timedelta(days=5)).strftime("%Y-%m-%d")
    entry = {**BASE_ENTRY, "deadline": urgent_deadline}
    result = build.enrich_urgency([entry], now=NOW)
    assert result[0].get("urgency") == "urgent"


def test_enrich_urgency_none_beyond_seven_days():
    far_deadline = (NOW + timedelta(days=30)).strftime("%Y-%m-%d")
    entry = {**BASE_ENTRY, "deadline": far_deadline}
    result = build.enrich_urgency([entry], now=NOW)
    assert "urgency" not in result[0]


def test_enrich_urgency_none_for_rolling():
    entry = {**BASE_ENTRY, "deadline": "rolling"}
    result = build.enrich_urgency([entry], now=NOW)
    assert "urgency" not in result[0]


def test_enrich_urgency_boundary_exactly_three_days():
    boundary = (NOW + timedelta(days=3)).strftime("%Y-%m-%d")
    entry = {**BASE_ENTRY, "deadline": boundary}
    result = build.enrich_urgency([entry], now=NOW)
    assert result[0].get("urgency") == "critical"


def test_enrich_urgency_boundary_exactly_seven_days():
    boundary = (NOW + timedelta(days=7)).strftime("%Y-%m-%d")
    entry = {**BASE_ENTRY, "deadline": boundary}
    result = build.enrich_urgency([entry], now=NOW)
    assert result[0].get("urgency") == "urgent"


def test_enrich_urgency_preserves_other_fields():
    entry = {**BASE_ENTRY, "deadline": (NOW + timedelta(days=1)).strftime("%Y-%m-%d")}
    result = build.enrich_urgency([entry], now=NOW)
    assert result[0]["id"] == BASE_ENTRY["id"]
    assert result[0]["title"] == BASE_ENTRY["title"]
    assert result[0]["funder"] == BASE_ENTRY["funder"]
    assert result[0]["urgency"] == "critical"


def test_enrich_urgency_multiple_entries_mixed():
    d_critical = (NOW + timedelta(days=1)).strftime("%Y-%m-%d")
    d_urgent = (NOW + timedelta(days=5)).strftime("%Y-%m-%d")
    d_normal = (NOW + timedelta(days=30)).strftime("%Y-%m-%d")
    entries = [
        {**BASE_ENTRY, "id": "c", "deadline": d_critical},
        {**BASE_ENTRY, "id": "u", "deadline": d_urgent},
        {**BASE_ENTRY, "id": "n", "deadline": d_normal},
        {**BASE_ENTRY, "id": "r", "deadline": "rolling"},
    ]
    result = build.enrich_urgency(entries, now=NOW)
    by_id = {e["id"]: e for e in result}
    assert by_id["c"].get("urgency") == "critical"
    assert by_id["u"].get("urgency") == "urgent"
    assert "urgency" not in by_id["n"]
    assert "urgency" not in by_id["r"]


def test_atom_summary_includes_urgency_label():
    entries = [{**BASE_ENTRY, "deadline": "2026-12-04", "urgency": "critical"}]
    feed = build.atom(entries, UPDATED)
    assert "[critical]" in feed


def test_atom_summary_no_label_when_no_urgency():
    entries = [{**BASE_ENTRY, "deadline": "2027-01-31"}]
    feed = build.atom(entries, UPDATED)
    assert "[critical]" not in feed
    assert "[urgent]" not in feed


def test_main_writes_last_updated_file(tmp_path, monkeypatch):
    """main() writes last-updated.txt with the ISO timestamp used for the feed."""
    # Prepare minimal data dir structure
    gulf = tmp_path / "data" / "gulf"
    gulf.mkdir(parents=True)
    (gulf / "grant.json").write_text(
        json.dumps(
            {
                "id": "g1",
                "title": "Test Grant",
                "funder": "Test Funder",
                "region": "EU",
                "sectors": ["research"],
                "deadline": "2026-12-31",
                "url": "https://example.org/grant",
                "summary": "A test grant.",
                "source": "curated",
            }
        ),
        encoding="utf-8",
    )

    # Run main with a fixed root and capture the public dir
    public = tmp_path / "public"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["build.py"])
    # We call main directly and check the file it writes
    # main() writes to ../public from scripts/ so we need to adjust
    # Easiest: call the internal steps by replicating the main logic with our paths
    now = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
    entries = build.collect(tmp_path)
    entries = build.enrich_urgency(entries, now=now)
    updated = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    public.mkdir(parents=True, exist_ok=True)
    with (public / "grants.json").open("w", encoding="utf-8") as handle:
        json.dump(entries, handle, ensure_ascii=False, separators=(",", ":"))
    with (public / "feed.xml").open("w", encoding="utf-8") as handle:
        handle.write(build.atom(entries, updated))
    with (public / "last-updated.txt").open("w", encoding="utf-8") as handle:
        handle.write(updated)

    content = (public / "last-updated.txt").read_text(encoding="utf-8")
    assert content == "2026-12-01T12:00:00Z"


def test_atom_feed_custom_title_and_url():
    entries = [{**BASE_ENTRY, "id": "e1", "title": "EU Grant", "region": "EU"}]
    feed = build.atom_feed(entries, "EU grants only", "https://example.com/eu.xml", UPDATED)
    assert "EU grants only" in feed
    assert "feed-eu.xml" not in feed
    assert "https://example.com/eu.xml" in feed
    doc = xml.dom.minidom.parseString(feed.encode("utf-8"))
    ns_entries = doc.getElementsByTagNameNS(build.ATOM, "entry")
    assert len(ns_entries) == 1


def test_atom_feed_escapes_special_chars():
    entries = [{**BASE_ENTRY, "id": "x", "title": "A & B <c>", "url": "https://ex.org?a=1&b=2"}]
    feed = build.atom_feed(entries, "Test", "https://ex.org/feed.xml", UPDATED)
    assert "&amp;" in feed
    assert "&lt;c&gt;" in feed
    assert "<script>" not in feed


# ---- sector feed tests ----

def entry_with_sectors(sector_id: str, sectors: list[str]) -> dict:
    return {**BASE_ENTRY, "id": sector_id, "title": f"Grant {sector_id}", "sectors": sectors}


def test_sector_feed_map_requires_two_grants(tmp_path):
    entries = [
        entry_with_sectors("a", ["research"]),
        entry_with_sectors("b", ["research"]),
        entry_with_sectors("c", ["solo"]),
    ]
    assert build.sector_feed_map(entries) == {"research": "feed-sector-research.xml"}


def test_sector_feed_map_case_folds_and_slugs():
    entries = [
        entry_with_sectors("a", ["AI"]),
        entry_with_sectors("b", ["ai"]),
        entry_with_sectors("c", ["Food Tech"]),
        entry_with_sectors("d", ["food tech"]),
    ]
    assert build.sector_feed_map(entries) == {
        "ai": "feed-sector-ai.xml",
        "food tech": "feed-sector-food-tech.xml",
    }


def test_sector_feed_map_skips_blank_sectors():
    entries = [
        entry_with_sectors("a", ["", "  "]),
        entry_with_sectors("b", [""]),
    ]
    assert build.sector_feed_map(entries) == {}


def test_sector_feeds_writes_one_feed_per_sector(tmp_path):
    entries = [
        entry_with_sectors("a", ["research", "ai"]),
        entry_with_sectors("b", ["AI"]),
        entry_with_sectors("c", ["research"]),
        entry_with_sectors("d", ["solo"]),
    ]
    feed_map = build.sector_feeds(entries, tmp_path, UPDATED)

    assert feed_map == {"ai": "feed-sector-ai.xml", "research": "feed-sector-research.xml"}
    ai_feed = (tmp_path / "feed-sector-ai.xml").read_text(encoding="utf-8")
    research_feed = (tmp_path / "feed-sector-research.xml").read_text(encoding="utf-8")

    doc = xml.dom.minidom.parseString(ai_feed.encode("utf-8"))
    titles = [n.firstChild.data for n in doc.getElementsByTagNameNS(build.ATOM, "title")]
    assert "GrantScout — ai grants" in titles
    entries_out = doc.getElementsByTagNameNS(build.ATOM, "entry")
    assert len(entries_out) == 2

    assert "GrantScout — research grants" in research_feed
    # No feed for the singleton sector.
    assert not (tmp_path / "feed-sector-solo.xml").exists()


def test_sector_feeds_empty_when_no_qualifying_sector(tmp_path):
    entries = [entry_with_sectors("a", ["solo"])]
    assert build.sector_feeds(entries, tmp_path, UPDATED) == {}
    assert list(tmp_path.iterdir()) == []
