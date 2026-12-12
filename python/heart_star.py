"""Corazón de Estrellas — Constelación Luminosa (PyQt6 60 FPS).

Paridad 1:1 con `web/heart_star.html`, inspirado en la matriz clásica de corazón
6×7 de `heartStar.py`:
  (row == 0 and col % 3 != 0) or (row == 1 and col % 3 == 0)
  or (row - col == 2) or (row + col == 8)

Características:
- 14 estrellas principales en la geometría exacta 6×7 ordenadas a lo largo del
  contorno del corazón (modo Clásico 6×7) o 28 estrellas con sub-estrellas
  intermedias (modo Galaxia Estelar, tecla `M`).
- Encendido progresivo estrella por estrella con destello de difracción de 4
  puntas, filamentos de constelación y pulso de latido suave.
- 6 paletas cósmicas (teclas `1-6`): Oro Estelar, Rubí Cósmico, Zafiro
  Celestial, Amatista Nebulosa, Aurora Esmeralda y Arcoíris Estelar.
- Estrellas de fondo, motas bokeh, estrellas fugaces y supernovas al hacer click.

Controles:
    1-6     -> cambiar paleta cósmica
    Click   -> estallido de estrellas y chispas
    Espacio -> pausar / reanudar
    R       -> repetir encendido
    G       -> activar / desactivar brillo
    C       -> activar / desactivar líneas de constelación
    M       -> alternar Clásico 6×7 (14 ⭐) / Estelar (28 ⭐)
    Esc     -> salir
"""

from __future__ import annotations

import colorsys
import math
import random
import time

from PyQt6.QtCore import QPointF, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

from love_core import clamp, ease_out_back, ease_out_cubic, lerp, run_scene_app, smoothstep

IGNITE_DURATION_SEC = 5.4

PRESETS: list[dict[str, object]] = [
    {
        "name": "Oro Estelar",
        "rainbow": False,
        "core": (255, 245, 200),
        "star": (255, 209, 102),
        "aura": (255, 145, 36),
        "line": (255, 214, 128),
        "bg": (16, 14, 42),
    },
    {
        "name": "Rubí Cósmico",
        "rainbow": False,
        "core": (255, 228, 238),
        "star": (255, 77, 125),
        "aura": (225, 29, 72),
        "line": (255, 145, 180),
        "bg": (38, 6, 22),
    },
    {
        "name": "Zafiro Celestial",
        "rainbow": False,
        "core": (224, 249, 255),
        "star": (56, 189, 248),
        "aura": (0, 212, 255),
        "line": (147, 229, 255),
        "bg": (5, 22, 48),
    },
    {
        "name": "Amatista Nebulosa",
        "rainbow": False,
        "core": (250, 232, 255),
        "star": (192, 132, 252),
        "aura": (244, 114, 182),
        "line": (226, 178, 255),
        "bg": (28, 8, 48),
    },
    {
        "name": "Aurora Esmeralda",
        "rainbow": False,
        "core": (219, 255, 244),
        "star": (16, 245, 168),
        "aura": (56, 232, 255),
        "line": (126, 252, 218),
        "bg": (5, 29, 26),
    },
    {
        "name": "Arcoíris Estelar",
        "rainbow": True,
        "core": (255, 255, 255),
        "star": (255, 214, 102),
        "aura": (192, 132, 252),
        "line": (224, 214, 255),
        "bg": (20, 9, 40),
    },
]

# Contorno ordenado (sentido horario desde la hendidura superior) de las 14 celdas
# exactas producidas por la fórmula 6×7 de heartStar.py:
#   (row == 0 and col % 3 != 0) or (row == 1 and col % 3 == 0)
#   or (row - col == 2) or (row + col == 8)
CLASSIC_HEART_CELLS: list[tuple[int, int]] = [
    (1, 3),  # hendidura superior central
    (0, 4),
    (0, 5),
    (1, 6),
    (2, 6),
    (3, 5),
    (4, 4),
    (5, 3),  # punta inferior
    (4, 2),
    (3, 1),
    (2, 0),
    (1, 0),
    (0, 1),
    (0, 2),
]


