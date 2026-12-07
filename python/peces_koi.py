"""Golden Koi — Peces Koi ASCII creciendo de bebés a adultos Yin-Yang (PyQt6 + NumPy + Pillow).

Controles:
    Click   -> ondas en el estanque + miguitas de luz que aceleran su crecimiento
    G       -> activar / desactivar glow subacuático
    Espacio -> pausar / reanudar
    R       -> reiniciar desde bebés
    Esc     -> salir
"""

from __future__ import annotations

import math
import os
import random
import sys
import time

import numpy as np
from PIL import Image, ImageFilter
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
    "cols": 144,
    "rows": 94,
    "ramp": " .,:;-=+*#%@",
    "cycle_seconds": 18.0,
    "orbit_radius": 202.0,
    "start_scale": 0.44,
    "adult_scale": 1.24,
    "growth_seconds": 16.0,
    "feed_boost": 0.045,
    "show_glow": True,
    "glow_strength": 0.50,
    "speed": 1.0,
    "particle_count": 90,
    "current_lines": 14,
}

COLS = CONFIG["cols"]
ROWS = CONFIG["rows"]
RAMP = CONFIG["ramp"]
RAMP_LEN = len(RAMP) - 1
LOGICAL = 1000.0
CENTER = LOGICAL * 0.5
SPINE_N = 52

KOI_PALETTES = [
    {
        "shadow": QColor("#4a2009"),
        "mid": QColor("#b85c1e"),
        "bright": QColor("#f09c42"),
        "hi": QColor("#ffdc94"),
        "spot": QColor("#7d2e0d"),
        "fin0": QColor(240, 162, 76, 218),
        "fin1": QColor(165, 86, 30, 88),
        "fin_ray": QColor(255, 224, 152, 184),
        "tail0": QColor(235, 146, 62, 230),
        "tail1": QColor(130, 62, 22, 42),
        "ripple": (176, 118, 62),
        "phase_offset": 0.0,
    },
    {
        "shadow": QColor("#363e46"),
        "mid": QColor("#909ba4"),
        "bright": QColor("#dce2e0"),
        "hi": QColor("#fffcf2"),
        "spot": QColor("#5b656e"),
        "fin0": QColor(218, 226, 230, 210),
        "fin1": QColor(128, 144, 154, 78),
        "fin_ray": QColor(255, 252, 240, 188),
        "tail0": QColor(208, 218, 224, 225),
        "tail1": QColor(110, 126, 138, 42),
        "ripple": (130, 152, 168),
        "phase_offset": math.pi,
    },
]


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _ease_out_cubic(t: float) -> float:
    u = _clamp(t)
    return 1.0 - (1.0 - u) ** 3


def _koi_half_width(s: float, body_scale: float) -> float:
    if s <= 0.0:
        return 0.0
    if s < 0.16:
        u = s / 0.16
        base = 72.0 * (math.sin(u * math.pi * 0.5) ** 0.64)
    elif s < 0.34:
        u = (s - 0.16) / 0.18
        base = 72.0 - 7.0 * u * u
    elif s <= 0.66:
        u = (s - 0.34) / 0.32
        base = 65.0 * ((1.0 - u) ** 1.32) + 16.0 * u
    else:
        base = 0.0
    return base * body_scale


class PecesKoiWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Golden Koi — The Endless Flow")
        self.setStyleSheet("background-color: #040608;")

        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            size = min(760, int(avail.height() * 0.80))
            self.resize(size, size)
            self.move(avail.x() + (avail.width() - size) // 2, avail.y() + (avail.height() - size) // 2)
        else:
            self.resize(760, 760)

        self._src = QImage(COLS, ROWS, QImage.Format.Format_RGBA8888)
        np_rng = np.random.default_rng(808)
        self._scale_noise = (np_rng.random((ROWS, COLS), dtype=np.float32) - 0.5) * 0.10

        rng = random.Random(808)
        self._currents = [
            (
                70.0 + (i / CONFIG["current_lines"]) * (LOGICAL - 140.0) + rng.uniform(-20, 20),
                rng.uniform(0, math.tau),
                rng.uniform(7.0, 18.0),
                rng.uniform(0.008, 0.016),
                rng.uniform(0.6, 1.5),
            )
            for i in range(CONFIG["current_lines"])
        ]
        self._particles = [
            (rng.uniform(0, LOGICAL), rng.uniform(0, LOGICAL), rng.uniform(0, math.tau), rng.random(), rng.random() > 0.45)
            for _ in range(CONFIG["particle_count"])
        ]
        self._ripples: list[list] = []
        self._pellets: list[list[float]] = []

        self._show_glow = bool(CONFIG["show_glow"])
        self._growth_bonus = 0.0
        self._last_wake = 0.0
        self._elapsed = 0.0
        self._paused = False
        self._last_tick = time.perf_counter()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def _growth_state(self, t: float) -> dict[str, float]:
        raw = _clamp(t / max(0.1, CONFIG["growth_seconds"]) + self._growth_bonus)
        g = _ease_out_cubic(raw)
        return {
            "progress": g,
            "body_scale": _lerp(CONFIG["start_scale"], CONFIG["adult_scale"], g),
            "fin_scale": _lerp(CONFIG["start_scale"] * 0.78, CONFIG["adult_scale"] * 1.12, g),
            "tail_scale": _lerp(CONFIG["start_scale"] * 0.80, CONFIG["adult_scale"] * 1.15, g),
            "arc_span": _lerp(1.58, 2.42, g),
            "orbit_r": _lerp(CONFIG["orbit_radius"] * 0.56, CONFIG["orbit_radius"], g),
            "swim_freq": _lerp(5.4, 3.8, g),
        }

    def _compute_spine(self, pal: dict, t: float, growth: dict[str, float]) -> list[tuple[float, float, float, float, float, float, float]]:
        orbit_ang = (t / CONFIG["cycle_seconds"]) * math.tau + pal["phase_offset"]
        r_base = growth["orbit_r"]
        arc_span = growth["arc_span"]
        swim_ph = t * growth["swim_freq"] + pal["phase_offset"]
        pts_xy: list[tuple[float, float, float]] = []
        for i in range(SPINE_N):
            s = i / (SPINE_N - 1)
            ang = orbit_ang - s * arc_span
            sway_amp = (2.6 + 32.0 * (s ** 1.72)) * (0.55 + 0.50 * growth["progress"])
            sway = math.sin(swim_ph - s * 5.2) * sway_amp
            rad = r_base + sway + math.sin(t * 0.85 + pal["phase_offset"]) * 5.0
            pts_xy.append((CENTER + math.cos(ang) * rad, CENTER + math.sin(ang) * rad, s))

        out = []
        for i in range(SPINE_N):
            px0, py0, _ = pts_xy[max(0, i - 1)]
            px1, py1, _ = pts_xy[min(SPINE_N - 1, i + 1)]
            tx, ty = px0 - px1, py0 - py1
            mag = math.hypot(tx, ty) or 1.0
            tx, ty = tx / mag, ty / mag
            x, y, s = pts_xy[i]
            out.append((x, y, s, tx, ty, -ty, tx))
        return out

    def _paint_fin(self, g: QPainter, anchor: tuple, side: float, flen: float, fw: float, sweep: float, ph: float, pal: dict) -> None:
        x, y, _, tx, ty, _, _ = anchor
        heading = math.atan2(ty, tx)
        flap = math.sin(ph) * 0.14
        g.save()
        g.translate(x, y)
        g.rotate(math.degrees(heading + side * (1.28 + flap)))

        path = QPainterPath()
        path.moveTo(0.0, 0.0)
        path.cubicTo(flen * 0.34, -side * fw * 0.56, flen * 0.86, -side * fw * 0.42, flen, side * fw * sweep)
        path.cubicTo(flen * 0.78, side * fw * 0.62, flen * 0.28, side * fw * 0.52, -flen * 0.06, side * fw * 0.18)
        path.closeSubpath()

        fg = QRadialGradient(flen * 0.18, 0.0, max(4.0, flen * 1.05))
        fg.setColorAt(0.0, pal["fin0"])
        fg.setColorAt(0.62, pal["fin1"])
        fg.setColorAt(1.0, QColor(0, 0, 0, 0))
        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(fg)
        g.drawPath(path)

        pen = QPen(pal["fin_ray"], max(2.0, 3.2 * (flen / 114.0)))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        g.setPen(pen)
        g.setBrush(Qt.BrushStyle.NoBrush)
        for r in range(6):
            f = (r / 5.0) * 2.0 - 1.0
            rx = flen * (0.72 + 0.22 * (1.0 - abs(f)))
            ry = side * fw * (0.22 + f * 0.34)
            rp = QPainterPath()
            rp.moveTo(4.0, 0.0)
            rp.quadTo(rx * 0.52, ry * 0.55 - side * 8.0, rx, ry)
            g.drawPath(rp)
        g.restore()

    def _paint_veil_tail(self, g: QPainter, spine: list[tuple], pal: dict, t: float, growth: dict[str, float]) -> None:
        start_i = int(SPINE_N * 0.60)
        swim_ph = t * growth["swim_freq"] + pal["phase_offset"]
        ts = growth["tail_scale"]
        span_n = max(1, SPINE_N - 1 - start_i)

        for lobe in (-1.0, 1.0):
            outer: list[tuple[float, float]] = []
            inner: list[tuple[float, float]] = []
            for i in range(start_i, SPINE_N):
                x, y, _, _, _, nx, ny = spine[i]
                u = (i - start_i) / span_n
                wave = math.sin(swim_ph - u * 4.5 + lobe * 0.8) * (6.0 + 15.0 * u) * ts
                out_s = (10.0 + 74.0 * (u ** 0.76) * (1.0 - 0.16 * u * u)) * ts
                in_s = max(0.0, (3.0 + 24.0 * (u ** 1.35) - 5.0) * ts)
                outer.append((x + nx * (lobe * out_s + wave), y + ny * (lobe * out_s + wave)))
                inner.append((x + nx * (lobe * in_s + wave * 0.75), y + ny * (lobe * in_s + wave * 0.75)))

            path = QPainterPath()
            path.moveTo(*outer[0])
            for pt in outer[1:]:
                path.lineTo(*pt)
            for pt in reversed(inner):
                path.lineTo(*pt)
            path.closeSubpath()

            rx, ry = spine[start_i][0], spine[start_i][1]
            tx, ty = outer[-1]
            tg = QLinearGradient(rx, ry, tx, ty)
            tg.setColorAt(0.0, pal["tail0"])
            tg.setColorAt(0.55, pal["fin0"])
            tg.setColorAt(0.88, pal["tail1"])
            tg.setColorAt(1.0, QColor(0, 0, 0, 0))
            g.setPen(Qt.PenStyle.NoPen)
            g.setBrush(tg)
            g.drawPath(path)

            g.setBrush(Qt.BrushStyle.NoBrush)
            g.setPen(QPen(pal["fin_ray"], max(2.0, 3.0 * ts)))
            for frac in (0.25, 0.55, 0.82):
                fp = QPainterPath()
                for i in range(len(outer)):
                    px = _lerp(inner[i][0], outer[i][0], frac)
                    py = _lerp(inner[i][1], outer[i][1], frac)
                    if i == 0:
                        fp.moveTo(px, py)
                    else:
                        fp.lineTo(px, py)
                g.drawPath(fp)

    def _paint_koi(self, g: QPainter, pal: dict, t: float, growth: dict[str, float]) -> tuple[float, float]:
        spine = self._compute_spine(pal, t, growth)
        swim_ph = t * growth["swim_freq"] + pal["phase_offset"]
        bs = growth["body_scale"]
        fs = growth["fin_scale"]

        pec = spine[int(SPINE_N * 0.21)]
        pel = spine[int(SPINE_N * 0.45)]
        self._paint_fin(g, pec, -1.0, 114.0 * fs, 64.0 * fs, 0.28, swim_ph, pal)
        self._paint_fin(g, pec, 1.0, 114.0 * fs, 64.0 * fs, 0.28, swim_ph + 0.55, pal)
        self._paint_fin(g, pel, -1.0, 66.0 * fs, 40.0 * fs, 0.22, swim_ph - 1.1, pal)
        self._paint_fin(g, pel, 1.0, 66.0 * fs, 40.0 * fs, 0.22, swim_ph - 0.6, pal)

        self._paint_veil_tail(g, spine, pal, t, growth)

        body_end = int(SPINE_N * 0.66)

        def body_path(w_scale: float) -> QPainterPath:
            left = []
            right = []
            for i in range(body_end + 1):
                x, y, s, _, _, nx, ny = spine[i]
                hw = _koi_half_width(s, bs) * w_scale
                left.append((x + nx * hw, y + ny * hw))
                right.append((x - nx * hw, y - ny * hw))
            bp = QPainterPath()
            bp.moveTo(*left[0])
            for pt in left[1:]:
                bp.lineTo(*pt)
            for pt in reversed(right):
                bp.lineTo(*pt)
            bp.closeSubpath()
            return bp

        g.setPen(Qt.PenStyle.NoPen)
        g.setBrush(pal["shadow"])
        g.drawPath(body_path(1.0))
        g.setBrush(pal["mid"])
        g.drawPath(body_path(0.84))

        # Koi spots clipped to body
        g.save()
        g.setClipPath(body_path(0.92))
        g.setBrush(pal["spot"])
        for s_f, u_f, rx, ry in ((0.14, 0.18, 32.0, 22.0), (0.30, -0.22, 40.0, 28.0), (0.46, 0.15, 30.0, 20.0)):
            x, y, s, tx, ty, nx, ny = spine[int(s_f * (SPINE_N - 1))]
            hw = _koi_half_width(s, bs)
            g.save()
            g.translate(x + nx * (u_f * hw), y + ny * (u_f * hw))
            g.rotate(math.degrees(math.atan2(ty, tx)))
            g.drawEllipse(QPointF(0.0, 0.0), rx * bs, ry * bs)
            g.restore()
        g.restore()

        g.setBrush(pal["bright"])
        g.drawPath(body_path(0.58))
        g.setBrush(pal["hi"])
        g.drawPath(body_path(0.28))

        # Dorsal ridge
        d0, d1 = int(SPINE_N * 0.22), int(SPINE_N * 0.56)
        dp = QPainterPath()
        for i in range(d0, d1 + 1):
            x, y, _, _, _, nx, ny = spine[i]
            df = (i - d0) / max(1, d1 - d0)
            wave = math.sin(swim_ph - df * 3.4) * (9.0 + 13.0 * math.sin(df * math.pi)) * fs
            if i == d0:
                dp.moveTo(x + nx * wave, y + ny * wave)
            else:
                dp.lineTo(x + nx * wave, y + ny * wave)
        dpen = QPen(pal["hi"], max(4.5, 9.0 * bs))
        dpen.setCapStyle(Qt.PenCapStyle.RoundCap)
        g.setBrush(Qt.BrushStyle.NoBrush)
        g.setPen(dpen)
        g.drawPath(dp)

        # Whiskers
        nx0, ny0, _, ntx, nty, nnx, nny = spine[1]
        wpen = QPen(pal["hi"], max(2.8, 5.0 * bs))
        wpen.setCapStyle(Qt.PenCapStyle.RoundCap)
        g.setPen(wpen)
        for side in (-1.0, 1.0):
            wp = QPainterPath()
            wp.moveTo(nx0 + nnx * side * 14.0 * bs, ny0 + nny * side * 14.0 * bs)
            wp.quadTo(
                nx0 + ntx * 18.0 * fs + nnx * side * 32.0 * fs,
                ny0 + nty * 18.0 * fs + nny * side * 32.0 * fs,
                nx0 + ntx * 10.0 * fs + nnx * side * 46.0 * fs,
                ny0 + nty * 10.0 * fs + nny * side * 46.0 * fs,
            )
            g.drawPath(wp)

        # Eyes
        ex0, ey0, es, _, _, enx, eny = spine[4]
        eye_off = _koi_half_width(es, bs) * 0.72
        eye_r = _lerp(8.5, 13.0, growth["progress"])
        g.setPen(Qt.PenStyle.NoPen)
        for side in (-1.0, 1.0):
            ex = ex0 + enx * side * eye_off
            ey = ey0 + eny * side * eye_off
            g.setBrush(QColor("#05070a"))
            g.drawEllipse(QPointF(ex, ey), eye_r, eye_r)
            g.setBrush(QColor("#ffffff"))
            g.drawEllipse(QPointF(ex - eye_r * 0.28, ey - eye_r * 0.28), eye_r * 0.32, eye_r * 0.32)

        return spine[0][0], spine[0][1]

    def _apply_glow(self, canvas: QImage) -> None:
        if not self._show_glow:
            return
        w, h = canvas.width(), canvas.height()
        ptr = canvas.constBits()
        ptr.setsize(canvas.sizeInBytes())
        bgra = np.frombuffer(ptr, dtype=np.uint8).reshape((h, canvas.bytesPerLine() // 4, 4))[:, :w, :]
        sub_rgb = bgra[::4, ::4, 2::-1]
        bh, bw, _ = sub_rgb.shape
        rgb = sub_rgb.astype(np.float32) * (1.0 / 255.0)
        luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
        mask = np.clip((luma - 0.26) / 0.58, 0.0, 1.0) ** 1.4
        bright = np.clip(rgb * mask[:, :, None] * 255.0, 0, 255).astype(np.uint8)
        blurred = np.asarray(Image.fromarray(bright, "RGB").filter(ImageFilter.GaussianBlur(radius=4.5)), dtype=np.float32)
        out = np.clip(blurred * CONFIG["glow_strength"], 0, 255).astype(np.uint8)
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
        if not self._paused:
            self._elapsed += dt * CONFIG["speed"]
            for rp in self._ripples:
                rp[4] += dt
            self._ripples = [rp for rp in self._ripples if rp[4] < rp[5]]
            for fp in self._pellets:
                fp[2] += dt
            self._pellets = [fp for fp in self._pellets if fp[2] < fp[3]]
        self.update()

    def render_frame(self, w: int, h: int, t: float) -> QImage:
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        box = min(w, h) * 0.98
        off_x = (w - box) * 0.5
        off_y = (h - box) * 0.5
        sc = box / LOGICAL
        cell_w = box / COLS
        cell_h = box / ROWS

        # 1) Offscreen raster of both growing koi
        growth = self._growth_state(t)
        self._src.fill(Qt.GlobalColor.transparent)
        sp = QPainter(self._src)
        sp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        sp.scale(COLS / LOGICAL, ROWS / LOGICAL)

        spawn_wake = (not self._paused) and (t - self._last_wake > 0.34)
        if spawn_wake:
            self._last_wake = t

        for pal in KOI_PALETTES:
            hx, hy = self._paint_koi(sp, pal, t, growth)
            if spawn_wake:
                self._ripples.append([
                    hx, hy, 6.0 + 6.0 * growth["progress"], 48.0 + 42.0 * growth["progress"],
                    0.0, 2.2, 0.19, 1.25, pal["ripple"],
                ])
        sp.end()

        ptr = self._src.constBits()
        ptr.setsize(self._src.sizeInBytes())
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape((ROWS, self._src.bytesPerLine() // 4, 4))[:, :COLS, :]

        # 2) Pond background + water currents + ripples + pellets + motes
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        bg = QRadialGradient(w * 0.5, h * 0.5, max(w, h) * 0.72)
        bg.setColorAt(0.0, QColor(15, 22, 27))
        bg.setColorAt(0.45, QColor(8, 12, 16))
        bg.setColorAt(1.0, QColor(3, 5, 7))
        p.fillRect(0, 0, w, h, bg)

        p.save()
        p.translate(off_x, off_y)
        p.scale(sc, sc)

        for y0, seed, amp, freq, spd in self._currents:
            sh = 0.5 + 0.5 * math.sin(t * spd + seed)
            c = QColor(int(_lerp(12, 40, sh * 0.68)), int(_lerp(18, 54, sh * 0.68)), int(_lerp(22, 64, sh * 0.68)), 88)
            p.setPen(QPen(c, 1.1))
            cp = QPainterPath()
            for x in range(-120, int(LOGICAL) + 121, 32):
                yy = y0 + math.sin(x * freq + seed + t * 0.75) * amp
                if x == -120:
                    cp.moveTo(float(x), yy)
                else:
                    cp.lineTo(float(x), yy)
            p.drawPath(cp)

        p.setBrush(Qt.BrushStyle.NoBrush)
        for rx, ry, r0, max_r, age, life, base_a, lw, col in self._ripples:
            if age < 0.0:
                continue
            prog = age / life
            rad = r0 + prog * max_r
            a = int(255 * ((1.0 - prog) ** 2) * base_a)
            p.setPen(QPen(QColor(col[0], col[1], col[2], a), lw * (1.0 - prog * 0.5)))
            p.drawEllipse(QPointF(rx, ry), rad, rad)

        p.setPen(Qt.PenStyle.NoPen)
        for fx, fy, age, life in self._pellets:
            a = 1.0 - age / life
            p.setBrush(QColor(255, 224, 140, int(220 * a)))
            rr = 2.2 * a + 0.8
            p.drawEllipse(QPointF(fx, fy), rr, rr)

        for px0, py0, seed, depth, warm in self._particles:
            px = px0 + math.sin(t * 0.55 + seed) * 14.0
            py = py0 + math.cos(t * 0.48 + seed) * 16.0
            tw = 0.5 + 0.5 * math.sin(t * 1.9 + seed)
            a = int(255 * (0.14 + 0.52 * depth) * (0.25 + 0.75 * tw))
            base = (196, 140, 74) if warm else (136, 160, 178)
            p.setBrush(QColor(base[0], base[1], base[2], a))
            rr = 0.8 + depth * 1.2
            p.drawEllipse(QPointF(px, py), rr, rr)

        p.restore()

        # 3) Dense velvety ASCII matrix for both koi
        font = QFont("Monospace", 8, QFont.Weight.Bold)
        font.setPixelSize(max(6, int(round(cell_h * 0.96))))
        font.setStyleHint(QFont.StyleHint.TypeWriter)
        p.setFont(font)

        a_ch = arr[:, :, 3]
        lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) * (a_ch / 65025.0)
        ys, xs = np.nonzero((a_ch >= 14) & (lum >= 0.035))
        if len(ys):
            c_idx = np.clip(np.rint(np.clip(lum[ys, xs] + self._scale_noise[ys, xs], 0.0, 1.0) * RAMP_LEN).astype(np.int32), 1, RAMP_LEN)
            for i in range(len(ys)):
                r, c = int(ys[i]), int(xs[i])
                p.setPen(QColor(int(arr[r, c, 0]), int(arr[r, c, 1]), int(arr[r, c, 2]), int(a_ch[r, c])))
                p.drawText(QPointF(off_x + c * cell_w, off_y + (r + 0.85) * cell_h), RAMP[int(c_idx[i])])

        p.end()
        self._apply_glow(img)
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
        elif k == Qt.Key.Key_R:
            self._elapsed = 0.0
            self._growth_bonus = 0.0
            self._last_wake = 0.0
            self._ripples.clear()
            self._pellets.clear()
            self._paused = False
            self._last_tick = time.perf_counter()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        box = min(self.width(), self.height()) * 0.98
        off_x = (self.width() - box) * 0.5
        off_y = (self.height() - box) * 0.5
        sc = box / LOGICAL
        lx = (event.position().x() - off_x) / sc
        ly = (event.position().y() - off_y) / sc

        self._growth_bonus = min(1.0, self._growth_bonus + CONFIG["feed_boost"])
        for _ in range(5):
            ang = random.uniform(0, math.tau)
            dist = random.uniform(0, 24.0)
            self._pellets.append([lx + math.cos(ang) * dist, ly + math.sin(ang) * dist, 0.0, random.uniform(1.4, 2.2)])
        for k in range(3):
            self._ripples.append([
                lx, ly, 4.0 + k * 8.0, 95.0 + k * 34.0, -k * 0.12, 1.8 + k * 0.25,
                0.34 - k * 0.08, 1.5, (210, 168, 108) if k % 2 == 0 else (156, 184, 202),
            ])


def main() -> None:
    app = QApplication(sys.argv)
    w = PecesKoiWidget()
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
