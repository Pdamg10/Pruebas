"""Lirio de Araña — Higanbana 3D Lumínico (PyQt6 + NumPy).

Escena botánica 3D volumétrica de un solo tallo principal ramificado en 3 flores
equivalente a `web/lirio_arana.html`:
- Cielo nocturno con luna suave y estrellas parpadeantes.
- Un único tallo esmeralda principal que nace desde la base y despliega 2 ramas
  laterales orgánicas sosteniendo 3 flores 3D (o 1 flor central con tecla `N`).
- Cada flor abre 12 pétalos-cinta 3D rizados en 2 coronas intercaladas (6
  exteriores amplios + 6 interiores elevados) con bordes incandescentes y 10
  estambres largos en arco de fuente coronados por anteras doradas luminosas.
- Brasas flotantes, bloom neón multi-escala en float32 HDR y tone-mapping fílmico.

Controles:
    Arrastrar -> rotar ángulo 3D del lirio
    1..6      -> cambiar paleta (Higanbana Rojo, Lirio Azul, Plata Lunar, Amatista, Dorado, Sakura)
    N         -> alternar 3 flores (ramo de un solo tallo) / 1 flor central
    G         -> activar / desactivar bloom óptico
    Click     -> estallido de chispas luminosas
    Espacio   -> pausar / reanudar
    R         -> reiniciar desde el tallo
    Esc       -> salir
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass

import numpy as np
from PyQt6.QtCore import QPointF, Qt, QTimer
from PyQt6.QtGui import QImage, QKeyEvent, QMouseEvent, QPainter
from PyQt6.QtWidgets import QWidget

from love_core import center_window, clamp, ease_out_cubic, run_scene_app, smoothstep

RW = 560
RH = 660
FX = RW * 0.5
FY = RH * 0.56

BG_THEMES: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {
    "crimsonNight": ((0.032, 0.008, 0.022), (0.34, 0.08, 0.14)),
    "midnight": ((0.008, 0.014, 0.036), (0.08, 0.16, 0.34)),
    "violetMoon": ((0.024, 0.008, 0.042), (0.22, 0.10, 0.32)),
    "obsidian": ((0.010, 0.010, 0.014), (0.16, 0.16, 0.20)),
}

PRESET_ORDER = ["crimson", "blue", "lunar", "amethyst", "golden", "sakura"]

PRESETS: dict[str, dict[str, str]] = {
    "crimson": {"name": "Higanbana Rojo", "petal_base": "#b80418", "petal_tip": "#ff1838", "light": "#ffd36e", "bg": "crimsonNight"},
    "blue": {"name": "Lirio Azul", "petal_base": "#1e66ff", "petal_tip": "#66dcff", "light": "#ffe29a", "bg": "midnight"},
    "lunar": {"name": "Plata Lunar", "petal_base": "#7c93b2", "petal_tip": "#f1f5f9", "light": "#fde68a", "bg": "midnight"},
    "amethyst": {"name": "Amatista", "petal_base": "#7e22ce", "petal_tip": "#f08cff", "light": "#fde68a", "bg": "violetMoon"},
    "golden": {"name": "Dorado", "petal_base": "#c2570a", "petal_tip": "#fbbf24", "light": "#fff6c2", "bg": "obsidian"},
    "sakura": {"name": "Sakura", "petal_base": "#c01c64", "petal_tip": "#ffb3d9", "light": "#fff0b8", "bg": "violetMoon"},
}


@dataclass(frozen=True)
class _FlowerHeadSpec:
    head_id: str
    origin: tuple[float, float, float]  # (x, y, z) — y positivo hacia abajo
    base_x: float
    base_z: float
    bow_x: float
    scale: float
    tilt_z: float  # inclinación suave de la flor
    t_offset: float
    angle_shift: float


FLOWER_SPECS: list[_FlowerHeadSpec] = [
    _FlowerHeadSpec("center", (-14.0, -56.0, 0.0), 16.0, 6.0, 6.0, 1.00, -0.05, 0.00, 0.22),
    _FlowerHeadSpec("left", (-136.0, 54.0, -18.0), -16.0, -8.0, -8.0, 0.78, -0.26, 0.45, 0.75),
    _FlowerHeadSpec("right", (134.0, 18.0, 16.0), 20.0, -6.0, 8.0, 0.76, 0.24, 0.72, 1.35),
]


def _hex_rgb01(hex_str: str) -> np.ndarray:
    s = hex_str.lstrip("#").strip()
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    n = int(s[:6], 16)
    return np.array([((n >> 16) & 255) / 255.0, ((n >> 8) & 255) / 255.0, (n & 255) / 255.0], dtype=np.float32)


def _splat(buf: np.ndarray, x: np.ndarray, y: np.ndarray, color: np.ndarray) -> None:
    ix = np.rint(x + FX).astype(np.int32)
    iy = np.rint(y + FY).astype(np.int32)
    ok = (ix >= 0) & (ix < RW) & (iy >= 0) & (iy < RH)
    if not np.any(ok):
        return
    idx = iy[ok] * RW + ix[ok]
    c_ok = color[ok] if color.ndim == 2 else np.broadcast_to(color, (ix.shape[0], 3))[ok]
    for ch in range(3):
        buf[..., ch] += np.bincount(idx, weights=c_ok[:, ch], minlength=RW * RH).reshape(RH, RW)


class LirioAranaWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Lirio de Araña — Higanbana 3D")
        center_window(self, 780, 920, max_h=840)

        rng = np.random.default_rng(1047)

        yy, xx = np.mgrid[0:RH, 0:RW].astype(np.float32)
        mx, my = RW * 0.23, RH * 0.17
        dist = np.hypot(xx - mx, yy - my)
        self._moon_disc = np.clip((40.0 - dist) / 4.5, 0.0, 1.0)[..., None] * 0.52
        self._moon_halo = np.exp(-((dist / 138.0) ** 2))[..., None] * 0.24
        self._sky_grad = (0.55 + 0.45 * (1.0 - yy / RH))[..., None]

        # Estrellas nocturnas
        n_stars = 96
        self._star_x = rng.uniform(-FX + 12, FX - 12, n_stars).astype(np.float32)
        self._star_y = rng.uniform(-FY + 12, FY * 0.58, n_stars).astype(np.float32)
        self._star_ph = rng.uniform(0.0, math.tau, n_stars).astype(np.float32)
        self._star_spd = rng.uniform(1.0, 2.4, n_stars).astype(np.float32)

        # Tallo principal único (de y=282 hasta y=-46) + muestras de ramas laterales
        self._stem_u = np.linspace(0.0, 1.0, 440, dtype=np.float32)
        self._stem_y_full = 282.0 - 328.0 * self._stem_u
        self._branch_u = np.linspace(0.0, 1.0, 190, dtype=np.float32)

        # 12 pétalos-cinta 3D por flor (2 coronas intercaladas: 6 exteriores + 6 interiores)
        self._p_n = 110
        self._p_s = np.linspace(0.0, 1.0, self._p_n, dtype=np.float32)
        u_grid, v_grid = np.meshgrid(
            np.linspace(0.0, 1.0, 128, dtype=np.float32),
            np.linspace(-1.0, 1.0, 15, dtype=np.float32),
            indexing="ij",
        )
        self._u_flat = u_grid.ravel()
        self._v_flat = v_grid.ravel()
        abs_v = np.abs(self._v_flat)
        self._edge_weight = (0.34 + 1.18 * (abs_v ** 3.2) + 0.22 * (abs_v ** 0.14)).astype(np.float32)
        self._sin_pi_u65 = np.sin(math.pi * (self._u_flat ** 0.65)).astype(np.float32)
        self._wave_base = (np.sin(math.tau * (2.0 * self._u_flat + 1.33)) * np.sin(math.pi * self._u_flat)).astype(np.float32)

        # 10 estambres largos arqueados por flor
        self._st_n = 140
        self._st_s = np.linspace(0.0, 1.0, self._st_n, dtype=np.float32)
        self._st_u = np.linspace(0.0, 1.0, 210, dtype=np.float32)

        # Nube suave para cada antera luminosa
        an_n = 56
        an_ang = rng.uniform(0.0, math.tau, an_n).astype(np.float32)
        an_rad = (rng.random(an_n).astype(np.float32) ** 0.72) * 4.8
        self._anther_dx = an_rad * np.cos(an_ang)
        self._anther_dy = an_rad * np.sin(an_ang) * 0.85
        self._anther_dz = rng.normal(0.0, 1.4, an_n).astype(np.float32)
        self._anther_w = np.clip(1.0 - an_rad / 5.2, 0.25, 1.0).astype(np.float32)

        # Brasas / luciérnagas ascendentes
        n_em = 84
        self._em_x0 = rng.uniform(-240.0, 240.0, n_em).astype(np.float32)
        self._em_y0 = rng.uniform(0.0, 580.0, n_em).astype(np.float32)
        self._em_z0 = rng.uniform(-170.0, 170.0, n_em).astype(np.float32)
        self._em_spd = rng.uniform(18.0, 42.0, n_em).astype(np.float32)
        self._em_ph = rng.uniform(0.0, math.tau, n_em).astype(np.float32)
        self._em_tint = rng.uniform(0.0, 1.0, n_em).astype(np.float32)

        self._bursts: list[list[float]] = []

        self._preset_key = "crimson"
        self._flower_count = 3
        self._glow_enabled = True
        self._paused = False
        self._elapsed = 0.0
        self._yaw_offset = 0.0
        self._pitch_offset = 0.0
        self._drag = False
        self._last_pos = QPointF()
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
            alive: list[list[float]] = []
            for b in self._bursts:
                b[4] += dt
                if b[4] < b[5]:
                    b[0] += b[2] * dt
                    b[1] += b[3] * dt
                    b[3] -= 20.0 * dt
                    b[2] *= 0.985
                    alive.append(b)
            self._bursts = alive
        self.update()

    def _project(self, x: np.ndarray, y: np.ndarray, z: np.ndarray, t: float) -> tuple[np.ndarray, np.ndarray]:
        # Órbita frontal suave en 3D para que las 3 flores del ramo siempre luzcan abiertas (+ arrastre libre 360°)
        yaw = 0.30 * math.sin(0.32 * t) + self._yaw_offset
        pitch = clamp(0.18 + 0.05 * math.sin(0.35 * t) + self._pitch_offset, -0.75, 0.85)
        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)

        xr = x * cy - z * sy
        zr = x * sy + z * cy
        yr = y * cp - zr * sp
        zz = y * sp + zr * cp

        f = 1.0 / np.maximum(0.45, 1.0 - 0.00068 * zz)
        return xr * f, yr * f

    @staticmethod
    def _stem_xz_at(y: np.ndarray | float) -> tuple[np.ndarray | float, np.ndarray | float]:
        # Curva suave en S que llega exactamente a (0, 0) en y=-46
        dy = y + 46.0
        return 11.0 * np.sin(dy / 96.0), 6.0 * np.sin(dy / 120.0)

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

    def _bloom_and_finish(self, buf: np.ndarray, t: float, sky_rgb: tuple[float, float, float], moon_rgb: tuple[float, float, float]) -> QImage:
        if self._glow_enabled:
            down2 = buf.reshape(RH // 2, 2, RW // 2, 2, 3).mean(axis=(1, 3))
            mid = self._blur_hdr(down2, radius=4, passes=2)
            mid_up = mid.repeat(2, axis=0).repeat(2, axis=1)

            down4 = down2.reshape(RH // 4, 2, RW // 4, 2, 3).mean(axis=(1, 3))
            wide = self._blur_hdr(down4, radius=6, passes=3)
            wide_up = wide.repeat(4, axis=0).repeat(4, axis=1)

            buf = buf + mid_up * 1.25 + wide_up * 2.35

        pulse = 1.0 + 0.06 * math.sin(t * 2.0) * smoothstep(4.8, 8.0, t)
        buf = buf * pulse

        sky = np.array(sky_rgb, dtype=np.float32)[None, None, :] * self._sky_grad
        moon = np.array(moon_rgb, dtype=np.float32)[None, None, :] * (self._moon_disc + self._moon_halo)
        out = (2.25 * buf) / (1.0 + 2.25 * buf) + sky + moon
        out = np.ascontiguousarray(np.clip(out * 255.0, 0.0, 255.0).astype(np.uint8))
        return QImage(out.data, RW, RH, RW * 3, QImage.Format.Format_RGB888).copy()

    def _draw_flower_head(
        self,
        buf: np.ndarray,
        spec: _FlowerHeadSpec,
        t: float,
        base_col: np.ndarray,
        tip_col: np.ndarray,
        light_col: np.ndarray,
    ) -> None:
        lt = t - spec.t_offset
        bloom_raw = clamp((lt - 1.50) / 3.45)
        if bloom_raw <= 0.002:
            return

        ox, oy, oz = spec.origin
        sc = spec.scale
        ct, st_sin = math.cos(spec.tilt_z), math.sin(spec.tilt_z)

        def to_world(lx: np.ndarray, ly: np.ndarray, lz: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
            if spec.tilt_z != 0.0:
                rx = lx * ct - ly * st_sin
                ry = lx * st_sin + ly * ct
                return ox + rx, oy + ry, oz + lz
            return ox + lx, oy + ly, oz + lz

        # Núcleo luminoso en la base de la flor
        heart_p = ease_out_cubic(clamp((lt - 1.40) / 1.3))
        if heart_p > 0.01:
            hx, hy = self._project(np.array([ox], dtype=np.float32), np.array([oy - 3.0 * sc], dtype=np.float32), np.array([oz], dtype=np.float32), t)
            cx0, cy0 = float(hx[0]), float(hy[0])
            ang = np.linspace(0.0, math.tau, 24, endpoint=False, dtype=np.float32)
            for rad, wgt in ((2.2 * sc, 0.85), (5.5 * sc, 0.45)):
                _splat(buf, cx0 + np.cos(ang) * rad, cy0 + np.sin(ang) * rad, np.broadcast_to((0.5 * tip_col + 0.5 * light_col) * (wgt * heart_p), (24, 3)))

        # 12 pétalos-cinta 3D en 2 coronas intercaladas (6 exteriores + 6 interiores)
        s = self._p_s
        for tier in range(2):
            n_tier = 6
            tier_delay = 0.0 if tier == 0 else 0.14
            tier_len = (164.0 if tier == 0 else 132.0) * sc
            tier_open_angle = 78.0 if tier == 0 else 58.0  # capa exterior más abierta, interior más erguida
            tier_lift = 0.0 if tier == 0 else 8.0 * sc
            tier_angle_off = spec.angle_shift + (0.0 if tier == 0 else math.pi / 6.0)

            for i in range(n_tier):
                b = ease_out_cubic(clamp((bloom_raw - tier_delay - i * 0.048) / 0.56))
                if b <= 0.005:
                    continue
                beta = np.radians(82.0 - tier_open_angle * b) + np.radians(6.0 + (86.0 if tier == 0 else 72.0) * b) * (s ** 2)
                L = (0.28 + 0.72 * b) * tier_len
                ds = L / self._p_n
                r_spine = 5.0 * sc + np.cumsum(np.cos(beta) * ds)
                h_spine = tier_lift + np.cumsum(np.sin(beta) * ds)

                rr = np.interp(self._u_flat, s, r_spine)
                hh = np.interp(self._u_flat, s, h_spine)

                w_rib = (0.082 if tier == 0 else 0.074) * L * (0.48 + 0.52 * b) * self._sin_pi_u65
                wave = 0.042 * L * b * self._wave_base
                side = self._v_flat * w_rib + wave

                ang_i = tier_angle_off + (i / n_tier) * math.tau
                ca, sa = math.cos(ang_i), math.sin(ang_i)
                lx = rr * ca - side * sa
                lz = rr * sa + side * ca
                ly = -(hh + 3.2 * sc * b * np.sin(self._u_flat * 5.0 + self._v_flat))
                wx, wy, wz = to_world(lx, ly, lz)
                sx, sy = self._project(wx, wy, wz, t)

                u_mix = (self._u_flat ** 0.82)[:, None]
                col = base_col[None, :] * (1.0 - u_mix) + tip_col[None, :] * u_mix
                rim = np.clip((np.abs(self._v_flat) - 0.78) / 0.22, 0.0, 1.0)[:, None]
                col = col * (1.0 - 0.20 * rim) + (0.62 * tip_col + 0.38 * light_col)[None, :] * (0.20 * rim)
                gain = (0.105 if tier == 0 else 0.095) + 0.065 * b
                _splat(buf, sx, sy, col * (self._edge_weight[:, None] * gain))

        # 10 estambres largos en arco de fuente + anteras doradas por flor
        stamen_g = ease_out_cubic(clamp((lt - 3.75) / 2.25))
        if stamen_g > 0.005:
            s_st = self._st_s
            L_st = 205.0 * sc * stamen_g
            beta_st = np.radians(30.0 - 44.0 * s_st + 106.0 * (s_st ** 2))
            r_st = 4.5 * sc + np.cumsum(np.cos(beta_st) * (L_st / self._st_n))
            h_st = 8.0 * sc + np.cumsum(np.sin(beta_st) * (L_st / self._st_n))

            u_st = self._st_u
            rr_base = np.interp(u_st, s_st, r_st)
            hh_base = np.interp(u_st, s_st, h_st)

            anther_p = smoothstep(0.72, 1.0, stamen_g)
            u_col = (u_st ** 0.8)[:, None]
            st_col = (tip_col[None, :] * (1.0 - 0.58 * u_col) + light_col[None, :] * (0.58 * u_col)) * (0.28 + 0.24 * u_col)

            n_st = 10
            for j in range(n_st):
                len_var = 0.88 + 0.20 * ((j % 3) / 2.0)
                sway = 5.5 * sc * math.sin(1.35 * t + j * 0.95 + spec.angle_shift)
                ang_j = spec.angle_shift + 0.31 + (j / n_st) * math.tau
                ca, sa = math.cos(ang_j), math.sin(ang_j)
                lx = rr_base * len_var * ca + sway * (u_st ** 2)
                lz = rr_base * len_var * sa + sway * 0.45 * (u_st ** 2)
                ly = -(hh_base * len_var)
                wx, wy, wz = to_world(lx, ly, lz)
                sx, sy = self._project(wx, wy, wz, t)
                _splat(buf, sx, sy, st_col)

                if anther_p > 0.02:
                    tx = float(r_st[-1] * len_var * ca + sway)
                    ty = float(-h_st[-1] * len_var)
                    tz = float(r_st[-1] * len_var * sa + sway * 0.45)
                    ax, ay, az = to_world(
                        tx + self._anther_dx * sc * anther_p,
                        ty + self._anther_dy * sc * anther_p,
                        tz + self._anther_dz * sc * anther_p,
                    )
                    asx, asy = self._project(ax, ay, az, t)
                    pulse_a = 0.84 + 0.16 * math.sin(3.4 * t + j + spec.angle_shift)
                    acol = (0.30 * np.array([1.0, 1.0, 1.0], dtype=np.float32) + 0.70 * light_col)[None, :] * (self._anther_w[:, None] * 0.68 * anther_p * pulse_a)
                    _splat(buf, asx, asy, acol)

    def render_frame(self, w: int, h: int, t: float) -> QImage:
        preset = PRESETS[self._preset_key]
        base_col = _hex_rgb01(preset["petal_base"])
        tip_col = _hex_rgb01(preset["petal_tip"])
        light_col = _hex_rgb01(preset["light"])
        sky_rgb, moon_rgb = BG_THEMES[preset["bg"]]

        buf = np.zeros((RH, RW, 3), dtype=np.float32)

        # 1) Estrellas nocturnas
        star_appear = smoothstep(0.0, 1.2, t)
        if star_appear > 0.01:
            tw = (0.28 + 0.52 * (0.5 + 0.5 * np.sin(t * self._star_spd + self._star_ph))) * star_appear
            star_col = (0.65 * np.array([1.0, 0.96, 0.98], dtype=np.float32) + 0.35 * light_col)[None, :] * tw[:, None] * 0.9
            _splat(buf, self._star_x, self._star_y, star_col)

        # 2) Tallos rectos/suavemente arqueados en abanico convergiendo en la base inferior
        active_specs = FLOWER_SPECS if self._flower_count == 3 else [FLOWER_SPECS[0]]
        order = [active_specs[1], active_specs[2], active_specs[0]] if len(active_specs) > 1 else active_specs
        y_bottom = 296.0

        for spec in order:
            is_main = spec.head_id == "center"
            start_delay = 0.0 if is_main else 0.25 + spec.t_offset * 0.4
            stem_p = ease_out_cubic(clamp((t - start_delay) / 1.75))
            if stem_p <= 0.005:
                continue

            ox, oy, oz = spec.origin
            tip_y = oy + 6.0 * spec.scale
            x0, z0 = spec.base_x, spec.base_z
            cx_m = (x0 + ox) * 0.5 + spec.bow_x
            cy_m = (y_bottom + tip_y) * 0.5
            cz_m = (z0 + oz) * 0.5

            n_cur = max(4, int(len(self._stem_u) * stem_p))
            u = self._stem_u[:n_cur]
            inv = 1.0 - u
            px = inv * inv * x0 + 2.0 * inv * u * cx_m + u * u * ox
            py = inv * inv * y_bottom + 2.0 * inv * u * cy_m + u * u * tip_y
            pz = inv * inv * z0 + 2.0 * inv * u * cz_m + u * u * oz
            sx, sy = self._project(px, py, pz, t)

            # Volumen cilíndrico esmeralda + brillo lateral menta
            grad = (0.36 + 0.64 * u)[:, None]
            w_mul = 1.0 if is_main else 0.78
            body_col = np.array([0.11, 0.68, 0.40], dtype=np.float32)[None, :] * grad * 0.62
            hi_col = np.array([0.48, 0.98, 0.72], dtype=np.float32)[None, :] * grad * 0.68
            for off in (-2.0, -1.0, 0.0, 1.0, 2.0):
                w_off = 1.0 - 0.16 * abs(off)
                _splat(buf, sx + off * w_mul, sy, body_col * w_off)
            _splat(buf, sx + 0.85 * w_mul, sy, hi_col)

            if stem_p < 0.99:
                tip_glow = 1.0 - smoothstep(0.82, 1.0, stem_p)
                tx0, ty0 = float(sx[-1]), float(sy[-1])
                ang = np.linspace(0.0, math.tau, 24, endpoint=False, dtype=np.float32)
                for rad, wgt in ((2.5, 1.0), (5.5, 0.5)):
                    _splat(
                        buf,
                        tx0 + np.cos(ang) * rad,
                        ty0 + np.sin(ang) * rad,
                        np.broadcast_to(np.array([0.35, 1.0, 0.65], dtype=np.float32) * (wgt * tip_glow), (24, 3)),
                    )

        # 3) Flores 3D (12 pétalos-cinta + 10 estambres c/u)
        for spec in active_specs:
            self._draw_flower_head(buf, spec, t, base_col, tip_col, light_col)

        # 4) Brasas / luciérnagas ascendentes
        ember_p = smoothstep(4.2, 6.2, t)
        if ember_p > 0.01:
            ey = 260.0 - ((self._em_y0 + t * self._em_spd) % 580.0)
            ex = self._em_x0 + 18.0 * np.sin(t * 0.9 + self._em_ph)
            ez = self._em_z0 + 14.0 * np.cos(t * 0.7 + self._em_ph)
            esx, esy = self._project(ex, ey, ez, t)
            tw = (0.45 + 0.55 * np.sin(t * 3.8 + self._em_ph)) * ember_p
            c_mix = self._em_tint[:, None]
            ecol = (tip_col[None, :] * (1.0 - c_mix) + light_col[None, :] * c_mix) * (tw[:, None] * 1.1)
            _splat(buf, esx, esy, ecol)
            _splat(buf, esx + 0.8, esy, ecol * 0.55)
            _splat(buf, esx, esy + 0.8, ecol * 0.55)

        # 5) Chispas interactivas por click
        if self._bursts:
            bx = np.array([b[0] for b in self._bursts], dtype=np.float32)
            by = np.array([b[1] for b in self._bursts], dtype=np.float32)
            ba = np.array([clamp(1.0 - b[4] / b[5]) for b in self._bursts], dtype=np.float32)[:, None]
            bcol = (0.4 * tip_col + 0.6 * light_col)[None, :] * (ba * 1.5)
            _splat(buf, bx, by, bcol)
            _splat(buf, bx + 1.0, by, bcol * 0.6)
            _splat(buf, bx, by + 1.0, bcol * 0.6)

        img = self._bloom_and_finish(buf, t, sky_rgb, moon_rgb)
        if w != RW or h != RH:
            return img.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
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
        for _ in range(18):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(25.0, 95.0)
            self._bursts.append([sx, sy, math.cos(ang) * spd, math.sin(ang) * spd - 20.0, 0.0, random.uniform(0.9, 1.8)])

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if not self._drag:
            return
        dx = event.position().x() - self._last_pos.x()
        dy = event.position().y() - self._last_pos.y()
        self._last_pos = event.position()
        self._yaw_offset += dx * 0.008
        self._pitch_offset = clamp(self._pitch_offset + dy * 0.006, -0.7, 0.7)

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
            self._yaw_offset = 0.0
            self._pitch_offset = 0.0
            self._paused = False
            self._bursts.clear()
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_G:
            self._glow_enabled = not self._glow_enabled
        elif k == Qt.Key.Key_N:
            self._flower_count = 1 if self._flower_count == 3 else 3
        elif Qt.Key.Key_1 <= k <= Qt.Key.Key_6:
            self._preset_key = PRESET_ORDER[int(k - Qt.Key.Key_1)]


def main() -> None:
    run_scene_app(LirioAranaWidget, snapshot_size=(780, 920))


if __name__ == "__main__":
    main()
