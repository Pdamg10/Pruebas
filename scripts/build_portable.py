#!/usr/bin/env python3
"""Build a single self-contained offline HTML gallery (`love_offline.html`).

Bundles `index.html`, all referenced `web/*.html` scenes, and the shared
`web/shared/scene-ui.{css,js}` assets (deduplicated once) into one portable
HTML file that works directly on Android/iOS (`content://` / `file://`) with
zero external files or web server required.

Usage:
    .venv/bin/python scripts/build_portable.py
    .venv/bin/python scripts/build_portable.py --output love_offline.html
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "love_offline.html"

CARD_HREF_RE = re.compile(
    r'(<a\b[^>]*\bclass="card"[^>]*\b)href="(web/[^"]+\.html)"',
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

CSS_TOKEN = "__LOVE_INLINE_SHARED_CSS__"
JS_TOKEN = "__LOVE_INLINE_SHARED_JS__"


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


def prepare_scene_template(scene_path: Path) -> dict[str, str]:
    """Return a scene template with shared CSS/JS replaced by dedup tokens."""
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
) -> str:
    payload_json = safe_json_for_script(
        {
            "css": shared_css,
            "js": safe_inline_script(shared_js),
            "scenes": scenes_map,
        }
    )
    return f"""        <script>
            (() => {{
                "use strict";
                const LOVE_BUNDLE = {payload_json};
                const viewer = document.getElementById("love-viewer");
                const frame = document.getElementById("love-stage-frame");
                const cards = document.querySelectorAll(".card[data-scene]");

                let activeKey = null;
                let activeBlobUrl = null;
                let pushedHistory = false;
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
                    return entry.html
                        .replace("{CSS_TOKEN}", () => cssTag)
                        .replace("{JS_TOKEN}", () => jsTag);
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
                    setTimeout(() => URL.revokeObjectURL(url), 1500);
                }}

                function closeViewer(fromPopstate = false) {{
                    if (popstateFallbackTimer) {{
                        clearTimeout(popstateFallbackTimer);
                        popstateFallbackTimer = null;
                    }}
                    if (!activeKey) return;
                    if (!fromPopstate && pushedHistory) {{
                        pushedHistory = false;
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
                    pushedHistory = false;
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
                        window.history.pushState({{ loveOfflineScene: sceneKey }}, "");
                        pushedHistory = true;
                    }} catch {{
                        pushedHistory = false;
                    }}
                }}

                cards.forEach((card) => {{
                    card.addEventListener("click", (e) => {{
                        const key = card.dataset.scene;
                        if (!key || !LOVE_BUNDLE.scenes[key]) return;
                        e.preventDefault();
                        const heading = card.querySelector("h2");
                        openScene(key, heading ? heading.textContent.trim() : key);
                    }});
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

                window.addEventListener("popstate", () => {{
                    if (closingFromPopstate) {{
                        closingFromPopstate = false;
                        closeViewer(true);
                        return;
                    }}
                    if (activeKey) {{
                        pushedHistory = false;
                        closeViewer(true);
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
    index_path = ROOT / "index.html"
    shared_css = (ROOT / "web" / "shared" / "scene-ui.css").read_text(encoding="utf-8")
    shared_js = (ROOT / "web" / "shared" / "scene-ui.js").read_text(encoding="utf-8")
    index_html = index_path.read_text(encoding="utf-8")

    scenes_map: dict[str, dict[str, str]] = {}

    def _rewrite_card_href(match: re.Match[str]) -> str:
        prefix = match.group(1)
        rel_href = match.group(2)
        scene_path = ROOT / rel_href
        if not scene_path.is_file():
            raise FileNotFoundError(f"Scene referenced in index.html not found: {rel_href}")
        if rel_href not in scenes_map:
            scenes_map[rel_href] = prepare_scene_template(scene_path)
        slug = html.escape(scene_path.stem, quote=True)
        return f'{prefix}href="#scene-{slug}" data-scene="{rel_href}"'

    portable_html = CARD_HREF_RE.sub(_rewrite_card_href, index_html)
    if not scenes_map:
        raise RuntimeError("No web/*.html cards found in index.html")

    portable_html = portable_html.replace(
        '<span class="eyebrow">Love · Creative Coding Gallery</span>',
        f'<span class="eyebrow">Love · Galería Offline ({len(scenes_map)} escenas)</span>',
        1,
    )

    # Incrustar el emblema SVG inline para que el favicon y el logo funcionen 100% offline
    favicon_svg_path = ROOT / "favicon.svg"
    if favicon_svg_path.is_file():
        svg_b64 = base64.b64encode(favicon_svg_path.read_bytes()).decode("ascii")
        svg_data_uri = f"data:image/svg+xml;base64,{svg_b64}"
        portable_html = portable_html.replace('href="favicon.svg"', f'href="{svg_data_uri}"')
        portable_html = portable_html.replace('href="favicon.ico"', f'href="{svg_data_uri}"')
        portable_html = portable_html.replace('href="apple-touch-icon.png"', f'href="{svg_data_uri}"')
        portable_html = portable_html.replace('src="favicon.svg"', f'src="{svg_data_uri}"')

    if "</style>" not in portable_html or "</body>" not in portable_html:
        raise RuntimeError("Unexpected index.html structure (missing </style> or </body>)")

    portable_html = portable_html.replace("</style>", f"{VIEWER_CSS}        </style>", 1)
    viewer_block = f"{VIEWER_HTML}{build_viewer_script(scenes_map, shared_css, shared_js)}"
    portable_html = portable_html.replace("</body>", f"{viewer_block}    </body>", 1)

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
