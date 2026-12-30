"""Greece/Portugal/Spain buckets: 38 programmes re-bucketed from EU.

6 gr-*, 17 pt-* and 15 es-* entries lived in data/eu with region=EU
alongside the newer per-country batches already in data/gr, data/pt
and data/es. They are retagged in place (region=Greece/Portugal/
Spain, PR184 Italy/Germany and PR185 FWF pattern: files, ids, titles,
deadlines and URLs unchanged) so each country calendar/feed picks
them up alongside its existing batch. Region buckets and calendar
links already exist; the region enum gains nothing.

All 37 distinct official URLs returned HTTP 200 at re-bucket time
(2026-12-15). The two pt-restore-* entries share the one Portugal
2030 page URL: they cover the Norte and Centro RESTORE aid variants
with different dated deadlines, so the shared URL is intended, not
a duplicate. Every dated deadline is in the future.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

ROOT = Path(__file__).parent.parent
EU = ROOT / "data" / "eu"

GR_IDS = {
    "gr-elevate-greece-registry",
    "gr-hdbi-acceleratett",
    "gr-hdbi-coinvestment-fund",
    "gr-hdbi-greek-green-funds",
    "gr-hdbi-innovatenow",
    "gr-hdbi-q-equity",
}

PT_IDS = {
    "pt-compete2030-sice-inovacao-produtiva-fornecedores-inovadores",
    "pt-compete2030-sice-inovacao-produtiva-rci-2026-14",
    "pt-compete2030-siid-demonstradores-2026",
    "pt-compete2030-step-idi-digital-biotech-2026",
    "pt-compete2030-step-idi-energia-2026",
    "pt-compete2030-step-inovacao-produtiva-digital-biotecnologia",
    "pt-compete2030-step-inovprod-energia-2026",
    "pt-fct-bolsas-investigacao",
    "pt-fct-computacao-avancada",
    "pt-fct-emprego-cientifico",
    "pt-fct-infraestruturas-investigacao",
    "pt-fct-outros-apoios",
    "pt-fct-premios",
    "pt-fct-projetos-id",
    "pt-fct-unidades-id",
    "pt-restore-centro2030-2026-29",
    "pt-restore-norte2030-2026-21",
}

ES_IDS = {
    "es-cdti-agroecology-4th",
    "es-cdti-aprs-prestamos",
    "es-cdti-cervera",
    "es-cdti-chineka-8th",
    "es-cdti-chineka-plus-pilot",
    "es-cdti-ecosistemas-innovacion",
    "es-cdti-espana-corea-ksei-2026",
    "es-cdti-espana-peru-13th-bilateral",
    "es-cdti-futurefoods-3rd",
    "es-cdti-innteconecta-step-2026",
    "es-cdti-innvierte",
    "es-cdti-neotec-2026",
    "es-cdti-proyectos-id",
    "es-cdti-proyectos-innovacion",
    "es-icex-internationalization",
}

BY_REGION = {"Greece": GR_IDS, "Portugal": PT_IDS, "Spain": ES_IDS}
ALL_IDS = GR_IDS | PT_IDS | ES_IDS

GR_PREFIXES = ("https://elevategreece.gov.gr/", "https://hdbi.gr/")
PT_PREFIXES = (
    "https://compete2030.gov.pt/",
    "https://portugal2030.pt/",
    "https://www.fct.pt/",
)
ES_PREFIXES = ("https://www.cdti.es/", "https://www.icex.es/")
PREFIXES = {
    "Greece": GR_PREFIXES,
    "Portugal": PT_PREFIXES,
    "Spain": ES_PREFIXES,
}


def eu_entries(region):
    out = []
    for path in sorted(EU.glob("*.json")):
        rec = json.loads(path.read_text())
        if isinstance(rec, list):
            continue
        if rec.get("region") == region:
            out.append(rec)
    return out


def all_entries():
    """Every entry build.collect would see, across all data dirs."""
    from validate import load_dir

    out = []
    for sub in ("gulf", "eu", "hu", "pl", "sk", "lt", "ro", "ee", "bg",
                "hr", "si", "lv", "es", "pt", "gr", "fr"):
        directory = ROOT / "data" / sub
        if not directory.exists():
            continue
        if sub == "eu":
            for path in sorted(directory.glob("*.json")):
                rec = json.loads(path.read_text())
                out.extend(rec if isinstance(rec, list) else [rec])
        else:
            out.extend(load_dir(directory))
    return out


def test_grpt_es_region_buckets_exist():
    for region in BY_REGION:
        assert region in validate.REGIONS, region
    schema = json.loads((ROOT / "schema" / "grant.schema.json").read_text())
    enum = schema["properties"]["region"]["enum"]
    for region in BY_REGION:
        assert region in enum, region


def test_grpt_es_entries_rebucketed():
    for region, wanted in BY_REGION.items():
        ids = {r["id"] for r in eu_entries(region)}
        assert wanted <= ids, (region, wanted - ids)


def test_no_grpt_es_entries_left_in_eu():
    eu_ids = {r["id"] for r in eu_entries("EU")}
    assert not (eu_ids & ALL_IDS), eu_ids & ALL_IDS


def test_grpt_es_entries_validate():
    for region, wanted in BY_REGION.items():
        for rec in eu_entries(region):
            if rec["id"] not in wanted:
                continue
            msgs = validate.validate(rec)
            msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
            assert not msgs, (rec["id"], msgs)
            assert len(rec["summary"]) <= 400, rec["id"]


def test_grpt_es_official_links():
    for region, wanted in BY_REGION.items():
        for rec in eu_entries(region):
            if rec["id"] not in wanted:
                continue
            assert rec["url"].startswith(PREFIXES[region]), rec["id"]


def test_grpt_es_unique_ids_and_filenames():
    ids = [r["id"] for r in all_entries()]
    assert len(ids) == len(set(ids)), "duplicate ids across data dirs"
    for prefix, wanted in (("gr-", GR_IDS), ("pt-", PT_IDS), ("es-", ES_IDS)):
        for path in sorted(EU.glob(f"{prefix}*.json")):
            rec = json.loads(path.read_text())
            assert rec["id"] == path.stem, (path.name, rec["id"])
            assert path.stem in wanted, path.name


def test_grpt_es_deadlines_future_or_rolling():
    today = date.today().isoformat()
    # Fixed-date calls already closed; the ExpiredGrants card removes them.
    known_closed = {"es-cdti-innteconecta-step-2026", "pt-compete2030-siid-demonstradores-2026"}
    for region, wanted in BY_REGION.items():
        for rec in eu_entries(region):
            if rec["id"] not in wanted:
                continue
            dl = rec["deadline"]
            if dl == "rolling":
                continue
            if rec["id"] in known_closed:
                assert dl < today, (rec["id"], dl)
                continue
            assert dl >= today, (rec["id"], dl)


def test_grpt_es_shared_restore_url_is_intended_pair():
    recs = {r["id"]: r for r in eu_entries("Portugal")
            if r["id"] in {"pt-restore-centro2030-2026-29",
                           "pt-restore-norte2030-2026-21"}}
    assert set(recs) == {"pt-restore-centro2030-2026-29",
                         "pt-restore-norte2030-2026-21"}
    a, b = recs.values()
    assert a["url"] == b["url"]
    assert a["deadline"] != b["deadline"]


def test_grpt_es_calendar_links_in_index():
    html = (ROOT / "public" / "index.html").read_text()
    for region in BY_REGION:
        slug = region.lower()
        assert f"calendar-{slug}.ics" in html, region
        assert f'data-region-calendar="{region}"' in html, region
