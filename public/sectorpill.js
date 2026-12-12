// Pure helpers for the sector pills on each grant card. No DOM: app.js
// feeds in the pill inventory it just rendered, this module decides
// toggle state and where focus should land after a click re-render.

export function pillPressed(selectedSectors, sector) {
  return (selectedSectors || []).includes(sector);
}

export function toggleSector(selectedSectors, sector) {
  const list = selectedSectors || [];
  return list.includes(sector)
    ? list.filter((s) => s !== sector)
    : [...list, sector];
}

// After a pill click, render() rebuilds the results list and the clicked
// button is destroyed, which would dump keyboard focus on <body>. The
// caller records {grantId, sector} and asks here where focus goes: the
// same pill if its card survived the toggle, else the sector <select>,
// which shows the new selection state. `pills` is the inventory just
// rendered: [{grantId, sector}].
export function pillFocusTarget(pills, clicked) {
  if (!clicked) return { kind: "none" };
  const hit = (pills || []).find(
    (p) => p.grantId === clicked.grantId && p.sector === clicked.sector,
  );
  return hit
    ? { kind: "pill", grantId: hit.grantId, sector: hit.sector }
    : { kind: "sector-select" };
}
