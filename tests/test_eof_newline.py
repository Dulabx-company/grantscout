"""Every published data file must end with a trailing newline.

A missing final newline breaks POSIX-line tooling (grep, wc, diff --stat) and
made the raw files on the origin look unparsed. This guards all data dirs,
not just the ones that regressed.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA_DIRS = [ROOT / "data" / "gulf", ROOT / "data" / "eu"]


def all_data_files():
    files = []
    for directory in DATA_DIRS:
        files.extend(sorted(directory.glob("*.json")))
    return files


def test_data_files_end_with_newline():
    offenders = []
    for path in all_data_files():
        if not path.read_bytes().endswith(b"\n"):
            offenders.append(path.name)
    assert not offenders, f"missing trailing newline: {', '.join(offenders)}"


def test_data_files_are_json_parseable():
    import json

    for path in all_data_files():
        json.loads(path.read_text(encoding="utf-8"))