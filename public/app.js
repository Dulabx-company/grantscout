import { filterGrants, sortGrants, toCSV } from "./filter.js";

const REGIONS = ["EU", "UAE", "Qatar", "Saudi Arabia", "GCC"];

const els = {
  region: document.querySelector("#region"),
  q: document.querySelector("#q"),
  before: document.querySelector("#before"),
  sector: document.querySelector("#sector"),
  results: document.querySelector("#results"),
  count: document.querySelector("#count"),
  export: document.querySelector("#export"),
};

// Populate the region <select>: All + the 5 regions.
for (const r of REGIONS) {
  const opt = document.createElement("option");
  opt.value = r;
  opt.textContent = r;
  els.region.append(opt);
}

// Reflect the URL query string into the controls.
const params = new URLSearchParams(location.search);
els.region.value = params.get("region") || "";
els.q.value = params.get("q") || "";
els.before.value = params.get("before") || "";
els.sector.value = params.get("sector") || "";

function currentFilters() {
  return {
    region: els.region.value,
    text: els.q.value,
    before: els.before.value,
    sector: els.sector.value,
  };
}

function syncURL() {
  const p = new URLSearchParams();
  const { region, text, before, sector } = currentFilters();
  if (region) p.set("region", region);
  if (text) p.set("q", text);
  if (before) p.set("before", before);
  if (sector) p.set("sector", sector);
  const qs = p.toString();
  history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
}

let allGrants = [];

function render() {
  const filtered = sortGrants(filterGrants(allGrants, currentFilters()));
  els.count.textContent = `${filtered.length} grants`;
  els.results.textContent = "";

  // Populate sector dropdown with unique sectors from all grants
  const uniqueSectors = [...new Set(
    (allGrants || []).map(g => g.sectors || [])
  )].sort();
  els.sector.innerHTML = '<option value="">All</option>' + uniqueSectors.map(s => `<option value="${s}">${s}</option>`).join('');
  els.sector.value = params.get("sector") || "";

  for (const g of filtered) {
    const article = document.createElement("article");
    article.className = "grant";

    const a = document.createElement("a");
    a.href = g.url;
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = g.title;

    const meta = document.createElement("p");
    meta.className = "meta";
    meta.textContent = `${g.funder} · ${g.region} · ${g.deadline}`;

    const summary = document.createElement("p");
    summary.className = "summary";
    summary.textContent = g.summary;

    article.append(a, meta, summary);
    els.results.append(article);
  }
  syncURL();
}

els.region.addEventListener("change", render);
els.q.addEventListener("input", render);
els.before.addEventListener("change", render);
els.sector.addEventListener("change", render);

els.export.addEventListener("click", () => {
  const csv = toCSV(sortGrants(filterGrants(allGrants, currentFilters())));
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "grantscout.csv";
  a.click();
  URL.revokeObjectURL(url);
});

fetch("grants.json")
  .then((res) => {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  })
  .then((data) => {
    allGrants = data;
    render();
  })
  .catch(() => {
    els.count.textContent = "";
    els.results.textContent = "Could not load grants.";
  });