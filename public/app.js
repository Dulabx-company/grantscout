import { filterGrants, sortGrants, toCSV, buildQueryParams, countActiveFilters, countClosingSoon, countClosingSoon7, countClosingSoon90, resolveRegionParam, SORT_OPTIONS, createSectorIndex, rankSectorFeeds, rankRegionFeeds, thinRegions, debounce } from "./filter.js";
import { daysLeft } from "./daysleft.js";
import { openInNewTab, safeGrantUrl, grantShareQuery } from "./links.js";
import { loadFilters, saveFilters, clearSavedFilters } from "./prefs.js";
import { loadWatched, saveWatched } from "./watched.js";
import { watchBadge } from "./watchbadge.js";
import { shortlistMarkdown, MAX_SHORTLIST } from "./shortlist.js";
import { watchedIcs, watchedIcsCount } from "./watchedics.js";
import { pillPressed, toggleSector, pillFocusTarget } from "./sectorpill.js";
import { watchFocusTarget } from "./watchfocus.js";

const SECTORS = []; // populated from grants.json at runtime

const els = {
  region: document.querySelector("#region"),
  sector: document.querySelector("#sector"),
  sort: document.querySelector("#sort"),
  q: document.querySelector("#q"),
  before: document.querySelector("#before"),
  funder: document.querySelector("#funder"),
  source: document.querySelector("#source"),
  results: document.querySelector("#results"),
  empty: document.querySelector("#empty"),
  emptyClear: document.querySelector("#empty-clear"),
  count: document.querySelector("#count"),
  lastUpdated: document.querySelector("#last-updated"),
  export: document.querySelector("#export"),
  shortlist: document.querySelector("#shortlist"),
  watchIcs: document.querySelector("#watch-ics"),
  copyLink: document.querySelector("#copy-link"),
  clearFilters: document.querySelector("#clear-filters"),
  filterCount: document.querySelector("#filter-count"),
  hideClosed: document.querySelector("#hide-closed"),
  closingSoon: document.querySelector("#closing-soon"),
  closingSoonCount: document.querySelector("#closing-soon-count"),
  closingSoonCountSubscribe: document.querySelector("#closing-soon-count-subscribe"),
  closingSoon7: document.querySelector("#closing-soon-7"),
  closingSoon7Count: document.querySelector("#closing-soon-7-count"),
  closingSoon90: document.querySelector("#closing-soon-90"),
  closingSoon90Count: document.querySelector("#closing-soon-90-count"),
  watchedOnly: document.querySelector("#watched-only"),
  watchedCount: document.querySelector("#watched-count"),
};

// Populate the region <select>: All will be added after grants.json loads.
// (Regions are derived from the actual grant data, not hardcoded.)
// Populate the sort <select> from SORT_OPTIONS.
for (const o of SORT_OPTIONS) {
  const opt = document.createElement("option");
  opt.value = o.value;
  opt.textContent = o.label;
  els.sort.append(opt);
}

// Reflect the URL query string into the controls; a shared link always wins.
// With no query string, fall back to the filter set this browser remembered.
let savedFilters = {};
try {
  savedFilters = loadFilters(window.localStorage) || {};
} catch {
  savedFilters = {};
}

const params = new URLSearchParams(location.search);
// Region options only exist after grants.json loads (below), so setting
// els.region.value here would silently drop a shared ?region= link. Hold
// the wanted value and apply it once the options exist, like funder.
const wantedRegion = params.get("region") || savedFilters.region || "";
// A shared ?grant=<id> link: remembered once at load, applied after the
// initial render (see focusPermalink).
const wantedGrant = (params.get("grant") || "").trim();
els.sort.value = params.get("sort") || savedFilters.sort || "deadline-asc";
els.q.value = params.get("q") || savedFilters.text || "";
els.before.value = params.get("before") || savedFilters.before || "";
// The funder <select> fills from grants.json below; the wanted value is
// remembered here and applied once the options exist.
const wantedFunder = params.get("funder") || savedFilters.funder || "";
// The source <select> fills from grants.json below; the wanted value is
// remembered here and applied once the options exist.
const wantedSource = params.get("source") || savedFilters.source || "";
els.hideClosed.checked =
  params.get("hide-closed") === "1" || savedFilters.hideClosed === true;
