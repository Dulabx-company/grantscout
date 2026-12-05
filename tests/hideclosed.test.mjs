import { test } from "node:test";
import assert from "node:assert/strict";
import { filterGrants, isClosed, daysLeftMs } from "../public/filter.js";

// Use a fixed reference date for deterministic tests.
const ORIG_DATE = Date;

function withFixedDate(todayStr, fn) {
  const [y, m, d] = todayStr.split("-").map(Number);
  const fakeNow = new Date(Date.UTC(y, m - 1, d, 12, 0, 0));
  globalThis.Date = class extends ORIG_DATE {
    constructor(...args) {
      if (args.length === 0) super(fakeNow.getTime());
      else super(...args);
    }
    static now() { return fakeNow.getTime(); }
    static UTC(...a) { return ORIG_DATE.UTC(...a); }
    static parse(s) { return ORIG_DATE.parse(s); }
  };
  try { return fn(); } finally { globalThis.Date = ORIG_DATE; }
}

const grants = [
  {
    id: "open-late", title: "Open Late Grant", funder: "Acme Foundation", region: "EU",
    sectors: ["research"], deadline: "2027-03-01", url: "https://example.com/a",
    summary: "Open for a long time.", source: "curated",
  },
  {
    id: "open-today", title: "Open Today Grant", funder: "Gulf Trust", region: "UAE",
    sectors: ["innovation"], deadline: "2026-12-15", url: "https://example.com/b",
    summary: "Closes today.", source: "curated",
  },
  {
    id: "closed-yesterday", title: "Closed Grant", funder: "Qatar Fund", region: "Qatar",
    sectors: ["health"], deadline: "2026-12-14", url: "https://example.com/c",
    summary: "Already closed.", source: "curated",
  },
  {
    id: "rolling", title: "Rolling Grant", funder: "Oman Board", region: "Oman",
    sectors: ["startup"], deadline: "rolling", url: "https://example.com/d",
    summary: "Always open.", source: "curated",
  },
];

test("isClosed is false for rolling deadlines and today, true for past dates", () => {
  withFixedDate("2026-12-15", () => {
    assert.equal(isClosed({ deadline: "rolling" }), false);
    assert.equal(isClosed({ deadline: "2026-12-15" }), false);
    assert.equal(isClosed({ deadline: "2026-12-16" }), false);
    assert.equal(isClosed({ deadline: "2026-12-14" }), true);
  });
});

test("hideClosed drops only grants whose deadline has passed", () => {
  withFixedDate("2026-12-15", () => {
    const out = filterGrants(grants, { hideClosed: true });
    assert.deepEqual(out.map((g) => g.id), ["open-late", "open-today", "rolling"]);
  });
});

test("hideClosed is off by default and keeps every grant", () => {
  withFixedDate("2026-12-15", () => {
    assert.equal(filterGrants(grants).length, 4);
    assert.equal(filterGrants(grants, {}).length, 4);
    assert.equal(filterGrants(grants, { hideClosed: false }).length, 4);
  });
});

test("hideClosed composes with region and sector filters", () => {
  withFixedDate("2026-12-15", () => {
    const out = filterGrants(grants, { hideClosed: true, sector: "research" });
    assert.deepEqual(out.map((g) => g.id), ["open-late"]);

    const none = filterGrants(grants, { hideClosed: true, region: "Qatar" });
    assert.equal(none.length, 0);
  });
});

test("hideClosed composes with the before filter", () => {
  withFixedDate("2026-12-15", () => {
    const out = filterGrants(grants, { hideClosed: true, before: "2026-12-15" });
    assert.deepEqual(out.map((g) => g.id), ["open-today", "rolling"]);
  });
});

test("daysLeftMs matches daysLeft boundaries", () => {
  withFixedDate("2026-12-15", () => {
    assert.equal(daysLeftMs("2026-12-15"), 0);
    assert.equal(daysLeftMs("2026-12-16"), 1);
    assert.equal(daysLeftMs("2026-12-22"), 7);
    assert.equal(daysLeftMs("2026-12-23"), 8);
    assert.equal(daysLeftMs("2026-12-14"), -1);
  });
});

