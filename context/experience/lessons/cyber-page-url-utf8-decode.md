# Lesson: Cyber Page `?data=` URL Encoding Must Mirror `decodeURIComponent`

## Context
Both `web/cyber_page.html` and `apps/cyber-page/src/App.tsx` serialize customizable card state (`title`, `message`, `from`, `CyberRain` settings — containing Spanish accents like `ñ`, `á`, `é`, `í`, `ó`, `ú`) into a shareable `?data=...` query parameter using:

```js
const encoded = btoa(encodeURIComponent(JSON.stringify(state)));
```

## Root Cause
`apps/cyber-page/src/App.tsx` originally decoded the parameter with `JSON.parse(atob(data))` without calling `decodeURIComponent(...)`, causing every shared link to fail with a `SyntaxError` because `atob(data)` produced percent-encoded text (`%7B%22title%22...`).

## Verified Fix
Always decode with `decodeURIComponent(atob(data))` (keeping a fallback to raw `atob(data)` for legacy links):

```js
const raw = atob(data);
let parsed;
try {
  parsed = JSON.parse(decodeURIComponent(raw));
} catch {
  parsed = JSON.parse(raw);
}
```

## Where Applied
- `web/cyber_page.html`
- `apps/cyber-page/src/App.tsx`
