"""Flor Animada — Crecimiento Botánico (PyQt6).

Escena botánica interactiva equivalente a `web/Flor.html`:
cielo degradado con sol pulsante, nubes flotantes y pradera con pasto mecido
por la brisa; semilla que cae, rebota y germina con destello dorado; tallo
curvo en S, 4 hojas con nervadura, cáliz, capullo, 3 coronas de pétalos en
capas (fucsia → coral → crema rosado), centro dorado con filotaxis y estambres,
polen ascendente y 3 mariposas revoloteando.

Controles:
    Click     -> estallido de polen y pétalos
    Espacio   -> pausar / reanudar
    R         -> plantar de nuevo desde la semilla
    Esc       -> salir
"""

from __future__ import annotations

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
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

from love_core import (
    center_window,
    clamp,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    lerp,
    run_scene_app,
    smoothstep,
)


def _eval_cubic(p0: tuple[float, float], p1: tuple[float, float], p2: tuple[float, float], p3: tuple[float, float], u: float) -> tuple[float, float]:
    inv = 1.0 - u
    inv2 = inv * inv
    u2 = u * u
    return (
        inv2 * inv * p0[0] + 3.0 * inv2 * u * p1[0] + 3.0 * inv * u2 * p2[0] + u2 * u * p3[0],
        inv2 * inv * p0[1] + 3.0 * inv2 * u * p1[1] + 3.0 * inv * u2 * p2[1] + u2 * u * p3[1],
    )


def _eval_cubic_tangent(p0: tuple[float, float], p1: tuple[float, float], p2: tuple[float, float], p3: tuple[float, float], u: float) -> float:
    inv = 1.0 - u
    dx = 3.0 * inv * inv * (p1[0] - p0[0]) + 6.0 * inv * u * (p2[0] - p1[0]) + 3.0 * u * u * (p3[0] - p2[0])
    dy = 3.0 * inv * inv * (p1[1] - p0[1]) + 6.0 * inv * u * (p2[1] - p1[1]) + 3.0 * u * u * (p3[1] - p2[1])
    return math.atan2(dy, dx)


class FlorWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Flor Animada — Crecimiento Botánico")
        center_window(self, 960, 720, max_h=780)

        rng = random.Random(2026)
        self._clouds = [
            (0.14, 0.15, 1.05, 0.008),
            (0.48, 0.24, 0.82, 0.006),
            (0.78, 0.12, 0.94, 0.007),
            (0.94, 0.29, 0.70, 0.0095),
        ]
        self._grass = [
            (
                (i + rng.random() * 0.8) / 68.0,
                22.0 + rng.random() * 34.0,
                (rng.random() - 0.5) * 18.0,
                rng.random() * math.tau,
                "#78be47" if rng.random() > 0.45 else "#9bd45c",
            )
            for i in range(68)
        ]
        self._pollen = [
            [
                (rng.random() - 0.5) * 260.0,
                (rng.random() - 0.5) * 200.0,
                10.0 + rng.random() * 18.0,
                (rng.random() - 0.5) * 14.0,
                1.8 + rng.random() * 2.6,
                rng.random() * math.tau,
            ]
            for _ in range(34)
        ]
        self._butterflies = [
            (0.3, 195.0, 95.0, 0.42, -45.0, "#7dd3fc", "#38bdf8", 0.0),
            (2.4, 230.0, 115.0, -0.34, 15.0, "#fbcfe8", "#f472b6", 1.6),
            (4.5, 165.0, 80.0, 0.52, -85.0, "#fde68a", "#f59e0b", 3.1),
        ]
        self._bursts: list[list[float | bool]] = []

        self._elapsed = 0.0
        self._paused = False
        self._last_tick = time.perf_counter()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(16)

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt
            self._step_particles(dt)
        self.update()

    def _step_particles(self, dt: float) -> None:
        t = self._elapsed
        h = max(360, self.height())
        head_scale = clamp(min(self.width(), h) * 0.145, 68.0, 128.0)
        for pt in self._pollen:
            pt[1] -= pt[2] * dt
            pt[0] += (pt[3] + math.sin(t * 1.4 + pt[5]) * 10.0) * dt
            if pt[1] < -h * 0.55:
                pt[1] = 20.0 + random.random() * 40.0
                pt[0] = (random.random() - 0.5) * head_scale * 1.4
        alive: list[list[float | bool]] = []
        for bp in self._bursts:
            bp[4] = float(bp[4]) + dt
            if float(bp[4]) < float(bp[5]):
                bp[0] = float(bp[0]) + float(bp[2]) * dt
                bp[1] = float(bp[1]) + float(bp[3]) * dt
                bp[3] = float(bp[3]) + 45.0 * dt
                bp[8] = float(bp[8]) + float(bp[9]) * dt
                alive.append(bp)
        self._bursts = alive

    def _draw_sky_and_ground(self, p: QPainter, w: float, h: float, t: float) -> float:
        sky = QLinearGradient(0, 0, 0, h)
        sky.setColorAt(0.0, QColor("#87ceeb"))
        sky.setColorAt(0.62, QColor("#cdeefb"))
        sky.setColorAt(0.88, QColor("#eef9df"))
        p.fillRect(0, 0, int(w), int(h), sky)

        # Sol cálido con pulso suave
        sun_x, sun_y = w * 0.85, h * 0.14
        sun_r = clamp(min(w, h) * 0.075, 36.0, 68.0)
        pulse = 1.0 + 0.06 * math.sin(t * 1.4)
        halo_r = sun_r * 2.8 * pulse
        halo = QRadialGradient(sun_x, sun_y, halo_r)
        halo.setColorAt(0.0, QColor(255, 250, 200, 245))
        halo.setColorAt(0.32, QColor(255, 224, 102, 140))
        halo.setColorAt(1.0, QColor(255, 224, 102, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(halo)
        p.drawEllipse(QPointF(sun_x, sun_y), halo_r, halo_r)

        p.setBrush(QColor("#fff7b8"))
        p.drawEllipse(QPointF(sun_x, sun_y), sun_r * 0.82, sun_r * 0.82)

        # Nubes suaves
        p.setBrush(QColor(255, 255, 255, 210))
        for cx0, cy0, sc0, spd in self._clouds:
            cx = (((cx0 + t * spd) % 1.35) - 0.17) * w
            cy = cy0 * h
            s = sc0 * clamp(w / 1100.0, 0.65, 1.15)
            p.save()
            p.translate(cx, cy)
            p.scale(s, s)
            p.drawEllipse(QPointF(-42, 4), 24, 24)
            p.drawEllipse(QPointF(-12, -10), 34, 34)
            p.drawEllipse(QPointF(24, -4), 28, 28)
            p.drawEllipse(QPointF(48, 8), 20, 20)
            p.restore()

        # Colinas y pradera
        ground_y = h * 0.87
        hill = QPainterPath()
        hill.moveTo(0, ground_y + 14)
        hill.quadTo(w * 0.28, ground_y - 26, w * 0.56, ground_y + 6)
        hill.quadTo(w * 0.82, ground_y + 28, w, ground_y - 12)
        hill.lineTo(w, h)
        hill.lineTo(0, h)
        hill.closeSubpath()
        p.setBrush(QColor("#8bc34a"))
        p.drawPath(hill)

        meadow = QLinearGradient(0, ground_y - 10, 0, h)
        meadow.setColorAt(0.0, QColor("#6ab04c"))
        meadow.setColorAt(1.0, QColor("#3f7d32"))
        p.fillRect(0, int(ground_y), int(w), int(h - ground_y + 2), meadow)

        # Briznas de pasto
        p.setBrush(Qt.BrushStyle.NoBrush)
        for u, bh, lean, ph, tone in self._grass:
            bx = u * w
            sway = math.sin(t * 1.9 + ph) * 5.0
            blade = QPainterPath()
            blade.moveTo(bx, ground_y + 6)
            blade.quadTo(bx + lean * 0.4 + sway * 0.5, ground_y - bh * 0.5, bx + lean + sway, ground_y - bh)
            p.setPen(QPen(QColor(tone), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPath(blade)

        # Montículo de tierra fértil
        mound_w = clamp(w * 0.08, 42.0, 76.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#5c3d28"))
        mound = QPainterPath()
        mound.moveTo(w * 0.5 - mound_w, ground_y + 8)
        mound.arcTo(w * 0.5 - mound_w, ground_y - 5, mound_w * 2.0, 26.0, 180.0, -180.0)
        mound.closeSubpath()
        p.drawPath(mound)
        return ground_y + 6.0

    def _draw_seed(self, p: QPainter, t: float, base_x: float, ground_y: float) -> None:
        if t > 1.85:
            return
        drop_p = clamp(t / 0.85)
        bounce = ease_out_cubic(drop_p) if drop_p < 1.0 else 1.0
        hop = math.sin(((t - 0.85) / 0.3) * math.pi) * 14.0 if 0.85 < t < 1.15 else 0.0
        sink = smoothstep(1.1, 1.75, t)
        alpha = 1.0 - smoothstep(1.35, 1.85, t)
        sy = lerp(-40.0, ground_y - 4.0, bounce) - hop + sink * 12.0

        if t > 0.95:
            gp = math.sin(clamp((t - 0.95) / 0.9) * math.pi)
            gr = 44.0 * gp + 6.0
            g = QRadialGradient(base_x, ground_y, gr)
            g.setColorAt(0.0, QColor(255, 240, 150, int(clamp(0.75 * gp) * 255)))
            g.setColorAt(1.0, QColor(255, 240, 150, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawEllipse(QPointF(base_x, ground_y), gr, gr)

        p.save()
        p.setOpacity(alpha)
        p.translate(base_x, sy)
        p.rotate(math.degrees(lerp(-0.4, 0.15, bounce)))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#6d4324"))
        p.drawEllipse(QPointF(0, 0), 11.0, 7.5)
        p.setPen(QPen(QColor("#b07c4f"), 1.6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        line = QPainterPath()
        line.moveTo(-6, -1)
        line.quadTo(0, -3, 6, 0)
        p.drawPath(line)
        p.restore()

    def _draw_leaf(self, p: QPainter, x: float, y: float, angle: float, length: float, width: float, growth: float, side: float) -> None:
        if growth <= 0.005:
            return
        g = ease_out_back(growth, 1.15)
        ln = length * g
        wd = width * ease_out_cubic(growth)
        p.save()
        p.translate(x, y)
        p.rotate(math.degrees(angle))

        grad = QLinearGradient(0, 0, ln, 0)
        grad.setColorAt(0.0, QColor("#2d6a36"))
        grad.setColorAt(0.55, QColor("#4ea847"))
        grad.setColorAt(1.0, QColor("#8bd45c"))

        body = QPainterPath()
        body.moveTo(0, 0)
        body.cubicTo(ln * 0.28, -wd * side, ln * 0.72, -wd * 0.78 * side, ln, 0)
        body.cubicTo(ln * 0.72, wd * 0.65 * side, ln * 0.28, wd * 0.72 * side, 0, 0)
        body.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawPath(body)

        # Nervadura central y laterales
        vein = QPainterPath()
        vein.moveTo(2, 0)
        vein.quadTo(ln * 0.5, -wd * 0.06 * side, ln * 0.92, 0)
        p.setPen(QPen(QColor(218, 250, 175, 166), max(1.2, wd * 0.065)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(vein)

        p.setPen(QPen(QColor(218, 250, 175, 92), max(0.8, wd * 0.032)))
        for k in range(1, 5):
            f = k / 5.4
            vx = ln * f
            span = wd * math.sin(f * math.pi) * 0.55
            p.drawLine(QPointF(vx, 0), QPointF(vx + ln * 0.11, -span * side))
            p.drawLine(QPointF(vx, 0), QPointF(vx + ln * 0.11, span * 0.8 * side))
        p.restore()

    def _draw_sepal(self, p: QPainter, ln: float, wd: float, spread_angle: float) -> None:
        p.save()
        p.rotate(math.degrees(spread_angle))
        grad = QLinearGradient(0, 0, 0, -ln)
        grad.setColorAt(0.0, QColor("#2f6e34"))
        grad.setColorAt(1.0, QColor("#66b852"))
        path = QPainterPath()
        path.moveTo(0, 4)
        path.cubicTo(-wd, -ln * 0.35, -wd * 0.65, -ln * 0.85, 0, -ln)
        path.cubicTo(wd * 0.65, -ln * 0.85, wd, -ln * 0.35, 0, 4)
        path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawPath(path)
        p.restore()

    def _draw_petal(self, p: QPainter, angle: float, length: float, width: float, open_p: float, c_in: str, c_mid: str, c_out: str) -> None:
        if open_p <= 0.005:
            return
        ep = ease_out_cubic(open_p)
        ln = length * lerp(0.28, 1.0, ep)
        wd = width * lerp(0.32, 1.0, ep)
        p.save()
        p.rotate(math.degrees(angle))
        grad = QLinearGradient(0, 0, 0, -ln)
        grad.setColorAt(0.0, QColor(c_in))
        grad.setColorAt(0.55, QColor(c_mid))
        grad.setColorAt(1.0, QColor(c_out))
        path = QPainterPath()
        path.moveTo(0, 0)
        path.cubicTo(-wd * 0.95, -ln * 0.30, -wd * 0.92, -ln * 0.84, 0, -ln)
        path.cubicTo(wd * 0.92, -ln * 0.84, wd * 0.95, -ln * 0.30, 0, 0)
        path.closeSubpath()
        p.setBrush(grad)
        p.setPen(QPen(QColor(255, 245, 250, 82), 1.1))
        p.drawPath(path)
        p.setPen(QPen(QColor(255, 255, 255, 56), 1.0))
        p.drawLine(QPointF(0, -ln * 0.1), QPointF(0, -ln * 0.78))
        p.restore()

    def _draw_flower_head(self, p: QPainter, tip_x: float, tip_y: float, head_scale: float, t: float, wind: float) -> None:
        bud_p = clamp((t - 3.1) / 1.35)
        if bud_p <= 0.005:
            return
        bloom_outer = clamp((t - 4.05) / 1.9)
        bloom_mid = clamp((t - 4.65) / 1.8)
        bloom_inner = clamp((t - 5.2) / 1.7)
        center_p = clamp((t - 5.3) / 1.6)

        p.save()
        p.translate(tip_x, tip_y)
        p.rotate(math.degrees(wind * 0.055))

        if bloom_outer > 0.05:
            gr = head_scale * 1.45 * ease_out_cubic(bloom_outer)
            halo = QRadialGradient(0, 0, gr)
            halo.setColorAt(0.0, QColor(255, 195, 220, int(clamp(0.42 * bloom_outer) * 255)))
            halo.setColorAt(0.55, QColor(255, 224, 150, int(clamp(0.20 * bloom_outer) * 255)))
            halo.setColorAt(1.0, QColor(255, 224, 150, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(0, 0), gr, gr)

        sepal_len = head_scale * 0.56 * ease_out_cubic(bud_p)
        sepal_spread = lerp(0.28, 1.35, ease_in_out_cubic(bloom_outer))
        for i in range(-2, 3):
            self._draw_sepal(p, sepal_len, head_scale * 0.14, i * sepal_spread * 0.58 + math.pi * 0.02 * i)

        if bloom_outer < 0.85:
            b_alpha = 1.0 - smoothstep(0.35, 0.85, bloom_outer)
            bs = ease_out_back(bud_p, 1.1)
            p.save()
            p.setOpacity(b_alpha)
            bg = QLinearGradient(0, 6, 0, -head_scale * 0.62 * bs)
            bg.setColorAt(0.0, QColor("#d81b60"))
            bg.setColorAt(0.65, QColor("#f472b6"))
            bg.setColorAt(1.0, QColor("#ffe4ef"))
            bud = QPainterPath()
            bud.moveTo(0, 4)
            bud.cubicTo(-head_scale * 0.34 * bs, -head_scale * 0.22 * bs, -head_scale * 0.24 * bs, -head_scale * 0.55 * bs, 0, -head_scale * 0.68 * bs)
            bud.cubicTo(head_scale * 0.24 * bs, -head_scale * 0.55 * bs, head_scale * 0.34 * bs, -head_scale * 0.22 * bs, 0, 4)
            bud.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(bg)
            p.drawPath(bud)
            p.restore()

        for i in range(10):
            delay = (i / 10.0) * 0.25
            pp = clamp((bloom_outer - delay) / (1.0 - delay))
            ang = (i / 10.0) * math.tau + math.sin(t * 0.9 + i) * 0.015
            self._draw_petal(p, ang, head_scale * 1.02, head_scale * 0.34, pp, "#b91c5c", "#ec4899", "#fbcfe8")

        for i in range(10):
            delay = (i / 10.0) * 0.25
            pp = clamp((bloom_mid - delay) / (1.0 - delay))
            ang = ((i + 0.5) / 10.0) * math.tau + math.cos(t * 1.1 + i) * 0.014
            self._draw_petal(p, ang, head_scale * 0.78, head_scale * 0.29, pp, "#db2777", "#fb7185", "#ffe4e6")

        for i in range(8):
            delay = (i / 8.0) * 0.22
            pp = clamp((bloom_inner - delay) / (1.0 - delay))
            ang = (i / 8.0) * math.tau + 0.22
            self._draw_petal(p, ang, head_scale * 0.52, head_scale * 0.22, pp, "#f43f5e", "#fda4af", "#fff5f7")

        if center_p > 0.01:
            cp = ease_out_back(center_p, 1.2)
            cr = head_scale * 0.24 * cp
            for i in range(18):
                ang = (i / 18.0) * math.tau + math.sin(t * 1.6 + i) * 0.04
                ln = head_scale * (0.30 + (i % 2) * 0.06) * ease_out_cubic(center_p)
                ex, ey = math.cos(ang) * ln, math.sin(ang) * ln
                p.setPen(QPen(QColor(255, 241, 168, 217), 1.4))
                p.drawLine(QPointF(0, 0), QPointF(ex, ey))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#f59e0b"))
                ar = max(2.0, head_scale * 0.032 * cp)
                p.drawEllipse(QPointF(ex, ey), ar, ar)

            cg = QRadialGradient(-cr * 0.25, -cr * 0.25, cr)
            cg.setColorAt(0.0, QColor("#fff3a6"))
            cg.setColorAt(0.55, QColor("#f59e0b"))
            cg.setColorAt(1.0, QColor("#b45309"))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(cg)
            p.drawEllipse(QPointF(0, 0), cr, cr)

            golden = math.pi * (3.0 - math.sqrt(5.0))
            p.setBrush(QColor(120, 53, 15, 115))
            sr = max(1.1, cr * 0.075)
            for i in range(1, 39):
                r = cr * 0.82 * math.sqrt(i / 38.0)
                a = i * golden
                p.drawEllipse(QPointF(math.cos(a) * r, math.sin(a) * r), sr, sr)
        p.restore()

    def _draw_butterfly(self, p: QPainter, x: float, y: float, heading: float, flap_phase: float, ca: str, cb: str, alpha: float) -> None:
        if alpha <= 0.01:
            return
        wing_sc = 0.28 + 0.72 * abs(math.sin(flap_phase))
        p.save()
        p.setOpacity(alpha)
        p.translate(x, y)
        p.rotate(math.degrees(heading))
        for side in (-1.0, 1.0):
            p.save()
            p.scale(1.0, side * wing_sc)
            grad = QRadialGradient(2, -10, 18)
            grad.setColorAt(0.0, QColor("#ffffff"))
            grad.setColorAt(0.35, QColor(ca))
            grad.setColorAt(1.0, QColor(cb))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(grad)
            fw = QPainterPath()
            fw.moveTo(0, 0)
            fw.cubicTo(10, -18, 22, -12, 12, -2)
            fw.closeSubpath()
            p.drawPath(fw)
            bw = QPainterPath()
            bw.moveTo(0, 0)
            bw.cubicTo(-12, -14, -14, -4, -3, -1)
            bw.closeSubpath()
            p.drawPath(bw)
            p.restore()
        p.setPen(QPen(QColor("#1e293b"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(-6, 0), QPointF(6, 0))
        p.restore()

    def render_to_painter(self, p: QPainter, w: int, h: int, t: float) -> None:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        wf, hf = float(w), float(h)
        ground_y = self._draw_sky_and_ground(p, wf, hf, t)
        base_x = wf * 0.5
        flower_h = clamp(hf * 0.52, 240.0, 440.0)
        head_scale = clamp(min(wf, hf) * 0.145, 68.0, 128.0)
        wind = math.sin(t * 1.35) * 0.65 + math.sin(t * 2.4) * 0.25

        self._draw_seed(p, t, base_x, ground_y)

        stem_p = ease_in_out_cubic(clamp((t - 1.05) / 2.45))
        p0 = (base_x, ground_y)
        p1 = (base_x - flower_h * 0.08 + wind * 8.0, ground_y - flower_h * 0.34)
        p2 = (base_x + flower_h * 0.09 + wind * 18.0, ground_y - flower_h * 0.72)
        p3 = (base_x + wind * 26.0, ground_y - flower_h)
        tip = p0

        if stem_p > 0.005:
            steps = 44
            max_step = max(2, int(steps * stem_p))
            seg_pts = [_eval_cubic(p0, p1, p2, p3, (i / max_step) * stem_p) for i in range(max_step + 1)]
            # Pasada 1: cuerpo oscuro continuo del tallo
            for i in range(max_step):
                a, b = seg_pts[i], seg_pts[i + 1]
                prog = ((i + 0.5) / max_step) * stem_p
                th = lerp(12.0, 5.2, prog)
                p.setPen(QPen(QColor("#2f7a38"), th + 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(a[0], a[1]), QPointF(b[0], b[1]))
            # Pasada 2: brillo lateral continuo sin solapamiento por segmento
            for i in range(max_step):
                a, b = seg_pts[i], seg_pts[i + 1]
                prog = ((i + 0.5) / max_step) * stem_p
                th = lerp(12.0, 5.2, prog)
                p.setPen(QPen(QColor("#6cc255"), th * 0.55, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(a[0] - th * 0.16, a[1]), QPointF(b[0] - th * 0.16, b[1]))

            tip = _eval_cubic(p0, p1, p2, p3, stem_p)

            leaf_cfgs = [
                (0.30, 1.85, 1.30, -1.0, head_scale * 1.05, head_scale * 0.36, -2.42),
                (0.44, 2.25, 1.30, 1.0, head_scale * 0.96, head_scale * 0.33, -0.72),
                (0.62, 2.70, 1.25, -1.0, head_scale * 0.78, head_scale * 0.27, -2.52),
                (0.72, 2.95, 1.25, 1.0, head_scale * 0.72, head_scale * 0.25, -0.62),
            ]
            for u, start, dur, side, ln, wd, tilt in leaf_cfgs:
                if stem_p < u:
                    continue
                lp = clamp((t - start) / dur)
                pos = _eval_cubic(p0, p1, p2, p3, u)
                tang = _eval_cubic_tangent(p0, p1, p2, p3, u) + math.pi * 0.5
                self._draw_leaf(p, pos[0], pos[1], tilt + tang * 0.35 + wind * 0.06 * side, ln, wd, lp, side)

            self._draw_flower_head(p, tip[0], tip[1], head_scale, t, wind)

        # Polen
        pollen_a = smoothstep(5.4, 7.2, t)
        if pollen_a > 0.01:
            p.setPen(Qt.PenStyle.NoPen)
            for pt in self._pollen:
                px, py = tip[0] + pt[0], tip[1] + pt[1]
                a = pollen_a * (0.45 + 0.45 * math.sin(t * 2.5 + pt[5]))
                p.setBrush(QColor(255, 242, 160, int(clamp(a) * 255)))
                p.drawEllipse(QPointF(px, py), pt[4], pt[4])

        # Mariposas
        b_alpha = smoothstep(5.8, 7.6, t)
        if b_alpha > 0.01:
            for ang0, rx0, ry0, spd, yoff, ca, cb, flap0 in self._butterflies:
                ang = ang0 + t * spd
                rx = min(rx0, wf * 0.38)
                ry = min(ry0, hf * 0.18)
                bx = tip[0] + math.cos(ang) * rx
                by = tip[1] + yoff + math.sin(ang * 1.5) * ry
                dx = -math.sin(ang) * rx * spd
                dy = math.cos(ang * 1.5) * 1.5 * ry * spd
                self._draw_butterfly(p, bx, by, math.atan2(dy, dx), t * 11.0 + flap0, ca, cb, b_alpha)

        # Estallidos por click
        p.setPen(Qt.PenStyle.NoPen)
        for bp in self._bursts:
            a = clamp(1.0 - float(bp[4]) / float(bp[5]))
            p.save()
            p.setOpacity(a)
            p.translate(float(bp[0]), float(bp[1]))
            p.rotate(math.degrees(float(bp[8])))
            sz = float(bp[6])
            if bool(bp[7]):
                p.setBrush(QColor("#f472b6"))
                p.drawEllipse(QPointF(0, 0), sz * 1.4, sz * 0.75)
            else:
                p.setBrush(QColor("#fef08a"))
                p.drawEllipse(QPointF(0, 0), sz * 0.6, sz * 0.6)
            p.restore()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        self.render_to_painter(p, self.width(), self.height(), self._elapsed)
        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        x, y = event.position().x(), event.position().y()
        for i in range(16):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(45.0, 155.0)
            self._bursts.append([
                x, y, math.cos(ang) * spd, math.sin(ang) * spd - 35.0,
                0.0, random.uniform(1.0, 1.9), random.uniform(3.0, 7.5),
                i % 3 == 0, random.uniform(0.0, math.tau), random.uniform(-2.0, 2.0),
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
            self._paused = False
            self._bursts.clear()
            self._last_tick = time.perf_counter()


def main() -> None:
    run_scene_app(FlorWidget, snapshot_size=(960, 720))


if __name__ == "__main__":
    main()
