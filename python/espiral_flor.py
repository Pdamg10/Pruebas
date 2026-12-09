"""Espiral de Flor — Geometría luminosa editable (PyQt6 60 FPS).

Paridad 1:1 con `web/espiral_flor.html`:
- Trayectoria fiel de 180 trazos curvos tipo Turtle.
- 8 paletas (teclas `1-8`): Arcoíris Neón, Rubí Rojo, Zafiro Azul, Rosa Sakura,
  Amatista Morado, Atardecer Oro, Aurora Menta y Neón Ciber.
- Fondo radial profundo acorde a la paleta + halo central pulsante.
- Estrellas de fondo, motas bokeh, partículas orbitales y chispas interactivas.
- Brillo multi-capa y rotación suave.

Controles:
    1-8     -> cambiar paleta de colores / degradado
    Click   -> estallido de chispas luminosas
    Espacio -> pausar / reanudar
    R       -> reiniciar trazado
    G       -> activar / desactivar brillo
    S       -> activar / desactivar rotación suave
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
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

from love_core import clamp, ease_out_cubic, run_scene_app

TOTAL_STEPS = 180
DRAW_DURATION_SEC = 8.0
ARC_SEGS = 22

PRESETS: list[dict[str, object]] = [
    {"name": "Arcoíris Neón", "mode": "rainbow", "c1": (255, 59, 92), "c2": (34, 245, 158), "c3": (168, 85, 247), "bg": (20, 8, 38)},
    {"name": "Rubí Rojo", "mode": "gradient", "c1": (153, 0, 46), "c2": (255, 30, 86), "c3": (255, 173, 194), "bg": (38, 4, 16)},
    {"name": "Zafiro Azul", "mode": "gradient", "c1": (29, 78, 216), "c2": (0, 180, 255), "c3": (165, 243, 252), "bg": (4, 22, 48)},
    {"name": "Rosa Sakura", "mode": "gradient", "c1": (190, 24, 93), "c2": (255, 105, 180), "c3": (255, 228, 243), "bg": (36, 5, 26)},
    {"name": "Amatista Morado", "mode": "gradient", "c1": (76, 29, 149), "c2": (168, 85, 247), "c3": (245, 208, 254), "bg": (27, 6, 48)},
    {"name": "Atardecer Oro", "mode": "gradient", "c1": (190, 18, 60), "c2": (255, 107, 26), "c3": (253, 224, 71), "bg": (36, 10, 5)},
    {"name": "Aurora Menta", "mode": "gradient", "c1": (4, 120, 87), "c2": (16, 245, 168), "c3": (128, 248, 255), "bg": (4, 28, 23)},
    {"name": "Neón Ciber", "mode": "gradient", "c1": (0, 240, 255), "c2": (147, 51, 234), "c3": (255, 46, 151), "bg": (11, 7, 36)},
]


def _mix_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    u = clamp(t, 0.0, 1.0)
    return (
        int(round(a[0] + (b[0] - a[0]) * u)),
        int(round(a[1] + (b[1] - a[1]) * u)),
        int(round(a[2] + (b[2] - a[2]) * u)),
    )


def _step_color(preset: dict[str, object], step_idx: int) -> tuple[int, int, int]:
    u = step_idx / (TOTAL_STEPS - 1)
    if preset["mode"] == "rainbow":
        r, g, b = colorsys.hsv_to_rgb((u * 1.08) % 1.0, 0.92, 1.0)
        return int(round(r * 255)), int(round(g * 255)), int(round(b * 255))
    c1 = preset["c1"]
    c2 = preset["c2"]
    c3 = preset["c3"]
    assert isinstance(c1, tuple) and isinstance(c2, tuple) and isinstance(c3, tuple)
    return _mix_rgb(c1, c2, u / 0.52) if u < 0.52 else _mix_rgb(c2, c3, (u - 0.52) / 0.48)


def _build_spiral() -> tuple[list[list[tuple[float, float]]], float, float, float, float]:
    strokes: list[list[tuple[float, float]]] = []
    x = 0.0
    y = 0.0
    heading = 0.0
    deg = math.pi / 180.0
    min_x = max_x = min_y = max_y = 0.0

    def touch(px: float, py: float) -> None:
        nonlocal min_x, max_x, min_y, max_y
        if px < min_x:
            min_x = px
        if px > max_x:
            max_x = px
        if py < min_y:
            min_y = py
        if py > max_y:
            max_y = py

    for i in range(TOTAL_STEPS):
        pts: list[tuple[float, float]] = [(x, y)]
        heading += 179.0 * deg

        step_len = i * 0.1
        x -= math.cos(heading) * step_len
        y -= math.sin(heading) * step_len
        pts.append((x, y))
        touch(x, y)

        radius = i * 0.25
        ext = 120.0 * deg
        if radius > 1e-6:
            cx = x - radius * math.sin(heading)
            cy = y + radius * math.cos(heading)
            a0 = heading - math.pi * 0.5
            for k in range(1, ARC_SEGS + 1):
                a = a0 + ext * (k / ARC_SEGS)
                px = cx + radius * math.cos(a)
                py = cy + radius * math.sin(a)
                pts.append((px, py))
                touch(px, py)
            heading += ext
            x, y = pts[-1]
        else:
            heading += ext

        heading -= 14.0 * deg
        x += math.cos(heading) * step_len
        y += math.sin(heading) * step_len
        pts.append((x, y))
        touch(x, y)

        if radius > 1e-6:
            cx = x - radius * math.sin(heading)
            cy = y + radius * math.cos(heading)
            a0 = heading - math.pi * 0.5
            for k in range(1, ARC_SEGS + 1):
                a = a0 + ext * (k / ARC_SEGS)
                px = cx + radius * math.cos(a)
                py = cy + radius * math.sin(a)
                pts.append((px, py))
                touch(px, py)
            heading += ext
            x, y = pts[-1]
        else:
            heading += ext

        strokes.append(pts)

    return strokes, (min_x + max_x) * 0.5, (min_y + max_y) * 0.5, max(10.0, max_x - min_x), max(10.0, max_y - min_y)


class EspiralFlorWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Espiral de Flor — Geometría Luminosa (Teclas 1-8: Paletas)")
        self.setStyleSheet("background-color: #060312;")
        self.resize(960, 960)

        self._strokes, self._cx, self._cy, self._span_w, self._span_h = _build_spiral()
        self._preset_idx = 0
        self._elapsed = 0.0
        self._spin_time = 0.0
        self._paused = False
        self._glow = True
        self._spin = True
        self._last_tick = time.perf_counter()

        rng = random.Random(2026)
        self._stars = [(rng.random(), rng.random(), 0.8 + rng.random() * 1.6, rng.random() * math.tau, 1.1 + rng.random() * 2.0, rng.randrange(6)) for _ in range(140)]
        self._motes = [(rng.random(), rng.random(), 3.0 + rng.random() * 7.5, 0.012 + rng.random() * 0.028, 12.0 + rng.random() * 28.0, rng.random() * math.tau, rng.randrange(6)) for _ in range(70)]
        self._orbit = [(rng.random() * math.tau, 0.25 + rng.random() * 0.9, (1 if rng.random() > 0.5 else -1) * (0.08 + rng.random() * 0.22), 2.5 + rng.random() * 5.0, rng.random() * math.tau, rng.randrange(6)) for _ in range(52)]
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
            if self._elapsed < DRAW_DURATION_SEC:
                self._elapsed = min(DRAW_DURATION_SEC, self._elapsed + dt)
            self._spin_time += dt
            alive: list[list[float]] = []
            for sp in self._sparks:
                sp[4] += dt
                if sp[4] < sp[5]:
                    sp[0] += sp[2] * dt
                    sp[1] += sp[3] * dt
                    sp[2] *= 0.96
                    sp[3] = sp[3] * 0.96 - 10.0 * dt
                    alive.append(sp)
            self._sparks = alive
            self.update()

    def render_to_painter(self, p: QPainter, w: int, h: int, t_sec: float) -> None:
        self._paint_scene(p, w, h, t_sec, t_sec)

    def _paint_scene(self, p: QPainter, w: int, h: int, t_sec: float, spin_t: float) -> None:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        preset = PRESETS[self._preset_idx]
        bg = preset["bg"]
        assert isinstance(bg, tuple)

        # 1) Fondo radial acorde a la paleta
        cx, cy = w * 0.5, h * 0.5
        max_r = math.hypot(cx, cy) * 1.08
        bg_grad = QRadialGradient(cx, cy, max_r)
        bg_grad.setColorAt(0.0, QColor(bg[0], bg[1], bg[2]))
        bg_grad.setColorAt(0.55, QColor(int(bg[0] * 0.42), int(bg[1] * 0.42), int(bg[2] * 0.42)))
        bg_grad.setColorAt(1.0, QColor(int(bg[0] * 0.14), int(bg[1] * 0.14), int(bg[2] * 0.14)))
        p.fillRect(0, 0, w, h, bg_grad)

        sample_cols = [_step_color(preset, int(round(i * (TOTAL_STEPS - 1) / 5))) for i in range(6)]
        hero = sample_cols[2]
        progress = clamp(t_sec / DRAW_DURATION_SEC, 0.0, 1.0)
        draw_size = min(w, h) * 0.88
        breathe = 0.88 + 0.12 * math.sin(spin_t * 1.6)

        halo_r = draw_size * (0.34 + 0.24 * ease_out_cubic(progress)) * breathe
        halo = QRadialGradient(cx, cy, halo_r)
        halo.setColorAt(0.0, QColor(hero[0], hero[1], hero[2], int(62 * breathe)))
        halo.setColorAt(0.5, QColor(sample_cols[4][0], sample_cols[4][1], sample_cols[4][2], int(22 * breathe)))
        halo.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(0, 0, w, h, halo)

        # 2) Estrellas y motas luminosas ambientales
        p.setPen(Qt.PenStyle.NoPen)
        for u, v, r, ph, spd, cidx in self._stars:
            tw = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(spin_t * spd + ph))
            col = _mix_rgb((255, 255, 255), sample_cols[cidx], 0.32)
            p.setBrush(QColor(col[0], col[1], col[2], int(200 * tw)))
            p.drawEllipse(QPointF(u * w, v * h), r, r)

        for u, v, r, spdy, drift, ph, cidx in self._motes:
            vn = (v - spin_t * spdy) % 1.0
            fade = math.sin(vn * math.pi)
            tw = 0.45 + 0.55 * math.sin(spin_t * 1.6 + ph)
            alpha = int(175 * fade * tw)
            if alpha <= 4:
                continue
            mx = u * w + math.sin(spin_t * 0.7 + ph) * drift
            my = vn * h
            col = sample_cols[cidx]
            mg = QRadialGradient(mx, my, r * 1.6)
            mg.setColorAt(0.0, QColor(255, 255, 255, alpha))
            mg.setColorAt(0.35, QColor(col[0], col[1], col[2], int(alpha * 0.78)))
            mg.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(mg)
            p.drawEllipse(QPointF(mx, my), r * 1.6, r * 1.6)

        # 3) Flor espiral luminosa con rotación suave
        scale = min((w * 0.80) / self._span_w, (h * 0.80) / self._span_h)
        line_w = max(1.4, min(3.2, 2.1 * math.pow(scale / 3.4, 0.45)))
        exact = progress * TOTAL_STEPS
        full_count = min(TOTAL_STEPS, int(exact))
        frac = exact - full_count

        p.save()
        p.translate(cx, cy)
        if self._spin:
            p.rotate(math.degrees(spin_t * 0.14))
        if progress >= 1.0:
            pulse = 1.0 + 0.014 * math.sin(spin_t * 1.8)
            p.scale(pulse, pulse)

        def make_path(pts: list[tuple[float, float]], limit: int) -> QPainterPath:
            path = QPainterPath()
            p0 = pts[0]
            path.moveTo(QPointF((p0[0] - self._cx) * scale, -(p0[1] - self._cy) * scale))
            for px, py in pts[1:limit]:
                path.lineTo(QPointF((px - self._cx) * scale, -(py - self._cy) * scale))
            return path

        for i in range(full_count):
            cr, cg, cb = _step_color(preset, i)
            path = make_path(self._strokes[i], len(self._strokes[i]))
            if self._glow:
                p.setPen(QPen(QColor(cr, cg, cb, 42), line_w * 4.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPath(path)
                p.setPen(QPen(QColor(cr, cg, cb, 105), line_w * 2.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPath(path)
            p.setPen(QPen(QColor(cr, cg, cb), line_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPath(path)

        if full_count < TOTAL_STEPS and frac > 0.001:
            cr, cg, cb = _step_color(preset, full_count)
            pts = self._strokes[full_count]
            limit = max(2, int(round(len(pts) * frac)))
            path = make_path(pts, limit)
            if self._glow:
                p.setPen(QPen(QColor(cr, cg, cb, 110), line_w * 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPath(path)
            p.setPen(QPen(QColor(cr, cg, cb), line_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPath(path)
            tip = pts[limit - 1]
            tx, ty = (tip[0] - self._cx) * scale, -(tip[1] - self._cy) * scale
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 240))
            p.drawEllipse(QPointF(tx, ty), line_w * 1.9, line_w * 1.9)

        p.restore()

        # 4) Partículas orbitales + chispas interactivas
        p.setPen(Qt.PenStyle.NoPen)
        base_r = draw_size * 0.44
        for ang0, rfrac, omega, r, ph, cidx in self._orbit:
            ang = ang0 + spin_t * omega
            rr = base_r * rfrac * (0.4 + 0.6 * ease_out_cubic(progress))
            ox = cx + math.cos(ang) * rr
            oy = cy + math.sin(ang) * rr
            tw = 0.42 + 0.58 * math.sin(spin_t * 2.6 + ph)
            col = sample_cols[cidx]
            og = QRadialGradient(ox, oy, r * 1.6)
            og.setColorAt(0.0, QColor(255, 255, 255, int(220 * tw)))
            og.setColorAt(0.35, QColor(col[0], col[1], col[2], int(165 * tw)))
            og.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(og)
            p.drawEllipse(QPointF(ox, oy), r * 1.6, r * 1.6)

        for sp in self._sparks:
            k = clamp(1.0 - sp[4] / sp[5], 0.0, 1.0)
            col = sample_cols[int(sp[6]) % 6]
            rad = sp[7] * (0.6 + 0.8 * k)
            sg = QRadialGradient(sp[0], sp[1], rad)
            sg.setColorAt(0.0, QColor(255, 255, 255, int(240 * k)))
            sg.setColorAt(0.4, QColor(col[0], col[1], col[2], int(185 * k)))
            sg.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(sg)
            p.drawEllipse(QPointF(sp[0], sp[1]), rad, rad)

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        self._paint_scene(p, self.width(), self.height(), self._elapsed, self._spin_time)
        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        pos = event.position()
        for i in range(24):
            ang = random.random() * math.tau
            spd = 40.0 + random.random() * 150.0
            self._sparks.append([
                pos.x(),
                pos.y(),
                math.cos(ang) * spd,
                math.sin(ang) * spd - 16.0,
                0.0,
                0.7 + random.random() * 0.7,
                float(i % 6),
                6.0 + random.random() * 8.0,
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
            self._spin_time = 0.0
            self._paused = False
            self._sparks.clear()
            self._last_tick = time.perf_counter()
            self.update()
        elif k == Qt.Key.Key_G:
            self._glow = not self._glow
            self.update()
        elif k == Qt.Key.Key_S:
            self._spin = not self._spin
            self.update()
        elif Qt.Key.Key_1 <= k <= Qt.Key.Key_8:
            self._preset_idx = k - Qt.Key.Key_1
            self.setWindowTitle(f"Espiral de Flor — {PRESETS[self._preset_idx]['name']} (Teclas 1-8)")
            self.update()


def main() -> None:
    run_scene_app(EspiralFlorWidget, snapshot_size=(1080, 1080))


if __name__ == "__main__":
    main()