els.closingSoon.checked =
  params.get("closing-30") === "1" || savedFilters.closingSoon === true;
els.closingSoon7.checked =
  params.get("closing-7") === "1" || savedFilters.closingSoon7 === true;
els.closingSoon90.checked =
  params.get("closing-90") === "1" || savedFilters.closingSoon90 === true;
// The "Watched only" toggle is remembered per browser but is deliberately
// not a URL param: the watchlist is device-local, so a shared link with it
// set would open on an empty list for everyone else.
els.watchedOnly.checked = savedFilters.watchedOnly === true;

function selectedSectors() {
  return [...els.sector.selectedOptions].map((o) => o.value).filter(Boolean);
}

function applySectors(list) {
  const valid = new Set([...els.sector.options].map((o) => o.value));
  const wanted = new Set((list || []).filter((s) => valid.has(s)));
  for (const o of els.sector.options) o.selected = wanted.has(o.value);
}

// A shared link wins; otherwise restore the sector picks this browser saved
// (the list is still empty here — the sector options arrive with grants.json).
const urlSectors = params.getAll("sector");
const stickySectors = urlSectors.length ? urlSectors : (savedFilters.sectors || []);

function currentFilters() {
  return {
    region: els.region.value,
    sectors: selectedSectors(),
    text: els.q.value,
    before: els.before.value,
    funder: els.funder.value,
    source: els.source.value,
    sort: els.sort.value,
    hideClosed: els.hideClosed.checked,
    closingSoon: els.closingSoon.checked,
    closingSoon7: els.closingSoon7.checked,
    closingSoon90: els.closingSoon90.checked,
    watchedOnly: els.watchedOnly.checked,
  };
}

function syncURL() {
  const qs = buildQueryParams(currentFilters());
  history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
}

let allGrants = [];
let sectorIndex = null;
// Set by a sector-pill click just before render(): where keyboard focus
// should go once the rebuilt list replaces the clicked button.
let pendingPillFocus = null;
// Same idea for the Watch toggle: a Watch click re-renders and destroys
// the clicked button, so record its grant and restore focus below.
let pendingWatchFocus = null;
// The watchlist lives on the viewer's device only (localStorage via
// watched.js): it is never sent to a server and never part of a shared
// link — only the viewer's own "Watched only" view.
let watched = loadWatched(window.localStorage);

