import { test } from "node:test";
import assert from "node:assert/strict";
import { thinRegions } from "../public/filter.js";

const sample = [
  { id: "1", region: "Croatia" },
  { id: "2", region: "Croatia" },
  { id: "3", region: "Lithuania" },
  { id: "4", region: "Slovakia" },
  { id: "5", region: "Slovenia" },
  { id: "6", region: "Slovenia" },
  { id: "7", region: "Slovenia" },
  { id: "8", region: "EU" },
];

test("thinRegions returns smallest counts first, ties A-Z", () => {
  assert.deepEqual(thinRegions(sample, 4), [
    { region: "EU", count: 1 },
    { region: "Lithuania", count: 1 },
    { region: "Slovakia", count: 1 },
    { region: "Croatia", count: 2 },
  ]);
});

test("thinRegions skips missing region and respects limit 0", () => {
  assert.deepEqual(thinRegions(null, 4), []);
  assert.deepEqual(thinRegions([{ id: "x" }], 4), []);
  assert.deepEqual(thinRegions(sample, 0), []);
});
