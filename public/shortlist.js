// Shareable shortlist of the viewer's watched grants.
//
// The watchlist itself never leaves the device (watched.js: localStorage,
// never part of a shared link). This module turns that device-local set
// into a short, copyable Markdown list the viewer can paste into a message,
// email or document — every entry carries the official funder link from
// grants.json, so a recipient lands on the primary source, not a mirror.
//
// Pure functions only (no DOM, no storage), in the same shape as
// watched.js/filter.js: the app passes in the grants it has loaded and the
// watched id Set, and gets back plain text. An empty or invalid watchlist
// yields an empty string so the caller can say "nothing watched yet"
// instead of copying a header-only stub. The list is capped
// (MAX_SHORTLIST) so a long watchlist stays a hand-pickable shortlist
// rather than a pasted data dump, and the cap is announced in the text.

import { sortGrants } from "./filter.js";
import { safeGrantUrl } from "./links.js";

export const MAX_SHORTLIST = 50;

/** Grants in `watched` (a Set of ids), soonest deadline first. */
export function watchedGrants(grants, watched) {
  if (!Array.isArray(grants) || !watched || typeof watched.has !== "function") return [];
  const picked = grants.filter((g) => g && watched.has(g.id));
  return sortGrants(picked, "deadline-asc");
}

function shortlistLine(g) {
  const url = safeGrantUrl(g.url);
  const title = url === "#" ? String(g.title ?? "") : `[${g.title}](${url})`;
  return `- ${title} — ${g.funder} — deadline: ${g.deadline}`;
}

/**
 * Render the watched grants as a Markdown list: title (linked to the
 * official funder page), funder and deadline per line, soonest first.
 * Returns "" when nothing is watched. At most MAX_SHORTLIST entries are
 * listed; the truncation is stated, never silent.
 */
export function shortlistMarkdown(grants, watched) {
  const picked = watchedGrants(grants, watched);
  if (!picked.length) return "";
  const shown = picked.slice(0, MAX_SHORTLIST);
  const lines = shown.map(shortlistLine);
  if (picked.length > MAX_SHORTLIST) {
    lines.push(`- …and ${picked.length - MAX_SHORTLIST} more in my GrantScout watchlist`);
  }
  return lines.join("\n");
}
