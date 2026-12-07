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
    setTimeout(() => URL.revokeObjectURL(url), 2500);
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
      const ctx = out.getContext("2d");
      ctx.fillStyle = getSceneBgColor();
      ctx.fillRect(0, 0, w, h);
      ctx.drawImage(src, 0, 0, w, h);
      drawOverlayTextIfPresent(ctx, w, h);
      return out;
    }

    return captureDomToCanvasFallback();
  }

  function pickBestVideoFormat() {
    if (typeof MediaRecorder === "undefined" || typeof MediaRecorder.isTypeSupported !== "function") {
      return null;
    }
    const candidates = [
      { mime: "video/mp4;codecs=avc1.42E01E", ext: "mp4", label: "MP4" },
      { mime: "video/mp4;codecs=avc1", ext: "mp4", label: "MP4" },
      { mime: "video/mp4", ext: "mp4", label: "MP4" },
      { mime: "video/webm;codecs=vp9", ext: "webm", label: "WebM" },
      { mime: "video/webm;codecs=vp8", ext: "webm", label: "WebM" },
      { mime: "video/webm", ext: "webm", label: "WebM" },
    ];
    for (const c of candidates) {
      if (MediaRecorder.isTypeSupported(c.mime)) return c;
    }
    return { mime: "", ext: "webm", label: "WebM" };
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

  function restartSceneFromBeginning() {
    if (customExporter && typeof customExporter.restart === "function") {
      customExporter.restart();
      return;
    }
    const replayBtn = document.getElementById("btn-replay") || document.getElementById("btnRestart");
    if (replayBtn) {
      replayBtn.click();
      return;
    }
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "r", code: "KeyR", bubbles: true }));
  }

  // ---- Codificador GIF89a animado puro en JS (mediana-corte 256 colores + LZW, cero dependencias) ----
  function buildMedianCutPalette(framesRgba, width, height) {
    const hist = new Int32Array(32768);
    const totalPixels = width * height;
    const pixelStep = totalPixels > 160000 ? 4 : totalPixels > 60000 ? 2 : 1;
    const sampleCount = Math.min(framesRgba.length, 14);
    for (let s = 0; s < sampleCount; s++) {
      const fIdx = sampleCount === 1 ? 0 : Math.floor((s * (framesRgba.length - 1)) / (sampleCount - 1));
      const data = framesRgba[fIdx];
      for (let p = 0; p < totalPixels; p += pixelStep) {
        const off = p * 4;
        const idx = ((data[off] >> 3) << 10) | ((data[off + 1] >> 3) << 5) | (data[off + 2] >> 3);
        hist[idx]++;
      }
    }

    const entries = [];
    for (let i = 0; i < 32768; i++) {
      const count = hist[i];
      if (count > 0) {
        entries.push({
          r: ((i >> 10) & 31) * 8 + 4,
          g: ((i >> 5) & 31) * 8 + 4,
          b: (i & 31) * 8 + 4,
          count,
        });
      }
    }

    if (entries.length === 0) {
      entries.push({ r: 0, g: 0, b: 0, count: 1 });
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
        total += c.count;
      }
      const rSpan = rMax - rMin;
      const gSpan = gMax - gMin;
      const bSpan = bMax - bMin;
      const maxSpan = Math.max(rSpan, gSpan, bSpan);
      return { items, total, rSpan, gSpan, bSpan, maxSpan };
    }

    const boxes = [makeBox(entries)];
    while (boxes.length < 256) {
      let bestIdx = -1;
      let bestScore = 0;
      for (let i = 0; i < boxes.length; i++) {
        const b = boxes[i];
        if (b.items.length < 2 || b.maxSpan === 0) continue;
        const score = b.total * b.maxSpan;
        if (score > bestScore) {
          bestScore = score;
          bestIdx = i;
        }
      }
      if (bestIdx === -1) break;
      const box = boxes[bestIdx];
      const ch = box.rSpan >= box.gSpan && box.rSpan >= box.bSpan ? "r" : box.gSpan >= box.bSpan ? "g" : "b";
      box.items.sort((a, b) => a[ch] - b[ch]);
      let half = box.total / 2;
      let acc = 0;
      let split = 1;
      for (let i = 0; i < box.items.length - 1; i++) {
        acc += box.items[i].count;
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
        rSum += c.r * c.count;
        gSum += c.g * c.count;
        bSum += c.b * c.count;
        tot += c.count;
      }
      palette[i * 3] = Math.round(rSum / tot);
      palette[i * 3 + 1] = Math.round(gSum / tot);
      palette[i * 3 + 2] = Math.round(bSum / tot);
    }

    return { palette, palCount };
  }

  function encodeLzwGif(indexedPixels, outBytes) {
    const minCodeSize = 8;
    const clearCode = 256;
    const eoiCode = 257;
    outBytes.push(minCodeSize);

    const subBlock = new Uint8Array(256);
    let subLen = 0;
    let bitBuf = 0;
    let bitCount = 0;

    function flushSubBlock() {
      if (subLen > 0) {
        outBytes.push(subLen);
        for (let i = 0; i < subLen; i++) outBytes.push(subBlock[i]);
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
    outBytes.push(0x00); // Fin de bloques de imagen
  }

  function encodeAnimatedGif(framesRgba, width, height, delayCs) {
    const { palette, palCount } = buildMedianCutPalette(framesRgba, width, height);
    const lut = new Int16Array(32768);
    lut.fill(-1);

    function mapPixel(r, g, b) {
      const key = ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3);
      let idx = lut[key];
      if (idx !== -1) return idx;
      let best = 0;
      let bestDist = 1e9;
      for (let i = 0; i < palCount; i++) {
        const dr = r - palette[i * 3];
        const dg = g - palette[i * 3 + 1];
        const db = b - palette[i * 3 + 2];
        const d = dr * dr + dg * dg + db * db;
        if (d < bestDist) {
          bestDist = d;
          best = i;
          if (d === 0) break;
        }
      }
      lut[key] = best;
      return best;
    }

    const out = [];
    // Cabecera GIF89a
    out.push(0x47, 0x49, 0x46, 0x38, 0x39, 0x61);
    // Logical Screen Descriptor
    out.push(width & 0xff, (width >> 8) & 0xff, height & 0xff, (height >> 8) & 0xff, 0xf7, 0x00, 0x00);
    // Global Color Table (256 colores)
    for (let i = 0; i < 768; i++) out.push(palette[i]);
    // NETSCAPE2.0 (loop infinito)
    out.push(
      0x21, 0xff, 0x0b,
      0x4e, 0x45, 0x54, 0x53, 0x43, 0x41, 0x50, 0x45, 0x32, 0x2e, 0x30,
      0x03, 0x01, 0x00, 0x00, 0x00
    );

    const totalPixels = width * height;
    const indexed = new Uint8Array(totalPixels);
    const delayLo = delayCs & 0xff;
    const delayHi = (delayCs >> 8) & 0xff;

    for (let f = 0; f < framesRgba.length; f++) {
      const data = framesRgba[f];
      for (let p = 0; p < totalPixels; p++) {
        const off = p * 4;
        indexed[p] = mapPixel(data[off], data[off + 1], data[off + 2]);
      }
      // Graphic Control Extension
      out.push(0x21, 0xf9, 0x04, 0x00, delayLo, delayHi, 0x00, 0x00);
      // Image Descriptor
      out.push(0x2c, 0x00, 0x00, 0x00, 0x00, width & 0xff, (width >> 8) & 0xff, height & 0xff, (height >> 8) & 0xff, 0x00);
      // LZW Image Data
      encodeLzwGif(indexed, out);
    }

    out.push(0x3b); // Trailer GIF
    return new Blob([new Uint8Array(out)], { type: "image/gif" });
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
    let activeRecorder = null;
    let activeGifCancel = null;
    let recRafId = 0;
    let recTickId = 0;
    let recAutoStopId = 0;

    function isRecordingBusy() {
      return Boolean(activeRecorder || activeGifCancel);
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
      if (activeRecorder && activeRecorder.state === "recording") {
        activeRecorder.stop();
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
        jpg: { mime: "image/jpeg", ext: "jpg", quality: 0.94, label: "JPG" },
        webp: { mime: "image/webp", ext: "webp", quality: 0.94, label: "WebP" },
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

      const fmt = pickBestVideoFormat();
      const src = findPrimaryCanvas();
      const hasCustom = Boolean(customExporter && typeof customExporter.drawVideoFrame === "function");
      if (!fmt || (!src && !hasCustom)) {
        setBtnStatus("Video no soportado", 2200);
        return;
      }

      // Reiniciar y reproducir la animación desde el principio antes de grabar
      restartSceneFromBeginning();

      // Esperar 1 frame para que la escena renderice t=0 limpio antes del primer cuadro del video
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
          targetW = 1280;
          targetH = 720;
        }

        // Limitar a 1080p y forzar dimensiones pares (requisito de codificadores H.264/MP4)
        const maxDim = 1920;
        if (targetW > maxDim || targetH > maxDim) {
          const ratio = Math.min(maxDim / targetW, maxDim / targetH);
          targetW = Math.round(targetW * ratio);
          targetH = Math.round(targetH * ratio);
        }
        targetW = Math.max(2, targetW - (targetW % 2));
        targetH = Math.max(2, targetH - (targetH % 2));

        const recCanvas = document.createElement("canvas");
        recCanvas.width = targetW;
        recCanvas.height = targetH;
        const recCtx = recCanvas.getContext("2d");
        const bg = getSceneBgColor();

        function drawFrame() {
          if (hasCustom) {
            customExporter.drawVideoFrame(recCtx, targetW, targetH);
          } else {
            recCtx.fillStyle = bg;
            recCtx.fillRect(0, 0, targetW, targetH);
            recCtx.drawImage(src, 0, 0, targetW, targetH);
            drawOverlayTextIfPresent(recCtx, targetW, targetH);
          }
          recRafId = requestAnimationFrame(drawFrame);
        }
        drawFrame();

        const stream = recCanvas.captureStream(30);
        const chunks = [];
        let recorder;
        try {
          const options = { videoBitsPerSecond: 6000000 };
          if (fmt.mime) options.mimeType = fmt.mime;
          recorder = new MediaRecorder(stream, options);
        } catch {
          recorder = new MediaRecorder(stream);
        }

        activeRecorder = recorder;
        const startedAt = Date.now();
        btn.classList.add("recording");

        function updateRecLabel() {
          const sec = Math.floor((Date.now() - startedAt) / 1000);
          const mm = String(Math.floor(sec / 60)).padStart(2, "0");
          const ss = String(sec % 60).padStart(2, "0");
          if (durationSec > 0) {
            const left = Math.max(0, durationSec - sec);
            btn.innerHTML = `<span>● ${left}s · Detener</span>`;
          } else {
            btn.innerHTML = `<span>⏹ ${mm}:${ss} · Detener</span>`;
          }
        }
        updateRecLabel();
        recTickId = setInterval(updateRecLabel, 350);

        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) chunks.push(ev.data);
        };

        recorder.onstop = () => {
          cancelAnimationFrame(recRafId);
          clearInterval(recTickId);
          clearTimeout(recAutoStopId);
          stream.getTracks().forEach((t) => t.stop());
          activeRecorder = null;
          btn.classList.remove("recording");

          if (chunks.length === 0) {
            setBtnStatus("Sin video", 1800);
            return;
          }
          const actualMime = recorder.mimeType || fmt.mime || "video/webm";
          const isMp4 = actualMime.toLowerCase().includes("mp4");
          const ext = isMp4 ? "mp4" : "webm";
          const blob = new Blob(chunks, { type: actualMime });
          deliverBlob(blob, `${getSceneBaseName()}.${ext}`);
          setBtnStatus(`✓ ${ext.toUpperCase()} guardado`, 2200);
        };

        recorder.onerror = () => {
          cancelAnimationFrame(recRafId);
          clearInterval(recTickId);
          clearTimeout(recAutoStopId);
          stream.getTracks().forEach((t) => t.stop());
          activeRecorder = null;
          btn.classList.remove("recording");
          setBtnStatus("Error video", 2000);
        };

        recorder.start(250);
        if (durationSec > 0) {
          recAutoStopId = setTimeout(stopActiveRecording, durationSec * 1000);
        }
      });
    }

    function startGifRecording(durationSec = 6, fps = 12) {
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
      restartSceneFromBeginning();

      requestAnimationFrame(() => {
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
          baseW = 540;
          baseH = 540;
        }

        const maxGifDim = 540;
        const ratio = Math.min(1, maxGifDim / Math.max(baseW, baseH));
        const gifW = Math.max(2, Math.round(baseW * ratio));
        const gifH = Math.max(2, Math.round(baseH * ratio));

        const capCanvas = document.createElement("canvas");
        capCanvas.width = gifW;
        capCanvas.height = gifH;
        const capCtx = capCanvas.getContext("2d", { willReadFrequently: true });
        const bg = getSceneBgColor();

        const frames = [];
        const targetFrames = Math.max(6, Math.round(durationSec * fps));
        const intervalMs = Math.round(1000 / fps);
        const delayCs = Math.max(2, Math.round(100 / fps));
        const startedAt = Date.now();
        let finished = false;

        btn.classList.add("recording");

        function finishGif() {
          if (finished) return;
          finished = true;
          clearInterval(captureTimer);
          clearInterval(recTickId);
          activeGifCancel = null;
          btn.classList.remove("recording");

          if (frames.length === 0) {
            setBtnStatus("Sin frames", 1800);
            return;
          }

          setBtnStatus("⚙ Creando GIF…", 0);
          setTimeout(() => {
            try {
              const gifBlob = encodeAnimatedGif(frames, gifW, gifH, delayCs);
              deliverBlob(gifBlob, `${getSceneBaseName()}.gif`);
              setBtnStatus("✓ GIF guardado", 2200);
            } catch (err) {
              console.error("Error codificando GIF:", err);
              setBtnStatus("Error GIF", 2000);
            }
          }, 24);
        }

        activeGifCancel = finishGif;

        function captureOneFrame() {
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
          if (frames.length >= targetFrames) {
            finishGif();
          }
        }

        function updateGifLabel() {
          const left = Math.max(0, durationSec - Math.floor((Date.now() - startedAt) / 1000));
          btn.innerHTML = `<span>● GIF ${left}s · Detener</span>`;
        }

        updateGifLabel();
        captureOneFrame();
        const captureTimer = setInterval(captureOneFrame, intervalMs);
        recTickId = setInterval(updateGifLabel, 300);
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

      addMenuSection("Archivo interactivo");
      addMenuItem("🌐", "Página HTML (.html)", "Animación completa 100% sin internet", exportHtml);

      addMenuDivider();
      addMenuSection("Imagen en alta calidad");
      addMenuItem("🖼", "Foto PNG (HD)", "Máxima nitidez sin pérdida", () => exportImage("png"));
      addMenuItem("📷", "Foto JPG (HD)", "Ligera, ideal para WhatsApp / redes", () => exportImage("jpg"));
      addMenuItem("⚡", "Foto WebP (HD)", "Alta calidad y peso mínimo", () => exportImage("webp"));

      if (supportsVideoExport() || supportsGifExport()) {
        const hasVideo = supportsVideoExport();
        const fmt = hasVideo ? pickBestVideoFormat() : null;
        const fmtLabel = fmt ? fmt.label : "WebM";
        addMenuDivider();
        addMenuSection(hasVideo ? `Video y GIF (desde el inicio)` : "GIF animado (desde el inicio)");
        if (supportsGifExport()) {
          addMenuItem("✨", "GIF animado · 6 s (.gif)", "Bucle infinito compatible con WhatsApp", () => startGifRecording(6, 12));
        }
        if (hasVideo) {
          addMenuItem("🎬", `Video corto · 8 s (.${fmtLabel.toLowerCase()})`, "Reinicia y graba 8 s en 30 FPS", () => startVideoRecording(8));
          addMenuItem("🎞", `Video completo · 15 s (.${fmtLabel.toLowerCase()})`, "Reinicia y graba florecimiento completo", () => startVideoRecording(15));
          addMenuItem("⏺", `Grabar libre (.${fmtLabel.toLowerCase()})`, "Reinicia ahora y detén cuando quieras", () => startVideoRecording(0));
        }
      } else {
        addMenuDivider();
        const note = document.createElement("div");
        note.className = "love-export-note";
        note.textContent = "Esta escena usa animación HTML/CSS (disponible en HTML, PNG, JPG y WebP).";
        menu.appendChild(note);
      }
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
