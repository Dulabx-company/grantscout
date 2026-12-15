import copy
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import fetch_eu  # noqa: E402
import validate  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "eu_search_sample.json"


def payload() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_fixture_entries_valid():
    entries = fetch_eu.parse(payload(), date(2026, 1, 1))
    assert len(entries) >= 1
    for entry in entries:
        assert validate.validate(entry) == []


def test_future_today_drops_dated():
    entries = fetch_eu.parse(payload(), date(2100, 1, 1))
    assert all(entry["deadline"] == "rolling" for entry in entries)


def test_normalize_rejects_missing_title():
    result = copy.deepcopy(payload()["results"][0])
    result["metadata"]["title"] = []
    assert fetch_eu.normalize(result, date(2026, 1, 1)) is None


def test_normalize_rejects_http_url():
    result = copy.deepcopy(payload()["results"][0])
    result["metadata"]["url"] = ["http://example.com"]
    result["url"] = "http://example.com"
    assert fetch_eu.normalize(result, date(2026, 1, 1)) is None


def test_id_slug():
    result = copy.deepcopy(payload()["results"][0])
    result["metadata"]["identifier"] = ["HORIZON-CL5-2026-D3-01"]
    entry = fetch_eu.normalize(result, date(2026, 1, 1))
    assert entry["id"] == "eu-horizon-cl5-2026-d3-01"


def test_rewrite_legacy_topic_url():
    legacy = (
        "https://ec.europa.eu/info/funding-tenders/opportunities/data/"
        "topicDetails/172802EN"
    )
    assert fetch_eu.rewrite_url(legacy) == (
        "https://ec.europa.eu/info/funding-tenders/opportunities/portal/"
        "screen/opportunities/topic-details/172802EN"
    )
    # Portal URLs and other shapes pass through unchanged.
    assert fetch_eu.rewrite_url(
        "https://ec.europa.eu/info/funding-tenders/opportunities/portal/"
        "screen/opportunities/competitive-calls-cs/46786367"
    ).endswith("competitive-calls-cs/46786367")
    assert fetch_eu.rewrite_url("https://example.com/x") == "https://example.com/x"


def test_normalize_rewrites_legacy_topic_url():
    result = copy.deepcopy(payload()["results"][0])
    legacy = (
        "https://ec.europa.eu/info/funding-tenders/opportunities/data/"
        "topicDetails/167264EN"
    )
    result["metadata"]["url"] = [legacy]
    result["url"] = legacy
    entry = fetch_eu.normalize(result, date(2026, 1, 1))
    assert entry["url"].endswith("topic-details/167264EN")
    assert "/data/topicDetails/" not in entry["url"]
