"""No two EU entries may share the same official URL and dated deadline.

Regression guard for the Vinnova duplicates found 2026-12-10: the
Sweden batch (se-vinnova-*) and an earlier sv-vinnova-* crawl both
filed the same calls, e.g. Innovative Startups 2026 and FutureFoodS
call 3 twice under two ids with identical URLs and deadlines. The
published calendars are rebuilt from these files on every build, so
one (url, deadline) pair must yield exactly one entry.

The URL is normalised (trailing slash dropped) so twins that differ
only by a trailing slash are still caught. Rolling entries are
excluded: distinct programmes legitimately share one landing page
with no deadline to distinguish them, and the (url, title) guard
already covers genuine rolling twins.
"""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EU = ROOT / "data" / "eu"


def _entries():
    for path in sorted(EU.glob("*.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(entry, list):
            for item in entry:
                yield item, path.name
        else:
            yield entry, path.name


def test_no_duplicate_eu_url_dated_deadline_pairs():
    pairs = []
    for entry, name in _entries():
        deadline = entry.get("deadline", "").strip().lower()
        if deadline == "rolling":
            continue
        key = (entry.get("url", "").strip().rstrip("/").lower(), deadline)
        pairs.append((key, name))
    dupes = {key: names for key, names in
             ((k, [n for kk, n in pairs if kk == k]) for k in Counter(k for k, _ in pairs))
             if len(names) > 1}
    assert not dupes, f"duplicate (url, deadline) pairs in data/eu: {sorted(dupes.items())}"


def test_no_duplicate_eu_url_pairs_files():
    """File-level twin check: no two data/eu files may hold entries
    sharing a normalised official URL and a dated deadline."""
    by_key = {}
    for entry, name in _entries():
        deadline = entry.get("deadline", "").strip().lower()
        if deadline == "rolling":
            continue
        key = (entry.get("url", "").strip().rstrip("/").lower(), deadline)
        by_key.setdefault(key, set()).add(name)
    dupes = {k: sorted(v) for k, v in by_key.items() if len(v) > 1}
    assert not dupes, f"duplicate (url, deadline) across files in data/eu: {dupes}"
