"""No two Gulf entries in data/gulf may share the same official URL + title.

Regression guard for the duplicate programmes found in the 2026-12-09
sweep: same programme under two ids, e.g. SMEDA Fourth Financing
(sme.gov.om ID=3) twice, CODE Tech Founders (mcit.gov.sa/en/code) twice,
and Tamkeen Financing Support (tamkeen.bh tamweel-2) twice. The same
official CODE landing page also hosts other programmes (Nine66), so the
(url, title) pair is the duplicate key, not the URL alone.

2026-12-10: Dubai Future Accelerators twin (dfa vs
dubai-future-accelerators) had the same title + funder but different
URLs (programme overview vs its own How It Works subpage on the same
official path), so neither the (url, title) key nor a URL-only key
caught it. Added a (title, funder) guard alongside it.
"""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GULF = ROOT / "data" / "gulf"


def _dupes(pairs):
    counts = Counter(k for k, _ in pairs)
    return {key: names for key, names in
            ((k, [n for kk, n in pairs if kk == k]) for k in counts)
            if len(names) > 1}


def test_no_duplicate_gulf_programme_entries():
    pairs = []
    for path in sorted(GULF.glob("*.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        key = (entry.get("url", "").strip().lower(), entry.get("title", "").strip().lower())
        pairs.append((key, path.name))
    dupes = _dupes(pairs)
    assert not dupes, f"duplicate (url, title) pairs in data/gulf: {sorted(dupes.items())}"


def test_no_duplicate_title_funder_entries():
    pairs = []
    for path in sorted(GULF.glob("*.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        key = (entry.get("title", "").strip().lower(), entry.get("funder", "").strip().lower())
        pairs.append((key, path.name))
    dupes = _dupes(pairs)
    assert not dupes, f"duplicate (title, funder) pairs in data/gulf: {sorted(dupes.items())}"

