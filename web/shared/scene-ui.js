/* Love Shared Scene Dashboard, Multi-Format Exporter & Math Utilities
 * Centraliza la barra superior ("← Galería" + menú "Descargar" en HTML, PNG, JPG,
 * WebP y Video MP4 con detección automática de audio), el dashboard interactivo (.controls) y utilidades matemáticas.
 */
(function (global) {
  "use strict";

  const currentScriptEl = document.currentScript;
  const IS_STANDALONE = Boolean(currentScriptEl && currentScriptEl.dataset.standalone === "true");
  const IS_EMBEDDED = Boolean(currentScriptEl && currentScriptEl.dataset.embedded === "true");
  const SCENE_FILE_HINT = (currentScriptEl && currentScriptEl.dataset.sceneFile) || "";

  const LOVE_FAVICON_SVG =
    "data:image/svg+xml," +
    encodeURIComponent(
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">' +
        '<defs>' +
        '<radialGradient id="b" cx="50%" cy="42%" r="64%"><stop offset="0%" stop-color="#2e091e"/><stop offset="56%" stop-color="#15040e"/><stop offset="100%" stop-color="#090106"/></radialGradient>' +
        '<linearGradient id="r" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#ff99cc" stop-opacity=".65"/><stop offset="50%" stop-color="#c084fc" stop-opacity=".35"/><stop offset="100%" stop-color="#ffd166" stop-opacity=".6"/></linearGradient>' +
        '<linearGradient id="h" x1="20%" y1="12%" x2="82%" y2="92%"><stop offset="0%" stop-color="#ffa3d4"/><stop offset="32%" stop-color="#ff3b8d"/><stop offset="72%" stop-color="#e11d5a"/><stop offset="100%" stop-color="#9f1239"/></linearGradient>' +
        '<radialGradient id="s" cx="50%" cy="50%" r="54%"><stop offset="0%" stop-color="#fff"/><stop offset="55%" stop-color="#fff0b8"/><stop offset="100%" stop-color="#ffd166"/></radialGradient>' +
        '</defs>' +
        '<rect x="16" y="16" width="480" height="480" rx="116" fill="url(#b)" stroke="url(#r)" stroke-width="6"/>' +
        '<g transform="rotate(-22 256 266)"><ellipse cx="256" cy="266" rx="198" ry="74" fill="none" stroke="#f472b6" stroke-width="7" opacity=".5"/></g>' +
        '<path d="M256 412C240 394 208 370 168 336 108 284 88 206 128 154 168 102 256 120 256 178 256 120 344 102 384 154 424 206 404 284 344 336 304 370 272 394 256 412Z" fill="url(#h)" stroke="#ffd4ea" stroke-opacity=".5" stroke-width="4"/>' +
        '<path d="M256 210Q262 258 310 264Q262 270 256 318Q250 270 202 264Q250 258 256 210Z" fill="url(#s)"/>' +
        '<path d="M388 100Q391 124 415 127Q391 130 388 154Q385 130 361 127Q385 124 388 100Z" fill="#ffd166"/>' +
        '<path d="M122 346Q124 362 140 364Q124 366 122 382Q120 366 104 364Q120 362 122 346Z" fill="#a5f3fc" opacity=".9"/>' +
        '</svg>'
    );

  (function ensureFavicon() {
    if (!document.head || document.head.querySelector('link[rel~="icon"]')) return;
    const link = document.createElement("link");
    link.rel = "icon";
    link.type = "image/svg+xml";
    link.href = LOVE_FAVICON_SVG;
    document.head.appendChild(link);
  })();

  let customExporter = null;
  let customEditorConfig = null;
  let studioInstance = null;

  const LoveMath = {
    clamp(v, lo = 0, hi = 1) {
      return v < lo ? lo : v > hi ? hi : v;
    },
    lerp(a, b, t) {
      return a + (b - a) * t;
    },
    easeOutCubic(t) {
      const u = LoveMath.clamp(t);
      const inv = 1 - u;
      return 1 - inv * inv * inv;
    },
    easeInOutCubic(t) {
      const u = LoveMath.clamp(t);
      return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    },
    easeOutBack(t, overshoot = 1.70158) {
      const u = LoveMath.clamp(t);
      const c3 = overshoot + 1;
      return 1 + c3 * Math.pow(u - 1, 3) + overshoot * Math.pow(u - 1, 2);
    },
    smoothstep(edge0, edge1, x) {
      if (edge1 === edge0) return 0;
      const u = LoveMath.clamp((x - edge0) / (edge1 - edge0));
      return u * u * (3 - 2 * u);
    },
    heartPoint(t) {
      const s = Math.sin(t);
      return {
        x: 16 * s * s * s,
        y: 13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t),
      };
    },
  };

  function applyTheme(theme) {
    if (!theme) return;
    const root = document.documentElement.style;
    if (theme.bg) root.setProperty("--love-ui-bg", theme.bg);
    if (theme.bgHover) root.setProperty("--love-ui-bg-hover", theme.bgHover);
    if (theme.border) root.setProperty("--love-ui-border", theme.border);
    if (theme.borderHover) root.setProperty("--love-ui-border-hover", theme.borderHover);
    if (theme.text) root.setProperty("--love-ui-text", theme.text);
  }

  const SCENE_CATEGORY_MAP = {
    "lilium_orientalis.html": { href: "../botanica.html", label: "← Botánica" },
    "sakura_3d.html": { href: "../botanica.html", label: "← Botánica" },
    "lirio_arana.html": { href: "../botanica.html", label: "← Botánica" },
    "loto.html": { href: "../botanica.html", label: "← Botánica" },
    "rose_3d.html": { href: "../botanica.html", label: "← Botánica" },
    "sunflower.html": { href: "../botanica.html", label: "← Botánica" },
    "flor.html": { href: "../botanica.html", label: "← Botánica" },
    "espiral_flor.html": { href: "../botanica.html", label: "← Botánica" },
    "heart_star.html": { href: "../corazones.html", label: "← Corazones" },
    "corazon_mariposas.html": { href: "../corazones.html", label: "← Corazones" },
    "corazon.html": { href: "../corazones.html", label: "← Corazones" },
    "corazon_3d.html": { href: "../corazones.html", label: "← Corazones" },
    "kokoro.html": { href: "../corazones.html", label: "← Corazones" },
    "para_ti.html": { href: "../corazones.html", label: "← Corazones" },
    "aleatorio.html": { href: "../corazones.html", label: "← Corazones" },
    "neo_galaxia.html": { href: "../cosmos.html", label: "← Cosmos & Código" },
    "cyber_page.html": { href: "../cosmos.html", label: "← Cosmos & Código" },
    "snowman_code.html": { href: "../cosmos.html", label: "← Cosmos & Código" },
    "carta.html": { href: "../ascii.html", label: "← ASCII" },
    "peces_koi.html": { href: "../ascii.html", label: "← ASCII" },
    "gatito.html": { href: "../ascii.html", label: "← ASCII" },
    "vela.html": { href: "../ascii.html", label: "← ASCII" },
  };

  function resolveSmartBack(backHref, label) {
    if (backHref && backHref !== "../index.html") {
      return { href: backHref, label: label || "← Galería" };
    }
    const file = getSceneFilename().toLowerCase();
    const mapped = SCENE_CATEGORY_MAP[file];
    if (mapped) {
      return { href: mapped.href, label: label === "← Galería" ? mapped.label : label };
    }
    return { href: backHref || "../index.html", label: label || "← Galería" };
  }

  function cameFromGallery(backHref) {
    if (!document.referrer || window.history.length <= 1) return false;
    try {
      const refUrl = new URL(document.referrer);
      const targetUrl = new URL(backHref, window.location.href);
      if (refUrl.origin !== targetUrl.origin) return false;
      const norm = (p) => p.replace(/\/index\.html$/i, "/");
      return norm(refUrl.pathname) === norm(targetUrl.pathname);
    } catch {
      return false;
    }
  }

  function getSceneFilename() {
    if (SCENE_FILE_HINT) return SCENE_FILE_HINT;
    const raw = (window.location.pathname || "").split("/").pop() || "";
    const clean = decodeURIComponent(raw).trim();
    return clean && clean.toLowerCase().endsWith(".html") ? clean : "escena.html";
  }

  function getSceneBaseName() {
    if (customExporter && typeof customExporter.getBaseName === "function") {
      const custom = customExporter.getBaseName();
      if (custom) return custom;
    }
    return getSceneFilename().replace(/\.html$/i, "") || "escena";
  }

  function deliverBlob(blob, filename) {
    if (IS_EMBEDDED && window.parent && window.parent !== window) {
      window.parent.postMessage({ type: "love:download-blob", blob, filename }, "*");
      return;
    }
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }

  function deliverDataUrl(dataUrl, filename) {
    if (IS_EMBEDDED && window.parent && window.parent !== window) {
      window.parent.postMessage({ type: "love:download-dataurl", dataUrl, filename }, "*");
      return;
    }
    const a = document.createElement("a");
    a.href = dataUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
  }

  function triggerBlobDownload(content, filename) {
    const blob = new Blob([content], { type: "text/html;charset=utf-8" });
    deliverBlob(blob, filename);
  }

  async function buildStandaloneHtml() {
    let html = "";
    let sharedCss = "";
    let sharedJs = "";

    try {
      const [htmlRes, cssRes, jsRes] = await Promise.all([
        fetch(window.location.href, { cache: "no-cache" }),
        fetch("shared/scene-ui.css", { cache: "no-cache" }),
        fetch("shared/scene-ui.js", { cache: "no-cache" }),
      ]);
      if (htmlRes.ok) html = await htmlRes.text();
      if (cssRes.ok) sharedCss = await cssRes.text();
      if (jsRes.ok) sharedJs = await jsRes.text();
    } catch {
      // Fallback en entornos locales file:// donde fetch está restringido
    }

    if (!html) {
      const clone = document.documentElement.cloneNode(true);
      clone.querySelectorAll(".love-top-bar, .love-menu-trigger, .love-modal-backdrop, .love-export-menu").forEach((el) => el.remove());
      html = "<!DOCTYPE html>\n" + clone.outerHTML;
    }

    if (sharedCss) {
      html = html.replace(
        /<link\b[^>]*href=["']shared\/scene-ui\.css["'][^>]*\/?>/i,
        () => `<style>\n${sharedCss}\n</style>`
      );
    }

    if (sharedJs) {
      const safeJs = sharedJs.replace(/<\/script>/gi, "<\\/script>");
      html = html.replace(
        /<script\b[^>]*src=["']shared\/scene-ui\.js["'][^>]*><\/script>/i,
        () => `<script data-standalone="true">\n${safeJs}\n</script>`
      );
    }

    return html;
  }

  // ---- Detección de Canvas y composición HD para PNG / JPG / WebP / Video ----
  function findPrimaryCanvas() {
    const canvases = Array.from(document.querySelectorAll("canvas"));
    let best = null;
    let bestArea = 0;
    for (const c of canvases) {
      const rect = c.getBoundingClientRect();
      const area = Math.max(c.width * c.height, rect.width * rect.height);
      if (area > bestArea && rect.width > 0 && rect.height > 0) {
        bestArea = area;
        best = c;
      }
    }
    return best;
  }

  function getSceneBgColor() {
    const bg = getComputedStyle(document.body).backgroundColor;
    if (!bg || bg === "transparent" || bg === "rgba(0, 0, 0, 0)") return "#050508";
    return bg;
  }

  function drawOverlayTextIfPresent(ctx, w, h) {
    const titleEl = document.getElementById("text");
    if (titleEl && titleEl.textContent.trim()) {
      const st = getComputedStyle(titleEl);
      if (st.display !== "none" && parseFloat(st.opacity || "1") > 0.05) {
        const rect = titleEl.getBoundingClientRect();
        const scaleX = w / Math.max(1, window.innerWidth);
        const scaleY = h / Math.max(1, window.innerHeight);
        const fs = Math.round(parseFloat(st.fontSize || "28") * scaleY);
        ctx.save();
        ctx.font = `${st.fontWeight || "600"} ${fs}px ${st.fontFamily || "sans-serif"}`;
        ctx.fillStyle = st.color || "#ffffff";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.shadowColor = "rgba(255, 77, 109, 0.72)";
        ctx.shadowBlur = Math.round(18 * scaleY);
        ctx.fillText(titleEl.textContent.trim(), w / 2, (rect.top + rect.height / 2) * scaleY);
        ctx.restore();
      }
    }
  }

  function captureDomToCanvasFallback() {
    return new Promise((resolve, reject) => {
      const w = Math.max(320, window.innerWidth);
      const h = Math.max(320, window.innerHeight);
      const scale = Math.min(2, window.devicePixelRatio || 1.5);
      const cw = Math.round(w * scale);
      const ch = Math.round(h * scale);

      const styles = Array.from(document.querySelectorAll("style"))
        .map((s) => s.textContent || "")
        .join("\n");

      const bodyClone = document.body.cloneNode(true);
      bodyClone.querySelectorAll(".love-top-bar, .love-menu-trigger, .love-modal-backdrop, .controls, .love-export-menu, script").forEach((el) => el.remove());

      const bodyStyle = getComputedStyle(document.body);
      const bgCss = bodyStyle.background || bodyStyle.backgroundColor || "#050508";
      const serializer = new XMLSerializer();
      const bodyMarkup = serializer.serializeToString(bodyClone);

      const svg =
        `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">` +
        `<foreignObject width="100%" height="100%">` +
        `<div xmlns="http://www.w3.org/1999/xhtml" style="width:${w}px;height:${h}px;overflow:hidden;position:relative;background:${bgCss.replace(/"/g, "'")};">` +
        `<style>${styles}</style>${bodyMarkup}` +
        `</div></foreignObject></svg>`;

      const img = new Image();
      img.onload = () => {
        try {
          const canvas = document.createElement("canvas");
          canvas.width = cw;
          canvas.height = ch;
          const ctx = canvas.getContext("2d");
          ctx.fillStyle = getSceneBgColor();
          ctx.fillRect(0, 0, cw, ch);
          ctx.scale(scale, scale);
          ctx.drawImage(img, 0, 0, w, h);
          resolve(canvas);
        } catch (err) {
          reject(err);
        }
      };
      img.onerror = () => reject(new Error("No se pudo rasterizar esta escena DOM."));
      img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    });
  }

  async function captureSceneAsCanvas() {
    if (customExporter && typeof customExporter.getImageCanvas === "function") {
      const customCanvas = customExporter.getImageCanvas();
      if (customCanvas) return customCanvas;
    }

    const src = findPrimaryCanvas();
    if (src) {
      const w = Math.max(2, src.width || Math.round(window.innerWidth * (window.devicePixelRatio || 1)));
      const h = Math.max(2, src.height || Math.round(window.innerHeight * (window.devicePixelRatio || 1)));
      const out = document.createElement("canvas");
      out.width = w;
      out.height = h;
      const ctx = out.getContext("2d", { alpha: false });
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = "high";
      ctx.fillStyle = getSceneBgColor();
      ctx.fillRect(0, 0, w, h);
      ctx.drawImage(src, 0, 0, w, h);
      drawOverlayTextIfPresent(ctx, w, h);
      return out;
    }

    return captureDomToCanvasFallback();
  }

  function sceneHasAudio() {
    if (customExporter && typeof customExporter.getAudioStream === "function") return true;
    const audios = document.querySelectorAll("audio");
    for (let i = 0; i < audios.length; i++) {
      if (audios[i].currentSrc || audios[i].getAttribute("src")) return true;
    }
    return false;
  }

  function getSupportedVideoFormats(withAudio = false) {
    if (typeof MediaRecorder === "undefined" || typeof MediaRecorder.isTypeSupported !== "function") {
      return [];
    }
    // Solo formato MP4 (máxima compatibilidad con WhatsApp, galería móvil y editores).
    // Con audio: prioriza H.264 + AAC real (mp4a.40.2) y cae a H.264 + Opus en contenedor MP4 en Linux Chromium sin AAC.
    // Sin audio: prioriza H.264 High/Main Profile para nitidez en partículas sobre fondo oscuro.
    const candidates = withAudio
      ? [
          { mime: "video/mp4;codecs=avc1.640028,mp4a.40.2", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.4D4028,mp4a.40.2", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.42E01E,mp4a.40.2", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1,mp4a.40.2", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.640028,opus", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.4D4028,opus", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.42E01E,opus", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1,opus", ext: "mp4", label: "MP4" },
          { mime: "video/mp4", ext: "mp4", label: "MP4" },
        ]
      : [
          { mime: "video/mp4;codecs=avc1.640032", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.64002A", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.640028", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.64001F", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.4D4028", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.4D401F", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1.42E01E", ext: "mp4", label: "MP4" },
          { mime: "video/mp4;codecs=avc1", ext: "mp4", label: "MP4" },
          { mime: "video/mp4", ext: "mp4", label: "MP4" },
        ];
    return candidates.filter((c) => MediaRecorder.isTypeSupported(c.mime));
  }

  function pickBestVideoFormat(withAudio = false) {
    const list = getSupportedVideoFormats(withAudio);
    return list.length > 0 ? list[0] : null;
  }

  function supportsVideoExport() {
    if (typeof MediaRecorder === "undefined") return false;
    const hasCustom = Boolean(customExporter && typeof customExporter.drawVideoFrame === "function");
    const src = findPrimaryCanvas();
    const canCapture = typeof HTMLCanvasElement !== "undefined" && typeof HTMLCanvasElement.prototype.captureStream === "function";
    if (!canCapture || (!hasCustom && !src)) return false;
    return getSupportedVideoFormats(sceneHasAudio()).length > 0 || getSupportedVideoFormats(false).length > 0;
  }

  function supportsGifExport() {
    const hasCustom = Boolean(customExporter && typeof customExporter.drawVideoFrame === "function");
    return hasCustom || Boolean(findPrimaryCanvas());
  }

  // ---- Remuxer puro en JS: convierte fMP4 fragmentado de MediaRecorder a MP4 estándar (faststart) ----
  function parseMp4Boxes(bytes, start, end) {
    const boxes = [];
    let pos = start;
    while (pos + 8 <= end) {
      let size =
        ((bytes[pos] << 24) | (bytes[pos + 1] << 16) | (bytes[pos + 2] << 8) | bytes[pos + 3]) >>> 0;
      const type = String.fromCharCode(bytes[pos + 4], bytes[pos + 5], bytes[pos + 6], bytes[pos + 7]);
      let headerSize = 8;
      if (size === 1) {
        if (pos + 16 > end) break;
        const hi =
          ((bytes[pos + 8] << 24) | (bytes[pos + 9] << 16) | (bytes[pos + 10] << 8) | bytes[pos + 11]) >>> 0;
        const lo =
          ((bytes[pos + 12] << 24) | (bytes[pos + 13] << 16) | (bytes[pos + 14] << 8) | bytes[pos + 15]) >>> 0;
        size = hi * 4294967296 + lo;
        headerSize = 16;
      } else if (size === 0) {
        size = end - pos;
      }
      if (size < headerSize || pos + size > end) break;
      boxes.push({ type, start: pos, size, headerSize, dataStart: pos + headerSize, end: pos + size });
      pos += size;
    }
    return boxes;
  }

  function buildMp4Box(type, parts) {
    let payloadLen = 0;
    for (let i = 0; i < parts.length; i++) payloadLen += parts[i].length;
    const total = 8 + payloadLen;
    const out = new Uint8Array(total);
    const dv = new DataView(out.buffer);
    dv.setUint32(0, total, false);
    out[4] = type.charCodeAt(0);
    out[5] = type.charCodeAt(1);
    out[6] = type.charCodeAt(2);
    out[7] = type.charCodeAt(3);
    let offset = 8;
    for (let i = 0; i < parts.length; i++) {
      out.set(parts[i], offset);
      offset += parts[i].length;
    }
    return out;
  }

  function writeUint64BE(dv, offset, value) {
    const hi = Math.floor(value / 4294967296);
    const lo = value >>> 0;
    dv.setUint32(offset, hi >>> 0, false);
    dv.setUint32(offset + 4, lo, false);
  }

  function readUint64BE(dv, offset) {
    return dv.getUint32(offset, false) * 4294967296 + dv.getUint32(offset + 4, false);
  }

  function extractAacTrackFromMp4(mp4Bytes, startSec = 0, durationSec = 0) {
    if (!mp4Bytes || mp4Bytes.length < 128) return null;
    try {
      const bytes = mp4Bytes instanceof Uint8Array ? mp4Bytes : new Uint8Array(mp4Bytes);
      const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
      const topBoxes = parseMp4Boxes(bytes, 0, bytes.length);
      const moovBox = topBoxes.find((b) => b.type === "moov");
      if (!moovBox) return null;

      const moovChildren = parseMp4Boxes(bytes, moovBox.dataStart, moovBox.end);
      const trakBoxes = moovChildren.filter((b) => b.type === "trak");

      for (let ti = 0; ti < trakBoxes.length; ti++) {
        const trakBox = trakBoxes[ti];
        const trakChildren = parseMp4Boxes(bytes, trakBox.dataStart, trakBox.end);
        const tkhdBox = trakChildren.find((b) => b.type === "tkhd");
        const mdiaBox = trakChildren.find((b) => b.type === "mdia");
        if (!tkhdBox || !mdiaBox) continue;

        const mdiaChildren = parseMp4Boxes(bytes, mdiaBox.dataStart, mdiaBox.end);
        const mdhdBox = mdiaChildren.find((b) => b.type === "mdhd");
        const hdlrBox = mdiaChildren.find((b) => b.type === "hdlr");
        const minfBox = mdiaChildren.find((b) => b.type === "minf");
        if (!mdhdBox || !hdlrBox || !minfBox) continue;

        const hdlrType = String.fromCharCode(
          bytes[hdlrBox.dataStart + 8],
          bytes[hdlrBox.dataStart + 9],
          bytes[hdlrBox.dataStart + 10],
          bytes[hdlrBox.dataStart + 11]
        );
        if (hdlrType !== "soun") continue;

        const minfChildren = parseMp4Boxes(bytes, minfBox.dataStart, minfBox.end);
        const stblBox = minfChildren.find((b) => b.type === "stbl");
        if (!stblBox) continue;

        const stblChildren = parseMp4Boxes(bytes, stblBox.dataStart, stblBox.end);
        const stsdBox = stblChildren.find((b) => b.type === "stsd");
        const sttsBox = stblChildren.find((b) => b.type === "stts");
        const stscBox = stblChildren.find((b) => b.type === "stsc");
        const stszBox = stblChildren.find((b) => b.type === "stsz");
        const stcoBox = stblChildren.find((b) => b.type === "stco");
        const co64Box = stblChildren.find((b) => b.type === "co64");
        if (!stsdBox || !sttsBox || !stscBox || !stszBox || (!stcoBox && !co64Box)) continue;

        // Verificar que la entrada stsd es realmente mp4a (AAC) y no otro codec
        if (stsdBox.dataStart + 16 > bytes.length) continue;
        const codecTag = String.fromCharCode(
          bytes[stsdBox.dataStart + 12],
          bytes[stsdBox.dataStart + 13],
          bytes[stsdBox.dataStart + 14],
          bytes[stsdBox.dataStart + 15]
        );
        if (codecTag !== "mp4a") continue;

        const mdhdVer = bytes[mdhdBox.dataStart];
        const mdhdTimescale = dv.getUint32(mdhdBox.dataStart + (mdhdVer === 1 ? 20 : 12), false) || 44100;

        // Leer tamaños de muestra (stsz)
        const uniformSize = dv.getUint32(stszBox.dataStart + 4, false);
        const sampleCount = dv.getUint32(stszBox.dataStart + 8, false);
        if (sampleCount === 0) continue;
        const sampleSizes = new Uint32Array(sampleCount);
        if (uniformSize > 0) {
          sampleSizes.fill(uniformSize);
        } else {
          for (let i = 0; i < sampleCount; i++) {
            sampleSizes[i] = dv.getUint32(stszBox.dataStart + 12 + i * 4, false);
          }
        }

        // Leer duraciones de muestra (stts)
        const sttsCount = dv.getUint32(sttsBox.dataStart + 4, false);
        const sampleDurs = new Uint32Array(sampleCount);
        let sIdx = 0;
        for (let i = 0; i < sttsCount && sIdx < sampleCount; i++) {
          const cnt = dv.getUint32(sttsBox.dataStart + 8 + i * 8, false);
          const delta = dv.getUint32(sttsBox.dataStart + 12 + i * 8, false) || 1024;
          for (let k = 0; k < cnt && sIdx < sampleCount; k++) {
            sampleDurs[sIdx++] = delta;
          }
        }
        while (sIdx < sampleCount) sampleDurs[sIdx++] = 1024;

        // Leer offsets de chunks (stco / co64)
        const chunkOffsets = [];
        if (stcoBox) {
          const cnt = dv.getUint32(stcoBox.dataStart + 4, false);
          for (let i = 0; i < cnt; i++) {
            chunkOffsets.push(dv.getUint32(stcoBox.dataStart + 8 + i * 4, false));
          }
        } else {
          const cnt = dv.getUint32(co64Box.dataStart + 4, false);
          for (let i = 0; i < cnt; i++) {
            chunkOffsets.push(readUint64BE(dv, co64Box.dataStart + 8 + i * 8));
          }
        }
        if (chunkOffsets.length === 0) continue;

        // Leer stsc para mapear muestra -> byte offset exacto
        const stscCount = dv.getUint32(stscBox.dataStart + 4, false);
        const stscEntries = [];
        for (let i = 0; i < stscCount; i++) {
          stscEntries.push({
            firstChunk: dv.getUint32(stscBox.dataStart + 8 + i * 12, false),
            samplesPerChunk: dv.getUint32(stscBox.dataStart + 12 + i * 12, false),
          });
        }
        if (stscEntries.length === 0) continue;

        const allSamples = [];
        let curSample = 0;
        for (let c = 0; c < chunkOffsets.length && curSample < sampleCount; c++) {
          const chunkNum1 = c + 1;
          let spc = stscEntries[0].samplesPerChunk;
          for (let e = 0; e < stscEntries.length; e++) {
            if (stscEntries[e].firstChunk <= chunkNum1) spc = stscEntries[e].samplesPerChunk;
            else break;
          }
          let byteOff = chunkOffsets[c];
          for (let k = 0; k < spc && curSample < sampleCount; k++) {
            const sz = sampleSizes[curSample];
            if (byteOff + sz > bytes.length) return null;
            allSamples.push({
              duration: sampleDurs[curSample],
              size: sz,
              cto: 0,
              isSync: true,
              slice: bytes.subarray(byteOff, byteOff + sz),
            });
            byteOff += sz;
            curSample++;
          }
        }
        if (allSamples.length === 0) continue;

        // Recortar exactamente a [startSec, startSec + durationSec] (con loop limpio si el video supera el clip)
        const startTick = Math.max(0, Math.round(startSec * mdhdTimescale));
        let startIdx = 0;
        let acc = 0;
        while (startIdx < allSamples.length - 1 && acc + allSamples[startIdx].duration <= startTick) {
          acc += allSamples[startIdx].duration;
          startIdx++;
        }

        const targetTicks = durationSec > 0 ? Math.max(1024, Math.round(durationSec * mdhdTimescale)) : Infinity;
        const selected = [];
        let selTicks = 0;
        let selBytes = 0;
        let idx = startIdx;
        while (selTicks < targetTicks) {
          const s = allSamples[idx];
          selected.push({
            duration: s.duration,
            size: s.size,
            cto: 0,
            isSync: true,
            slice: s.slice,
          });
          selTicks += s.duration;
          selBytes += s.size;
          idx++;
          if (idx >= allSamples.length) {
            if (durationSec <= 0) break;
            idx = 0;
          }
          if (selected.length > 60000) break;
        }
        if (selected.length === 0) continue;

        return {
          trackId: 2,
          isVideo: false,
          sourceBytes: bytes,
          trakBox,
          trakChildren,
          tkhdBox,
          mdiaBox,
          mdiaChildren,
          mdhdBox,
          mdhdVer,
          mdhdTimescale,
          minfBox,
          minfChildren,
          stsdBox,
          samples: selected,
          totalSampleBytes: selBytes,
          accumulatedTicks: selTicks,
          hasCto: false,
        };
      }
      return null;
    } catch {
      return null;
    }
  }

  async function remuxFragmentedMp4ToFlat(blob, expectedDurationMs = 0, aacAudioSource = null) {
    if (!blob || blob.size < 64) return blob;
    try {
      const buf = await blob.arrayBuffer();
      const bytes = new Uint8Array(buf);
      const dv = new DataView(buf);
      const topBoxes = parseMp4Boxes(bytes, 0, bytes.length);

      const moovBox = topBoxes.find((b) => b.type === "moov");
      const moofBoxes = topBoxes.filter((b) => b.type === "moof");
      if (!moovBox || moofBoxes.length === 0) return blob;

      const moovChildren = parseMp4Boxes(bytes, moovBox.dataStart, moovBox.end);
      const mvhdBox = moovChildren.find((b) => b.type === "mvhd");
      const trakBoxes = moovChildren.filter((b) => b.type === "trak");
      const mvexBox = moovChildren.find((b) => b.type === "mvex");
      if (!mvhdBox || trakBoxes.length === 0) return blob;

      const mvhdVer = bytes[mvhdBox.dataStart];
      const mvhdTimescale = dv.getUint32(mvhdBox.dataStart + (mvhdVer === 1 ? 20 : 12), false) || 1000;

      // Leer defaults de cada pista desde mvex -> trex
      const trexById = new Map();
      if (mvexBox) {
        const mvexChildren = parseMp4Boxes(bytes, mvexBox.dataStart, mvexBox.end);
        for (let i = 0; i < mvexChildren.length; i++) {
          const tb = mvexChildren[i];
          if (tb.type === "trex" && tb.size >= 32) {
            const tid = dv.getUint32(tb.dataStart + 4, false);
            trexById.set(tid, {
              defDur: dv.getUint32(tb.dataStart + 12, false),
              defSize: dv.getUint32(tb.dataStart + 16, false),
              defFlags: dv.getUint32(tb.dataStart + 20, false),
            });
          }
        }
      }

      // Analizar cada pista (video y opcionalmente audio)
      const trackList = [];
      const tracksById = new Map();
      for (let i = 0; i < trakBoxes.length; i++) {
        const trakBox = trakBoxes[i];
        const trakChildren = parseMp4Boxes(bytes, trakBox.dataStart, trakBox.end);
        const tkhdBox = trakChildren.find((b) => b.type === "tkhd");
        const mdiaBox = trakChildren.find((b) => b.type === "mdia");
        if (!tkhdBox || !mdiaBox) return blob;

        const mdiaChildren = parseMp4Boxes(bytes, mdiaBox.dataStart, mdiaBox.end);
        const mdhdBox = mdiaChildren.find((b) => b.type === "mdhd");
        const hdlrBox = mdiaChildren.find((b) => b.type === "hdlr");
        const minfBox = mdiaChildren.find((b) => b.type === "minf");
        if (!mdhdBox || !hdlrBox || !minfBox) return blob;

        const minfChildren = parseMp4Boxes(bytes, minfBox.dataStart, minfBox.end);
        const stblBox = minfChildren.find((b) => b.type === "stbl");
        if (!stblBox) return blob;

        const stblChildren = parseMp4Boxes(bytes, stblBox.dataStart, stblBox.end);
        const stsdBox = stblChildren.find((b) => b.type === "stsd");
        const origStsz = stblChildren.find((b) => b.type === "stsz");
        if (!stsdBox) return blob;
        if (origStsz && origStsz.size >= 20 && dv.getUint32(origStsz.dataStart + 8, false) > 0) {
          return blob;
        }

        const tkhdVer = bytes[tkhdBox.dataStart];
        const trackId = dv.getUint32(tkhdBox.dataStart + (tkhdVer === 1 ? 20 : 12), false);
        const mdhdVer = bytes[mdhdBox.dataStart];
        const mdhdTimescale = dv.getUint32(mdhdBox.dataStart + (mdhdVer === 1 ? 20 : 12), false) || 30000;
        const hdlrType =
          hdlrBox.dataStart + 12 <= bytes.length
            ? String.fromCharCode(
                bytes[hdlrBox.dataStart + 8],
                bytes[hdlrBox.dataStart + 9],
                bytes[hdlrBox.dataStart + 10],
                bytes[hdlrBox.dataStart + 11]
              )
            : "vide";
        const isVideo = hdlrType === "vide";
        const trex = trexById.get(trackId);

        const tr = {
          trackId,
          isVideo,
          sourceBytes: bytes,
          trakBox,
          trakChildren,
          tkhdBox,
          mdiaBox,
          mdiaChildren,
          mdhdBox,
          mdhdVer,
          mdhdTimescale,
          minfBox,
          minfChildren,
          stsdBox,
          trexDefDur: (trex && trex.defDur) || Math.max(1, Math.round(mdhdTimescale / (isVideo ? 30 : 50))),
          trexDefSize: (trex && trex.defSize) || 0,
          trexDefFlags: (trex && trex.defFlags) || 0,
          samples: [],
          totalSampleBytes: 0,
          accumulatedTicks: 0,
          hasCto: false,
        };
        trackList.push(tr);
        tracksById.set(trackId, tr);
      }

      if (trackList.length === 0) return blob;

      // Extraer muestras de todos los fragmentos (moof + mdat) por track_ID
      for (let ti = 0; ti < topBoxes.length; ti++) {
        const box = topBoxes[ti];
        if (box.type !== "moof") continue;

        let pairedMdat = null;
        for (let k = ti + 1; k < topBoxes.length; k++) {
          if (topBoxes[k].type === "mdat") {
            pairedMdat = topBoxes[k];
            break;
          }
          if (topBoxes[k].type === "moof") break;
        }

        const moofChildren = parseMp4Boxes(bytes, box.dataStart, box.end);
        const trafBoxes = moofChildren.filter((b) => b.type === "traf");
        let sharedMdatCursor = pairedMdat ? pairedMdat.dataStart : -1;

        for (let fi = 0; fi < trafBoxes.length; fi++) {
          const traf = trafBoxes[fi];
          const trafChildren = parseMp4Boxes(bytes, traf.dataStart, traf.end);
          const tfhd = trafChildren.find((b) => b.type === "tfhd");
          const tfdt = trafChildren.find((b) => b.type === "tfdt");
          const truns = trafChildren.filter((b) => b.type === "trun");
          if (!tfhd || truns.length === 0) continue;

          const tfhdFlags = dv.getUint32(tfhd.dataStart, false) & 0xffffff;
          const trackId = dv.getUint32(tfhd.dataStart + 4, false);
          const tr = tracksById.get(trackId) || (trackList.length === 1 ? trackList[0] : null);
          if (!tr) continue;

          let p = tfhd.dataStart + 8;
          let baseDataOffset = box.start;
          if (tfhdFlags & 0x000001) {
            baseDataOffset = readUint64BE(dv, p);
            p += 8;
          }
          if (tfhdFlags & 0x000002) p += 4; // sample_description_index
          let defDur = tr.trexDefDur;
          if (tfhdFlags & 0x000008) {
            defDur = dv.getUint32(p, false) || defDur;
            p += 4;
          }
          let defSize = tr.trexDefSize;
          if (tfhdFlags & 0x000010) {
            defSize = dv.getUint32(p, false);
            p += 4;
          }
          let defFlags = tr.trexDefFlags;
          if (tfhdFlags & 0x000020) {
            defFlags = dv.getUint32(p, false);
            p += 4;
          }

          if (tfdt && tr.samples.length > 0 && tr.isVideo) {
            const tfdtVer = bytes[tfdt.dataStart];
            const decodeTime =
              tfdtVer === 1 ? readUint64BE(dv, tfdt.dataStart + 4) : dv.getUint32(tfdt.dataStart + 4, false);
            const gap = decodeTime - tr.accumulatedTicks;
            if (gap > 0 && gap <= tr.mdhdTimescale * 0.25) {
              tr.samples[tr.samples.length - 1].duration += gap;
              tr.accumulatedTicks += gap;
            }
          }

          let fallbackCursor = sharedMdatCursor;
          for (let ri = 0; ri < truns.length; ri++) {
            const trun = truns[ri];
            const trunVer = bytes[trun.dataStart];
            const trunFlags = dv.getUint32(trun.dataStart, false) & 0xffffff;
            const sampleCount = dv.getUint32(trun.dataStart + 4, false);
            let tp = trun.dataStart + 8;

            let dataCursor = fallbackCursor;
            if (trunFlags & 0x000001) {
              const dataOffset = dv.getInt32(tp, false);
              tp += 4;
              dataCursor = baseDataOffset + dataOffset;
            }
            let firstSampleFlags = defFlags;
            const hasFirstFlags = Boolean(trunFlags & 0x000004);
            if (hasFirstFlags) {
              firstSampleFlags = dv.getUint32(tp, false);
              tp += 4;
            }

            if (dataCursor < 0 || dataCursor > bytes.length) return blob;

            for (let si = 0; si < sampleCount; si++) {
              let dur = defDur;
              if (trunFlags & 0x000100) {
                dur = dv.getUint32(tp, false);
                tp += 4;
              }
              let sz = defSize;
              if (trunFlags & 0x000200) {
                sz = dv.getUint32(tp, false);
                tp += 4;
              }
              let flags = si === 0 && hasFirstFlags ? firstSampleFlags : defFlags;
              if (trunFlags & 0x000400) {
                flags = dv.getUint32(tp, false);
                tp += 4;
              }
              let cto = 0;
              if (trunFlags & 0x000800) {
                cto = trunVer === 0 ? dv.getUint32(tp, false) : dv.getInt32(tp, false);
                tp += 4;
                if (cto !== 0) tr.hasCto = true;
              }

              if (dataCursor + sz > bytes.length) return blob;
              const safeDur = Math.max(1, dur);
              const isSync = !tr.isVideo || tr.samples.length === 0 || (flags & 0x00010000) === 0;
              tr.samples.push({
                duration: safeDur,
                size: sz,
                cto,
                isSync,
                slice: bytes.subarray(dataCursor, dataCursor + sz),
              });
              dataCursor += sz;
              tr.totalSampleBytes += sz;
              tr.accumulatedTicks += safeDur;
            }
            fallbackCursor = dataCursor;
            sharedMdatCursor = dataCursor;
          }
        }
      }

      // Conservar pistas con muestras reales
      let activeTracks = trackList.filter((tr) => tr.samples.length > 0 && tr.totalSampleBytes > 0);
      if (activeTracks.length === 0) return blob;

      // Si disponemos de una fuente AAC-LC directa (.m4a), inyectarla en reemplazo de Opus/audio re-comprimido
      // para garantizar compatibilidad 100% con WhatsApp (que descarta pistas Opus en MP4) en todos los SO/navegadores.
      const videoTrack = activeTracks.find((tr) => tr.isVideo) || null;
      if (aacAudioSource && aacAudioSource.bytes && videoTrack) {
        const videoDurSec =
          videoTrack.accumulatedTicks > 0 && videoTrack.mdhdTimescale > 0
            ? videoTrack.accumulatedTicks / videoTrack.mdhdTimescale
            : expectedDurationMs / 1000;
        const aacTrack = extractAacTrackFromMp4(
          aacAudioSource.bytes,
          aacAudioSource.trimStartSec || 0,
          videoDurSec
        );
        if (aacTrack) {
          activeTracks = [videoTrack, aacTrack];
        }
      }

      // Regularización de fluidez temporal en video:
      // - Video sin audio (isSingleVideo): convierte VFR ruidoso (r_fps 30000/1 con picos por GC/encoder) en CFR limpio exacto.
      // - Video con audio (ej. snowman_code): suaviza micro-tirones en los PTS preservando sincronía exacta con la pista de audio (±45 ms).
      const isSingleVideo = activeTracks.length === 1 && activeTracks[0].isVideo;
      let maxMovieTicks = 1;
      let totalAllSampleBytes = 0;

      function applyUniformCfr(samples, targetTicks) {
        const n = samples.length;
        if (n === 0 || targetTicks <= 0) return 0;
        const base = Math.max(1, Math.floor(targetTicks / n));
        let rem = Math.max(0, targetTicks - base * n);
        let accErr = 0;
        let sum = 0;
        for (let i = 0; i < n; i++) {
          let d = base;
          accErr += rem;
          if (accErr >= n) {
            d += 1;
            accErr -= n;
          }
          samples[i].duration = d;
          sum += d;
        }
        const diff = targetTicks - sum;
        if (diff !== 0 && samples[n - 1].duration + diff >= 1) {
          samples[n - 1].duration += diff;
          sum += diff;
        }
        return sum;
      }

      function smoothAudioSyncedVideoStts(samples, totalTicks, timescale) {
        const n = samples.length;
        if (n < 6 || totalTicks <= n || timescale <= 0) return totalTicks;
        const origPts = new Float64Array(n + 1);
        for (let i = 0; i < n; i++) origPts[i + 1] = origPts[i] + samples[i].duration;

        // Si CFR uniforme se mantiene dentro de ±65 ms de todos los PTS originales (imperceptible en sincronía voz/video),
        // usar CFR puro para eliminar por completo r_fps=30000/1 y cualquier advertencia VFR en reproductores/WhatsApp.
        let maxCfrDrift = 0;
        for (let i = 1; i < n; i++) {
          const uniformPts = (i * totalTicks) / n;
          const d = Math.abs(origPts[i] - uniformPts);
          if (d > maxCfrDrift) maxCfrDrift = d;
        }
        if (maxCfrDrift <= timescale * 0.065) {
          return applyUniformCfr(samples, totalTicks);
        }

        const pts = new Float64Array(origPts);
        const maxDrift = Math.max(1, timescale * 0.045); // Máx ±45 ms respecto al reloj de audio
        const avgDelta = totalTicks / n;
        const minDelta = Math.max(1, Math.floor(avgDelta * 0.45));

        for (let pass = 0; pass < 8; pass++) {
          for (let i = 1; i < n; i++) {
            const smoothed = 0.5 * (pts[i - 1] + pts[i + 1]);
            const clamped = LoveMath.clamp(smoothed, origPts[i] - maxDrift, origPts[i] + maxDrift);
            const lo = pts[i - 1] + minDelta;
            const hi = pts[i + 1] - minDelta;
            pts[i] = lo <= hi ? LoveMath.clamp(clamped, lo, hi) : (pts[i - 1] + pts[i + 1]) * 0.5;
          }
        }

        let prevInt = 0;
        let sum = 0;
        for (let i = 0; i < n; i++) {
          const nextInt = i === n - 1 ? totalTicks : Math.max(prevInt + 1, Math.min(totalTicks - (n - 1 - i), Math.round(pts[i + 1])));
          const d = Math.max(1, nextInt - prevInt);
          samples[i].duration = d;
          prevInt += d;
          sum += d;
        }
        return sum;
      }

      for (let t = 0; t < activeTracks.length; t++) {
        const tr = activeTracks[t];
        tr.finalTrackId = t + 1;
        let totalMediaTicks = tr.accumulatedTicks;
        if (isSingleVideo && tr.samples.length >= 10) {
          let targetTicks = totalMediaTicks;
          if (expectedDurationMs > 0) {
            const actualMediaMs = (totalMediaTicks / tr.mdhdTimescale) * 1000;
            const expectedTicks = Math.max(tr.samples.length, Math.round((expectedDurationMs / 1000) * tr.mdhdTimescale));
            // Si MediaCodec/Chromium comprimió o alargó los timestamps >3%, calibrar a la duración real grabada
            if (actualMediaMs > 0 && (actualMediaMs < expectedDurationMs * 0.97 || actualMediaMs > expectedDurationMs * 1.04)) {
              const ratio = LoveMath.clamp(expectedTicks / totalMediaTicks, 0.5, 3.0);
              targetTicks = Math.max(tr.samples.length, Math.round(totalMediaTicks * ratio));
            }
          }
          totalMediaTicks = applyUniformCfr(tr.samples, targetTicks);
        } else if (tr.isVideo && !isSingleVideo && tr.samples.length >= 10) {
          totalMediaTicks = smoothAudioSyncedVideoStts(tr.samples, totalMediaTicks, tr.mdhdTimescale);
        }
        tr.totalMediaTicks = totalMediaTicks;
        tr.totalMovieTicks = Math.max(1, Math.round((totalMediaTicks / tr.mdhdTimescale) * mvhdTimescale));
        if (tr.totalMovieTicks > maxMovieTicks) maxMovieTicks = tr.totalMovieTicks;
        totalAllSampleBytes += tr.totalSampleBytes;
      }

      // Agrupar muestras en chunks intercalados de ~0.5 s por pista (estándar ISO-BMFF requerido por WhatsApp/Android/iOS)
      const allChunks = [];
      for (let t = 0; t < activeTracks.length; t++) {
        const tr = activeTracks[t];
        tr.chunks = [];
        const chunkSpanTicks = Math.max(1, Math.round(tr.mdhdTimescale * 0.5));
        let curTicks = 0;
        let curChunk = null;
        let chunkAccumTicks = 0;
        for (let i = 0; i < tr.samples.length; i++) {
          const s = tr.samples[i];
          if (!curChunk || chunkAccumTicks >= chunkSpanTicks) {
            curChunk = {
              trackIdx: t,
              isVideo: tr.isVideo,
              startSec: curTicks / tr.mdhdTimescale,
              samples: [],
              byteLength: 0,
              relOffset: 0,
            };
            tr.chunks.push(curChunk);
            allChunks.push(curChunk);
            chunkAccumTicks = 0;
          }
          curChunk.samples.push(s);
          curChunk.byteLength += s.size;
          curTicks += s.duration;
          chunkAccumTicks += s.duration;
        }
      }

      // Intercalar cronológicamente todos los chunks dentro del único mdat
      allChunks.sort((a, b) => {
        const dt = a.startSec - b.startSec;
        if (Math.abs(dt) > 1e-6) return dt;
        return a.trackIdx - b.trackIdx;
      });
      let relCursor = 0;
      for (let i = 0; i < allChunks.length; i++) {
        allChunks[i].relOffset = relCursor;
        relCursor += allChunks[i].byteLength;
      }

      const mvhdCopy = bytes.slice(mvhdBox.start, mvhdBox.end);
      const mvhdDv = new DataView(mvhdCopy.buffer);
      if (mvhdVer === 1) {
        writeUint64BE(mvhdDv, mvhdBox.headerSize + 24, maxMovieTicks);
        if (mvhdCopy.length >= mvhdBox.headerSize + 112) {
          mvhdDv.setUint32(mvhdBox.headerSize + 108, activeTracks.length + 1, false);
        }
      } else {
        mvhdDv.setUint32(mvhdBox.headerSize + 16, Math.min(0xffffffff, maxMovieTicks), false);
        if (mvhdCopy.length >= mvhdBox.headerSize + 100) {
          mvhdDv.setUint32(mvhdBox.headerSize + 96, activeTracks.length + 1, false);
        }
      }

      // Reconstruir cada trak limpio (stts, ctts opcional, stss en video, stsc multi-chunk, stsz, stco placeholder)
      const builtTraks = [];
      for (let t = 0; t < activeTracks.length; t++) {
        const tr = activeTracks[t];
        const srcB = tr.sourceBytes || bytes;
        const samples = tr.samples;

        const tkhdCopy = srcB.slice(tr.tkhdBox.start, tr.tkhdBox.end);
        const tkhdDv = new DataView(tkhdCopy.buffer);
        const tkhdVer = tkhdCopy[tr.tkhdBox.headerSize];
        if (tkhdVer === 1) {
          tkhdDv.setUint32(tr.tkhdBox.headerSize + 20, tr.finalTrackId, false);
          writeUint64BE(tkhdDv, tr.tkhdBox.headerSize + 28, tr.totalMovieTicks);
        } else {
          tkhdDv.setUint32(tr.tkhdBox.headerSize + 12, tr.finalTrackId, false);
          tkhdDv.setUint32(tr.tkhdBox.headerSize + 20, Math.min(0xffffffff, tr.totalMovieTicks), false);
        }

        const mdhdCopy = srcB.slice(tr.mdhdBox.start, tr.mdhdBox.end);
        const mdhdDv = new DataView(mdhdCopy.buffer);
        if (tr.mdhdVer === 1) writeUint64BE(mdhdDv, tr.mdhdBox.headerSize + 24, tr.totalMediaTicks);
        else mdhdDv.setUint32(tr.mdhdBox.headerSize + 16, Math.min(0xffffffff, tr.totalMediaTicks), false);

        const sttsEntries = [];
        for (let i = 0; i < samples.length; i++) {
          const d = samples[i].duration;
          if (sttsEntries.length > 0 && sttsEntries[sttsEntries.length - 1].delta === d) {
            sttsEntries[sttsEntries.length - 1].count++;
          } else {
            sttsEntries.push({ count: 1, delta: d });
          }
        }
        const sttsPayload = new Uint8Array(8 + sttsEntries.length * 8);
        const sttsDv = new DataView(sttsPayload.buffer);
        sttsDv.setUint32(4, sttsEntries.length, false);
        for (let i = 0; i < sttsEntries.length; i++) {
          sttsDv.setUint32(8 + i * 8, sttsEntries[i].count, false);
          sttsDv.setUint32(12 + i * 8, sttsEntries[i].delta, false);
        }
        const sttsBox = buildMp4Box("stts", [sttsPayload]);

        let cttsBox = null;
        if (tr.hasCto) {
          const cttsEntries = [];
          let hasNegative = false;
          for (let i = 0; i < samples.length; i++) {
            const o = samples[i].cto;
            if (o < 0) hasNegative = true;
            if (cttsEntries.length > 0 && cttsEntries[cttsEntries.length - 1].offset === o) {
              cttsEntries[cttsEntries.length - 1].count++;
            } else {
              cttsEntries.push({ count: 1, offset: o });
            }
          }
          const cttsPayload = new Uint8Array(8 + cttsEntries.length * 8);
          const cttsDv = new DataView(cttsPayload.buffer);
          cttsPayload[0] = hasNegative ? 1 : 0;
          cttsDv.setUint32(4, cttsEntries.length, false);
          for (let i = 0; i < cttsEntries.length; i++) {
            cttsDv.setUint32(8 + i * 8, cttsEntries[i].count, false);
            if (hasNegative) cttsDv.setInt32(12 + i * 8, cttsEntries[i].offset, false);
            else cttsDv.setUint32(12 + i * 8, cttsEntries[i].offset >>> 0, false);
          }
          cttsBox = buildMp4Box("ctts", [cttsPayload]);
        }

        let stssBox = null;
        if (tr.isVideo) {
          const syncIndices = [];
          for (let i = 0; i < samples.length; i++) {
            if (samples[i].isSync) syncIndices.push(i + 1);
          }
          if (syncIndices.length > 0 && syncIndices.length < samples.length) {
            const stssPayload = new Uint8Array(8 + syncIndices.length * 4);
            const stssDv = new DataView(stssPayload.buffer);
            stssDv.setUint32(4, syncIndices.length, false);
            for (let i = 0; i < syncIndices.length; i++) {
              stssDv.setUint32(8 + i * 4, syncIndices[i], false);
            }
            stssBox = buildMp4Box("stss", [stssPayload]);
          }
        }

        // stsc run-length encoded para todos los chunks intercalados de esta pista
        const stscEntries = [];
        for (let ci = 0; ci < tr.chunks.length; ci++) {
          const spc = tr.chunks[ci].samples.length;
          if (stscEntries.length === 0 || stscEntries[stscEntries.length - 1].spc !== spc) {
            stscEntries.push({ firstChunk: ci + 1, spc });
          }
        }
        const stscPayload = new Uint8Array(8 + stscEntries.length * 12);
        const stscDv = new DataView(stscPayload.buffer);
        stscDv.setUint32(4, stscEntries.length, false);
        for (let i = 0; i < stscEntries.length; i++) {
          stscDv.setUint32(8 + i * 12, stscEntries[i].firstChunk, false);
          stscDv.setUint32(12 + i * 12, stscEntries[i].spc, false);
          stscDv.setUint32(16 + i * 12, 1, false);
        }
        const stscBox = buildMp4Box("stsc", [stscPayload]);

        const stszPayload = new Uint8Array(12 + samples.length * 4);
        const stszDv = new DataView(stszPayload.buffer);
        stszDv.setUint32(4, 0, false);
        stszDv.setUint32(8, samples.length, false);
        for (let i = 0; i < samples.length; i++) {
          stszDv.setUint32(12 + i * 4, samples[i].size, false);
        }
        const stszBox = buildMp4Box("stsz", [stszPayload]);

        const stcoPayload = new Uint8Array(8 + tr.chunks.length * 4);
        new DataView(stcoPayload.buffer).setUint32(4, tr.chunks.length, false);
        const stcoBox = buildMp4Box("stco", [stcoPayload]);

        const stblParts = [srcB.subarray(tr.stsdBox.start, tr.stsdBox.end), sttsBox];
        if (cttsBox) stblParts.push(cttsBox);
        if (stssBox) stblParts.push(stssBox);
        stblParts.push(stscBox, stszBox, stcoBox);
        const newStbl = buildMp4Box("stbl", stblParts);

        const minfParts = [];
        for (let i = 0; i < tr.minfChildren.length; i++) {
          const c = tr.minfChildren[i];
          if (c.type === "stbl") minfParts.push(newStbl);
          else minfParts.push(srcB.subarray(c.start, c.end));
        }
        const newMinf = buildMp4Box("minf", minfParts);

        const mdiaParts = [];
        for (let i = 0; i < tr.mdiaChildren.length; i++) {
          const c = tr.mdiaChildren[i];
          if (c.type === "mdhd") mdiaParts.push(mdhdCopy);
          else if (c.type === "minf") mdiaParts.push(newMinf);
          else mdiaParts.push(srcB.subarray(c.start, c.end));
        }
        const newMdia = buildMp4Box("mdia", mdiaParts);

        const trakParts = [];
        for (let i = 0; i < tr.trakChildren.length; i++) {
          const c = tr.trakChildren[i];
          if (c.type === "tkhd") trakParts.push(tkhdCopy);
          else if (c.type === "mdia") trakParts.push(newMdia);
          else if (c.type !== "edts") trakParts.push(srcB.subarray(c.start, c.end));
        }
        builtTraks.push(buildMp4Box("trak", trakParts));
      }

      const moovParts = [mvhdCopy, ...builtTraks];
      for (let i = 0; i < moovChildren.length; i++) {
        const c = moovChildren[i];
        if (c.type !== "mvhd" && c.type !== "trak" && c.type !== "mvex") {
          moovParts.push(bytes.subarray(c.start, c.end));
        }
      }
      const newMoov = buildMp4Box("moov", moovParts);

      // ftyp estándar compatible con WhatsApp, Android, iOS, Telegram, KDE, VLC y navegadores
      const ftypPayload = new Uint8Array([
        0x69, 0x73, 0x6f, 0x6d, // isom
        0x00, 0x00, 0x02, 0x00, // minor_version 512
        0x69, 0x73, 0x6f, 0x6d, // isom
        0x69, 0x73, 0x6f, 0x32, // iso2
        0x61, 0x76, 0x63, 0x31, // avc1
        0x6d, 0x70, 0x34, 0x31, // mp41
      ]);
      const newFtyp = buildMp4Box("ftyp", [ftypPayload]);

      const mdatHeaderSize = 8;
      const mdatDataOffset = newFtyp.length + newMoov.length + mdatHeaderSize;
      if (mdatDataOffset + totalAllSampleBytes > 0xffffffff) return blob;

      // Parchear todos los offsets stco de cada trak con las posiciones intercaladas dentro de mdat
      let patchedCount = 0;
      const patchTrakStco = (bufArr, s, e, chunks) => {
        const list = parseMp4Boxes(bufArr, s, e);
        for (let i = 0; i < list.length; i++) {
          const b = list[i];
          if (b.type === "stco") {
            const stcoDv = new DataView(bufArr.buffer, bufArr.byteOffset);
            for (let ci = 0; ci < chunks.length; ci++) {
              stcoDv.setUint32(b.dataStart + 8 + ci * 4, mdatDataOffset + chunks[ci].relOffset, false);
            }
            return true;
          }
          if (b.type === "mdia" || b.type === "minf" || b.type === "stbl") {
            if (patchTrakStco(bufArr, b.dataStart, b.end, chunks)) return true;
          }
        }
        return false;
      };
      const newMoovBoxes = parseMp4Boxes(newMoov, 8, newMoov.length);
      let trackIdx = 0;
      for (let i = 0; i < newMoovBoxes.length; i++) {
        const b = newMoovBoxes[i];
        if (b.type === "trak" && trackIdx < activeTracks.length) {
          if (patchTrakStco(newMoov, b.dataStart, b.end, activeTracks[trackIdx].chunks)) patchedCount++;
          trackIdx++;
        }
      }
      if (patchedCount !== activeTracks.length) return blob;

      const mdatTotal = mdatHeaderSize + totalAllSampleBytes;
      if (mdatTotal > 0xffffffff) return blob;

      const out = new Uint8Array(newFtyp.length + newMoov.length + mdatTotal);
      let outPos = 0;
      out.set(newFtyp, outPos);
      outPos += newFtyp.length;
      out.set(newMoov, outPos);
      outPos += newMoov.length;
      const outDv = new DataView(out.buffer);
      outDv.setUint32(outPos, mdatTotal, false);
      out[outPos + 4] = 0x6d; // m
      out[outPos + 5] = 0x64; // d
      out[outPos + 6] = 0x61; // a
      out[outPos + 7] = 0x74; // t
      outPos += 8;
      for (let ci = 0; ci < allChunks.length; ci++) {
        const chSamples = allChunks[ci].samples;
        for (let i = 0; i < chSamples.length; i++) {
          out.set(chSamples[i].slice, outPos);
          outPos += chSamples[i].slice.length;
        }
      }

      return new Blob([out], { type: "video/mp4" });
    } catch {
      return blob;
    }
  }

  function restartSceneFromBeginning(opts = null) {
    // Liberar foco de cualquier input/botón (ej. input de duración personalizada) para que nada bloquee el reinicio
    const active = document.activeElement;
    if (active && active !== document.body && typeof active.blur === "function") {
      try { active.blur(); } catch {}
    }
    if (customExporter && typeof customExporter.restart === "function") {
      try {
        customExporter.restart(opts || { recording: false, durationSec: 0, format: "" });
        return;
      } catch (err) {
        console.error("Error en customExporter.restart:", err);
      }
    }
    const replayBtn =
      document.getElementById("btn-replay") ||
      document.getElementById("btnRestart") ||
      document.getElementById("btnReplayDrawer");
    if (replayBtn) {
      try {
        replayBtn.click();
        return;
      } catch (err) {
        console.error("Error reiniciando vía botón:", err);
      }
    }
    try {
      window.dispatchEvent(new KeyboardEvent("keydown", { key: "r", code: "KeyR", bubbles: true }));
    } catch {}
  }

  function waitAnimationFrames(count, callback) {
    let left = Math.max(1, count | 0);
    function tick() {
      if (--left <= 0) {
        callback();
      } else {
        requestAnimationFrame(tick);
      }
    }
    requestAnimationFrame(tick);
  }

  // ---- Codificador GIF89a animado puro en JS (mediana-corte perceptual 256 colores + Bayer 4x4 + LZW) ----
  function buildMedianCutPalette(framesRgba, width, height) {
    const histWeight = new Float64Array(32768);
    const histCount = new Uint32Array(32768);
    const histR = new Float64Array(32768);
    const histG = new Float64Array(32768);
    const histB = new Float64Array(32768);
    const totalPixels = width * height;
    // Muestreo fino para no saltar partículas brillantes de 1-2 px
    const pixelStep = totalPixels > 320000 ? 2 : 1;
    const sampleCount = Math.min(framesRgba.length, 18);
    for (let s = 0; s < sampleCount; s++) {
      const fIdx = sampleCount === 1 ? 0 : Math.floor((s * (framesRgba.length - 1)) / (sampleCount - 1));
      const data = framesRgba[fIdx];
      for (let p = 0; p < totalPixels; p += pixelStep) {
        const off = p * 4;
        const r = data[off];
        const g = data[off + 1];
        const b = data[off + 2];
        const idx = ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3);
        // Ponderación perceptual: protege partículas brillantes/saturadas frente al 85% de fondo oscuro
        const maxC = r > g ? (r > b ? r : b) : (g > b ? g : b);
        const minC = r < g ? (r < b ? r : b) : (g < b ? g : b);
        const weight = 1 + ((maxC + (maxC - minC)) >> 5);
        histWeight[idx] += weight;
        histCount[idx]++;
        histR[idx] += r;
        histG[idx] += g;
        histB[idx] += b;
      }
    }

    const entries = [];
    for (let i = 0; i < 32768; i++) {
      const cnt = histCount[i];
      if (cnt > 0) {
        entries.push({
          r: histR[i] / cnt,
          g: histG[i] / cnt,
          b: histB[i] / cnt,
          weight: histWeight[i],
        });
      }
    }

    if (entries.length === 0) {
      entries.push({ r: 0, g: 0, b: 0, weight: 1 });
    }

    function makeBox(items) {
      let rMin = 255, rMax = 0, gMin = 255, gMax = 0, bMin = 255, bMax = 0, total = 0;
      for (let i = 0; i < items.length; i++) {
        const c = items[i];
        if (c.r < rMin) rMin = c.r;
        if (c.r > rMax) rMax = c.r;
        if (c.g < gMin) gMin = c.g;
        if (c.g > gMax) gMax = c.g;
        if (c.b < bMin) bMin = c.b;
        if (c.b > bMax) bMax = c.b;
        total += c.weight;
      }
      const rSpan = rMax - rMin;
      const gSpan = gMax - gMin;
      const bSpan = bMax - bMin;
      // Ponderación perceptual por canal (verde más sensible al ojo humano)
      const wr = rSpan * 0.85;
      const wg = gSpan * 1.15;
      const wb = bSpan * 0.72;
      const maxSpan = Math.max(wr, wg, wb);
      const splitCh = wr >= wg && wr >= wb ? "r" : wg >= wb ? "g" : "b";
      return { items, total, maxSpan, splitCh };
    }

    const boxes = [makeBox(entries)];
    while (boxes.length < 256) {
      let bestIdx = -1;
      let bestScore = 0;
      for (let i = 0; i < boxes.length; i++) {
        const b = boxes[i];
        if (b.items.length < 2 || b.maxSpan < 1e-3) continue;
        // Exponente 0.55 equilibra cobertura de fondo oscuro con riqueza de detalles brillantes
        const score = Math.pow(b.total, 0.55) * b.maxSpan;
        if (score > bestScore) {
          bestScore = score;
          bestIdx = i;
        }
      }
      if (bestIdx === -1) break;
      const box = boxes[bestIdx];
      const ch = box.splitCh;
      box.items.sort((a, b) => a[ch] - b[ch]);
      const half = box.total * 0.5;
      let acc = 0;
      let split = 1;
      for (let i = 0; i < box.items.length - 1; i++) {
        acc += box.items[i].weight;
        if (acc >= half) {
          split = i + 1;
          break;
        }
      }
      boxes.splice(bestIdx, 1, makeBox(box.items.slice(0, split)), makeBox(box.items.slice(split)));
    }

    const palette = new Uint8Array(768);
    const palCount = Math.min(256, boxes.length);
    for (let i = 0; i < palCount; i++) {
      const items = boxes[i].items;
      let rSum = 0, gSum = 0, bSum = 0, tot = 0;
      for (let j = 0; j < items.length; j++) {
        const c = items[j];
        rSum += c.r * c.weight;
        gSum += c.g * c.weight;
        bSum += c.b * c.weight;
        tot += c.weight;
      }
      palette[i * 3] = Math.min(255, Math.max(0, Math.round(rSum / tot)));
      palette[i * 3 + 1] = Math.min(255, Math.max(0, Math.round(gSum / tot)));
      palette[i * 3 + 2] = Math.min(255, Math.max(0, Math.round(bSum / tot)));
    }

    return { palette, palCount };
  }

  function createByteChunkWriter(chunkSize = 65536) {
    const chunks = [];
    let cur = new Uint8Array(chunkSize);
    let pos = 0;

    function flush() {
      if (pos > 0) {
        chunks.push(cur.subarray(0, pos));
        cur = new Uint8Array(chunkSize);
        pos = 0;
      }
    }

    function pushByte(b) {
      if (pos >= cur.length) flush();
      cur[pos++] = b;
    }

    function pushBytes(arr, len = arr.length) {
      let off = 0;
      while (off < len) {
        const space = cur.length - pos;
        if (space === 0) {
          flush();
          continue;
        }
        const n = Math.min(space, len - off);
        for (let i = 0; i < n; i++) cur[pos + i] = arr[off + i];
        pos += n;
        off += n;
      }
    }

    function toBlob(type) {
      flush();
      return new Blob(chunks, { type });
    }

    return { pushByte, pushBytes, toBlob };
  }

  function encodeLzwGif(indexedPixels, writer) {
    const minCodeSize = 8;
    const clearCode = 256;
    const eoiCode = 257;
    writer.pushByte(minCodeSize);

    const subBlock = new Uint8Array(256);
    let subLen = 0;
    let bitBuf = 0;
    let bitCount = 0;

    function flushSubBlock() {
      if (subLen > 0) {
        writer.pushByte(subLen);
        writer.pushBytes(subBlock, subLen);
        subLen = 0;
      }
    }

    function writeCode(code, size) {
      bitBuf |= code << bitCount;
      bitCount += size;
      while (bitCount >= 8) {
        subBlock[subLen++] = bitBuf & 0xff;
        bitBuf >>= 8;
        bitCount -= 8;
        if (subLen === 255) flushSubBlock();
      }
    }

    const HSIZE = 5003;
    const hKeys = new Int32Array(HSIZE);
    const hVals = new Int32Array(HSIZE);
    hKeys.fill(-1);

    let codeSize = minCodeSize + 1;
    let nextCode = eoiCode + 1;

    function clearTable() {
      hKeys.fill(-1);
      codeSize = minCodeSize + 1;
      nextCode = eoiCode + 1;
    }

    writeCode(clearCode, codeSize);
    let prefix = indexedPixels[0];

    for (let i = 1; i < indexedPixels.length; i++) {
      const k = indexedPixels[i];
      const fcode = (prefix << 8) | k;
      let h = ((k << 4) ^ prefix) % HSIZE;
      if (h < 0) h += HSIZE;
      let found = -1;

      while (hKeys[h] !== -1) {
        if (hKeys[h] === fcode) {
          found = hVals[h];
          break;
        }
        h = (h + 1) % HSIZE;
      }

      if (found !== -1) {
        prefix = found;
      } else {
        writeCode(prefix, codeSize);
        if (nextCode < 4096) {
          hKeys[h] = fcode;
          hVals[h] = nextCode;
          if (nextCode === (1 << codeSize) && codeSize < 12) {
            codeSize++;
          }
          nextCode++;
        } else {
          writeCode(clearCode, codeSize);
          clearTable();
        }
        prefix = k;
      }
    }

    writeCode(prefix, codeSize);
    writeCode(eoiCode, codeSize);
    if (bitCount > 0) {
      subBlock[subLen++] = bitBuf & 0xff;
    }
    flushSubBlock();
    writer.pushByte(0x00); // Fin de bloques de imagen
  }

  function encodeAnimatedGif(framesRgba, width, height, frameDelaysCs) {
    const { palette, palCount } = buildMedianCutPalette(framesRgba, width, height);
    // LUT 6-6-6 (262k entradas) = 8x mayor precisión cromática en halos y partículas
    const lut = new Int16Array(262144);
    lut.fill(-1);

    // Matriz Bayer 4x4 centrada en [-5..+5] para suavizar banding de bloom sin meter ruido en fondos negros
    const bayer4 = new Int8Array([
      -5, 2, -3, 4,
      5, -2, 3, -4,
      -3, 4, -5, 2,
      3, -4, 5, -2,
    ]);

    function mapPixel(r, g, b) {
      const key = ((r >> 2) << 12) | ((g >> 2) << 6) | (b >> 2);
      let idx = lut[key];
      if (idx !== -1) return idx;
      let best = 0;
      let bestDist = 1e12;
      for (let i = 0; i < palCount; i++) {
        const pr = palette[i * 3];
        const pg = palette[i * 3 + 1];
        const pb = palette[i * 3 + 2];
        const dr = r - pr;
        const dg = g - pg;
        const db = b - pb;
        // Distancia perceptual Redmean
        const rMean = (r + pr) >> 1;
        const d = (((512 + rMean) * dr * dr) >> 8) + 4 * dg * dg + (((767 - rMean) * db * db) >> 8);
        if (d < bestDist) {
          bestDist = d;
          best = i;
          if (d === 0) break;
        }
      }
      lut[key] = best;
      return best;
    }

    const writer = createByteChunkWriter(131072);
    // Cabecera GIF89a + Logical Screen Descriptor
    writer.pushBytes([
      0x47, 0x49, 0x46, 0x38, 0x39, 0x61,
      width & 0xff, (width >> 8) & 0xff,
      height & 0xff, (height >> 8) & 0xff,
      0xf7, 0x00, 0x00,
    ]);
    // Global Color Table (256 colores)
    writer.pushBytes(palette, 768);
    // NETSCAPE2.0 (loop infinito)
    writer.pushBytes([
      0x21, 0xff, 0x0b,
      0x4e, 0x45, 0x54, 0x53, 0x43, 0x41, 0x50, 0x45, 0x32, 0x2e, 0x30,
      0x03, 0x01, 0x00, 0x00, 0x00,
    ]);

    const totalPixels = width * height;
    const indexed = new Uint8Array(totalPixels);
    const isDelayArray = Array.isArray(frameDelaysCs);
    const defaultDelayCs = isDelayArray ? 7 : Math.max(2, frameDelaysCs || 7);

    for (let f = 0; f < framesRgba.length; f++) {
      const data = framesRgba[f];
      for (let y = 0; y < height; y++) {
        const bRow = (y & 3) << 2;
        const rowOff = y * width;
        for (let x = 0; x < width; x++) {
          const p = rowOff + x;
          const off = p << 2;
          let r = data[off];
          let g = data[off + 1];
          let b = data[off + 2];
          if (r + g + b > 24) {
            const dth = bayer4[bRow | (x & 3)];
            r = r + dth; r = r < 0 ? 0 : r > 255 ? 255 : r;
            g = g + dth; g = g < 0 ? 0 : g > 255 ? 255 : g;
            b = b + dth; b = b < 0 ? 0 : b > 255 ? 255 : b;
          }
          indexed[p] = mapPixel(r, g, b);
        }
      }
      const dCs = Math.max(2, Math.min(65535, isDelayArray ? (frameDelaysCs[f] || defaultDelayCs) : defaultDelayCs));
      // Graphic Control Extension + Image Descriptor
      writer.pushBytes([
        0x21, 0xf9, 0x04, 0x00, dCs & 0xff, (dCs >> 8) & 0xff, 0x00, 0x00,
        0x2c, 0x00, 0x00, 0x00, 0x00, width & 0xff, (width >> 8) & 0xff, height & 0xff, (height >> 8) & 0xff, 0x00,
      ]);
      // LZW Image Data
      encodeLzwGif(indexed, writer);
    }

    writer.pushByte(0x3b); // Trailer GIF
    return writer.toBlob("image/gif");
  }

  function createStudioModalControl() {
    if (studioInstance) return studioInstance;

    const btn = document.createElement("button");
    btn.className = "love-menu-trigger";
    btn.type = "button";
    btn.setAttribute("aria-haspopup", "dialog");
    btn.setAttribute("aria-expanded", "false");
    btn.title = "Abrir menú de edición, controles y descargas";

    const iconSvg =
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<line x1="4" y1="7" x2="20" y2="7"/>' +
      '<circle cx="9" cy="7" r="2"/>' +
      '<line x1="4" y1="12" x2="20" y2="12"/>' +
      '<circle cx="15" cy="12" r="2"/>' +
      '<line x1="4" y1="17" x2="20" y2="17"/>' +
      '<circle cx="10" cy="17" r="2"/>' +
      "</svg>";

    const defaultMarkup = `${iconSvg}<span>Menú</span>`;
    btn.innerHTML = defaultMarkup;

    const backdrop = document.createElement("div");
    backdrop.className = "love-modal-backdrop";
    backdrop.setAttribute("role", "dialog");
    backdrop.setAttribute("aria-modal", "true");
    backdrop.setAttribute("aria-label", "Menú de escena");

    const modal = document.createElement("div");
    modal.className = "love-modal";

    const handle = document.createElement("div");
    handle.className = "love-modal-handle";
    handle.setAttribute("aria-hidden", "true");

    const head = document.createElement("div");
    head.className = "love-modal-head";
    const headText = document.createElement("div");
    headText.className = "love-modal-head-text";
    const titleEl = document.createElement("div");
    titleEl.className = "love-modal-title";
    titleEl.textContent = (document.title || "Escena").split("—")[0].trim();
    const subEl = document.createElement("div");
    subEl.className = "love-modal-sub";
    subEl.textContent = "Controles y descargas en un solo lugar";
    headText.appendChild(titleEl);
    headText.appendChild(subEl);

    const closeBtn = document.createElement("button");
    closeBtn.className = "love-modal-close";
    closeBtn.type = "button";
    closeBtn.setAttribute("aria-label", "Cerrar menú");
    closeBtn.textContent = "✕";

    head.appendChild(headText);
    head.appendChild(closeBtn);

    const tabsBar = document.createElement("div");
    tabsBar.className = "love-modal-tabs";
    tabsBar.setAttribute("role", "tablist");

    const body = document.createElement("div");
    body.className = "love-modal-body";

    const editPane = document.createElement("div");
    editPane.className = "love-modal-pane";
    editPane.dataset.pane = "edit";
    editPane.hidden = true;

    const controlsPane = document.createElement("div");
    controlsPane.className = "love-modal-pane";
    controlsPane.dataset.pane = "controls";
    controlsPane.hidden = true;
    const controlsSlot = document.createElement("div");
    controlsSlot.className = "love-controls-slot";
    controlsPane.appendChild(controlsSlot);

    const downloadPane = document.createElement("div");
    downloadPane.className = "love-modal-pane";
    downloadPane.dataset.pane = "download";
    downloadPane.hidden = true;

    const menu = document.createElement("div");
    menu.className = "love-export-list";
    menu.setAttribute("role", "menu");
    downloadPane.appendChild(menu);

    body.appendChild(editPane);
    body.appendChild(controlsPane);
    body.appendChild(downloadPane);

    modal.appendChild(handle);
    modal.appendChild(head);
    modal.appendChild(tabsBar);
    modal.appendChild(body);
    backdrop.appendChild(modal);

    let modalOpen = false;
    let activeTab = "";
    let hasAdoptedDrawer = false;
    let hasRenderedCustomEditor = false;
    let statusResetTimer = 0;
    let activeVideoStop = null;
    let activeGifCancel = null;
    let customDurationSec = 20;

    const isShareViewOnly = /[?&]view=1\b/i.test(window.location.search || "");

    function isRecordingBusy() {
      return Boolean(activeVideoStop || activeGifCancel);
    }

    function setBtnStatus(label, revertMs = 1800) {
      clearTimeout(statusResetTimer);
      btn.innerHTML = `${iconSvg}<span>${label}</span>`;
      if (revertMs > 0) {
        statusResetTimer = setTimeout(() => {
          if (!isRecordingBusy()) {
            btn.innerHTML = defaultMarkup;
            btn.disabled = false;
          }
        }, revertMs);
      }
    }

    function adoptScenePanels() {
      document.body.classList.add("love-studio-active");

      // 1) Adoptar #editorDrawer existente (preservando TODOS los listeners e IDs)
      if (!hasAdoptedDrawer && !isShareViewOnly) {
        const drawer = document.querySelector("#editorDrawer, aside.editor-drawer");
        if (drawer) {
          const dTitle = drawer.querySelector(".drawer-title");
          const dSub = drawer.querySelector(".drawer-sub");
          if (dTitle && dTitle.textContent.trim()) titleEl.textContent = dTitle.textContent.trim();
          if (dSub && dSub.textContent.trim()) subEl.textContent = dSub.textContent.trim();

          const movable = Array.from(drawer.children).filter(
            (ch) => !ch.classList.contains("drawer-header")
          );
          if (movable.length > 0) {
            movable.forEach((node) => editPane.appendChild(node));
            hasAdoptedDrawer = true;
          }
        }
      }

      // 2) Renderizar editor ligero registrado vía LoveSceneUI.registerEditor()
      if (!hasRenderedCustomEditor && customEditorConfig && typeof customEditorConfig.render === "function" && !isShareViewOnly) {
        if (customEditorConfig.title) titleEl.textContent = customEditorConfig.title;
        if (customEditorConfig.subtitle) subEl.textContent = customEditorConfig.subtitle;
        const wrap = document.createElement("div");
        wrap.className = "love-mini-editor";
        customEditorConfig.render(wrap);
        editPane.appendChild(wrap);
        hasRenderedCustomEditor = true;
      }

      // 3) Adoptar .phase-bar (ej. Sakura 3D) y cualquier nav.controls / .controls dentro del modal
      const phaseBar = document.querySelector("body > .phase-bar");
      if (phaseBar && !controlsSlot.contains(phaseBar)) {
        controlsSlot.prepend(phaseBar);
      }
      const ctrls = document.querySelector("body > nav.controls, body > .controls");
      if (ctrls && !controlsSlot.contains(ctrls)) {
        controlsSlot.appendChild(ctrls);
      }
    }

    function hasEditContent() {
      return !isShareViewOnly && editPane.childElementCount > 0;
    }

    function hasControlsContent() {
      return controlsSlot.querySelector("button, .phase-chip") !== null;
    }

    function selectTab(tabId) {
      activeTab = tabId;
      editPane.hidden = tabId !== "edit";
      controlsPane.hidden = tabId !== "controls";
      downloadPane.hidden = tabId !== "download";
      tabsBar.querySelectorAll(".love-modal-tab").forEach((t) => {
        const isOn = t.dataset.tab === tabId;
        t.classList.toggle("active", isOn);
        t.setAttribute("aria-selected", String(isOn));
      });
      if (tabId === "download") {
        rebuildMenuItems();
      }
      body.scrollTop = 0;
    }

    function buildTabs() {
      adoptScenePanels();
      const tabs = [];
      if (hasEditContent()) tabs.push({ id: "edit", label: "✨ Editar" });
      if (hasControlsContent()) tabs.push({ id: "controls", label: "🎮 Controles" });
      tabs.push({ id: "download", label: "⬇ Descargar" });

      tabsBar.innerHTML = "";
      tabs.forEach((t) => {
        const tb = document.createElement("button");
        tb.className = "love-modal-tab";
        tb.type = "button";
        tb.dataset.tab = t.id;
        tb.setAttribute("role", "tab");
        tb.textContent = t.label;
        tb.addEventListener("pointerdown", (e) => e.stopPropagation());
        tb.addEventListener("click", (e) => {
          e.stopPropagation();
          selectTab(t.id);
        });
        tabsBar.appendChild(tb);
      });

      const valid = tabs.some((t) => t.id === activeTab);
      const nextTab = valid ? activeTab : tabs[0].id;
      selectTab(nextTab);

      if (hasEditContent()) {
        if (subEl.textContent === "Controles y descargas en un solo lugar") {
          subEl.textContent = "Edita, controla y descarga sin saturar la pantalla";
        }
      } else {
        subEl.textContent = "Obra original · Controles y descargas HD";
      }
    }

    function openMenu() {
      buildTabs();
      modalOpen = true;
      backdrop.classList.add("open");
      btn.classList.add("active");
      btn.setAttribute("aria-expanded", "true");
      window.dispatchEvent(new CustomEvent("love:modal-toggle", { detail: { open: true, tab: activeTab } }));
    }

    function closeMenu() {
      modalOpen = false;
      backdrop.classList.remove("open");
      btn.classList.remove("active");
      btn.setAttribute("aria-expanded", "false");
      window.dispatchEvent(new CustomEvent("love:modal-toggle", { detail: { open: false, tab: activeTab } }));
    }

    function stopActiveRecording() {
      if (activeVideoStop) {
        activeVideoStop();
      }
      if (activeGifCancel) {
        activeGifCancel();
      }
    }

    async function exportHtml() {
      closeMenu();
      const filename = getSceneFilename();
      setBtnStatus("Preparando HTML…", 0);
      try {
        if (IS_EMBEDDED && window.parent && window.parent !== window) {
          window.parent.postMessage({ type: "love:download-scene", file: filename }, "*");
        } else {
          const standaloneHtml = await buildStandaloneHtml();
          triggerBlobDownload(standaloneHtml, filename);
        }
        setBtnStatus("✓ HTML listo");
      } catch (err) {
        console.error("Error exportando HTML:", err);
        setBtnStatus("Error HTML");
      }
    }

    async function exportImage(format) {
      closeMenu();
      const map = {
        png: { mime: "image/png", ext: "png", quality: undefined, label: "PNG" },
        jpg: { mime: "image/jpeg", ext: "jpg", quality: 0.97, label: "JPG" },
        webp: { mime: "image/webp", ext: "webp", quality: 0.96, label: "WebP" },
      };
      const cfg = map[format] || map.png;
      setBtnStatus(`Capturando ${cfg.label}…`, 0);
      try {
        const canvas = await captureSceneAsCanvas();
        let dataUrl = canvas.toDataURL(cfg.mime, cfg.quality);
        let finalExt = cfg.ext;
        // Fallback si el navegador no soporta codificar WebP
        if (cfg.ext === "webp" && !dataUrl.startsWith("data:image/webp")) {
          dataUrl = canvas.toDataURL("image/png");
          finalExt = "png";
        }
        const filename = `${getSceneBaseName()}.${finalExt}`;
        deliverDataUrl(dataUrl, filename);
        setBtnStatus(`✓ ${finalExt.toUpperCase()} listo`);
      } catch (err) {
        console.error(`Error exportando ${cfg.label}:`, err);
        setBtnStatus(`Error ${cfg.label}`);
      }
    }

    async function startVideoRecording(durationSec) {
      closeMenu();
      if (isRecordingBusy()) {
        stopActiveRecording();
        return;
      }

      const supportedFormats = getSupportedVideoFormats(false);
      const supportedAudioFormats = getSupportedVideoFormats(true);
      const fmt = supportedFormats[0] || supportedAudioFormats[0] || null;
      const src = findPrimaryCanvas();
      const hasCustom = Boolean(customExporter && typeof customExporter.drawVideoFrame === "function");
      if (!fmt || (!src && !hasCustom)) {
        setBtnStatus("MP4 no soportado", 2200);
        return;
      }

      // Preparar/desbloquear audio ANTES de abrir MediaRecorder (con timeout de seguridad para jamás quedar colgado)
      if (customExporter && typeof customExporter.prepareAudioForRecording === "function") {
        setBtnStatus("Preparando audio…", 0);
        try {
          await Promise.race([
            Promise.resolve(customExporter.prepareAudioForRecording()),
            new Promise((resolve) => setTimeout(resolve, 3000)),
          ]);
        } catch (err) {
          console.error("Error preparando audio:", err);
        }
      }

      // Reiniciar la escena ANTES de iniciar el stream y esperar 2 rAF para garantizar que el canvas ya pintó t=0 real
      restartSceneFromBeginning({ recording: true, durationSec, format: "video" });

      waitAnimationFrames(2, () => {
        try {
        let targetW;
        let targetH;
        if (hasCustom && typeof customExporter.getVideoSize === "function") {
          const sz = customExporter.getVideoSize();
          targetW = sz.width;
          targetH = sz.height;
        } else if (src) {
          targetW = src.width || Math.round(window.innerWidth * (window.devicePixelRatio || 1));
          targetH = src.height || Math.round(window.innerHeight * (window.devicePixelRatio || 1));
        } else {
          targetW = 1920;
          targetH = 1080;
        }

        // Presupuesto HD calibrado por área de píxeles y fluidez real-time (sin ahogar el encoder H.264):
        // - Móvil: hasta 1280px lado largo / 0.95M px @ 4.5-7.5 Mbps (30 FPS)
        // - Escritorio: Full HD real hasta 1920px / 2.1M px (1920x1080 o 1080x1920) @ 6.5-12 Mbps (60 FPS)
        const isCompactMobile =
          window.innerWidth <= 768 ||
          (typeof window.matchMedia === "function" && window.matchMedia("(pointer: coarse)").matches);
        const maxLongDim = isCompactMobile ? 1280 : 1920;
        const maxArea = isCompactMobile ? 950000 : 2100000;
        if (targetW > maxLongDim || targetH > maxLongDim) {
          const ratio = Math.min(maxLongDim / targetW, maxLongDim / targetH);
          targetW = Math.round(targetW * ratio);
          targetH = Math.round(targetH * ratio);
        }
        if (targetW * targetH > maxArea) {
          const ratio = Math.sqrt(maxArea / (targetW * targetH));
          targetW = Math.round(targetW * ratio);
          targetH = Math.round(targetH * ratio);
        }
        targetW = Math.max(2, targetW - (targetW % 2));
        targetH = Math.max(2, targetH - (targetH % 2));

        const targetArea = targetW * targetH;
        const targetBitrate = isCompactMobile
          ? Math.round(LoveMath.clamp(targetArea * 5.2, 4200000, 7500000))
          : Math.round(LoveMath.clamp(targetArea * 5.6, 6500000, 12000000));

        const targetFps = isCompactMobile ? 30 : 60;
        const frameIntervalMs = 1000 / targetFps;
        const targetMs = durationSec > 0 ? durationSec * 1000 : 0;

        const overlayTitleEl = document.getElementById("text");
        const hasOverlayText = Boolean(overlayTitleEl && overlayTitleEl.textContent.trim());
        let isOpaqueSrc = false;
        if (src) {
          try {
            const sctx = src.getContext("2d");
            const attrs = sctx && typeof sctx.getContextAttributes === "function" ? sctx.getContextAttributes() : null;
            isOpaqueSrc = Boolean(attrs && attrs.alpha === false);
          } catch {
            isOpaqueSrc = false;
          }
        }

        // Captura directa cero-copia sobre el canvas visible de la escena cuando coincide con el presupuesto HD:
        // elimina drawImage + fillRect + readback en el hilo principal y permite 60 FPS fluidos nativos desde el compositor GPU.
        const canDirectCapture = Boolean(
          !hasCustom &&
          !hasOverlayText &&
          src &&
          isOpaqueSrc &&
          src.width >= 2 &&
          src.height >= 2 &&
          src.width % 2 === 0 &&
          src.height % 2 === 0 &&
          src.width <= maxLongDim &&
          src.height <= maxLongDim &&
          src.width * src.height <= maxArea
        );

        let recCanvas = null;
        let recCtx = null;
        const bg = getSceneBgColor();

        function paintRecCanvas() {
          if (!recCtx) return;
          if (hasCustom) {
            customExporter.drawVideoFrame(recCtx, targetW, targetH);
          } else {
            if (!isOpaqueSrc) {
              recCtx.fillStyle = bg;
              recCtx.fillRect(0, 0, targetW, targetH);
            }
            recCtx.drawImage(src, 0, 0, targetW, targetH);
            if (hasOverlayText) {
              drawOverlayTextIfPresent(recCtx, targetW, targetH);
            }
          }
        }

        if (!canDirectCapture) {
          // Montar recCanvas en el DOM (2x2 px a 1% opacidad por encima del canvas para evitar occlusion culling en GPU)
          recCanvas = document.createElement("canvas");
          recCanvas.width = targetW;
          recCanvas.height = targetH;
          recCanvas.setAttribute("aria-hidden", "true");
          recCanvas.style.cssText =
            "position:fixed;left:0;top:0;width:2px;height:2px;opacity:0.01;pointer-events:none;z-index:2147483000;";
          document.body.appendChild(recCanvas);

          recCtx = recCanvas.getContext("2d", { alpha: false });
          recCtx.imageSmoothingEnabled = true;
          recCtx.imageSmoothingQuality = "medium";
          // Pintar el cuadro t=0 real antes de abrir el stream para alinear PTS=0 con el inicio de la escena
          paintRecCanvas();
        }

        // Si la escena provee pista de audio (ej. snowman_code.html), obtenerla antes de crear el MediaStream
        let hasAudioTrack = false;
        let cleanupAudioRecording = null;
        let audioTracks = [];
        if (customExporter && typeof customExporter.getAudioStream === "function") {
          try {
            const res = customExporter.getAudioStream();
            const audioStream = res && res.stream ? res.stream : res;
            if (res && typeof res.cleanup === "function") {
              cleanupAudioRecording = res.cleanup;
            }
            const aTracks = audioStream && typeof audioStream.getAudioTracks === "function" ? audioStream.getAudioTracks() : [];
            if (aTracks.length > 0 && aTracks[0].readyState !== "ended") {
              audioTracks = aTracks;
              hasAudioTrack = true;
            }
          } catch {
            hasAudioTrack = false;
          }
        }

        let videoStream = null;
        let videoTrack = null;
        let useManualFrame = false;
        if (canDirectCapture) {
          videoStream = src.captureStream(targetFps);
          videoTrack = videoStream.getVideoTracks()[0] || null;
        } else {
          videoStream = recCanvas.captureStream(0);
          videoTrack = videoStream.getVideoTracks()[0] || null;
          useManualFrame = Boolean(videoTrack && typeof videoTrack.requestFrame === "function");
          if (!useManualFrame) {
            videoStream.getTracks().forEach((t) => t.stop());
            videoStream = recCanvas.captureStream(targetFps);
            videoTrack = videoStream.getVideoTracks()[0] || null;
          }
        }

        const stream = new MediaStream([...videoStream.getVideoTracks(), ...audioTracks]);

        const effectiveFormats = hasAudioTrack ? getSupportedVideoFormats(true) : getSupportedVideoFormats(false);
        const chunks = [];
        let recorder = null;
        let activeFmt = effectiveFormats[0] || fmt;
        for (let i = 0; i < effectiveFormats.length; i++) {
          const cand = effectiveFormats[i];
          try {
            const options = { videoBitsPerSecond: targetBitrate };
            if (hasAudioTrack) options.audioBitsPerSecond = 128000;
            if (cand.mime) options.mimeType = cand.mime;
            recorder = new MediaRecorder(stream, options);
            activeFmt = cand;
            break;
          } catch {
            // Probar el siguiente perfil MP4 compatible
          }
        }
        if (!recorder) {
          // Si este navegador no soporta MP4 con pista de audio, intentar solo MP4 de video antes de fallar
          if (hasAudioTrack && supportedFormats.length > 0) {
            hasAudioTrack = false;
            const videoOnlyStream = new MediaStream(videoStream.getVideoTracks());
            recorder = new MediaRecorder(videoOnlyStream, {
              videoBitsPerSecond: targetBitrate,
              mimeType: supportedFormats[0].mime,
            });
            activeFmt = supportedFormats[0];
          } else {
            throw new Error("MP4 no soportado en este navegador");
          }
        }

        let recRafId = 0;
        let recHeartbeatId = 0;
        let recTickId = 0;
        let finishTimerId = 0;
        let recordingStartedAt = 0;
        let recordedDurationMs = 0;
        let nextPushAt = 0;
        let finishing = false;
        let stoppedManually = false;
        let cleaned = false;

        function pushFrame() {
          if (canDirectCapture) return;
          paintRecCanvas();
          if (useManualFrame && videoTrack && typeof videoTrack.requestFrame === "function") {
            videoTrack.requestFrame();
          }
        }

        function cleanupResources() {
          if (cleaned) return;
          cleaned = true;
          cancelAnimationFrame(recRafId);
          clearInterval(recHeartbeatId);
          clearInterval(recTickId);
          clearTimeout(finishTimerId);
          stream.getTracks().forEach((t) => t.stop());
          if (typeof cleanupAudioRecording === "function") {
            try { cleanupAudioRecording(); } catch {}
          }
          if (customExporter && typeof customExporter.onRecordingEnd === "function") {
            try { customExporter.onRecordingEnd(); } catch {}
          }
          if (recCanvas && recCanvas.parentNode) recCanvas.remove();
          activeVideoStop = null;
          btn.classList.remove("recording");
        }

        function requestGracefulStop(isManual) {
          if (finishing || cleaned) return;
          finishing = true;
          if (isManual) stoppedManually = true;
          clearInterval(recTickId);

          if (recordingStartedAt > 0) {
            recordedDurationMs = Math.max(0, performance.now() - recordingStartedAt);
          } else {
            cleanupResources();
            try {
              if (recorder.state === "recording") recorder.stop();
            } catch {
              // ignorar
            }
            setBtnStatus("Cancelado", 1200);
            return;
          }

          btn.innerHTML = "<span>⚙ Guardando…</span>";
          // Flush final para vaciar el pipeline del encoder (en Android MediaCodec necesita margen extra)
          const tailMs = isManual ? 120 : isCompactMobile ? 200 : 120;
          const stopDelayMs = isCompactMobile ? 140 : 80;
          const flushEndAt = performance.now() + tailMs;

          function pumpTail() {
            if (cleaned) return;
            const now = performance.now();
            if (now < flushEndAt) {
              if (!canDirectCapture && now >= nextPushAt) {
                pushFrame();
                nextPushAt = now + frameIntervalMs;
              }
              finishTimerId = setTimeout(pumpTail, canDirectCapture ? 40 : Math.max(16, Math.round(frameIntervalMs)));
              return;
            }
            cancelAnimationFrame(recRafId);
            clearInterval(recHeartbeatId);
            if (!canDirectCapture) pushFrame();
            recordedDurationMs = Math.max(recordedDurationMs, performance.now() - recordingStartedAt);
            if (recorder.state === "recording") {
              finishTimerId = setTimeout(() => {
                if (recorder.state === "recording") recorder.stop();
              }, stopDelayMs);
            }
          }
          pumpTail();
        }

        activeVideoStop = () => requestGracefulStop(true);
        btn.classList.add("recording");

        function updateRecLabel() {
          if (finishing) return;
          if (recordingStartedAt <= 0) {
            btn.innerHTML = "<span>● Iniciando…</span>";
            return;
          }
          const elapsedMs = performance.now() - recordingStartedAt;
          if (durationSec > 0) {
            const left = Math.max(0, Math.ceil((targetMs - elapsedMs) / 1000));
            btn.innerHTML = `<span>● ${left}s · Detener</span>`;
          } else {
            const sec = Math.floor(elapsedMs / 1000);
            const mm = String(Math.floor(sec / 60)).padStart(2, "0");
            const ss = String(sec % 60).padStart(2, "0");
            btn.innerHTML = `<span>⏹ ${mm}:${ss} · Detener</span>`;
          }
        }

        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) chunks.push(ev.data);
        };

        recorder.onstart = () => {
          if (cleaned || finishing) return;
          // Sincronizar el reloj y arrancar el audio exactamente cuando el encoder abre la sesión
          if (customExporter && typeof customExporter.onRecordingStart === "function") {
            try { customExporter.onRecordingStart(); } catch {}
          }
          recordingStartedAt = performance.now();
          if (!canDirectCapture) pushFrame();
          nextPushAt = recordingStartedAt + frameIntervalMs;
          updateRecLabel();

          // Cadencia sincronizada con vsync:
          // - Direct capture: el compositor GPU entrega todos los frames sin copiar en JS; rAF solo vigila duración.
          // - recCanvas 60 FPS: empuja en cada rAF (cero saltos por jitter de fase).
          // - recCanvas 30 FPS: acumulador de paso fijo sin deriva (nextPushAt += frameIntervalMs).
          const pushEveryRaf = !canDirectCapture && targetFps >= 55;
          function step() {
            if (cleaned || finishing) return;
            const now = performance.now();
            const elapsed = now - recordingStartedAt;
            if (!canDirectCapture) {
              if (pushEveryRaf) {
                pushFrame();
              } else if (now + 2 >= nextPushAt) {
                pushFrame();
                nextPushAt += frameIntervalMs;
                if (now - nextPushAt > frameIntervalMs * 2) {
                  nextPushAt = now + frameIntervalMs;
                }
              }
            }
            if (targetMs > 0 && elapsed >= targetMs) {
              requestGracefulStop(false);
              return;
            }
            recRafId = requestAnimationFrame(step);
          }
          recRafId = requestAnimationFrame(step);

          // Temporizador de seguridad únicamente para detener si rAF se pausa (nunca inyecta frames fuera de fase)
          recHeartbeatId = setInterval(() => {
            if (cleaned || finishing) return;
            if (targetMs > 0 && performance.now() - recordingStartedAt >= targetMs) {
              requestGracefulStop(false);
            }
          }, 120);
        };

        recorder.onstop = async () => {
          const finalDurMs = recordedDurationMs || (recordingStartedAt > 0 ? performance.now() - recordingStartedAt : 0);
          cleanupResources();

          if (chunks.length === 0) {
            setBtnStatus("Sin video", 1800);
            return;
          }
          const actualMime = recorder.mimeType || activeFmt.mime || "video/mp4";
          // Si la usuaria detuvo manualmente antes del tiempo límite, guardar SOLO la duración real grabada (nunca inflar a targetMs)
          const expectedDurMs = stoppedManually
            ? finalDurMs
            : (targetMs > 0 ? Math.max(targetMs, finalDurMs) : finalDurMs);
          let blob = new Blob(chunks, { type: actualMime });
          let aacSource = null;
          if (customExporter && typeof customExporter.getAacAudioSource === "function") {
            try {
              aacSource = customExporter.getAacAudioSource();
            } catch {}
          }
          blob = await remuxFragmentedMp4ToFlat(blob, expectedDurMs, aacSource);
          const finalHasAudio = hasAudioTrack || Boolean(aacSource && aacSource.bytes);
          deliverBlob(blob, `${getSceneBaseName()}.mp4`);
          const durLabel = expectedDurMs > 0 ? ` · ${(expectedDurMs / 1000).toFixed(1)}s` : "";
          const audioTag = finalHasAudio ? " ♫" : "";
          setBtnStatus(`✓ MP4${audioTag}${durLabel}`, 2600);
        };

        recorder.onerror = () => {
          cleanupResources();
          setBtnStatus("Error video", 2000);
        };

        updateRecLabel();
        recTickId = setInterval(updateRecLabel, 200);
        // Sin timeslice: evita que Chromium emita un moov prematuro con mvhd=0 y tkhd truncado al primer fragmento (~4s)
        recorder.start();
        if (useManualFrame && videoTrack && typeof videoTrack.requestFrame === "function") {
          videoTrack.requestFrame();
        }
        } catch (err) {
          console.error("Error iniciando grabación de video:", err);
          btn.classList.remove("recording");
          activeVideoStop = null;
          setBtnStatus("Error video", 2200);
        }
      });
    }

    function startGifRecording(durationSec = 6, fps = 15) {
      closeMenu();
      if (isRecordingBusy()) {
        stopActiveRecording();
        return;
      }

      const src = findPrimaryCanvas();
      const hasCustom = Boolean(customExporter && typeof customExporter.drawVideoFrame === "function");
      if (!src && !hasCustom) {
        setBtnStatus("GIF no soportado", 2000);
        return;
      }

      // Reiniciar la animación desde el principio automáticamente y esperar 2 rAF para capturar Frame 0 limpio en t=0
      restartSceneFromBeginning({ recording: true, durationSec, format: "gif" });

      waitAnimationFrames(2, () => {
        const isCompactMobile =
          window.innerWidth <= 768 ||
          (typeof window.matchMedia === "function" && window.matchMedia("(pointer: coarse)").matches);
        const effFps = isCompactMobile ? Math.min(fps, 14) : fps;

        let baseW;
        let baseH;
        if (hasCustom && typeof customExporter.getVideoSize === "function") {
          const sz = customExporter.getVideoSize();
          baseW = sz.width;
          baseH = sz.height;
        } else if (src) {
          baseW = src.width || window.innerWidth;
          baseH = src.height || window.innerHeight;
        } else {
          baseW = 720;
          baseH = 720;
        }

        // Presupuesto por área de píxeles: evita que escenas portrait queden en ~250px de ancho
        const maxGifLong = isCompactMobile ? 760 : 960;
        const maxGifPixels = isCompactMobile ? 270000 : 440000;
        let ratio = Math.min(1, maxGifLong / Math.max(baseW, baseH));
        if (baseW * ratio * baseH * ratio > maxGifPixels) {
          ratio = Math.min(ratio, Math.sqrt(maxGifPixels / (baseW * baseH)));
        }
        const gifW = Math.max(2, Math.round(baseW * ratio));
        const gifH = Math.max(2, Math.round(baseH * ratio));

        const capCanvas = document.createElement("canvas");
        capCanvas.width = gifW;
        capCanvas.height = gifH;
        const capCtx = capCanvas.getContext("2d", { willReadFrequently: true });
        capCtx.imageSmoothingEnabled = true;
        capCtx.imageSmoothingQuality = "high";
        const bg = getSceneBgColor();

        const frames = [];
        const frameTimes = [];
        const targetMs = Math.max(1000, durationSec * 1000);
        const intervalMs = 1000 / effFps;
        const startedAt = performance.now();
        let lastCaptureAt = -Infinity;
        let gifRafId = 0;
        let gifHeartbeatId = 0;
        let gifTickId = 0;
        let finished = false;

        btn.classList.add("recording");

        function finishGif() {
          if (finished) return;
          finished = true;
          cancelAnimationFrame(gifRafId);
          clearInterval(gifHeartbeatId);
          clearInterval(gifTickId);
          activeGifCancel = null;
          btn.classList.remove("recording");
          if (customExporter && typeof customExporter.onRecordingEnd === "function") {
            try { customExporter.onRecordingEnd(); } catch {}
          }

          if (frames.length === 0) {
            setBtnStatus("Sin frames", 1800);
            return;
          }

          const totalRecordedMs = Math.max(intervalMs, performance.now() - startedAt);
          const delaysCs = new Array(frames.length);
          let accCs = 0;
          for (let i = 0; i < frames.length; i++) {
            const tCur = frameTimes[i];
            const tNext = i + 1 < frames.length ? frameTimes[i + 1] : totalRecordedMs;
            const dCs = Math.max(2, Math.min(200, Math.round((tNext - tCur) / 10)));
            delaysCs[i] = dCs;
            accCs += dCs;
          }
          // Ajustar último frame para cuadrar la duración total exacta en centisegundos
          const targetCs = Math.round(totalRecordedMs / 10);
          const diffCs = targetCs - accCs;
          if (frames.length > 0 && delaysCs[frames.length - 1] + diffCs >= 2) {
            delaysCs[frames.length - 1] += diffCs;
          }

          setBtnStatus("⚙ Creando GIF…", 0);
          setTimeout(() => {
            try {
              const gifBlob = encodeAnimatedGif(frames, gifW, gifH, delaysCs);
              deliverBlob(gifBlob, `${getSceneBaseName()}.gif`);
              setBtnStatus("✓ GIF guardado", 2200);
            } catch (err) {
              console.error("Error codificando GIF:", err);
              setBtnStatus("Error GIF", 2000);
            }
          }, 24);
        }

        activeGifCancel = finishGif;

        function captureOneFrame(now) {
          if (finished) return;
          if (hasCustom) {
            customExporter.drawVideoFrame(capCtx, gifW, gifH);
          } else {
            capCtx.fillStyle = bg;
            capCtx.fillRect(0, 0, gifW, gifH);
            capCtx.drawImage(src, 0, 0, gifW, gifH);
            drawOverlayTextIfPresent(capCtx, gifW, gifH);
          }
          const imgData = capCtx.getImageData(0, 0, gifW, gifH);
          frames.push(new Uint8Array(imgData.data.buffer));
          frameTimes.push(Math.max(0, now - startedAt));
          lastCaptureAt = now;
        }

        function updateGifLabel() {
          if (finished) return;
          const left = Math.max(0, Math.ceil((targetMs - (performance.now() - startedAt)) / 1000));
          btn.innerHTML = `<span>● GIF ${left}s · Detener</span>`;
        }

        captureOneFrame(startedAt);
        updateGifLabel();
        gifTickId = setInterval(updateGifLabel, 200);

        function stepGif() {
          if (finished) return;
          const now = performance.now();
          if (now - startedAt >= targetMs) {
            finishGif();
            return;
          }
          if (now - lastCaptureAt >= intervalMs * 0.92) {
            captureOneFrame(now);
          }
          gifRafId = requestAnimationFrame(stepGif);
        }
        gifRafId = requestAnimationFrame(stepGif);

        gifHeartbeatId = setInterval(() => {
          if (finished) return;
          const now = performance.now();
          if (now - startedAt >= targetMs) {
            finishGif();
            return;
          }
          if (now - lastCaptureAt >= intervalMs * 1.4) {
            captureOneFrame(now);
          }
        }, 60);
      });
    }

    function addMenuSection(title) {
      const div = document.createElement("div");
      div.className = "love-export-section";
      div.textContent = title;
      menu.appendChild(div);
    }

    function addMenuDivider() {
      const div = document.createElement("div");
      div.className = "love-export-divider";
      menu.appendChild(div);
    }

    function addMenuItem(icon, title, subtitle, onClick) {
      const item = document.createElement("button");
      item.className = "love-export-item";
      item.type = "button";
      item.setAttribute("role", "menuitem");
      item.innerHTML =
        `<span class="love-export-icon" aria-hidden="true">${icon}</span>` +
        `<span class="love-export-text">` +
        `<span class="love-export-title">${title}</span>` +
        `<span class="love-export-sub">${subtitle}</span>` +
        `</span>`;
      item.addEventListener("pointerdown", (e) => e.stopPropagation());
      item.addEventListener("click", (e) => {
        e.stopPropagation();
        onClick();
      });
      menu.appendChild(item);
    }

    function rebuildMenuItems() {
      menu.innerHTML = "";
      const allowImages = !(customExporter && customExporter.allowImages === false);

      function appendVideoAndGifSection(withTopDivider) {
        if (supportsVideoExport() || supportsGifExport()) {
          const hasVideo = supportsVideoExport();
          const hasAudio = sceneHasAudio();
          const audioNote = hasAudio ? " · incluye audio ♫" : "";
          if (withTopDivider) addMenuDivider();
          addMenuSection(hasVideo ? `Video MP4 y GIF (desde el inicio)` : "GIF animado (desde el inicio)");
          if (supportsGifExport()) {
            addMenuItem("✨", "GIF animado HD · 6 s (.gif)", "Bucle infinito nítido para WhatsApp", () => startGifRecording(6, 15));
          }
          if (hasVideo) {
            const prefClipSec =
              customExporter && typeof customExporter.getPreferredClipDuration === "function"
                ? Math.round(customExporter.getPreferredClipDuration())
                : 0;
            if (prefClipSec >= 15 && prefClipSec <= 30) {
              addMenuItem("🎵", `Video sincronizado · ${prefClipSec} s (.mp4)`, `Reinicia y graba ${prefClipSec} s exactos${audioNote}`, () => startVideoRecording(prefClipSec));
            }
            addMenuItem("🎬", `Video corto · 8 s (.mp4)`, `Reinicia y graba 8 s fluidos en HD${audioNote}`, () => startVideoRecording(8));
            addMenuItem("🎞", `Video completo · 15 s (.mp4)`, `Reinicia y graba 15 s completos${audioNote}`, () => startVideoRecording(15));
            addMenuItem("⏺", `Grabar libre (.mp4)`, `Reinicia ahora y detén cuando quieras${audioNote}`, () => startVideoRecording(0));

            const customRow = document.createElement("div");
            customRow.className = "love-export-custom";
            customRow.innerHTML =
              `<span class="love-export-icon" aria-hidden="true">⏱</span>` +
              `<span class="love-export-title">Personalizado</span>` +
              `<input class="love-export-custom-input" type="number" min="3" max="120" step="1" value="${customDurationSec}" aria-label="Duración personalizada en segundos" />` +
              `<span class="love-export-sub">s</span>` +
              `<button class="love-export-custom-go" type="button">Grabar</button>`;
            const secInput = customRow.querySelector("input");
            const goBtn = customRow.querySelector("button");
            const stopEvt = (e) => e.stopPropagation();
            customRow.addEventListener("pointerdown", stopEvt);
            customRow.addEventListener("click", stopEvt);
            secInput.addEventListener("keydown", (e) => {
              e.stopPropagation();
              if (e.key === "Enter") {
                e.preventDefault();
                goBtn.click();
              }
            });
            goBtn.addEventListener("click", (e) => {
              e.stopPropagation();
              const parsed = Math.round(Number(secInput.value));
              const clamped = Number.isFinite(parsed) ? LoveMath.clamp(parsed, 3, 120) : 20;
              customDurationSec = clamped;
              startVideoRecording(clamped);
            });
            menu.appendChild(customRow);
          }
        } else {
          if (withTopDivider) addMenuDivider();
          const note = document.createElement("div");
          note.className = "love-export-note";
          note.textContent = "Esta escena usa animación HTML/CSS (disponible en HTML, PNG, JPG y WebP).";
          menu.appendChild(note);
        }
      }

      if (!allowImages) {
        appendVideoAndGifSection(false);
        addMenuDivider();
        addMenuSection("Archivo interactivo");
        addMenuItem("🌐", "Página HTML (.html)", "Animación completa 100% sin internet", exportHtml);
        return;
      }

      addMenuSection("Archivo interactivo");
      addMenuItem("🌐", "Página HTML (.html)", "Animación completa 100% sin internet", exportHtml);

      addMenuDivider();
      addMenuSection("Imagen en alta calidad");
      addMenuItem("🖼", "Foto PNG (HD)", "Máxima nitidez sin pérdida", () => exportImage("png"));
      addMenuItem("📷", "Foto JPG (HD)", "Ligera, ideal para WhatsApp / redes", () => exportImage("jpg"));
      addMenuItem("⚡", "Foto WebP (HD)", "Alta calidad y peso mínimo", () => exportImage("webp"));

      appendVideoAndGifSection(true);
    }

    btn.addEventListener("pointerdown", (e) => e.stopPropagation());
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      if (isRecordingBusy()) {
        stopActiveRecording();
        return;
      }
      if (modalOpen) closeMenu();
      else openMenu();
    });

    closeBtn.addEventListener("pointerdown", (e) => e.stopPropagation());
    closeBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      closeMenu();
    });

    modal.addEventListener("pointerdown", (e) => e.stopPropagation());
    modal.addEventListener("click", (e) => e.stopPropagation());

    backdrop.addEventListener("pointerdown", (e) => e.stopPropagation());
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) closeMenu();
    });

    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && modalOpen) {
        e.preventDefault();
        closeMenu();
      }
    }, true);

    document.body.appendChild(btn);
    document.body.appendChild(backdrop);

    // Adoptar inmediatamente y al completar el DOM (para escenas que declaran controles/drawers más abajo)
    adoptScenePanels();
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", adoptScenePanels, { once: true });
    } else {
      setTimeout(adoptScenePanels, 0);
    }

    studioInstance = {
      btn,
      backdrop,
      modal,
      open: openMenu,
      close: closeMenu,
      adopt: adoptScenePanels,
      refreshTabs: buildTabs,
    };
    return studioInstance;
  }

  function ensureTopBar(backHref = "../index.html", label = "← Galería", showDownload = true) {
    if (IS_STANDALONE) return null;
    const resolved = resolveSmartBack(backHref, label);
    const finalHref = resolved.href;
    const finalLabel = resolved.label;

    let bar = document.querySelector(".love-top-bar");
    if (!bar) {
      bar = document.createElement("div");
      bar.className = "love-top-bar";
      document.body.appendChild(bar);
    }

    if (!bar.querySelector(".love-back-link")) {
      const link = document.createElement("a");
      link.className = "love-back-link";
      link.href = IS_EMBEDDED ? "#galeria" : finalHref;
      link.textContent = finalLabel;
      link.addEventListener("pointerdown", (e) => e.stopPropagation());
      link.addEventListener("click", (e) => {
        if (IS_EMBEDDED && window.parent && window.parent !== window) {
          e.preventDefault();
          window.parent.postMessage({ type: "love:close-scene" }, "*");
          return;
        }
        if (cameFromGallery(finalHref)) {
          e.preventDefault();
          window.history.back();
        }
      });
      bar.appendChild(link);
    }

    if (showDownload) {
      createStudioModalControl();
    }

    return bar;
  }

  function registerExporter(exporter) {
    customExporter = exporter || null;
  }

  function registerEditor(config) {
    customEditorConfig = config || null;
    if (studioInstance) {
      studioInstance.adopt();
    }
  }

  function mount(options = {}) {
    const {
      backHref = "../index.html",
      backLabel = "← Galería",
      showBack = true,
      showDownload = true,
      hint = "",
      buttons = [],
      theme = null,
    } = options;

    applyTheme(theme);

    if (showBack && !IS_STANDALONE) {
      ensureTopBar(backHref, backLabel, showDownload);
    }

    const refs = {};
    if (buttons.length > 0 || hint) {
      let nav = document.querySelector("nav.controls");
      if (!nav) {
        nav = document.createElement("nav");
        nav.className = "controls";
        nav.setAttribute("aria-label", "Controles de animación");
        document.body.appendChild(nav);
      } else {
        nav.innerHTML = "";
      }

      if (hint) {
        const span = document.createElement("span");
        span.className = "love-hint";
        span.textContent = hint;
        nav.appendChild(span);
      }

      buttons.forEach((cfg) => {
        const btn = document.createElement("button");
        btn.className = "btn";
        btn.type = "button";
        if (cfg.id) btn.id = cfg.id;
        btn.textContent = cfg.label || "";
        if (cfg.title) btn.title = cfg.title;
        if (typeof cfg.onClick === "function") {
          btn.addEventListener("click", cfg.onClick);
        }
        nav.appendChild(btn);
        if (cfg.id) refs[cfg.id] = btn;
      });
    }

    if (studioInstance) {
      studioInstance.adopt();
    }

    return refs;
  }

  // En modo embebido (bundle offline), Esc vuelve a la galería salvo en inputs editables o menús/modales abiertos
  if (IS_EMBEDDED && window.parent && window.parent !== window) {
    window.addEventListener("keydown", (e) => {
      if (e.key !== "Escape" || e.defaultPrevented) return;
      const el = document.activeElement;
      if (el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT" || el.isContentEditable)) {
        return;
      }
      window.parent.postMessage({ type: "love:close-scene" }, "*");
    });
  }

  // Auto-inyección de la barra superior ("← Galería" + "Descargar ▾")
  if (!IS_STANDALONE && currentScriptEl && currentScriptEl.dataset.autoBack !== "false") {
    const href = currentScriptEl.dataset.backHref || "../index.html";
    const init = () => ensureTopBar(href, "← Galería", true);
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", init, { once: true });
    } else {
      init();
    }
  }

  global.LoveMath = LoveMath;
  global.LoveSceneUI = {
    mount,
    ensureBackLink: ensureTopBar,
    ensureTopBar,
    applyTheme,
    buildStandaloneHtml,
    registerExporter,
    registerEditor,
  };
})(window);
