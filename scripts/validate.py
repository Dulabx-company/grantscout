#!/usr/bin/env python3
"""Validate GrantScout grant entries with the standard library only."""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

REGIONS = {"EU", "UAE", "Qatar", "Saudi Arabia", "GCC", "Kuwait", "Oman", "Bahrain", "Norway", "Denmark", "Finland", "Sweden", "Netherlands", "Switzerland", "Austria", "Belgium", "Czechia", "Hungary", "Poland", "Slovakia", "Lithuania", "Romania", "Estonia", "Bulgaria", "Croatia", "Slovenia", "Latvia", "Ireland", "Spain", "Portugal", "Greece", "France", "Italy", "Germany", "Luxembourg"}
SOURCES = {"eu-ft-api", "curated", "liaa"}
ID_RE = re.compile(r"^[a-z0-9-]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

REQUIRED = ["id", "title", "funder", "region", "sectors", "deadline", "url", "summary", "source"]
# Optional fields allowed in addition to the required ones.
# `closed` marks a dated call whose deadline has passed; the live feed
# still drops past-deadline entries, so the marker records that state in
# the data without changing what is published.
OPTIONAL = {"closed"}


def _is_str(value: object) -> bool:
    return isinstance(value, str)


def validate(entry: dict) -> list[str]:
    """Return human-readable problems; an empty list means the entry is valid."""
    problems: list[str] = []

    if not isinstance(entry, dict):
        return ["entry must be a JSON object"]

    for field in REQUIRED:
        if field not in entry:
            problems.append(f"missing required field: {field}")

    for key in entry:
        if key not in REQUIRED and key not in OPTIONAL:
            problems.append(f"unexpected field: {key}")

    if "closed" in entry:
        if not isinstance(entry["closed"], bool):
            problems.append("closed must be a boolean (true/false)")

    if "id" in entry:
        value = entry["id"]
        if not _is_str(value) or not ID_RE.match(value):
            problems.append("id must be a lowercase slug matching ^[a-z0-9-]+$")

    if "title" in entry:
        value = entry["title"]
        if not _is_str(value) or not value:
            problems.append("title must be a non-empty string")

    if "funder" in entry and not _is_str(entry["funder"]):
        problems.append("funder must be a string")

    if "region" in entry:
        value = entry["region"]
        if value not in REGIONS:
            problems.append(f"region must be one of {sorted(REGIONS)}")

    if "sectors" in entry:
        value = entry["sectors"]
        if not isinstance(value, list) or not value:
            problems.append("sectors must be a non-empty list of strings")
        elif not all(_is_str(item) for item in value):
            problems.append("sectors must be a non-empty list of strings")

    if "deadline" in entry:
        value = entry["deadline"]
        if value == "rolling":
            pass
        elif not _is_str(value) or not DATE_RE.match(value):
            problems.append('deadline must be "rolling" or a YYYY-MM-DD date')
        else:
            try:
                date.fromisoformat(value)
            except ValueError:
                problems.append(f"deadline is not a valid date: {value}")

    if "url" in entry:
        value = entry["url"]
        if not _is_str(value) or not value.startswith("https://"):
            problems.append("url must be a string starting with https://")

    if "summary" in entry:
        value = entry["summary"]
        if not _is_str(value):
            problems.append("summary must be a string")
        elif len(value) > 400:
            problems.append("summary must be at most 400 characters")

    if "source" in entry:
        value = entry["source"]
        if value not in SOURCES:
            problems.append(f"source must be one of {sorted(SOURCES)}")

    return problems


def load_dir(path) -> list[dict]:
    """Load every *.json file in a directory, sorted by filename."""
    entries: list[dict] = []
    for file in sorted(Path(path).glob("*.json")):
        with file.open(encoding="utf-8") as handle:
            entries.append(json.load(handle))
    return entries


def _iter_entries(directory: Path):
    """Yield (label, entry) for a data dir; a list-valued file (eu.json)
    contributes one entry per item, any other file one entry."""
    for file in sorted(Path(directory).glob("*.json")):
        with file.open(encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            for index, entry in enumerate(data):
                yield f"{file.name}[{index}]", entry
        else:
            yield file.name, data


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    failed = False
    for sub in ("gulf", "eu", "hu", "pl", "sk", "lt", "ro", "ee", "bg", "hr", "si", "lv", "es", "pt", "gr", "fr", "de"):
        directory = root / "data" / sub
        for label, entry in _iter_entries(directory):
            problems = validate(entry)
            if problems:
                failed = True
                print(f"FAIL {sub}/{label}: {'; '.join(problems)}")
            else:
                print(f"OK {sub}/{label}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())