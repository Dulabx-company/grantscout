// Days-left helper: returns { text, cls } for a deadline string.
export function daysLeft(deadline) {
  if (deadline === "rolling") return null;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const dest = new Date(deadline + "T00:00:00Z");
  const diff = Math.ceil((dest - today) / 86400000);
  if (diff < 0) return { text: "Closed", cls: "closed" };
  if (diff === 0) return { text: "Closes today", cls: "critical" };
  if (diff <= 7) return { text: `${diff} day${diff > 1 ? "s" : ""} left`, cls: "critical" };
  if (diff <= 30) return { text: `${diff} days left`, cls: "urgent" };
  return { text: `${diff} days left`, cls: "" };
}
