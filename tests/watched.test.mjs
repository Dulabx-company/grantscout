import { test } from "node:test";
import assert from "node:assert/strict";
import { loadWatched, saveWatched, WATCHED_KEY } from "../public/watched.js";
import { filterGrants, countActiveFilters, buildQueryParams } from "../public/filter.js";
import { loadFilters, saveFilters, PREFS_KEY } from "../public/prefs.js";

// Minimal storage stub with the same shape the browser's localStorage has.
function fakeStorage(initial = {}) {
  const map = new Map(Object.entries(initial));
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, String(v)),
    removeItem: (k) => map.delete(k),
    size: () => map.size,
  };
}

const grants = [
  { id: "a", title: "Alpha", funder: "Acme", region: "EU", deadline: "rolling", url: "https://example.com/a" },
  { id: "b", title: "Beta", funder: "Gulf Trust", region: "UAE", deadline: "rolling", url: "https://example.com/b" },
  { id: "c", title: "Gamma", funder: "Qatar Fund", region: "Qatar", deadline: "rolling", url: "https://example.com/c" },
];

test("loadWatched: no storage or empty storage is an empty Set", () => {
  assert.deepEqual(loadWatched(null), new Set());
  assert.deepEqual(loadWatched(fakeStorage()), new Set());
});

test("loadWatched: junk or non-array blobs degrade to an empty Set", () => {
  assert.deepEqual(loadWatched(fakeStorage({ [WATCHED_KEY]: "not json" })), new Set());
  assert.deepEqual(loadWatched(fakeStorage({ [WATCHED_KEY]: "42" })), new Set());
  assert.deepEqual(loadWatched(fakeStorage({ [WATCHED_KEY]: "null" })), new Set());
  assert.deepEqual(loadWatched(fakeStorage({ [WATCHED_KEY]: "[]\"" })), new Set());
  assert.deepEqual(loadWatched(fakeStorage({ [WATCHED_KEY]: JSON.stringify({ a: 1 }) })), new Set());
});

test("loadWatched: non-string and empty ids are dropped, valid ones kept", () => {
  const storage = fakeStorage({ [WATCHED_KEY]: JSON.stringify(["a", 42, null, "", "b"]) });
  assert.deepEqual(loadWatched(storage), new Set(["a", "b"]));
});

test("saveWatched round-trips a Set and accepts arrays", () => {
  const storage = fakeStorage();
  saveWatched(storage, new Set(["a", "c"]));
  assert.deepEqual(loadWatched(storage), new Set(["a", "c"]));
  saveWatched(storage, ["b"]);
  assert.deepEqual(loadWatched(storage), new Set(["b"]));
});

test("saveWatched: a hostile storage that throws is a silent no-op", () => {
  const hostile = {
    getItem() {
      throw new Error("SecurityError");
    },
    setItem() {
      throw new Error("SecurityError");
    },
  };
  assert.deepEqual(loadWatched(hostile), new Set());
  assert.doesNotThrow(() => saveWatched(hostile, new Set(["a"])));
  assert.doesNotThrow(() => saveWatched(null, new Set(["a"])));
});

test("filterGrants watched=Set keeps only the saved grants", () => {
  assert.deepEqual(filterGrants(grants, { watched: new Set(["a", "c"]) }).map((g) => g.id), ["a", "c"]);
  assert.deepEqual(filterGrants(grants, { watched: new Set() }), []);
  // no watchlist passed -> nothing is narrowed
  assert.equal(filterGrants(grants, { watched: null }).length, 3);
  assert.equal(filterGrants(grants, {}).length, 3);
});

test("filterGrants watched composes with region and text", () => {
  assert.deepEqual(
    filterGrants(grants, { watched: new Set(["a", "b"]), region: "UAE" }).map((g) => g.id),
    ["b"],
  );
  assert.deepEqual(
    filterGrants(grants, { watched: new Set(["a", "c"]), text: "gamma" }).map((g) => g.id),
    ["c"],
  );
});

test("countActiveFilters counts the watchedOnly toggle", () => {
  assert.equal(countActiveFilters({ watchedOnly: true }), 1);
  assert.equal(countActiveFilters({ watchedOnly: false }), 0);
  assert.equal(countActiveFilters({ region: "EU", watchedOnly: true }), 2);
});

test("buildQueryParams leaves watchedOnly out of shared links", () => {
  assert.equal(buildQueryParams({ region: "EU", watchedOnly: true }), "region=EU");
  assert.equal(buildQueryParams({ watchedOnly: true }), "");
});

test("the remembered watchedOnly toggle comes back, junk is ignored", () => {
  const storage = fakeStorage();
  saveFilters(storage, { watchedOnly: true });
  assert.equal(loadFilters(storage).watchedOnly, true);
  assert.equal(
    loadFilters(fakeStorage({ [PREFS_KEY]: JSON.stringify({ watchedOnly: "yes" }) })).watchedOnly,
    undefined,
  );
});
