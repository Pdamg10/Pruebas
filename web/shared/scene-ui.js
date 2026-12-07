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
    let recRafId = 0;
    let recTickId = 0;
    let recAutoStopId = 0;

    function setBtnStatus(label, revertMs = 1800) {
      clearTimeout(statusResetTimer);
      btn.innerHTML = `${iconSvg}<span>${label}</span>`;
      if (revertMs > 0) {
        statusResetTimer = setTimeout(() => {
          if (!activeRecorder) {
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
      if (activeRecorder) {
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

      if (supportsVideoExport()) {
        const fmt = pickBestVideoFormat();
        const fmtLabel = fmt ? fmt.label : "WebM";
        addMenuDivider();
        addMenuSection(`Video animado (${fmtLabel} HD)`);
        addMenuItem("🎬", `Video corto · 8 s (.${fmtLabel.toLowerCase()})`, "Grabación automática en 30 FPS", () => startVideoRecording(8));
        addMenuItem("🎞", `Video completo · 15 s (.${fmtLabel.toLowerCase()})`, "Ideal para florecimientos completos", () => startVideoRecording(15));
        addMenuItem("⏺", `Grabar libre (.${fmtLabel.toLowerCase()})`, "Inicia ahora y detén cuando quieras", () => startVideoRecording(0));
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
      if (activeRecorder) {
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
