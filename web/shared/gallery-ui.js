/* Love — Motor Compartido del Hub y Páginas de Categoría Tematizadas */
(function () {
  "use strict";

  const categories = window.LOVE_CATEGORIES || [];
  const scenes = window.LOVE_SCENES || [];
  let pageMode = (document.body && document.body.dataset.page) || "hub";
  let currentCat = categories.find((c) => c.id === pageMode) || null;
  let activeAmbientMode = currentCat ? currentCat.ambientMode : "hub";

  const HUB_DEFAULT_THEME = {
    "--bg": "#06050c",
    "--accent": "#ff4d6d",
    "--accent-2": "#c084fc",
    "--accent-3": "#ffd166",
    "--glow-1": "rgba(255, 77, 109, 0.22)",
    "--glow-2": "rgba(192, 132, 252, 0.2)",
    "--glow-3": "rgba(255, 209, 102, 0.14)",
  };

  function applyThemeVars(theme) {
    const target = theme || HUB_DEFAULT_THEME;
    const root = document.documentElement.style;
    Object.keys(target).forEach((k) => root.setProperty(k, target[k]));
  }

  applyThemeVars(currentCat ? currentCat.theme : HUB_DEFAULT_THEME);

  function countFor(catId) {
    return scenes.filter((s) => s.category === catId).length;
  }

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderTopNav() {
    const wrap = document.getElementById("topNavWrap");
    if (!wrap) return;
    const items = [
      `<a class="nav-pill ${pageMode === "hub" ? "active" : ""}" href="index.html" data-page-target="hub">✦ Inicio <span class="nav-count">${scenes.length}</span></a>`,
      ...categories.map(
        (cat) =>
          `<a class="nav-pill ${pageMode === cat.id ? "active" : ""}" href="${cat.page}" data-page-target="${cat.id}">${cat.icon} ${esc(cat.shortName)} <span class="nav-count">${countFor(cat.id)}</span></a>`
      ),
    ];
    wrap.innerHTML = `<nav class="top-nav" aria-label="Categorías de la galería">${items.join("")}</nav>`;
  }

  function renderHub() {
    const header = document.getElementById("pageHeader");
    const content = document.getElementById("pageContent");
    if (!header || !content) return;

    const faviconSrc = window.LOVE_FAVICON_URI || "favicon.svg";
    const eyebrowText = window.LOVE_OFFLINE_MODE
      ? `Love · Galería Offline (${scenes.length} escenas)`
      : "Love · Creative Coding Gallery";

    header.innerHTML = `
      <div class="brand-mark">
        <img src="${faviconSrc}" alt="Emblema de Love" width="68" height="68" />
      </div>
      <br />
      <span class="eyebrow">${eyebrowText}</span>
      <h1>Escenas Generativas &amp; Arte Visual</h1>
      <p class="subtitle">
        Explora la colección organizada por temáticas. Cada sección tiene su propia atmósfera visual y todas las escenas se pueden descargar en HTML, imagen HD, GIF o Video MP4.
      </p>
      <div class="hero-stats" aria-label="Resumen de la colección">
        <span class="stat-pill"><strong>${scenes.length}</strong> escenas</span>
        <span class="stat-sep" aria-hidden="true"></span>
        <span class="stat-pill"><strong>${categories.length}</strong> colecciones temáticas</span>
        <span class="stat-sep" aria-hidden="true"></span>
        <span class="stat-pill">Descarga en <strong>HTML · PNG · GIF · MP4</strong></span>
      </div>
    `;

    const cardsHtml = categories
      .map((cat, idx) => {
        const list = scenes.filter((s) => s.category === cat.id);
        const chips = list
          .slice(0, 5)
          .map((s) => `<span class="preview-chip">${s.icon} ${esc(s.title.split("—")[0].trim())}</span>`)
          .join("");
        const more = list.length > 5 ? `<span class="preview-chip">+${list.length - 5} más</span>` : "";
        return `
          <a class="cat-card" href="${cat.page}" data-page-target="${cat.id}" style="--cat-accent: ${cat.accent}; animation-delay: ${idx * 70}ms">
            <div>
              <div class="cat-card-top">
                <span class="cat-card-icon">${cat.icon}</span>
                <span class="cat-card-count">${list.length} escenas</span>
              </div>
              <h2 style="margin-top: 14px">${esc(cat.name)}</h2>
              <p>${esc(cat.hubDesc)}</p>
            </div>
            <div class="cat-preview-chips">${chips}${more}</div>
            <div class="cat-card-foot">
              <span>${esc(cat.cta)}</span>
              <span class="cat-arrow">→</span>
            </div>
          </a>
        `;
      })
      .join("");

    content.innerHTML = `<section class="hub-grid" aria-label="Colecciones de escenas">${cardsHtml}</section>`;
  }

  function renderCategory(cat) {
    const header = document.getElementById("pageHeader");
    const content = document.getElementById("pageContent");
    if (!header || !content) return;

    const list = scenes.filter((s) => s.category === cat.id);
    header.innerHTML = `
      <div class="brand-mark">
        <span class="cat-hero-icon" aria-hidden="true">${cat.icon}</span>
      </div>
      <br />
      <span class="eyebrow">${esc(cat.eyebrow)}</span>
      <h1>${esc(cat.title)}</h1>
      <p class="subtitle">${esc(cat.subtitle)}</p>
      <div class="hero-stats" aria-label="Resumen de sección">
        <span class="stat-pill"><strong>${list.length}</strong> escenas en esta sección</span>
        <span class="stat-sep" aria-hidden="true"></span>
        <span class="stat-pill">Paridad <strong>Python ↔ Web</strong></span>
        <span class="stat-sep" aria-hidden="true"></span>
        <span class="stat-pill">Exporta en <strong>HTML · PNG · GIF · Video</strong></span>
      </div>
    `;

    const cardsHtml = list
      .map((scene, idx) => {
        const badges = (scene.badges || [])
          .map((b) => `<span class="badge badge-${b.kind || "canvas"}">${esc(b.text)}</span>`)
          .join("");
        return `
          <a class="card" href="${scene.href}" data-scene="${esc(scene.href)}" style="--card-accent: ${scene.accent}; animation-delay: ${Math.min(idx * 45, 360)}ms">
            <div>
              <div class="card-top">
                <span class="card-icon">${scene.icon}</span>
                <div class="badges">${badges}</div>
              </div>
              <h2>${esc(scene.title)}</h2>
              <p>${esc(scene.description)}</p>
            </div>
            <div class="card-footer">
              <span>${esc(scene.controls)}</span>
              <span class="open-hint">Abrir →</span>
            </div>
          </a>
        `;
      })
      .join("");

    content.innerHTML = `<section class="grid" id="gallery" aria-label="${esc(cat.name)}">${cardsHtml}</section>`;
  }

  function attachSpotlight() {
    document.querySelectorAll(".card, .cat-card").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const rect = el.getBoundingClientRect();
        el.style.setProperty("--mx", `${e.clientX - rect.left}px`);
        el.style.setProperty("--my", `${e.clientY - rect.top}px`);
      });
    });
  }

  // Persistencia de scroll por página
  const SCROLL_KEY = `love_scroll_${pageMode}`;
  if ("scrollRestoration" in history) {
    history.scrollRestoration = "manual";
  }
  function saveScroll() {
    try {
      sessionStorage.setItem(SCROLL_KEY, String(window.scrollY || 0));
    } catch {
      // ignore
    }
  }
  function restoreScroll() {
    try {
      const y = parseFloat(sessionStorage.getItem(SCROLL_KEY) || "0");
      if (y > 0) requestAnimationFrame(() => window.scrollTo(0, y));
    } catch {
      // ignore
    }
  }

  // Fondo ambiental animado acorde a cada categoría (soporta cambio en vivo en modo offline)
  function startAmbient() {
    const canvas = document.getElementById("ambientCanvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let w = 0;
    let h = 0;
    let dpr = 1;

    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = window.innerWidth;
      h = window.innerHeight;
      canvas.width = Math.max(2, Math.floor(w * dpr));
      canvas.height = Math.max(2, Math.floor(h * dpr));
    }
    window.addEventListener("resize", resize);
    resize();

    const asciiChars = ["✦", "·", "*", "~", "♥", "°", "+"];
    const parts = Array.from({ length: 72 }, (_, i) => ({
      x: Math.random() * (w || 1280),
      y: Math.random() * (h || 800),
      r: 1.2 + Math.random() * 3.4,
      vx: (Math.random() - 0.5) * 18,
      vy: 10 + Math.random() * 16,
      phase: Math.random() * Math.PI * 2,
      spin: (Math.random() - 0.5) * 1.4,
      angle: Math.random() * Math.PI * 2,
      alpha: 0.22 + Math.random() * 0.45,
      ch: asciiChars[i % asciiChars.length],
      tone: i % 3,
    }));

    function drawHeart(x, y, s, a) {
      ctx.save();
      ctx.translate(x, y);
      ctx.scale(s, s);
      ctx.beginPath();
      ctx.moveTo(0, 0.35);
      ctx.bezierCurveTo(-1, -0.35, -1.1, -1.2, 0, -0.55);
      ctx.bezierCurveTo(1.1, -1.2, 1, -0.35, 0, 0.35);
      ctx.fillStyle = a;
      ctx.fill();
      ctx.restore();
    }

    let last = performance.now();
    function tick(now) {
      if (document.hidden) {
        last = now;
        requestAnimationFrame(tick);
        return;
      }
      const dt = Math.min(0.05, Math.max(0.001, (now - last) / 1000));
      last = now;
      const t = now * 0.001;
      const mode = activeAmbientMode;
      const activeCount = mode === "cosmos" ? parts.length : 46;
      const dirY = mode === "botanica" ? 1 : -1;

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      for (let i = 0; i < activeCount; i++) {
        const p = parts[i];
        p.x += (p.vx + Math.sin(t * 0.9 + p.phase) * 10) * dt;
        p.y += p.vy * dirY * dt;
        p.angle += p.spin * dt;

        if (p.y < -24) { p.y = h + 20; p.x = Math.random() * w; }
        if (p.y > h + 24) { p.y = -20; p.x = Math.random() * w; }
        if (p.x < -24) p.x = w + 20;
        if (p.x > w + 24) p.x = -20;

        const tw = 0.55 + 0.45 * Math.sin(t * 2.1 + p.phase);
        const a = p.alpha * tw;

        if (mode === "botanica") {
          ctx.save();
          ctx.translate(p.x, p.y);
          ctx.rotate(p.angle);
          if (p.tone === 0) {
            ctx.fillStyle = `rgba(255, 168, 214, ${(a * 0.85).toFixed(3)})`;
            ctx.beginPath();
            ctx.ellipse(0, 0, p.r * 2.0, p.r * 0.95, 0, 0, Math.PI * 2);
            ctx.fill();
          } else {
            ctx.fillStyle = p.tone === 1
              ? `rgba(110, 231, 183, ${(a * 0.72).toFixed(3)})`
              : `rgba(254, 240, 138, ${(a * 0.65).toFixed(3)})`;
            ctx.beginPath();
            ctx.arc(0, 0, p.r * 0.85, 0, Math.PI * 2);
            ctx.fill();
          }
          ctx.restore();
        } else if (mode === "corazones") {
          if (p.tone === 0) {
            drawHeart(p.x, p.y, p.r * 1.9, `rgba(251, 113, 133, ${(a * 0.65).toFixed(3)})`);
          } else {
            ctx.fillStyle = p.tone === 1
              ? `rgba(255, 209, 102, ${(a * 0.75).toFixed(3)})`
              : `rgba(255, 228, 236, ${(a * 0.65).toFixed(3)})`;
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.r * 0.8, 0, Math.PI * 2);
            ctx.fill();
          }
        } else if (mode === "cosmos") {
          const col = p.tone === 0
            ? `rgba(192, 132, 252, ${(a * 0.9).toFixed(3)})`
            : p.tone === 1
              ? `rgba(56, 189, 248, ${(a * 0.85).toFixed(3)})`
              : `rgba(248, 250, 252, ${(a * 0.88).toFixed(3)})`;
          ctx.fillStyle = col;
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r * 0.62, 0, Math.PI * 2);
          ctx.fill();
        } else if (mode === "ascii") {
          ctx.font = `${Math.round(10 + p.r * 2.2)}px ui-monospace, SFMono-Regular, Menlo, monospace`;
          ctx.fillStyle = p.tone === 0
            ? `rgba(251, 146, 60, ${(a * 0.75).toFixed(3)})`
            : `rgba(253, 224, 71, ${(a * 0.62).toFixed(3)})`;
          ctx.fillText(p.ch, p.x, p.y);
        } else {
          // Hub principal
          if (p.tone === 0) {
            drawHeart(p.x, p.y, p.r * 1.5, `rgba(244, 114, 182, ${(a * 0.55).toFixed(3)})`);
          } else {
            ctx.fillStyle = p.tone === 1
              ? `rgba(192, 132, 252, ${(a * 0.65).toFixed(3)})`
              : `rgba(255, 226, 239, ${(a * 0.65).toFixed(3)})`;
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.r * 0.8, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  function renderCurrentPage(scrollToTop = false) {
    currentCat = categories.find((c) => c.id === pageMode) || null;
    activeAmbientMode = currentCat ? currentCat.ambientMode : "hub";
    if (document.body) document.body.dataset.page = pageMode;
    applyThemeVars(currentCat ? currentCat.theme : HUB_DEFAULT_THEME);
    renderTopNav();
    if (currentCat) {
      renderCategory(currentCat);
      document.title = `Love — ${currentCat.name}`;
    } else {
      renderHub();
      document.title = "Love — Galería de Escenas Generativas";
    }
    attachSpotlight();
    if (scrollToTop) window.scrollTo(0, 0);
  }

  window.LoveGallery = {
    getPage: () => pageMode,
    setPage(nextMode, scrollToTop = true) {
      const target = categories.some((c) => c.id === nextMode) ? nextMode : "hub";
      pageMode = target;
      renderCurrentPage(scrollToTop);
    },
  };

  renderCurrentPage(false);
  startAmbient();
  restoreScroll();
  window.addEventListener("scroll", saveScroll, { passive: true });
  window.addEventListener("pagehide", saveScroll);
})();
