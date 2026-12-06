// Pure filter/sort/export helpers. No DOM.

export function isClosed(grant) {
  return grant.deadline !== "rolling" && deadlineMs(grant.deadline) < startOfToday();
}

function startOfToday() {
  const now = new Date();
  return Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
}

function deadlineMs(deadline) {
  return new Date(`${deadline}T00:00:00Z`).getTime();
}

export function daysLeftMs(deadline) {
  return Math.ceil((deadlineMs(deadline) - startOfToday()) / 86400000);
}

export function filterGrants(grants, { region = "", text = "", before = "", sector = "", sectors = [], hideClosed = false } = {}) {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  const want = sectors.length ? sectors : sector ? [sector] : [];
  return grants.filter((g) => {
    if (region && g.region !== region) return false;
    if (want.length && !want.some((s) => (g.sectors || []).includes(s))) return false;
    if (words.length) {
      const hay = [g.title, g.summary, g.funder, ...(g.sectors || [])]
        .join(" ")
        .toLowerCase();
      if (!words.every((w) => hay.includes(w))) return false;
    }
    if (before && g.deadline !== "rolling" && g.deadline > before) return false;
    if (hideClosed && isClosed(g)) return false;
    return true;
  });
}

export const SORT_OPTIONS = [
  { value: "closing-soon", label: "Closing soonest (open first)" },
  { value: "deadline-asc", label: "Soonest deadline first" },
  { value: "deadline-desc", label: "Latest deadline first" },
  { value: "funder", label: "Funder (A–Z)" },
  { value: "title", label: "Title (A–Z)" },
  { value: "region", label: "Region then deadline" },
];

export function sortGrants(grants, sort = "deadline-asc") {
  return [...grants].sort((a, b) => {
    switch (sort) {
      case "closing-soon": {
        // Open grants by soonest deadline; closed grants sink to the bottom,
        // and rolling (never-closing) grants sit between them.
        const ac = isClosed(a);
        const bc = isClosed(b);
        if (ac !== bc) return ac ? 1 : -1;
        const ar = a.deadline === "rolling";
        const br = b.deadline === "rolling";
        if (ac && ar && br) return a.title.localeCompare(b.title);
        if (ar) return 1;
        if (br) return -1;
        if (a.deadline !== b.deadline) return a.deadline < b.deadline ? -1 : 1;
        return a.title.localeCompare(b.title);
      }
      case "deadline-desc": {
        const ar = a.deadline === "rolling";
        const br = b.deadline === "rolling";
        if (ar && br) return a.title.localeCompare(b.title);
        if (ar) return -1;
        if (br) return 1;
        if (a.deadline !== b.deadline) return a.deadline > b.deadline ? -1 : 1;
        return a.title.localeCompare(b.title);
      }
      case "funder":
        return a.funder.localeCompare(b.funder) || a.title.localeCompare(b.title);
      case "title":
        return a.title.localeCompare(b.title);
      case "region":
        return a.region.localeCompare(b.region) ||
          (a.deadline === "rolling" ? 1 : -1) ||
          a.title.localeCompare(b.title);
      case "deadline-asc":
      default: {
        const ar = a.deadline === "rolling";
        const br = b.deadline === "rolling";
        if (ar && br) return a.title.localeCompare(b.title);
        if (ar) return 1;
        if (br) return -1;
        if (a.deadline !== b.deadline) return a.deadline < b.deadline ? -1 : 1;
        return a.title.localeCompare(b.title);
      }
    }
  });
}

export function toCSV(grants) {
  const cell = (v) => `"${String(v).replace(/"/g, '""')}"`;
  const rows = [["title", "funder", "region", "sectors", "deadline", "url"].map(cell).join(",")];
  for (const g of grants) {
    const sectors = Array.isArray(g.sectors) ? g.sectors.join("; ") : "";
    rows.push([g.title, g.funder, g.region, sectors, g.deadline, g.url].map(cell).join(","));
  }
  return rows.join("\r\n");
}