// Deadline badge for watched grants: "Closes in Nd" / "Closed".
//
// Watched items used to show no urgency signal, so a saved grant could
// quietly expire in someone's watchlist. This helper computes the badge
// from the live grants.json deadline at runtime. It fails closed:
// anything that is not a real YYYY-MM-DD calendar date (rolling, missing,
// empty, malformed, impossible like 2026-02-30) returns null and the
// caller renders no badge at all — a guessed countdown would be worse
// than none. Day math is UTC calendar days, matching daysleft.js and
// filter.js, so a badge never disagrees with the list's own badge.

const DATE_RE = /^(\d{4})-(\d{2})-(\d{2})$/;

function utcMidnight(y, m, d) {
  const dt = new Date(Date.UTC(y, m - 1, d));
  // Date.UTC silently rolls overflow forward (Feb 30 -> Mar 2); reject
  // anything whose components do not round-trip back to themselves.
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) {
    return null;
  }
  return dt.getTime();
}

/**
 * Badge for one grant, or null when no trustworthy badge exists.
 * `now` is injectable for tests; production callers omit it.
 * Returns { text, cls, days } where days < 0 means "closed".
 */
export function watchBadge(grant, now = new Date()) {
  if (!grant || typeof grant !== "object") return null;
  const match = DATE_RE.exec(typeof grant.deadline === "string" ? grant.deadline : "");
  if (!match) return null;
  const dest = utcMidnight(Number(match[1]), Number(match[2]), Number(match[3]));
  if (dest === null) return null;
  const today = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const days = Math.round((dest - today) / 86400000);
  if (days < 0) return { text: "Closed", cls: "closed", days };
  if (days === 0) return { text: "Closes in 0d", cls: "critical", days };
  if (days <= 7) return { text: `Closes in ${days}d`, cls: "critical", days };
  if (days <= 30) return { text: `Closes in ${days}d`, cls: "urgent", days };
  return { text: `Closes in ${days}d`, cls: "", days };
}