function render() {
  const filters = currentFilters();
  const filterOpts = { ...filters, sectorIndex };
  // The watchlist filters only when the "Watched only" toggle is on; an
  // empty or absent Set never narrows the list.
  filterOpts.watched = filters.watchedOnly ? watched : null;
  const filtered = sortGrants(filterGrants(allGrants, filterOpts), filters.sort);
  els.count.textContent = `${filtered.length} grants`;
  els.results.textContent = "";
  els.empty.hidden = filtered.length > 0;

  for (const g of filtered) {
    const article = document.createElement("article");
    article.className = "grant";

    const a = document.createElement("a");
    a.href = safeGrantUrl(g.url);
    openInNewTab(a);
    a.textContent = g.title;

    const meta = document.createElement("p");
    meta.className = "meta";
    meta.textContent = `${g.funder} · ${g.region} · ${g.deadline}`;

    // Sector tags: each grant's sectors are rendered as clickable pills.
    // A <div> cannot live inside the <p class=meta>, so hold it aside and
    // append it to the article after meta below.
    let tagContainer = null;
    if (g.sectors && g.sectors.length) {
      tagContainer = document.createElement("div");
      tagContainer.className = "sector-tags";
      // Snapshot the selected sectors once per card so each pill's
      // aria-pressed mirrors the <select> state at render time.
      const selectedNow = selectedSectors();
      for (const s of g.sectors) {
        const tag = document.createElement("button");
        tag.type = "button";
        tag.className = "sector-tag";
        tag.textContent = s;
        tag.title = `Filter by ${s}`;
        // Announce toggle state like the Watch button: a pill is a filter
        // toggle, so aria-pressed mirrors whether its sector option is
        // currently selected. Recomputed on every render, so the pill on a
        // surviving card stays correct after the click re-render.
        tag.setAttribute("aria-pressed", String(pillPressed(selectedNow, s)));
        tag.dataset.grant = g.id;
        tag.dataset.sector = s;
        tag.addEventListener("click", () => {
          const opt = [...els.sector.options].find((o) => o.value === s);
          if (!opt) return;
          applySectors(toggleSector(selectedNow, s));
          // render() rebuilds the results list and destroys the clicked
          // button; remember it (and the grant) so focus can be restored
          // to the same pill, or to the sector <select> if the card was
          // filtered out by the toggle.
          pendingPillFocus = { grantId: g.id, sector: s };
          render();
        });
        tagContainer.appendChild(tag);
      }
    }

    const dl = daysLeft(g.deadline);
    if (dl) {
      const span = document.createElement("span");
      span.className = `days-left days-left-${dl.cls}`;
      span.textContent = dl.text;
      meta.append(" ", span);
    }

    if (g.urgency) {
      const badge = document.createElement("strong");
      badge.className = `urgency urgency-${g.urgency}`;
      badge.textContent = g.urgency;
      meta.append(" ", badge);
    }

    // Watched grants carry a compact "Closes in Nd" deadline badge so a
    // saved grant cannot quietly expire in the watchlist. Fail-closed:
    // rolling / missing / invalid deadlines render no badge at all.
    const isWatchedNow = watched.has(g.id);
    if (isWatchedNow) {
      const wb = watchBadge(g);
      if (wb) {
        const span = document.createElement("span");
        span.className = `watch-badge${wb.cls ? ` watch-badge-${wb.cls}` : ""}`;
        span.textContent = wb.text;
        meta.append(" ", span);
      }
    }

    const summary = document.createElement("p");
    summary.className = "summary";
    summary.textContent = g.summary;

    const watch = document.createElement("button");
    watch.type = "button";
    watch.className = "watch";
    watch.dataset.grant = g.id;
    watch.title = "Save to your watchlist (this device only)";
    const isWatched = watched.has(g.id);
    watch.setAttribute("aria-pressed", String(isWatched));
    watch.textContent = isWatched ? "Watching" : "Watch";
    watch.addEventListener("click", () => {
      if (watched.has(g.id)) watched.delete(g.id);
      else watched.add(g.id);
      saveWatched(window.localStorage, watched);
      // render() rebuilds the list and destroys this button; remember
      // the grant so focus returns to its Watch button (or the
      // Watched-only toggle if unwatching filtered the card out).
      pendingWatchFocus = g.id;
      render();
    });

    // "Share grant" copies a link to exactly this card (?grant=<id>). The
    // receiver lands on the grant visible: focusPermalink clears the filters
    // they had remembered if those would have hidden it.
    const share = document.createElement("button");
    share.type = "button";
    share.className = "share";
    share.title = "Copy a link to this grant";
    share.textContent = "Share grant";
    share.addEventListener("click", () => {
      copyGrantLink(share, `${location.origin}${location.pathname}${grantShareQuery(g.id)}`);
    });

    const actions = document.createElement("div");
    actions.className = "grant-actions";
    actions.append(watch, share);

    article.id = `grant-${g.id}`;
    article.append(a, meta);
    if (tagContainer) article.append(tagContainer);
    article.append(summary, actions);
    els.results.append(article);
  }
  syncURL();
  saveFilters(window.localStorage, filters);

  // Live count next to the "Watched only" toggle.
  if (els.watchedCount) {
    els.watchedCount.textContent = watched.size ? `(${watched.size})` : "";
  }

  // The shortlist button copies exactly what is saved on this device.
  // Disabled while nothing is watched, so the empty case is explained
  // in place instead of copying a header-only stub.
  if (els.shortlist) {
    const n = Math.min(watched.size, MAX_SHORTLIST);
    els.shortlist.disabled = watched.size === 0;
    els.shortlist.title = watched.size
      ? `Copy a shareable list of your ${n} watched grant${n === 1 ? "" : "s"} (markdown)`
      : "Watch a grant first, then copy your shortlist here";
  }

  // The calendar-file button exports only the dated deadlines of the
  // watchlist. Disabled when nothing is watched, or when every watched
  // grant is rolling/undated — a calendar event needs a real date and
  // dates are never invented.
  if (els.watchIcs) {
    const datedCount = watchedIcsCount(allGrants, watched);
    els.watchIcs.disabled = watched.size === 0 || datedCount === 0;
    els.watchIcs.title =
      datedCount > 0
        ? `Download your ${datedCount} watched grant deadline${datedCount === 1 ? "" : "s"} as a calendar file (.ics)`
        : watched.size === 0
          ? "Watch a grant first, then download its deadline as a calendar file"
          : "Your watched grants have no dated deadlines yet (rolling deadlines can't become calendar events)";
  }

  // Announce how many sectors are selected, live, so keyboard users
  // holding Cmd/Ctrl always know how much they have picked.
  const sc = document.getElementById("sector-count");
  if (sc) {
    const sel = selectedSectors().length;
    sc.textContent = sel ? `${sel} selected` : "";
  }

  // Announce how many filter criteria are active, live next to the
  // clear button, so a user who scrolled away still knows what is
  // narrowing the list. The text node "Clear filters" must survive, so
  // only the #filter-count span is rewritten.
  const fc = els.filterCount;
  if (fc) {
    const n = countActiveFilters(filters);
    fc.textContent = n ? `(${n})` : "";
  }

  const closingCount = countClosingSoon(allGrants);
  const closingLabel = closingCount ? `(${closingCount} closing soon)` : "";
  if (els.closingSoonCount) els.closingSoonCount.textContent = closingLabel;
  if (els.closingSoonCountSubscribe) {
    els.closingSoonCountSubscribe.textContent = closingCount
      ? `(${closingCount} closing within 30 days)`
      : "";
  }

  const closing7Count = countClosingSoon7(allGrants);
  const closing7Label = closing7Count ? `(${closing7Count} closing within 7 days)` : "";
  if (els.closingSoon7Count) els.closingSoon7Count.textContent = closing7Label;
  if (els.closingSoon7CountSubscribe) {
    els.closingSoon7CountSubscribe.textContent = closing7Count
      ? `(${closing7Count} closing within 7 days)`
      : "";
  }

  const closing90Count = countClosingSoon90(allGrants);
  const closing90Label = closing90Count ? `(${closing90Count} closing within 90 days)` : "";
  if (els.closingSoon90Count) els.closingSoon90Count.textContent = closing90Label;

  updateCalendarCounts();

  // Restore focus after a sector-pill toggle: render() destroyed the
  // clicked button, so without this keyboard focus falls back to <body>
  // and the user loses their place. Re-focus the same pill if its card
  // survived; if the toggle filtered the card out, land on the sector
  // <select>, which shows the new selection.
  if (pendingPillFocus) {
    const clicked = pendingPillFocus;
    pendingPillFocus = null;
    const pills = [...els.results.querySelectorAll(".sector-tag")].map((el) => ({
      grantId: el.dataset.grant,
      sector: el.dataset.sector,
    }));
    const target = pillFocusTarget(pills, clicked);
    if (target.kind === "pill") {
      const el = els.results.querySelector(
        `.sector-tag[data-grant="${CSS.escape(clicked.grantId)}"][data-sector="${CSS.escape(clicked.sector)}"]`,
      );
      if (el) el.focus();
    } else if (target.kind === "sector-select") {
      els.sector.focus();
    }
  }

  // Restore focus after a Watch toggle, same reason as the pills above:
  // render() destroyed the clicked Watch button. Put focus back on that
  // grant's Watch button if its card survived; in the Watched-only view
  // unwatching filters the card out, so land on the toggle that explains
  // why the list shrank.
  if (pendingWatchFocus) {
    const clickedId = pendingWatchFocus;
    pendingWatchFocus = null;
    const visibleIds = [...els.results.querySelectorAll(".watch")].map(
      (el) => el.dataset.grant,
    );
    const target = watchFocusTarget(visibleIds, clickedId);
    if (target.kind === "watch") {
      const el = els.results.querySelector(
        `.watch[data-grant="${CSS.escape(clickedId)}"]`,
      );
      if (el) el.focus();
    } else if (target.kind === "watched-toggle") {
      els.watchedOnly.focus();
    }
  }
}

