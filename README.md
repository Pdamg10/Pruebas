# Love — Galería de Escenas Generativas & Arte Visual

Colección unificada de animaciones procedurales, arte ASCII luminoso, partículas 3D y tarjetas interactivas en **Python** (`PyQt6` / `NumPy` / `Pillow` / `OpenCV` / `Matplotlib`), **Web standalone** (`HTML5 Canvas`) y **React + Vite** (`apps/cyber-page`).

---

## Vista rápida de la galería web

Abre `index.html` desde un servidor local (o activa **GitHub Pages** desde la rama `main`, carpeta `/`) para navegar las **19 escenas interactivas** sin pasos de compilación:

```bash
python3 -m http.server 8000
# Abrir http://localhost:8000/
```

---

## Catálogo de escenas

| Escena | Web (`web/`) | Escritorio (`python/`) | Controles principales |
| --- | --- | --- | --- |
| **Corazón de Estrellas — Constelación** | `web/heart_star.html` | `python/heart_star.py` | Constelación 6×7 de 14/28 estrellas con 6 paletas cósmicas, fugaces y bloom · `Editar` / `1-6` paletas · `Click` supernova · `C` líneas · `M` 14/28 ⭐ · `G` glow · `R` repetir |
| **Espiral de Flor — Geometría Luminosa** | `web/espiral_flor.html` | `python/espiral_flor.py` | Flor espiral de 180 trazos con 8 paletas y degradados editables · `Editar` / `1-8` paletas · `Click` chispas · `S` giro · `G` glow · `R` repetir |
| **Lirio de Araña — Higanbana 3D** | `web/lirio_arana.html` | `python/lirio_arana.py` | Ramo de 3 flores 3D en un solo tallo (12 pétalos-cinta + 10 estambres c/u) + bloom · `Arrastrar` 3D · `Editar` / `1-6` paletas · `N` 3/1 flores · `G` glow · `R` repetir |
| **Loto Procedural — 137.5°** | `web/loto.html` | `python/loto.py` | 34 pétalos 3D en ángulo áureo (`01 seed.place()` → `02 petals.open()` → `03 light.bloom()`) · `Arrastrar` 3D · `Editar` / `1-6` paletas · `W` wireframe · `H` HUD · `G` glow |
| **Neo Galaxia — Espiral Cósmica** | `web/neo_galaxia.html` | `python/neo_galaxia.py` | Galaxia espiral neón inclinada (4 brazos, núcleo dorado, polvo cósmico) · `Arrastrar` · `Click` supernova · `Editar` / `1-6` paletas · `B` brazos · `G` glow |
| **Bloom — Rosa 3D** | `web/rose_3d.html` | `python/rose_3d.py` | Arrastrar para rotar · `Espacio` pausa · `R` reiniciar · `G` glow · `--save rosa.mp4` |
| **Cyber Page** | `web/cyber_page.html` | `python/cyber_page.py` *(+ React/Vite en `apps/cyber-page/`)* | Matrix Rain + tarjeta editable · `1-6` temas · `C` alfabeto · `E` editar · `G` glow · `Espacio` pausa |
| **Sunflower — Bloom** | `web/sunflower.html` | `python/sunflower.py` + `python/bloom.py` | `Click` / `R` reiniciar · `Espacio` pausa · `Esc` salir |
| **Corazón de Mariposas** | `web/corazon_mariposas.html` | `python/corazon_mariposas.py` | `Click` destellos · `Z` / rueda zoom 2× · `G` glow · `R` repetir |
| **Love Heart (64 idiomas)** | `web/corazon.html` | `python/corazon.py` | `Click` chispas · `Espacio` pausa · `R` repetir |
| **Carta — Sobre a Rosa ASCII** | `web/carta.html` | `python/carta.py` | `Click` chispas ASCII · `Espacio` pausa · `R` repetir |
| **Golden Koi** | `web/peces_koi.html` | `python/peces_koi.py` | `Click` ondas y miguitas de luz · `G` glow · `R` reiniciar |
| **Gatito Navideño** | `web/gatito.html` | `python/gatito.py` | Mover mouse (ojos/cabeza) · `Click` corazones · `R` repetir |
| **Vela — Incendio ASCII** | `web/vela.html` | `python/vela.py` | Mover mouse (brisa) · `Click` brasas · `R` reiniciar |
| **Kokoro — Para ti** | `web/kokoro.html` | `python/kokoro.py` | Animación paramétrica continua (`Canvas 2D` / `Matplotlib`) |
| **Corazón 3D** | `web/corazon_3d.html` | `python/corazon_3d.py` | Corazón diamante 3D facetado + partículas · Arrastrar · `Espacio` pausa · `R` centrar |
| **Flor Animada** | `web/Flor.html` | `python/flor.py` | Crecimiento botánico paso a paso · `Click` polen · `Espacio` pausa · `R` plantar |
| **Burbujas de Amor — Pulsa para Ti** | `web/Para_Ti.html` | `python/para_ti.py` | Canvas 2D · Botón `PULSAR` + auto-cadencia · `Click` / `Enter` burbujas + explosión de corazones · Video/GIF/HTML · `Espacio` · `R` |
| **Cielo de Mensajes — Nubes & Corazones** | `web/aleatorio.html` | `python/aleatorio.py` | Canvas 2D · Nubes en paralaje, corazones flotantes y burbujas románticas · `Click` nueva burbuja · Video/GIF/HTML · `Espacio` · `R` |

