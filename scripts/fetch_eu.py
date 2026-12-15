#!/usr/bin/env python3
"""Fetch and normalize EU Funding & Tenders search results (stdlib only)."""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import validate  # noqa: E402

API = "https://api.tech.ec.europa.eu/search-api/prod/rest/search"
BOUNDARY = "----GrantScoutBoundary"
QUERY = {
    "bool": {
        "must": [
            {"terms": {"type": ["1", "2", "8"]}},
            {"terms": {"status": ["31094501", "31094502"]}},
        ]
    }
}
NON_SLUG = re.compile(r"[^a-z0-9-]+")
# The API sometimes returns the legacy data endpoint
# (…/opportunities/data/topicDetails/<id>EN), which now returns HTTP 404
# (verified 2026-12-15 for 167264/170893/172802/173638/173682). The same
# topics resolve on the portal topic-details page, so rewrite them.
LEGACY_TOPIC_URL = re.compile(
    r"^https://ec\.europa\.eu/info/funding-tenders/opportunities/data/topicDetails/(\d+)EN$"
)
PORTAL_TOPIC_URL = (
    "https://ec.europa.eu/info/funding-tenders/opportunities/portal/"
    "screen/opportunities/topic-details/{n}EN"
)


def rewrite_url(url: str) -> str:
    match = LEGACY_TOPIC_URL.match(url)
    if match:
        return PORTAL_TOPIC_URL.format(n=match.group(1))
    return url


def _slug(identifier: str) -> str:
    return "eu-" + NON_SLUG.sub("-", identifier.lower()).strip("-")


def normalize(result: dict, today: date) -> dict | None:
    metadata = result.get("metadata") or {}
    identifiers = metadata.get("identifier") or []
    titles = metadata.get("title") or []
    identifier = identifiers[0].strip() if identifiers else ""
    title = titles[0].strip() if titles else ""
    if not identifier or not title:
        return None

    urls = metadata.get("url") or []
    url = rewrite_url(urls[0] if urls else result.get("url", ""))
    if not isinstance(url, str) or not url.startswith("https://"):
        return None

    deadlines = metadata.get("deadlineDate") or []
    if deadlines:
        deadline = deadlines[0].split("T", 1)[0]
        try:
            if date.fromisoformat(deadline) < today:
                return None
        except ValueError:
            return None
    else:
        deadline = "rolling"

    summary = (result.get("summary") or title)[:400]

    entry = {
        "id": _slug(identifier),
        "title": title,
        "funder": "European Commission",
        "region": "EU",
        "sectors": ["EU programme"],
        "deadline": deadline,
        "url": url,
        "summary": summary,
        "source": "eu-ft-api",
    }
    if validate.validate(entry):
        return None
    return entry


def parse(payload: dict, today: date) -> list[dict]:
    entries: list[dict] = []
    seen: set[str] = set()
    for result in payload.get("results", []):
        entry = normalize(result, today)
        if entry is None or entry["id"] in seen:
            continue
        seen.add(entry["id"])
        entries.append(entry)
    return entries


def _encode(payload: dict) -> bytes:
    body = b""
    for name in ("query", "languages", "sort"):
        body += f"--{BOUNDARY}\r\n".encode()
        body += (
            f'Content-Disposition: form-data; name="{name}"\r\n'
            "Content-Type: application/json\r\n\r\n"
        ).encode()
        body += json.dumps(payload[name]).encode() + b"\r\n"
    body += f"--{BOUNDARY}--\r\n".encode()
    return body


def fetch(pages: int = 15, timeout: int = 60) -> dict:
    results: list[dict] = []
    for page in range(1, pages + 1):
        url = f"{API}?apiKey=SEDIA&text=***&pageSize=100&pageNumber={page}"
        payload = {"query": QUERY, "languages": ["en"], "sort": {"field": "sortStatus", "order": "ASC"}}
        request = urllib.request.Request(
            url,
            data=_encode(payload),
            headers={"Content-Type": f"multipart/form-data; boundary={BOUNDARY}"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.load(response)
        batch = data.get("results", [])
        results.extend(batch)
        if len(batch) < 100:
            break
    return {"results": results}


def main() -> None:
    entries = parse(fetch(), date.today())
    entries.sort(key=lambda entry: (entry["deadline"] == "rolling", entry["deadline"]))
    out = Path(__file__).resolve().parent.parent / "data" / "eu" / "eu.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(entries, indent=1), encoding="utf-8")
    print(len(entries))


if __name__ == "__main__":
    main()