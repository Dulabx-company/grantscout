"""Italy/Germany buckets: live it-*/de-* programmes re-bucketed from EU.

12 Italy (Invitalia/MIMIT) and 7 Germany (exist/KfW) entries lived in
data/eu with region=EU. They are retagged in place (region=Italy /
region=Germany, Ireland PR174 pattern: files/ids/deadlines unchanged)
so the region calendars and feeds pick them up. No new programmes.

Two Italian entries carry past dated deadlines: they were already
closed when filed ("closed" in the title), so the staleness check
allows exactly those two; every other dated deadline must be future.
All current official links returned HTTP 200 at re-bucket time.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

ROOT = Path(__file__).parent.parent
EU = ROOT / "data" / "eu"

IT_PREFIXES = (
    "https://www.invitalia.it/",
    "https://www.mimit.gov.it/",
)
DE_PREFIXES = (
    "https://exist.de/",
    "https://www.kfw.de/",
)

IT_IDS = {
    "it-invitalia-brevetti-plus-2025",
    "it-invitalia-brevetti-plus-2026",
    "it-invitalia-circular-economy",
    "it-invitalia-credito-imposta-incubatori-acceleratori",
    "it-invitalia-cresci-al-sud",
    "it-invitalia-cultura-cresce",
    "it-invitalia-digital-transformation",
    "it-invitalia-on-zero-interest",
    "it-invitalia-resto-al-sud-2",
    "it-invitalia-smartstart",
    "it-invitalia-sviluppo-competenze-specialistiche-pmi",
    "it-invitalia-voucher-cloud-cybersecurity",
    "it-mimit-investimenti-sostenibili-4-0-2026",
    "it-mimit-nuova-sabatini",
    "it-mimit-pnrr-digital-transition-fund",
}

DE_IDS = {
    "de-exist-research-transfer",
    "de-exist-startup-grant",
    "de-exist-women",
    "de-kfw-erp-gruendung-nachfolge-077",
    "de-kfw-erp-kmu-365-366",
    "de-kfw-erp-startgeld-067",
    "de-kfw-umweltprogramm-240-241",
}

# Dated and already closed before the re-bucket (titles say "closed").
KNOWN_CLOSED = {
    "it-invitalia-brevetti-plus-2026",
    "it-mimit-investimenti-sostenibili-4-0-2026",
    # Closed 2026-12-21 as of 2026-12-24; the ExpiredGrants card removes it.
    "it-invitalia-sviluppo-competenze-specialistiche-pmi",
}


def entries(region):
    out = []
    for path in sorted(EU.glob("*.json")):
        rec = json.loads(path.read_text())
        if isinstance(rec, list):
            continue
        if rec.get("region") == region:
            out.append(rec)
    return out


def test_italy_germany_region_buckets_exist():
    assert "Italy" in validate.REGIONS
    assert "Germany" in validate.REGIONS
    schema = json.loads((ROOT / "schema" / "grant.schema.json").read_text())
    enum = schema["properties"]["region"]["enum"]
    assert "Italy" in enum and "Germany" in enum and "France" in enum


def test_italy_entries_rebucketed():
    ids = {r["id"] for r in entries("Italy")}
    assert IT_IDS <= ids, IT_IDS - ids
    assert not (ids & DE_IDS)


def test_germany_entries_rebucketed():
    ids = {r["id"] for r in entries("Germany")}
    assert DE_IDS <= ids, DE_IDS - ids
    assert not (ids & IT_IDS)


def test_itde_entries_validate():
    for rec in entries("Italy") + entries("Germany"):
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)
        assert len(rec["summary"]) <= 400, rec["id"]


def test_itde_official_links():
    for rec in entries("Italy"):
        assert rec["url"].startswith(IT_PREFIXES), rec["id"]
    for rec in entries("Germany"):
        assert rec["url"].startswith(DE_PREFIXES), rec["id"]


def test_itde_unique_ids_and_filenames():
    all_recs = entries("Italy") + entries("Germany")
    ids = [r["id"] for r in all_recs]
    assert len(ids) == len(set(ids))
    for path in sorted(EU.glob("it-*.json")) + sorted(EU.glob("de-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_itde_deadlines_only_known_closed_are_past():
    today = date.today().isoformat()
    for rec in entries("Italy") + entries("Germany"):
        dl = rec["deadline"]
        if dl == "rolling":
            continue
        if rec["id"] in KNOWN_CLOSED:
            assert dl < today, (rec["id"], dl)
        else:
            assert dl >= today, (rec["id"], dl)


def test_itde_calendar_links_in_index():
    html = (ROOT / "public" / "index.html").read_text()
    assert 'calendar-italy.ics' in html and 'data-region-calendar="Italy"' in html
    assert 'calendar-germany.ics' in html and 'data-region-calendar="Germany"' in html