def _verify_classic_matrix() -> None:
    expected = {
        (row, col)
        for row in range(6)
        for col in range(7)
        if (row == 0 and col % 3 != 0)
        or (row == 1 and col % 3 == 0)
        or (row - col == 2)
        or (row + col == 8)
    }
    assert set(CLASSIC_HEART_CELLS) == expected


_verify_classic_matrix()


def _mix_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    u = clamp(t, 0.0, 1.0)
    return (
        int(round(a[0] + (b[0] - a[0]) * u)),
        int(round(a[1] + (b[1] - a[1]) * u)),
        int(round(a[2] + (b[2] - a[2]) * u)),
    )


def _build_star_nodes(dense: bool) -> list[dict[str, float]]:
    """Genera las posiciones normalizadas [-1..1] de los nodos estelares del corazón."""
    # Normalizamos (col in 0..6, row in 0..5) con proporción visual armónica
    base_pts: list[tuple[float, float]] = []
    for row, col in CLASSIC_HEART_CELLS:
        nx = (col - 3.0) / 3.0
        ny = (row - 2.35) / 2.65
        # Suave redondeo orgánico en las cúpulas para mantener fiel la matriz 6×7
        base_pts.append((nx, ny))

    nodes: list[dict[str, float]] = []
    n = len(base_pts)
    for idx, (x0, y0) in enumerate(base_pts):
        nodes.append({"x": x0, "y": y0, "primary": 1.0, "idx": float(len(nodes))})
        if dense:
            x1, y1 = base_pts[(idx + 1) % n]
            mx = (x0 + x1) * 0.5
            my = (y0 + y1) * 0.5
            nodes.append({"x": mx, "y": my, "primary": 0.0, "idx": float(len(nodes))})
    return nodes


