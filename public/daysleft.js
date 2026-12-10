// Days-left helper: returns { text, cls } for a deadline string.
// "Today" is the UTC calendar day, matching filter.js (startOfToday /
// isClosed). Local-midnight math made the badge off by one day for users
// in timezones ahead of UTC — the whole Gulf audience (UTC+3/+4) saw a
// grant closing today as "1 day left".
export function daysLeft(deadline) {
  if (deadline === "rolling") return null;
  if (typeof deadline !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(deadline)) return null;
  const [y, m, d] = deadline.split("-").map(Number);
  const now = new Date();
  const today = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const dest = Date.UTC(y, m - 1, d);
  // Date.UTC rolls overflow forward (Feb 30 -> Mar 2); a date that does
  // not round-trip is not real, so fail closed with no badge.
  const check = new Date(dest);
  if (check.getUTCFullYear() !== y || check.getUTCMonth() !== m - 1 || check.getUTCDate() !== d) return null;
  const diff = Math.ceil((dest - today) / 86400000);
  if (diff < 0) return { text: "Closed", cls: "closed" };
  if (diff === 0) return { text: "Closes today", cls: "critical" };
  if (diff <= 7) return { text: `${diff} day${diff > 1 ? "s" : ""} left`, cls: "critical" };
  if (diff <= 30) return { text: `${diff} days left`, cls: "urgent" };
  return { text: `${diff} days left`, cls: "" };
}