// Fill in the dated-deadline count next to each calendar subscribe link.
// The links themselves are plain anchors in index.html, so they work even
// if this script fails; counts come from the already-loaded grants and
// mirror build.py's _ics_date rule (YYYY-MM-DD only, no rolling/undated).
function updateCalendarCounts() {
  const datedByRegion = new Map();
  for (const g of allGrants) {
    if (/^\d{4}-\d{2}-\d{2}$/.test(g.deadline || "")) {
      datedByRegion.set(g.region, (datedByRegion.get(g.region) || 0) + 1);
    }
  }
  for (const el of document.querySelectorAll("[data-calendar-count]")) {
    const region = el.dataset.calendarCount;
    const n = datedByRegion.get(region) || 0;
    el.textContent = n ? `(${n} dated deadlines)` : "(no dated deadlines yet — rolling only)";
  }
}

els.region.addEventListener("change", render);
els.sector.addEventListener("change", render);
els.q.addEventListener("input", debounce(render, 300));
els.before.addEventListener("change", render);
els.funder.addEventListener("change", render);
els.source.addEventListener("change", render);
els.sort.addEventListener("change", render);
els.hideClosed.addEventListener("change", render);
els.closingSoon.addEventListener("change", render);
els.closingSoon7.addEventListener("change", render);
els.closingSoon90.addEventListener("change", render);
els.watchedOnly.addEventListener("change", render);

