import { test } from "node:test";
import assert from "node:assert/strict";
import { watchBadge } from "../public/watchbadge.js";

// Fixed clock: 2026-12-15T00:00:00Z, so "today" is deterministic.
const NOW = new Date(Date.UTC(2026, 11, 15, 0, 0, 0));

function badge(deadline, now = NOW) {
  return watchBadge({ id: "x", deadline }, now);
}

test("watchBadge: future deadline reads 'Closes in Nd'", () => {
  assert.deepEqual(badge("2026-12-18"), { text: "Closes in 3d", cls: "critical", days: 3 });
  assert.deepEqual(badge("2026-12-16"), { text: "Closes in 1d", cls: "critical", days: 1 });
  assert.deepEqual(badge("2027-01-14"), { text: "Closes in 30d", cls: "urgent", days: 30 });
  assert.deepEqual(badge("2027-03-01"), { text: "Closes in 76d", cls: "", days: 76 });
});

test("watchBadge: closing today is Closes in 0d", () => {
  assert.deepEqual(badge("2026-12-15"), { text: "Closes in 0d", cls: "critical", days: 0 });
});

test("watchBadge: past deadline reads Closed", () => {
  assert.deepEqual(badge("2026-12-14"), { text: "Closed", cls: "closed", days: -1 });
  assert.deepEqual(badge("2025-01-15"), { text: "Closed", cls: "closed", days: -699 });
});

test("watchBadge: urgency bands match the list badge (<=7 critical, <=30 urgent)", () => {
  assert.equal(badge("2026-12-22").cls, "critical"); // 7d
  assert.equal(badge("2026-12-23").cls, "urgent"); // 8d
  assert.equal(badge("2027-01-14").cls, "urgent"); // 30d
  assert.equal(badge("2027-01-15").cls, ""); // 31d
});

test("watchBadge: missing or empty deadline fails closed (null)", () => {
  assert.equal(badge(undefined), null);
  assert.equal(badge(null), null);
  assert.equal(badge(""), null);
  assert.equal(badge(20261215), null);
  assert.equal(watchBadge({}, NOW), null);
  assert.equal(watchBadge(null, NOW), null);
  assert.equal(watchBadge(undefined, NOW), null);
});

test("watchBadge: rolling deadline fails closed (null)", () => {
  assert.equal(badge("rolling"), null);
  assert.equal(badge("Rolling"), null);
});

test("watchBadge: malformed deadlines fail closed (null)", () => {
  assert.equal(badge("next Friday"), null);
  assert.equal(badge("2026-12-15T00:00:00Z"), null);
  assert.equal(badge("2026-2-5"), null);
  assert.equal(badge("15/12/2026"), null);
  assert.equal(badge(" 2026-12-18"), null);
  assert.equal(badge("2026-12-18 "), null);
});

test("watchBadge: impossible calendar dates fail closed (null)", () => {
  assert.equal(badge("2026-02-30"), null);
  assert.equal(badge("2026-13-01"), null);
  assert.equal(badge("2026-00-10"), null);
  assert.equal(badge("2026-12-32"), null);
});

test("watchBadge: UTC calendar days, not local days (Gulf UTC+3 late night)", () => {
  // 2026-12-15T23:30Z is already 2026-12-16 in UTC+3; a local-day badge
  // would lose a day. UTC math keeps "today" = Dec 15.
  const lateNow = new Date(Date.UTC(2026, 11, 15, 23, 30, 0));
  assert.deepEqual(badge("2026-12-15", lateNow), { text: "Closes in 0d", cls: "critical", days: 0 });
  assert.deepEqual(badge("2026-12-18", lateNow), { text: "Closes in 3d", cls: "critical", days: 3 });
});

test("watchBadge: leap day is a real date in a leap year", () => {
  assert.deepEqual(badge("2028-02-29"), { text: "Closes in 441d", cls: "", days: 441 });
  assert.equal(badge("2026-02-29"), null);
});
