import { test } from "node:test";
import assert from "node:assert/strict";
import { openInNewTab, safeGrantUrl, grantShareQuery } from "../public/links.js";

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

// safeGrantUrl: grant records carry a URL that becomes an anchor href.
// Only an absolute https link may pass; anything executable, relative,
// or padded with control characters must fail closed to "#".

test("safeGrantUrl passes a normal https grant link through", () => {
  assert.equal(
    safeGrantUrl("https://www.misa.gov.sa/en/grant?id=1"),
    "https://www.misa.gov.sa/en/grant?id=1",
  );
  assert.equal(safeGrantUrl("  https://example.org/a  "), "https://example.org/a");
  assert.equal(safeGrantUrl("HTTPS://EXAMPLE.ORG/A"), "HTTPS://EXAMPLE.ORG/A");
});

test("safeGrantUrl blocks script-bearing and non-https schemes", () => {
  for (const bad of [
    "javascript:alert(1)",
    "JaVaScRiPt:alert(1)",
    "data:text/html,<script>alert(1)</script>",
    "vbscript:msgbox(1)",
    "file:///etc/passwd",
    "http://example.org/grant",
    "//evil.example/grant",
    "/relative/path",
    "example.org/grant",
    "",
  ]) {
    assert.equal(safeGrantUrl(bad), "#", bad);
  }
});

test("safeGrantUrl blocks control-char and whitespace smuggling", () => {
  for (const bad of [
    "\tjavascript:alert(1)",
    "https://exa\tmple.org/grant",
    "https://example.org/a b",
    "https://exa mple.org/grant",
    " https://example.org/\u0001x",
  ]) {
    assert.equal(safeGrantUrl(bad), "#", JSON.stringify(bad));
  }
  // Leading whitespace is trimmed away before the scheme check, so a
  // padded https link comes out clean — never executable either way.
  assert.equal(safeGrantUrl("\nhttps://example.org/grant"), "https://example.org/grant");
});

test("safeGrantUrl fails closed on non-strings and host-less URLs", () => {
  for (const bad of [undefined, null, 42, {}, [], "https://", "https:///path"]) {
    assert.equal(safeGrantUrl(bad), "#", String(bad));
  }
});

test("safeGrantUrl rejects userinfo URLs that hide the real host", () => {
  for (const bad of [
    "https://www.misa.gov.sa@evil.example/grant",
    "https://user@evil.example/grant",
    "https://user:pass@evil.example/grant",
    "https://:pass@evil.example/grant",
    "https://user:@evil.example/grant",
  ]) {
    assert.equal(safeGrantUrl(bad), "#", bad);
  }
  // An @ in the path or query is data, not authority userinfo: still passes.
  assert.equal(
    safeGrantUrl("https://example.org/grant?contact=a@b.example"),
    "https://example.org/grant?contact=a@b.example",
  );
});

// grantShareQuery: the ?grant=<id> deep-link builder for per-card
// "Share grant" buttons and ?grant= links. Ids may carry dots and dashes;
// anything unsafe must be percent-encoded, and a missing id must not build
// a link to nothing.

test("grantShareQuery builds a ?grant= param for a plain id", () => {
  assert.equal(grantShareQuery("eu-horizon-raise-2027-01-01"), "?grant=eu-horizon-raise-2027-01-01");
});

test("grantShareQuery keeps dots and dashes, percent-encodes reserved characters", () => {
  assert.equal(grantShareQuery("sk-sba-grant-2026"), "?grant=sk-sba-grant-2026");
  assert.equal(grantShareQuery("a b+c=d"), "?grant=a%20b%2Bc%3Dd");
});

test("grantShareQuery trims surrounding whitespace", () => {
  assert.equal(grantShareQuery("  x.y  "), "?grant=x.y");
});

test("grantShareQuery fails closed on empty or non-string ids", () => {
  for (const bad of ["", "   ", null, undefined, 42, {}, []]) {
    assert.equal(grantShareQuery(bad), "", String(bad));
  }
});
