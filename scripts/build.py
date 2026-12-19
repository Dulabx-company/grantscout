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
    hu_dir = root / "data" / "hu"
    if hu_dir.exists():
        entries.extend(load_dir(hu_dir))
    pl_dir = root / "data" / "pl"
    if pl_dir.exists():
        entries.extend(load_dir(pl_dir))
    sk_dir = root / "data" / "sk"
    if sk_dir.exists():
        entries.extend(load_dir(sk_dir))
    lt_dir = root / "data" / "lt"
    if lt_dir.exists():
        entries.extend(load_dir(lt_dir))
    ro_dir = root / "data" / "ro"
    if ro_dir.exists():
        entries.extend(load_dir(ro_dir))
    ee_dir = root / "data" / "ee"
    if ee_dir.exists():
        entries.extend(load_dir(ee_dir))
    bg_dir = root / "data" / "bg"
    if bg_dir.exists():
        entries.extend(load_dir(bg_dir))
    hr_dir = root / "data" / "hr"
    if hr_dir.exists():
        entries.extend(load_dir(hr_dir))
    si_dir = root / "data" / "si"
    if si_dir.exists():
        entries.extend(load_dir(si_dir))
    lv_dir = root / "data" / "lv"
    if lv_dir.exists():
        entries.extend(load_dir(lv_dir))
    es_dir = root / "data" / "es"
    if es_dir.exists():
        entries.extend(load_dir(es_dir))
    pt_dir = root / "data" / "pt"
    if pt_dir.exists():
        entries.extend(load_dir(pt_dir))
    gr_dir = root / "data" / "gr"
    if gr_dir.exists():
        entries.extend(load_dir(gr_dir))
    fr_dir = root / "data" / "fr"
    if fr_dir.exists():
        entries.extend(load_dir(fr_dir))
    de_dir = root / "data" / "de"
    if de_dir.exists():
        entries.extend(load_dir(de_dir))
    se_dir = root / "data" / "se"
    if se_dir.exists():
        entries.extend(load_dir(se_dir))
    # Ireland entries live in data/eu/* (region=Ireland) since the
    # PR172 dedup removed the duplicate data/ie/* batch.
    # Italy (it-*) entries likewise live in
    # data/eu/* with region=Italy/Germany (re-bucketed from EU).
    # Germany (de-*) entries live in data/eu/* (exist/KfW, region=
    # Germany) and the newer batch in data/de.
    # Austria FWF (fwf-*) entries likewise live in data/eu/* with
    # region=Austria (re-bucketed from EU; at-* FFG/aws already there).
    # Greece (gr-*), Portugal (pt-*) and Spain (es-*) entries likewise
    # live in data/eu/* with their country region (re-bucketed from EU;
    # the newer per-country batches live in data/gr|pt|es). The two
    # RESTORE entries (pt-restore-*) share one Portugal 2030 page URL.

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


def ics_region_filename(region: str) -> str:
    """Map a region name to its ICS calendar filename (same slug rule as feeds)."""
    safe_region = region.replace(" ", "-").lower()
    return f"calendar-{safe_region}.ics"


def _ics_escape(value: str) -> str:
    """Escape a TEXT value for iCalendar (RFC 5545 section 3.3.11)."""
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def _ics_fold(line: str) -> str:
    """Fold a logical line to <=75-octet physical lines (RFC 5545 section 3.1)."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts: list[str] = []
    current = ""
    current_bytes = 0
    for ch in line:
        ch_len = len(ch.encode("utf-8"))
        limit = 75 if not parts else 74  # continuation lines start with a space
        if current_bytes + ch_len > limit:
            parts.append(current)
            current = ch
            current_bytes = ch_len
        else:
            current += ch
            current_bytes += ch_len
    parts.append(current)
    return "\r\n ".join(parts)


def _ics_dtstamp(updated: str) -> str:
    """Convert an ISO-Z updated timestamp to the iCalendar UTC format.

    Falls back to the digit-only prefix so a malformed timestamp can never
    break the calendar file.
    """
    digits = re.sub(r"[^0-9]", "", updated)
    return (digits + "00000000000000")[:14]


def _ics_date(deadline: str) -> str | None:
    """Return the YYYYMMDD form of a deadline, or None if not a dated deadline."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", deadline or ""):
        return None
    try:
        return datetime.strptime(deadline, "%Y-%m-%d").strftime("%Y%m%d")
    except ValueError:
        return None


def ics_calendar(entries: list[dict], region: str, updated: str) -> str:
    """Return one iCalendar calendar for a region's dated-deadline grants.

    Rolling and undated entries are excluded: a calendar event needs a real
    date, and dates are never invented. Events are sorted by deadline.
    """
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Dulabx//GrantScout Calendar//EN",
        "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:{_ics_escape(f'GrantScout — {region} deadlines')}",
    ]
    dated = [e for e in entries if _ics_date(e.get("deadline", "")) is not None]
    for entry in sorted(dated, key=sort_key):
        date_value = _ics_date(entry["deadline"])
        url = entry["url"]
        description = (
            f"Deadline {entry['deadline']}. {entry['funder']} · {entry['region']}. "
            f"Full record: {url}"
        )
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{entry['id']}@grantscout.dulabx",
                f"DTSTAMP:{_ics_dtstamp(updated)}",
                f"DTSTART;VALUE=DATE:{date_value}",
                f"SUMMARY:{_ics_escape(entry['title'])}",
                f"DESCRIPTION:{_ics_escape(description)}",
                f"URL:{_ics_escape(url)}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    return "\r\n".join(_ics_fold(line) for line in lines) + "\r\n"


def region_calendars(entries: list[dict], public: Path, updated: str) -> dict[str, str]:
    """Write one ICS calendar per region; return the region -> filename map."""
    region_entries: dict[str, list[dict]] = {}
    for e in entries:
        region_entries.setdefault(e["region"], []).append(e)

    calendar_map: dict[str, str] = {}
    for region, region_entries_list in sorted(region_entries.items()):
        filename = ics_region_filename(region)
        calendar_map[region] = filename
        with (public / filename).open("w", encoding="utf-8", newline="") as handle:
            handle.write(ics_calendar(region_entries_list, region, updated))
    return calendar_map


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
        # Atom <id> must be unique per entry; the official URL is not
        # unique (e.g. KFAS Applied/Policy/Young pairs share one page
        # URL across Kuwait and GCC records). Use the entry id, which
        # collect() already dedupes, namespaced under the site.
        ET.SubElement(node, f"{{{ATOM}}}id").text = SITE + "grants/" + entry["id"]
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

    # Per-region ICS deadline calendars plus the UI map. Dated entries only.
    calendar_map = region_calendars(entries, public, updated)
    with (public / "calendar-feeds.json").open("w", encoding="utf-8") as handle:
        json.dump(calendar_map, handle, ensure_ascii=False, separators=(",", ":"))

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
