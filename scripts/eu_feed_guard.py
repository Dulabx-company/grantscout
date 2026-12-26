#!/usr/bin/env python3
"""EU feed staleness guard for the published grants.json (stdlib only).

Follow-up to the #225 closed-marker policy. Flags EU-region entries that:

  a) have a dated deadline in the past but no ``closed`` marker — a past
     dated call must be recorded, never presented as open, or
  b) come from the generated EU feed (``source: "eu-ft-api"``) when the
     feed data file ``data/eu/eu.json`` has not been updated for 30+ days.

Prints a short report to stdout and exits non-zero when any entry is
flagged, so it can run in CI. Feed age is the last git commit touching
the feed file (falls back to file mtime when git history is unavailable).

Usage:
    python scripts/eu_feed_guard.py [PATH] [--now YYYY-MM-DD] [--feed-age-days N]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GRANTS = ROOT / "public" / "grants.json"
FEED_REL = Path("data") / "eu" / "eu.json"
STALE_DAYS = 30
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def find_flags(entries: list[dict], today: date, feed_age_days: float) -> list[tuple[str, str, str]]:
    """Return (kind, entry_id, detail) flags for EU entries in a grants list.

    kind is "past-deadline-unclosed" (one per entry) or "stale-feed"
    (a single summary flag when the feed itself is 30+ days old).
    """
    flags: list[tuple[str, str, str]] = []
    api_count = 0
    for entry in entries:
        if entry.get("region") != "EU":
            continue
        deadline = entry.get("deadline")
        if (
            isinstance(deadline, str)
            and DATE_RE.match(deadline)
            and deadline < today.isoformat()
            and entry.get("closed") is not True
        ):
            flags.append(
                (
                    "past-deadline-unclosed",
                    entry.get("id", "?"),
                    f"deadline {deadline} is in the past (today {today.isoformat()}) with no closed marker",
                )
            )
        if entry.get("source") == "eu-ft-api":
            api_count += 1
    if api_count and feed_age_days > STALE_DAYS:
        flags.append(
            (
                "stale-feed",
                "?",
                f"{api_count} eu-ft-api entries; feed data {FEED_REL.as_posix()} last updated {feed_age_days:.0f} days ago (> {STALE_DAYS})",
            )
        )
    return flags


def feed_age_days(root: Path = ROOT, now: float | None = None) -> float:
    """Days since the last update of the EU feed data file.

    Prefers the last git commit touching the file (a CI checkout carries
    the history); falls back to the file mtime. Missing file: 0-day age
    cannot be claimed, so it reports a large value (treated as stale).
    """
    root = Path(root)
    now = time.time() if now is None else now
    feed = root / FEED_REL
    if not feed.exists():
        return 10 ** 6
    stamp: float | None = None
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "log", "-1", "--format=%ct", "--", FEED_REL.as_posix()],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if out.returncode == 0 and out.stdout.strip():
            stamp = float(out.stdout.strip())
    except (OSError, subprocess.SubprocessError, ValueError):
        stamp = None
    if stamp is None:
        stamp = feed.stat().st_mtime
    return max(0.0, (now - stamp) / 86400.0)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    grants_path = Path(DEFAULT_GRANTS)
    now = datetime.now(timezone.utc)
    today = now.date()
    feed_age = None
    while args:
        arg = args.pop(0)
        if arg == "--now":
            try:
                today = date.fromisoformat(args.pop(0))
            except (IndexError, ValueError):
                print("FAIL: --now needs a YYYY-MM-DD date", file=sys.stderr)
                return 2
        elif arg == "--feed-age-days":
            try:
                feed_age = float(args.pop(0))
            except (IndexError, ValueError):
                print("FAIL: --feed-age-days needs a number", file=sys.stderr)
                return 2
        else:
            grants_path = Path(arg)
    try:
        entries = json.loads(grants_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"FAIL: cannot load {grants_path}: {error}", file=sys.stderr)
        return 2
    if not isinstance(entries, list):
        print(f"FAIL: {grants_path} must be a JSON list of entries", file=sys.stderr)
        return 2
    if feed_age is None:
        feed_age = feed_age_days(now=now.timestamp())
    flags = find_flags(entries, today, feed_age)
    eu_count = sum(1 for entry in entries if entry.get("region") == "EU")
    print(f"EU feed guard: {eu_count} EU entries in {grants_path} (today {today.isoformat()} UTC, feed age {feed_age:.0f} days)")
    for kind, entry_id, detail in flags:
        print(f"FLAG {kind}: {entry_id} — {detail}")
    if flags:
        print(f"FAIL: {len(flags)} EU feed hygiene flag(s)")
        return 1
    print("OK: no unmarked past-deadline EU entries, feed within 30 days")
    return 0


if __name__ == "__main__":
    sys.exit(main())
