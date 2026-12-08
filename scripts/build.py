#!/usr/bin/env python3
"""Build GrantScout published data (grants.json + Atom feed). Stdlib only."""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from validate import load_dir, validate

ATOM = "http://www.w3.org/2005/Atom"
SITE = "https://dulabx-company.github.io/grantscout/"
FEED_URL = SITE + "feed.xml"
MAX_ENTRIES = 200


def load_eu_dir(eu_dir: Path) -> list[dict]:
    """Load EU entries from data/eu, in sorted filename order.

    The generated data/eu/eu.json holds a list of entries; any other
    *.json file is a single programme object. Both shapes are accepted so
    curated EU programmes can live next to the generated bulk feed.
    """
    entries: list[dict] = []
    eu_dir = Path(eu_dir)
    for file in sorted(eu_dir.glob("*.json")):
        with file.open(encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            entries.extend(data)
        else:
            entries.append(data)
    return entries


def collect(root: Path) -> list[dict]:
    """Load gulf + eu entries, validate, de-duplicate by id (first wins)."""
    root = Path(root)
    entries: list[dict] = list(load_dir(root / "data" / "gulf"))
    entries.extend(load_eu_dir(root / "data" / "eu"))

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
    return _atom_feed(entries, "GrantScout — open grants", FEED_URL, updated)


def atom_feed(entries, title: str, feed_url: str, updated: str) -> str:
    """Return a custom Atom 1.0 feed (e.g. per-region)."""
    return _atom_feed(entries, title, feed_url, updated)


def sector_feed_map(entries: list[dict]) -> dict[str, str]:
    """Map sector key -> feed filename for sectors with 2+ grants.

    Sector keys are case-folded and trimmed so 'AI' and 'ai' share one feed.
    Singleton sectors are skipped; the feed filename slug keeps only
    lowercase alphanumerics and hyphens.
    """
    keys: dict[str, int] = {}
    for entry in entries:
        for sector in entry.get("sectors", []):
            key = sector.strip().lower()
            if key:
                keys[key] = keys.get(key, 0) + 1
    return {
        key: f"feed-sector-{re.sub(r'[^a-z0-9]+', '-', key).strip('-')}.xml"
        for key, count in keys.items()
        if count >= 2
    }


def sector_feeds(entries: list[dict], public: Path, updated: str) -> dict[str, str]:
    """Write one Atom feed per sector listed in sector_feed_map; return the map."""
    feed_map = sector_feed_map(entries)
    for key, filename in sorted(feed_map.items()):
        sector_entries = [e for e in entries if key in [s.strip().lower() for s in e.get("sectors", [])]]
        with (public / filename).open("w", encoding="utf-8") as handle:
            handle.write(
                atom_feed(
                    sector_entries,
                    f"GrantScout — {key} grants",
                    SITE + filename,
                    updated,
                )
            )
    return feed_map


def _atom_feed(entries, title: str, feed_url: str, updated: str) -> str:
    ET.register_namespace("", ATOM)
    root = ET.Element(f"{{{ATOM}}}feed")
    ET.SubElement(root, f"{{{ATOM}}}title").text = title
    ET.SubElement(root, f"{{{ATOM}}}id").text = SITE
    ET.SubElement(root, f"{{{ATOM}}}updated").text = updated
    ET.SubElement(root, f"{{{ATOM}}}link", {"href": feed_url, "rel": "self"})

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

    # Per-region feeds.
    from collections import Counter
    region_counts = Counter(e["region"] for e in entries)
    region_entries: dict[str, list[dict]] = {}
    for e in entries:
        region_entries.setdefault(e["region"], []).append(e)

    region_feed_map: dict[str, str] = {}
    for region, region_entries_list in sorted(region_entries.items()):
        safe_region = region.replace(" ", "-").lower()
        filename = f"feed-{safe_region}.xml"
        url = SITE + filename
        region_feed_map[region] = filename
        with (public / filename).open("w", encoding="utf-8") as handle:
            handle.write(atom_feed(region_entries_list, f"GrantScout — {region} grants", url, updated))

    # Write a JSON map of region -> feed filename for the UI.
    with (public / "feeds.json").open("w", encoding="utf-8") as handle:
        json.dump(region_feed_map, handle, ensure_ascii=False, separators=(",", ":"))

    # Per-sector Atom feeds (sectors with 2+ grants) plus the UI map.
    sector_feed_map = sector_feeds(entries, public, updated)
    with (public / "sector-feeds.json").open("w", encoding="utf-8") as handle:
        json.dump(sector_feed_map, handle, ensure_ascii=False, separators=(",", ":"))

    with (public / "last-updated.txt").open("w", encoding="utf-8") as handle:
        handle.write(updated)

    print(f"built {len(entries)} grants")
    return 0


if __name__ == "__main__":
    sys.exit(main())
