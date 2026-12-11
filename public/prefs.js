// Remember the viewer's filter set between visits.
//
// These helpers are pure functions over a storage-like object (getItem /
// setItem / removeItem) so they can be tested without a DOM, and so a
// browser that throws on localStorage access degrades to "no memory"
// instead of breaking the page. The saved blob is validated on the way
// in: anything unexpected is ignored rather than applied to the controls.

export const PREFS_KEY = "grantscout.filters.v1";

const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

function asString(value) {
  return typeof value === "string" ? value : "";
}

function toSectors(value) {
  if (!Array.isArray(value)) return [];
  return value.filter((s) => typeof s === "string" && s.trim() !== "");
}

/**
 * Read the remembered filter set, or null when there is nothing usable.
 * `storage` may be null (no available storage).
 */
export function loadFilters(storage) {
  if (!storage) return null;
  let raw;
  try {
    raw = storage.getItem(PREFS_KEY);
  } catch {
    return null;
  }
  if (!raw) return null;
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return null;
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
  const out = {};
  const region = asString(parsed.region);
  if (region) out.region = region;
  const sectors = toSectors(parsed.sectors);
  if (sectors.length) out.sectors = sectors;
  const text = asString(parsed.text);
  if (text) out.text = text;
  const before = asString(parsed.before);
  if (before && DATE_RE.test(before)) out.before = before;
  const funder = asString(parsed.funder);
  if (funder) out.funder = funder;
  const source = asString(parsed.source);
  if (source) out.source = source;
  const sort = asString(parsed.sort);
  if (sort) out.sort = sort;
  if (parsed.hideClosed === true) out.hideClosed = true;
  if (parsed.closingSoon === true) out.closingSoon = true;
  if (parsed.closingSoon90 === true) out.closingSoon90 = true;
  if (parsed.watchedOnly === true) out.watchedOnly = true;
  return out;
}

/** Write the filter set. Never throws — memory is a bonus, not a requirement. */
export function saveFilters(storage, filters) {
  if (!storage || !filters) return;
  try {
    storage.setItem(PREFS_KEY, JSON.stringify(filters));
  } catch {
    // Storage full or blocked: keep rendering without saved filters.
  }
}

/** Forget the remembered set (the user asked for a clean slate). */
export function clearSavedFilters(storage) {
  if (!storage) return;
  try {
    storage.removeItem(PREFS_KEY);
  } catch {
    // Nothing to do: the value is already unreadable.
  }
}