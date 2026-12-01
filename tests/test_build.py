"""Tests for scripts/build.py."""

import json
import sys
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import build  # noqa: E402

UPDATED = "2026-12-01T00:00:00Z"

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
    # duplicate id in eu list: first (gulf) wins
    dupe = {**BASE_ENTRY, "id": "gulf-one", "title": "Duplicate"}
    eu_entry = {**BASE_ENTRY, "id": "eu-one", "region": "EU", "source": "eu-ft-api"}
    (eu / "eu.json").write_text(json.dumps([dupe, eu_entry]), encoding="utf-8")

    entries = build.collect(tmp_path)
    ids = sorted(e["id"] for e in entries)
    assert ids == ["eu-one", "gulf-one"]
    assert next(e for e in entries if e["id"] == "gulf-one")["title"] == "Test Grant"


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


def test_atom_parses_one_entry_per_grant_and_escapes(tmp_path):
    entries = [
        {**BASE_ENTRY, "id": "nasty", "title": "title with <script>&", "url": "https://example.org/a"},
        {**BASE_ENTRY, "id": "plain", "title": "Plain", "url": "https://example.org/b",
         "deadline": "rolling", "summary": "S", "funder": "F", "region": "UAE"},
    ]
    feed = build.atom(entries, UPDATED)

    assert "<script>" not in feed  # raw markup never leaks
    assert "&lt;script&gt;&amp;" in feed

    doc = xml.dom.minidom.parseString(feed.encode("utf-8"))
    ns_entries = doc.getElementsByTagNameNS(build.ATOM, "entry")
    assert len(ns_entries) == 2

    root = doc.documentElement
    assert root.namespaceURI == build.ATOM
    feed_title = root.getElementsByTagNameNS(build.ATOM, "title")[0].firstChild.data
    assert feed_title == "GrantScout — open grants"

    # summary format
    summaries = [n.firstChild.data for n in doc.getElementsByTagNameNS(build.ATOM, "summary")]
    assert any(s == "F · UAE · deadline rolling. S" for s in summaries)