def _star_polygon(cx: float, cy: float, outer_r: float, inner_r: float, rot: float = -math.pi * 0.5) -> QPolygonF:
    poly = QPolygonF()
    for i in range(10):
        ang = rot + i * (math.pi / 5.0)
        rad = outer_r if i % 2 == 0 else inner_r
        poly.append(QPointF(cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    return poly


def _node_rgb(preset: dict[str, object], frac: float, t_sec: float) -> tuple[int, int, int]:
    if preset["rainbow"]:
        r, g, b = colorsys.hsv_to_rgb((frac + t_sec * 0.04) % 1.0, 0.85, 1.0)
        return int(round(r * 255)), int(round(g * 255)), int(round(b * 255))
    star_c = preset["star"]
    aura_c = preset["aura"]
    assert isinstance(star_c, tuple) and isinstance(aura_c, tuple)
    wave = 0.5 + 0.5 * math.sin(frac * math.tau + t_sec * 0.9)
    return _mix_rgb(star_c, aura_c, wave * 0.35)


class HeartStarWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Corazón de Estrellas — Oro Estelar (Teclas 1-6: Paletas)")
        self.setStyleSheet("background-color: #070614;")
        self.resize(960, 960)

        self._preset_idx = 0
        self._dense = False
        self._nodes = _build_star_nodes(self._dense)
        self._elapsed = 0.0
        self._anim_time = 0.0
        self._paused = False
        self._glow = True
        self._show_lines = True
        self._last_tick = time.perf_counter()

        rng = random.Random(202604)
        self._bg_stars = [
            (
                rng.random(),
                rng.random(),
                0.7 + rng.random() * 1.6,
                rng.random() * math.tau,
                1.0 + rng.random() * 2.2,
                rng.random(),
            )
            for _ in range(170)
        ]
        self._motes = [
            (
                rng.random(),
                rng.random(),
                2.6 + rng.random() * 6.4,
                0.01 + rng.random() * 0.025,
                10.0 + rng.random() * 26.0,
                rng.random() * math.tau,
                rng.random(),
            )
            for _ in range(60)
        ]
        self._aura_dust = [
            (
                rng.randrange(len(CLASSIC_HEART_CELLS)),
                (rng.random() - 0.5) * 0.28,
                (rng.random() - 0.5) * 0.28,
                1.8 + rng.random() * 4.0,
                rng.random() * math.tau,
                0.6 + rng.random() * 1.6,
            )
            for _ in range(72)
        ]
        # Estrellas fugaces deterministas en el tiempo para que LOVE_SNAPSHOT también las muestre
        self._meteors = [
            (
                0.12 + rng.random() * 0.72,
                0.06 + rng.random() * 0.34,
                0.42 + rng.random() * 0.35,
                0.24 + rng.random() * 0.22,
                rng.random() * 9.0,
                5.5 + rng.random() * 5.0,
                0.75 + rng.random() * 0.45,
            )
            for _ in range(5)
        ]
        self._sparks: list[list[float]] = []

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, now - self._last_tick)
        self._last_tick = now
        if not self._paused:
            if self._elapsed < IGNITE_DURATION_SEC:
                self._elapsed = min(IGNITE_DURATION_SEC, self._elapsed + dt)
            self._anim_time += dt
            alive: list[list[float]] = []
            for sp in self._sparks:
                sp[4] += dt
                if sp[4] < sp[5]:
                    sp[0] += sp[2] * dt
                    sp[1] += sp[3] * dt
                    sp[2] *= 0.96
                    sp[3] = sp[3] * 0.96 - 8.0 * dt
                    alive.append(sp)
            self._sparks = alive
            self.update()

    def render_to_painter(self, p: QPainter, w: int, h: int, t_sec: float) -> None:
        self._paint_scene(p, w, h, min(t_sec, IGNITE_DURATION_SEC), t_sec)

    def _paint_scene(self, p: QPainter, w: int, h: int, t_ign: float, t_anim: float) -> None:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        preset = PRESETS[self._preset_idx]
        bg = preset["bg"]
        core_c = preset["core"]
        star_c = preset["star"]
        aura_c = preset["aura"]
        line_c = preset["line"]
        assert (
            isinstance(bg, tuple)
            and isinstance(core_c, tuple)
            and isinstance(star_c, tuple)
            and isinstance(aura_c, tuple)
            and isinstance(line_c, tuple)
        )

        cx, cy = w * 0.5, h * 0.5
        max_r = math.hypot(cx, cy) * 1.1
        min_dim = min(w, h)
        progress = clamp(t_ign / IGNITE_DURATION_SEC, 0.0, 1.0)

        # 1) Fondo nocturno radial profundo
        bg_grad = QRadialGradient(cx, cy * 0.96, max_r)
        bg_grad.setColorAt(0.0, QColor(bg[0], bg[1], bg[2]))
        bg_grad.setColorAt(0.55, QColor(int(bg[0] * 0.42), int(bg[1] * 0.42), int(bg[2] * 0.46)))
        bg_grad.setColorAt(1.0, QColor(int(bg[0] * 0.14), int(bg[1] * 0.14), int(bg[2] * 0.2)))
        p.fillRect(0, 0, w, h, bg_grad)

        # Latido suave (doble pulso sutil tras completar encendido)
        beat_phase = (t_anim * 0.85) % 1.0
        beat = (
            math.exp(-((beat_phase - 0.14) / 0.07) ** 2) * 1.0
            + math.exp(-((beat_phase - 0.30) / 0.09) ** 2) * 0.55
        ) * smoothstep(0.65, 1.0, progress)
        heart_scale_pulse = 1.0 + 0.022 * beat

        # Halo nebular central
        halo_r = min_dim * (0.34 + 0.16 * ease_out_cubic(progress)) * (1.0 + 0.08 * beat)
        halo = QRadialGradient(cx, cy, halo_r)
        halo.setColorAt(0.0, QColor(aura_c[0], aura_c[1], aura_c[2], int(56 + 24 * beat)))
        halo.setColorAt(0.45, QColor(star_c[0], star_c[1], star_c[2], int(22 + 12 * beat)))
        halo.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(0, 0, w, h, halo)

        # 2) Estrellas de fondo + motas bokeh flotantes
        p.setPen(Qt.PenStyle.NoPen)
        for u, v, r, ph, spd, mix_k in self._bg_stars:
            tw = 0.26 + 0.74 * (0.5 + 0.5 * math.sin(t_anim * spd + ph))
            col = _mix_rgb((255, 255, 255), star_c, mix_k * 0.38)
            p.setBrush(QColor(col[0], col[1], col[2], int(210 * tw)))
            p.drawEllipse(QPointF(u * w, v * h), r, r)

        for u, v, r, spdy, drift, ph, mix_k in self._motes:
            vn = (v - t_anim * spdy) % 1.0
            fade = math.sin(vn * math.pi)
            tw = 0.45 + 0.55 * math.sin(t_anim * 1.5 + ph)
            alpha = int(150 * fade * tw)
            if alpha <= 4:
                continue
            mx = u * w + math.sin(t_anim * 0.65 + ph) * drift
            my = vn * h
            col = _mix_rgb(star_c, aura_c, mix_k)
            mg = QRadialGradient(mx, my, r * 1.7)
            mg.setColorAt(0.0, QColor(255, 255, 255, alpha))
            mg.setColorAt(0.35, QColor(col[0], col[1], col[2], int(alpha * 0.72)))
            mg.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(mg)
            p.drawEllipse(QPointF(mx, my), r * 1.7, r * 1.7)

        # 3) Estrellas fugaces
        for sx0, sy0, vx, vy, phase, period, dur in self._meteors:
            local_t = (t_anim + phase) % period
            if local_t < dur:
                k = local_t / dur
                env = math.sin(k * math.pi)
                hx = (sx0 + vx * k) * w
                hy = (sy0 + vy * k) * h
                tail_k = max(0.0, k - 0.16)
                tx = (sx0 + vx * tail_k) * w
                ty = (sy0 + vy * tail_k) * h
                grad = QLinearGradient(tx, ty, hx, hy)
                grad.setColorAt(0.0, QColor(star_c[0], star_c[1], star_c[2], 0))
                grad.setColorAt(0.7, QColor(star_c[0], star_c[1], star_c[2], int(160 * env)))
                grad.setColorAt(1.0, QColor(255, 255, 255, int(245 * env)))
                p.setPen(QPen(grad, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(tx, ty), QPointF(hx, hy))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, int(240 * env)))
                p.drawEllipse(QPointF(hx, hy), 2.4, 2.4)

        # 4) Coordenadas en pantalla del corazón estelar
        rx = min_dim * 0.36 * heart_scale_pulse
        ry = min_dim * 0.31 * heart_scale_pulse
        y_off = min_dim * 0.015
        n_nodes = len(self._nodes)

        screen_pts: list[tuple[float, float, float, bool]] = []
        for idx, nd in enumerate(self._nodes):
            # Encendido escalonado alrededor del contorno del corazón
            appear_start = (idx / max(1, n_nodes)) * (IGNITE_DURATION_SEC * 0.78)
            local_u = clamp((t_ign - appear_start) / (IGNITE_DURATION_SEC * 0.24), 0.0, 1.0)
            px = cx + nd["x"] * rx
            py = cy + y_off + nd["y"] * ry
            screen_pts.append((px, py, local_u, nd["primary"] > 0.5))

        # Polvo estelar pegado al contorno del corazón
        p.setPen(Qt.PenStyle.NoPen)
        dust_vis = smoothstep(0.15, 0.95, progress)
        if dust_vis > 0.01:
            for c_idx, ox, oy, r, ph, spd in self._aura_dust:
                row, col = CLASSIC_HEART_CELLS[c_idx]
                nx = (col - 3.0) / 3.0 + ox + math.cos(t_anim * spd * 0.5 + ph) * 0.045
                ny = (row - 2.35) / 2.65 + oy + math.sin(t_anim * spd * 0.6 + ph) * 0.045
                dx = cx + nx * rx
                dy = cy + y_off + ny * ry
                tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t_anim * spd + ph))
                col_d = _node_rgb(preset, c_idx / len(CLASSIC_HEART_CELLS), t_anim)
                alpha = int(170 * dust_vis * tw)
                dg = QRadialGradient(dx, dy, r * 2.1)
                dg.setColorAt(0.0, QColor(255, 255, 255, alpha))
                dg.setColorAt(0.4, QColor(col_d[0], col_d[1], col_d[2], int(alpha * 0.75)))
                dg.setColorAt(1.0, QColor(0, 0, 0, 0))
                p.setBrush(dg)
                p.drawEllipse(QPointF(dx, dy), r * 2.1, r * 2.1)

        # 5) Filamentos de constelación entre estrellas consecutivas
        if self._show_lines:
            for idx in range(n_nodes):
                x0, y0, u0, _ = screen_pts[idx]
                x1, y1, u1, _ = screen_pts[(idx + 1) % n_nodes]
                seg_u = min(u0, u1)
                if seg_u <= 0.02:
                    continue
                lcol = _node_rgb(preset, idx / n_nodes, t_anim) if preset["rainbow"] else line_c
                ex = lerp(x0, x1, ease_out_cubic(seg_u))
                ey = lerp(y0, y1, ease_out_cubic(seg_u))
                if self._glow:
                    p.setPen(QPen(QColor(lcol[0], lcol[1], lcol[2], int(55 * seg_u)), 5.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                    p.drawLine(QPointF(x0, y0), QPointF(ex, ey))
                p.setPen(QPen(QColor(lcol[0], lcol[1], lcol[2], int(165 * seg_u)), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(x0, y0), QPointF(ex, ey))

            # Pulso viajero recorriendo el contorno una vez encendido
            if progress >= 0.92:
                travel = (t_anim * 0.28) % 1.0
                f_idx = travel * n_nodes
                i0 = int(f_idx) % n_nodes
                i1 = (i0 + 1) % n_nodes
                frac_s = f_idx - int(f_idx)
                px = lerp(screen_pts[i0][0], screen_pts[i1][0], frac_s)
                py = lerp(screen_pts[i0][1], screen_pts[i1][1], frac_s)
                p.setPen(Qt.PenStyle.NoPen)
                pg = QRadialGradient(px, py, 16.0)
                pg.setColorAt(0.0, QColor(255, 255, 255, 235))
                pg.setColorAt(0.4, QColor(star_c[0], star_c[1], star_c[2], 145))
                pg.setColorAt(1.0, QColor(0, 0, 0, 0))
                p.setBrush(pg)
                p.drawEllipse(QPointF(px, py), 16.0, 16.0)

        # 6) Estrellas del corazón (geometría facetada de 5 puntas + aura + destello de 4 puntas)
        base_star_r = min_dim * (0.044 if not self._dense else 0.038)
        for idx, (px, py, u, is_primary) in enumerate(screen_pts):
            if u <= 0.005:
                continue
            pop = ease_out_back(u, 1.8)
            twinkle = 0.88 + 0.12 * math.sin(t_anim * 2.6 + idx * 0.85)
            r_out = base_star_r * (1.0 if is_primary else 0.62) * pop * twinkle * (1.0 + 0.07 * beat)
            r_in = r_out * 0.44
            rot = -math.pi * 0.5 + math.sin(t_anim * 0.9 + idx * 0.7) * 0.09
            scol = _node_rgb(preset, idx / n_nodes, t_anim)

            # Halo radial suave de cada estrella (caída gaussiana sin borde visible)
            if self._glow:
                halo_sr = r_out * (3.1 if is_primary else 2.4)
                sg = QRadialGradient(px, py, halo_sr)
                sg.setColorAt(0.0, QColor(core_c[0], core_c[1], core_c[2], int(195 * u)))
                sg.setColorAt(0.26, QColor(scol[0], scol[1], scol[2], int(125 * u)))
                sg.setColorAt(0.55, QColor(aura_c[0], aura_c[1], aura_c[2], int(36 * u)))
                sg.setColorAt(0.82, QColor(aura_c[0], aura_c[1], aura_c[2], int(8 * u)))
                sg.setColorAt(1.0, QColor(0, 0, 0, 0))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(sg)
                p.drawEllipse(QPointF(px, py), halo_sr, halo_sr)

            # Destello de difracción de 4 puntas (cruz estelar)
            flare_len = r_out * (1.85 + 0.35 * math.sin(t_anim * 3.1 + idx))
            p.save()
            p.translate(px, py)
            p.setPen(Qt.PenStyle.NoPen)
            for ang_deg in (0.0, 90.0):
                p.save()
                p.rotate(ang_deg)
                path = QPainterPath()
                path.moveTo(-flare_len, 0.0)
                path.quadTo(0.0, -r_out * 0.11, flare_len, 0.0)
                path.quadTo(0.0, r_out * 0.11, -flare_len, 0.0)
                p.setBrush(QColor(core_c[0], core_c[1], core_c[2], int(180 * u * twinkle)))
                p.drawPath(path)
                p.restore()
            p.restore()

            # Estrella principal de 5 puntas con relleno degradado cálido
            poly = _star_polygon(px, py, r_out, r_in, rot)
            sfill = QRadialGradient(px, py, r_out)
            sfill.setColorAt(0.0, QColor(255, 255, 255, 255))
            sfill.setColorAt(0.42, QColor(core_c[0], core_c[1], core_c[2], 250))
            sfill.setColorAt(0.82, QColor(scol[0], scol[1], scol[2], 245))
            sfill.setColorAt(1.0, QColor(aura_c[0], aura_c[1], aura_c[2], 235))
            p.setBrush(sfill)
            p.setPen(QPen(QColor(255, 255, 255, int(215 * u)), max(1.0, r_out * 0.06)))
            p.drawPolygon(poly)

            # Núcleo blanco brillante
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, int(235 * u)))
            p.drawEllipse(QPointF(px, py), r_out * 0.22, r_out * 0.22)

        # 7) Chispas de supernovas interactivas (click)
        p.setPen(Qt.PenStyle.NoPen)
        for sp in self._sparks:
            k = clamp(1.0 - sp[4] / sp[5], 0.0, 1.0)
            col = _node_rgb(preset, sp[6] / 6.0, t_anim)
            rad = sp[7] * (0.55 + 0.85 * k)
            sg = QRadialGradient(sp[0], sp[1], rad * 1.4)
            sg.setColorAt(0.0, QColor(255, 255, 255, int(245 * k)))
            sg.setColorAt(0.4, QColor(col[0], col[1], col[2], int(190 * k)))
            sg.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(sg)
            p.drawEllipse(QPointF(sp[0], sp[1]), rad * 1.4, rad * 1.4)
            if sp[8] > 0.5:
                p.setBrush(QColor(255, 255, 255, int(230 * k)))
                p.drawPolygon(_star_polygon(sp[0], sp[1], rad * 0.85, rad * 0.36, sp[4] * 2.4))

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        self._paint_scene(p, self.width(), self.height(), self._elapsed, self._anim_time)
        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        pos = event.position()
        for i in range(26):
            ang = random.random() * math.tau
            spd = 42.0 + random.random() * 165.0
            self._sparks.append([
                pos.x(),
                pos.y(),
                math.cos(ang) * spd,
                math.sin(ang) * spd - 14.0,
                0.0,
                0.75 + random.random() * 0.75,
                float(i % 6),
                5.5 + random.random() * 7.5,
                1.0 if i % 3 == 0 else 0.0,
            ])

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self.close()
        elif k == Qt.Key.Key_Space:
            self._paused = not self._paused
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_R:
            self._elapsed = 0.0
            self._anim_time = 0.0
            self._paused = False
            self._sparks.clear()
            self._last_tick = time.perf_counter()
            self.update()
        elif k == Qt.Key.Key_G:
            self._glow = not self._glow
            self.update()
        elif k == Qt.Key.Key_C:
            self._show_lines = not self._show_lines
            self.update()
        elif k == Qt.Key.Key_M:
            self._dense = not self._dense
            self._nodes = _build_star_nodes(self._dense)
            self._elapsed = 0.0
            self.update()
        elif Qt.Key.Key_1 <= k <= Qt.Key.Key_6:
            self._preset_idx = k - Qt.Key.Key_1
            self.setWindowTitle(f"Corazón de Estrellas — {PRESETS[self._preset_idx]['name']} (Teclas 1-6)")
            self.update()


def main() -> None:
    run_scene_app(HeartStarWidget, snapshot_size=(1080, 1080))


if __name__ == "__main__":
    main()
