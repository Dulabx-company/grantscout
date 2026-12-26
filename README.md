# GrantScout

A grant radar for teams in the Gulf and Europe, built by Dulabx.

- **Data:** open calls from the EU Funding & Tenders public search API, plus curated Gulf programmes in `data/gulf/`, each with an official source link.
- **Build:** Python standard library only. `scripts/build.py` validates every entry against `schema/grant.schema.json` and writes `public/grants.json` and `public/feed.xml`.
- **App:** a static page (`public/index.html`) to filter by region, sector and deadline and export a CSV.
- **Refresh:** a nightly GitHub Actions job rebuilds the data.
- **EU feed hygiene:** `python scripts/eu_feed_guard.py` flags EU entries in `public/grants.json` with a past dated deadline but no `closed` marker (#225 policy), and eu-ft-api entries when `data/eu/eu.json` is 30+ days stale; exits non-zero on flags. Runs in CI (agent-merge and deploy). Refresh a stale feed by re-running `python scripts/fetch_eu.py` and committing `data/eu/eu.json`.

Always confirm details with the issuing organisation before you apply.
