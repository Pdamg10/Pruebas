"""Neo Galaxia — Espiral Cósmica Neón (PyQt6 + NumPy).

Recreación fiel y animada de `neo galaxia.webm` con paridad 1:1 respecto a
`web/neo_galaxia.html`:
- Espacio profundo `#03030b` con estrellas parpadeantes de fondo.
- Nube exterior de polvo cósmico violáceo en disco inclinado (`TILT = 0.45`).
- Brazos espirales (por defecto 4, editable con `B`) que nacen progresivamente
  desde el núcleo dorado hacia magenta, violeta eléctrico y puntas azul cian.
- Núcleo galáctico blanco-dorado incandescente (`#fff3c4`), destellos estelares
  y bloom óptico HDR en float32.

Controles:
    Arrastrar -> inclinar y rotar la galaxia en tiempo real
    V         -> alternar Modo 1 (Espiral 3D) y Modo 2 (Neon Galaxy Cenital con anillos)
    1..6      -> cambiar paleta cósmica (Neo Galaxia, Andrómeda, Supernova, Esmeralda, Dorada, Violeta)
    B         -> cambiar cantidad de brazos espirales (2..6)
    G         -> activar / desactivar bloom óptico
    Click     -> estallido supernova de estrellas
    Espacio   -> pausar / reanudar
    R         -> regenerar nacimiento de la galaxia desde cero
    Esc       -> salir
"""

from __future__ import annotations

import math
import random
import time

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QImage, QKeyEvent, QMouseEvent, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from love_core import center_window, clamp, ease_out_cubic, run_scene_app, smoothstep

RW = 720
RH = 520
FX = RW * 0.5
FY = RH * 0.5

PRESET_ORDER = ["neo", "andromeda", "supernova", "emerald", "golden", "void"]

PRESETS: dict[str, dict[str, str]] = {
    "neo": {"name": "Neo Galaxia", "core": "#fff0a6", "mid": "#ff3cb4", "outer": "#3898ff", "dust": "#6b38ff", "bg": "#03030b"},
    "andromeda": {"name": "Andrómeda Cian", "core": "#ffffff", "mid": "#38bdf8", "outer": "#818cf8", "dust": "#1d4ed8", "bg": "#020612"},
    "supernova": {"name": "Supernova Carmesí", "core": "#fff5c0", "mid": "#ff4d6d", "outer": "#9d174d", "dust": "#be123c", "bg": "#090208"},
    "emerald": {"name": "Nebulosa Esmeralda", "core": "#ecfccb", "mid": "#34d399", "outer": "#0ea5e9", "dust": "#059669", "bg": "#020a0a"},
    "golden": {"name": "Vía Láctea Dorada", "core": "#fffbeb", "mid": "#fbbf24", "outer": "#c084fc", "dust": "#92400e", "bg": "#060409"},
    "void": {"name": "Agujero Violeta", "core": "#f5d0fe", "mid": "#a855f7", "outer": "#22d3ee", "dust": "#581c87", "bg": "#05020d"},
}


def _hex_rgb01(hex_str: str) -> np.ndarray:
    s = hex_str.lstrip("#").strip()
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    n = int(s[:6], 16)
    return np.array([((n >> 16) & 255) / 255.0, ((n >> 8) & 255) / 255.0, (n & 255) / 255.0], dtype=np.float32)


def _splat_dots(buf: np.ndarray, x: np.ndarray, y: np.ndarray, color: np.ndarray, radius: int = 1) -> None:
    """Acumula puntos aditivos (1px o 2x2 / cruz suave) en buffer HDR."""
    ix = np.rint(x + FX).astype(np.int32)
    iy = np.rint(y + FY).astype(np.int32)
    offsets = [(0, 0, 1.0)] if radius <= 0 else [(0, 0, 1.0), (1, 0, 0.45), (-1, 0, 0.45), (0, 1, 0.45), (0, -1, 0.45)]
    for dx, dy, wgt in offsets:
        px = ix + dx
        py = iy + dy
        ok = (px >= 0) & (px < RW) & (py >= 0) & (py < RH)
        if not np.any(ok):
            continue
        idx = py[ok] * RW + px[ok]
        c_ok = (color[ok] if color.ndim == 2 else np.broadcast_to(color, (ix.shape[0], 3))[ok]) * wgt
        for ch in range(3):
            buf[..., ch] += np.bincount(idx, weights=c_ok[:, ch], minlength=RW * RH).reshape(RH, RW)


class NeoGalaxiaWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Neo Galaxia — Espiral Cósmica")
        center_window(self, 960, 690, max_h=780)

        self._preset_key = "neo"
        self._view_mode = "3d"  # "3d" (original) | "cenital" (Neon Galaxy cenital + anillos)
        self._arm_count = 4
        self._twist = 5.5
        self._tilt = 0.45
        self._squash = 0.55
        self._glow_enabled = True
        self._paused = False
        self._elapsed = 0.0
        self._rot_offset = 0.0
        self._drag = False
        self._last_pos = QPointF()
        self._last_tick = time.perf_counter()

        self._bursts: list[list[float]] = []
        self._init_galaxy_data()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(16)

    def _init_galaxy_data(self) -> None:
        rng = np.random.default_rng(7)

        # Estrellas de fondo fijas en espacio profundo
        n_bg = 180
        self._bg_x = rng.uniform(-FX + 6, FX - 6, n_bg).astype(np.float32)
        self._bg_y = rng.uniform(-FY + 6, FY - 6, n_bg).astype(np.float32)
        self._bg_ph = rng.uniform(0.0, math.tau, n_bg).astype(np.float32)
        self._bg_spd = rng.uniform(1.2, 2.8, n_bg).astype(np.float32)
        self._bg_sz = rng.uniform(0.4, 1.0, n_bg).astype(np.float32)

        # Polvo cósmico exterior (820 partículas)
        n_dust = 820
        r_d = np.abs(rng.normal(0.0, 125.0, n_dust)).astype(np.float32)
        a_d = rng.uniform(0.0, math.tau, n_dust).astype(np.float32)
        self._dust_x = r_d * np.cos(a_d)
        self._dust_y = r_d * np.sin(a_d)
        self._dust_v = rng.uniform(0.32, 0.78, n_dust).astype(np.float32)

        # Brazos espirales (960 muestras × arm_count = 3,840 estrellas)
        count = 960
        k_arr = np.repeat(np.arange(self._arm_count, dtype=np.float32), count)
        d_arr = np.tile(np.arange(count, dtype=np.float32) / count, self._arm_count)
        ang = k_arr * (math.tau / self._arm_count) + d_arr * self._twist
        r = 10.0 + d_arr * 275.0
        spread = 4.0 + d_arr * 28.0
        self._arm_x = (r * np.cos(ang) + rng.normal(0.0, 1.0, d_arr.shape) * spread).astype(np.float32)
        self._arm_y = (r * np.sin(ang) + rng.normal(0.0, 1.0, d_arr.shape) * spread).astype(np.float32)
        self._arm_d = d_arr.astype(np.float32)
        self._arm_v = rng.uniform(0.55, 1.0, d_arr.shape).astype(np.float32)

        # Núcleo denso (320 estrellas)
        n_core = 320
        rc = np.abs(rng.normal(0.0, 26.0, n_core)).astype(np.float32)
        ac = rng.uniform(0.0, math.tau, n_core).astype(np.float32)
        self._core_x = rc * np.cos(ac)
        self._core_y = rc * np.sin(ac)
        self._core_w = np.clip(1.0 - rc / 65.0, 0.25, 1.0).astype(np.float32)

        # Destellos blancos grandes (52)
        n_sp = 52
        rsp = np.abs(rng.normal(0.0, 145.0, n_sp)).astype(np.float32)
        asp = rng.uniform(0.0, math.tau, n_sp).astype(np.float32)
        self._sp_x = rsp * np.cos(asp)
        self._sp_y = rsp * np.sin(asp)
        self._sp_ph = rng.uniform(0.0, math.tau, n_sp).astype(np.float32)

        # Halo central precomputado (sol galáctico #fff3c4)
        yy, xx = np.mgrid[0:RH, 0:RW].astype(np.float32)
        dist = np.hypot(xx - FX, yy - FY)
        self._core_sun = np.exp(-((dist / 17.0) ** 2))[..., None] * 1.45
        self._core_aura = np.exp(-((dist / 64.0) ** 2))[..., None] * 0.42

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt
            alive: list[list[float]] = []
            for b in self._bursts:
                b[4] += dt
                if b[4] < b[5]:
                    b[0] += b[2] * dt
                    b[1] += b[3] * dt
                    b[2] *= 0.98
                    b[3] *= 0.98
                    alive.append(b)
            self._bursts = alive
        self.update()

    def _place(self, x: np.ndarray, y: np.ndarray, spin: float) -> tuple[np.ndarray, np.ndarray]:
        cs, sn = math.cos(spin), math.sin(spin)
        rx = x * cs - y * sn
        ry = (x * sn + y * cs) * self._squash
        ct, st = math.cos(self._tilt), math.sin(self._tilt)
        return rx * ct - ry * st, rx * st + ry * ct

    @staticmethod
    def _blur_hdr(arr: np.ndarray, radius: int, passes: int = 2) -> np.ndarray:
        out = arr
        k = 2 * radius + 1
        inv_k = 1.0 / k
        for _ in range(passes):
            pad_x = np.pad(out, ((0, 0), (radius, radius), (0, 0)), mode="edge")
            cs_x = np.cumsum(pad_x, axis=1, dtype=np.float32)
            cs_x = np.concatenate([np.zeros((out.shape[0], 1, 3), dtype=np.float32), cs_x], axis=1)
            out = (cs_x[:, k:, :] - cs_x[:, :-k, :]) * inv_k

            pad_y = np.pad(out, ((radius, radius), (0, 0), (0, 0)), mode="edge")
            cs_y = np.cumsum(pad_y, axis=0, dtype=np.float32)
            cs_y = np.concatenate([np.zeros((1, out.shape[1], 3), dtype=np.float32), cs_y], axis=0)
            out = (cs_y[k:, :, :] - cs_y[:-k, :, :]) * inv_k
        return out

    def render_frame(self, w: int, h: int, t: float) -> QImage:
        preset = PRESETS[self._preset_key]
        c_core = _hex_rgb01(preset["core"])
        c_mid = _hex_rgb01(preset["mid"])
        c_outer = _hex_rgb01(preset["outer"])
        c_dust = _hex_rgb01(preset["dust"])
        c_bg = _hex_rgb01(preset["bg"])

        buf = np.zeros((RH, RW, 3), dtype=np.float32)
        is_cenital = self._view_mode == "cenital"
        spin = (-t * 0.24 if is_cenital else t * 0.16) + self._rot_offset
        scale_c = 0.72 if is_cenital else 1.0

        # 1) Estrellas de fondo (0.0 -> 1.0s)
        bg_p = smoothstep(0.0, 1.0, t)
        if bg_p > 0.01:
            tw = (0.35 + 0.65 * (0.5 + 0.5 * np.sin(t * self._bg_spd + self._bg_ph))) * self._bg_sz * bg_p
            bg_col = np.array([0.92, 0.94, 1.0], dtype=np.float32)[None, :] * tw[:, None] * 0.9
            _splat_dots(buf, self._bg_x, self._bg_y, bg_col, radius=0)

        if is_cenital:
            reveal = ease_out_cubic(clamp(t / 3.4))
            growth = (0.72 + 0.28 * reveal) * scale_c
            c_violet = 0.48 * c_mid + 0.52 * np.array([0.58, 0.20, 0.92], dtype=np.float32)
            c_magenta = 0.65 * c_mid + 0.35 * np.array([0.91, 0.27, 0.82], dtype=np.float32)
            c_cyan = 0.55 * c_outer + 0.45 * np.array([0.34, 0.96, 0.92], dtype=np.float32)
            c_gold = 0.55 * c_core + 0.45 * np.array([1.0, 0.87, 0.44], dtype=np.float32)

            if reveal > 0.01:
                ax, ay = self._place(self._arm_x * growth, self._arm_y * growth, spin)
                dm = self._arm_d
                vm = (self._arm_v * reveal)[:, None]
                t1 = np.clip(dm / 0.28, 0.0, 1.0)[:, None]
                t2 = np.clip((dm - 0.28) / 0.72, 0.0, 1.0)[:, None]
                col = np.where(
                    dm[:, None] < 0.28,
                    c_gold[None, :] * (1.0 - t1) + c_magenta[None, :] * t1,
                    c_magenta[None, :] * (1.0 - t2) + c_violet[None, :] * t2,
                )
                cyan_mask = (np.arange(len(dm)) % 6) == 0
                col[cyan_mask & (dm < 0.48)] = c_cyan
                _splat_dots(buf, ax, ay, col * (vm * 0.72), radius=1)

                cx, cy = self._place(self._core_x * growth * 1.15, self._core_y * growth * 1.15, spin * 1.15)
                ccol = np.where((np.arange(len(cx)) % 3 == 0)[:, None], c_cyan[None, :], c_gold[None, :])
                _splat_dots(buf, cx, cy, ccol * (self._core_w[:, None] * 0.9 * reveal), radius=1)

                sun_col = (0.55 * np.array([1.0, 0.97, 0.84], dtype=np.float32) + 0.45 * c_gold)[None, None, :]
                buf += self._core_sun * sun_col * reveal + self._core_aura * c_magenta[None, None, :] * (0.42 * reveal)
        else:
            # 2) Polvo cósmico exterior (0.6 -> 2.1s)
            dust_p = ease_out_cubic(clamp((t - 0.6) / 1.5))
            if dust_p > 0.01:
                n_d = max(1, int(len(self._dust_x) * dust_p))
                dx, dy = self._place(self._dust_x[:n_d], self._dust_y[:n_d], spin * 0.75)
                dcol = c_dust[None, :] * (self._dust_v[:n_d, None] * 0.52)
                _splat_dots(buf, dx, dy, dcol, radius=1)

            # 3) Brazos espirales creciendo desde el centro hacia afuera (1.4 -> 6.0s)
            arm_p = ease_out_cubic(clamp((t - 1.4) / 4.6))
            if arm_p > 0.005:
                mask = self._arm_d <= arm_p
                if np.any(mask):
                    ax, ay = self._place(self._arm_x[mask], self._arm_y[mask], spin)
                    dm = self._arm_d[mask]
                    vm = self._arm_v[mask][:, None]
                    t1 = np.clip(dm / 0.45, 0.0, 1.0)[:, None]
                    t2 = np.clip((dm - 0.45) / 0.55, 0.0, 1.0)[:, None]
                    col = np.where(
                        dm[:, None] < 0.45,
                        c_core[None, :] * (1.0 - t1) + c_mid[None, :] * t1,
                        c_mid[None, :] * (1.0 - t2) + c_outer[None, :] * t2,
                    )
                    _splat_dots(buf, ax, ay, col * (vm * 0.62), radius=1)

            # 4) Núcleo galáctico + sol central (4.6 -> 6.4s)
            core_p = ease_out_cubic(clamp((t - 4.6) / 1.8))
            if core_p > 0.01:
                n_c = max(1, int(len(self._core_x) * core_p))
                cx, cy = self._place(self._core_x[:n_c], self._core_y[:n_c], spin * 1.15)
                ccol = c_core[None, :] * (self._core_w[:n_c, None] * 0.85)
                _splat_dots(buf, cx, cy, ccol, radius=1)

                sp_p = smoothstep(5.4, 6.8, t)
                if sp_p > 0.01:
                    spx, spy = self._place(self._sp_x, self._sp_y, spin)
                    stw = (0.45 + 0.55 * np.sin(t * 3.2 + self._sp_ph)) * sp_p
                    spcol = np.array([1.0, 0.98, 1.0], dtype=np.float32)[None, :] * (stw[:, None] * 1.25)
                    _splat_dots(buf, spx, spy, spcol, radius=1)

                sun_col = (0.55 * np.array([1.0, 0.96, 0.80], dtype=np.float32) + 0.45 * c_core)[None, None, :]
                buf += self._core_sun * sun_col * core_p + self._core_aura * c_mid[None, None, :] * (0.45 * core_p)

        # 5) Estallidos supernova interactivos por click
        if self._bursts:
            bx = np.array([b[0] for b in self._bursts], dtype=np.float32)
            by = np.array([b[1] for b in self._bursts], dtype=np.float32)
            ba = np.array([clamp(1.0 - b[4] / b[5]) for b in self._bursts], dtype=np.float32)[:, None]
            bcol = (0.5 * c_core + 0.5 * c_mid)[None, :] * (ba * 1.4)
            _splat_dots(buf, bx, by, bcol, radius=1)

        # Bloom óptico HDR multi-escala
        if self._glow_enabled:
            down2 = buf.reshape(RH // 2, 2, RW // 2, 2, 3).mean(axis=(1, 3))
            mid = self._blur_hdr(down2, radius=4, passes=2).repeat(2, axis=0).repeat(2, axis=1)
            down4 = down2.reshape(RH // 4, 2, RW // 4, 2, 3).mean(axis=(1, 3))
            wide = self._blur_hdr(down4, radius=6, passes=3).repeat(4, axis=0).repeat(4, axis=1)
            buf = buf + mid * 1.15 + wide * 1.95

        out = (2.1 * buf) / (1.0 + 2.1 * buf) + c_bg[None, None, :]
        out_u8 = np.ascontiguousarray(np.clip(out * 255.0, 0.0, 255.0).astype(np.uint8))
        img = QImage(out_u8.data, RW, RH, RW * 3, QImage.Format.Format_RGB888).copy()
        if w != RW or h != RH:
            img = img.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)

        if is_cenital:
            reveal_p = smoothstep(0.2, 2.8, t)
            if reveal_p > 0.01:
                qp = QPainter(img)
                qp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                cx_f, cy_f = img.width() * 0.5, img.height() * 0.5
                base_r = min(img.width(), img.height()) * 0.36
                qp.save()
                qp.translate(cx_f, cy_f)
                qp.rotate(math.degrees(self._tilt))
                qp.scale(1.0, self._squash)
                for idx_r, frac in enumerate((0.28, 0.56, 0.86)):
                    alpha = int((0.26 - idx_r * 0.04) * reveal_p * 255)
                    pen = QPen(QColor(225, 200, 255, alpha), 1.1)
                    qp.setPen(pen)
                    rr = base_r * frac
                    qp.drawEllipse(QPointF(0.0, 0.0), rr, rr)
                qp.restore()

                font = QFont("Sans Serif", max(13, int(min(img.width(), img.height()) * 0.028)), QFont.Weight.Bold)
                font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 155)
                qp.setFont(font)
                qp.setPen(QColor(248, 244, 255, int(235 * reveal_p)))
                title_y = max(24.0, cy_f - base_r * self._squash - 48.0)
                qp.drawText(QRectF(0, title_y, img.width(), 36), Qt.AlignmentFlag.AlignCenter, "NEON   GALAXY")
                qp.end()
        return img

    def paintEvent(self, _event) -> None:  # noqa: N802
        frame = self.render_frame(self.width(), self.height(), self._elapsed)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.drawImage(0, 0, frame)
        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self._drag = True
        self._last_pos = event.position()
        sx = (event.position().x() / max(1, self.width())) * RW - FX
        sy = (event.position().y() / max(1, self.height())) * RH - FY
        for _ in range(22):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(30.0, 120.0)
            self._bursts.append([sx, sy, math.cos(ang) * spd, math.sin(ang) * spd, 0.0, random.uniform(0.8, 1.6)])

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if not self._drag:
            return
        dx = event.position().x() - self._last_pos.x()
        dy = event.position().y() - self._last_pos.y()
        self._last_pos = event.position()
        self._rot_offset += dx * 0.008
        self._squash = clamp(self._squash + dy * 0.003, 0.28, 0.95)

    def mouseReleaseEvent(self, _event: QMouseEvent) -> None:  # noqa: N802
        self._drag = False

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self.close()
        elif k == Qt.Key.Key_Space:
            self._paused = not self._paused
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_R:
            self._elapsed = 0.0
            self._rot_offset = 0.0
            self._squash = 1.0 if self._view_mode == "cenital" else 0.55
            self._tilt = 0.0 if self._view_mode == "cenital" else 0.45
            self._paused = False
            self._bursts.clear()
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_V:
            self._view_mode = "cenital" if self._view_mode == "3d" else "3d"
            self._squash = 1.0 if self._view_mode == "cenital" else 0.55
            self._tilt = 0.0 if self._view_mode == "cenital" else 0.45
        elif k == Qt.Key.Key_G:
            self._glow_enabled = not self._glow_enabled
        elif k == Qt.Key.Key_B:
            self._arm_count = 2 if self._arm_count >= 6 else self._arm_count + 1
            self._init_galaxy_data()
        elif Qt.Key.Key_1 <= k <= Qt.Key.Key_6:
            self._preset_key = PRESET_ORDER[int(k - Qt.Key.Key_1)]


def main() -> None:
    run_scene_app(NeoGalaxiaWidget, snapshot_size=(960, 690))


if __name__ == "__main__":
    main()
