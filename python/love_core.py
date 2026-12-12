"""Love Core — Utilidades compartidas para todas las escenas Python de Love.

Centraliza funciones repetidas en `python/*.py` para evitar duplicación:
- Easing y matemática paramétrica (`clamp`, `lerp`, `ease_out_cubic`,
  `ease_in_out_cubic`, `ease_out_back`, `smoothstep`, `parametric_heart_xy`,
  `point_in_polygon`).
- Importación segura de OpenCV junto a PyQt6 (`import_cv2_safe`).
- Arranque estándar de ventanas PyQt6 con soporte `LOVE_SNAPSHOT`
  (`run_scene_app`, `center_window`).
"""

from __future__ import annotations

import math
import os
import sys
from typing import Any, Callable, Sequence

# ---------------------------------------------------------------------------
# Matemática y funciones de easing
# ---------------------------------------------------------------------------


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    u = clamp(t)
    return 1.0 - (1.0 - u) ** 3


def ease_in_out_cubic(t: float) -> float:
    u = clamp(t)
    return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    u = clamp(t)
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((u - 1.0) ** 3) + overshoot * ((u - 1.0) ** 2)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 0.0
    u = clamp((x - edge0) / (edge1 - edge0))
    return u * u * (3.0 - 2.0 * u)


def parametric_heart_xy(t: float) -> tuple[float, float]:
    """Curva paramétrica clásica del corazón en coordenadas normalizadas."""
    s = math.sin(t)
    x = 16.0 * (s ** 3)
    y = 13.0 * math.cos(t) - 5.0 * math.cos(2.0 * t) - 2.0 * math.cos(3.0 * t) - math.cos(4.0 * t)
    return x, y


def point_in_polygon(px: float, py: float, poly: Sequence[tuple[float, float]]) -> bool:
    """Test ray-casting 2D para verificar si (px, py) cae dentro de un polígono."""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > py) != (yj > py) and px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


# ---------------------------------------------------------------------------
# Seguridad OpenCV + PyQt6
# ---------------------------------------------------------------------------


def import_cv2_safe() -> Any:
    """Importa `cv2` preservando `QT_QPA_PLATFORM_PLUGIN_PATH` para no romper PyQt6."""
    orig = os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH")
    import cv2  # type: ignore[import-not-found]

    if orig is None:
        os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)
    else:
        os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = orig
    return cv2


# ---------------------------------------------------------------------------
# Helpers de ejecución PyQt6 + LOVE_SNAPSHOT
# ---------------------------------------------------------------------------


def center_window(widget: Any, width: int, height: int, *, max_h: int = 780, ratio: float = 0.82) -> None:
    """Ajusta el tamaño respetando el aspecto `width:height` y centra en pantalla."""
    from PyQt6.QtWidgets import QApplication

    screen = QApplication.primaryScreen()
    aspect = width / max(1, height)
    if screen is not None:
        avail = screen.availableGeometry()
        target_h = min(max_h, int(avail.height() * ratio))
        target_w = int(round(target_h * aspect))
        widget.resize(target_w, target_h)
        widget.move(
            avail.x() + (avail.width() - target_w) // 2,
            avail.y() + (avail.height() - target_h) // 2,
        )
    else:
        widget.resize(width, height)


def run_scene_app(
    widget_factory: Callable[[], Any],
    *,
    snapshot_size: tuple[int, int] = (960, 640),
) -> None:
    """Lanza un widget PyQt6 o exporta una captura determinista vía `LOVE_SNAPSHOT=<t>:<out.png>`."""
    from pathlib import Path

    from PyQt6.QtGui import QIcon, QImage, QPainter
    from PyQt6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    root_dir = Path(__file__).resolve().parent.parent
    for icon_name in ("favicon.svg", "favicon.ico", "apple-touch-icon.png"):
        icon_path = root_dir / icon_name
        if icon_path.is_file():
            app.setWindowIcon(QIcon(str(icon_path)))
            break
    w = widget_factory()
    snap = os.environ.get("LOVE_SNAPSHOT", "").strip()
    if snap and ":" in snap:
        t_s, out = snap.split(":", 1)
        sw, sh = snapshot_size
        t_val = float(t_s)
        if hasattr(w, "render_frame"):
            frame = w.render_frame(sw, sh, t_val)
            frame.save(out.strip())
        else:
            img = QImage(sw, sh, QImage.Format.Format_ARGB32_Premultiplied)
            p = QPainter(img)
            w.render_to_painter(p, sw, sh, t_val)
            p.end()
            img.save(out.strip())
        return

    w.show()
    sys.exit(app.exec())
