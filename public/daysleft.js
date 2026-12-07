// Days-left helper: returns { text, cls } for a deadline string.
// "Today" is the UTC calendar day, matching filter.js (startOfToday /
// isClosed). Local-midnight math made the badge off by one day for users
// in timezones ahead of UTC — the whole Gulf audience (UTC+3/+4) saw a
// grant closing today as "1 day left".
export function daysLeft(deadline) {
  if (deadline === "rolling") return null;
  const now = new Date();
  const today = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const dest = Date.parse(`${deadline}T00:00:00Z`);
  const diff = Math.ceil((dest - today) / 86400000);
  if (diff < 0) return { text: "Closed", cls: "closed" };
  if (diff === 0) return { text: "Closes today", cls: "critical" };
  if (diff <= 7) return { text: `${diff} day${diff > 1 ? "s" : ""} left`, cls: "critical" };
  if (diff <= 30) return { text: `${diff} days left`, cls: "urgent" };
  return { text: `${diff} days left`, cls: "" };
}
