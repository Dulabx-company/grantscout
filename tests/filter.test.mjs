import { test } from "node:test";
import assert from "node:assert/strict";
import { filterGrants, sortGrants, toCSV, buildQueryParams, countActiveFilters, SORT_OPTIONS, createSectorIndex, filterBySectorIndex, rankSectorFeeds, rankRegionFeeds, debounce } from "../public/filter.js";
import "./links.test.mjs";
import "./hideclosed.test.mjs";
import "./closingsoon.test.mjs";
import "./prefs.test.mjs";
import "./watched.test.mjs";
import "./watchbadge.test.mjs";
import "./shortlist.test.mjs";
import "./sectorpill.test.mjs";
import "./thinregions.test.mjs";
import "./watchfocus.test.mjs";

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
    "deadline-asc",
    "deadline-desc",
    "funder",
    "title",
    "region",
  ]);
  assert.ok(SORT_OPTIONS.every((o) => o.label && typeof o.label === "string"));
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

test("sortGrants region tiebreak: dated before rolling, deadline ascending, then title", () => {
  const same = [
    { title: "Zulu Z", deadline: "2026-03-01", region: "EU" },
    { title: "Ann A", deadline: "rolling",    region: "EU" },
    { title: "Milo M", deadline: "2025-01-15", region: "EU" },
    { title: "Beta B", deadline: "2026-03-01", region: "EU" },
    { title: "Oscar O", deadline: "rolling",    region: "EU" },
  ];
  const out = sortGrants(same, "region").map((g) => g.title);
  assert.deepEqual(out, ["Milo M", "Beta B", "Zulu Z", "Ann A", "Oscar O"]);
});

test("buildQueryParams omits empty values and defaults", () => {
  assert.equal(buildQueryParams(), "");
  assert.equal(
    buildQueryParams({ region: "", sectors: [], text: "", before: "", sort: "deadline-asc", hideClosed: false }),
    "",
  );
});

test("buildQueryParams regression: funder filter is written to query params", () => {
  assert.equal(buildQueryParams({ funder: "Acme Foundation" }), "funder=Acme+Foundation");
});

test("buildQueryParams regression: hide-closed flag is written (PR 37 broke syncURL)", () => {
  assert.equal(buildQueryParams({ hideClosed: true }), "hide-closed=1");
});

test("buildQueryParams builds the full shared-view URL params", () => {
  const qs = buildQueryParams({
    region: "UAE",
    sectors: ["health", "innovation"],
    text: "deep tech",
    before: "2026-12-31",
    sort: "funder",
    hideClosed: true,
  });
  const p = new URLSearchParams(qs);
  assert.equal(p.get("region"), "UAE");
  assert.deepEqual(p.getAll("sector"), ["health", "innovation"]);
  assert.equal(p.get("q"), "deep tech");
  assert.equal(p.get("before"), "2026-12-31");
  assert.equal(p.get("sort"), "funder");
  assert.equal(p.get("hide-closed"), "1");
});

test("buildQueryParams leaves the default sort out of the URL", () => {
  const p = new URLSearchParams(buildQueryParams({ sort: "deadline-asc", region: "EU" }));
  assert.equal(p.get("sort"), null);
  assert.equal(p.get("region"), "EU");
});

test("countActiveFilters counts active non-default filter controls", () => {
  assert.equal(countActiveFilters(), 0);
  assert.equal(countActiveFilters({ region: "", sectors: [], text: "", before: "", hideClosed: false }), 0);
  assert.equal(countActiveFilters({ region: "EU" }), 1);
  assert.equal(countActiveFilters({ sectors: ["health"] }), 1);
  assert.equal(countActiveFilters({ text: "  tech  " }), 1);
  assert.equal(countActiveFilters({ before: "2026-12-31" }), 1);
  assert.equal(countActiveFilters({ hideClosed: true }), 1);
  assert.equal(
    countActiveFilters({
      region: "EU",
      sectors: ["health", "innovation"],
      text: "AI",
      before: "2026-12-31",
      hideClosed: true,
    }),
    5,
  );
});

test("createSectorIndex builds Map sector -> Set of grant IDs", () => {
  const grants = [
    { id: "a", sectors: ["research", "health"] },
    { id: "b", sectors: ["innovation"] },
    { id: "c", sectors: ["health"] },
    { id: "d", sectors: [] },
  ];
  const index = createSectorIndex(grants);
  assert.ok(index.has("research"));
  assert.ok(index.has("health"));
  assert.ok(index.has("innovation"));
  assert.deepEqual([...index.get("research")].sort(), ["a"]);
  assert.deepEqual([...index.get("health")].sort(), ["a", "c"]);
  assert.deepEqual([...index.get("innovation")].sort(), ["b"]);
  assert.ok(!index.has("unknown"));
});

