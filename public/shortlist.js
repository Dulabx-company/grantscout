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

/**
 * Escape text copied verbatim from grants.json into a Markdown line.
 *
 * A title/funder like `Evil ](https://bad.example) [x` or one containing a
 * newline would otherwise close the link/label early, inject a new link,
 * heading or list item, or start an inline/code span in a document the
 * viewer pastes the shortlist into. Backslash-escape the Markdown
 * metacharacters that act mid-line (\ ` * _ [ ] ( ) # | < > ~) and
 * collapse every control character (incl. CR/LF) to a single space so
 * each grant stays on its own line. `-`, `.` and `+` are left alone:
 * mid-line they are plain text (deadlines like 2027-06-01 stay readable).
 * Plain titles/funders are untouched.
 */
function escapeMarkdownText(value) {
  return String(value ?? "")
    .replace(/[\u0000-\u001f\u007f]+/g, " ")
    .replace(/[\\`*_[\]()#|<>~]/g, "\\$&");
}

/**
 * Escape a URL for the `(url)` part of a Markdown link.
 * safeGrantUrl already guarantees https-only (anything else is "#"), but a
 * literal ")" or "<" inside an https URL would still close the link early
 * in some renderers, so percent-escape those two characters only.
 */
function escapeMarkdownUrl(url) {
  return String(url).replace(/</g, "%3C").replace(/>/g, "%3E").replace(/\)/g, "%29");
}

function shortlistLine(g) {
  const url = safeGrantUrl(g.url);
  const title = escapeMarkdownText(g.title);
  const linked = url === "#" ? title : `[${title}](${escapeMarkdownUrl(url)})`;
  return `- ${linked} — ${escapeMarkdownText(g.funder)} — deadline: ${escapeMarkdownText(g.deadline)}`;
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
