import { test } from "node:test";
import assert from "node:assert/strict";
import { openInNewTab } from "../public/links.js";

// links.js is the only place allowed to pair target with "_blank"; the python
// test tests/test_links.py greps public/ and fails the build on any other one.

test("openInNewTab opens in a new tab", () => {
  const a = openInNewTab({});
  assert.equal(a.target, "_blank");
});

test("openInNewTab sets rel=noopener so the grant page gets no window.opener", () => {
  const a = openInNewTab({});
  assert.ok(a.rel);
  assert.ok(String(a.rel).split(/\s+/).includes("noopener"));
});

test("openInNewTab returns the same anchor and keeps other attributes", () => {
  const original = { href: "https://example.org/grant", textContent: "Grant" };
  const a = openInNewTab(original);
  assert.equal(a, original);
  assert.equal(a.href, "https://example.org/grant");
  assert.equal(a.textContent, "Grant");
});

test("openInNewTab overwrites an unsafe rel", () => {
  const a = openInNewTab({ rel: "nofollow" });
  assert.ok(String(a.rel).split(/\s+/).includes("noopener"));
});
