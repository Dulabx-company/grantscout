"""Tests for the per-region ICS deadline calendars in scripts/build.py.

The calendars are generated at deploy time by scripts/build.py (like
grants.json and the Atom feeds), so these tests exercise the generator
functions directly and through region_calendars into a temp directory.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import build  # noqa: E402

UPDATED = "2026-12-01T00:00:00Z"

BASE = {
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


def entry(**overrides):
    e = dict(BASE)
    for key in overrides:
        if overrides[key] is None:
            e.pop(key, None)
        else:
            e[key] = overrides[key]
    return e


def unfold(content: str) -> list[str]:
    """Join ICS continuation lines so logical lines can be asserted on."""
    return [ln for ln in content.replace("\r\n ", "").split("\r\n") if ln]


def test_ics_calendar_excludes_rolling_and_undated():
    entries = [
        entry(id="r", deadline="rolling"),
        entry(id="undated", deadline=None),
        entry(id="ok"),
    ]
    text = build.ics_calendar(entries, "EU", UPDATED)
    lines = unfold(text)
    uids = [ln for ln in lines if ln.startswith("UID:")]
    assert uids == ["UID:ok@grantscout.dulabx"]


def test_ics_calendar_events_sorted_deadline_ascending():
    entries = [
        entry(id="late", deadline="2027-03-01", title="Late"),
        entry(id="early", deadline="2026-12-20", title="Early"),
    ]
    lines = unfold(build.ics_calendar(entries, "EU", UPDATED))
    i_late = next(i for i, ln in enumerate(lines) if ln == "UID:late@grantscout.dulabx")
    i_early = next(i for i, ln in enumerate(lines) if ln == "UID:early@grantscout.dulabx")
    assert i_early < i_late


def test_ics_calendar_escapes_text_values():
    entries = [entry(id="nasty", title="A; B, C \\ D", url="https://example.org/a;b?c=d")]
    lines = unfold(build.ics_calendar(entries, "EU", UPDATED))
    assert "SUMMARY:A\\; B\\, C \\\\ D" in lines
    assert "URL:https://example.org/a\\;b?c=d" in lines


def test_ics_calendar_crlf_and_fold_limit():
    url = "https://example.org/" + "x" * 120
    entries = [entry(id="long", url=url, title="Long " + "y" * 80)]
    text = build.ics_calendar(entries, "EU", UPDATED)
    assert text.endswith("\r\n")
    for line in text.split("\r\n")[:-1]:
        assert len(line.encode("utf-8")) <= 75, f"line too long: {len(line.encode('utf-8'))}"
    lines = unfold(text)
    assert "SUMMARY:Long " + "y" * 80 in lines


def test_ics_calendar_empty_region_is_valid_calendar():
    text = build.ics_calendar([], "Bahrain", UPDATED)
    lines = unfold(text)
    assert lines[0] == "BEGIN:VCALENDAR"
    assert lines[-1] == "END:VCALENDAR"
    assert "BEGIN:VEVENT" not in lines


def test_ics_region_filename_matches_feed_slug_rule():
    assert build.ics_region_filename("Saudi Arabia") == "calendar-saudi-arabia.ics"
    assert build.ics_region_filename("UAE") == "calendar-uae.ics"


def test_region_calendars_writes_per_region_files(tmp_path):
    entries = [
        entry(id="eu1", region="EU", deadline="2027-01-15"),
        entry(id="sa1", region="Saudi Arabia", deadline="2027-02-01"),
        entry(id="sa-roll", region="Saudi Arabia", deadline="rolling"),
    ]
    calendar_map = build.region_calendars(entries, tmp_path, UPDATED)
    assert calendar_map == {
        "EU": "calendar-eu.ics",
        "Saudi Arabia": "calendar-saudi-arabia.ics",
    }
    eu_text = (tmp_path / "calendar-eu.ics").read_text(encoding="utf-8")
    assert "DTSTART;VALUE=DATE:20270115" in eu_text
    sa_text = (tmp_path / "calendar-saudi-arabia.ics").read_text(encoding="utf-8")
    assert "DTSTART;VALUE=DATE:20270201" in sa_text
    assert "sa-roll" not in sa_text
    for filename in calendar_map.values():
        raw = (tmp_path / filename).read_bytes()
        assert raw.endswith(b"\r\n")
        assert b"\n" not in raw.replace(b"\r\n", b"")


def test_region_calendars_covers_live_grants_json(tmp_path):
    """Every dated deadline in the built grants.json lands in its region calendar."""
    root = Path(__file__).parent.parent
    grants = json.loads((root / "public" / "grants.json").read_text(encoding="utf-8"))
    calendar_map = build.region_calendars(grants, tmp_path, UPDATED)
    regions = {g["region"] for g in grants}
    assert set(calendar_map) == regions
    for region, filename in calendar_map.items():
        text = (tmp_path / filename).read_text(encoding="utf-8")
        expected = sorted(
            [
                g["deadline"]
                for g in grants
                if g["region"] == region
                and re.fullmatch(r"\d{4}-\d{2}-\d{2}", g.get("deadline", ""))
            ]
        )
        dates = re.findall(r"^DTSTART;VALUE=DATE:(\d{8})$", text, re.M)
        got = [f"{d[:4]}-{d[4:6]}-{d[6:8]}" for d in dates]
        assert got == expected, f"{filename} events do not match grants.json"
