import { test } from "node:test";
import assert from "node:assert/strict";
import { loadFilters, saveFilters, clearSavedFilters, PREFS_KEY } from "../public/prefs.js";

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

test("a remembered filter set comes back with the same values", () => {
  const storage = fakeStorage();
  const filters = {
    region: "UAE",
    sectors: ["health", "startup"],
    text: "grant",
    before: "2026-12-31",
    funder: "Acme Foundation",
    sort: "funder",
    hideClosed: true,
    closingSoon: true,
  };
  saveFilters(storage, filters);
  assert.equal(storage.size(), 1);
  assert.deepEqual(loadFilters(storage), filters);
});

test("empty values are not saved into the restored set", () => {
  const storage = fakeStorage({
    [PREFS_KEY]: JSON.stringify({ region: "", sectors: [], text: "", before: "", sort: "", hideClosed: false }),
  });
  assert.deepEqual(loadFilters(storage), {});
});

test("a junk or non-object blob is ignored, not applied", () => {
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: "not json" })), null);
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: '"a string"' })), null);
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: "null" })), null);
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: "[1,2,3]" })), null);
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: "true" })), null);
});

test("sector entries that are not strings are dropped", () => {
  const storage = fakeStorage({
    [PREFS_KEY]: JSON.stringify({ sectors: ["health", 42, null, "", "startup"] }),
  });
  assert.deepEqual(loadFilters(storage).sectors, ["health", "startup"]);
});

test("a remembered funder comes back, junk values are ignored", () => {
  const storage = fakeStorage({ [PREFS_KEY]: JSON.stringify({ funder: "Acme Foundation" }) });
  assert.equal(loadFilters(storage).funder, "Acme Foundation");
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: JSON.stringify({ funder: 42 }) })).funder, undefined);
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: JSON.stringify({ funder: "" }) })).funder, undefined);
});

test("a remembered source comes back, junk values are ignored", () => {
  const storage = fakeStorage({ [PREFS_KEY]: JSON.stringify({ source: "eu-ft-api" }) });
  assert.equal(loadFilters(storage).source, "eu-ft-api");
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: JSON.stringify({ source: 42 }) })).source, undefined);
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: JSON.stringify({ source: "" }) })).source, undefined);
});

test("a before date that is not YYYY-MM-DD is ignored", () => {
  const storage = fakeStorage({
    [PREFS_KEY]: JSON.stringify({ before: "31 December" }),
  });
  assert.equal(loadFilters(storage).before, undefined);
});

test("a remembered closingSoon90 comes back, junk ignored", () => {
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: JSON.stringify({ closingSoon90: true }) })).closingSoon90, true);
  assert.equal(loadFilters(fakeStorage({ [PREFS_KEY]: JSON.stringify({ closingSoon90: "yes" }) })).closingSoon90, undefined);
});

test("a throttled storage that throws on read returns null, not an exception", () => {
  const hostile = {
    getItem() {
      throw new Error("SecurityError");
    },
    setItem() {
      throw new Error("SecurityError");
    },
    removeItem() {
      throw new Error("SecurityError");
    },
  };
  assert.equal(loadFilters(hostile), null);
  saveFilters(hostile, { region: "UAE" });
  assert.equal(loadFilters(hostile), null);
  clearSavedFilters(hostile);
});

test("no storage at all is a no-op", () => {
  assert.equal(loadFilters(null), null);
  saveFilters(null, { region: "UAE" });
  clearSavedFilters(null);
});

test("clearing removes the remembered set", () => {
  const storage = fakeStorage();
  saveFilters(storage, { region: "Qatar" });
  clearSavedFilters(storage);
  assert.equal(loadFilters(storage), null);
});
