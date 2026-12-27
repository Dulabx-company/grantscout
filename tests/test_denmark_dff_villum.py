"""Denmark DFF + Villum Foundation batch: new official sources for GrantScout.

Every entry must validate against the grant schema, carry an official
Danish funder https link (Independent Research Fund Denmark at dff.dk,
Villum Foundation at villumfonden.dk), and have a distinct id so the
Denmark region calendars, sector feeds and Atom feeds pick the entries
up. Summaries stay at or under 400 characters.
"""

import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

EU = Path(__file__).parent.parent / "data" / "eu"

GLOBS = ("dk-dff-*.json", "dk-villum-*.json")

DFF_PREFIX = "https://dff.dk/"
VILLUM_PREFIX = "https://villumfonden.dk/"


def batch_entries() -> list[dict]:
    """All data/eu dk-dff-* / dk-villum-* entries in this batch."""
    entries = []
    for pattern in GLOBS:
        for file in sorted(EU.glob(pattern)):
            with file.open(encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, list):
                entries.extend(data)
            else:
                entries.append(data)
    return entries


def test_batch_has_entries():
    assert len(batch_entries()) >= 4, "expected at least four DFF/Villum entries"


def test_each_entry_is_schema_valid():
    for entry in batch_entries():
        problems = validate.validate(entry)
        assert not problems, f"{entry.get('id')}: {problems}"


def test_region_is_denmark():
    for entry in batch_entries():
        assert entry["region"] == "Denmark", f"{entry['id']} must be Denmark"


def test_urls_are_official_danish_sources():
    for entry in batch_entries():
        url = entry["url"]
        if entry["id"].startswith("dk-dff-"):
            assert url.startswith(DFF_PREFIX), f"{entry['id']}: {url}"
        else:
            assert url.startswith(VILLUM_PREFIX), f"{entry['id']}: {url}"


def test_ids_are_unique_and_match_slug_rule():
    ids = [e["id"] for e in batch_entries()]
    assert len(ids) == len(set(ids)), f"duplicate ids: {sorted(ids)}"
    for entry in batch_entries():
        assert re.match(r"^[a-z0-9-]+$", entry["id"]), f"bad id {entry['id']}"


def test_deadlines_are_valid_and_not_already_overdue():
    today = date.today().isoformat()
    for entry in batch_entries():
        deadline = entry["deadline"]
        assert deadline == "rolling" or deadline >= today, (
            f"{entry['id']} deadline {deadline} is in the past"
        )


def test_source_is_curated():
    for entry in batch_entries():
        assert entry["source"] == "curated", f"{entry['id']} must be curated"


def test_funders_are_the_two_new_official_sources():
    for entry in batch_entries():
        if entry["id"].startswith("dk-dff-"):
            assert "Independent Research Fund Denmark" in entry["funder"]
        else:
            assert "Villum Foundation" in entry["funder"]
