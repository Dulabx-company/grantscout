// Pure filter/sort/export helpers. No DOM.

export function filterGrants(grants, { region = "", text = "", before = "", sector = "" } = {}) {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  return grants.filter((g) => {
    if (region && g.region !== region) return false;
    if (sector && (!g.sectors || !g.sectors.includes(sector))) return false;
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

export function toCSV(grants) {
  const cell = (v) => `"${String(v).replace(/"/g, '""')}"`;
  const rows = [["title", "funder", "region", "deadline", "url"].map(cell).join(",")];
  for (const g of grants) {
    rows.push([g.title, g.funder, g.region, g.deadline, g.url].map(cell).join(","));
  }
  return rows.join("\r\n");
}