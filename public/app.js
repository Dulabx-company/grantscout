import { filterGrants, sortGrants, toCSV } from "./filter.js";

const REGIONS = ["EU", "UAE", "Qatar", "Saudi Arabia", "GCC"];
const SECTORS = []; // populated from grants.json at runtime

const els = {
  region: document.querySelector("#region"),
  sector: document.querySelector("#sector"),
  q: document.querySelector("#q"),
  before: document.querySelector("#before"),
  results: document.querySelector("#results"),
  count: document.querySelector("#count"),
  export: document.querySelector("#export"),
  copyLink: document.querySelector("#copy-link"),
  clearFilters: document.querySelector("#clear-filters"),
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

function selectedSectors() {
  return [...els.sector.selectedOptions].map((o) => o.value).filter(Boolean);
}

function applySectors(list) {
  const valid = new Set([...els.sector.options].map((o) => o.value));
  const wanted = new Set((list || []).filter((s) => valid.has(s)));
  for (const o of els.sector.options) o.selected = wanted.has(o.value);
}

applySectors(params.getAll("sector"));

function currentFilters() {
  return {
    region: els.region.value,
    sectors: selectedSectors(),
    text: els.q.value,
    before: els.before.value,
  };
}

function syncURL() {
  const p = new URLSearchParams();
  const { region, sectors, text, before } = currentFilters();
  if (region) p.set("region", region);
  for (const s of sectors) p.append("sector", s);
  if (text) p.set("q", text);
  if (before) p.set("before", before);
  const qs = p.toString();
  history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
}

let allGrants = [];

function render() {
  const filtered = sortGrants(filterGrants(allGrants, currentFilters()));
  els.count.textContent = `${filtered.length} grants`;
  els.results.textContent = "";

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
    const sectors = g.sectors && g.sectors.length ? `${g.sectors.join(" · ")} · ` : "";
    meta.textContent = `${sectors}${g.funder} · ${g.region} · ${g.deadline}`;

    if (g.urgency) {
      const badge = document.createElement("strong");
      badge.className = `urgency urgency-${g.urgency}`;
      badge.textContent = g.urgency;
      meta.append(" ", badge);
    }

    const summary = document.createElement("p");
    summary.className = "summary";
    summary.textContent = g.summary;

    article.append(a, meta, summary);
    els.results.append(article);
  }
  syncURL();
}

els.region.addEventListener("change", render);
els.sector.addEventListener("change", render);
els.q.addEventListener("input", render);
els.before.addEventListener("change", render);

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

els.copyLink.addEventListener("click", async () => {
  const url = location.href;
  try {
    await navigator.clipboard.writeText(url);
    const original = els.copyLink.textContent;
    els.copyLink.textContent = "Copied!";
    setTimeout(() => { els.copyLink.textContent = original; }, 1500);
  } catch {
    // Clipboard API failed (e.g., not secure context); fallback to prompt
    prompt("Copy this link:", url);
  }
});

function clearAllFilters() {
  els.region.value = "";
  for (const o of els.sector.options) o.selected = false;
  els.q.value = "";
  els.before.value = "";
  render();
}

els.clearFilters.addEventListener("click", clearAllFilters);

fetch("grants.json")
  .then((res) => {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  })
  .then((data) => {
    allGrants = data;
    // Populate sector <select> from actual grant data, sorted alphabetically.
    const uniqueSectors = [...new Set(data.flatMap((g) => g.sectors || []))].sort();
    for (const s of uniqueSectors) {
      const opt = document.createElement("option");
      opt.value = s;
      opt.textContent = s;
      els.sector.append(opt);
    }
    render();
  })
  .catch(() => {
    els.count.textContent = "";
    els.results.textContent = "Could not load grants.";
  });