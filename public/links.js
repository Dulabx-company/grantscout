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