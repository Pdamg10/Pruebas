/* Love Shared Scene Dashboard, Multi-Format Exporter & Math Utilities
 * Centraliza la barra superior ("← Galería" + menú "Descargar" en HTML, PNG, JPG,
 * WebP y Video MP4/WebM), el dashboard interactivo (.controls) y utilidades matemáticas.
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
      const bar = clone.querySelector(".love-top-bar");
      if (bar) bar.remove();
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
      bodyClone.querySelectorAll(".love-top-bar, .controls, .love-export-menu, script").forEach((el) => el.remove());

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

  function getSupportedVideoFormats() {
    if (typeof MediaRecorder === "undefined" || typeof MediaRecorder.isTypeSupported !== "function") {
      return [];
    }
    // Priorizar H.264 High Profile (CABAC + 8x8 DCT) y Main Profile sobre Baseline (42E01E),
    // que destruye partículas finas sobre fondo oscuro con macrobloques.
    const candidates = [
      { mime: "video/mp4;codecs=avc1.640032", ext: "mp4", label: "MP4" },
      { mime: "video/mp4;codecs=avc1.64002A", ext: "mp4", label: "MP4" },
      { mime: "video/mp4;codecs=avc1.640028", ext: "mp4", label: "MP4" },
      { mime: "video/mp4;codecs=avc1.64001F", ext: "mp4", label: "MP4" },
      { mime: "video/mp4;codecs=avc1.4D4028", ext: "mp4", label: "MP4" },
      { mime: "video/mp4;codecs=avc1.4D401F", ext: "mp4", label: "MP4" },
      { mime: "video/mp4;codecs=avc1.42E01E", ext: "mp4", label: "MP4" },
      { mime: "video/mp4;codecs=avc1", ext: "mp4", label: "MP4" },
      { mime: "video/mp4", ext: "mp4", label: "MP4" },
      { mime: "video/webm;codecs=vp9", ext: "webm", label: "WebM" },
      { mime: "video/webm;codecs=vp8", ext: "webm", label: "WebM" },
      { mime: "video/webm", ext: "webm", label: "WebM" },
    ];
    const supported = candidates.filter((c) => MediaRecorder.isTypeSupported(c.mime));
    if (supported.length === 0) {
      supported.push({ mime: "", ext: "webm", label: "WebM" });
    }
    return supported;
  }

  function pickBestVideoFormat() {
    const list = getSupportedVideoFormats();
    return list.length > 0 ? list[0] : null;
  }

  function supportsVideoExport() {
    if (typeof MediaRecorder === "undefined") return false;
    const hasCustom = Boolean(customExporter && typeof customExporter.drawVideoFrame === "function");
    const src = findPrimaryCanvas();
    const canCapture = typeof HTMLCanvasElement !== "undefined" && typeof HTMLCanvasElement.prototype.captureStream === "function";
    return canCapture && (hasCustom || Boolean(src));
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

  async function remuxFragmentedMp4ToFlat(blob, expectedDurationMs = 0) {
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
      if (!mvhdBox || trakBoxes.length !== 1) return blob;

      const trakBox = trakBoxes[0];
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

      const mvhdVer = bytes[mvhdBox.dataStart];
      const mvhdTimescale = dv.getUint32(mvhdBox.dataStart + (mvhdVer === 1 ? 20 : 12), false) || 1000;
      const mdhdVer = bytes[mdhdBox.dataStart];
      const mdhdTimescale = dv.getUint32(mdhdBox.dataStart + (mdhdVer === 1 ? 20 : 12), false) || 30000;

      let trexDefDur = Math.max(1, Math.round(mdhdTimescale / 30));
      let trexDefSize = 0;
      let trexDefFlags = 0;
      if (mvexBox) {
        const mvexChildren = parseMp4Boxes(bytes, mvexBox.dataStart, mvexBox.end);
        const trexBox = mvexChildren.find((b) => b.type === "trex");
        if (trexBox && trexBox.size >= 32) {
          trexDefDur = dv.getUint32(trexBox.dataStart + 12, false) || trexDefDur;
          trexDefSize = dv.getUint32(trexBox.dataStart + 16, false);
          trexDefFlags = dv.getUint32(trexBox.dataStart + 20, false);
        }
      }

      const samples = [];
      let totalSampleBytes = 0;
      let accumulatedTicks = 0;
      let hasCto = false;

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

        for (let fi = 0; fi < trafBoxes.length; fi++) {
          const traf = trafBoxes[fi];
          const trafChildren = parseMp4Boxes(bytes, traf.dataStart, traf.end);
          const tfhd = trafChildren.find((b) => b.type === "tfhd");
          const tfdt = trafChildren.find((b) => b.type === "tfdt");
          const truns = trafChildren.filter((b) => b.type === "trun");
          if (!tfhd || truns.length === 0) continue;

          const tfhdFlags = dv.getUint32(tfhd.dataStart, false) & 0xffffff;
          let p = tfhd.dataStart + 8; // version+flags (4) + track_ID (4)
          let baseDataOffset = box.start;
          if (tfhdFlags & 0x000001) {
            baseDataOffset = readUint64BE(dv, p);
            p += 8;
          }
          if (tfhdFlags & 0x000002) p += 4; // sample_description_index
          let defDur = trexDefDur;
          if (tfhdFlags & 0x000008) {
            defDur = dv.getUint32(p, false) || defDur;
            p += 4;
          }
          let defSize = trexDefSize;
          if (tfhdFlags & 0x000010) {
            defSize = dv.getUint32(p, false);
            p += 4;
          }
          let defFlags = trexDefFlags;
          if (tfhdFlags & 0x000020) {
            defFlags = dv.getUint32(p, false);
            p += 4;
          }

          if (tfdt && samples.length > 0) {
            const tfdtVer = bytes[tfdt.dataStart];
            const decodeTime =
              tfdtVer === 1 ? readUint64BE(dv, tfdt.dataStart + 4) : dv.getUint32(tfdt.dataStart + 4, false);
            const gap = decodeTime - accumulatedTicks;
            if (gap > 0 && gap <= mdhdTimescale * 5) {
              samples[samples.length - 1].duration += gap;
              accumulatedTicks += gap;
            }
          }

          let fallbackCursor = pairedMdat ? pairedMdat.dataStart : -1;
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
                if (cto !== 0) hasCto = true;
              }

              if (dataCursor + sz > bytes.length) return blob;
              const safeDur = Math.max(1, dur);
              const isSync = samples.length === 0 || (flags & 0x00010000) === 0;
              samples.push({
                duration: safeDur,
                size: sz,
                cto,
                isSync,
                slice: bytes.subarray(dataCursor, dataCursor + sz),
              });
              dataCursor += sz;
              totalSampleBytes += sz;
              accumulatedTicks += safeDur;
            }
            fallbackCursor = dataCursor;
          }
        }
      }

      if (samples.length === 0 || totalSampleBytes === 0) return blob;

      // Calibración móvil (Android MediaCodec): si el encoder estampó ticks a 30 FPS fijos sobre
      // un stream que corrió a menos FPS (ej. 160 frames en 8s -> 5.3s acelerado), reescalar stts
      // proporcionalmente a la duración real grabada para reproducir a velocidad 1.0x exacta.
      let totalMediaTicks = accumulatedTicks;
      if (expectedDurationMs > 0 && samples.length >= 10) {
        const actualMediaMs = (totalMediaTicks / mdhdTimescale) * 1000;
        if (actualMediaMs > 0 && (actualMediaMs < expectedDurationMs * 0.93 || actualMediaMs > expectedDurationMs * 1.15)) {
          const targetTicks = Math.max(samples.length, Math.round((expectedDurationMs / 1000) * mdhdTimescale));
          const ratio = LoveMath.clamp(targetTicks / totalMediaTicks, 0.5, 3.5);
          let scaledSum = 0;
          for (let i = 0; i < samples.length; i++) {
            const d = Math.max(1, Math.round(samples[i].duration * ratio));
            samples[i].duration = d;
            scaledSum += d;
          }
          const delta = targetTicks - scaledSum;
          if (delta !== 0 && samples[samples.length - 1].duration + delta >= 1) {
            samples[samples.length - 1].duration += delta;
            scaledSum += delta;
          }
          totalMediaTicks = scaledSum;
        }
      }

      const totalMovieTicks = Math.max(1, Math.round((totalMediaTicks / mdhdTimescale) * mvhdTimescale));

      // Parchear duraciones exactas en copias de mvhd, tkhd y mdhd
      const mvhdCopy = bytes.slice(mvhdBox.start, mvhdBox.end);
      const mvhdDv = new DataView(mvhdCopy.buffer);
      if (mvhdVer === 1) writeUint64BE(mvhdDv, mvhdBox.headerSize + 24, totalMovieTicks);
      else mvhdDv.setUint32(mvhdBox.headerSize + 16, Math.min(0xffffffff, totalMovieTicks), false);

      const tkhdCopy = bytes.slice(tkhdBox.start, tkhdBox.end);
      const tkhdDv = new DataView(tkhdCopy.buffer);
      const tkhdVer = tkhdCopy[tkhdBox.headerSize];
      if (tkhdVer === 1) writeUint64BE(tkhdDv, tkhdBox.headerSize + 28, totalMovieTicks);
      else tkhdDv.setUint32(tkhdBox.headerSize + 20, Math.min(0xffffffff, totalMovieTicks), false);

      const mdhdCopy = bytes.slice(mdhdBox.start, mdhdBox.end);
      const mdhdDv = new DataView(mdhdCopy.buffer);
      if (mdhdVer === 1) writeUint64BE(mdhdDv, mdhdBox.headerSize + 24, totalMediaTicks);
      else mdhdDv.setUint32(mdhdBox.headerSize + 16, Math.min(0xffffffff, totalMediaTicks), false);

      // stts (run-length encoded sample durations)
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

      // ctts (solo si hay composition offsets distintos de 0)
      let cttsBox = null;
      if (hasCto) {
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

      // stss (keyframes 1-based)
      const syncIndices = [];
      for (let i = 0; i < samples.length; i++) {
        if (samples[i].isSync) syncIndices.push(i + 1);
      }
      let stssBox = null;
      if (syncIndices.length > 0 && syncIndices.length < samples.length) {
        const stssPayload = new Uint8Array(8 + syncIndices.length * 4);
        const stssDv = new DataView(stssPayload.buffer);
        stssDv.setUint32(4, syncIndices.length, false);
        for (let i = 0; i < syncIndices.length; i++) {
          stssDv.setUint32(8 + i * 4, syncIndices[i], false);
        }
        stssBox = buildMp4Box("stss", [stssPayload]);
      }

      // stsc (1 chunk con todas las muestras contiguas)
      const stscPayload = new Uint8Array(20);
      const stscDv = new DataView(stscPayload.buffer);
      stscDv.setUint32(4, 1, false);
      stscDv.setUint32(8, 1, false);
      stscDv.setUint32(12, samples.length, false);
      stscDv.setUint32(16, 1, false);
      const stscBox = buildMp4Box("stsc", [stscPayload]);

      // stsz (tamaño exacto de cada muestra)
      const stszPayload = new Uint8Array(12 + samples.length * 4);
      const stszDv = new DataView(stszPayload.buffer);
      stszDv.setUint32(4, 0, false);
      stszDv.setUint32(8, samples.length, false);
      for (let i = 0; i < samples.length; i++) {
        stszDv.setUint32(12 + i * 4, samples[i].size, false);
      }
      const stszBox = buildMp4Box("stsz", [stszPayload]);

      // stco placeholder (se rellena tras conocer el tamaño exacto de ftyp + moov)
      const stcoPayload = new Uint8Array(12);
      new DataView(stcoPayload.buffer).setUint32(4, 1, false);
      const stcoBox = buildMp4Box("stco", [stcoPayload]);

      const stblParts = [bytes.subarray(stsdBox.start, stsdBox.end), sttsBox];
      if (cttsBox) stblParts.push(cttsBox);
      if (stssBox) stblParts.push(stssBox);
      stblParts.push(stscBox, stszBox, stcoBox);
      const newStbl = buildMp4Box("stbl", stblParts);

      const minfParts = [];
      for (let i = 0; i < minfChildren.length; i++) {
        const c = minfChildren[i];
        if (c.type === "stbl") minfParts.push(newStbl);
        else minfParts.push(bytes.subarray(c.start, c.end));
      }
      const newMinf = buildMp4Box("minf", minfParts);

      const mdiaParts = [];
      for (let i = 0; i < mdiaChildren.length; i++) {
        const c = mdiaChildren[i];
        if (c.type === "mdhd") mdiaParts.push(mdhdCopy);
        else if (c.type === "minf") mdiaParts.push(newMinf);
        else mdiaParts.push(bytes.subarray(c.start, c.end));
      }
      const newMdia = buildMp4Box("mdia", mdiaParts);

      const trakParts = [];
      for (let i = 0; i < trakChildren.length; i++) {
        const c = trakChildren[i];
        if (c.type === "tkhd") trakParts.push(tkhdCopy);
        else if (c.type === "mdia") trakParts.push(newMdia);
        else if (c.type !== "edts") trakParts.push(bytes.subarray(c.start, c.end));
      }
      const newTrak = buildMp4Box("trak", trakParts);

      const moovParts = [mvhdCopy, newTrak];
      for (let i = 0; i < moovChildren.length; i++) {
        const c = moovChildren[i];
        if (c.type !== "mvhd" && c.type !== "trak" && c.type !== "mvex") {
          moovParts.push(bytes.subarray(c.start, c.end));
        }
      }
      const newMoov = buildMp4Box("moov", moovParts);

      // ftyp estándar compatible con Android, iOS, WhatsApp, KDE, VLC, navegadores
      const ftypPayload = new Uint8Array([
        0x69, 0x73, 0x6f, 0x6d, // isom
        0x00, 0x00, 0x02, 0x00, // minor_version 512
        0x69, 0x73, 0x6f, 0x6d, // isom
        0x69, 0x73, 0x6f, 0x32, // iso2
        0x61, 0x76, 0x63, 0x31, // avc1
        0x6d, 0x70, 0x34, 0x31, // mp41
      ]);
      const newFtyp = buildMp4Box("ftyp", [ftypPayload]);

      // Actualizar el offset de chunk dentro de stco (últimos 4 bytes de newStbl dentro de newMoov)
      const mdatHeaderSize = 8;
      const mdatDataOffset = newFtyp.length + newMoov.length + mdatHeaderSize;
      if (mdatDataOffset > 0xffffffff) return blob;

      // Localizar el único stco recién creado al final de newMoov->trak->mdia->minf->stbl
      const patchStco = (bufArr, s, e) => {
        const list = parseMp4Boxes(bufArr, s, e);
        for (let i = 0; i < list.length; i++) {
          const b = list[i];
          if (b.type === "stco") {
            new DataView(bufArr.buffer, bufArr.byteOffset).setUint32(b.dataStart + 8, mdatDataOffset, false);
            return true;
          }
          if (b.type === "trak" || b.type === "mdia" || b.type === "minf" || b.type === "stbl") {
            if (patchStco(bufArr, b.dataStart, b.end)) return true;
          }
        }
        return false;
      };
      if (!patchStco(newMoov, 8, newMoov.length)) return blob;

      const mdatTotal = mdatHeaderSize + totalSampleBytes;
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
      for (let i = 0; i < samples.length; i++) {
        out.set(samples[i].slice, outPos);
        outPos += samples[i].slice.length;
      }

      return new Blob([out], { type: "video/mp4" });
    } catch {
      return blob;
    }
  }

  // ---- Parche EBML puro en JS para inyectar Duration real en blobs WebM ----
  function readEbmlVint(bytes, offset) {
    if (offset >= bytes.length) return null;
    const first = bytes[offset];
    if (first === 0) return null;
    let mask = 0x80;
    let length = 1;
    while (length <= 8 && (first & mask) === 0) {
      mask >>= 1;
      length++;
    }
    if (length > 8 || offset + length > bytes.length) return null;
    let value = first & (mask - 1);
    let allOnes = value === mask - 1;
    for (let i = 1; i < length; i++) {
      const b = bytes[offset + i];
      if (b !== 0xff) allOnes = false;
      value = value * 256 + b;
    }
    return { length, value, unknown: allOnes };
  }

  function encodeEbmlVint(value, minWidth = 1) {
    let width = Math.max(1, minWidth);
    while (width < 8) {
      const maxVal = Math.pow(2, 7 * width) - 2;
      if (value <= maxVal) break;
      width++;
    }
    const out = new Uint8Array(width);
    let v = Math.floor(value);
    for (let i = width - 1; i >= 0; i--) {
      out[i] = v & 0xff;
      v = Math.floor(v / 256);
    }
    out[0] |= 1 << (8 - width);
    return out;
  }

  function readEbmlIdLength(bytes, offset) {
    if (offset >= bytes.length) return 0;
    const b = bytes[offset];
    if (b & 0x80) return 1;
    if (b & 0x40) return 2;
    if (b & 0x20) return 3;
    if (b & 0x10) return 4;
    return 0;
  }

  async function patchWebmDuration(blob, durationMs) {
    if (!blob || !(durationMs > 0)) return blob;
    try {
      const buf = await blob.arrayBuffer();
      const bytes = new Uint8Array(buf);
      // Verificar cabecera EBML (0x1A45DFA3)
      if (bytes.length < 32 || bytes[0] !== 0x1a || bytes[1] !== 0x45 || bytes[2] !== 0xdf || bytes[3] !== 0xa3) {
        return blob;
      }
      const ebmlSize = readEbmlVint(bytes, 4);
      if (!ebmlSize) return blob;
      let pos = 4 + ebmlSize.length + ebmlSize.value;
      // Verificar Segment (0x18538067)
      if (pos + 4 > bytes.length || bytes[pos] !== 0x18 || bytes[pos + 1] !== 0x53 || bytes[pos + 2] !== 0x80 || bytes[pos + 3] !== 0x67) {
        return blob;
      }
      const segSizeOffset = pos + 4;
      const segSize = readEbmlVint(bytes, segSizeOffset);
      if (!segSize) return blob;
      let cur = segSizeOffset + segSize.length;
      const scanLimit = Math.min(bytes.length, cur + 65536);

      while (cur + 4 < scanLimit) {
        const idLen = readEbmlIdLength(bytes, cur);
        if (!idLen || cur + idLen >= bytes.length) break;
        const sizeInfo = readEbmlVint(bytes, cur + idLen);
        if (!sizeInfo) break;
        const bodyStart = cur + idLen + sizeInfo.length;
        const bodyEnd = sizeInfo.unknown ? bytes.length : bodyStart + sizeInfo.value;

        // Elemento Info (0x1549A966)
        if (idLen === 4 && bytes[cur] === 0x15 && bytes[cur + 1] === 0x49 && bytes[cur + 2] === 0xa9 && bytes[cur + 3] === 0x66) {
          if (sizeInfo.unknown || bodyEnd > bytes.length) return blob;
          let timecodeScale = 1000000;
          let durationOffset = -1;
          let durationLen = 0;

          let p = bodyStart;
          while (p < bodyEnd) {
            const subIdLen = readEbmlIdLength(bytes, p);
            if (!subIdLen || p + subIdLen >= bodyEnd) break;
            const subSize = readEbmlVint(bytes, p + subIdLen);
            if (!subSize || subSize.unknown) break;
            const subValStart = p + subIdLen + subSize.length;
            const subValEnd = subValStart + subSize.value;
            if (subValEnd > bodyEnd) break;

            if (subIdLen === 3 && bytes[p] === 0x2a && bytes[p + 1] === 0xd7 && bytes[p + 2] === 0xb1) {
              let scale = 0;
              for (let k = subValStart; k < subValEnd; k++) scale = scale * 256 + bytes[k];
              if (scale > 0) timecodeScale = scale;
            } else if (subIdLen === 2 && bytes[p] === 0x44 && bytes[p + 1] === 0x89) {
              durationOffset = subValStart;
              durationLen = subSize.value;
            }
            p = subValEnd;
          }

          const durationTicks = (durationMs * 1e6) / timecodeScale;
          if (durationOffset !== -1 && (durationLen === 4 || durationLen === 8)) {
            const copy = new Uint8Array(bytes);
            const dv = new DataView(copy.buffer);
            if (durationLen === 8) dv.setFloat64(durationOffset, durationTicks, false);
            else dv.setFloat32(durationOffset, durationTicks, false);
            return new Blob([copy], { type: blob.type });
          }

          // Insertar Duration (11 bytes: ID 0x4489 + VINT 0x88 + float64 BE)
          const durElem = new Uint8Array(11);
          durElem[0] = 0x44;
          durElem[1] = 0x89;
          durElem[2] = 0x88;
          new DataView(durElem.buffer).setFloat64(3, durationTicks, false);

          const newInfoVint = encodeEbmlVint(sizeInfo.value + durElem.length, sizeInfo.length);
          const infoDelta = durElem.length + (newInfoVint.length - sizeInfo.length);

          let outBytes;
          if (segSize.unknown) {
            outBytes = new Uint8Array(bytes.length + infoDelta);
            let o = 0;
            outBytes.set(bytes.subarray(0, cur + idLen), o);
            o += cur + idLen;
            outBytes.set(newInfoVint, o);
            o += newInfoVint.length;
            outBytes.set(bytes.subarray(bodyStart, bodyEnd), o);
            o += bodyEnd - bodyStart;
            outBytes.set(durElem, o);
            o += durElem.length;
            outBytes.set(bytes.subarray(bodyEnd), o);
          } else {
            const newSegVint = encodeEbmlVint(segSize.value + infoDelta, segSize.length);
            const segDelta = newSegVint.length - segSize.length;
            outBytes = new Uint8Array(bytes.length + infoDelta + segDelta);
            let o = 0;
            outBytes.set(bytes.subarray(0, segSizeOffset), o);
            o += segSizeOffset;
            outBytes.set(newSegVint, o);
            o += newSegVint.length;
            outBytes.set(bytes.subarray(segSizeOffset + segSize.length, cur + idLen), o);
            o += cur + idLen - (segSizeOffset + segSize.length);
            outBytes.set(newInfoVint, o);
            o += newInfoVint.length;
            outBytes.set(bytes.subarray(bodyStart, bodyEnd), o);
            o += bodyEnd - bodyStart;
            outBytes.set(durElem, o);
            o += durElem.length;
            outBytes.set(bytes.subarray(bodyEnd), o);
          }
          return new Blob([outBytes], { type: blob.type });
        }

        if (sizeInfo.unknown || bodyEnd <= cur) break;
        cur = bodyEnd;
      }
      return blob;
    } catch {
      return blob;
    }
  }

  function restartSceneFromBeginning(opts = null) {
    if (customExporter && typeof customExporter.restart === "function") {
      customExporter.restart(opts || { recording: false, durationSec: 0 });
      return;
    }
    const replayBtn = document.getElementById("btn-replay") || document.getElementById("btnRestart");
    if (replayBtn) {
      replayBtn.click();
      return;
    }
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "r", code: "KeyR", bubbles: true }));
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

  function createDownloadControl() {
    const wrap = document.createElement("div");
    wrap.className = "love-export-wrap";

    const btn = document.createElement("button");
    btn.className = "love-download-btn";
    btn.type = "button";
    btn.setAttribute("aria-haspopup", "menu");
    btn.setAttribute("aria-expanded", "false");
    btn.title = "Descargar en HTML, PNG, JPG, WebP o Video";

    const iconSvg =
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>' +
      '<polyline points="7 10 12 15 17 10"/>' +
      '<line x1="12" y1="15" x2="12" y2="3"/>' +
      "</svg>";

    const defaultMarkup = `${iconSvg}<span>Descargar ▾</span>`;
    btn.innerHTML = defaultMarkup;

    const menu = document.createElement("div");
    menu.className = "love-export-menu";
    menu.setAttribute("role", "menu");
    menu.hidden = true;

    let statusResetTimer = 0;
    let activeVideoStop = null;
    let activeGifCancel = null;
    let customDurationSec = 20;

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

    function closeMenu() {
      menu.hidden = true;
      btn.setAttribute("aria-expanded", "false");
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

    function startVideoRecording(durationSec) {
      closeMenu();
      if (isRecordingBusy()) {
        stopActiveRecording();
        return;
      }

      const supportedFormats = getSupportedVideoFormats();
      const fmt = supportedFormats[0] || null;
      const src = findPrimaryCanvas();
      const hasCustom = Boolean(customExporter && typeof customExporter.drawVideoFrame === "function");
      if (!fmt || (!src && !hasCustom)) {
        setBtnStatus("Video no soportado", 2200);
        return;
      }

      // Reiniciar la escena ANTES de iniciar el stream para que Frame 0 ya sea t=0 limpio (sin cuadro negro inicial)
      restartSceneFromBeginning({ recording: true, durationSec });

      requestAnimationFrame(() => {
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

        // Presupuesto HD calibrado por área de píxeles (evita aplastar pantallas portrait a ~440px):
        // - Móvil: hasta 1440px lado largo / 1.15M px (~676x1440 o 810x1440) @ 6-9 Mbps
        // - Escritorio: Full HD real hasta 1920px / 2.1M px (1920x1080 o 1080x1920) @ 10-16 Mbps
        const isCompactMobile =
          window.innerWidth <= 768 ||
          (typeof window.matchMedia === "function" && window.matchMedia("(pointer: coarse)").matches);
        const maxLongDim = isCompactMobile ? 1440 : 1920;
        const maxArea = isCompactMobile ? 1150000 : 2100000;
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
          ? Math.round(LoveMath.clamp(targetArea * 7.2, 6000000, 9500000))
          : Math.round(LoveMath.clamp(targetArea * 7.8, 10000000, 16000000));

        // Montar recCanvas en el DOM (1x1 px a 0.4% opacidad por encima del canvas para evitar occlusion culling en GPU)
        // Evita el recorte de timestamps/duración que sufre captureStream() en canvas desconectados u ocluidos en Chromium
        const recCanvas = document.createElement("canvas");
        recCanvas.width = targetW;
        recCanvas.height = targetH;
        recCanvas.setAttribute("aria-hidden", "true");
        recCanvas.style.cssText =
          "position:fixed;left:0;top:0;width:1px;height:1px;opacity:0.004;pointer-events:none;z-index:2147483000;";
        document.body.appendChild(recCanvas);

        const recCtx = recCanvas.getContext("2d", { alpha: false });
        recCtx.imageSmoothingEnabled = true;
        recCtx.imageSmoothingQuality = "high";
        const bg = getSceneBgColor();
        const targetFps = 30;
        const frameIntervalMs = 1000 / targetFps;
        const targetMs = durationSec > 0 ? durationSec * 1000 : 0;

        function paintRecCanvas() {
          if (hasCustom) {
            customExporter.drawVideoFrame(recCtx, targetW, targetH);
          } else {
            recCtx.fillStyle = bg;
            recCtx.fillRect(0, 0, targetW, targetH);
            recCtx.drawImage(src, 0, 0, targetW, targetH);
            drawOverlayTextIfPresent(recCtx, targetW, targetH);
          }
        }

        // Pintar el cuadro t=0 real antes de abrir el stream para alinear PTS=0 con el inicio de la escena
        paintRecCanvas();

        let stream = recCanvas.captureStream(0);
        let videoTrack = stream.getVideoTracks()[0] || null;
        let useManualFrame = Boolean(videoTrack && typeof videoTrack.requestFrame === "function");
        if (!useManualFrame) {
          stream.getTracks().forEach((t) => t.stop());
          stream = recCanvas.captureStream(targetFps);
          videoTrack = stream.getVideoTracks()[0] || null;
        }

        const chunks = [];
        let recorder = null;
        let activeFmt = fmt;
        for (let i = 0; i < supportedFormats.length; i++) {
          const cand = supportedFormats[i];
          try {
            const options = { videoBitsPerSecond: targetBitrate };
            if (cand.mime) options.mimeType = cand.mime;
            recorder = new MediaRecorder(stream, options);
            activeFmt = cand;
            break;
          } catch {
            // Probar el siguiente perfil compatible
          }
        }
        if (!recorder) {
          recorder = new MediaRecorder(stream);
        }

        let recRafId = 0;
        let recHeartbeatId = 0;
        let recTickId = 0;
        let finishTimerId = 0;
        let recordingStartedAt = 0;
        let recordedDurationMs = 0;
        let lastPushAt = -Infinity;
        let finishing = false;
        let cleaned = false;

        function pushFrame() {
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
          if (recCanvas.parentNode) recCanvas.remove();
          activeVideoStop = null;
          btn.classList.remove("recording");
        }

        function requestGracefulStop(isManual) {
          if (finishing || cleaned) return;
          finishing = true;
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
          const tailMs = isManual ? 140 : isCompactMobile ? 220 : 160;
          const stopDelayMs = isCompactMobile ? 160 : 100;
          const flushEndAt = performance.now() + tailMs;

          function pumpTail() {
            if (cleaned) return;
            const now = performance.now();
            if (now < flushEndAt) {
              if (now - lastPushAt >= frameIntervalMs * 0.85) {
                pushFrame();
                lastPushAt = now;
              }
              finishTimerId = setTimeout(pumpTail, 34);
              return;
            }
            cancelAnimationFrame(recRafId);
            clearInterval(recHeartbeatId);
            pushFrame();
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
          // Sincronizar el reloj al instante exacto en que el encoder abre la sesión (sin descontar warmup)
          recordingStartedAt = performance.now();
          pushFrame();
          lastPushAt = recordingStartedAt;
          updateRecLabel();

          function step() {
            if (cleaned || finishing) return;
            const now = performance.now();
            const elapsed = now - recordingStartedAt;
            if (now - lastPushAt >= frameIntervalMs * 0.9) {
              pushFrame();
              lastPushAt = now;
            }
            if (targetMs > 0 && elapsed >= targetMs) {
              requestGracefulStop(false);
              return;
            }
            recRafId = requestAnimationFrame(step);
          }
          recRafId = requestAnimationFrame(step);

          // Respaldo por temporizador si rAF se ralentiza en escenas muy pesadas
          recHeartbeatId = setInterval(() => {
            if (cleaned || finishing) return;
            const now = performance.now();
            if (targetMs > 0 && now - recordingStartedAt >= targetMs) {
              requestGracefulStop(false);
              return;
            }
            if (now - lastPushAt >= frameIntervalMs * 1.45) {
              pushFrame();
              lastPushAt = now;
            }
          }, 50);
        };

        recorder.onstop = async () => {
          const finalDurMs = recordedDurationMs || (recordingStartedAt > 0 ? performance.now() - recordingStartedAt : 0);
          cleanupResources();

          if (chunks.length === 0) {
            setBtnStatus("Sin video", 1800);
            return;
          }
          const actualMime = recorder.mimeType || activeFmt.mime || "video/webm";
          const isMp4 = actualMime.toLowerCase().includes("mp4");
          const ext = isMp4 ? "mp4" : "webm";
          const expectedDurMs = targetMs > 0 ? Math.max(targetMs, finalDurMs) : finalDurMs;
          let blob = new Blob(chunks, { type: actualMime });
          if (isMp4) {
            blob = await remuxFragmentedMp4ToFlat(blob, expectedDurMs);
          } else if (expectedDurMs > 0) {
            blob = await patchWebmDuration(blob, expectedDurMs);
          }
          deliverBlob(blob, `${getSceneBaseName()}.${ext}`);
          const durLabel = expectedDurMs > 0 ? ` · ${(expectedDurMs / 1000).toFixed(1)}s` : "";
          setBtnStatus(`✓ ${ext.toUpperCase()}${durLabel}`, 2400);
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

      // Reiniciar la animación desde el principio automáticamente
      restartSceneFromBeginning({ recording: true, durationSec });

      requestAnimationFrame(() => {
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
          const fmt = hasVideo ? pickBestVideoFormat() : null;
          const fmtLabel = fmt ? fmt.label : "WebM";
          if (withTopDivider) addMenuDivider();
          addMenuSection(hasVideo ? `Video y GIF (desde el inicio)` : "GIF animado (desde el inicio)");
          if (supportsGifExport()) {
            addMenuItem("✨", "GIF animado HD · 6 s (.gif)", "Bucle infinito nítido para WhatsApp", () => startGifRecording(6, 15));
          }
          if (hasVideo) {
            addMenuItem("🎬", `Video corto · 8 s (.${fmtLabel.toLowerCase()})`, "Reinicia y graba 8 s exactos en 30 FPS", () => startVideoRecording(8));
            addMenuItem("🎞", `Video completo · 15 s (.${fmtLabel.toLowerCase()})`, "Reinicia y graba 15 s completos", () => startVideoRecording(15));
            addMenuItem("⏺", `Grabar libre (.${fmtLabel.toLowerCase()})`, "Reinicia ahora y detén cuando quieras", () => startVideoRecording(0));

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
      const willOpen = menu.hidden;
      if (willOpen) {
        rebuildMenuItems();
        menu.hidden = false;
        btn.setAttribute("aria-expanded", "true");
      } else {
        closeMenu();
      }
    });

    menu.addEventListener("pointerdown", (e) => e.stopPropagation());
    document.addEventListener("click", (e) => {
      if (!menu.hidden && !wrap.contains(e.target)) {
        closeMenu();
      }
    });
    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !menu.hidden) {
        e.preventDefault();
        closeMenu();
      }
    }, true);

    wrap.appendChild(btn);
    wrap.appendChild(menu);
    return wrap;
  }

  function ensureTopBar(backHref = "../index.html", label = "← Galería", showDownload = true) {
    if (IS_STANDALONE) return null;

    let bar = document.querySelector(".love-top-bar");
    if (!bar) {
      bar = document.createElement("div");
      bar.className = "love-top-bar";
      document.body.appendChild(bar);
    }

    if (!bar.querySelector(".love-back-link")) {
      const link = document.createElement("a");
      link.className = "love-back-link";
      link.href = IS_EMBEDDED ? "#galeria" : backHref;
      link.textContent = label;
      link.addEventListener("pointerdown", (e) => e.stopPropagation());
      link.addEventListener("click", (e) => {
        if (IS_EMBEDDED && window.parent && window.parent !== window) {
          e.preventDefault();
          window.parent.postMessage({ type: "love:close-scene" }, "*");
          return;
        }
        if (cameFromGallery(backHref)) {
          e.preventDefault();
          window.history.back();
        }
      });
      bar.appendChild(link);
    }

    if (showDownload && !bar.querySelector(".love-export-wrap")) {
      bar.appendChild(createDownloadControl());
    }

    return bar;
  }

  function registerExporter(exporter) {
    customExporter = exporter || null;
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
  };
})(window);
