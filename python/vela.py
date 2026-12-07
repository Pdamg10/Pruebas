"""Vela — Fósforo, vela que tiembla y cae, e incendio ASCII (PyQt6 + NumPy).

Todo el campo luminoso, la vela rotando por gravedad y el ruido turbulento del
incendio están 100% vectorizados en NumPy para máxima fluidez.

Controles:
    Mover mouse -> brisa que inclina la llama / fuego
    Click       -> chispas / brasas extra
    Espacio     -> pausar / reanudar
    R           -> repetir desde el fósforo
    Esc         -> salir
"""

from __future__ import annotations

import math
import os
import random
import sys
import time

import numpy as np
from PyQt6.QtCore import QPointF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QImage, QKeyEvent, QMouseEvent, QPainter
from PyQt6.QtWidgets import QApplication, QWidget

# ---------------------------------------------------------------------------
# Configuración personalizable
# ---------------------------------------------------------------------------

CONFIG = {
    "cols": 96,
    "rows": 56,
    "ramp": " .,:;-=+*#%@",
    "speed": 1.0,
    "shake_intensity": 1.0,
    "fall_direction": 1,  # 1 = cae a la derecha, -1 = izquierda
    "interactive_wind": True,
    "ember_count": 150,
}

COLS = CONFIG["cols"]
ROWS = CONFIG["rows"]
RAMP = CONFIG["ramp"]
RAMP_LEN = len(RAMP) - 1
EMBER_CHARS = [".", "·", "*", "+", "'", "~", "^"]


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _smoothstep_scalar(e0: float, e1: float, x: float) -> float:
    u = _clamp((x - e0) / (e1 - e0))
    return u * u * (3.0 - 2.0 * u)


