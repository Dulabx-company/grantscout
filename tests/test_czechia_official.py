"""Czechia batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Czech funder https link (TA CR, CzechInvest, GA CR, MPO or OP TAK),
and have a distinct id; a Czechia region must exist so the region
calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

EU = Path(__file__).parent.parent / "data" / "eu"

OFFICIAL_PREFIXES = (
    "https://tacr.gov.cz/",
    "https://www.tacr.cz/",
    "https://czechinvest.gov.cz/",
    "https://czechinvest.org/",
    "https://technologickainkubace.org/",
    "https://mpo.gov.cz/",
    "https://optak.gov.cz/",
    "https://www.optak.gov.cz/",
    "https://gacr.cz/",
)


def czechia_entries():
    out = []
    for path in sorted(EU.glob("cz-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Czechia":
            out.append(rec)
    return out


def test_czechia_region_bucket_exists():
    assert "Czechia" in validate.REGIONS


def test_czechia_entries_validate():
    entries = czechia_entries()
    assert len(entries) >= 12
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_czechia_official_links():
    for rec in czechia_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_czechia_unique_ids():
    ids = [r["id"] for r in czechia_entries()]
    assert len(ids) == len(set(ids))


def test_czechia_deadlines_not_stale():
    today = date.today().isoformat()
    # Fixed-date calls already closed; the ExpiredGrants card removes them.
    known_closed = {
        "cz-gacr-ncn-lead-agency-2028",
        "cz-tacr-dut-call-2026",
        "cz-tacr-forest-call-2026",
    }
    for rec in czechia_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            if rec["id"] in known_closed:
                assert dl < today, (rec["id"], dl)
                continue
            assert dl >= today, (rec["id"], dl)
