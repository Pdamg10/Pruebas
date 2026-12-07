"""Carta — Sobre ASCII con sello de corazón que florece en una Rosa Roja (PyQt6 + NumPy).

Controles:
    Click   -> chispas ASCII
    Espacio -> pausar / reanudar
    R       -> repetir animación
    Esc     -> salir
"""

from __future__ import annotations

import math
import os
import random
import sys
import time

import numpy as np
from PyQt6.QtCore import QPointF, Qt, QTimer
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
    "cols": 96,
    "rows": 54,
    "ramp": " .,:;-=+*#%@",
    "speed": 1.0,
    "star_count": 75,
    "burst_particles": 240,
}

COLS = CONFIG["cols"]
ROWS = CONFIG["rows"]
RAMP = CONFIG["ramp"]
RAMP_LEN = len(RAMP) - 1
BURST_CHARS = ["*", "+", "·", ".", ":", "~", "^", "#"]


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _ease_out_cubic(t: float) -> float:
    u = _clamp(t)
    return 1.0 - (1.0 - u) ** 3


def _ease_in_out_cubic(t: float) -> float:
    u = _clamp(t)
    return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def _smoothstep(e0: float, e1: float, x: float) -> float:
    u = _clamp((x - e0) / (e1 - e0))
    return u * u * (3.0 - 2.0 * u)


class CartaAsciiWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Carta — Sobre a Rosa ASCII")
        self.setStyleSheet("background-color: #000000;")

        screen = QApplication.primaryScreen()
        natural_aspect = (COLS * 0.64) / ROWS
        if screen:
            avail = screen.availableGeometry()
            h = min(720, int(avail.height() * 0.80))
            w = int(round(h * natural_aspect))
            self.resize(w, h)
            self.move(avail.x() + (avail.width() - w) // 2, avail.y() + (avail.height() - h) // 2)
        else:
            self.resize(int(round(720 * natural_aspect)), 720)

        self._src = QImage(COLS, ROWS, QImage.Format.Format_RGBA8888)

        rng = np.random.default_rng(2026)
        self._cell_reveal = rng.random((ROWS, COLS), dtype=np.float32)
        self._cell_dissolve = rng.random((ROWS, COLS), dtype=np.float32)
        self._cell_jitter = rng.random((ROWS, COLS), dtype=np.float32)

        py_rng = random.Random(2026)
        self._stars = [
            (
                py_rng.uniform(0, COLS),
                py_rng.uniform(0, ROWS),
                py_rng.uniform(-0.45, 0.45),
                -py_rng.uniform(0.8, 3.0),
                py_rng.uniform(0, math.tau),
                py_rng.choice([".", "·", "*", "+", "'"]),
            )
            for _ in range(CONFIG["star_count"])
        ]

        self._burst: list[tuple[float, float, float, float, float, float, str, tuple[int, int, int]]] = []
        self._init_burst()
        self._click_sparks: list[list[float | str]] = []

        self._elapsed = 0.0
        self._paused = False
        self._last_tick = time.perf_counter()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def _init_burst(self) -> None:
        rng = random.Random(909)
        self._burst = []
        for _ in range(CONFIG["burst_particles"]):
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(4.0, 32.0)
            warm = rng.random() > 0.25
            col = (255, rng.randint(135, 225), rng.randint(85, 160)) if warm else (150, rng.randint(170, 235), 255)
            self._burst.append((
                COLS * 0.5 + rng.uniform(-26, 26),
                ROWS * 0.54 + rng.uniform(-13, 13),
                math.cos(ang) * dist * 0.48,
                math.sin(ang) * dist * 0.36 - 5.5,
                rng.uniform(0.0, 1.4),
                rng.uniform(1.4, 3.0),
                rng.choice(BURST_CHARS),
                col,
            ))

    # ---- Offscreen 96x54 Scene Drawing ------------------------------------

    def _draw_envelope(self, g: QPainter, t: float) -> None:
        cx, cy = COLS * 0.5, ROWS * 0.55
        ew, eh = 62.0, 30.0
        x0, y0 = cx - ew * 0.5, cy - eh * 0.5

        open_p = _ease_in_out_cubic((t - 3.2) / 2.0)
        fade_out = 1.0 - _smoothstep(4.6, 6.5, t)
        if fade_out <= 0.01:
            return

        g.save()
        g.setOpacity(fade_out)

        body_grad = QLinearGradient(x0, y0, x0, y0 + eh)
        body_grad.setColorAt(0.0, QColor("#e8d2b8"))
        body_grad.setColorAt(0.55, QColor("#c6a284"))
        body_grad.setColorAt(1.0, QColor("#9b6d54"))
        g.fillRect(int(x0), int(y0), int(ew), int(eh), body_grad)

        g.setPen(QPen(QColor("#7a4e3c"), 1.4))
        g.drawLine(QPointF(x0, y0 + eh), QPointF(cx, cy - 1.0))
        g.drawLine(QPointF(cx, cy - 1.0), QPointF(x0 + ew, y0 + eh))

        if open_p > 0.04:
            glow_r = 14.0 + open_p * 22.0
            inner = QRadialGradient(cx, y0 + 5.0, glow_r)
            inner.setColorAt(0.0, QColor(255, 210, 120, int(242 * open_p)))
            inner.setColorAt(0.45, QColor(245, 95, 70, int(190 * open_p)))
            inner.setColorAt(1.0, QColor(0, 0, 0, 0))
            g.fillRect(int(x0 + 2), int(y0 - 12), int(ew - 4), int(eh + 10), inner)

        flap_tip_y = cy + 2.0 - open_p * (eh * 0.92)
        flap = QPainterPath()
        flap.moveTo(x0, y0)
        flap.lineTo(cx, flap_tip_y)
        flap.lineTo(x0 + ew, y0)
        flap.closeSubpath()

        flap_grad = QLinearGradient(x0, y0, x0, flap_tip_y)
        flap_grad.setColorAt(0.0, QColor("#f2dec4"))
        flap_grad.setColorAt(1.0, QColor("#d88a68" if open_p > 0.5 else "#bd8e6e"))
        g.setBrush(flap_grad)
        g.setPen(QPen(QColor("#6e4334"), 1.3))
        g.drawPath(flap)

        spark_p = math.sin(_clamp((t - 2.1) / 1.5) * math.pi)
        if spark_p > 0.02:
            bx = cx + math.sin(t * 7.0) * 2.5
            by = cy + 3.0 + (1.0 - spark_p) * 7.0
            bg = QRadialGradient(bx, by, 10.0 * spark_p + 3.0)
            bg.setColorAt(0.0, QColor(175, 190, 255, int(242 * spark_p)))
            bg.setColorAt(0.45, QColor(92, 110, 255, int(190 * spark_p)))
            bg.setColorAt(1.0, QColor(0, 0, 0, 0))
            g.setPen(Qt.PenStyle.NoPen)
            g.setBrush(bg)
            g.drawEllipse(QPointF(bx, by), 12.0, 12.0)

        seal_alpha = 1.0 - _smoothstep(3.1, 4.1, t)
        if seal_alpha > 0.02:
            g.save()
            g.setOpacity(fade_out * seal_alpha)
            g.translate(cx, cy + 1.0)
            hp = QPainterPath()
            hp.moveTo(0.0, 3.2)
            hp.cubicTo(-4.8, 0.2, -5.0, -3.5, -2.2, -3.5)
            hp.cubicTo(-0.6, -3.5, 0.0, -2.0, 0.0, -1.4)
            hp.cubicTo(0.0, -2.0, 0.6, -3.5, 2.2, -3.5)
            hp.cubicTo(5.0, -3.5, 4.8, 0.2, 0.0, 3.2)
            g.setPen(Qt.PenStyle.NoPen)
            g.setBrush(QColor("#e85d8a"))
            g.drawPath(hp)
            g.restore()

        ember = math.sin(_clamp((t - 3.6) / 2.6) * math.pi)
        if ember > 0.02:
            g.setBrush(Qt.BrushStyle.NoBrush)
            g.setPen(QPen(QColor(255, 115, 70, int(215 * ember)), 2.0))
            g.drawRect(int(x0 + 1), int(y0 + 1), int(ew - 2), int(eh - 2))

        g.restore()

    def _draw_rose(self, g: QPainter, t: float) -> None:
        rose_p = _smoothstep(5.0, 7.6, t)
        if rose_p <= 0.01:
            return

        sway = math.sin(t * 1.1) * 1.1 * rose_p
        cx = COLS * 0.5 + sway
        bud_y = ROWS * 0.34

        g.save()
        g.setOpacity(rose_p)

        # Stem
        stem_grow = _smoothstep(5.2, 7.2, t)
        stem_bot = ROWS * 0.90
        sp = QPainterPath()
        sp.moveTo(cx - sway * 0.5, bud_y + 10.0)
        sp.cubicTo(
            cx - 3.0, bud_y + 16.0,
            cx + 2.0, bud_y + 24.0,
            cx - 1.5, bud_y + 10.0 + (stem_bot - (bud_y + 10.0)) * stem_grow,
        )
        pen = QPen(QColor("#8ca89a"), 2.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        g.setPen(pen)
        g.setBrush(Qt.BrushStyle.NoBrush)
        g.drawPath(sp)

        # Leaves
        leaf_p = _smoothstep(5.8, 7.6, t)
        if leaf_p > 0.02:
            for lx, ly, direction, sc in ((cx - 1.5, bud_y + 18.0, -1.0, 1.0), (cx + 0.5, bud_y + 21.0, 1.0, 0.92)):
                g.save()
                g.translate(lx, ly)
                g.rotate(math.degrees(direction * 0.45))
                g.scale(leaf_p * sc, leaf_p * sc)
                lg = QLinearGradient(0.0, 0.0, direction * 13.0, -3.0)
                lg.setColorAt(0.0, QColor("#5c7568"))
                lg.setColorAt(0.6, QColor("#8fa89b"))
                lg.setColorAt(1.0, QColor("#bcd0c4"))
                lp = QPainterPath()
                lp.moveTo(0.0, 0.0)
                lp.quadTo(direction * 6.0, -5.5, direction * 13.0, -1.5)
                lp.quadTo(direction * 6.0, 4.5, 0.0, 0.0)
                g.setPen(Qt.PenStyle.NoPen)
                g.setBrush(lg)
                g.drawPath(lp)
                g.restore()

        # Calyx
        cal = QPainterPath()
        cal.moveTo(cx - 7.0, bud_y + 8.0)
        cal.quadTo(cx, bud_y + 13.5, cx + 7.0, bud_y + 8.0)
        cal.lineTo(cx, bud_y + 10.5)
        cal.closeSubpath()
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(QColor("#7a9486"))
        g.drawPath(cal)

        # Rosebud petals
        open_scale = 0.65 + 0.35 * _ease_out_cubic(rose_p)
        pulse = 1.0 + 0.025 * math.sin(t * 1.6)
        g.save()
        g.translate(cx, bud_y)
        g.scale(open_scale * pulse, open_scale * pulse)

        halo = QRadialGradient(0.0, 0.0, 17.0)
        halo.setColorAt(0.0, QColor(255, 65, 65, 108))
        halo.setColorAt(0.65, QColor(180, 24, 34, 42))
        halo.setColorAt(1.0, QColor(0, 0, 0, 0))
        g.setBrush(halo)
        g.drawEllipse(QPointF(0.0, 0.0), 17.0, 17.0)

        petal_defs = [
            (-7.5, 2.0, 6.2, 7.4, -20.0, "#ff6666", "#9e1420"),
            (7.5, 2.0, 6.2, 7.4, 20.0, "#ff5c5e", "#96121e"),
            (-5.2, -4.2, 6.8, 6.2, -31.5, "#ff7272", "#a81824"),
            (5.2, -4.2, 6.8, 6.2, 31.5, "#ff6b6b", "#a41622"),
            (0.0, 5.0, 8.6, 5.6, 0.0, "#ee4248", "#7a0e18"),
            (-3.8, 0.8, 5.5, 5.8, -12.6, "#ff7d7d", "#b81c28"),
            (3.8, 0.8, 5.5, 5.8, 12.6, "#ff7474", "#b21824"),
            (0.0, -3.2, 6.4, 5.0, 0.0, "#ff8585", "#c4202c"),
            (0.0, 2.8, 6.2, 4.4, 0.0, "#f24850", "#8f121e"),
        ]
        for px, py, rx, ry, rot, c0, c1 in petal_defs:
            g.save()
            g.translate(px, py)
            g.rotate(rot)
            pg = QRadialGradient(-0.5, -1.5, max(rx, ry))
            pg.setColorAt(0.0, QColor(c0))
            pg.setColorAt(1.0, QColor(c1))
            g.setBrush(pg)
            g.drawEllipse(QPointF(0.0, 0.0), rx, ry)
            g.restore()

        # Inner spiral creases
        spiral_dark = QPainterPath()
        for step in range(52):
            a = step * 0.22
            r = 0.4 + a * 0.56
            sx, sy = math.cos(a) * r, math.sin(a) * r * 0.82 - 0.8
            if step == 0:
                spiral_dark.moveTo(sx, sy)
            else:
                spiral_dark.lineTo(sx, sy)
        g.setBrush(Qt.BrushStyle.NoBrush)
        g.setPen(QPen(QColor("#4d060e"), 1.6))
        g.drawPath(spiral_dark)

        spiral_hi = QPainterPath()
        for step in range(40):
            a = 0.5 + step * 0.25
            r = 0.8 + a * 0.52
            sx, sy = math.cos(a) * r, math.sin(a) * r * 0.78 - 1.2
            if step == 0:
                spiral_hi.moveTo(sx, sy)
            else:
                spiral_hi.lineTo(sx, sy)
        g.setPen(QPen(QColor("#ff9ea4"), 1.05))
        g.drawPath(spiral_hi)

        g.restore()
        g.restore()

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, now - self._last_tick)
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt * CONFIG["speed"]
            for sp in self._click_sparks:
                sp[4] = float(sp[4]) + dt
                sp[0] = float(sp[0]) + float(sp[2]) * dt
                sp[1] = float(sp[1]) + float(sp[3]) * dt
            self._click_sparks = [sp for sp in self._click_sparks if float(sp[4]) < float(sp[5])]
        self.update()

    def _grid_metrics(self, w: int, h: int) -> tuple[float, float, float, float, int]:
        aspect = 0.64
        cell_h = min((h * 0.96) / ROWS, ((w * 0.96) / COLS) / aspect)
        cell_w = cell_h * aspect
        off_x = (w - COLS * cell_w) * 0.5
        off_y = (h - ROWS * cell_h) * 0.5
        font_px = max(7, int(round(cell_h * 0.94)))
        return cell_w, cell_h, off_x, off_y, font_px

    def render_to_painter(self, p: QPainter, w: int, h: int, t: float) -> None:
        self._src.fill(Qt.GlobalColor.transparent)
        sp = QPainter(self._src)
        sp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._draw_envelope(sp, t)
        self._draw_rose(sp, t)
        sp.end()

        ptr = self._src.constBits()
        ptr.setsize(self._src.sizeInBytes())
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape((ROWS, self._src.bytesPerLine() // 4, 4))[:, :COLS, :]

        p.fillRect(0, 0, w, h, QColor(0, 0, 0))
        cell_w, cell_h, off_x, off_y, font_px = self._grid_metrics(w, h)
        font = QFont("Monospace", 10, QFont.Weight.Bold)
        font.setPixelSize(font_px)
        font.setStyleHint(QFont.StyleHint.TypeWriter)
        p.setFont(font)

        # Background ASCII stars
        for sc, sr, vx, vy, phase, ch in self._stars:
            rr = (sr + t * vy) % ROWS
            cc = (sc + t * vx) % COLS
            tw = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(t * 2.1 + phase))
            p.setPen(QColor(215, 222, 238, int(255 * tw)))
            p.drawText(QPointF(off_x + cc * cell_w, off_y + (rr + 0.8) * cell_h), ch)

        # Active ASCII cells (vectorized filter)
        alpha = arr[:, :, 3]
        lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) * (alpha / 65025.0)
        assemble_p = _ease_out_cubic(t / 1.9)
        mask = (alpha >= 14) & (lum >= 0.05)
        if t < 2.2:
            mask &= self._cell_reveal <= (assemble_p * 1.05)

        dissolve_zone = _smoothstep(4.5, 6.2, t) * (1.0 - _smoothstep(6.2, 7.2, t))
        ys, xs = np.nonzero(mask)
        char_indices = np.clip(np.rint(lum[ys, xs] * RAMP_LEN).astype(np.int32), 1, RAMP_LEN)

        for idx_i in range(len(ys)):
            r = int(ys[idx_i])
            c = int(xs[idx_i])
            ci = int(char_indices[idx_i])
            dx = 0.0
            dy = 0.0
            if dissolve_zone > 0.02 and t < 6.4:
                drift = dissolve_zone * float(self._cell_dissolve[r, c]) * 3.8
                dx = (float(self._cell_jitter[r, c]) - 0.5) * drift * cell_w
                dy = -drift * 0.8 * cell_h
                if self._cell_jitter[r, c] > 0.72:
                    ci = max(1, ci - 2)
            p.setPen(QColor(int(arr[r, c, 0]), int(arr[r, c, 1]), int(arr[r, c, 2])))
            p.drawText(QPointF(off_x + c * cell_w + dx, off_y + (r + 0.85) * cell_h + dy), RAMP[ci])

        # Burst particles (envelope -> rose transition)
        if 3.4 <= t <= 8.2:
            for x0, y0, vx, vy, delay, life, ch, col in self._burst:
                age = t - (3.5 + delay)
                if age < 0.0 or age > life:
                    continue
                a = math.sin((age / life) * math.pi)
                cx = x0 + vx * age
                cy = y0 + vy * age + 1.8 * age * age
                if 0.0 <= cx < COLS and 0.0 <= cy < ROWS:
                    p.setPen(QColor(col[0], col[1], col[2], int(235 * a)))
                    p.drawText(QPointF(off_x + cx * cell_w, off_y + (cy + 0.8) * cell_h), ch)

        # Click sparks
        for spark in self._click_sparks:
            a = 1.0 - float(spark[4]) / float(spark[5])
            col = QColor(str(spark[7]))
            col.setAlpha(int(255 * a))
            p.setPen(col)
            p.drawText(
                QPointF(off_x + float(spark[0]) * cell_w, off_y + (float(spark[1]) + 0.8) * cell_h),
                str(spark[6]),
            )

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
            self._init_burst()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        cell_w, cell_h, off_x, off_y, _ = self._grid_metrics(self.width(), self.height())
        gc = (event.position().x() - off_x) / cell_w
        gr = (event.position().y() - off_y) / cell_h
        for _ in range(16):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(4.0, 18.0)
            self._click_sparks.append([
                gc, gr, math.cos(ang) * spd, math.sin(ang) * spd - 3.0,
                0.0, random.uniform(0.7, 1.3), random.choice(BURST_CHARS),
                "#ff7a84" if random.random() > 0.3 else "#ffd6a0",
            ])


def main() -> None:
    app = QApplication(sys.argv)
    w = CartaAsciiWidget()
    snap = os.environ.get("LOVE_SNAPSHOT", "").strip()
    if snap and ":" in snap:
        t_s, out = snap.split(":", 1)
        img = QImage(960, 640, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        w.render_to_painter(p, 960, 640, float(t_s))
        p.end()
        img.save(out.strip())
        return
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
