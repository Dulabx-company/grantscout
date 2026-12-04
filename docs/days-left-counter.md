# GrantScout — days-left counter

Each grant card now shows a computed "X days left" badge next to the deadline date:

- **≤7 days** → red `critical` badge (e.g. "3 days left")
- **8–30 days** → amber `urgent` badge (e.g. "22 days left")  
- **>30 days** → plain muted text (e.g. "76 days left")
- **Past deadline** → grey `closed` badge ("Closed")
- **Rolling** → no badge shown

Colors match the existing urgency badge palette for visual consistency.

## Files changed

- `public/daysleft.js` — pure function, exports `daysLeft(deadline)` returning `{text, cls}` or null
- `public/app.js` — imports and renders the badge in the grant meta line
- `public/index.html` — adds CSS rules and loads daysleft.js before app.js
- `tests/daysleft.test.mjs` — 7 deterministic tests using a fixed fake Date

All existing filter/sort tests continue to pass.
