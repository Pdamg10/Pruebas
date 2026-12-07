/* Love Shared Scene Dashboard & Math Utilities
 * Centraliza la barra superior ("← Galería" + "Descargar"), el dashboard
 * interactivo (.controls) y funciones matemáticas comunes para todas las escenas.
 */
(function (global) {
  "use strict";

  const currentScriptEl = document.currentScript;
  const IS_STANDALONE = Boolean(currentScriptEl && currentScriptEl.dataset.standalone === "true");
  const IS_EMBEDDED = Boolean(currentScriptEl && currentScriptEl.dataset.embedded === "true");
  const SCENE_FILE_HINT = (currentScriptEl && currentScriptEl.dataset.sceneFile) || "";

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

  function triggerBlobDownload(content, filename) {
    const blob = new Blob([content], { type: "text/html;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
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

  function createDownloadButton() {
    const filename = getSceneFilename();
    const btn = document.createElement("button");
    btn.className = "love-download-btn";
    btn.type = "button";
    btn.title = `Descargar ${filename} listo para abrir sin internet`;

    const iconSvg =
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>' +
      '<polyline points="7 10 12 15 17 10"/>' +
      '<line x1="12" y1="15" x2="12" y2="3"/>' +
      "</svg>";

    const defaultMarkup = `${iconSvg}<span>Descargar</span>`;
    btn.innerHTML = defaultMarkup;

    btn.addEventListener("pointerdown", (e) => e.stopPropagation());
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      if (btn.disabled) return;
      btn.disabled = true;
      btn.innerHTML = `${iconSvg}<span>Preparando…</span>`;
      try {
        if (IS_EMBEDDED && window.parent && window.parent !== window) {
          window.parent.postMessage({ type: "love:download-scene", file: filename }, "*");
          btn.innerHTML = `${iconSvg}<span>✓ Descargado</span>`;
        } else {
          const standaloneHtml = await buildStandaloneHtml();
          triggerBlobDownload(standaloneHtml, filename);
          btn.innerHTML = `${iconSvg}<span>✓ Descargado</span>`;
        }
      } catch (err) {
        console.error("Error al descargar la escena:", err);
        btn.innerHTML = `${iconSvg}<span>Error</span>`;
      } finally {
        setTimeout(() => {
          btn.innerHTML = defaultMarkup;
          btn.disabled = false;
        }, 1600);
      }
    });

    return btn;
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

    if (showDownload && !bar.querySelector(".love-download-btn")) {
      bar.appendChild(createDownloadButton());
    }

    return bar;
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

  // En modo embebido (bundle offline), Esc vuelve a la galería salvo en inputs editables
  if (IS_EMBEDDED && window.parent && window.parent !== window) {
    window.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      const el = document.activeElement;
      if (el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT" || el.isContentEditable)) {
        return;
      }
      window.parent.postMessage({ type: "love:close-scene" }, "*");
    });
  }

  // Auto-inyección de la barra superior ("← Galería" + "Descargar")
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
  global.LoveSceneUI = { mount, ensureBackLink: ensureTopBar, ensureTopBar, applyTheme, buildStandaloneHtml };
})(window);
