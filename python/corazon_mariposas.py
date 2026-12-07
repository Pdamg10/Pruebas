"""Corazón de Mariposas — Morpho Azul & Destellos Plateados (PyQt6 + NumPy + Pillow).

Las mariposas entran volando desde los 4 bordes, se posan suavemente formando
el corazón de manera natural sin silueta previa, y al completarse se enciende
la luz azul del corazón junto a destellos azules y plateados (✦).

Controles:
    Click         -> aleteo suave + destellos azules y plateados
    Z / Rueda     -> zoom 2x para ver venación de las alas
    G             -> activar / desactivar glow
    Espacio       -> pausar / reanudar
    R             -> repetir vuelo
    Esc           -> salir
"""

from __future__ import annotations

import math
import os
import random
import sys
import time
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageFilter
from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
    QWheelEvent,
)
from PyQt6.QtWidgets import QApplication, QWidget

# ---------------------------------------------------------------------------
# Configuración personalizable
# ---------------------------------------------------------------------------

CONFIG = {
    "contour_butterflies": 120,
    "interior_butterflies": 195,
    "hero_butterflies": 28,
    "arrive_duration": 7.4,
    "ignite_at": 8.6,
    "silver_glints": 68,
    "floating_motes": 95,
    "show_glow": True,
    "glow_strength": 0.62,
    "speed": 1.0,
    "interactive_scatter": True,
}

LOGICAL = 1000.0
CX = LOGICAL * 0.5
CY = LOGICAL * 0.46

WING_W = 140
WING_H = 190
WING_OX = 10.0
WING_OY = 96.0

WING_PALETTES = [
    {
        "inner": "#f2fdff", "mid1": "#68ebff", "mid2": "#16a4ff", "outer": "#0056ee",
        "edge": "#04102b", "vein": QColor(4, 15, 40, 224), "spot": "#f2fbff",
        "sheen": QColor(226, 248, 255, 115), "edge_w": 11.0,
    },
    {
        "inner": "#98f4ff", "mid1": "#26c6ff", "mid2": "#007eff", "outer": "#0042d4",
        "edge": "#041438", "vein": QColor(4, 18, 48, 184), "spot": "#d2f4ff",
        "sheen": QColor(155, 240, 255, 76), "edge_w": 8.0,
    },
    {
        "inner": "#52d4ff", "mid1": "#1094ff", "mid2": "#0056ee", "outer": "#002cb4",
        "edge": "#041a52", "vein": QColor(4, 20, 62, 132), "spot": "#98e0ff",
        "sheen": QColor(95, 205, 255, 56), "edge_w": 5.0,
    },
]


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _ease_out_cubic(t: float) -> float:
    u = _clamp(t)
    return 1.0 - (1.0 - u) ** 3


def _smoothstep(e0: float, e1: float, x: float) -> float:
    u = _clamp((x - e0) / (e1 - e0))
    return u * u * (3.0 - 2.0 * u)


