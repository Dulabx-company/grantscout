import { test } from "node:test";
import assert from "node:assert/strict";
import { filterGrants, sortGrants, toCSV, expiringWithin, alertsMailto } from "../public/filter.js";

const grants = [
  {
    id: "a", title: "Alpha Research Fund", funder: "Acme Foundation", region: "EU",
    sectors: ["research", "health"], deadline: "2025-06-01", url: "https://example.com/a",
    summary: "Funding for clinical research.", source: "curated",
  },
  {
    id: "b", title: "Beta Innovation Grant", funder: "Gulf Trust", region: "UAE",
    sectors: ["innovation"], deadline: "rolling", url: "https://example.com/b",
    summary: "Supports startups.", source: "curated",
  },
  {
    id: "c", title: "Gamma Health Programme", funder: "Qatar Fund", region: "Qatar",
    sectors: ["health"], deadline: "2025-01-15", url: "https://example.com/c",
    summary: "Public health programmes.", source: "curated",
  },
];

// Same deadline as "c" — used only by the alert-window tests.
const nearGrants = [
  {
    id: "d", title: "Delta Seed Grant", funder: "Riyad Fund", region: "Saudi Arabia",
    sectors: ["innovation"], deadline: "2025-01-15", url: "https://example.com/d",
    summary: "Seed money.", source: "curated",
  },
  {
    id: "e", title: "Epsilon Late Grant", funder: "Berlin Office", region: "EU",
    sectors: ["research"], deadline: "2025-03-01", url: "https://example.com/e",
    summary: "Too far out.", source: "curated",
  },
  {
    id: "f", title: "Zeta Past Grant", funder: "Cairo Board", region: "GCC",
    sectors: ["health"], deadline: "2025-01-02", url: "https://example.com/f",
    summary: "Already closed.", source: "curated",
  },
];

const TODAY = "2025-01-08";

test("region filter keeps only matching region", () => {
  const out = filterGrants(grants, { region: "EU" });
  assert.equal(out.length, 1);
  assert.equal(out[0].id, "a");
  assert.deepEqual(filterGrants(grants, {}), grants);
});

test("multi-word text filter is case-insensitive and checks all fields", () => {
  const out = filterGrants(grants, { text: "ALPHA research" });
  assert.equal(out.length, 1);
  assert.equal(out[0].id, "a");
  // words can span title, funder, sectors, summary
  assert.equal(filterGrants(grants, { text: "gulf innovation" })[0].id, "b");
  assert.equal(filterGrants(grants, { text: "alpha nonexistent" }).length, 0);
});

test("before keeps rolling and drops later dates", () => {
  const out = filterGrants(grants, { before: "2025-03-01" });
  assert.deepEqual(out.map((g) => g.id).sort(), ["b", "c"]);
  assert.ok(!out.some((g) => g.id === "a"));
  // inclusive boundary
  assert.equal(filterGrants(grants, { before: "2025-01-15" }).length, 2);
});

test("sort puts rolling last, then by deadline, then title", () => {
  const out = sortGrants(grants).map((g) => g.id);
  assert.deepEqual(out, ["c", "a", "b"]);
  const tie = sortGrants([
    { title: "Zed", deadline: "rolling" }, { title: "Ann", deadline: "rolling" },
  ]).map((g) => g.title);
  assert.deepEqual(tie, ["Ann", "Zed"]);
});

test("sector filter keeps only matching sector", () => {
  const out = filterGrants(grants, { sector: "health" });
  assert.equal(out.length, 2);
  assert.ok(out.some((g) => g.id === "a"));
  assert.ok(out.some((g) => g.id === "c"));
  assert.equal(filterGrants(grants, { sector: "nonexistent" }).length, 0);
  assert.deepEqual(filterGrants(grants, {}), grants);
});

test("combined region + sector filter works", () => {
  const out = filterGrants(grants, { region: "EU", sector: "health" });
  assert.equal(out.length, 1);
  assert.equal(out[0].id, "a");
});

test("CSV quoting doubles inner quotes and escapes commas", () => {
  const csv = toCSV([{
    title: 'Say "Hello", World', funder: 'X "Y"', region: "EU",
    deadline: "rolling", url: "https://example.com/?a=1,2",
  }]);
  assert.equal(csv.split("\r\n")[0], '"title","funder","region","deadline","url"');
  assert.equal(
    csv.split("\r\n")[1],
    '"Say ""Hello"", World","X ""Y""","EU","rolling","https://example.com/?a=1,2"',
  );
  assert.ok(csv.split("\r\n").length === 2);
});

test("expiringWithin: 7-day window from TODAY, inclusive both ends", () => {
    const out = expiringWithin([grants[2], ...nearGrants], 7, TODAY);
    assert.deepEqual(out.map((g) => g.id).sort(), ["c", "d"]);
    // expiring exactly on the limit day is included
    const boundary = expiringWithin([{ deadline: "2025-01-15" }], 7, TODAY);
    assert.equal(boundary.length, 1);
    // expiring the day after the limit is not
    assert.equal(expiringWithin([{ deadline: "2025-01-16" }], 7, TODAY).length, 0);
  });

  test("expiringWithin drops rolling, past and far-future deadlines", () => {
    const out = expiringWithin([grants, nearGrants].flat(), 7, TODAY);
    assert.ok(!out.some((g) => g.deadline === "rolling"));
    assert.ok(!out.some((g) => g.id === "f")); // 2025-01-02, already closed
    assert.ok(!out.some((g) => g.id === "e")); // 2025-03-01, outside window
    assert.ok(out.every((g) => g.deadline >= TODAY && g.deadline <= "2025-01-15"));
  });

  test("expiringWithin with no matching grants returns empty, not a throw", () => {
    assert.deepEqual(expiringWithin([], 7, TODAY), []);
    assert.deepEqual(expiringWithin([{ deadline: "rolling" }], 7, TODAY), []);
  });

  test("alertsMailto is a mailto link, encoded, with one line per expiring grant", () => {
    const link = alertsMailto([grants[2], ...nearGrants], { days: 7, today: TODAY });
    assert.ok(link.startsWith("mailto:?subject="), "must be a mailto link");
    assert.ok(link.includes("&body="), "must carry a prefilled body");
    const body = decodeURIComponent(link.split("&body=")[1]);
    assert.match(body, /Gamma Health Programme/);
    assert.match(body, /Delta Seed Grant/);
    assert.match(body, /closes 2025-01-15 \(7 days left\)/);
    assert.match(body, /https:\/\/example\.com\/c/);
    // grants outside the window are never mentioned
    assert.ok(!body.includes("Epsilon"));
    assert.ok(!body.includes("Zeta"));
    assert.ok(!body.includes("Beta"));
    // no raw newline leaks into the encoded URL
    assert.ok(!link.includes("\n"));
  });

  test("alertsMailto reports zero grants without inventing data", () => {
    const link = alertsMailto([], { days: 7, today: TODAY });
    const body = decodeURIComponent(link.split("&body=")[1]);
    assert.match(body, /No grants closing in that window/);
    assert.match(decodeURIComponent(link.split("&body=")[0].split("?subject=")[1]), /0 grants/);
  });

  test("alertsMailto honours a longer window", () => {
    const link = alertsMailto([grants[2], ...nearGrants], { days: 60, today: TODAY });
    const body = decodeURIComponent(link.split("&body=")[1]);
    assert.match(body, /Epsilon Late Grant/);
    assert.match(body, /closes 2025-03-01 \(52 days left\)/);
  });