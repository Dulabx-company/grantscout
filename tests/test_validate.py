import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

GULF = Path(__file__).parent.parent / "data" / "gulf"


def base() -> dict:
    return copy.deepcopy(validate.load_dir(GULF)[0])


def test_gulf_entries_are_valid():
    entries = validate.load_dir(GULF)
    ids = [entry["id"] for entry in entries]
    # every loaded gulf entry must validate cleanly
    for entry in entries:
        assert validate.validate(entry) == []
    # sanity: we have coverage across multiple Gulf countries
    assert len(ids) >= 10


def test_gulf_folder_holds_no_eu_region_entries():
    # EU/UK programmes live in data/eu, not data/gulf (regression guard).
    for entry in validate.load_dir(GULF):
        assert entry["region"] != "EU", f"{entry['id']} has region EU but is stored in data/gulf"


def test_missing_title_rejected():
    entry = base()
    del entry["title"]
    assert validate.validate(entry)


def test_bad_deadline_rejected():
    entry = base()
    entry["deadline"] = "next week"
    assert validate.validate(entry)


def test_http_url_rejected():
    entry = base()
    entry["url"] = "http://x.org"
    assert validate.validate(entry)


def test_bad_region_rejected():
    entry = base()
    entry["region"] = "Mars"
    assert validate.validate(entry)


def test_extra_field_rejected():
    entry = base()
    entry["foo"] = 1
    assert validate.validate(entry)


def test_empty_sectors_rejected():
    entry = base()
    entry["sectors"] = []
    assert validate.validate(entry)


def test_bad_id_rejected():
    entry = base()
    entry["id"] = "Bad Id"
    assert validate.validate(entry)


def test_invalid_calendar_date_rejected():
    entry = base()
    entry["deadline"] = "2027-02-30"
    assert validate.validate(entry)
