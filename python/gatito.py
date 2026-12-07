"""Gatito Navideño — Escena ASCII con nieve en todo el fondo (PyQt6 + NumPy).

Controles:
    Mover mouse -> los ojos y la cabeza siguen suavemente el cursor
    Click       -> corazoncitos rosados flotando
    Espacio     -> pausar / reanudar
    R           -> repetir animación
    Esc         -> salir
"""

from __future__ import annotations

import math
import os
import random
import sys
import time

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QFont,
    QImage,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import QApplication, QWidget

# ---------------------------------------------------------------------------
# Configuración personalizable
# ---------------------------------------------------------------------------

CONFIG = {
    "cols": 112,
    "rows": 66,
    "ramp": " .,:;-=+*#%@",
    "greeting_line1": "Merry",
    "greeting_line2": "Christmas",
    "greeting_appear_at": 8.4,
    "speed": 1.0,
    "window_snowflakes": 42,
    "bg_snowflakes": 145,
    "fg_snowflakes": 26,
    "snowy_ground": True,
    "interactive_look": True,
}

COLS = CONFIG["cols"]
ROWS = CONFIG["rows"]
RAMP = CONFIG["ramp"]
RAMP_LEN = len(RAMP) - 1

CAT_OUTLINE = [
    (37, 58), (32, 54), (30, 47), (32, 39), (35, 34),
    (33, 27), (34, 18), (41, 22), (47, 21), (53, 22),
    (60, 18), (61, 27), (59, 34), (62, 39), (64, 47),
    (63, 55), (70, 56), (75, 52), (74, 47), (68, 49),
    (62, 58), (50, 59), (37, 58),
]

BULB_COLORS = [
    (255, 72, 72),
    (72, 238, 122),
    (255, 215, 74),
    (82, 188, 255),
    (255, 118, 210),
]

CAT_LIGHTS = [
    (35, 40, 0, 0.2), (42, 42, 2, 1.1), (50, 43, 1, 2.0), (58, 41, 3, 2.9),
    (63, 46, 0, 3.7), (57, 50, 2, 4.5), (48, 52, 4, 5.2), (38, 51, 1, 0.7),
    (31, 54, 2, 1.8), (41, 57, 0, 2.5), (54, 58, 1, 3.4), (66, 56, 0, 4.1),
    (73, 52, 2, 5.0),
]

TREE_CX = 91.0
TREE_TOP_Y = 12.0
TREE_BOT_Y = 55.0


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _ease_in_out_cubic(t: float) -> float:
    u = _clamp(t)
    return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def _smoothstep(e0: float, e1: float, x: float) -> float:
    u = _clamp((x - e0) / (e1 - e0))
    return u * u * (3.0 - 2.0 * u)


class GatitoAsciiWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Gatito Navideño — ASCII Lights")
        self.setStyleSheet("background-color: #02050c;")
        self.setMouseTracking(True)

        screen = QApplication.primaryScreen()
        natural_aspect = (COLS * 0.62) / ROWS
        if screen:
            avail = screen.availableGeometry()
            h = min(740, int(avail.height() * 0.80))
            w = int(round(h * natural_aspect))
            self.resize(w, h)
            self.move(avail.x() + (avail.width() - w) // 2, avail.y() + (avail.height() - h) // 2)
        else:
            self.resize(int(round(740 * natural_aspect)), 740)

        self._src = QImage(COLS, ROWS, QImage.Format.Format_RGBA8888)
        rng = random.Random(1225)

        self._tree_lights = []
        for i in range(34):
            frac = (i + 0.5) / 34.0
            y = TREE_TOP_Y + 4.0 + frac * (TREE_BOT_Y - TREE_TOP_Y - 6.0)
            hw = 1.5 + frac * 14.5
            x = TREE_CX + rng.uniform(-1.0, 1.0) * hw * 0.86
            self._tree_lights.append((x, y, i % len(BULB_COLORS), rng.uniform(0, math.tau), rng.uniform(2.2, 4.6)))

        self._win_snow = [
            (rng.uniform(6, 30), rng.uniform(8, 37), rng.uniform(-0.8, 0.8), rng.uniform(3.2, 7.7), rng.uniform(0, math.tau))
            for _ in range(CONFIG["window_snowflakes"])
        ]

        snow_chars = [".", "·", "*", "+", "❄", "°"]
        self._bg_snow = []
        for _ in range(CONFIG["bg_snowflakes"]):
            d = rng.random()
            ch = rng.choice(snow_chars) if d > 0.72 else ("*" if d > 0.35 else "·")
            self._bg_snow.append((
                rng.random(), rng.random(),
                0.032 + d * 0.068, -0.008 + rng.random() * 0.022,
                0.008 + d * 0.014, 0.7 + rng.random() * 1.3,
                rng.uniform(0, math.tau), 0.22 + d * 0.52, 0.72 + d * 0.55, ch,
            ))

        self._fg_snow = [
            (
                rng.random(), rng.random(),
                0.075 + rng.random() * 0.055, -0.012 + rng.random() * 0.028,
                0.016 + rng.random() * 0.016, 0.8 + rng.random() * 1.1,
                rng.uniform(0, math.tau), 0.25 + rng.random() * 0.32,
                "*" if rng.random() > 0.45 else "·",
            )
            for _ in range(CONFIG["fg_snowflakes"])
        ]

        self._auto_hearts = [(-6.0, 0.0, 1.05), (3.0, 0.7, 0.90), (-1.0, 1.5, 1.15), (7.0, 2.3, 0.85)]
        self._user_hearts: list[list[float]] = []

        self._ptr_nx = 0.0
        self._ptr_ny = 0.0
        self._ptr_sx = 0.0
        self._ptr_sy = 0.0
        self._elapsed = 0.0
        self._paused = False
        self._last_tick = time.perf_counter()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    # ---- Offscreen 112x66 Scene Painting ----------------------------------

    def _draw_snowy_ground(self, g: QPainter, t: float) -> None:
        if not CONFIG["snowy_ground"]:
            return
        vis = _smoothstep(1.3, 2.8, t)
        if vis <= 0.01:
            return
        g.save()
        g.setOpacity(vis * 0.88)
        grad = QLinearGradient(0.0, ROWS - 11.0, 0.0, float(ROWS))
        grad.setColorAt(0.0, QColor("#7b96ba"))
        grad.setColorAt(0.45, QColor("#a9c2e0"))
        grad.setColorAt(1.0, QColor("#dcebff"))
        path = QPainterPath()
        path.moveTo(0.0, float(ROWS))
        path.lineTo(0.0, ROWS - 6.5)
        path.cubicTo(COLS * 0.22, ROWS - 10.5, COLS * 0.44, ROWS - 5.5, COLS * 0.65, ROWS - 8.5)
        path.cubicTo(COLS * 0.80, ROWS - 10.8, COLS * 0.92, ROWS - 7.5, float(COLS), ROWS - 6.0)
        path.lineTo(float(COLS), float(ROWS))
        path.closeSubpath()
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(grad)
        g.drawPath(path)
        g.restore()

    def _draw_window(self, g: QPainter, t: float) -> None:
        vis = _smoothstep(1.8, 3.2, t)
        if vis <= 0.01:
            return
        wx, wy, ww, wh = 5.0, 7.0, 25.0, 31.0
        g.save()
        g.setOpacity(vis)

        sky = QLinearGradient(wx, wy, wx, wy + wh)
        sky.setColorAt(0.0, QColor("#101b3d"))
        sky.setColorAt(0.65, QColor("#192a54"))
        sky.setColorAt(1.0, QColor("#243b68"))
        g.fillRect(QRectF(wx, wy, ww, wh), sky)

        moon = QRadialGradient(wx + 19.0, wy + 7.0, 5.5)
        moon.setColorAt(0.0, QColor(255, 250, 224, 255))
        moon.setColorAt(0.45, QColor(210, 226, 255, 165))
        moon.setColorAt(1.0, QColor(0, 0, 0, 0))
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(moon)
        g.drawEllipse(QPointF(wx + 19.0, wy + 7.0), 5.5, 5.5)

        g.save()
        g.setClipRect(QRectF(wx + 1.0, wy + 1.0, ww - 2.0, wh - 2.0))
        g.setBrush(QColor("#e6f2ff"))
        for fx, fy, vx, vy, ph in self._win_snow:
            sy = wy + ((fy - wy + t * vy) % wh)
            sx = wx + ((fx - wx + t * vx + math.sin(t * 1.8 + ph) * 1.4) % ww)
            g.fillRect(QRectF(sx, sy, 1.1, 1.1), QColor("#e6f2ff"))
        g.fillRect(QRectF(wx + 1.0, wy + wh - 3.0, ww - 2.0, 2.5), QColor("#cddff5"))
        g.restore()

        g.setBrush(Qt.BrushStyle.NoBrush)
        g.setPen(QPen(QColor("#6c7a96"), 1.6))
        g.drawRect(QRectF(wx, wy, ww, wh))
        g.drawLine(QPointF(wx + ww * 0.5, wy), QPointF(wx + ww * 0.5, wy + wh))
        g.drawLine(QPointF(wx, wy + wh * 0.52), QPointF(wx + ww, wy + wh * 0.52))
        g.fillRect(QRectF(wx - 1.5, wy + wh, ww + 3.0, 2.0), QColor("#8896b0"))
        g.restore()

    def _draw_tree(self, g: QPainter, t: float) -> None:
        vis = _smoothstep(1.3, 2.9, t)
        if vis <= 0.01:
            return
        g.save()
        g.setOpacity(vis)

        g.fillRect(QRectF(TREE_CX - 2.2, TREE_BOT_Y - 1.0, 4.4, 6.0), QColor("#5c3820"))

        tiers = [
            (TREE_TOP_Y + 2.0, TREE_TOP_Y + 14.0, 6.5),
            (TREE_TOP_Y + 10.0, TREE_TOP_Y + 24.0, 10.5),
            (TREE_TOP_Y + 19.0, TREE_TOP_Y + 35.0, 13.8),
            (TREE_TOP_Y + 29.0, TREE_BOT_Y, 16.8),
        ]
        g.setPen(Qt.PenStyle.NoPen)
        for y0, y1, hw in tiers:
            tg = QLinearGradient(TREE_CX - hw, y0, TREE_CX + hw, y1)
            tg.setColorAt(0.0, QColor("#194d26"))
            tg.setColorAt(0.5, QColor("#2b753a"))
            tg.setColorAt(1.0, QColor("#143b1e"))
            tri = QPainterPath()
            tri.moveTo(TREE_CX, y0)
            tri.lineTo(TREE_CX - hw, y1)
            tri.lineTo(TREE_CX + hw, y1)
            tri.closeSubpath()
            g.setBrush(tg)
            g.drawPath(tri)

        g.setBrush(Qt.BrushStyle.NoBrush)
        g.setPen(QPen(QColor(255, 212, 102, 140), 1.1))
        for i in range(4):
            yl = TREE_TOP_Y + 11.0 + i * 10.0
            span = 4.0 + i * 3.4
            gp = QPainterPath()
            gp.moveTo(TREE_CX - span, yl)
            gp.quadTo(TREE_CX, yl + 3.2, TREE_CX + span, yl + 1.5)
            g.drawPath(gp)

        g.setPen(Qt.PenStyle.NoPen)
        for lx, ly, ci, ph, spd in self._tree_lights:
            tw = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * spd + ph))
            r, gr, b = BULB_COLORS[ci]
            lg = QRadialGradient(lx, ly, 2.4)
            lg.setColorAt(0.0, QColor(r, gr, b, int(255 * tw)))
            lg.setColorAt(0.5, QColor(r, gr, b, int(115 * tw)))
            lg.setColorAt(1.0, QColor(0, 0, 0, 0))
            g.setBrush(lg)
            g.drawEllipse(QPointF(lx, ly), 2.4, 2.4)

        sp = 0.85 + 0.15 * math.sin(t * 3.6)
        sg = QRadialGradient(TREE_CX, TREE_TOP_Y, 6.2 * sp)
        sg.setColorAt(0.0, QColor(255, 252, 210, 255))
        sg.setColorAt(0.4, QColor(255, 206, 66, 210))
        sg.setColorAt(1.0, QColor(255, 160, 20, 0))
        g.setBrush(sg)
        g.drawEllipse(QPointF(TREE_CX, TREE_TOP_Y), 6.2 * sp, 6.2 * sp)

        # Wrapped gifts
        g.fillRect(QRectF(TREE_CX - 11.0, TREE_BOT_Y + 1.0, 7.0, 5.0), QColor("#c9323e"))
        g.fillRect(QRectF(TREE_CX - 8.0, TREE_BOT_Y + 1.0, 1.3, 5.0), QColor("#ffd25a"))
        g.fillRect(QRectF(TREE_CX + 4.0, TREE_BOT_Y + 2.0, 7.0, 4.0), QColor("#2d7dd2"))
        g.fillRect(QRectF(TREE_CX + 7.0, TREE_BOT_Y + 2.0, 1.3, 4.0), QColor("#ff6b81"))
        g.restore()

    def _draw_cat(self, g: QPainter, t: float) -> None:
        fill_p = _smoothstep(1.2, 2.5, t)
        if fill_p <= 0.01:
            return
        cx, body_y = 47.0, 47.0
        breathe = math.sin(t * 2.1) * 0.45
        tilt_deg = math.degrees(
            math.sin(_clamp((t - 6.6) / 2.8) * math.pi) * 0.14
            + math.sin(t * 0.9) * 0.03
            + (self._ptr_sx * 0.06 if CONFIG["interactive_look"] else 0.0)
        )

        g.save()
        g.setOpacity(fill_p)

        # Tail
        tail_wag = math.sin(t * 2.4) * 2.2
        tail = QPainterPath()
        tail.moveTo(cx + 12.0, body_y + 9.0)
        tail.cubicTo(
            cx + 22.0, body_y + 12.0,
            cx + 28.0 + tail_wag * 0.5, body_y + 6.0 + tail_wag * 0.4,
            cx + 25.0 + tail_wag, body_y + 1.0 + tail_wag * 0.3,
        )
        tpen = QPen(QColor("#adb6c2"), 3.4)
        tpen.setCapStyle(Qt.PenCapStyle.RoundCap)
        g.setBrush(Qt.BrushStyle.NoBrush)
        g.setPen(tpen)
        g.drawPath(tail)

        # Body
        bg = QRadialGradient(cx, body_y - 2.0, 18.0)
        bg.setColorAt(0.0, QColor("#eef2f7"))
        bg.setColorAt(0.55, QColor("#b7c0cc"))
        bg.setColorAt(1.0, QColor("#687282"))
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(bg)
        g.drawEllipse(QPointF(cx, body_y + breathe * 0.4), 15.2, 13.5)

        g.setBrush(QColor("#f4f6fa"))
        g.drawEllipse(QPointF(cx, body_y + 1.5), 7.6, 8.8)

        # Body tabby stripes
        g.setPen(QPen(QColor("#565e6d"), 1.3))
        for side in (-1.0, 1.0):
            for k in range(3):
                ry = body_y - 2.0 + k * 4.2
                sp = QPainterPath()
                sp.moveTo(cx + side * 14.0, ry)
                sp.quadTo(cx + side * 10.0, ry + 1.2, cx + side * 8.0, ry + 0.5)
                g.drawPath(sp)

        # Paws
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(QColor("#eef2f8"))
        g.drawEllipse(QPointF(cx - 5.2, body_y + 11.2), 4.2, 2.8)
        g.drawEllipse(QPointF(cx + 5.2, body_y + 11.2), 4.2, 2.8)

        # Head
        g.save()
        g.translate(cx, 29.0 + breathe * 0.5)
        g.rotate(tilt_deg)

        ear_twitch = 8.0 if math.sin(t * 3.1) > 0.92 else 0.0
        for side in (-1.0, 1.0):
            g.save()
            g.translate(side * 9.5, -8.5)
            g.rotate(side * 12.6 + (ear_twitch if side > 0 else 0.0))
            ep = QPainterPath()
            ep.moveTo(-4.8, 3.5)
            ep.lineTo(0.0, -7.2)
            ep.lineTo(4.8, 3.5)
            ep.closeSubpath()
            g.setBrush(QColor("#9aa4b2"))
            g.drawPath(ep)
            ip = QPainterPath()
            ip.moveTo(-2.5, 2.2)
            ip.lineTo(0.0, -4.2)
            ip.lineTo(2.5, 2.2)
            ip.closeSubpath()
            g.setBrush(QColor("#e6a8b8"))
            g.drawPath(ip)
            g.restore()

        hg = QRadialGradient(0.0, -1.0, 15.5)
        hg.setColorAt(0.0, QColor("#edf1f7"))
        hg.setColorAt(0.62, QColor("#aeb7c4"))
        hg.setColorAt(1.0, QColor("#667080"))
        g.setBrush(hg)
        g.drawEllipse(QPointF(0.0, 0.0), 14.2, 11.5)

        g.setBrush(QColor("#f2f5fa"))
        g.drawEllipse(QPointF(0.0, 4.4), 7.2, 4.8)

        # Forehead & cheek tabby stripes
        spen = QPen(QColor("#48505e"), 1.25)
        spen.setCapStyle(Qt.PenCapStyle.RoundCap)
        g.setPen(spen)
        g.drawLine(QPointF(-3.2, -10.2), QPointF(-2.4, -6.2))
        g.drawLine(QPointF(0.0, -10.8), QPointF(0.0, -5.8))
        g.drawLine(QPointF(3.2, -10.2), QPointF(2.4, -6.2))
        for side in (-1.0, 1.0):
            g.drawLine(QPointF(side * 13.5, 0.5), QPointF(side * 9.5, 1.5))
            g.drawLine(QPointF(side * 13.0, 3.4), QPointF(side * 9.2, 3.6))

        # Eyes
        wake_p = _smoothstep(3.3, 4.1, t)
        blink_cycle = (t - 4.5) % 3.8
        is_blink = t > 4.5 and 3.55 < blink_cycle < 3.74
        happy = 9.4 < t < 10.6
        eye_open = wake_p * (0.1 if is_blink else 1.0)
        look_x = (self._ptr_sx * 1.15 if CONFIG["interactive_look"] else 0.0) + math.sin(t * 0.7) * 0.65
        look_y = self._ptr_sy * 0.65 if CONFIG["interactive_look"] else 0.0

        for side in (-1.0, 1.0):
            ex, ey = side * 5.2, -0.2
            if happy:
                g.setBrush(Qt.BrushStyle.NoBrush)
                g.setPen(QPen(QColor("#1c222b"), 1.6))
                g.drawArc(QRectF(ex - 3.1, ey - 1.9, 6.2, 6.2), 25 * 16, 130 * 16)
            elif eye_open < 0.25:
                g.setBrush(Qt.BrushStyle.NoBrush)
                g.setPen(QPen(QColor("#222933"), 1.5))
                g.drawArc(QRectF(ex - 3.0, ey - 3.6, 6.0, 6.0), -145 * 16, 110 * 16)
            else:
                er_y = 3.6 * eye_open
                g.setPen(Qt.PenStyle.NoPen)
                g.setBrush(QColor("#10161c"))
                g.drawEllipse(QPointF(ex, ey), 3.7, er_y + 0.4)
                ig = QRadialGradient(ex, ey + 0.8, 3.4)
                ig.setColorAt(0.0, QColor("#7dff9a"))
                ig.setColorAt(0.65, QColor("#28c85a"))
                ig.setColorAt(1.0, QColor("#0f5e2c"))
                g.setBrush(ig)
                g.drawEllipse(QPointF(ex, ey), 3.3, er_y)
                g.setBrush(QColor("#080c10"))
                g.drawEllipse(QPointF(ex + look_x, ey + look_y), 1.85, er_y * 0.72)
                g.setBrush(QColor("#ffffff"))
                g.drawEllipse(QPointF(ex - 1.1 + look_x * 0.3, ey - 1.2 * eye_open), 1.05, 1.05)

        # Nose & mouth
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(QColor("#ff859d"))
        nose = QPainterPath()
        nose.moveTo(-1.5, 3.3)
        nose.lineTo(1.5, 3.3)
        nose.lineTo(0.0, 4.9)
        nose.closeSubpath()
        g.drawPath(nose)
        g.setBrush(Qt.BrushStyle.NoBrush)
        g.setPen(QPen(QColor("#3f4654"), 1.0))
        g.drawArc(QRectF(-2.8, 4.0, 2.8, 2.8), -160 * 16, 140 * 16)
        g.drawArc(QRectF(0.0, 4.0, 2.8, 2.8), -160 * 16, 140 * 16)
        g.restore()  # end head

        # Red bow
        bow_y = 39.2 + breathe * 0.4
        bow = QPainterPath()
        bow.moveTo(cx, bow_y)
        bow.lineTo(cx - 6.2, bow_y - 2.6)
        bow.lineTo(cx - 5.6, bow_y + 2.6)
        bow.closeSubpath()
        bow.moveTo(cx, bow_y)
        bow.lineTo(cx + 6.2, bow_y - 2.6)
        bow.lineTo(cx + 5.6, bow_y + 2.6)
        bow.closeSubpath()
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(QColor("#e62434"))
        g.drawPath(bow)
        g.setBrush(QColor("#ff5c6a"))
        g.drawEllipse(QPointF(cx, bow_y), 1.9, 1.9)

        # String fairy lights around cat
        lights_p = _smoothstep(1.6, 2.8, t)
        if lights_p > 0.02:
            g.save()
            g.setOpacity(fill_p * lights_p)
            wire = QPainterPath()
            for i, (bx, by, _, _) in enumerate(CAT_LIGHTS):
                if i == 0:
                    wire.moveTo(bx, by)
                else:
                    wire.lineTo(bx, by)
            g.setBrush(Qt.BrushStyle.NoBrush)
            g.setPen(QPen(QColor(85, 110, 95, 215), 0.9))
            g.drawPath(wire)
            g.setPen(Qt.PenStyle.NoPen)
            for bx, by, ci, ph in CAT_LIGHTS:
                tw = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 3.4 + ph))
                r, gr, bl = BULB_COLORS[ci]
                bg2 = QRadialGradient(bx, by, 3.2)
                bg2.setColorAt(0.0, QColor(r, gr, bl, int(255 * tw)))
                bg2.setColorAt(0.45, QColor(r, gr, bl, int(128 * tw)))
                bg2.setColorAt(1.0, QColor(0, 0, 0, 0))
                g.setBrush(bg2)
                g.drawEllipse(QPointF(bx, by), 3.2, 3.2)
            g.restore()

        g.restore()

    def _draw_intro_trace(self, g: QPainter, t: float) -> None:
        fade = 1.0 - _smoothstep(1.85, 2.6, t)
        if fade <= 0.01:
            return
        prog = _ease_in_out_cubic(t / 1.75)
        segs = len(CAT_OUTLINE) - 1
        f_idx = prog * segs
        whole = int(f_idx)
        frac = f_idx - whole

        g.save()
        g.setOpacity(fade)
        path = QPainterPath()
        path.moveTo(*CAT_OUTLINE[0])
        for i in range(1, min(whole + 1, len(CAT_OUTLINE))):
            path.lineTo(*CAT_OUTLINE[i])
        tip_x, tip_y = CAT_OUTLINE[-1]
        if whole < segs:
            x0, y0 = CAT_OUTLINE[whole]
            x1, y1 = CAT_OUTLINE[whole + 1]
            tip_x = x0 + (x1 - x0) * frac
            tip_y = y0 + (y1 - y0) * frac
            path.lineTo(tip_x, tip_y)

        pen = QPen(QColor("#d8e6ff"), 1.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        g.setBrush(Qt.BrushStyle.NoBrush)
        g.setPen(pen)
        g.drawPath(path)

        cg = QRadialGradient(tip_x, tip_y, 7.5)
        cg.setColorAt(0.0, QColor(255, 252, 232, 255))
        cg.setColorAt(0.4, QColor(255, 214, 128, 215))
        cg.setColorAt(1.0, QColor(255, 160, 60, 0))
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(cg)
        g.drawEllipse(QPointF(tip_x, tip_y), 7.5, 7.5)
        g.restore()

    def _draw_hearts(self, g: QPainter, t: float) -> None:
        def paint_heart(hx: float, hy: float, sz: float, alpha: float) -> None:
            if alpha <= 0.02:
                return
            g.save()
            g.translate(hx, hy)
            g.scale(sz, sz)
            g.setOpacity(alpha)
            hp = QPainterPath()
            hp.moveTo(0.0, 1.9)
            hp.cubicTo(-2.6, 0.1, -2.8, -2.0, -1.2, -2.0)
            hp.cubicTo(-0.3, -2.0, 0.0, -1.0, 0.0, -0.7)
            hp.cubicTo(0.0, -1.0, 0.3, -2.0, 1.2, -2.0)
            hp.cubicTo(2.8, -2.0, 2.6, 0.1, 0.0, 1.9)
            g.setPen(Qt.PenStyle.NoPen)
            g.setBrush(QColor("#ff6fa5"))
            g.drawPath(hp)
            g.restore()

        if t >= 6.4:
            for ox, delay, sz in self._auto_hearts:
                if t - 6.4 < delay:
                    continue
                cycle = (t - 6.4 - delay) % 3.6
                p = cycle / 3.6
                hx = 47.0 + ox + math.sin(t * 2.2 + delay * 3.0) * 1.8
                hy = 18.0 - p * 12.0
                paint_heart(hx, hy, sz, math.sin(p * math.pi) * 0.95)

        for uh in self._user_hearts:
            a = math.sin((uh[5] / uh[6]) * math.pi)
            paint_heart(uh[0], uh[1], uh[4], a)

    def _grid_metrics(self, w: int, h: int) -> tuple[float, float, float, float, int]:
        aspect = 0.62
        cell_h = min((h * 0.97) / ROWS, ((w * 0.97) / COLS) / aspect)
        cell_w = cell_h * aspect
        off_x = (w - COLS * cell_w) * 0.5
        off_y = (h - ROWS * cell_h) * 0.5
        font_px = max(6, int(round(cell_h * 0.95)))
        return cell_w, cell_h, off_x, off_y, font_px

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, now - self._last_tick)
        self._last_tick = now
        self._ptr_sx += (self._ptr_nx - self._ptr_sx) * min(1.0, dt * 6.0)
        self._ptr_sy += (self._ptr_ny - self._ptr_sy) * min(1.0, dt * 6.0)
        if not self._paused:
            self._elapsed += dt * CONFIG["speed"]
            for uh in self._user_hearts:
                uh[5] += dt
                uh[0] += uh[2] * dt
                uh[1] += uh[3] * dt
            self._user_hearts = [u for u in self._user_hearts if u[5] < u[6]]
        self.update()

    def render_to_painter(self, p: QPainter, w: int, h: int, t: float) -> None:
        # 1) Offscreen raster
        self._src.fill(Qt.GlobalColor.transparent)
        sp = QPainter(self._src)
        sp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._draw_snowy_ground(sp, t)
        self._draw_window(sp, t)
        self._draw_tree(sp, t)
        self._draw_cat(sp, t)
        self._draw_intro_trace(sp, t)
        self._draw_hearts(sp, t)
        sp.end()

        ptr = self._src.constBits()
        ptr.setsize(self._src.sizeInBytes())
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape((ROWS, self._src.bytesPerLine() // 4, 4))[:, :COLS, :]

        # 2) Deep winter sky gradient + full-screen snowfall behind scene
        bg = QRadialGradient(w * 0.5, h * 0.45, max(w, h) * 0.78)
        bg.setColorAt(0.0, QColor("#0a1326"))
        bg.setColorAt(0.55, QColor("#050914"))
        bg.setColorAt(1.0, QColor("#010308"))
        p.fillRect(0, 0, w, h, bg)

        cell_w, cell_h, off_x, off_y, font_px = self._grid_metrics(w, h)
        snow_fade = _smoothstep(0.0, 1.4, t)

        snow_font = QFont("Monospace", 10, QFont.Weight.DemiBold)
        snow_font.setPixelSize(max(7, font_px))
        p.setFont(snow_font)
        for fx0, fy0, vy, vx, sw_amp, sw_spd, ph, alpha, _szm, ch in self._bg_snow:
            fy = (fy0 + t * vy) % 1.0
            fx = (fx0 + t * vx + math.sin(t * sw_spd + ph) * sw_amp) % 1.0
            p.setPen(QColor(206, 226, 255, int(255 * alpha * snow_fade)))
            p.drawText(QPointF(fx * w, fy * h), ch)

        # 3) Main ASCII grid
        main_font = QFont("Monospace", 10, QFont.Weight.Bold)
        main_font.setPixelSize(font_px)
        main_font.setStyleHint(QFont.StyleHint.TypeWriter)
        p.setFont(main_font)

        a_ch = arr[:, :, 3]
        lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) * (a_ch / 65025.0)
        ys, xs = np.nonzero((a_ch >= 14) & (lum >= 0.045))
        if len(ys):
            c_idx = np.clip(np.rint(lum[ys, xs] * RAMP_LEN).astype(np.int32), 1, RAMP_LEN)
            for i in range(len(ys)):
                r, c = int(ys[i]), int(xs[i])
                p.setPen(QColor(int(arr[r, c, 0]), int(arr[r, c, 1]), int(arr[r, c, 2])))
                p.drawText(QPointF(off_x + c * cell_w, off_y + (r + 0.85) * cell_h), RAMP[int(c_idx[i])])

        # 4) Soft foreground snow
        fg_font = QFont("Monospace", 10, QFont.Weight.Bold)
        fg_font.setPixelSize(max(8, int(font_px * 1.15)))
        p.setFont(fg_font)
        for fx0, fy0, vy, vx, sw_amp, sw_spd, ph, alpha, ch in self._fg_snow:
            fy = (fy0 + t * vy) % 1.0
            fx = (fx0 + t * vx + math.sin(t * sw_spd + ph) * sw_amp) % 1.0
            p.setPen(QColor(232, 244, 255, int(255 * alpha * snow_fade)))
            p.drawText(QPointF(fx * w, fy * h), ch)

        # 5) Greeting "Merry Christmas"
        text_p = _smoothstep(CONFIG["greeting_appear_at"], CONFIG["greeting_appear_at"] + 1.6, t)
        if text_p > 0.01 and (CONFIG["greeting_line1"] or CONFIG["greeting_line2"]):
            p.save()
            p.setOpacity(text_p)
            title_px = max(20, int(round(cell_h * 4.4)))
            tf = QFont("Georgia", 24, QFont.Weight.DemiBold)
            tf.setItalic(True)
            tf.setPixelSize(title_px)
            p.setFont(tf)
            rect1 = QRectF(off_x, off_y + 3.5 * cell_h, COLS * cell_w, title_px * 1.3)
            rect2 = QRectF(off_x, off_y + 3.5 * cell_h + title_px * 1.05, COLS * cell_w, title_px * 1.3)
            p.setPen(QColor(255, 214, 130, 110))
            p.drawText(rect1.translated(1.5, 1.5), Qt.AlignmentFlag.AlignCenter, CONFIG["greeting_line1"])
            p.drawText(rect2.translated(1.5, 1.5), Qt.AlignmentFlag.AlignCenter, CONFIG["greeting_line2"])
            p.setPen(QColor("#fff5dc"))
            p.drawText(rect1, Qt.AlignmentFlag.AlignCenter, CONFIG["greeting_line1"])
            p.drawText(rect2, Qt.AlignmentFlag.AlignCenter, CONFIG["greeting_line2"])
            p.restore()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        self.render_to_painter(p, self.width(), self.height(), self._elapsed)
        p.end()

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
            self._last_tick = time.perf_counter()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._ptr_nx = _clamp((event.position().x() / max(1, self.width())) * 2.0 - 1.0, -1.0, 1.0)
        self._ptr_ny = _clamp((event.position().y() / max(1, self.height())) * 2.0 - 1.0, -1.0, 1.0)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        cell_w, cell_h, off_x, off_y, _ = self._grid_metrics(self.width(), self.height())
        gc = (event.position().x() - off_x) / cell_w
        gr = (event.position().y() - off_y) / cell_h
        for _ in range(4):
            self._user_hearts.append([
                gc + random.uniform(-2, 2), gr + random.uniform(-1, 1),
                random.uniform(-2, 2), -random.uniform(4, 8),
                random.uniform(0.8, 1.3), 0.0, random.uniform(1.3, 1.9),
            ])


def main() -> None:
    app = QApplication(sys.argv)
    w = GatitoAsciiWidget()
    snap = os.environ.get("LOVE_SNAPSHOT", "").strip()
    if snap and ":" in snap:
        t_s, out = snap.split(":", 1)
        img = QImage(1020, 720, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        w.render_to_painter(p, 1020, 720, float(t_s))
        p.end()
        img.save(out.strip())
        return
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
