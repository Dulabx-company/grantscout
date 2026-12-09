import { test } from "node:test";
import assert from "node:assert/strict";
import { filterGrants, sortGrants, isClosingSoon, isClosingSoon90, countClosingSoon, countClosingSoon90, filterClosingSoon90, buildQueryParams, countActiveFilters, CLOSING_SOON_90_DAYS } from "../public/filter.js";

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
  { id: "today", deadline: "2026-12-15" },
  { id: "plus1", deadline: "2026-12-16" },
  { id: "plus30", deadline: "2027-01-14" },
  { id: "plus31", deadline: "2027-01-15" },
  { id: "past", deadline: "2026-12-14" },
  { id: "rolling", deadline: "rolling" },
];

test("isClosingSoon includes today and +30d inclusive, excludes +31, past, rolling", () => {
  withFixedDate("2026-12-15", () => {
    assert.equal(isClosingSoon({ deadline: "2026-12-15" }), true); // today
    assert.equal(isClosingSoon({ deadline: "2027-01-14" }), true); // +30 inclusive (Dec15->Jan14)
    assert.equal(isClosingSoon({ deadline: "2027-01-15" }), false); // +31
    assert.equal(isClosingSoon({ deadline: "2026-12-14" }), false); // past
    assert.equal(isClosingSoon({ deadline: "rolling" }), false);
  });
});

test("closingSoon filter keeps only today..+30d", () => {
  withFixedDate("2026-12-15", () => {
    const out = filterGrants(grants, { closingSoon: true }).map((g) => g.id);
    assert.deepEqual(out, ["today", "plus1", "plus30"]);
  });
});

test("closingSoon off by default keeps every grant", () => {
  withFixedDate("2026-12-15", () => {
    assert.equal(filterGrants(grants).length, 6);
    assert.equal(filterGrants(grants, { closingSoon: false }).length, 6);
  });
});

test("countClosingSoon matches the filtered count", () => {
  withFixedDate("2026-12-15", () => {
    assert.equal(countClosingSoon(grants), 3);
    assert.equal(countClosingSoon([]), 0);
  });
});

test("closingSoon composes with region filter", () => {
  withFixedDate("2026-12-15", () => {
    const mixed = [
      { id: "a", region: "EU", deadline: "2026-12-20" },
      { id: "b", region: "UAE", deadline: "2026-12-20" },
      { id: "c", region: "EU", deadline: "2027-03-01" },
    ];
    assert.deepEqual(filterGrants(mixed, { closingSoon: true, region: "EU" }).map((g) => g.id), ["a"]);
  });
});

test("buildQueryParams and countActiveFilters include closingSoon", () => {
  assert.equal(buildQueryParams({ closingSoon: true }), "closing-30=1");
  assert.equal(buildQueryParams({ closingSoon: false }), "");
  assert.equal(countActiveFilters({ closingSoon: true }), 1);
  assert.equal(countActiveFilters({ closingSoon: false }), 0);
});

test("isClosingSoon90 includes today and +90d inclusive, excludes +91, past, rolling", () => {
  assert.equal(CLOSING_SOON_90_DAYS, 90);
  withFixedDate("2026-12-15", () => {
    assert.equal(isClosingSoon90({ deadline: "2026-12-15" }), true); // today
    assert.equal(isClosingSoon90({ deadline: "2027-03-15" }), true); // +90 inclusive (Dec15->Mar15)
    assert.equal(isClosingSoon90({ deadline: "2027-03-16" }), false); // +91
    assert.equal(isClosingSoon90({ deadline: "2026-12-14" }), false); // past
    assert.equal(isClosingSoon90({ deadline: "rolling" }), false);
  });
});

test("closing-soon 90-day view keeps in-window, drops outside and rolling, soonest first", () => {
  withFixedDate("2026-12-15", () => {
    const mixed = [
      { id: "plus90", title: "Plus90", funder: "F", region: "EU", deadline: "2027-03-15" },
      { id: "plus31", title: "Plus31", funder: "F", region: "UAE", deadline: "2027-01-15" },
      { id: "plus91", title: "Plus91", funder: "F", region: "EU", deadline: "2027-03-16" },
      { id: "rolling", title: "Rolling", funder: "F", region: "EU", deadline: "rolling" },
      { id: "past", title: "Past", funder: "F", region: "EU", deadline: "2026-12-14" },
      { id: "today", title: "Today", funder: "F", region: "Qatar", deadline: "2026-12-15" },
    ];
    assert.deepEqual(filterClosingSoon90(mixed).map((g) => g.id), ["today", "plus31", "plus90"]);
    // through the shared filter path the caller sorts soonest-first
    const viaFilter = sortGrants(filterGrants(mixed, { closingSoon90: true }), "deadline-asc").map((g) => g.id);
    assert.deepEqual(viaFilter, ["today", "plus31", "plus90"]);
    assert.equal(countClosingSoon90(mixed), 3);
    assert.equal(countClosingSoon90([]), 0);
  });
});

test("closingSoon90 query param and active-filter count", () => {
  assert.equal(buildQueryParams({ closingSoon90: true }), "closing-90=1");
  assert.equal(buildQueryParams({ closingSoon90: false }), "");
  assert.equal(countActiveFilters({ closingSoon90: true }), 1);
  assert.equal(countActiveFilters({ closingSoon90: false }), 0);
});
