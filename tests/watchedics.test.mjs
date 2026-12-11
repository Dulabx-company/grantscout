import { test } from "node:test";
import assert from "node:assert/strict";
import { watchedIcs, watchedIcsCount, icsDate, icsFold, icsEscape } from "../public/watchedics.js";

const grants = [
  { id: "a", title: "Alpha Research Fund", funder: "Acme Foundation", region: "EU", deadline: "2027-06-01", url: "https://example.com/a" },
  { id: "b", title: "Beta Innovation Grant", funder: "Gulf Trust", region: "UAE", deadline: "rolling", url: "https://example.com/b" },
  { id: "c", title: "Gamma Health Programme", funder: "Qatar Fund", region: "Qatar", deadline: "2027-01-15", url: "https://example.com/c" },
  { id: "d", title: "Delta", funder: "F", region: "GCC", deadline: "", url: "https://example.com/d" },
];

test("icsDate: dated deadlines map to YYYYMMDD, fake dates fail closed", () => {
  assert.equal(icsDate("2027-06-01"), "20270601");
  assert.equal(icsDate("2027-02-28"), "20270228");
  assert.equal(icsDate("rolling"), null);
  assert.equal(icsDate(""), null);
  assert.equal(icsDate(undefined), null);
  // 2027 is not a leap year: Feb 30 rolls to Mar 2 and round-trips wrong.
  assert.equal(icsDate("2027-02-30"), null);
  assert.equal(icsDate("2027-13-01"), null);
});

test("icsEscape: backslash, semicolon, comma and newlines are escaped", () => {
  assert.equal(icsEscape("a;b"), "a\\;b");
  assert.equal(icsEscape("a,b"), "a\\,b");
  assert.equal(icsEscape("a\\b"), "a\\\\b");
  assert.equal(icsEscape("line1\nline2"), "line1\\nline2");
  assert.equal(icsEscape("line1\r\nline2"), "line1\\nline2");
});

test("icsFold: short lines pass through, long lines fold at 75/74 octets", () => {
  assert.equal(icsFold("SUMMARY:short"), "SUMMARY:short");
  const folded = icsFold(`SUMMARY:${"x".repeat(100)}`);
  const physical = folded.split("\r\n");
  // first physical line <= 75 octets, each continuation starts with a space
  // and its payload is <= 74 octets; unfolding reconstructs the original.
  assert.ok(Buffer.byteLength(physical[0], "utf8") <= 75);
  for (const cont of physical.slice(1)) {
    assert.ok(cont.startsWith(" "));
    assert.ok(Buffer.byteLength(cont, "utf8") <= 75);
  }
  assert.equal(folded.replace(/\r\n /g, ""), `SUMMARY:${"x".repeat(100)}`);
});

test("watchedIcs: one all-day VEVENT per dated watched grant, soonest first", () => {
  const ics = watchedIcs(grants, new Set(["a", "b", "c", "d"]));
  const events = ics.match(/BEGIN:VEVENT/g) || [];
  assert.equal(events.length, 2); // rolling and undated grants get no event
  const dates = [...ics.matchAll(/DTSTART;VALUE=DATE:(\d{8})/g)].map((m) => m[1]);
  assert.deepEqual(dates, ["20270115", "20270601"]);
  assert.ok(ics.includes("SUMMARY:Gamma Health Programme"));
  assert.ok(ics.includes("SUMMARY:Alpha Research Fund"));
  assert.ok(ics.includes("UID:c@grantscout.dulabx"));
  // rolling watched grant is in the watchlist but never gains a fake date
  assert.ok(!ics.includes("UID:b@grantscout.dulabx"));
  assert.ok(ics.startsWith("BEGIN:VCALENDAR\r\n"));
  assert.ok(ics.endsWith("END:VCALENDAR\r\n"));
  // CRLF line endings throughout: no bare LF after stripping CRLF pairs
  assert.ok(!ics.replace(/\r\n/g, "").includes("\n"));
});

test("watchedIcs: empty or invalid watchlist is a header-only calendar, never throws", () => {
  for (const w of [new Set(), null, undefined, [], "nope", 42]) {
    const ics = watchedIcs(grants, w);
    const events = ics.match(/BEGIN:VEVENT/g) || [];
    assert.equal(events.length, 0);
    assert.ok(ics.startsWith("BEGIN:VCALENDAR"));
    assert.ok(ics.includes("END:VCALENDAR"));
  }
  assert.equal(watchedIcs(null, new Set(["a"])), watchedIcs([], new Set(["a"])));
});

test("watchedIcs: ids that match no grant stay out", () => {
  const ics = watchedIcs(grants, new Set(["nope", ""]));
  assert.equal((ics.match(/BEGIN:VEVENT/g) || []).length, 0);
});

test("watchedIcsCount: only dated watched grants count", () => {
  assert.equal(watchedIcsCount(grants, new Set(["a", "b", "c", "d"])), 2);
  assert.equal(watchedIcsCount(grants, new Set()), 0);
  assert.equal(watchedIcsCount(grants, null), 0);
  assert.equal(watchedIcsCount(null, new Set(["a"])), 0);
});

test("watchedIcs: every physical line is <= 75 octets (fold guarantee)", () => {
  const long = [{
    id: "long",
    title: "A".repeat(200),
    funder: "B".repeat(100),
    region: "C",
    deadline: "2027-01-01",
    url: `https://example.com/?q=${"z".repeat(200)}`,
  }];
  const ics = watchedIcs(long, new Set(["long"]));
  for (const line of ics.split("\r\n")) {
    assert.ok(Buffer.byteLength(line, "utf8") <= 75, `line too long: ${Buffer.byteLength(line, "utf8")}`);
  }
});

test("watchedIcs: special characters in title are ICS-escaped in event fields", () => {
  const evil = [{
    id: "x",
    title: "Evil; Fund, R&D",
    funder: "Mallory",
    region: "EU",
    deadline: "2027-01-01",
    url: "https://example.com/evil",
  }];
  const ics = watchedIcs(evil, new Set(["x"]));
  // semicolon and comma are escaped inside the SUMMARY value
  assert.ok(ics.includes("SUMMARY:Evil\\; Fund\\, R&D"));
  // and the escaped text never leaks as a raw ICS structural separator
  assert.ok(!ics.includes("SUMMARY:Evil;"));
});

test("icsEscape: backslash is doubled first, then separators escape against it", () => {
  assert.equal(icsEscape("a\\b;c"), "a\\\\b\\;c");
});
