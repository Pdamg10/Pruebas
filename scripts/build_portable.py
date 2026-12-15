#!/usr/bin/env python3
"""Build a single self-contained offline HTML gallery (`love_offline.html`).

Bundles the multi-category Hub (`index.html` + `web/shared/gallery-{data,ui}.js`
+ `web/shared/gallery-ui.css`), all 22 `web/*.html` scenes, the shared
`web/shared/scene-ui.{css,js}` assets (deduplicated once), and any inline local
scene scripts (e.g. `web/assets/snowman_audio_data.js`) into one portable HTML
file that works directly on Android/iOS (`content://` / `file://`) with zero
external files or web server required.

Usage:
    .venv/bin/python scripts/build_portable.py
    .venv/bin/python scripts/build_portable.py --output love_offline.html
"""

from __future__ import annotations

import argparse
import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "love_offline.html"

GALLERY_HREF_RE = re.compile(r'href\s*:\s*["\'](web/[^"\']+\.html)["\']')
GALLERY_CSS_LINK_RE = re.compile(
    r'<link\b[^>]*href=["\']web/shared/gallery-ui\.css["\'][^>]*/?>',
    re.IGNORECASE,
)
GALLERY_DATA_SCRIPT_RE = re.compile(
    r'<script\b[^>]*src=["\']web/shared/gallery-data\.js["\'][^>]*>\s*</script>',
    re.IGNORECASE,
)
GALLERY_UI_SCRIPT_RE = re.compile(
    r'<script\b[^>]*src=["\']web/shared/gallery-ui\.js["\'][^>]*>\s*</script>',
    re.IGNORECASE,
)

SHARED_CSS_RE = re.compile(
    r'<link\b[^>]*href=["\']shared/scene-ui\.css["\'][^>]*/?>',
    re.IGNORECASE,
)
SHARED_JS_RE = re.compile(
    r'<script\b([^>]*?)src=["\']shared/scene-ui\.js["\']([^>]*?)>\s*</script>',
    re.IGNORECASE,
)
ASSET_SCRIPT_RE = re.compile(
    r'<script\b[^>]*src=["\'](assets/[^"\']+\.js)["\'][^>]*>\s*</script>',
    re.IGNORECASE,
)

CSS_TOKEN = "__LOVE_INLINE_SHARED_CSS__"
JS_TOKEN = "__LOVE_INLINE_SHARED_JS__"
ASSET_TOKEN_PREFIX = "__LOVE_INLINE_ASSET_JS__"


def safe_inline_script(js_source: str) -> str:
    """Escape closing script tags so inline <script> never terminates early."""
    return re.sub(r"</script>", r"<\/script>", js_source, flags=re.IGNORECASE)


def safe_json_for_script(data: object) -> str:
    """Serialize strict RFC 8259 JSON safely for direct embedding inside <script>."""
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return (
        raw.replace("</", r"\u003c/")
        .replace("<!--", r"\u003c!--")
        .replace("\u2028", r"\u2028")
        .replace("\u2029", r"\u2029")
    )


def prepare_scene_template(
    scene_path: Path,
    extra_scripts: dict[str, str],
) -> dict[str, str]:
    """Return a scene template with shared CSS/JS & asset JS replaced by dedup tokens."""
    source = scene_path.read_text(encoding="utf-8")
    filename = scene_path.name

    source, css_count = SHARED_CSS_RE.subn(CSS_TOKEN, source)
    if css_count == 0:
        raise ValueError(f"No shared/scene-ui.css link found in {scene_path}")

    captured_attrs: list[str] = []

    def _replace_js(match: re.Match[str]) -> str:
        attrs_before = match.group(1).strip()
        attrs_after = match.group(2).strip()
        extra = " ".join(a for a in (attrs_before, attrs_after) if a)
        captured_attrs.append(extra)
        return JS_TOKEN

    source, js_count = SHARED_JS_RE.subn(_replace_js, source)
    if js_count == 0:
        raise ValueError(f"No shared/scene-ui.js script tag found in {scene_path}")

    def _replace_asset_js(match: re.Match[str]) -> str:
        rel_asset = match.group(1)
        asset_path = scene_path.parent / rel_asset
        if not asset_path.is_file():
            raise FileNotFoundError(f"Scene asset script not found: {asset_path}")
        if rel_asset not in extra_scripts:
            extra_scripts[rel_asset] = safe_inline_script(asset_path.read_text(encoding="utf-8"))
        return f"{ASSET_TOKEN_PREFIX}{rel_asset}__"

    source = ASSET_SCRIPT_RE.sub(_replace_asset_js, source)

    return {
        "file": filename,
        "attrs": captured_attrs[0],
        "html": source,
    }