def _smoothstep_arr(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    u = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _ease_in_out_cubic(t: float) -> float:
    u = _clamp(t)
    return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def _hash2(ix: np.ndarray, iy: np.ndarray) -> np.ndarray:
    n = (ix.astype(np.uint32) * np.uint32(374761393) + iy.astype(np.uint32) * np.uint32(668265263))
    n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
    n = n ^ (n >> np.uint32(16))
    return n.astype(np.float32) * (1.0 / 4294967296.0)


def _value_noise(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    ix = np.floor(x).astype(np.int32)
    iy = np.floor(y).astype(np.int32)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy)
    b = _hash2(ix + 1, iy)
    c = _hash2(ix, iy + 1)
    d = _hash2(ix + 1, iy + 1)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def _fbm_fire(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return (
        0.55 * _value_noise(x, y)
        + 0.30 * _value_noise(x * 2.1 + 7.3, y * 2.1 - 3.1)
        + 0.15 * _value_noise(x * 4.3 - 2.4, y * 4.3 + 5.7)
    )


class VelaAsciiWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Vela — Incendio ASCII")
        self.setStyleSheet("background-color: #000000;")
        self.setMouseTracking(True)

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

        # Precomputed grid coordinates for 100% vectorized field math
        self._grid_r, self._grid_c = np.mgrid[0:ROWS, 0:COLS].astype(np.float32)
        rng = np.random.default_rng(777)
        self._cell_noise = (rng.random((ROWS, COLS), dtype=np.float32) - 0.5) * 0.08

        py_rng = random.Random(777)
        self._embers = [
            (
                py_rng.uniform(0, COLS),
                py_rng.uniform(0, ROWS),
                py_rng.uniform(-2.25, 2.25),
                -py_rng.uniform(5.5, 18.0),
                py_rng.uniform(0, math.tau),
                py_rng.choice(EMBER_CHARS),
            )
            for _ in range(CONFIG["ember_count"])
        ]
        self._impact_sparks: list[tuple[float, float, float, float, float, float, str]] = []
        self._init_impact_sparks()
        self._click_embers: list[list[float | str]] = []

        self._wind = 0.0
        self._smooth_wind = 0.0
        self._elapsed = 0.0
        self._paused = False
        self._last_tick = time.perf_counter()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def _init_impact_sparks(self) -> None:
        rng = random.Random(404)
        hit_x = COLS * 0.5 + (1 if CONFIG["fall_direction"] >= 0 else -1) * 18.0
        hit_y = 45.5
        self._impact_sparks = []
        for _ in range(160):
            ang = -math.pi * rng.uniform(0.08, 0.92)
            spd = rng.uniform(8.0, 42.0)
            self._impact_sparks.append((
                hit_x + rng.uniform(-5, 5),
                hit_y + rng.uniform(-1.5, 1.5),
                math.cos(ang) * spd,
                math.sin(ang) * spd * 0.85,
                rng.uniform(0.7, 2.1),
                rng.uniform(0.0, 0.25),
                rng.choice(EMBER_CHARS),
            ))

    def _add_flame(
        self,
        rgb: np.ndarray,
        fx: float,
        fy: float,
        h: float,
        w: float,
        lean: float,
        intensity: float,
        t: float,
    ) -> None:
        if intensity <= 0.01:
            return
        dy = fy - self._grid_r
        v = np.clip(dy / h, 0.0, 1.3)
        sway = (lean + np.sin(t * 8.2 - v * 4.4) * 0.65 + np.sin(t * 14.5 - v * 7.2) * 0.28) * (v ** 1.3)
        half_w = np.maximum(0.25, w * np.sin(np.clip(v, 0.0, 1.0) * math.pi) * (1.28 - 0.55 * v))
        dx = (self._grid_c - (fx + sway)) / half_w
        dist2 = dx * dx + ((v - 0.34) * 1.15) ** 2 * 0.25
        mask = (dy >= -1.5) & (dy <= h * 1.3) & (dist2 <= 1.8)
        core = np.where(mask, np.exp(-dist2 * 2.6) * (1.0 - _smoothstep_arr(0.85, 1.15, v)) * intensity, 0.0)

        hot = (v < 0.32) & (np.abs(dx) < 0.55)
        mid = (~hot) & (v < 0.68)

        cr = np.where(hot, 1.05, np.where(mid, 1.05, 0.95)) * core
        cg = np.where(hot, 0.96, np.where(mid, 0.76 - 0.35 * v, 0.26)) * core
        cb = np.where(hot, 0.78, np.where(mid, 0.28 - 0.22 * v, 0.06)) * core
        rgb[:, :, 0] += cr
        rgb[:, :, 1] += cg
        rgb[:, :, 2] += cb

    def _compute_scene(self, t: float) -> np.ndarray:
        rgb = np.zeros((ROWS, COLS, 3), dtype=np.float32)
        C, R = self._grid_c, self._grid_r

        cx = COLS * 0.5
        pivot_y = 47.0
        candle_h = 23.0
        candle_hw = 7.6
        aspect = 0.64

        match_vis = _smoothstep_scalar(0.4, 0.9, t) * (1.0 - _smoothstep_scalar(3.25, 3.85, t))
        match_travel = _ease_in_out_cubic((t - 0.65) / 2.55)
        mx = 14.0 + (cx - 14.0) * match_travel
        my = 44.0 - (44.0 - (pivot_y - candle_h - 1.2)) * match_travel - math.sin(match_travel * math.pi) * 7.5

        candle_lit = _smoothstep_scalar(3.15, 4.1, t)
        candle_vis = 1.0 - _smoothstep_scalar(8.75, 9.6, t)

        direction = 1.0 if CONFIG["fall_direction"] >= 0 else -1.0
        tilt_rad = 0.0
        if 6.9 < t < 7.65:
            wob = (t - 6.9) / 0.75
            tilt_rad = math.sin(wob * math.pi * 3.5) * 0.14 * wob + direction * 0.08 * wob
        elif t >= 7.65:
            fall_p = _clamp((t - 7.65) / 0.80)
            tilt_rad = direction * (0.08 + (fall_p * fall_p) * (math.pi * 0.48))

        flicker = 0.92 + 0.08 * math.sin(t * 11.3) + 0.05 * math.sin(t * 19.7)
        wind_lean = (self._smooth_wind * 2.2 if CONFIG["interactive_wind"] else 0.0) - (
            direction * 2.8 if 7.65 < t < 8.55 else 0.0
        )

        # 1) Tilting / falling candle body
        cos_a, sin_a = math.cos(tilt_rad), math.sin(tilt_rad)
        wick_x = cx + (candle_h * sin_a) / aspect
        wick_y = pivot_y - candle_h * cos_a
        if candle_vis > 0.01:
            light_str = (0.09 + 0.96 * candle_lit * flicker + 0.22 * match_vis * match_travel) * candle_vis
            dx = (C - cx) * aspect
            dy = R - pivot_y
            along = dx * sin_a - dy * cos_a
            perp = dx * cos_a + dy * sin_a
            v = 1.0 - along / candle_h
            local_hw = np.maximum(0.2, candle_hw * aspect * (1.0 - 0.14 * v))
            nx = perp / local_hw
            in_body = (along >= 0.0) & (along <= candle_h) & (np.abs(nx) <= 1.0)
            cyl = np.sqrt(np.maximum(0.0, 1.0 - nx * nx))
            vert_fall = np.exp(-np.clip(v, 0.0, 1.0) * 2.15)
            rim = np.exp(-(((v - 0.05) / 0.09) ** 2)) * 0.52
            drip = np.where(v < 0.25, 0.08 * np.sin(nx * 9.0 + v * 12.0), 0.0)
            lum = np.where(in_body, np.clip((vert_fall * 0.85 + rim + drip) * (0.36 + 0.64 * cyl) * light_str, 0.0, 1.15), 0.0)
            v_c = np.clip(v, 0.0, 1.0)
            rgb[:, :, 0] += lum * (1.06 - 0.14 * v_c)
            rgb[:, :, 1] += lum * (0.82 - 0.44 * v_c)
            rgb[:, :, 2] += lum * (0.48 - 0.36 * v_c)

        # 2) Match flame traveling in
        if match_vis > 0.01:
            self._add_flame(rgb, mx, my, 6.2, 2.4, -0.6 + wind_lean * 0.4, match_vis * 1.05 * flicker, t)
            d = np.hypot((C - mx) * 0.65, R - (my - 2.0))
            h = np.exp(-(d * d) * 0.06) * 0.28 * match_vis
            rgb[:, :, 0] += h
            rgb[:, :, 1] += h * 0.52
            rgb[:, :, 2] += h * 0.16

        # 3) Candle wick flame
        flame_vis = candle_lit * (1.0 - _smoothstep_scalar(8.55, 9.25, t))
        if flame_vis > 0.01:
            gh = 4.5 + 8.5 * _smoothstep_scalar(3.2, 5.2, t)
            gw = 2.0 + 2.3 * _smoothstep_scalar(3.2, 5.2, t)
            self._add_flame(rgb, wick_x, wick_y - 0.4, gh, gw, wind_lean, flame_vis * 1.15 * flicker, t)
            halo_r = 14.0 + 4.0 * _smoothstep_scalar(3.5, 6.0, t)
            d = np.hypot((C - wick_x) * 0.62, R - (wick_y - 3.0))
            h = np.exp(-(d * d) / (halo_r * 4.5)) * 0.26 * flame_vis * flicker
            rgb[:, :, 0] += h * 1.05
            rgb[:, :, 1] += h * 0.56
            rgb[:, :, 2] += h * 0.18

        # 4) Floor impact fireball shockwave (t = 8.42 -> 10.6s)
        impact_age = t - 8.42
        if 0.0 < impact_age < 2.2:
            env = _smoothstep_scalar(0.0, 0.18, impact_age) * (1.0 - _smoothstep_scalar(0.95, 2.15, impact_age))
            exp_r = 3.5 + _ease_in_out_cubic(impact_age / 1.45) * 62.0
            hit_cx = cx + direction * 16.0
            hit_cy = 44.5
            d = np.hypot((C - hit_cx) * 0.65, R - hit_cy)
            ring = np.exp(-(((d - exp_r) / 4.4) ** 2)) * 1.05
            core = np.exp(-(d * d) / (exp_r * exp_r * 0.42 + 10.0)) * 0.85
            turb = 0.72 + 0.45 * _fbm_fire(C * 0.12, R * 0.12 + t * 3.5)
            val = (ring + core) * turb * env
            hot = _smoothstep_arr(0.55, 1.05, val)
            rgb[:, :, 0] += val * 1.12
            rgb[:, :, 1] += val * (0.58 + 0.36 * hot)
            rgb[:, :, 2] += val * (0.20 + 0.52 * hot)

        # 5) Spreading turbulent ASCII wildfire (t >= 8.55s)
        fire_age = t - 8.55
        if fire_age > 0.0:
            fire_power = _smoothstep_scalar(0.0, 1.35, fire_age)
            origin_x = cx + direction * 14.0
            spread_hw = 10.0 + _ease_in_out_cubic(fire_age / 1.65) * (COLS * 1.05)
            floor_y = ROWS - 4.0

            h_up = (floor_y - R) / (ROWS * 0.62)
            spread_mask = 1.0 - _smoothstep_arr(spread_hw - 14.0, spread_hw, np.abs(C - origin_x))
            wx = C * 0.11 - self._smooth_wind * h_up * 0.6
            wy = R * 0.13 + t * 4.4
            n = _fbm_fire(wx, wy)

            band_rip = 0.78 + 0.22 * np.sin(R * 1.5 - t * 6.0 + n * 4.0)
            bot_fade = 1.0 - _smoothstep_arr(floor_y, ROWS + 1.0, R) * 0.55
            floor_heat = (0.78 + 0.45 * n) * band_rip * bot_fade

            flame_h = 0.46 + 0.58 * _fbm_fire(C * 0.08 + 3.1, np.full_like(C, t * 1.65))
            decay = 1.0 - h_up / np.maximum(0.15, flame_h)
            upper_heat = np.clip(decay * 1.28 + (n - 0.44) * 0.85, 0.0, 1.25)

            heat = np.where(R >= floor_y - 5.0, floor_heat, np.where(R >= 4.0, upper_heat, 0.0))
            inten = heat * spread_mask * fire_power

            hi_m = inten > 0.82
            md_m = (~hi_m) & (inten > 0.42)
            u_hi = np.clip((inten - 0.82) / 0.35, 0.0, 1.0)
            u_md = np.clip((inten - 0.42) / 0.40, 0.0, 1.0)
            u_lo = np.clip(inten / 0.42, 0.0, 1.0)

            cr = np.where(hi_m, 1.10, np.where(md_m, 0.92 + 0.18 * u_md, 0.92 * u_lo))
            cg = np.where(hi_m, 0.80 + 0.25 * u_hi, np.where(md_m, 0.30 + 0.50 * u_md, 0.28 * u_lo * u_lo))
            cb = np.where(hi_m, 0.42 + 0.52 * u_hi, np.where(md_m, 0.06 + 0.34 * u_md, 0.04 * u_lo * u_lo))
            m = inten >= 0.03
            rgb[:, :, 0] += np.where(m, cr, 0.0)
            rgb[:, :, 1] += np.where(m, cg, 0.0)
            rgb[:, :, 2] += np.where(m, cb, 0.0)

        return rgb

    def _camera_shake(self, t: float) -> tuple[float, float]:
        amp = 0.0
        if 6.8 < t < 8.55:
            amp += _smoothstep_scalar(6.8, 8.35, t) * 14.0
        if 8.42 <= t < 9.9:
            amp += math.exp(-(t - 8.42) * 2.6) * 26.0
        if t >= 9.2:
            amp += 1.4 * _smoothstep_scalar(9.2, 10.2, t)
        amp *= CONFIG["shake_intensity"]
        if amp <= 0.05:
            return 0.0, 0.0
        sx = (math.sin(t * 53.0) * 0.6 + math.cos(t * 89.0) * 0.4) * amp
        sy = (math.cos(t * 61.0) * 0.6 + math.sin(t * 97.0) * 0.4) * amp * 0.82
        return sx, sy

    def _grid_metrics(self, w: int, h: int) -> tuple[float, float, float, float, int]:
        aspect = 0.64
        cell_h = min((h * 0.96) / ROWS, ((w * 0.96) / COLS) / aspect)
        cell_w = cell_h * aspect
        off_x = (w - COLS * cell_w) * 0.5
        off_y = (h - ROWS * cell_h) * 0.5
        font_px = max(7, int(round(cell_h * 0.94)))
        return cell_w, cell_h, off_x, off_y, font_px

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, now - self._last_tick)
        self._last_tick = now
        self._smooth_wind += (self._wind - self._smooth_wind) * min(1.0, dt * 5.0)
        if not self._paused:
            self._elapsed += dt * CONFIG["speed"]
            for sp in self._click_embers:
                sp[4] = float(sp[4]) + dt
                sp[0] = float(sp[0]) + float(sp[2]) * dt
                sp[1] = float(sp[1]) + float(sp[3]) * dt
                sp[3] = float(sp[3]) - 4.0 * dt
            self._click_embers = [sp for sp in self._click_embers if float(sp[4]) < float(sp[5])]
        self.update()

    def render_to_painter(self, p: QPainter, w: int, h: int, t: float) -> None:
        rgb = self._compute_scene(t)
        sx, sy = self._camera_shake(t)

        p.fillRect(0, 0, w, h, QColor(0, 0, 0))
        cell_w, cell_h, off_x, off_y, font_px = self._grid_metrics(w, h)
        font = QFont("Monospace", 10, QFont.Weight.Bold)
        font.setPixelSize(font_px)
        font.setStyleHint(QFont.StyleHint.TypeWriter)
        p.setFont(font)

        p.save()
        p.translate(sx, sy)

        lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
        ys, xs = np.nonzero(lum >= 0.03)
        if len(ys):
            char_idx = np.clip(np.rint(np.clip(lum[ys, xs] + self._cell_noise[ys, xs], 0.0, 1.0) * RAMP_LEN).astype(np.int32), 1, RAMP_LEN)
            rr = np.clip(rgb[ys, xs, 0] * 255.0, 0, 255).astype(np.uint8)
            gg = np.clip(rgb[ys, xs, 1] * 255.0, 0, 255).astype(np.uint8)
            bb = np.clip(rgb[ys, xs, 2] * 255.0, 0, 255).astype(np.uint8)
            for i in range(len(ys)):
                p.setPen(QColor(int(rr[i]), int(gg[i]), int(bb[i])))
                p.drawText(
                    QPointF(off_x + int(xs[i]) * cell_w, off_y + (int(ys[i]) + 0.85) * cell_h),
                    RAMP[int(char_idx[i])],
                )

        # Impact sparks
        hit_age = t - 8.42
        if 0.0 < hit_age < 2.2:
            for x0, y0, vx, vy, life, delay, ch in self._impact_sparks:
                a = hit_age - delay
                if a < 0.0 or a > life:
                    continue
                prog = a / life
                cx = x0 + vx * a
                cy = y0 + vy * a + 18.0 * a * a
                if 0.0 <= cx < COLS and 0.0 <= cy < ROWS:
                    p.setPen(QColor(255, int(215 - 110 * prog), int(130 - 110 * prog), int(242 * (1.0 - prog))))
                    p.drawText(QPointF(off_x + cx * cell_w, off_y + (cy + 0.85) * cell_h), ch)

        # Floating embers
        ember_vis = _smoothstep_scalar(3.2, 4.5, t)
        wide_fire = _smoothstep_scalar(8.6, 10.0, t)
        if ember_vis > 0.02:
            for ex, ey, vx, vy, ph, ch in self._embers:
                yr = (ey + t * vy) % ROWS
                xr = (ex + t * (vx + self._smooth_wind * 4.0)) % COLS
                if wide_fire < 0.45 and (abs(xr - COLS * 0.5) > 15.0 or yr > 28.0):
                    continue
                tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 5.0 + ph))
                alpha = int(255 * ember_vis * tw * (0.45 + 0.5 * wide_fire))
                p.setPen(QColor(255, 192, 108, alpha))
                p.drawText(QPointF(off_x + xr * cell_w, off_y + (yr + 0.85) * cell_h), ch)

        # Click embers
        for sp in self._click_embers:
            alpha = int(255 * (1.0 - float(sp[4]) / float(sp[5])))
            p.setPen(QColor(255, 215, 130, alpha))
            p.drawText(
                QPointF(off_x + float(sp[0]) * cell_w, off_y + (float(sp[1]) + 0.85) * cell_h),
                str(sp[6]),
            )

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
            self._init_impact_sparks()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._wind = _clamp((event.position().x() / max(1, self.width())) * 2.0 - 1.0, -1.0, 1.0)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        cell_w, cell_h, off_x, off_y, _ = self._grid_metrics(self.width(), self.height())
        gc = (event.position().x() - off_x) / cell_w
        gr = (event.position().y() - off_y) / cell_h
        for _ in range(16):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(4.0, 18.0)
            self._click_embers.append([
                gc, gr, math.cos(ang) * spd, math.sin(ang) * spd - 7.0,
                0.0, random.uniform(0.75, 1.5), random.choice(EMBER_CHARS),
            ])


def main() -> None:
    app = QApplication(sys.argv)
    w = VelaAsciiWidget()
    snap = os.environ.get("LOVE_SNAPSHOT", "").strip()
    if snap and ":" in snap:
        t_s, out = snap.split(":", 1)
        img = QImage(960, 720, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        w.render_to_painter(p, 960, 720, float(t_s))
        p.end()
        img.save(out.strip())
        return
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
