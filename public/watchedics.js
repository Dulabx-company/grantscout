// Client-side ICS generation for the GrantScout watchlist.
//
// Mirrors scripts/build.py's ICS rules so the in-browser export matches the
// prebuilt region calendars: RFC 5545 text escaping, 75-octet line folding,
// all-day events, dated deadlines only — a calendar event needs a real
// date, and dates are never invented (rolling/missing/invalid are skipped).
// Pure functions over grant objects: testable without a DOM, no storage,
// no server. The watchlist stays on the device; this only writes a file.

export function icsEscape(value) {
  // Escape a TEXT value for iCalendar (RFC 5545 section 3.3.11).
  let out = String(value ?? "");
  out = out.split("\\").join("\\\\");
  out = out.split(";").join("\\;");
  out = out.split(",").join("\\,");
  out = out.split("\r\n").join("\\n");
  out = out.split("\n").join("\\n");
  out = out.split("\r").join("\\n");
  return out;
}

export function icsFold(line) {
  // Fold a logical line to <=75-octet physical lines (RFC 5545 section 3.1).
  // Continuation lines begin with a space and may carry up to 74 more octets.
  const byteLength = (s) => new TextEncoder().encode(s).length;
  if (byteLength(line) <= 75) return line;
  const parts = [];
  let current = "";
  let currentBytes = 0;
  let isFirst = true;
  for (const ch of line) {
    const chBytes = byteLength(ch);
    const limit = isFirst ? 75 : 74;
    if (currentBytes + chBytes > limit && current) {
      parts.push(current);
      current = ch;
      currentBytes = chBytes;
      isFirst = false;
    } else {
      current += ch;
      currentBytes += chBytes;
    }
  }
  if (current) parts.push(current);
  return parts.join("\r\n ");
}

export function icsDate(deadline) {
  // Return the YYYYMMDD form of a deadline, or null when not a real date.
  if (typeof deadline !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(deadline)) return null;
  const [y, m, d] = deadline.split("-").map(Number);
  const dest = Date.UTC(y, m - 1, d);
  // Date.UTC rolls overflow forward (Feb 30 -> Mar 2); a date that does
  // not round-trip is not real, so fail closed with no event.
  const check = new Date(dest);
  if (check.getUTCFullYear() !== y || check.getUTCMonth() !== m - 1 || check.getUTCDate() !== d) return null;
  const pad = (n) => String(n).padStart(2, "0");
  return `${y}${pad(m)}${pad(d)}`;
}

// Generate the iCalendar text for the viewer's watchlist.
// `grants` is the grants.json array, `watched` a Set (or array) of ids.
// Events are sorted by deadline; rolling/undated watched grants are left
// out entirely — a calendar event needs a real date, and dates are never
// invented.
export function watchedIcs(grants, watched) {
  const list = watched instanceof Set ? [...watched] : Array.isArray(watched) ? watched : [];
  const ids = new Set(list.filter((id) => typeof id === "string" && id !== ""));
  const dated = [];
  for (const g of grants || []) {
    if (!ids.has(g.id)) continue;
    if (icsDate(g.deadline) === null) continue; // rolling / missing / invalid
    dated.push(g);
  }
  dated.sort((a, b) => (a.deadline || "").localeCompare(b.deadline || ""));
  const now = new Date().toISOString().replace(/[^0-9]/g, "").slice(0, 14).padEnd(14, "0");
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Dulabx//GrantScout Watchlist//EN",
    "CALSCALE:GREGORIAN",
    `X-WR-CALNAME:${icsEscape("GrantScout — watched grant deadlines")}`,
  ];
  for (const g of dated) {
    const description = `Deadline ${g.deadline}. ${g.funder} · ${g.region}. Full record: ${g.url}`;
    lines.push(
      "BEGIN:VEVENT",
      `UID:${g.id}@grantscout.dulabx`,
      `DTSTAMP:${now}`,
      `DTSTART;VALUE=DATE:${icsDate(g.deadline)}`,
      `SUMMARY:${icsEscape(g.title)}`,
      `DESCRIPTION:${icsEscape(description)}`,
      `URL:${icsEscape(g.url)}`,
      "END:VEVENT",
    );
  }
  lines.push("END:VCALENDAR");
  return lines.map(icsFold).join("\r\n") + "\r\n";
}

// How many watched grants would become events (dated deadlines only).
// Drives the UI: the button disables itself when zero.
export function watchedIcsCount(grants, watched) {
  const list = watched instanceof Set ? [...watched] : Array.isArray(watched) ? watched : [];
  const ids = new Set(list.filter((id) => typeof id === "string" && id !== ""));
  let n = 0;
  for (const g of grants || []) {
    if (ids.has(g.id) && icsDate(g.deadline) !== null) n += 1;
  }
  return n;
}
