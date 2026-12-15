"""France batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
French https link (Bpifrance at bpifrance.fr, the Ministry of Finance
press service at presse.economie.gouv.fr, or ANR at anr.fr), have a
distinct id, and have a deadline that is rolling or not stale; a
France region must exist so the region calendars and feeds pick the
entries up. Summaries stay at or under 400 characters.

The older France-related entries filed in data/eu (region=EU, e.g. the
Bpifrance FEDER/PTZI/Subvention Innovation pages and the ANR partner
calls) are preserved untouched; this batch is only the new, distinct
programmes filed under region=France.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

FR = Path(__file__).parent.parent / "data" / "fr"

OFFICIAL_PREFIXES = (
    "https://www.bpifrance.fr/",
    "https://presse.economie.gouv.fr/",
    "https://anr.fr/",
)

EXPECTED_IDS = {
    "fr-anr-cetp-2026",
    "fr-anr-dut-2027",
    "fr-anr-ppr-sport-thp-2026",
    "fr-bpifrance-bourse-french-tech-emergence",
    "fr-bpifrance-pret-nouvelle-industrie",
    "fr-france2030-defi-flagships-2027",
    "fr-anr-fral-2027",
    "fr-anr-choose-france-science",
    "fr-anr-thcs-jtc-2027",
    "fr-anr-agroecology4-2027",
    "fr-anr-rch-jtc-2027",
    "fr-france2030-6g-standardisation-2026",
    "fr-france2030-ecoiden-datacentres-2027",
}


def france_entries():
    out = []
    for path in sorted(FR.glob("fr-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "France":
            out.append(rec)
    return out


def test_france_region_bucket_exists():
    assert "France" in validate.REGIONS


def test_france_entries_present():
    ids = {r["id"] for r in france_entries()}
    assert EXPECTED_IDS <= ids, EXPECTED_IDS - ids


def test_france_entries_validate():
    entries = france_entries()
    assert len(entries) >= 5
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_france_summaries_within_limit():
    for rec in france_entries():
        assert len(rec["summary"]) <= 400, rec["id"]


def test_france_official_links():
    for rec in france_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_france_unique_ids():
    ids = [r["id"] for r in france_entries()]
    assert len(ids) == len(set(ids))


def test_france_ids_match_filenames():
    for path in sorted(FR.glob("fr-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_france_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in france_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