---

## Estructura del proyecto

```text
Love/
├── index.html          # Galería web principal (19 escenas con filtros, cero dependencias)
├── love_offline.html   # Bundle portátil de un solo archivo con las 19 escenas 100% offline
├── python/             # 19 escenas de escritorio PyQt6 / OpenCV / Matplotlib + love_core.py + bloom.py
├── web/                # 19 escenas web + dashboard/exportador multi-formato en web/shared/
├── apps/
│   └── cyber-page/     # Código fuente React 19 + TypeScript + Vite 7 + Tailwind + Radix UI
├── scripts/aief.py     # Validador AIEF L3 nativo en Python (cero dependencias)
├── AGENTS.md           # Guía de ingeniería IA (AIEF L3)
├── context/            # Memoria viva del proyecto (perfil, dominio, arquitectura, lecciones)
└── workflow/           # Pipeline de fases (proposal → design → implement → review)
```

---

## Ejecución en escritorio (Python)

Requisitos principales en `.venv`: `PyQt6`, `numpy`, `Pillow`, `opencv-python` y `matplotlib`.

```bash
# Ejecutar cualquier escena interactiva
.venv/bin/python python/sunflower.py
.venv/bin/python python/rose_3d.py
.venv/bin/python python/corazon_mariposas.py
.venv/bin/python python/carta.py
.venv/bin/python python/kokoro.py

# Exportar Rosa 3D a video MP4 vertical sin abrir ventana
.venv/bin/python python/rose_3d.py --save rosa.mp4 --duration 12 --size 1080x1920 --headless

# Captura headless determinista de cualquier escena PyQt6
QT_QPA_PLATFORM=offscreen LOVE_SNAPSHOT=4.0:/tmp/carta.png .venv/bin/python python/carta.py
```

---

## Mini-app React/Vite (`apps/cyber-page`)

La versión compilada sin dependencias abre directo desde `web/cyber_page.html`. Para desarrollar sobre el código fuente React + Tailwind:

```bash
cd apps/cyber-page
npm install
npm run dev
```

---

## Validación y calidad (AIEF L3)

```bash
# Verificar sintaxis de todos los scripts Python
.venv/bin/python -m py_compile python/*.py scripts/*.py

# Salud y referencias de la memoria del proyecto
.venv/bin/python scripts/aief.py doctor
.venv/bin/python scripts/aief.py validate refs
```