VIEWER_CSS = """
            .love-viewer {
                position: fixed;
                inset: 0;
                width: 100%;
                height: 100%;
                height: 100dvh;
                z-index: 10000;
                background: #050508;
            }

            .love-viewer[hidden] {
                display: none;
            }

            .love-viewer iframe {
                width: 100%;
                height: 100%;
                border: 0;
                display: block;
                background: #050508;
            }
"""

VIEWER_HTML = """        <div id="love-viewer" class="love-viewer" hidden role="dialog" aria-modal="true" aria-label="Visor de escena interactiva">
            <iframe id="love-stage-frame" title="Escena interactiva" allowfullscreen></iframe>
        </div>
"""


def build_viewer_script(
    scenes_map: dict[str, dict[str, str]],
    shared_css: str,
    shared_js: str,
    extra_scripts: dict[str, str],
) -> str:
    payload_json = safe_json_for_script(
        {
            "css": shared_css,
            "js": safe_inline_script(shared_js),
            "extraScripts": extra_scripts,
            "scenes": scenes_map,
        }
    )
    return f"""        <script>
            (() => {{
                "use strict";
                const LOVE_BUNDLE = {payload_json};
                const viewer = document.getElementById("love-viewer");
                const frame = document.getElementById("love-stage-frame");

                let activeKey = null;
                let activeBlobUrl = null;
                let pushedSceneHistory = false;
                let closingFromPopstate = false;
                let popstateFallbackTimer = null;

                function escapeAttr(str) {{
                    return String(str).replace(/&/g, "&amp;").replace(/"/g, "&quot;");
                }}

                function hydrateScene(sceneKey, standalone = false) {{
                    const entry = LOVE_BUNDLE.scenes[sceneKey];
                    if (!entry) return null;
                    const modeAttr = standalone
                        ? 'data-standalone="true"'
                        : `data-embedded="true" data-scene-file="${{escapeAttr(entry.file)}}"`;
                    const extra = entry.attrs ? ` ${{entry.attrs}}` : "";
                    const cssTag = `<style>\\n${{LOVE_BUNDLE.css}}\\n</style>`;
                    const jsTag = `<script${{extra}} ${{modeAttr}}>\\n${{LOVE_BUNDLE.js}}\\n<\\/script>`;
                    let out = entry.html
                        .replace("{CSS_TOKEN}", () => cssTag)
                        .replace("{JS_TOKEN}", () => jsTag);
                    const extras = LOVE_BUNDLE.extraScripts || {{}};
                    Object.keys(extras).forEach((rel) => {{
                        const token = `{ASSET_TOKEN_PREFIX}${{rel}}__`;
                        if (out.includes(token)) {{
                            const tag = `<script>\\n${{extras[rel]}}\\n<\\/script>`;
                            out = out.replace(token, () => tag);
                        }}
                    }});
                    return out;
                }}

                function revokeBlob() {{
                    if (activeBlobUrl) {{
                        URL.revokeObjectURL(activeBlobUrl);
                        activeBlobUrl = null;
                    }}
                }}

                function triggerDownload(content, filename) {{
                    const blob = new Blob([content], {{ type: "text/html;charset=utf-8" }});
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = filename || "escena.html";
                    document.body.appendChild(a);
                    a.click();
                    a.remove();
                    setTimeout(() => URL.revokeObjectURL(url), 60000);
                }}

                function closeViewer(fromPopstate = false) {{
                    if (popstateFallbackTimer) {{
                        clearTimeout(popstateFallbackTimer);
                        popstateFallbackTimer = null;
                    }}
                    if (!activeKey) return;
                    if (!fromPopstate && pushedSceneHistory) {{
                        pushedSceneHistory = false;
                        closingFromPopstate = true;
                        popstateFallbackTimer = setTimeout(() => {{
                            popstateFallbackTimer = null;
                            if (closingFromPopstate) {{
                                closingFromPopstate = false;
                                closeViewer(true);
                            }}
                        }}, 250);
                        try {{
                            window.history.back();
                        }} catch {{
                            closingFromPopstate = false;
                            closeViewer(true);
                        }}
                        return;
                    }}
                    pushedSceneHistory = false;
                    activeKey = null;
                    viewer.hidden = true;
                    if ("srcdoc" in frame) {{
                        frame.removeAttribute("srcdoc");
                    }}
                    frame.src = "about:blank";
                    revokeBlob();
                    document.documentElement.style.overflow = "";
                    document.body.style.overflow = "";
                }}

                function openScene(sceneKey, title) {{
                    const htmlDoc = hydrateScene(sceneKey, false);
                    if (!htmlDoc) return;
                    activeKey = sceneKey;
                    revokeBlob();
                    frame.title = title || "Escena interactiva";
                    if ("srcdoc" in frame) {{
                        frame.srcdoc = htmlDoc;
                    }} else {{
                        const blob = new Blob([htmlDoc], {{ type: "text/html;charset=utf-8" }});
                        activeBlobUrl = URL.createObjectURL(blob);
                        frame.src = activeBlobUrl;
                    }}
                    viewer.hidden = false;
                    document.documentElement.style.overflow = "hidden";
                    document.body.style.overflow = "hidden";
                    try {{
                        const curPage = window.LoveGallery ? window.LoveGallery.getPage() : "hub";
                        window.history.pushState({{ loveOfflinePage: curPage, loveOfflineScene: sceneKey }}, "");
                        pushedSceneHistory = true;
                    }} catch {{
                        pushedSceneHistory = false;
                    }}
                }}

                function navigateCategory(targetPage, pushHist = true) {{
                    if (!window.LoveGallery) return;
                    const cur = window.LoveGallery.getPage();
                    if (cur === targetPage) return;
                    window.LoveGallery.setPage(targetPage, true);
                    if (pushHist) {{
                        try {{
                            window.history.pushState({{ loveOfflinePage: targetPage }}, "");
                        }} catch {{
                            // ignorar en orígenes restringidos
                        }}
                    }}
                }}

                // Delegación global de clicks: categorías (SPA instantánea) y escenas (visor fullscreen)
                document.addEventListener("click", (e) => {{
                    const targetEl = e.target && e.target.closest ? e.target.closest("a[data-page-target], a.card[data-scene]") : null;
                    if (!targetEl) return;
                    const pageTarget = targetEl.dataset.pageTarget;
                    if (pageTarget) {{
                        e.preventDefault();
                        navigateCategory(pageTarget, true);
                        return;
                    }}
                    const sceneKey = targetEl.dataset.scene;
                    if (sceneKey && LOVE_BUNDLE.scenes[sceneKey]) {{
                        e.preventDefault();
                        const heading = targetEl.querySelector("h2");
                        openScene(sceneKey, heading ? heading.textContent.trim() : sceneKey);
                    }}
                }});

                function triggerDataUrlDownload(dataUrl, filename) {{
                    const a = document.createElement("a");
                    a.href = dataUrl;
                    a.download = filename || "dedicatoria.png";
                    document.body.appendChild(a);
                    a.click();
                    a.remove();
                }}

                function triggerRawBlobDownload(blob, filename) {{
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = filename || "escena";
                    document.body.appendChild(a);
                    a.click();
                    a.remove();
                    setTimeout(() => URL.revokeObjectURL(url), 60000);
                }}

                window.addEventListener("message", (e) => {{
                    const data = e.data;
                    if (!data || typeof data !== "object") return;
                    if (data.type === "love:close-scene") {{
                        closeViewer(false);
                    }} else if (data.type === "love:download-scene" && activeKey && LOVE_BUNDLE.scenes[activeKey]) {{
                        const standalone = hydrateScene(activeKey, true);
                        const fallbackName = LOVE_BUNDLE.scenes[activeKey].file || "escena.html";
                        if (standalone) triggerDownload(standalone, data.file || fallbackName);
                    }} else if (data.type === "love:download-blob" && data.blob instanceof Blob) {{
                        triggerRawBlobDownload(data.blob, data.filename || "escena");
                    }} else if (data.type === "love:download-dataurl" && typeof data.dataUrl === "string") {{
                        triggerDataUrlDownload(data.dataUrl, data.filename || "dedicatoria.png");
                    }} else if (data.type === "love:download-html" && typeof data.html === "string") {{
                        triggerDownload(data.html, data.filename || "dedicatoria.html");
                    }} else if (data.type === "love:open-dedicated-html" && typeof data.html === "string") {{
                        const blob = new Blob([data.html], {{ type: "text/html;charset=utf-8" }});
                        const url = URL.createObjectURL(blob);
                        const win = window.open(url, "_blank");
                        if (win) {{
                            setTimeout(() => URL.revokeObjectURL(url), 60000);
                        }} else {{
                            URL.revokeObjectURL(url);
                            triggerDownload(data.html, "dedicatoria.html");
                        }}
                    }}
                }});

                window.addEventListener("popstate", (e) => {{
                    if (closingFromPopstate) {{
                        closingFromPopstate = false;
                        closeViewer(true);
                        return;
                    }}
                    if (activeKey) {{
                        pushedSceneHistory = false;
                        closeViewer(true);
                        return;
                    }}
                    const targetPage = (e.state && e.state.loveOfflinePage) || "hub";
                    if (window.LoveGallery) {{
                        window.LoveGallery.setPage(targetPage, false);
                    }}
                }});

                window.addEventListener("keydown", (e) => {{
                    if (e.key === "Escape" && activeKey) {{
                        closeViewer(false);
                    }}
                }});
            }})();
        </script>
"""


