import { test } from "node:test";
import assert from "node:assert/strict";
import { filterGrants, sortGrants, toCSV, SORT_OPTIONS } from "../public/filter.js";
import "./links.test.mjs";
import "./hideclosed.test.mjs";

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

test("multi-sector filter matches any selected sector", () => {
  const out = filterGrants(grants, { sectors: ["health", "innovation"] });
  assert.deepEqual(out.map((g) => g.id).sort(), ["a", "b", "c"]);
  const some = filterGrants(grants, { sectors: ["innovation"] });
  assert.equal(some.length, 1);
  assert.equal(some[0].id, "b");
  // no sectors selected -> no sector filtering
  assert.deepEqual(filterGrants(grants, { sectors: [] }), grants);
  // unknown sectors only -> nothing matches
  assert.equal(filterGrants(grants, { sectors: ["nope"] }).length, 0);
  // combined with region
  assert.equal(filterGrants(grants, { region: "EU", sectors: ["health", "innovation"] }).length, 1);
});

test("CSV includes sectors column joined with a separator", () => {
  const csv = toCSV([{
    title: "Alpha", funder: "Acme", region: "EU",
    sectors: ["research", "health"], deadline: "rolling", url: "https://example.com/a",
  }]);
  assert.equal(csv.split("\r\n")[0], '"title","funder","region","sectors","deadline","url"');
  assert.equal(
    csv.split("\r\n")[1],
    '"Alpha","Acme","EU","research; health","rolling","https://example.com/a"',
  );
  // grants with no sectors still export cleanly
  const bare = toCSV([{ title: "B", funder: "F", region: "EU", deadline: "rolling", url: "https://e.co" }]);
  assert.equal(bare.split("\r\n")[1], '"B","F","EU","","rolling","https://e.co"');
});

test("CSV quoting doubles inner quotes and escapes commas", () => {
  const csv = toCSV([{
    title: 'Say "Hello", World', funder: 'X "Y"', region: "EU",
    sectors: ["a,b"], deadline: "rolling", url: "https://example.com/?a=1,2",
  }]);
  assert.equal(csv.split("\r\n")[0], '"title","funder","region","sectors","deadline","url"');
  assert.equal(
    csv.split("\r\n")[1],
    '"Say ""Hello"", World","X ""Y""","EU","a,b","rolling","https://example.com/?a=1,2"',
  );
  assert.equal(csv.split("\r\n").length, 2);
});

test("SORT_OPTIONS exports all sort modes", () => {
  assert.deepEqual(SORT_OPTIONS.map((o) => o.value), [
    "closing-soon",
    "deadline-asc",
    "deadline-desc",
    "funder",
    "title",
    "region",
  ]);
  assert.ok(SORT_OPTIONS.every((o) => o.label && typeof o.label === "string"));
});

test("sortGrants closing-soon puts open grants first by deadline, then rolling, then closed", () => {
  const today = new Date();
  const todayStr = today.toISOString().slice(0, 10);
  const tomorrow = new Date(today);
  tomorrow.setDate(tomorrow.getDate() + 1);
  const tomorrowStr = tomorrow.toISOString().slice(0, 10);
  const nextMonth = new Date(today);
  nextMonth.setDate(nextMonth.getDate() + 31);
  const nextMonthStr = nextMonth.toISOString().slice(0, 10);
  const yesterday = new Date(today);
  yesterday.setDate(yesterday.getDate() - 1);
  const yesterdayStr = yesterday.toISOString().slice(0, 10);

  const grants = [
    { title: "Open Soon", deadline: tomorrowStr },
    { title: "Open Later", deadline: nextMonthStr },
    { title: "Rolling", deadline: "rolling" },
    { title: "Closed", deadline: yesterdayStr },
  ];
  const out = sortGrants(grants, "closing-soon").map((g) => g.title);
  assert.deepEqual(out, ["Open Soon", "Open Later", "Rolling", "Closed"]);
});

test("sortGrants closing-soon keeps alphabetical title order as tie-breaker", () => {
  const today = new Date();
  const todayStr = today.toISOString().slice(0, 10);
  const grants = [
    { title: "Zebra", deadline: todayStr },
    { title: "Alpha", deadline: todayStr },
  ];
  const out = sortGrants(grants, "closing-soon").map((g) => g.title);
  assert.deepEqual(out, ["Alpha", "Zebra"]);
});

test("sortGrants closing-soon treats rolling and closed correctly", () => {
  const today = new Date();
  const todayStr = today.toISOString().slice(0, 10);
  const grants = [
    { title: "Rolling A", deadline: "rolling" },
    { title: "Rolling B", deadline: "rolling" },
    { title: "Closed A", deadline: "2020-01-01" },
    { title: "Closed B", deadline: "2020-01-01" },
  ];
  const out = sortGrants(grants, "closing-soon").map((g) => g.title);
  assert.deepEqual(out, ["Rolling A", "Rolling B", "Closed A", "Closed B"]);
});

test("sortGrants deadline-asc puts rolling last, then by deadline, then title", () => {
  const out = sortGrants(grants, "deadline-asc").map((g) => g.id);
  assert.deepEqual(out, ["c", "a", "b"]);
  const tie = sortGrants(
    [
      { title: "Zed", deadline: "rolling" },
      { title: "Ann", deadline: "rolling" },
    ],
    "deadline-asc"
  ).map((g) => g.title);
  assert.deepEqual(tie, ["Ann", "Zed"]);
});

test("sortGrants deadline-desc puts rolling first, then by deadline desc, then title", () => {
  const out = sortGrants(grants, "deadline-desc").map((g) => g.id);
  // rolling first (b), then latest deadline (a 2025-06-01), then earliest (c 2025-01-15)
  assert.deepEqual(out, ["b", "a", "c"]);
});

test("sortGrants funder sorts by funder then title", () => {
  const out = sortGrants(grants, "funder").map((g) => g.funder);
  // Acme Foundation, Gulf Trust, Qatar Fund
  assert.deepEqual(out, ["Acme Foundation", "Gulf Trust", "Qatar Fund"]);
});

test("sortGrants title sorts by title", () => {
  const out = sortGrants(grants, "title").map((g) => g.title);
  assert.deepEqual(out, ["Alpha Research Fund", "Beta Innovation Grant", "Gamma Health Programme"]);
});

test("sortGrants region sorts by region then deadline then title", () => {
  const out = sortGrants(grants, "region").map((g) => g.region);
  // EU, Qatar, UAE (only one EU grant in test data)
  assert.deepEqual(out, ["EU", "Qatar", "UAE"]);
});