test("filterBySectorIndex returns matching grant IDs", () => {
  const grants = [
    { id: "a", sectors: ["research", "health"] },
    { id: "b", sectors: ["innovation"] },
    { id: "c", sectors: ["health"] },
  ];
  const index = createSectorIndex(grants);
  const matched = filterBySectorIndex(index, ["health"]);
  assert.deepEqual([...matched].sort(), ["a", "c"]);
  const multi = filterBySectorIndex(index, ["health", "innovation"]);
  assert.deepEqual([...multi].sort(), ["a", "b", "c"]);
  const none = filterBySectorIndex(index, ["unknown"]);
  assert.deepEqual([...none].sort(), []);
  const empty = filterBySectorIndex(index, []);
  assert.deepEqual([...empty].sort(), []);
});

test("filterGrants with sectorIndex matches the plain sector scan", () => {
  const index = createSectorIndex(grants);
  for (const sectors of [["health"], ["research", "innovation"], ["unknown"], []]) {
    const viaIndex = filterGrants(grants, { sectors, sectorIndex: index }).map((g) => g.id).sort();
    const viaScan = filterGrants(grants, { sectors }).map((g) => g.id).sort();
    assert.deepEqual(viaIndex, viaScan);
  }
  // singular `sector` goes through the index too
  const viaIndex = filterGrants(grants, { sector: "health", sectorIndex: index }).map((g) => g.id).sort();
  const viaScan = filterGrants(grants, { sector: "health" }).map((g) => g.id).sort();
  assert.deepEqual(viaIndex, viaScan);
  // no sectors wanted: index ignored, everything passes the sector test
  assert.deepEqual(filterGrants(grants, { sectorIndex: index }), grants);
  // sector filter composes with the other criteria when indexed
  assert.deepEqual(
    filterGrants(grants, { sectors: ["health"], region: "EU", sectorIndex: index }).map((g) => g.id),
    ["a"],
  );
});

test("funder exact-match filter keeps only matching funder (case-insensitive)", () => {
  const out = filterGrants(grants, { funder: "Gulf Trust" });
  assert.equal(out.length, 1);
  assert.equal(out[0].id, "b");
  // unknown funder matches nothing
  assert.equal(filterGrants(grants, { funder: "Unknown" }).length, 0);
  // case-insensitive match
  assert.equal(filterGrants(grants, { funder: "gulf trust" })[0].id, "b");
  // no funder filter -> all grants returned
  assert.deepEqual(filterGrants(grants, {}), grants);
});

test("funder filter combined with region filter works", () => {
  const out = filterGrants(grants, { region: "EU", funder: "Acme Foundation" });
  assert.equal(out.length, 1);
  assert.equal(out[0].id, "a");
});

test("funder filter combined with sector filter works", () => {
  const out = filterGrants(grants, { sector: "health", funder: "Qatar Fund" });
  assert.equal(out.length, 1);
  assert.equal(out[0].id, "c");
});

test("source filter keeps only eu-ft-api vs curated entries", () => {
  const mixed = [
    ...grants,
    {
      id: "d", title: "Delta EU Call", funder: "European Commission", region: "EU",
      sectors: ["research"], deadline: "2026-09-01", url: "https://example.com/d",
      summary: "Bulk EU feed entry.", source: "eu-ft-api",
    },
  ];
  assert.deepEqual(filterGrants(mixed, { source: "eu-ft-api" }).map((g) => g.id), ["d"]);
  assert.deepEqual(
    filterGrants(mixed, { source: "curated" }).map((g) => g.id).sort(),
    ["a", "b", "c"],
  );
  // unknown source matches nothing; empty source means no filtering
  assert.equal(filterGrants(mixed, { source: "nope" }).length, 0);
  assert.deepEqual(filterGrants(mixed, {}), mixed);
  // composes with region
  assert.deepEqual(
    filterGrants(mixed, { source: "eu-ft-api", region: "EU" }).map((g) => g.id),
    ["d"],
  );
  assert.equal(filterGrants(mixed, { source: "eu-ft-api", region: "UAE" }).length, 0);
});

test("buildQueryParams writes the source filter to shared links", () => {
  assert.equal(buildQueryParams({ source: "eu-ft-api" }), "source=eu-ft-api");
  assert.equal(buildQueryParams({ source: "" }), "");
  const p = new URLSearchParams(buildQueryParams({ source: "curated", region: "EU" }));
  assert.equal(p.get("source"), "curated");
  assert.equal(p.get("region"), "EU");
});

test("countActiveFilters counts the source filter", () => {
  assert.equal(countActiveFilters({ source: "eu-ft-api" }), 1);
  assert.equal(countActiveFilters({ source: "" }), 0);
  assert.equal(countActiveFilters({ region: "EU", source: "curated" }), 2);
});

