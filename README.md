# GrantScout

A grant radar for teams in the Gulf and Europe, built by Dulabx.

- **Data:** open calls from the EU Funding & Tenders public search API, plus curated Gulf programmes in `data/gulf/`, each with an official source link.
- **Build:** Python standard library only. `scripts/build.py` validates every entry against `schema/grant.schema.json` and writes `public/grants.json` and `public/feed.xml`.
- **App:** a static page (`public/index.html`) to filter by region, sector and deadline and export a CSV.
- **Refresh:** a nightly GitHub Actions job rebuilds the data.

Always confirm details with the issuing organisation before you apply.