def _eval_cubic(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    u = 1.0 - t
    return u * u * u * p0 + 3.0 * u * u * t * p1 + 3.0 * u * t * t * p2 + t * t * t * p3


def _eval_cubic_d(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    u = 1.0 - t
    return 3.0 * u * u * (p1 - p0) + 6.0 * u * t * (p2 - p1) + 3.0 * t * t * (p3 - p2)


def heart_point(t: float, scale: float = 1.0) -> tuple[float, float]:
    s = math.sin(t)
    x = 16.0 * (s ** 3)
    y = 13.0 * math.cos(t) - 5.0 * math.cos(2.0 * t) - 2.0 * math.cos(3.0 * t) - math.cos(4.0 * t)
    sy = y * 1.10 if y < 0.0 else y * 1.02
    return CX + x * 21.5 * scale, CY - sy * 22.0 * scale


# Arc-length lookup for uniform heart contour distribution
_ARC_N = 720
_ARC_PTS = [heart_point((i / _ARC_N) * math.tau, 1.0) for i in range(_ARC_N + 1)]
_ARC_CUM = [0.0]
for _i in range(1, _ARC_N + 1):
    _ARC_CUM.append(_ARC_CUM[-1] + math.hypot(_ARC_PTS[_i][0] - _ARC_PTS[_i - 1][0], _ARC_PTS[_i][1] - _ARC_PTS[_i - 1][1]))
_ARC_TOTAL = _ARC_CUM[-1]


def heart_point_arc(frac: float, scale: float = 1.0) -> tuple[float, float]:
    target = (frac % 1.0) * _ARC_TOTAL
    lo, hi = 0, _ARC_N
    while lo < hi:
        mid = (lo + hi) // 2
        if _ARC_CUM[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    idx = max(1, lo)
    l0, l1 = _ARC_CUM[idx - 1], _ARC_CUM[idx]
    u = (target - l0) / (l1 - l0) if l1 > l0 else 0.0
    px = _lerp(_ARC_PTS[idx - 1][0], _ARC_PTS[idx][0], u)
    py = _lerp(_ARC_PTS[idx - 1][1], _ARC_PTS[idx][1], u)
    return CX + (px - CX) * scale, CY + (py - CY) * scale


HEART_POLY = [heart_point((i / 240.0) * math.tau, 0.96) for i in range(240)]


def point_in_heart(px: float, py: float) -> bool:
    inside = False
    n = len(HEART_POLY)
    j = n - 1
    for i in range(n):
        xi, yi = HEART_POLY[i]
        xj, yj = HEART_POLY[j]
        if (yi > py) != (yj > py) and px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def build_wing_sprite(pal: dict) -> QImage:
    img = QImage(WING_W, WING_H, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    g = QPainter(img)
    g.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    g.translate(WING_OX, WING_OY)

    # Hindwing
    hind = QPainterPath()
    hind.moveTo(0, 4)
    hind.cubicTo(38, 2, 76, 16, 86, 40)
    hind.quadTo(90, 56, 76, 66)
    hind.quadTo(68, 78, 52, 82)
    hind.quadTo(34, 88, 22, 74)
    hind.cubicTo(10, 58, 4, 34, 0, 12)
    hind.closeSubpath()

    hg = QRadialGradient(16, 24, 88)
    hg.setColorAt(0.0, QColor(pal["inner"]))
    hg.setColorAt(0.36, QColor(pal["mid1"]))
    hg.setColorAt(0.72, QColor(pal["mid2"]))
    hg.setColorAt(0.92, QColor(pal["outer"]))
    hg.setColorAt(1.0, QColor(pal["edge"]))
    g.setPen(Qt.PenStyle.NoPen)
    g.setBrush(hg)
    g.drawPath(hind)

    g.save()
    g.setClipPath(hind)
    g.setBrush(Qt.BrushStyle.NoBrush)
    g.setPen(QPen(QColor(pal["edge"]), pal["edge_w"]))
    g.drawPath(hind)
    vpen = QPen(pal["vein"], 1.9)
    vpen.setCapStyle(Qt.PenCapStyle.RoundCap)
    g.setPen(vpen)
    for ex, ey, cx1, cy1 in ((82, 34, 44, 12), (82, 50, 48, 26), (72, 65, 42, 38), (54, 78, 30, 48), (34, 80, 18, 52), (18, 68, 10, 40)):
        vp = QPainterPath()
        vp.moveTo(4, 10)
        vp.quadTo(cx1, cy1, ex, ey)
        g.drawPath(vp)
    g.setPen(Qt.PenStyle.NoPen)
    g.setBrush(QColor(pal["spot"]))
    for dx, dy in ((81, 44), (75, 58), (64, 71), (48, 78), (32, 77)):
        g.drawEllipse(QPointF(dx, dy), 2.0, 2.0)
    g.restore()

    # Forewing
    fore = QPainterPath()
    fore.moveTo(0, -6)
    fore.cubicTo(24, -56, 76, -88, 114, -76)
    fore.cubicTo(126, -70, 126, -50, 114, -34)
    fore.quadTo(108, -22, 100, -14)
    fore.quadTo(96, -2, 86, 6)
    fore.cubicTo(64, 18, 28, 16, 0, 8)
    fore.closeSubpath()

    fg = QRadialGradient(24, -16, 122)
    fg.setColorAt(0.0, QColor(pal["inner"]))
    fg.setColorAt(0.32, QColor(pal["mid1"]))
    fg.setColorAt(0.68, QColor(pal["mid2"]))
    fg.setColorAt(0.90, QColor(pal["outer"]))
    fg.setColorAt(1.0, QColor(pal["edge"]))
    g.setPen(Qt.PenStyle.NoPen)
    g.setBrush(fg)
    g.drawPath(fore)

    g.save()
    g.setClipPath(fore)
    g.setBrush(Qt.BrushStyle.NoBrush)
    g.setPen(QPen(QColor(pal["edge"]), pal["edge_w"] + 2.0))
    g.drawPath(fore)

    g.save()
    g.translate(46, -24)
    g.rotate(-26)
    g.setPen(Qt.PenStyle.NoPen)
    g.setBrush(pal["sheen"])
    g.drawEllipse(QPointF(0, 0), 36, 19)
    g.restore()

    g.setBrush(Qt.BrushStyle.NoBrush)
    g.setPen(QPen(pal["vein"], 2.4))
    dc = QPainterPath()
    dc.moveTo(2, -4)
    dc.quadTo(30, -34, 56, -42)
    dc.quadTo(42, -14, 4, 2)
    g.drawPath(dc)

    g.setPen(QPen(pal["vein"], 2.0))
    for sx, sy, ex, ey, cx1, cy1 in (
        (56, -42, 108, -74, 82, -62), (56, -42, 118, -56, 88, -50),
        (54, -36, 112, -38, 84, -38), (48, -26, 104, -20, 78, -22),
        (40, -16, 95, -4, 68, -10), (28, -6, 82, 8, 56, 2), (16, 2, 60, 14, 38, 10),
    ):
        vp = QPainterPath()
        vp.moveTo(sx, sy)
        vp.quadTo(cx1, cy1, ex, ey)
        g.drawPath(vp)

    g.setPen(Qt.PenStyle.NoPen)
    g.setBrush(QColor(pal["spot"]))
    for dx, dy, r in ((104, -67, 2.3), (113, -55, 2.2), (110, -40, 2.1), (102, -25, 2.0), (94, -12, 1.9), (85, 0, 1.8)):
        g.drawEllipse(QPointF(dx, dy), r, r)
    g.restore()

    g.setBrush(Qt.BrushStyle.NoBrush)
    g.setPen(QPen(QColor(pal["edge"]), 1.4))
    g.drawPath(fore)
    g.end()
    return img


@dataclass
class Butterfly:
    tx: float
    ty: float
    sx: float
    sy: float
    c1x: float
    c1y: float
    c2x: float
    c2y: float
    depth: float
    variant: int
    size: float
    launch_at: float
    flight_dur: float
    fly_flap: float
    perch_flap: float
    flap_phase: float
    perch_tilt_deg: float
    push_x: float = 0.0
    push_y: float = 0.0
    disturb: float = 0.0


class CorazonMariposasWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Corazón de Mariposas — Morpho Azul & Plata")
        self.setStyleSheet("background-color: #000000;")

        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            size = min(760, int(avail.height() * 0.80))
            self.resize(size, size)
            self.move(avail.x() + (avail.width() - size) // 2, avail.y() + (avail.height() - size) // 2)
        else:
            self.resize(760, 760)

        self._wings = [build_wing_sprite(p) for p in WING_PALETTES]
        self._heart_path = QPainterPath()
        self._heart_path.moveTo(*HEART_POLY[0])
        for pt in HEART_POLY[1:]:
            self._heart_path.lineTo(*pt)
        self._heart_path.closeSubpath()

        self._rng = random.Random(919)
        self._flock = self._build_flock()
        self._glints = self._build_glints()
        self._motes = self._build_motes()
        self._tap_sparks: list[list] = []

        self._show_glow = bool(CONFIG["show_glow"])
        self._target_zoom = 1.0
        self._zoom = 1.0
        self._elapsed = 0.0
        self._paused = False
        self._last_tick = time.perf_counter()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def _random_offscreen(self, tx: float, ty: float) -> tuple[float, float, float, float, float, float]:
        r = self._rng
        edge = r.randint(0, 3)
        if edge == 0:
            sx, sy = -120.0 - r.uniform(0, 180), ty + r.uniform(-240, 240)
        elif edge == 1:
            sx, sy = LOGICAL + 120.0 + r.uniform(0, 180), ty + r.uniform(-240, 240)
        elif edge == 2:
            sx, sy = tx + r.uniform(-260, 260), LOGICAL + 120.0 + r.uniform(0, 200)
        else:
            sx, sy = tx + r.uniform(-260, 260), -120.0 - r.uniform(0, 180)
        mx, my = _lerp(sx, tx, 0.45), _lerp(sy, ty, 0.45)
        px, py = -(ty - sy), tx - sx
        plen = math.hypot(px, py) or 1.0
        amp = r.uniform(90, 260) * (1.0 if r.random() > 0.5 else -1.0)
        return (
            sx, sy,
            mx + (px / plen) * amp, my + (py / plen) * amp,
            _lerp(mx, tx, 0.55) - (px / plen) * amp * 0.42,
            _lerp(my, ty, 0.55) - (py / plen) * amp * 0.42,
        )

    def _make_butterfly(self, tx: float, ty: float, depth: float, variant: int, size: float, arr_frac: float) -> Butterfly:
        r = self._rng
        sx, sy, c1x, c1y, c2x, c2y = self._random_offscreen(tx, ty)
        fdur = r.uniform(2.0, 3.4)
        land_at = 1.4 + arr_frac * CONFIG["arrive_duration"]
        return Butterfly(
            tx=tx, ty=ty, sx=sx, sy=sy, c1x=c1x, c1y=c1y, c2x=c2x, c2y=c2y,
            depth=depth, variant=variant, size=size,
            launch_at=max(0.0, land_at - fdur), flight_dur=fdur,
            fly_flap=r.uniform(10.5, 14.3), perch_flap=r.uniform(1.8, 3.4),
            flap_phase=r.uniform(0, math.tau), perch_tilt_deg=math.degrees(r.uniform(-0.58, 0.58)),
        )

    def _build_flock(self) -> list[Butterfly]:
        r = self._rng
        flock: list[Butterfly] = []

        for i in range(CONFIG["contour_butterflies"]):
            frac = (i + r.uniform(-0.22, 0.22)) / CONFIG["contour_butterflies"]
            px, py = heart_point_arc(frac, r.uniform(0.90, 0.99))
            d = r.uniform(0.24, 0.86)
            flock.append(self._make_butterfly(px, py, d, 1 if d > 0.64 else 2, _lerp(0.17, 0.28, d), r.uniform(0, 0.94)))

        added = 0
        for _ in range(8000):
            if added >= CONFIG["interior_butterflies"]:
                break
            rx, ry = CX + r.uniform(-360, 360), r.uniform(120, 900)
            if not point_in_heart(rx, ry):
                continue
            d = r.uniform(0.0, 0.80)
            flock.append(self._make_butterfly(rx, ry, d, 1 if d > 0.45 else 2, _lerp(0.16, 0.30, d), r.uniform(0.08, 0.98)))
            added += 1

        heroes: list[Butterfly] = []
        for _ in range(4000):
            if len(heroes) >= CONFIG["hero_butterflies"]:
                break
            rx, ry = CX + r.uniform(-300, 300), r.uniform(165, 785)
            if not point_in_heart(rx, ry):
                continue
            if any(math.hypot(h.tx - rx, h.ty - ry) < 62.0 for h in heroes):
                continue
            d = r.uniform(0.86, 1.0)
            heroes.append(self._make_butterfly(rx, ry, d, 0, r.uniform(0.30, 0.42), r.uniform(0.35, 1.0)))

        flock.extend(heroes)
        flock.sort(key=lambda b: b.depth)
        return flock

    def _build_glints(self) -> list[tuple[float, float, float, float, float, bool, float]]:
        r = self._rng
        out = []
        for i in range(CONFIG["silver_glints"]):
            if i < CONFIG["silver_glints"] * 0.52:
                gx, gy = heart_point_arc(r.random(), r.uniform(0.94, 1.05))
            else:
                gx, gy = CX, CY
                for _ in range(50):
                    rx, ry = CX + r.uniform(-350, 350), r.uniform(130, 890)
                    if point_in_heart(rx, ry):
                        gx, gy = rx, ry
                        break
            out.append((gx, gy, r.uniform(5, 16), r.uniform(0, math.tau), r.uniform(1.6, 4.4), r.random() > 0.36, r.uniform(0, 1.4)))
        return out

    def _build_motes(self) -> list[tuple[float, float, float, float, float, float, float, bool]]:
        r = self._rng
        out = []
        for _ in range(3000):
            if len(out) >= CONFIG["floating_motes"]:
                break
            rx, ry = CX + r.uniform(-380, 380), r.uniform(110, 910)
            if not point_in_heart(rx, ry) and r.random() > 0.25:
                continue
            out.append((rx, ry, r.uniform(1.0, 3.4), -r.uniform(6, 22), r.uniform(6, 20), r.uniform(0, math.tau), r.uniform(1.2, 3.4), r.random() > 0.42))
        return out

    def _draw_star_glint(self, g: QPainter, x: float, y: float, sz: float, alpha: float, silver: bool) -> None:
        if alpha <= 0.02 or sz <= 0.5:
            return
        g.save()
        g.translate(x, y)
        g.setOpacity(alpha)

        halo = QRadialGradient(0.0, 0.0, sz * 1.9)
        if silver:
            halo.setColorAt(0.0, QColor(255, 255, 255, 242))
            halo.setColorAt(0.35, QColor(208, 232, 255, 140))
            halo.setColorAt(1.0, QColor(120, 190, 255, 0))
        else:
            halo.setColorAt(0.0, QColor(210, 250, 255, 242))
            halo.setColorAt(0.35, QColor(48, 196, 255, 158))
            halo.setColorAt(1.0, QColor(0, 102, 255, 0))
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(halo)
        g.drawEllipse(QPointF(0.0, 0.0), sz * 1.9, sz * 1.9)

        arm, w = sz * 1.35, sz * 0.18
        sp = QPainterPath()
        sp.moveTo(0, -arm)
        sp.quadTo(w, -w, arm, 0)
        sp.quadTo(w, w, 0, arm)
        sp.quadTo(-w, w, -arm, 0)
        sp.quadTo(-w, -w, 0, -arm)
        sp.closeSubpath()
        g.setBrush(QColor("#f5faff" if silver else "#a8f4ff"))
        g.drawPath(sp)
        g.restore()

    def _draw_final_heart_light(self, g: QPainter, t: float) -> None:
        ignite_p = _smoothstep(CONFIG["ignite_at"], CONFIG["ignite_at"] + 2.6, t)
        if ignite_p <= 0.005:
            return
        pulse = 0.90 + 0.10 * math.sin((t - CONFIG["ignite_at"]) * 1.8)
        k = ignite_p * pulse

        wave_age = t - CONFIG["ignite_at"]
        if 0.0 < wave_age < 2.8:
            wp = _ease_out_cubic(wave_age / 2.4)
            wa = int(140 * math.sin((wave_age / 2.8) * math.pi))
            g.save()
            g.translate(CX, CY)
            sc = 0.35 + wp * 0.95
            g.scale(sc, sc)
            g.translate(-CX, -CY)
            g.setBrush(Qt.BrushStyle.NoBrush)
            g.setPen(QPen(QColor(175, 236, 255, wa), 10.0 * (1.0 - wp * 0.65)))
            g.drawPath(self._heart_path)
            g.restore()

        # Layered blue & silver luminous outline
        g.save()
        g.setBrush(Qt.BrushStyle.NoBrush)
        for lw, col in (
            (32.0, QColor(14, 130, 255, int(36 * k))),
            (18.0, QColor(44, 178, 255, int(68 * k))),
            (8.0, QColor(115, 218, 255, int(98 * k))),
            (2.6, QColor(220, 242, 255, int(145 * k))),
        ):
            g.setPen(QPen(col, lw, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            g.drawPath(self._heart_path)
        g.restore()

        # Volumetric blue interior glow
        g.save()
        g.setClipPath(self._heart_path)
        grad = QRadialGradient(CX, CY + 10.0, 410.0)
        grad.setColorAt(0.0, QColor(90, 204, 255, int(92 * k)))
        grad.setColorAt(0.55, QColor(12, 114, 255, int(86 * k)))
        grad.setColorAt(1.0, QColor(0, 48, 190, int(56 * k)))
        g.fillRect(0, 0, int(LOGICAL), int(LOGICAL), grad)
        g.restore()

    def _draw_butterfly(self, g: QPainter, x: float, y: float, sz: float, tilt_deg: float, wing_cos: float, variant: int, alpha: float) -> None:
        if alpha <= 0.015:
            return
        sprite = self._wings[variant]
        g.save()
        g.translate(x, y)
        g.rotate(tilt_deg)
        g.scale(sz, sz)
        g.setOpacity(alpha)

        g.save()
        g.scale(wing_cos, 1.0)
        g.drawImage(QPointF(-WING_OX, -WING_OY), sprite)
        g.restore()

        g.save()
        g.scale(-wing_cos, 1.0)
        g.drawImage(QPointF(-WING_OX, -WING_OY), sprite)
        g.restore()

        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(QColor("#040d22"))
        g.drawEllipse(QPointF(0, -10), 4.2, 12.5)
        g.drawEllipse(QPointF(0, 14), 3.1, 17.0)
        g.setBrush(QColor(210, 244, 255, 184))
        g.drawEllipse(QPointF(0, -12), 1.8, 6.0)

        apen = QPen(QColor(195, 238, 255, 190), 1.6)
        apen.setCapStyle(Qt.PenCapStyle.RoundCap)
        g.setBrush(Qt.BrushStyle.NoBrush)
        g.setPen(apen)
        ap = QPainterPath()
        ap.moveTo(-2, -21)
        ap.quadTo(-10, -37, -16, -43)
        ap.moveTo(2, -21)
        ap.quadTo(10, -37, 16, -43)
        g.drawPath(ap)
        g.restore()

    def _apply_glow(self, canvas: QImage, t: float) -> None:
        if not self._show_glow:
            return
        w, h = canvas.width(), canvas.height()
        ignite_boost = _smoothstep(CONFIG["ignite_at"], CONFIG["ignite_at"] + 2.2, t)
        strength = CONFIG["glow_strength"] * (0.38 + 0.62 * ignite_boost)

        ptr = canvas.constBits()
        ptr.setsize(canvas.sizeInBytes())
        bgra = np.frombuffer(ptr, dtype=np.uint8).reshape((h, canvas.bytesPerLine() // 4, 4))[:, :w, :]
        sub_rgb = bgra[::4, ::4, 2::-1]
        bh, bw, _ = sub_rgb.shape
        rgb = sub_rgb.astype(np.float32) * (1.0 / 255.0)
        luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
        mask = np.clip((luma - 0.18) / 0.65, 0.0, 1.0) ** 1.35
        bright = np.clip(rgb * mask[:, :, None] * 255.0, 0, 255).astype(np.uint8)
        blurred = np.asarray(Image.fromarray(bright, "RGB").filter(ImageFilter.GaussianBlur(radius=5.0)), dtype=np.float32)
        out = np.clip(blurred * strength, 0, 255).astype(np.uint8)
        bgra_out = np.empty((bh, bw, 4), dtype=np.uint8)
        bgra_out[:, :, 0] = out[:, :, 2]
        bgra_out[:, :, 1] = out[:, :, 1]
        bgra_out[:, :, 2] = out[:, :, 0]
        bgra_out[:, :, 3] = 255
        raw = bgra_out.tobytes()
        glow_img = QImage(raw, bw, bh, bw * 4, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(canvas)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        p.drawImage(QRectF(0.0, 0.0, float(w), float(h)), glow_img)
        p.end()

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, now - self._last_tick)
        self._last_tick = now
        self._zoom += (self._target_zoom - self._zoom) * min(1.0, dt * 6.5)

        if not self._paused:
            self._elapsed += dt * CONFIG["speed"]
            d_pos = math.exp(-dt * 2.5)
            d_dist = math.exp(-dt * 1.8)
            for b in self._flock:
                b.push_x *= d_pos
                b.push_y *= d_pos
                b.disturb *= d_dist
            for sp in self._tap_sparks:
                sp[5] += dt
                sp[0] += sp[2] * dt
                sp[1] += sp[3] * dt
            self._tap_sparks = [sp for sp in self._tap_sparks if sp[5] < sp[6]]
        self.update()

    def render_frame(self, w: int, h: int, t: float) -> QImage:
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(QColor(0, 0, 0))

        # Encuadre centrado en el centroide visual del corazón (sin franja negra arriba)
        scale = min(w / 860.0, h / 860.0) * self._zoom
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        p.save()
        p.translate(w * 0.5, h * 0.5)
        p.scale(scale, scale)
        p.translate(-CX, -515.0)

        # 1) Final heart blue light (only after butterflies perch)
        self._draw_final_heart_light(p, t)

        # 2) Butterflies flying in organically and perching softly
        for b in self._flock:
            if t < b.launch_at:
                continue
            raw_u = _clamp((t - b.launch_at) / b.flight_dur)
            landed = raw_u >= 1.0
            if not landed:
                prog = _ease_out_cubic(raw_u)
                x = _eval_cubic(b.sx, b.c1x, b.c2x, b.tx, prog)
                y = _eval_cubic(b.sy, b.c1y, b.c2y, b.ty, prog)
                vx = _eval_cubic_d(b.sx, b.c1x, b.c2x, b.tx, prog)
                vy = _eval_cubic_d(b.sy, b.c1y, b.c2y, b.ty, prog)
                fly_deg = math.degrees(math.atan2(vy, vx) + math.pi * 0.5)
                settle_w = _smoothstep(0.76, 1.0, raw_u)
                tilt = _lerp(fly_deg, b.perch_tilt_deg, settle_w)
            else:
                x = b.tx + b.push_x
                y = b.ty + b.push_y
                tilt = b.perch_tilt_deg + math.sin(t * 0.9 + b.flap_phase) * 2.8

            act = 1.0 if not landed else b.disturb
            fspd = _lerp(b.perch_flap, b.fly_flap, act)
            min_w = _lerp(0.56, 0.16, act)
            w_cos = min_w + (1.0 - min_w) * abs(math.cos(t * fspd + b.flap_phase))
            alpha = _smoothstep(0.0, 0.14, raw_u) * (0.72 + 0.28 * b.depth)
            self._draw_butterfly(p, x, y, b.size, tilt, w_cos, b.variant, alpha)

        # 3) Blue & silver sparkles + floating motes after ignition
        ignite_p = _smoothstep(CONFIG["ignite_at"] + 0.25, CONFIG["ignite_at"] + 2.4, t)
        if ignite_p > 0.005:
            p.setPen(Qt.PenStyle.NoPen)
            for mx0, my0, rad, vy, damp, ph, spd, silver in self._motes:
                y_off = ((t - CONFIG["ignite_at"]) * vy) % 240.0
                mx = mx0 + math.sin(t * spd + ph) * damp
                my = my0 + y_off
                tw = 0.35 + 0.65 * math.sin(t * spd * 1.4 + ph)
                a = int(215 * ignite_p * tw)
                p.setBrush(QColor(232, 244, 255, a) if silver else QColor(74, 208, 255, a))
                p.drawEllipse(QPointF(mx, my), rad, rad)

            for gx, gy, sz, ph, spd, silver, delay in self._glints:
                lp = _smoothstep(CONFIG["ignite_at"] + delay, CONFIG["ignite_at"] + delay + 1.2, t)
                if lp <= 0.01:
                    continue
                tw = (0.5 + 0.5 * math.sin(t * spd + ph)) ** 2.4
                self._draw_star_glint(p, gx, gy, sz * (0.65 + 0.5 * tw), lp * tw * 0.96, silver)

        # 4) Click sparkles
        for sx, sy, _, _, sz, age, life, silver in self._tap_sparks:
            a = 1.0 - age / life
            self._draw_star_glint(p, sx, sy, sz * (0.4 + 0.6 * a), a, silver)

        p.restore()
        p.end()

        self._apply_glow(img, t)
        return img

    def paintEvent(self, _event) -> None:  # noqa: N802
        frame = self.render_frame(max(1, self.width()), max(1, self.height()), self._elapsed)
        p = QPainter(self)
        p.drawImage(0, 0, frame)
        p.end()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self.close()
        elif k == Qt.Key.Key_Space:
            self._paused = not self._paused
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_G:
            self._show_glow = not self._show_glow
        elif k == Qt.Key.Key_Z:
            self._target_zoom = 1.0 if self._target_zoom > 1.3 else 2.15
        elif k == Qt.Key.Key_R:
            self._elapsed = 0.0
            self._paused = False
            self._last_tick = time.perf_counter()
            for b in self._flock:
                b.push_x = b.push_y = b.disturb = 0.0

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        delta = event.angleDelta().y()
        self._target_zoom = _clamp(self._target_zoom + delta * 0.0015, 0.85, 2.5)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        sc = min(self.width() / 860.0, self.height() / 860.0) * self._zoom
        sx = (event.position().x() - self.width() * 0.5) / sc + CX
        sy = (event.position().y() - self.height() * 0.5) / sc + 515.0

        if CONFIG["interactive_scatter"]:
            for b in self._flock:
                dx, dy = b.tx - sx, b.ty - sy
                d = math.hypot(dx, dy)
                if 1.0 < d < 155.0:
                    f = 1.0 - d / 155.0
                    b.push_x += (dx / d) * f * 58.0
                    b.push_y += (dy / d) * f * 58.0
                    b.disturb = min(1.0, b.disturb + f * 1.1)

        for _ in range(16):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(28, 118)
            self._tap_sparks.append([
                sx, sy, math.cos(ang) * spd, math.sin(ang) * spd - 14.0,
                random.uniform(3.5, 9.0), 0.0, random.uniform(0.75, 1.4), random.random() > 0.4,
            ])


def main() -> None:
    app = QApplication(sys.argv)
    w = CorazonMariposasWidget()
    snap = os.environ.get("LOVE_SNAPSHOT", "").strip()
    if snap and ":" in snap:
        t_s, out = snap.split(":", 1)
        frame = w.render_frame(820, 820, float(t_s))
        frame.save(out.strip())
        return
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