def build_portable(output_path: Path) -> tuple[int, int]:
    index_html = (ROOT / "index.html").read_text(encoding="utf-8")
    gallery_css = (ROOT / "web" / "shared" / "gallery-ui.css").read_text(encoding="utf-8")
    gallery_data_js = (ROOT / "web" / "shared" / "gallery-data.js").read_text(encoding="utf-8")
    gallery_ui_js = (ROOT / "web" / "shared" / "gallery-ui.js").read_text(encoding="utf-8")
    shared_css = (ROOT / "web" / "shared" / "scene-ui.css").read_text(encoding="utf-8")
    shared_js = (ROOT / "web" / "shared" / "scene-ui.js").read_text(encoding="utf-8")

    # Descubrir todas las escenas declaradas en web/shared/gallery-data.js
    scene_hrefs: list[str] = []
    for rel_href in GALLERY_HREF_RE.findall(gallery_data_js):
        if rel_href not in scene_hrefs:
            scene_hrefs.append(rel_href)
    if not scene_hrefs:
        raise RuntimeError("No web/*.html scenes found in web/shared/gallery-data.js")

    scenes_map: dict[str, dict[str, str]] = {}
    extra_scripts: dict[str, str] = {}
    for rel_href in scene_hrefs:
        scene_path = ROOT / rel_href
        if not scene_path.is_file():
            raise FileNotFoundError(f"Scene referenced in gallery-data.js not found: {rel_href}")
        scenes_map[rel_href] = prepare_scene_template(scene_path, extra_scripts)

    # Incrustar el emblema SVG inline para que el favicon y el logo funcionen 100% offline
    svg_data_uri = ""
    favicon_svg_path = ROOT / "favicon.svg"
    if favicon_svg_path.is_file():
        svg_b64 = base64.b64encode(favicon_svg_path.read_bytes()).decode("ascii")
        svg_data_uri = f"data:image/svg+xml;base64,{svg_b64}"

    portable_html = index_html
    if svg_data_uri:
        portable_html = portable_html.replace('href="favicon.svg"', f'href="{svg_data_uri}"')
        portable_html = portable_html.replace('href="favicon.ico"', f'href="{svg_data_uri}"')
        portable_html = portable_html.replace('href="apple-touch-icon.png"', f'href="{svg_data_uri}"')

    # Inyectar CSS de galería + CSS del visor fullscreen inline
    inline_css = f"<style>\n{gallery_css}\n{VIEWER_CSS}\n</style>"
    portable_html, css_n = GALLERY_CSS_LINK_RE.subn(lambda _: inline_css, portable_html, count=1)
    if css_n == 0:
        raise RuntimeError("Missing web/shared/gallery-ui.css link in index.html")

    # Inyectar banderas de modo offline + datos + motor de galería inline
    offline_boot = (
        "<script>\n"
        f"window.LOVE_OFFLINE_MODE = true;\n"
        f"window.LOVE_FAVICON_URI = {json.dumps(svg_data_uri)};\n"
        "</script>\n"
        f"<script>\n{safe_inline_script(gallery_data_js)}\n</script>"
    )
    portable_html, data_n = GALLERY_DATA_SCRIPT_RE.subn(lambda _: offline_boot, portable_html, count=1)
    if data_n == 0:
        raise RuntimeError("Missing web/shared/gallery-data.js script in index.html")

    inline_ui = f"<script>\n{safe_inline_script(gallery_ui_js)}\n</script>"
    portable_html, ui_n = GALLERY_UI_SCRIPT_RE.subn(lambda _: inline_ui, portable_html, count=1)
    if ui_n == 0:
        raise RuntimeError("Missing web/shared/gallery-ui.js script in index.html")

    # Actualizar pie de página para reflejar ✦ Menú y formato MP4
    portable_html = portable_html.replace(
        "usa <strong>Descargar ▾</strong> para exportar en HTML, imagen HD, GIF o Video",
        "toca <strong>✦ Menú</strong> para editar, controlar y descargar en HTML, PNG/JPG/WebP, GIF o MP4",
    )

    viewer_block = f"{VIEWER_HTML}{build_viewer_script(scenes_map, shared_css, shared_js, extra_scripts)}"
    if "</body>" not in portable_html:
        raise RuntimeError("Unexpected index.html structure (missing </body>)")
    portable_html = portable_html.replace("</body>", f"{viewer_block}  </body>", 1)

    output_path.write_text(portable_html, encoding="utf-8")
    return len(scenes_map), output_path.stat().st_size


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a single self-contained offline HTML bundle with all Love web scenes."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output HTML file path (default: {DEFAULT_OUTPUT.name})",
    )
    args = parser.parse_args()
    out_path = args.output if args.output.is_absolute() else (ROOT / args.output)
    count, size_bytes = build_portable(out_path)
    print(f"Built {out_path.name}: {count} scenes embedded ({size_bytes / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
