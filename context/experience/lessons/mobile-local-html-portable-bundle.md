# Lesson: Mobile Local HTML (`content://` / `file://`) Requires a Single-File Portable Bundle

## Context
Opening `index.html` directly on Android/iOS phones (from Files, WhatsApp, Telegram, or local storage) renders the gallery UI because its styles and script are inline, but tapping any scene card (`href="web/<scene>.html"`) fails with **"Archivo no encontrado"** (`ERR_FILE_NOT_FOUND`). Android opens local documents through isolated `content://` URIs that cannot resolve sibling relative HTML/CSS/JS paths even when the `web/` folder exists alongside `index.html`.

## Verified Solution
1. **Single-File Portable Bundler (`scripts/build_portable.py` → `love_offline.html`):**
   - Extracts all 14 `web/*.html` scenes referenced in `index.html`, deduplicates `web/shared/scene-ui.css` and `web/shared/scene-ui.js` once into a strict RFC 8259 JSON payload (`</` and `<!--` escaped as `\u003c/` and `\u003c!--`), and rewrites card `href`s to `#scene-<slug>` with `data-scene="web/<scene>.html"`.
   - Opens each scene on tap inside a fullscreen `<iframe srcdoc="...">` overlay (with `Blob` URL fallback) hydrated on demand via safe replacer callbacks (`() => ...`), locking background scroll and integrating mobile Back navigation via `history.pushState`/`popstate` (with a 250 ms WebView fallback timer).
2. **Embedded Bridge in `web/shared/scene-ui.js`:**
   - When loaded with `data-embedded="true"` and `data-scene-file="<name>.html"`, `← Galería` and `Esc` send `window.parent.postMessage({ type: "love:close-scene" }, "*")`, while `Descargar` posts `{ type: "love:download-scene", file }` so the top-level document downloads a standalone scene HTML (`data-standalone="true"`) cleanly even inside mobile WebViews.
