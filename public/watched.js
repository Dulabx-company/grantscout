// Per-device grant watchlist.
//
// The watchlist lives entirely in the viewer's browser: grant ids are kept
// in localStorage and are never sent anywhere (same rule as the filter
// memory in prefs.js). The helpers are pure functions over a storage-like
// object (getItem/setItem) so they can be tested without a DOM, and a
// browser that blocks storage degrades to "no watchlist" instead of
// breaking the page.

export const WATCHED_KEY = "grantscout.watched.v1";

function toIdSet(value) {
  let items;
  if (value instanceof Set) items = [...value];
  else if (Array.isArray(value)) items = value;
  else return new Set();
  return new Set(items.filter((id) => typeof id === "string" && id !== ""));
}

/**
 * Read the set of grant ids the viewer has saved, or an empty set when
 * there is nothing usable. `storage` may be null (no available storage).
 */
export function loadWatched(storage) {
  if (!storage) return new Set();
  let raw;
  try {
    raw = storage.getItem(WATCHED_KEY);
  } catch {
    return new Set();
  }
  if (!raw) return new Set();
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return new Set();
  }
  return toIdSet(parsed);
}

/** Write the saved ids (a Set or array). Never throws. */
export function saveWatched(storage, watched) {
  if (!storage) return;
  const ids = [...toIdSet(watched)];
  try {
    storage.setItem(WATCHED_KEY, JSON.stringify(ids));
  } catch {
    // Storage full or blocked: keep the watchlist in memory for the session.
  }
}
