// Pure filter/sort/export helpers. No DOM.

export function filterGrants(grants, { region = "", text = "", before = "", sector = "" } = {}) {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  return grants.filter((g) => {
    if (region && g.region !== region) return false;
    if (sector && !(g.sectors || []).includes(sector)) return false;
    if (words.length) {
      const hay = [g.title, g.summary, g.funder, ...(g.sectors || [])]
        .join(" ")
        .toLowerCase();
      if (!words.every((w) => hay.includes(w))) return false;
    }
    if (before && g.deadline !== "rolling" && g.deadline > before) return false;
    return true;
  });
}

export function sortGrants(grants) {
  return [...grants].sort((a, b) => {
    const ar = a.deadline === "rolling";
    const br = b.deadline === "rolling";
    if (ar && br) return a.title.localeCompare(b.title);
    if (ar) return 1;
    if (br) return -1;
    if (a.deadline !== b.deadline) return a.deadline < b.deadline ? -1 : 1;
    return a.title.localeCompare(b.title);
  });
}

// Grants whose deadline falls within the next `days` days, relative to `today`
// (an ISO date string; defaults to the real current date). Rolling deadlines are
// never expiring, so they are excluded.
export function expiringWithin(grants, days = 7, today = new Date().toISOString().slice(0, 10)) {
  const limit = new Date(`${today}T00:00:00Z`);
  limit.setUTCDate(limit.getUTCDate() + days);
  const limitIso = limit.toISOString().slice(0, 10);
  return grants.filter((g) =>
    g.deadline && g.deadline !== "rolling" && g.deadline >= today && g.deadline <= limitIso
  );
}

// A mailto: URL that opens the user's mail client with the expiring grants
// prefilled. Free, no server, no account, no tracker — the alert leaves from
// the reader's own address when they press send.
export function alertsMailto(grants, { region = "", days = 7, today } = {}) {
  const picked = expiringWithin(grants, days, today);
  const subject = `GrantScout: ${picked.length} grant${picked.length === 1 ? "" : "s"} closing within ${days} days`;
  const lines = picked.map((g) => {
    const left = Math.max(0, dayDiff(today, g.deadline));
    return `- ${g.title} — ${g.funder} (${g.region}) closes ${g.deadline} (${left} day${left === 1 ? "" : "s"} left)\n  ${g.url}`;
  });
  const body = lines.length
    ? `${lines.join("\n")}\n\nSource: https://dulabx-company.github.io/grantscout/\nConfirm details with the funder before you apply.`
    : "No grants closing in that window.";
  return `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}

function dayDiff(fromIso, toIso) {
  const a = new Date(`${fromIso}T00:00:00Z`);
  const b = new Date(`${toIso}T00:00:00Z`);
  return Math.round((b - a) / 86400000);
}

export function toCSV(grants) {
  const cell = (v) => `"${String(v).replace(/"/g, '""')}"`;
  const rows = [["title", "funder", "region", "deadline", "url"].map(cell).join(",")];
  for (const g of grants) {
    rows.push([g.title, g.funder, g.region, g.deadline, g.url].map(cell).join(","));
  }
  return rows.join("\r\n");
}