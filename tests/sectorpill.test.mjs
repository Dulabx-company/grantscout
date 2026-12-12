import { test } from "node:test";
import assert from "node:assert/strict";
import { pillPressed, toggleSector, pillFocusTarget } from "../public/sectorpill.js";

test("pillPressed mirrors the selected-sectors list", () => {
  assert.equal(pillPressed(["health", "ai"], "health"), true);
  assert.equal(pillPressed(["health"], "ai"), false);
  assert.equal(pillPressed([], "health"), false);
  assert.equal(pillPressed(null, "health"), false);
  assert.equal(pillPressed(undefined, "health"), false);
});

test("toggleSector adds a new sector and removes an active one", () => {
  assert.deepEqual(toggleSector([], "health"), ["health"]);
  assert.deepEqual(toggleSector(["ai"], "health"), ["ai", "health"]);
  assert.deepEqual(toggleSector(["ai", "health"], "health"), ["ai"]);
  assert.deepEqual(toggleSector(["health"], "health"), []);
  assert.deepEqual(toggleSector(null, "health"), ["health"]);
});

test("toggleSector round-trips back to the start", () => {
  const start = ["ai"];
  assert.deepEqual(toggleSector(toggleSector(start, "health"), "health"), start);
});

test("pillFocusTarget refocuses the same pill when its card survives", () => {
  const pills = [
    { grantId: "g1", sector: "health" },
    { grantId: "g1", sector: "ai" },
    { grantId: "g2", sector: "health" },
  ];
  assert.deepEqual(pillFocusTarget(pills, { grantId: "g1", sector: "ai" }), {
    kind: "pill",
    grantId: "g1",
    sector: "ai",
  });
});

test("pillFocusTarget falls back to the sector select when the card is gone", () => {
  const pills = [{ grantId: "g2", sector: "health" }];
  assert.deepEqual(pillFocusTarget(pills, { grantId: "g1", sector: "health" }), {
    kind: "sector-select",
  });
  assert.deepEqual(pillFocusTarget([], { grantId: "g1", sector: "health" }), {
    kind: "sector-select",
  });
});

test("pillFocusTarget does nothing without a recorded click", () => {
  assert.deepEqual(pillFocusTarget([{ grantId: "g1", sector: "ai" }], null), {
    kind: "none",
  });
  assert.deepEqual(pillFocusTarget(null, null), { kind: "none" });
});
