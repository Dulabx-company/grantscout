import { test } from "node:test";
import assert from "node:assert/strict";
import { watchedGrants, shortlistMarkdown, MAX_SHORTLIST } from "../public/shortlist.js";

const grants = [
  { id: "a", title: "Alpha Research Fund", funder: "Acme Foundation", region: "EU", deadline: "2027-06-01", url: "https://example.com/a" },
  { id: "b", title: "Beta Innovation Grant", funder: "Gulf Trust", region: "UAE", deadline: "rolling", url: "https://example.com/b" },
  { id: "c", title: "Gamma Health Programme", funder: "Qatar Fund", region: "Qatar", deadline: "2027-01-15", url: "https://example.com/c" },
];

test("watchedGrants: only watched ids, soonest deadline first, rolling last", () => {
  assert.deepEqual(watchedGrants(grants, new Set(["a", "b", "c"])).map((g) => g.id), ["c", "a", "b"]);
  assert.deepEqual(watchedGrants(grants, new Set(["b"])).map((g) => g.id), ["b"]);
});

test("watchedGrants/shortlistMarkdown: empty or invalid watchlist is empty, never throws", () => {
  assert.deepEqual(watchedGrants(grants, new Set()), []);
  assert.deepEqual(watchedGrants(grants, null), []);
  assert.deepEqual(watchedGrants(null, new Set(["a"])), []);
  assert.equal(shortlistMarkdown(grants, new Set()), "");
  assert.equal(shortlistMarkdown(grants, null), "");
  assert.equal(shortlistMarkdown(null, new Set(["a"])), "");
  // ids that match nothing in grants.json stay out
  assert.equal(shortlistMarkdown(grants, new Set(["nope"])), "");
});

test("shortlistMarkdown: carries title, funder, deadline and the official link", () => {
  const md = shortlistMarkdown(grants, new Set(["a", "c"]));
  assert.equal(
    md,
    [
      "- [Gamma Health Programme](https://example.com/c) — Qatar Fund — deadline: 2027-01-15",
      "- [Alpha Research Fund](https://example.com/a) — Acme Foundation — deadline: 2027-06-01",
    ].join("\n"),
  );
});

test("shortlistMarkdown: rolling deadlines are listed without inventing a date", () => {
  const md = shortlistMarkdown(grants, new Set(["b"]));
  assert.equal(md, "- [Beta Innovation Grant](https://example.com/b) — Gulf Trust — deadline: rolling");
});

test("shortlistMarkdown: an unsafe grant url degrades to a plain title, never a live link", () => {
  const evil = [{ id: "x", title: "Sneaky", funder: "Mallory", region: "EU", deadline: "2027-01-01", url: "javascript:alert(1)" }];
  const md = shortlistMarkdown(evil, new Set(["x"]));
  assert.equal(md, "- Sneaky — Mallory — deadline: 2027-01-01");
  assert.ok(!md.includes("javascript:"));
});

test("shortlistMarkdown: markdown metacharacters in title/funder cannot inject links or new lines", () => {
  const evil = [{
    id: "x",
    title: "Evil ](https://bad.example/phish) [click](https://bad.example) `code` # Heading\n- injected item",
    funder: "Mallory | *star* <script>",
    region: "EU",
    deadline: "2027-01-01] (https://bad.example)",
    url: "https://example.com/safe)",
  }];
  const md = shortlistMarkdown(evil, new Set(["x"]));
  assert.equal(md.split("\n").length, 1);
  // the only live link is the official one, with its stray ")" percent-escaped
  assert.ok(md.includes("[Evil \\]\\(https://bad.example/phish\\) \\[click\\]\\(https://bad.example\\) \\`code\\` \\# Heading - injected item](https://example.com/safe%29)"));
  assert.ok(md.includes("Mallory \\| \\*star\\* \\<script\\>"));
  assert.ok(md.includes("deadline: 2027-01-01\\] \\(https://bad.example\\)"));
  assert.ok(!md.includes("](https://bad.example/phish)"));
  assert.ok(!md.includes("\n- injected"));
});

test("shortlistMarkdown: plain titles, funders and deadlines stay readable (no noisy escapes)", () => {
  const plain = [{ id: "x", title: "R&D Fund 2027!", funder: "Acme + Co.", region: "EU", deadline: "2027-06-01", url: "https://example.com/a" }];
  assert.equal(
    shortlistMarkdown(plain, new Set(["x"])),
    "- [R&D Fund 2027!](https://example.com/a) — Acme + Co. — deadline: 2027-06-01",
  );
});

test("shortlistMarkdown: caps at MAX_SHORTLIST and says so instead of truncating silently", () => {
  const many = Array.from({ length: MAX_SHORTLIST + 3 }, (_, i) => ({
    id: `g${i}`,
    title: `Grant ${i}`,
    funder: "Funder",
    region: "EU",
    deadline: "2027-01-01",
    url: `https://example.com/${i}`,
  }));
  const watched = new Set(many.map((g) => g.id));
  const md = shortlistMarkdown(many, watched);
  const lines = md.split("\n");
  assert.equal(lines.length, MAX_SHORTLIST + 1);
  assert.ok(lines[MAX_SHORTLIST].includes("…and 3 more"));
  // exactly at the cap there is no truncation note
  const atCap = shortlistMarkdown(many.slice(0, MAX_SHORTLIST), new Set(many.slice(0, MAX_SHORTLIST).map((g) => g.id)));
  assert.equal(atCap.split("\n").length, MAX_SHORTLIST);
});
