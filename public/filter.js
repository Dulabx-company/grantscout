// Pure filter/sort/export helpers. No DOM.

export function isClosed(grant) {
  return grant.deadline !== "rolling" && deadlineMs(grant.deadline) < startOfToday();
}

// "Today" is the UTC calendar day — same midnight as daysleft.js, so the
// closed filter and the days-left badge always agree, whatever the viewer's
// local timezone is.
function startOfToday() {
  const now = new Date();
  return Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
}

function deadlineMs(deadline) {
  return new Date(`${deadline}T00:00:00Z`).getTime();
}

export function daysLeftMs(deadline) {
  return Math.ceil((deadlineMs(deadline) - startOfToday()) / 86400000);
}

export const CLOSING_SOON_DAYS = 30;
export const CLOSING_SOON_90_DAYS = 90;

export function isClosingSoon(grant, days = CLOSING_SOON_DAYS) {
  if (!grant || grant.deadline === "rolling") return false;
  const d = daysLeftMs(grant.deadline);
  return Number.isFinite(d) && d >= 0 && d <= days;
}

export function isClosingSoon90(grant) {
  return isClosingSoon(grant, CLOSING_SOON_90_DAYS);
}

export function countClosingSoon(grants, withinDays = CLOSING_SOON_DAYS) {
  return grants.filter((g) => isClosingSoon(g, withinDays)).length;
}

export function countClosingSoon90(grants) {
  return grants.filter((g) => isClosingSoon90(g)).length;
}

// The "Closing soon" view: only dated deadlines in the next 90 days
// (today inclusive, UTC), soonest first. Rolling entries never appear:
// they have no date to invent one from. An optional region narrows the
// view to that region (e.g. EU, UAE, Saudi Arabia as in grants.json).
export function filterClosingSoon90(grants, { region = "" } = {}) {
  return sortGrants(
    grants.filter((g) => isClosingSoon90(g) && (!region || g.region === region)),
    "deadline-asc",
  );
}

// Resolve a ?region= value from a shared link against the regions that
// actually exist in grants.json. Unknown or empty values fall back to ""
// (all regions) so a stale/shortlist link never yields an empty page.
export function resolveRegionParam(requested, availableRegions) {
  if (!requested) return "";
  return Array.isArray(availableRegions) && availableRegions.includes(requested)
    ? requested
    : "";
}

export function filterGrants(grants, { region = "", text = "", before = "", sector = "", sectors = [], hideClosed = false, closingSoon = false, closingSoon90 = false, funder = "", source = "", sectorIndex = null, watched = null } = {}) {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  const want = sectors.length ? sectors : sector ? [sector] : [];
  // With a pre-built sector index the sector test is a Set lookup instead
  // of scanning every grant's sectors array on each pass.
  const sectorIds = sectorIndex && want.length ? filterBySectorIndex(sectorIndex, want) : null;
  return grants.filter((g) => {
    // The watchlist is a per-device Set of ids: only pass it to show the
    // viewer's saved grants; null means "no watchlist filter".
    if (watched && !watched.has(g.id)) return false;
    if (region && g.region !== region) return false;
    if (sectorIds ? !sectorIds.has(g.id) : want.length && !want.some((s) => (g.sectors || []).includes(s))) return false;
    if (funder && g.funder.toLowerCase() !== funder.trim().toLowerCase()) return false;
    if (source && g.source !== source) return false;
    if (words.length) {
      // Region joins the haystack so a keyword like "oman" or "uae" also
      // matches grants whose title/summary/funder/sectors never spell the
      // region name out.
      const hay = [g.title, g.summary, g.funder, g.region, ...(g.sectors || [])]
        .join(" ")
        .toLowerCase();
      if (!words.every((w) => hay.includes(w))) return false;
    }
    if (before && g.deadline !== "rolling" && g.deadline > before) return false;
    if (closingSoon && !isClosingSoon(g)) return false;
    if (closingSoon90 && !isClosingSoon90(g)) return false;
    if (hideClosed && isClosed(g)) return false;
    return true;
  });
}

export const SORT_OPTIONS = [
  { value: "deadline-asc", label: "Soonest deadline first" },
  { value: "deadline-desc", label: "Latest deadline first" },
  { value: "funder", label: "Funder (A–Z)" },
  { value: "title", label: "Title (A–Z)" },
  { value: "region", label: "Region then deadline" },
];

export function sortGrants(grants, sort = "deadline-asc") {
  return [...grants].sort((a, b) => {
    switch (sort) {
      case "deadline-desc": {
        const ar = a.deadline === "rolling";
        const br = b.deadline === "rolling";
        if (ar && br) return a.title.localeCompare(b.title);
        if (ar) return -1;
        if (br) return 1;
        if (a.deadline !== b.deadline) return a.deadline > b.deadline ? -1 : 1;
        return a.title.localeCompare(b.title);
      }
      case "funder":
        return a.funder.localeCompare(b.funder) || a.title.localeCompare(b.title);
      case "title":
        return a.title.localeCompare(b.title);
      case "region": {
            const r = a.region.localeCompare(b.region);
            if (r !== 0) return r;
            const ar = a.deadline === "rolling";
            const br = b.deadline === "rolling";
            if (ar && br) return a.title.localeCompare(b.title);
            if (ar) return 1;
            if (br) return -1;
            if (a.deadline !== b.deadline) return a.deadline < b.deadline ? -1 : 1;
            return a.title.localeCompare(b.title);
          }
      case "deadline-asc":
      default: {
        const ar = a.deadline === "rolling";
        const br = b.deadline === "rolling";
        if (ar && br) return a.title.localeCompare(b.title);
        if (ar) return 1;
        if (br) return -1;
        if (a.deadline !== b.deadline) return a.deadline < b.deadline ? -1 : 1;
        return a.title.localeCompare(b.title);
      }
    }
  });
}

