# VLAIO 403 re-check — 2026-12-16

Re-check of the two vlaio.be official funder links flagged on PR209
(Yuji, curl HEAD returned HTTP 403 "bot wall").

## What was checked

| URL | curl from this node (browser UA, redirects followed) | Normal-profile fetch |
| --- | --- | --- |
| `https://www.vlaio.be/nl/nieuws/europese-steun-voor-investeringen-cyberveiligheid` | `HTTP/2 403`, Akamai block page (2,866 bytes) | HTTP 200 — "Europese steun voor investeringen in cyberveiligheid \| VLAIO", published 2 December 2026, call open to 29 January 2027, 50% up to EUR 30,000 EUR |
| `https://www.vlaio.be/nl/nieuws/nieuwe-oproep-ramp-indienen-pre-proposals-tot-22-september-2026` | `HTTP/2 403`, Akamai block page (2,866 bytes) | HTTP 200 — "Nieuwe oproep RAMP, indienen pre-proposals tot 22 september 2026 \| VLAIO", published 2 July 2026, full-proposal deadline 15 February 2027 |

Control check: unrelated vlaio.be pages (`/nl/subsidies-financiering/cybersecurity-verbetertrajecten`,
`/nl/subsidies-financiering/onderzoeksproject`, `/nl/subsidies-financiering/ontwikkelingsproject`)
also return `HTTP/2 403` Akamai from this datacenter IP, while returning live
content through a normal-profile fetch. The wall is on the client IP/profile,
not on these two URLs.

## Verdict

Both pages are live and reachable for a human reader. No URL change, no
scheme downgrade. The curated summaries match the live pages (SECURE 50% /
EUR 30,000 / 29 Jan 2027; RAMP full proposals 15 Feb 2027).

Grant links in the app open through `openInNewTab` (`public/links.js`), which
pairs `target="_blank"` with `rel="noopener"` — guarded by `tests/test_links.py`.

Recorded here and pinned by `tests/test_vlaio_403_recheck.py` so the links are
not "fixed" away on the strength of a datacenter-IP 403 alone.