els.export.addEventListener("click", () => {
  const filters = currentFilters();
  // Export exactly what the viewer sees: when "Watched only" is on, the
  // CSV is the watchlist view, not the full list.
  const filterOpts = { ...filters, sectorIndex, watched: filters.watchedOnly ? watched : null };
  const csv = toCSV(sortGrants(filterGrants(allGrants, filterOpts), filters.sort));
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "grantscout.csv";
  a.click();
  URL.revokeObjectURL(url);
});

// Copy a shareable Markdown shortlist of the watched grants: the
// watchlist itself stays on this device, but the viewer can paste the
// list (title, funder, deadline, official link) anywhere. Empty
// watchlist: the button is disabled in render(), and the handler
// re-checks so it can never copy a header-only stub.
els.shortlist?.addEventListener("click", async () => {
  const text = shortlistMarkdown(allGrants, watched);
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
    const original = els.shortlist.textContent;
    els.shortlist.textContent = "Copied!";
    setTimeout(() => { els.shortlist.textContent = original; }, 1500);
  } catch {
    // Clipboard API failed (e.g., not secure context); fallback to prompt
    prompt("Copy your shortlist:", text);
  }
});

// Download the watchlist's dated deadlines as an iCalendar file. The
// file is built client-side from grants.json (watchedics.js) and only
// contains real dates — rolling or undated watched grants are skipped,
// matching the prebuilt region calendars. The button is disabled in
// render() when there would be zero events.
els.watchIcs?.addEventListener("click", () => {
  const text = watchedIcs(allGrants, watched);
  const blob = new Blob([text], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "grantscout-watched-deadlines.ics";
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

// Same clipboard path as Copy link, but for the per-card "Share grant"
// button: write the ?grant=<id> deep link, flash "Copied!" on the button
// that asked, and fall back to prompt() where the Clipboard API is
// unavailable.
async function copyGrantLink(button, text) {
  try {
    await navigator.clipboard.writeText(text);
    const original = button.textContent;
    button.textContent = "Copied!";
    setTimeout(() => { button.textContent = original; }, 1500);
  } catch {
    prompt("Copy this grant link:", text);
  }
}

// ?grant=<id> deep link: after the initial render, scroll the receiver to
// that card and flash a highlight. The link wins over the filters the
// receiver's device had remembered — if they would hide the grant, clear
// them so the grant actually shows. Unknown ids (a grant that left the
// feed, a mistyped link) show a hint instead; never invent a grant.
function focusPermalink(id) {
  if (!id) return;
  const hint = document.getElementById("grant-hint");
  const card = () => els.results.querySelector(`#grant-${CSS.escape(id)}`);
  if (!allGrants.some((g) => g.id === id)) {
    if (hint) {
      hint.hidden = false;
      hint.textContent = "The grant in this link is not in the GrantScout feed.";
    }
    return;
  }
  if (!card()) clearAllFilters();
  const el = card();
  if (!el) return;
  el.scrollIntoView({ block: "center" });
  el.classList.add("grant-flash");
  setTimeout(() => el.classList.remove("grant-flash"), 2400);
}

function clearAllFilters() {
  els.region.value = "";
  for (const o of els.sector.options) o.selected = false;
  els.sort.value = "deadline-asc";
  els.q.value = "";
  els.before.value = "";
  els.funder.value = "";
  els.source.value = "";
  els.hideClosed.checked = false;
  els.closingSoon.checked = false;
  els.closingSoon7.checked = false;
  els.closingSoon90.checked = false;
  // "Clear" turns off the "Watched only" view but keeps the watchlist itself:
  // saved grants are the viewer's data, not part of the rejected filter set.
  els.watchedOnly.checked = false;
  // "Clear" means clear: drop the remembered set too, so a later visit
  // starts from the full list instead of the filters just rejected.
  clearSavedFilters(window.localStorage);
  render();
}

els.clearFilters.addEventListener("click", clearAllFilters);
els.emptyClear.addEventListener("click", clearAllFilters);

// Keyboard shortcuts for power users.
// Ignore when the user is typing in an input, textarea, or select.
function isTypingTarget(el) {
  return (
    el.tagName === "INPUT" ||
    el.tagName === "TEXTAREA" ||
    el.tagName === "SELECT" ||
    el.isContentEditable
  );
}

document.addEventListener("keydown", (e) => {
  if (isTypingTarget(e.target)) return;

  switch (e.key) {
    case "/": {
      e.preventDefault();
      els.q.focus();
      els.q.select();
      break;
    }
    case "Escape": {
      e.preventDefault();
      clearAllFilters();
      break;
    }
    case "e":
    case "E": {
      e.preventDefault();
      els.export.click();
      break;
    }
    case "c":
    case "C": {
      e.preventDefault();
      els.copyLink.click();
      break;
    }
    case "s":
    case "S": {
      e.preventDefault();
      if (!els.shortlist.disabled) els.shortlist.click();
      break;
    }
    case "i":
    case "I": {
      e.preventDefault();
      if (!els.watchIcs.disabled) els.watchIcs.click();
      break;
    }
    case "w":
    case "W": {
      e.preventDefault();
      els.watchedOnly.click();
      break;
    }
    case "r":
    case "R": {
      e.preventDefault();
      els.region.focus();
      break;
    }
  }
});

fetch("grants.json")
  .then((res) => {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  })
  .then((data) => {
    allGrants = data;
    // Built once: every render/export filter pass checks sector membership
    // against this index instead of scanning each grant's sectors array.
    sectorIndex = createSectorIndex(data);
    // Populate sector <select> from actual grant data, sorted alphabetically.
    const uniqueSectors = [...new Set(data.flatMap((g) => g.sectors || []))].sort();
    for (const s of uniqueSectors) {
      const opt = document.createElement("option");
      opt.value = s;
      opt.textContent = s;
      els.sector.append(opt);
    }
    // Sector options only exist now that grants.json has loaded, so the
    // Populate region <select> from actual grant data.
    const uniqueRegions = [...new Set(data.map((g) => g.region))].sort();
    const regionOptAll = document.createElement("option");
    regionOptAll.value = "";
    regionOptAll.textContent = "All";
    els.region.append(regionOptAll);
    for (const r of uniqueRegions) {
      const opt = document.createElement("option");
      opt.value = r;
      opt.textContent = r;
      els.region.append(opt);
    }
    // Apply the shared-link / remembered region now that the options exist;
    // an unknown ?region= falls back to all regions instead of an empty page.
    els.region.value = resolveRegionParam(wantedRegion, uniqueRegions);
    // Funder <select> from actual grant data, sorted, case-preserved.
    const uniqueFunders = [...new Set(data.map((g) => g.funder))].sort();
    for (const f of uniqueFunders) {
      const opt = document.createElement("option");
      opt.value = f;
      opt.textContent = f;
      els.funder.append(opt);
    }
    els.funder.value = uniqueFunders.includes(wantedFunder) ? wantedFunder : "";
    // Source <select> from actual grant data (eu-ft-api, curated, etc.)
    const uniqueSources = [...new Set(data.map((g) => g.source))].sort();
    for (const s of uniqueSources) {
      const opt = document.createElement("option");
      opt.value = s;
      opt.textContent = s;
      els.source.append(opt);
    }
    els.source.value = uniqueSources.includes(wantedSource) ? wantedSource : "";
    // Thin-region strip: the fewest-programme regions, labelled with
    // live counts, so they stay visible. Each links the home filter
    // (?region=) via the region <select> value.
    const thinEl = document.getElementById("thin-regions");
    if (thinEl) {
      const thin = thinRegions(data, 4);
      thinEl.textContent = "";
      thinEl.className = "thin-regions";
      if (thin.length) {
        thinEl.append(document.createTextNode("Thinnest regions: "));
        thin.forEach((t, i) => {
          if (i) thinEl.append(document.createTextNode(" · "));
          const a = document.createElement("a");
          a.href = `?region=${encodeURIComponent(t.region)}`;
          a.textContent = `${t.region} (${t.count})`;
          thinEl.append(a);
        });
      }
    }
    // shared-link / remembered sector picks can finally be applied.
    applySectors(stickySectors);
    render();
    // A ?grant=<id> deep link wins last, so the linked card is on screen.
    focusPermalink(wantedGrant);
  })
  .catch(() => {
    els.count.textContent = "";
    els.results.textContent = "Could not load grants.";
  });

// Fetch and display the last-updated timestamp.
fetch("last-updated.txt")
  .then((res) => {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.text();
  })
  .then((ts) => {
    const d = new Date(ts.trim());
    if (!isNaN(d.getTime())) {
      els.lastUpdated.textContent = `Last updated: ${d.toLocaleString(undefined, {
        dateStyle: "medium",
        timeStyle: "short",
      })} UTC`;
    }
  })
  .catch(() => {
    // Silently ignore if the file is missing or unparsable.
  });

// Fetch and display per-region Atom feed links.
// Links are ranked by how many grants live in each region
// (rankRegionFeeds), busiest first — same rule as the sector feeds.
// feeds.json may resolve before grants.json, in which case allGrants is
// still empty and the ranking falls back to alphabetical order.
fetch("feeds.json")
  .then((res) => {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  })
  .then((map) => {
    const container = document.getElementById("region-feeds");
    if (!container || Object.keys(map).length === 0) return;
    const ranked = rankRegionFeeds(map, allGrants);
    const span = document.createElement("span");
    span.className = "region-feeds";
    span.textContent = "Region feeds:";
    for (const [region, filename] of ranked) {
      const a = document.createElement("a");
      a.href = filename;
      a.title = `Atom feed for ${region} grants`;
      a.textContent = region;
      span.append(a);
    }
    container.append(span);
  })
  .catch(() => {
    // Silently ignore if feeds.json is missing.
  });

// Fetch and display per-sector Atom feed links.
// The <details> starts collapsed: 70+ links would bury the results on
// small screens. Links are ranked by how many grants carry the sector
// (rankSectorFeeds), busiest first; the summary gains a live count.
fetch("sector-feeds.json")
  .then((res) => {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  })
  .then((map) => {
    const container = document.getElementById("sector-feeds");
    if (!container || Object.keys(map).length === 0) return;
    const ranked = rankSectorFeeds(map, allGrants);
    const summary = document.getElementById("sector-feeds-summary");
    if (summary) summary.textContent = `Sector feeds (${ranked.length})`;
    const span = document.createElement("span");
    span.className = "sector-feeds";
    for (const [sector, filename] of ranked) {
      const a = document.createElement("a");
      a.href = filename;
      a.title = `Atom feed for ${sector} grants`;
      a.textContent = sector;
      span.append(a);
    }
    container.append(span);
  })
  .catch(() => {
    // Silently ignore if sector-feeds.json is missing.
  });