test("text filter also matches the region name", () => {
  // "EU" / "UAE" appear nowhere in the grants' title, summary, funder or
  // sectors, only as their region — the search still finds them.
  assert.equal(filterGrants(grants, { text: "eu" }).length, 1);
  assert.equal(filterGrants(grants, { text: "uae" }).length, 1);
  // a region keyword combined with a content keyword narrows correctly
  assert.deepEqual(
    filterGrants(grants, { text: "uae innovation" }).map((g) => g.id),
    ["b"],
  );
  // and a keyword that matches no region and no text still returns nothing
  assert.equal(filterGrants(grants, { text: "mozambique" }).length, 0);
});


test("debounce delays execution until timeout", async () => {
  let calls = 0;
  const debounced = debounce(() => { calls += 1; }, 50);
  debounced();
  debounced();
  debounced();
  assert.equal(calls, 0);
  await new Promise((r) => setTimeout(r, 120));
  assert.equal(calls, 1);
});

test("rankSectorFeeds orders by grant count, ties A–Z, zero-count last", () => {
  // From the shared `grants` fixture: health=2, research=1, innovation=1;
  // quantum appears in no grant.
  const map = {
    quantum: "feed-sector-quantum.xml",
    health: "feed-sector-health.xml",
    innovation: "feed-sector-innovation.xml",
    research: "feed-sector-research.xml",
  };
  assert.deepEqual(rankSectorFeeds(map, grants), [
    ["health", "feed-sector-health.xml"],
    ["innovation", "feed-sector-innovation.xml"],
    ["research", "feed-sector-research.xml"],
    ["quantum", "feed-sector-quantum.xml"],
  ]);
});

test("rankSectorFeeds falls back to alphabetical order with no grants", () => {
  const map = { zeta: "f1.xml", alpha: "f2.xml" };
  assert.deepEqual(rankSectorFeeds(map, []), [
    ["alpha", "f2.xml"],
    ["zeta", "f1.xml"],
  ]);
});

test("rankSectorFeeds is defensive about missing arguments", () => {
  assert.deepEqual(rankSectorFeeds(), []);
  assert.deepEqual(rankSectorFeeds({}, grants), []);
  // grants without a sectors field never break the ranking
  assert.deepEqual(
    rankSectorFeeds({ x: "f.xml" }, [{ id: "z", title: "Z", funder: "F", region: "EU", deadline: "rolling", url: "https://example.com/z" }]),
    [["x", "f.xml"]],
  );
});

test("rankRegionFeeds orders by grant count, ties A–Z, zero-count last", () => {
  // From the shared `grants` fixture: EU=1, UAE=1, Qatar=1;
  // Saudi Arabia appears in no grant of the fixture.
  const map = {
    "Saudi Arabia": "feed-saudi-arabia.xml",
    UAE: "feed-uae.xml",
    EU: "feed-eu.xml",
    Qatar: "feed-qatar.xml",
  };
  assert.deepEqual(rankRegionFeeds(map, grants), [
    ["EU", "feed-eu.xml"],
    ["Qatar", "feed-qatar.xml"],
    ["UAE", "feed-uae.xml"],
    ["Saudi Arabia", "feed-saudi-arabia.xml"],
  ]);
  // A heavier count always beats a lighter one regardless of name.
  const heavy = [
    { id: "h1", title: "H1", funder: "F", region: "Oman", deadline: "rolling", url: "https://example.com/h1", sectors: [] },
    { id: "h2", title: "H2", funder: "F", region: "Oman", deadline: "rolling", url: "https://example.com/h2", sectors: [] },
  ];
  assert.deepEqual(rankRegionFeeds({ z: "z.xml", Oman: "feed-oman.xml" }, heavy), [
    ["Oman", "feed-oman.xml"],
    ["z", "z.xml"],
  ]);
});

test("rankRegionFeeds falls back to alphabetical order with no grants", () => {
  const map = { zeta: "f1.xml", alpha: "f2.xml" };
  assert.deepEqual(rankRegionFeeds(map, []), [
    ["alpha", "f2.xml"],
    ["zeta", "f1.xml"],
  ]);
});

test("rankRegionFeeds is defensive about missing arguments", () => {
  assert.deepEqual(rankRegionFeeds(), []);
  assert.deepEqual(rankRegionFeeds({}, grants), []);
  // grants missing the region field never break the ranking
  assert.deepEqual(
    rankRegionFeeds({ x: "f.xml" }, [{ id: "z", title: "Z", funder: "F", deadline: "rolling", url: "https://example.com/z" }]),
    [["x", "f.xml"]],
  );
});
