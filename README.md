# Love — Galería de Escenas Generativas & Arte Visual

Colección unificada de animaciones procedurales, arte ASCII luminoso, partículas 3D y tarjetas interactivas en **Python** (`PyQt6` / `NumPy` / `Pillow` / `OpenCV` / `Matplotlib`), **Web standalone** (`HTML5 Canvas`) y **React + Vite** (`apps/cyber-page`).

---

## Vista rápida de la galería web

Abre `index.html` desde un servidor local (o activa **GitHub Pages** desde la rama `main`, carpeta `/`) para navegar las **15 escenas interactivas** sin pasos de compilación:

```bash
python3 -m http.server 8000
# Abrir http://localhost:8000/
```

---

## Catálogo de escenas

| Escena | Web (`web/`) | Escritorio (`python/`) | Controles principales |
| --- | --- | --- | --- |
| **Lirio de Araña — Higanbana** | `web/lirio_arana.html` | — | Florecimiento desde tallo + bloom + partículas · `Editar` color de pétalos · `Click` luces · `G` glow · `R` repetir |
| **Bloom — Rosa 3D** | `web/rose_3d.html` | `python/rose_3d.py` | Arrastrar para rotar · `Espacio` pausa · `R` reiniciar · `G` glow · `--save rosa.mp4` |
| **Cyber Page** | `web/cyber_page.html` | *(React/Vite en `apps/cyber-page/`)* | Panel `Cyber Rain` · Editar carta · `Enviar` copia URL `?data=...` |
| **Sunflower — Bloom** | `web/sunflower.html` | `python/sunflower.py` + `python/bloom.py` | `Click` / `R` reiniciar · `Espacio` pausa · `Esc` salir |
| **Corazón de Mariposas** | `web/corazon_mariposas.html` | `python/corazon_mariposas.py` | `Click` destellos · `Z` / rueda zoom 2× · `G` glow · `R` repetir |
| **Love Heart (64 idiomas)** | `web/corazon.html` | `python/corazon.py` | `Click` chispas · `Espacio` pausa · `R` repetir |
| **Carta — Sobre a Rosa ASCII** | `web/carta.html` | `python/carta.py` | `Click` chispas ASCII · `Espacio` pausa · `R` repetir |
| **Golden Koi** | `web/peces_koi.html` | `python/peces_koi.py` | `Click` ondas y miguitas de luz · `G` glow · `R` reiniciar |
| **Gatito Navideño** | `web/gatito.html` | `python/gatito.py` | Mover mouse (ojos/cabeza) · `Click` corazones · `R` repetir |
| **Vela — Incendio ASCII** | `web/vela.html` | `python/vela.py` | Mover mouse (brisa) · `Click` brasas · `R` reiniciar |
| **Kokoro — Para ti** | `web/kokoro.html` | `python/kokoro.py` | Animación paramétrica continua (`Canvas 2D` / `Matplotlib`) |
| **Corazón 3D** | `web/corazon_3d.html` | — | Corazón diamante 3D facetado + partículas · Arrastrar · `Espacio` pausa · `R` centrar |
| **Flor Animada** | `web/Flor.html` | — | Crecimiento botánico paso a paso · `Click` polen · `Espacio` pausa · `R` plantar |
| **Para Ti** | `web/Para_Ti.html` | — | Escena romántica interactiva |
| **Animación de Amor** | `web/aleatorio.html` | — | Composición generativa aleatoria |

---

## Estructura del proyecto

```text
Love/
├── index.html          # Galería web principal (15 escenas con filtros, cero dependencias)
├── love_offline.html   # Bundle portátil de un solo archivo con las 15 escenas 100% offline
├── python/             # Escenas de escritorio PyQt6 / OpenCV / Matplotlib + love_core.py + bloom.py
├── web/                # 15 escenas web + dashboard/exportador multi-formato en web/shared/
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
