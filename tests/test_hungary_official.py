"""Hungary batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Hungarian funder https link (NKFIH at nkfih.gov.hu, the Hungarian
Development Bank at mfb.hu, or the Széchenyi Plan Plus portal at
palyazat.gov.hu), and have a distinct id; a Hungary region must exist
so the region calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

HU = Path(__file__).parent.parent / "data" / "hu"

OFFICIAL_PREFIXES = (
    "https://nkfih.gov.hu/",
    "https://www.mfb.hu/",
    "https://mfb.hu/",
    "https://www.palyazat.gov.hu/",
    "https://palyazat.gov.hu/",
)

# Dated calls whose deadline has now passed (closed).
KNOWN_CLOSED = {
    "hu-2025-111-iparjog-ip-protection",
    "hu-2026-123-networking-european-orgs",
    "hu-2026-412-hu-rizon-international",
    "hu-ginop-plusz-211-24-focus-area-innovation",
    "hu-ginop-plusz-214-25-sme-commercialisation",
    "hu-ginop-plusz-216-25-large-company-focus-area-innovation",
    "hu-ginop-plusz-221-25-research-infrastructure",
}


def hungary_entries():
    out = []
    for path in sorted(HU.glob("hu-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Hungary":
            out.append(rec)
    return out


EXPECTED_IDS = {
    "hu-2025-111-iparjog-ip-protection",
    "hu-2025-122-eureka-participation",
    "hu-2026-122-tet-bilateral-st-cooperation",
    "hu-2026-123-networking-european-orgs",
    "hu-2026-412-hu-rizon-international",
    "hu-dimop-plusz-123a-24-sme-digitalisation-combined-loan",
    "hu-dimop-plusz-123b-24-sme-digitalisation-loan",
    "hu-ginop-plusz-114-25-startup-development-services",
    "hu-ginop-plusz-143-24-sme-technology-plusz-loan",
    "hu-ginop-plusz-144-24-sme-technology-budapest-loan",
    "hu-ginop-plusz-145-25-national-champions-combined-loan",
    "hu-ginop-plusz-211-24-focus-area-innovation",
    "hu-ginop-plusz-213-24-sme-innovation-capacity",
    "hu-ginop-plusz-214-25-sme-commercialisation",
    "hu-ginop-plusz-215-26-life-sciences-catalyst",
    "hu-ginop-plusz-216-25-large-company-focus-area-innovation",
    "hu-ginop-plusz-221-25-research-infrastructure",
    "hu-ginop-plusz-251-25-early-stage-rd-vc",
    "hu-ginop-plusz-252-26-tech-vc",
    "hu-kehop-plusz-416-25-sme-energy-efficiency-loan",
    "hu-kehop-plusz-425-25-geothermal-energy-loan",
    "hu-mfb-agrar-forgoeszkoz-2025",
    "hu-mfb-elelmiszeripari-forgoeszkoz-2025",
    "hu-mfb-tesz-forgoeszkoz-2025",
    "hu-mfb-zold-lendulet-hitelprogram",
    "hu-widera-travel-grants",
}


def test_hungary_entries_present():
    ids = {r["id"] for r in hungary_entries()}
    assert EXPECTED_IDS <= ids, EXPECTED_IDS - ids


def test_hungary_region_bucket_exists():
    assert "Hungary" in validate.REGIONS


def test_hungary_entries_validate():
    entries = hungary_entries()
    assert len(entries) >= 14
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_hungary_official_links():
    for rec in hungary_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_hungary_unique_ids():
    ids = [r["id"] for r in hungary_entries()]
    assert len(ids) == len(set(ids))


def test_hungary_ids_match_filenames():
    for path in sorted(HU.glob("hu-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_hungary_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in hungary_entries():
        dl = rec["deadline"]
        if dl == "rolling":
            continue
        if rec["id"] in KNOWN_CLOSED:
            assert dl < today, (rec["id"], dl)
        else:
            assert dl >= today, (rec["id"], dl)
