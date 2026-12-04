#!/usr/bin/env python3
"""Build GrantScout published data (grants.json + Atom feed). Stdlib only."""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from validate import load_dir, validate

ATOM = "http://www.w3.org/2005/Atom"
SITE = "https://dulabx-company.github.io/grantscout/"
FEED_URL = SITE + "feed.xml"
MAX_ENTRIES = 200


def collect(root: Path) -> list[dict]:
    """Load gulf + eu entries, validate, de-duplicate by id (first wins)."""
    root = Path(root)
    entries: list[dict] = list(load_dir(root / "data" / "gulf"))

    eu_file = root / "data" / "eu" / "eu.json"
    if eu_file.exists():
        with eu_file.open(encoding="utf-8") as handle:
            entries.extend(json.load(handle))

    seen: set[str] = set()
    unique: list[dict] = []
    for entry in entries:
        problems = validate(entry)
        if problems:
            raise ValueError(f"invalid entry {entry.get('id')!r}: {'; '.join(problems)}")
        if entry["id"] in seen:
            continue
        seen.add(entry["id"])
        unique.append(entry)
    return unique


_URGENCY_ORDER = {"critical": 0, "urgent": 1}


def sort_key(e):
    """Deadline ascending, urgency critical-before-urgent at same date, rolling last, then title."""
    deadline = e["deadline"]
    urgency = _URGENCY_ORDER.get(e.get("urgency", ""), 2)
    return (deadline == "rolling", deadline if deadline != "rolling" else "", urgency, e["title"])


def enrich_urgency(entries: list[dict], now: datetime | None = None) -> list[dict]:
    """Add urgency labels to entries with near-term deadlines. Exclude past-deadline entries.

    For each non-rolling entry, compute days until deadline.
    - critical: <= 3 days remaining
    - urgent:   <= 7 days remaining
    - (none):   > 7 days or rolling
    Past-deadline entries are dropped from the output.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    enriched: list[dict] = []
    for entry in entries:
        deadline_str = entry.get("deadline", "")
        if deadline_str == "rolling":
            enriched.append(entry)
            continue
        try:
            deadline_date = datetime.strptime(deadline_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            enriched.append(entry)
            continue
        delta = (deadline_date - now).days
        if delta < 0:
            continue  # drop past-deadline entries
        if delta <= 3:
            new_entry = {**entry, "urgency": "critical"}
        elif delta <= 7:
            new_entry = {**entry, "urgency": "urgent"}
        else:
            new_entry = entry
        enriched.append(new_entry)
    return enriched


def atom(entries, updated: str) -> str:
    """Return an Atom 1.0 feed as a UTF-8 string with XML declaration."""
    ET.register_namespace("", ATOM)
    root = ET.Element(f"{{{ATOM}}}feed")
    ET.SubElement(root, f"{{{ATOM}}}title").text = "GrantScout — open grants"
    ET.SubElement(root, f"{{{ATOM}}}id").text = SITE
    ET.SubElement(root, f"{{{ATOM}}}updated").text = updated
    ET.SubElement(root, f"{{{ATOM}}}link", {"href": FEED_URL, "rel": "self"})

    for entry in sorted(entries, key=sort_key)[:MAX_ENTRIES]:
        url = entry["url"]
        node = ET.SubElement(root, f"{{{ATOM}}}entry")
        ET.SubElement(node, f"{{{ATOM}}}title").text = entry["title"]
        ET.SubElement(node, f"{{{ATOM}}}id").text = url
        ET.SubElement(node, f"{{{ATOM}}}link", {"href": url})
        ET.SubElement(node, f"{{{ATOM}}}updated").text = updated
        urgency = entry.get("urgency", "")
        urgency_label = f"[{urgency}] " if urgency else ""
        ET.SubElement(node, f"{{{ATOM}}}summary").text = (
            f"{urgency_label}{entry['funder']} · {entry['region']} · deadline {entry['deadline']}. {entry['summary']}"
        )

    ET.indent(root)
    body = ET.tostring(root, encoding="unicode")
    return '<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n' + body + "\n"


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    now = datetime.now(timezone.utc)
    entries = sorted(collect(root), key=sort_key)
    entries = enrich_urgency(entries, now=now)
    updated = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    public = root / "public"
    public.mkdir(parents=True, exist_ok=True)
    with (public / "grants.json").open("w", encoding="utf-8") as handle:
        json.dump(entries, handle, ensure_ascii=False, separators=(",", ":"))
    with (public / "feed.xml").open("w", encoding="utf-8") as handle:
        handle.write(atom(entries, updated))
    with (public / "last-updated.txt").open("w", encoding="utf-8") as handle:
        handle.write(updated)

    print(f"built {len(entries)} grants")
    return 0


if __name__ == "__main__":
    sys.exit(main())
