import { test } from "node:test";
import assert from "node:assert/strict";
import { filterGrants, sortGrants, toCSV } from "../public/filter.js";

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
  assert.equal(csv.split("\r\n").length, 2);
});