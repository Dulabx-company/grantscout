"""Oman SME Authority funder label must be a single canonical label.

All Oman SME Authority (Riyada, sme.gov.om) programme files in
data/gulf must use exactly one funder string so the funder filter
groups them together. Regression guard for the fragmented
(SMEDA) / (SME) / (SMEDA) / Tax Authority variants.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GULF = ROOT / "data" / "gulf"

CANONICAL = "Small and Medium Enterprises Development Authority (Riyada)"


def oman_authority_files():
    """Files whose funder is the Oman SME authority or that link sme.gov.om."""
    files = []
    for path in sorted(GULF.glob("*.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        funder = entry.get("funder", "")
        url = entry.get("url", "")
        if "Small and Medium Enterprises Development Authority" in funder and (
            "sme.gov.om" in url or "Riyada" in funder
        ):
            files.append((path, entry))
    return files


def test_oman_sme_authority_uses_one_canonical_funder_label():
    files = oman_authority_files()
    assert files, "no Oman SME Authority programme files found"
    labels = {entry["funder"] for _, entry in files}
    assert labels == {CANONICAL}, (
        f"Oman SME Authority funder labels fragmented: {sorted(labels)} "
        f"(expected only {CANONICAL!r})"
    )
