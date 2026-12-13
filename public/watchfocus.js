// Pure focus helper for the Watch toggle on each grant card. No DOM:
// app.js feeds in the list of grant ids it just rendered, this module
// decides where focus goes after a Watch click re-render.

export function watchFocusTarget(visibleGrantIds, clickedGrantId) {
  if (!clickedGrantId) return { kind: "none" };
  const hit = (visibleGrantIds || []).find((id) => id === clickedGrantId);
  return hit
    ? { kind: "watch", grantId: hit }
    : { kind: "watched-toggle" };
}
