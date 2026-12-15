/* Love — Catálogo Central de Categorías y Escenas (Fuente Única de Verdad) */
(function (global) {
  "use strict";

  const LOVE_CATEGORIES = [
    {
      id: "botanica",
      page: "botanica.html",
      icon: "🌸",
      name: "Jardín Botánico & Flores",
      shortName: "Botánica",
      eyebrow: "Colección Botánica · 3D & Filotaxis",
      title: "Jardín Botánico & Flores Luminosas",
      subtitle:
        "Flores paramétricas en 3D, árboles fractales de cerezo, lirios wireframe y geometría áurea (137.5°) con pétalos, polen y bloom óptico.",
      hubDesc:
        "Todas las flores y árboles generativos reunidos en un solo jardín nocturno: lirios 3D, sakura fractal, loto áureo, rosa paramétrica y girasol.",
      cta: "Entrar al Jardín",
      accent: "#f472b6",
      accentAlt: "#34d399",
      ambientMode: "botanica",
      theme: {
        "--bg": "#040d0a",
        "--surface": "rgba(10, 24, 19, 0.76)",
        "--surface-hover": "rgba(18, 40, 32, 0.90)",
        "--border": "rgba(167, 243, 208, 0.16)",
        "--border-hover": "rgba(244, 114, 182, 0.58)",
        "--text": "#f4fdf9",
        "--muted": "#b4d6c8",
        "--accent": "#f472b6",
        "--accent-bright": "#ff9ed2",
        "--accent-2": "#34d399",
        "--glow-1": "rgba(52, 211, 153, 0.22)",
        "--glow-2": "rgba(244, 114, 182, 0.22)",
        "--glow-3": "rgba(16, 185, 129, 0.28)",
        "--glow-4": "rgba(190, 24, 93, 0.22)",
        "--title-from": "#ffffff",
        "--title-mid": "#d1fae5",
        "--title-to": "#f472b6",
      },
    },
    {
      id: "corazones",
      page: "corazones.html",
      icon: "❤️",
      name: "Corazones & Mensajes",
      shortName: "Corazones",
      eyebrow: "Colección Romántica · Estrellas & Dedicatorias",
      title: "Corazones, Constelaciones & Mensajes",
      subtitle:
        "Corazones paramétricos en 64 idiomas, mariposas Morpho, diamante 3D facetado, constelaciones estelares y burbujas románticas interactivas.",
      hubDesc:
        "Constelaciones estelares, mariposas azules, diamante 3D, corazones en 64 idiomas y lluvias de mensajes listos para regalar en GIF o video.",
      cta: "Explorar Corazones",
      accent: "#fb7185",
      accentAlt: "#ffd166",
      ambientMode: "corazones",
      theme: {
        "--bg": "#120308",
        "--surface": "rgba(28, 7, 15, 0.76)",
        "--surface-hover": "rgba(46, 12, 25, 0.90)",
        "--border": "rgba(255, 200, 218, 0.16)",
        "--border-hover": "rgba(251, 113, 133, 0.62)",
        "--text": "#fff5f8",
        "--muted": "#dfb8c6",
        "--accent": "#fb7185",
        "--accent-bright": "#fda4af",
        "--accent-2": "#ffd166",
        "--glow-1": "rgba(244, 63, 94, 0.28)",
        "--glow-2": "rgba(251, 191, 36, 0.16)",
        "--glow-3": "rgba(159, 18, 57, 0.40)",
        "--glow-4": "rgba(192, 38, 211, 0.20)",
        "--title-from": "#ffffff",
        "--title-mid": "#ffe4ec",
        "--title-to": "#fb7185",
      },
    },
    {
      id: "cosmos",
      page: "cosmos.html",
      icon: "🌌",
      name: "Cosmos & Código",
      shortName: "Cosmos & Código",
      eyebrow: "Colección Espacial & Digital · Neón & Poesía en Código",
      title: "Cosmos, Galaxias & Poesía en Código",
      subtitle:
        "Galaxias espirales neón (3D y cenital), lluvia digital estilo Matrix con dedicatoria editable y poemas cinemáticos en Python día/noche.",
      hubDesc:
        "Espacio profundo y estética dev: Neo Galaxia en doble modo, Cyber Page estilo Matrix y poemas animados en código con cámara macro.",
      cta: "Entrar al Cosmos",
      accent: "#a855f7",
      accentAlt: "#38bdf8",
      ambientMode: "cosmos",
      theme: {
        "--bg": "#030411",
        "--surface": "rgba(11, 11, 32, 0.78)",
        "--surface-hover": "rgba(22, 18, 54, 0.92)",
        "--border": "rgba(192, 132, 252, 0.18)",
        "--border-hover": "rgba(56, 189, 248, 0.62)",
        "--text": "#f5f3ff",
        "--muted": "#c0bce0",
        "--accent": "#a855f7",
        "--accent-bright": "#d8b4fe",
        "--accent-2": "#38bdf8",
        "--glow-1": "rgba(168, 85, 247, 0.28)",
        "--glow-2": "rgba(56, 189, 248, 0.22)",
        "--glow-3": "rgba(79, 70, 229, 0.34)",
        "--glow-4": "rgba(236, 72, 153, 0.20)",
        "--title-from": "#ffffff",
        "--title-mid": "#e0e7ff",
        "--title-to": "#38bdf8",
      },
    },
    {
      id: "ascii",
      page: "ascii.html",
      icon: "🕯️",
      name: "Escenas ASCII",
      shortName: "ASCII",
      eyebrow: "Colección Arte ASCII · Relatos & Texturas Luminosas",
      title: "Escenas ASCII & Relatos Animados",
      subtitle:
        "Arte tipográfico animado a 60 FPS: sobres que florecen en rosas, peces Koi Yin-Yang, gatito navideño interactivo y fuego turbulento ASCII.",
      hubDesc:
        "Relatos hechos de caracteres luminosos: carta a rosa, estanque de peces Koi dorados, gatito navideño bajo la nieve y vela incendiaria.",
      cta: "Explorar ASCII",
      accent: "#fb923c",
      accentAlt: "#fbbf24",
      ambientMode: "ascii",
      theme: {
        "--bg": "#0d0704",
        "--surface": "rgba(26, 15, 9, 0.78)",
        "--surface-hover": "rgba(44, 24, 13, 0.92)",
        "--border": "rgba(253, 186, 116, 0.18)",
        "--border-hover": "rgba(251, 146, 60, 0.64)",
        "--text": "#fff7ed",
        "--muted": "#dbc2ad",
        "--accent": "#fb923c",
        "--accent-bright": "#fdba74",
        "--accent-2": "#fbbf24",
        "--glow-1": "rgba(251, 146, 60, 0.26)",
        "--glow-2": "rgba(245, 158, 11, 0.20)",
        "--glow-3": "rgba(180, 83, 9, 0.34)",
        "--glow-4": "rgba(244, 114, 182, 0.16)",
        "--title-from": "#ffffff",
        "--title-mid": "#ffedd5",
        "--title-to": "#fb923c",
      },
    },
  ];

  const LOVE_SCENES = [
    // ── BOTÁNICA (8) ──────────────────────────────────────────────────────────
    {
      id: "lilium_orientalis",
      category: "botanica",
      href: "web/lilium_orientalis.html",
      icon: "🪻",
      accent: "#c084fc",
      badges: [
        { text: "Nuevo", kind: "new" },
        { text: "Editable", kind: "three" },
        { text: "Wireframe → 3D", kind: "canvas" },
      ],
      title: "Lilium Orientalis & Stargazer 3D",
      description:
        "Ramo botánico de 3 lirios + capullo que nace en malla wireframe neón y se rellena radialmente con pétalos luminosos, pecas y estambres. Incluye paletas Amatista y Stargazer Rosa/Verde.",
      controls: "Arrastrar 3D · Editar · 1-6 · W · G",
    },
    {
      id: "sakura_3d",
      category: "botanica",
      href: "web/sakura_3d.html",
      icon: "🌸",
      accent: "#ff7eb6",
      badges: [
        { text: "Nuevo", kind: "new" },
        { text: "Editable", kind: "three" },
        { text: "Fractal 3D", kind: "canvas" },
      ],
      title: "Code Sakura — Árbol de Cerezo 3D",
      description:
        "Árbol sakura procedural en 4 fases coreografiadas: esqueleto fractal neón esmeralda, corteza y rocas, copa densa de flores rosadas y lluvia continua de pétalos.",
      controls: "Arrastrar 3D · Fases 1-4 · Editar · R",
    },
    {
      id: "lirio_arana",
      category: "botanica",
      href: "web/lirio_arana.html",
      icon: "🌺",
      accent: "#ff2a55",
      badges: [
        { text: "Editable", kind: "three" },
        { text: "3D Bloom", kind: "canvas" },
      ],
      title: "Lirio de Araña — Higanbana 3D",
      description:
        "Ramo de 3 lirios 3D naciendo de un solo tallo con 12 pétalos-cinta rizados y 10 estambres dorados por flor, luna nocturna, bloom óptico y editor completo.",
      controls: "Arrastrar 3D · Editar color · R · G",
    },
    {
      id: "loto",
      category: "botanica",
      href: "web/loto.html",
      icon: "🪷",
      accent: "#ff6ea8",
      badges: [
        { text: "Editable", kind: "three" },
        { text: "3D 137.5°", kind: "canvas" },
      ],
      title: "Loto Procedural — Ángulo Áureo",
      description:
        "Flor de loto 3D de 34 pétalos girados 137.5° en 3 fases: semillas, apertura con malla wireframe y floración luminosa sobre anillos orbitales cian.",
      controls: "Arrastrar 3D · Editar · W · H · G",
    },
    {
      id: "rose_3d",
      category: "botanica",
      href: "web/rose_3d.html",
      icon: "🌹",
      accent: "#fb7185",
      badges: [
        { text: "Color Editable", kind: "three" },
        { text: "3D Z-Buffer", kind: "canvas" },
      ],
      title: "Bloom — Rosa 3D",
      description:
        "Rosa paramétrica de Paul Nylander en 3D con 5 tonos editables (Roja, Rosa, Zafiro, Amatista, Oro), tallo, hojas con nervadura y hélice luminosa.",
      controls: "Menú ✦ · Arrastrar · R · G",
    },
    {
      id: "sunflower",
      category: "botanica",
      href: "web/sunflower.html",
      icon: "🌻",
      accent: "#fbbf24",
      badges: [{ text: "Canvas 2D", kind: "canvas" }],
      title: "Sunflower — Bloom",
      description:
        "Girasol botánico con filotaxis en ángulo áureo (137.5°), 34 pétalos, 1,400 semillas y bloom óptico.",
      controls: "Click / R · Espacio",
    },
    {
      id: "espiral_flor",
      category: "botanica",
      href: "web/espiral_flor.html",
      icon: "🌀",
      accent: "#c084fc",
      badges: [
        { text: "Editable", kind: "three" },
        { text: "Bloom & Partículas", kind: "canvas" },
      ],
      title: "Espiral de Flor — Geometría Luminosa",
      description:
        "Flor espiral de 180 trazos con 8 paletas (Arcoíris, Rubí Rojo, Zafiro Azul, Rosa Sakura, Amatista Morado y más), degradados editables y bloom neón.",
      controls: "Editar paleta · Click chispas · 1-8 · G",
    },
    {
      id: "flor",
      category: "botanica",
      href: "web/Flor.html",
      icon: "🌷",
      accent: "#e879f9",
      badges: [{ text: "Canvas 2D", kind: "canvas" }],
      title: "Flor Animada — Crecimiento Botánico",
      description:
        "Flor creciendo paso a paso desde la semilla: tallo curvo, hojas con nervadura, pétalos en capas, polen y mariposas.",
      controls: "Click polen · R · Espacio",
    },

    // ── CORAZONES (7) ─────────────────────────────────────────────────────────
    {
      id: "heart_star",
      category: "corazones",
      href: "web/heart_star.html",
      icon: "⭐",
      accent: "#ffd166",
      badges: [
        { text: "Editable", kind: "three" },
        { text: "Constelación", kind: "canvas" },
      ],
      title: "Corazón de Estrellas — Constelación",
      description:
        "Corazón celestial basado en la matriz clásica 6×7 de estrellas con 6 paletas cósmicas, filamentos luminosos, modo 14/28 estrellas, fugaces y bloom óptico.",
      controls: "Editar · Click supernova · 1-6 · C · G",
    },
    {
      id: "corazon_mariposas",
      category: "corazones",
      href: "web/corazon_mariposas.html",
      icon: "🦋",
      accent: "#38bdf8",
      badges: [{ text: "Canvas 2D", kind: "canvas" }],
      title: "Corazón de Mariposas",
      description:
        "Mariposas Morpho azules volando desde los 4 bordes para formar un corazón luminoso con destellos plateados.",
      controls: "Click · Z zoom · G glow",
    },
    {
      id: "corazon",
      category: "corazones",
      href: "web/corazon.html",
      icon: "❤️",
      accent: "#f43f5e",
      badges: [{ text: "Canvas 2D", kind: "canvas" }],
      title: "Love Heart — 64 Idiomas",
      description:
        'Corazón paramétrico empaquetado sin colisiones con "Te amo" en 64 idiomas y balanceo anti-repetición.',
      controls: "Click chispas · R · Espacio",
    },
    {
      id: "corazon_3d",
      category: "corazones",
      href: "web/corazon_3d.html",
      icon: "💎",
      accent: "#22d3ee",
      badges: [
        { text: "Semi-Editable", kind: "three" },
        { text: "3D Canvas", kind: "canvas" },
      ],
      title: "Corazón 3D — Diamante & Partículas",
      description:
        "Corazón diamante 3D facetado con texto superior y 5 colores de joya editables, partículas luminosas y corazoncitos flotantes.",
      controls: "Menú ✦ · Arrastrar · R",
    },
    {
      id: "kokoro",
      category: "corazones",
      href: "web/kokoro.html",
      icon: "💗",
      accent: "#ec4899",
      badges: [
        { text: "Semi-Editable", kind: "three" },
        { text: "Canvas 2D", kind: "canvas" },
      ],
      title: "Corazón — Para ti",
      description:
        'Corazón paramétrico de 45 nodos pulsantes con frase y 5 colores neón editables distribuidos por longitud de arco.',
      controls: "Menú ✦ · Click chispas · R",
    },
    {
      id: "para_ti",
      category: "corazones",
      href: "web/Para_Ti.html",
      icon: "🎀",
      accent: "#fb7185",
      badges: [
        { text: "Frases Editables", kind: "three" },
        { text: "Canvas 2D", kind: "canvas" },
      ],
      title: "Burbujas de Amor — Pulsa para Ti",
      description:
        'Botón central "PULSAR" con explosiones de corazones y 34 mensajes románticos personalizables en burbujas animadas.',
      controls: "Menú ✦ · Click / Auto · GIF · Video",
    },
    {
      id: "aleatorio",
      category: "corazones",
      href: "web/aleatorio.html",
      icon: "☁️",
      accent: "#c084fc",
      badges: [
        { text: "Frases Editables", kind: "three" },
        { text: "Canvas 2D", kind: "canvas" },
      ],
      title: "Cielo de Mensajes — Nubes & Corazones",
      description:
        "Cielo pastel con nubes en paralaje, corazones elevándose y frases de amor personalizables en burbujas flotantes.",
      controls: "Menú ✦ · Click mensaje · GIF · Video",
    },

    // ── COSMOS & CÓDIGO (3) ───────────────────────────────────────────────────
    {
      id: "neo_galaxia",
      category: "cosmos",
      href: "web/neo_galaxia.html",
      icon: "🌌",
      accent: "#ff3cb4",
      badges: [
        { text: "2 Modos", kind: "new" },
        { text: "Editable", kind: "three" },
        { text: "Espiral Neón", kind: "canvas" },
      ],
      title: "Neo Galaxia — Espiral 3D & Cenital",
      description:
        "Doble modo cósmico: disco espiral 3D inclinado y nueva vista Neon Galaxy cenital con anillos orbitales, 4 brazos violeta-dorado y editor completo.",
      controls: "V cambiar modo · Arrastrar · Editar",
    },
    {
      id: "snowman_code",
      category: "cosmos",
      href: "web/snowman_code.html",
      icon: "❄️",
      accent: "#38bdf8",
      badges: [
        { text: "Nuevo", kind: "new" },
        { text: "Editable", kind: "three" },
        { text: "Code Cinema", kind: "canvas" },
      ],
      title: "snowman.py — Poema en Código Cinemático",
      description:
        "Editor con cámara macro siguiendo snowman.py sincronizado con el verso original de Sia — Snowman, transición día/noche nevando y editor para cambiar la letra o subir otra canción (15–30 s).",
      controls: "Sia - Snowman · Editar canción · M · T · R",
    },
    {
      id: "cyber_page",
      category: "cosmos",
      href: "web/cyber_page.html",
      icon: "⚡",
      accent: "#ff69b4",
      badges: [
        { text: "Estudio", kind: "three" },
        { text: "Matrix Rain", kind: "canvas" },
      ],
      title: "Cyber Page — Dedicatoria Editable",
      description:
        "Dedicatoria siempre visible sobre lluvia estilo Matrix personalizable, con estudio de 4 pestañas, temas, PNG HD y página aparte.",
      controls: "Editar · PNG HD · Página aparte",
    },

    // ── ASCII (4) ─────────────────────────────────────────────────────────────
    {
      id: "carta",
      category: "ascii",
      href: "web/carta.html",
      icon: "💌",
      accent: "#f472b6",
      badges: [{ text: "ASCII Canvas", kind: "canvas" }],
      title: "Carta — Sobre a Rosa ASCII",
      description:
        "Sobre ASCII con sello de corazón que se abre y florece en una rosa roja luminosa.",
      controls: "Click chispas · R · Espacio",
    },
    {
      id: "peces_koi",
      category: "ascii",
      href: "web/peces_koi.html",
      icon: "🐟",
      accent: "#f59e0b",
      badges: [{ text: "ASCII Canvas", kind: "canvas" }],
      title: "Golden Koi — The Endless Flow",
      description:
        "Peces Koi ASCII que crecen de bebés a adultos Yin-Yang con ondas y miguitas de luz interactivas.",
      controls: "Click ondas · G glow · R",
    },
    {
      id: "gatito",
      category: "ascii",
      href: "web/gatito.html",
      icon: "🐱",
      accent: "#a78bfa",
      badges: [{ text: "ASCII Canvas", kind: "canvas" }],
      title: "Gatito Navideño — ASCII Lights",
      description:
        "Escena ASCII nevada donde los ojos y la cabeza del gatito siguen suavemente el cursor.",
      controls: "Mouse · Click corazones · R",
    },
    {
      id: "vela",
      category: "ascii",
      href: "web/vela.html",
      icon: "🕯️",
      accent: "#fb923c",
      badges: [{ text: "ASCII Canvas", kind: "canvas" }],
      title: "Vela — Incendio ASCII",
      description:
        "Fósforo que enciende una vela temblorosa que cae y desata fuego turbulento sensible a la brisa del mouse.",
      controls: "Mouse brisa · Click brasas · R",
    },
  ];

  global.LOVE_CATEGORIES = LOVE_CATEGORIES;
  global.LOVE_SCENES = LOVE_SCENES;
})(window);