export function toCSV(grants) {
  const cell = (v) => `"${String(v).replace(/"/g, '""')}"`;
  const rows = [["title", "funder", "region", "sectors", "deadline", "url"].map(cell).join(",")];
  for (const g of grants) {
    const sectors = Array.isArray(g.sectors) ? g.sectors.join("; ") : "";
    rows.push([g.title, g.funder, g.region, sectors, g.deadline, g.url].map(cell).join(","));
  }
  return rows.join("\r\n");
}

/**
 * Build the shared-view query string from a filter object (same shape as
 * filterGrants). Empty values are omitted; sort only appears when it is not
 * the default "deadline-asc". Returns "" when nothing is set.
 */
export function buildQueryParams(filters = {}) {
  const p = new URLSearchParams();
  // watchedOnly is deliberately left out of shared links: the watchlist
  // lives on the viewer's device only, so a recipient's "watched" set is
  // not this one.
  const { region = "", sectors = [], text = "", before = "", sort = "", hideClosed = false, closingSoon = false, closingSoon90 = false, funder = "", source = "" } = filters;
  if (region) p.set("region", region);
  for (const s of sectors) p.append("sector", s);
  if (text) p.set("q", text);
  if (before) p.set("before", before);
  if (sort && sort !== "deadline-asc") p.set("sort", sort);
  if (hideClosed) p.set("hide-closed", "1");
  if (closingSoon) p.set("closing-30", "1");
  if (closingSoon90) p.set("closing-90", "1");
  if (funder) p.set("funder", funder);
  if (source) p.set("source", source);
  return p.toString();
}

/**
 * Build a sector-to-grant-ids index for fast sector filtering.
 * Returns Map<sector, Set<grantId>>.
 */
export function createSectorIndex(grants) {
  const index = new Map();
  for (const g of grants) {
    for (const s of g.sectors || []) {
      if (!index.has(s)) index.set(s, new Set());
      index.get(s).add(g.id);
    }
  }
  return index;
}

/**
 * Fast sector filter using a pre-built sector index.
 * Returns grant IDs that match any of the wanted sectors.
 */
export function filterBySectorIndex(index, wantedSectors) {
  const matched = new Set();
  for (const s of wantedSectors) {
    const ids = index.get(s);
    if (ids) for (const id of ids) matched.add(id);
  }
  return matched;
}

/**
 * Count how many filter criteria are currently active.
 * Considers non-empty region, non-empty sectors array, non-empty search text,
 * non-empty deadline before filter, hideClosed toggle, closingSoon toggle,
 * funder, and source.
 */
export function countActiveFilters(filters = {}) {
  const { region = "", sectors = [], text = "", before = "", hideClosed = false, closingSoon = false, closingSoon90 = false, funder = "", source = "", watchedOnly = false } = filters;
  let count = 0;
  if (region) count++;
  if (Array.isArray(sectors) && sectors.length > 0) count++;
  if (text && text.trim()) count++;
  if (before) count++;
  if (hideClosed) count++;
  if (closingSoon) count++;
  if (closingSoon90) count++;
  if (funder) count++;
  if (watchedOnly) count++;
  if (source) count++;
  return count;
}

/**
 * Rank the [sector, filename] pairs from sector-feeds.json by how many
 * grants currently carry each sector: most grants first, ties A–Z,
 * sectors with zero grants last. Every feed stays reachable — only the
 * order changes, so the busiest sectors are one glance away.
 */
export function rankSectorFeeds(sectorFeeds = {}, grants = []) {
  const counts = new Map();
  for (const g of grants) {
    for (const s of g.sectors || []) counts.set(s, (counts.get(s) || 0) + 1);
  }
  return Object.entries(sectorFeeds).sort((a, b) => {
    const ca = counts.get(a[0]) || 0;
    const cb = counts.get(b[0]) || 0;
    if (ca !== cb) return cb - ca;
    return a[0].localeCompare(b[0]);
  });
}

/**
 * Rank the [region, filename] pairs from feeds.json by how many grants
 * currently live in each region: most grants first, ties A–Z. Every
 * feed stays reachable — only the order changes, so the busiest regions
 * (EU, Saudi Arabia, UAE, …) lead the toolbar instead of the alphabet.
 * Mirrors rankSectorFeeds, which counts grants per sector.
 */
export function rankRegionFeeds(regionFeeds = {}, grants = []) {
  const counts = new Map();
  for (const g of grants) {
    counts.set(g.region, (counts.get(g.region) || 0) + 1);
  }
  return Object.entries(regionFeeds).sort((a, b) => {
    const ca = counts.get(a[0]) || 0;
    const cb = counts.get(b[0]) || 0;
    if (ca !== cb) return cb - ca;
    return a[0].localeCompare(b[0]);
  });
}

export function debounce(fn, wait) {
  let timeout;
  return function (...args) {
    clearTimeout(timeout);
    timeout = setTimeout(() => fn(...args), wait);
  };
}

// The thinnest regions in the live dataset, smallest count first (ties
// A-Z). Feeds the home-page count strip so regions with the fewest
// programmes stay visible instead of sinking below busier ones.
export function thinRegions(grants = [], limit = 4) {
  if (!Array.isArray(grants)) return [];
  const counts = new Map();
  for (const g of grants) {
    if (!g || !g.region) continue;
    counts.set(g.region, (counts.get(g.region) || 0) + 1);
  }
  return [...counts.entries()]
    .sort((a, b) => a[1] - b[1] || a[0].localeCompare(b[0]))
    .slice(0, Math.max(0, limit))
    .map(([region, count]) => ({ region, count }));
}

