"""No two Gulf entries may share the same official URL and dated deadline.

That includes the same programme filed once for its country and once
for the wider GCC, and plural/singular title twins (for example the
KFAS Applied Research Grant, kfas.org.kw/research/grants/
Applied-Research-Grants, deadline 2026-12-15, which existed both as
kfas-applied-research-grant with region Kuwait and as
kuwait-kfas-applied-research-grants with region GCC; the same twin
pair existed for Fundamental, Policy and Young Researcher). Those
twins were merged in 2026-12; this guard keeps them merged. The
published deadline calendars are rebuilt from these files on every
build, so one (url, deadline) pair now yields exactly one event.

Rolling entries are excluded: different programmes legitimately
share one landing page (for example the Saudi CODE page and the
Qatar Development Bank situation-room page) with no deadline to
distinguish them, and the (url, title) guard already covers genuine
rolling twins.
"""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GULF = ROOT / "data" / "gulf"


def test_no_duplicate_gulf_url_dated_deadline_pairs():
    pairs = []
    for path in sorted(GULF.glob("*.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        deadline = entry.get("deadline", "").strip().lower()
        if deadline == "rolling":
            continue
        key = (entry.get("url", "").strip().lower(), deadline)
        pairs.append((key, path.name))
    dupes = {key: names for key, names in
             ((k, [n for kk, n in pairs if kk == k]) for k in Counter(k for k, _ in pairs))
             if len(names) > 1}
    assert not dupes, f"duplicate (url, deadline) pairs in data/gulf: {sorted(dupes.items())}"
