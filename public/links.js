// One path for every GrantScout link that leaves the site.
//
// Opening a grant in a new tab without rel="noopener" hands the grant page a
// window.opener handle, which lets it silently redirect our tab (tabnabbing).
// Keep target and rel together here: the build fails if "_blank" appears
// anywhere else under public/ (see tests/test_links.py).

/**
 * Mark an anchor so it opens in a new, isolated tab.
 * @param {HTMLAnchorElement} anchor
 * @returns {HTMLAnchorElement} the same anchor, for chaining
 */
export function openInNewTab(anchor) {
  anchor.target = "_blank";
  anchor.rel = "noopener";
  return anchor;
}

/**
 * Build the ?grant= query string that deep-links one grant card in the
 * GrantScout results view. The grant id is percent-encoded (ids may carry
 * dots and dashes); empty or non-string ids produce "" so callers can skip
 * the param instead of building a link to nothing.
 * @param {unknown} grantId
 * @returns {string} "?grant=<id>" or "" when no valid id was given
 */
export function grantShareQuery(grantId) {
  if (typeof grantId !== "string") return "";
  const id = grantId.trim();
  if (!id) return "";
  return `?grant=${encodeURIComponent(id)}`;
}

/**
 * Return a grant URL only when it is a safe absolute https link.
 *
 * Grant data is validated to start with https:// at build time
 * (scripts/validate.py), but the renderer must not trust that blindly:
 * a javascript:, data:, vbscript:, protocol-relative, or
 * whitespace/control-prefixed URL would run (or mislead) on click.
 * A URL carrying userinfo (https://trusted.example@evil.example/) is
 * rejected too: the visible host is a decoy and the real host differs.
 * Anything unsafe becomes "#" — fail closed, never executable.
 * @param {unknown} url
 * @returns {string} the trimmed https URL, or "#"
 */
export function safeGrantUrl(url) {
  if (typeof url !== "string") return "#";
  const trimmed = url.trim();
  // Same shape validate.py enforces at build time: https:// + a host.
  if (!/^https:\/\/[^\s/]/i.test(trimmed)) return "#";
  // Browsers strip leading C0 controls/spaces and embedded tab/newline
  // before resolving the scheme, so reject them anywhere up front.
  if (/[\u0000-\u0020\u007f]/.test(trimmed.replace(/^https:\/\//i, ""))) return "#";
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    return "#";
  }
  return parsed.protocol === "https:" && parsed.hostname && !parsed.username && !parsed.password ? trimmed : "#";
}