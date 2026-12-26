"""EU feed staleness guard (scripts/eu_feed_guard.py) behaviour.

Flags EU-region entries in public/grants.json that (a) have a dated
deadline in the past but no closed marker (#225 policy), or (b) come
from the generated EU feed while the feed data is 30+ days stale.

Run with the rest of the suite: ``python -m pytest -q tests/``.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eu_feed_guard  # noqa: E402

TODAY = date(2026, 12, 26)


def entry(region="EU", source="curated", deadline="2027-01-31", closed=None, ident="eu-test-call"):
    e = {
        "id": ident,
        "title": "Test call",
        "funder": "European Commission",
        "region": region,
        "sectors": ["research"],
        "deadline": deadline,
        "url": "https://ec.europa.eu/info/funding-tenders",
        "summary": "A test entry.",
        "source": source,
    }
    if closed is not None:
        e["closed"] = closed
    return e


def test_clean_data_has_no_flags() -> None:
    entries = [entry(), entry(region="Qatar", deadline="2026-01-01", ident="qa-old")]
    assert eu_feed_guard.find_flags(entries, TODAY, feed_age_days=10) == []


def test_past_deadline_eu_entry_without_closed_marker_is_flagged() -> None:
    entries = [entry(deadline="2026-12-21")]
    flags = eu_feed_guard.find_flags(entries, TODAY, feed_age_days=10)
    assert len(flags) == 1
    kind, ident, detail = flags[0]
    assert kind == "past-deadline-unclosed"
    assert ident == "eu-test-call"
    assert "2026-12-21" in detail


def test_past_deadline_eu_entry_with_closed_marker_passes() -> None:
    entries = [entry(deadline="2026-12-21", closed=True)]
    assert eu_feed_guard.find_flags(entries, TODAY, feed_age_days=10) == []


def test_rolling_deadline_is_never_flagged() -> None:
    entries = [entry(deadline="rolling")]
    assert eu_feed_guard.find_flags(entries, TODAY, feed_age_days=10) == []


def test_non_eu_past_deadline_entry_is_not_flagged() -> None:
    entries = [entry(region="Qatar", deadline="2026-01-01", ident="qa-old")]
    assert eu_feed_guard.find_flags(entries, TODAY, feed_age_days=10) == []


def test_stale_feed_flags_only_eu_api_entries() -> None:
    entries = [entry(source="eu-ft-api", ident="eu-api-one"), entry(source="curated", deadline="2026-01-01", ident="eu-cured-old")]
    flags = eu_feed_guard.find_flags(entries, TODAY, feed_age_days=31)
    assert [k for k, _, _ in flags] == ["past-deadline-unclosed", "stale-feed"]
    _, _, stale_detail = flags[1]
    assert "1 eu-ft-api entries" in stale_detail


def test_feed_at_exactly_thirty_days_is_not_stale() -> None:
    entries = [entry(source="eu-ft-api")]
    assert eu_feed_guard.find_flags(entries, TODAY, feed_age_days=30) == []


def test_cli_reports_flags_and_exits_non_zero(tmp_path) -> None:
    grants = tmp_path / "grants.json"
    grants.write_text(json.dumps([entry(deadline="2026-12-21")]), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "eu_feed_guard.py"), str(grants), "--now", "2026-12-26", "--feed-age-days", "10"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "FLAG past-deadline-unclosed" in result.stdout
    clean = tmp_path / "clean.json"
    clean.write_text(json.dumps([entry()]), encoding="utf-8")
    ok = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "eu_feed_guard.py"), str(clean), "--now", "2026-12-26", "--feed-age-days", "10"],
        capture_output=True,
        text=True,
    )
    assert ok.returncode == 0
    assert "OK: no unmarked past-deadline EU entries" in ok.stdout


def test_cli_on_committed_grants_json_is_hygienic() -> None:
    """The published data passes its own guard (run at CI check time)."""
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "eu_feed_guard.py"),
            str(ROOT / "public" / "grants.json"),
            "--now",
            "2026-12-26",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout
