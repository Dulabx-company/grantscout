import { test } from "node:test";
import assert from "node:assert/strict";
import { daysLeft } from "../public/daysleft.js";

// Use a fixed reference date for deterministic tests.
const ORIG_DATE = Date;

function withFixedDate(futureDateStr, fn) {
  const [y, m, d] = futureDateStr.split("-").map(Number);
  const fakeNow = new Date(Date.UTC(y, m - 1, d, 0, 0, 0));
  globalThis.Date = class extends ORIG_DATE {
    constructor(...args) {
      if (args.length === 0) super(fakeNow.getTime());
      else super(...args);
    }
    static now() { return fakeNow.getTime(); }
    static UTC(...a) { return ORIG_DATE.UTC(...a); }
    static parse(s) { return ORIG_DATE.parse(s); }
  };
  try { return fn(); } finally { globalThis.Date = ORIG_DATE; }
}

test("daysLeft returns null for rolling deadlines", () => {
  assert.equal(daysLeft("rolling"), null);
});

test("daysLeft reports closed when deadline is in the past", () => {
  withFixedDate("2025-06-01", () => {
    const r = daysLeft("2025-01-15");
    assert.ok(r);
    assert.equal(r.cls, "closed");
    assert.equal(r.text, "Closed");
  });
});

test("daysLeft reports closes today on exact match", () => {
  withFixedDate("2026-12-15", () => {
    const r = daysLeft("2026-12-15");
    assert.ok(r);
    assert.equal(r.cls, "critical");
    assert.equal(r.text, "Closes today");
  });
});

test("daysLeft shows day count and critical for ≤7 days", () => {
  withFixedDate("2026-12-15", () => {
    const r3 = daysLeft("2026-12-18");
    assert.ok(r3);
    assert.equal(r3.cls, "critical");
    assert.equal(r3.text, "3 days left");

    const r7 = daysLeft("2026-12-22");
    assert.ok(r7);
    assert.equal(r7.cls, "critical");
    assert.equal(r7.text, "7 days left");
  });
});

test("daysLeft shows urgent for 8–30 days", () => {
  withFixedDate("2026-12-15", () => {
    const r8 = daysLeft("2026-12-23");
    assert.ok(r8);
    assert.equal(r8.cls, "urgent");
    assert.equal(r8.text, "8 days left");

    const r30 = daysLeft("2027-01-14");
    assert.ok(r30);
    assert.equal(r30.cls, "urgent");
    assert.equal(r30.text, "30 days left");
  });
});

test("daysLeft shows plain text for >30 days", () => {
  withFixedDate("2026-12-15", () => {
    const r = daysLeft("2027-03-01");
    assert.ok(r);
    assert.equal(r.cls, "");
    assert.equal(r.text, "76 days left");
  });
});

test("daysLeft handles single day correctly", () => {
  withFixedDate("2026-12-15", () => {
    const r = daysLeft("2026-12-16");
    assert.ok(r);
    assert.equal(r.cls, "critical");
    assert.equal(r.text, "1 day left");
  });
});

test("daysLeft fails closed (null) on missing, malformed or impossible dates", () => {
  assert.equal(daysLeft(undefined), null);
  assert.equal(daysLeft(null), null);
  assert.equal(daysLeft(""), null);
  assert.equal(daysLeft("next Friday"), null);
  assert.equal(daysLeft("2026-02-30"), null);
  assert.equal(daysLeft("2026-13-01"), null);
  assert.equal(daysLeft("2026-12-18 "), null);
  assert.equal(daysLeft("2026-12-15T00:00:00Z"), null);
});

test("daysLeft counts UTC calendar days, not local-midnight days", () => {
  // Clock reads 02:00 UTC = 05:00 local for a Gulf user (UTC+3). A
  // local-midnight implementation rolls "today" back a day whenever the
  // local timezone is ahead of UTC, so the badge would say "1 day left"
  // on the actual closing day.
  const fakeNow = new ORIG_DATE(ORIG_DATE.UTC(2026, 11, 15, 2, 0, 0));
  globalThis.Date = class extends ORIG_DATE {
    constructor(...args) {
      if (args.length === 0) super(fakeNow.getTime());
      else super(...args);
    }
    static now() { return fakeNow.getTime(); }
    static UTC(...a) { return ORIG_DATE.UTC(...a); }
    static parse(s) { return ORIG_DATE.parse(s); }
  };
  try {
    assert.equal(daysLeft("2026-12-15").text, "Closes today");
    assert.equal(daysLeft("2026-12-18").text, "3 days left");
  } finally {
    globalThis.Date = ORIG_DATE;
  }
});

