import assert from "node:assert/strict";
import test from "node:test";
import { watchFocusTarget } from "../public/watchfocus.js";

test("watchFocusTarget: surviving card re-focuses its Watch button", () => {
  assert.deepEqual(watchFocusTarget(["a", "b", "c"], "b"), { kind: "watch", grantId: "b" });
});

test("watchFocusTarget: filtered-out card lands on the Watched-only toggle", () => {
  assert.deepEqual(watchFocusTarget(["a", "c"], "b"), { kind: "watched-toggle" });
  assert.deepEqual(watchFocusTarget([], "a"), { kind: "watched-toggle" });
});

test("watchFocusTarget: no click recorded stays put", () => {
  assert.deepEqual(watchFocusTarget(["a"], null), { kind: "none" });
  assert.deepEqual(watchFocusTarget(["a"], ""), { kind: "none" });
  assert.deepEqual(watchFocusTarget(null, null), { kind: "none" });
});
