"""Loto Procedural — Ángulo Áureo 137.5° en 3D (PyQt6 + NumPy + Pillow).

Recreación fiel de `lotto.webm` ("ONE ANGLE, ONE LOTUS — 34 petals, each turned
137.5°") con paridad 1:1 respecto a `web/loto.html`:
- Fase 01 `seed.place()` (0.0 -> 2.2s): vista cenital sobre anillos orbitales
  cian donde brotan las 34 semillas en filotaxis de ángulo áureo (`137.508°`).
- Fase 02 `petals.open()` (2.2 -> 6.4s): la cámara desciende suavemente a vista
  3D en perspectiva, desciende el tallo cian-esmeralda, se enciende el núcleo
  dorado y se despliegan los 34 pétalos 3D con malla wireframe + cuerpo
  translúcido luminoso siguiendo la ecuación paramétrica exacta del loto.
- Fase 03 `light.bloom()` (6.4s+): aura circular trasera, bokeh flotante,
  bloom óptico 1/4-res y órbita 3D continua.

Controles:
    Arrastrar -> rotar ángulo y elevación 3D
    1..6      -> cambiar paleta (Loto Rosa, Celestial, Dorado, Amatista, Jade, Carmesí)
    W         -> activar / desactivar malla wireframe
    H         -> mostrar / ocultar HUD (`01/02/03`)
    G         -> activar / desactivar bloom óptico
    Click     -> onda luminosa + destellos
    Espacio   -> pausar / reanudar
    R         -> reiniciar desde `seed.place()`
    Esc       -> salir
"""

from __future__ import annotations

import math
import random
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
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

from love_core import center_window, clamp, ease_in_out_cubic, ease_out_cubic, lerp, run_scene_app, smoothstep

GOLD_ANGLE = math.radians(137.508)

PRESET_ORDER = ["rose", "celestial", "gold", "amethyst", "jade", "crimson"]

PRESETS: dict[str, dict[str, str]] = {
    "rose": {"name": "Loto Rosa", "petal": "#ff6ea8", "petal_deep": "#b02668", "core": "#ffdc66", "ring": "#38e8d8", "bg0": "#051018", "bg1": "#02060b"},
    "celestial": {"name": "Celestial", "petal": "#66d9ff", "petal_deep": "#1e56c8", "core": "#fff5cc", "ring": "#7dd3fc", "bg0": "#050d1e", "bg1": "#02050c"},
    "gold": {"name": "Dorado", "petal": "#fbbf24", "petal_deep": "#b45309", "core": "#fff9d6", "ring": "#f59e0b", "bg0": "#120c04", "bg1": "#050301"},
    "amethyst": {"name": "Amatista", "petal": "#e879f9", "petal_deep": "#7e22ce", "core": "#fde68a", "ring": "#a78bfa", "bg0": "#10061d", "bg1": "#04020a"},
    "jade": {"name": "Jade", "petal": "#34d399", "petal_deep": "#047857", "core": "#fef08a", "ring": "#2dd4bf", "bg0": "#031612", "bg1": "#010806"},
    "crimson": {"name": "Carmesí", "petal": "#fb7185", "petal_deep": "#9f1239", "core": "#fde047", "ring": "#f43f5e", "bg0": "#16040c", "bg1": "#060104"},
}


def _hex_rgb(hex_str: str) -> tuple[int, int, int]:
    s = hex_str.lstrip("#").strip()
    n = int(s[:6], 16)
    return (n >> 16) & 255, (n >> 8) & 255, n & 255


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (int(lerp(a[0], b[0], t)), int(lerp(a[1], b[1], t)), int(lerp(a[2], b[2], t)))


def _qcol(rgb: tuple[int, int, int], alpha: float = 1.0) -> QColor:
    return QColor(rgb[0], rgb[1], rgb[2], int(clamp(alpha) * 255))


class LotoWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Loto Procedural — 137.5°")
        center_window(self, 820, 920, max_h=840)

        rng = random.Random(1375)
        self._bokeh = [
            [
                rng.uniform(-2.3, 2.3),
                rng.uniform(-2.0, 2.0),
                rng.uniform(-1.2, 2.2),
                rng.uniform(2.0, 9.5),
                rng.uniform(0.0, math.tau),
                rng.uniform(0.4, 1.5),
                rng.random(),  # color pick
            ]
            for _ in range(72)
        ]
        self._bursts: list[list[float]] = []

        self._preset_key = "rose"
        self._petal_count = 34
        self._show_wire = True
        self._show_hud = True
        self._glow_enabled = True
        self._paused = False
        self._elapsed = 0.0
        self._yaw_offset = 0.0
        self._pitch_offset = 0.0
        self._drag = False
        self._last_pos = QPointF()
        self._last_tick = time.perf_counter()

        # Grilla paramétrica de cada pétalo (u: 10 muestras × v: 5 muestras)
        self._u_arr = np.linspace(0.0, 1.0, 10, dtype=np.float32)
        self._v_arr = np.linspace(-1.0, 1.0, 5, dtype=np.float32)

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
                    b[3] -= 16.0 * dt
                    alive.append(b)
            self._bursts = alive
        self.update()

    def _camera_params(self, t: float) -> tuple[float, float]:
        # Fase 01: vista cenital (elev ~84°); Fase 02+: desciende suavemente a ~25°
        trans = ease_in_out_cubic(clamp((t - 2.0) / 2.2))
        elev = lerp(1.44, 0.44, trans) + self._pitch_offset
        elev = clamp(elev, 0.12, 1.52)
        yaw = t * 0.24 + self._yaw_offset
        return yaw, elev

    @staticmethod
    def _project_pt(x: float, y: float, z: float, yaw: float, elev: float, cx: float, cy: float, sc: float) -> tuple[float, float, float]:
        cyaw, syaw = math.cos(yaw), math.sin(yaw)
        ce, se = math.cos(elev), math.sin(elev)
        # Rotación alrededor de Z (eje vertical del loto)
        xr = x * cyaw - y * syaw
        yr = x * syaw + y * cyaw
        # Inclinación cámara (elev = pi/2 -> cenital mirando hacia abajo; elev = 0 -> lateral)
        # Profundidad hacia cámara y altura proyectada
        y_cam = yr * se - z * ce
        z_cam = yr * ce + z * se
        cam_dist = 5.4
        f = cam_dist / max(1.2, cam_dist - z_cam)
        return cx + xr * sc * f, cy + y_cam * sc * f, z_cam

    def _build_petal_mesh(self, k: int, n_petals: int, t_open: float) -> tuple[np.ndarray, float, float] | None:
        """Ecuación paramétrica exacta del video (`lotus.py`) para el pétalo k."""
        f = k / max(1, n_petals - 1)
        p_raw = clamp((t_open - k * 0.085) / 1.65)
        if p_raw <= 0.005:
            return None
        p = p_raw * p_raw * (3.0 - 2.0 * p_raw)
        L = (1.0 - 0.50 * (f ** 0.9)) * min(1.0, 2.0 * p)
        u = self._u_arr[:, None]  # (10, 1)
        v = self._v_arr[None, :]  # (1, 5)

        tilt = math.radians(66.0 - 54.0 * (f ** 0.8))
        phi = p * tilt + (0.5 - f) * (u ** 2) * 2.0 * p
        s = np.cumsum(L * np.sin(phi), axis=0) / 9.0
        r = 0.06 + 0.28 * ((1.0 - f) ** 2) + 0.52 * s
        z = np.cumsum(L * np.cos(phi), axis=0) / 9.0

        w = 0.38 * L * np.sin(math.pi * ((0.08 + 0.92 * u) ** 0.8))
        cup = 0.38 * (v ** 2) * w
        R = r - np.sin(phi) * cup
        Z = z + np.cos(phi) * cup

        ang = k * GOLD_ANGLE
        ca, sa = math.cos(ang), math.sin(ang)
        X = R * ca - v * w * sa
        Y = R * sa + v * w * ca
        mesh = np.stack([X, Y, np.broadcast_to(Z, X.shape)], axis=-1)  # (10, 5, 3)
        return mesh, f, p

    def _draw_scene(self, p: QPainter, w: int, h: int, t: float) -> None:
        preset = PRESETS[self._preset_key]
        p_rgb = _hex_rgb(preset["petal"])
        p_deep = _hex_rgb(preset["petal_deep"])
        c_rgb = _hex_rgb(preset["core"])
        r_rgb = _hex_rgb(preset["ring"])

        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        # Fondo cósmico profundo
        bg = QRadialGradient(w * 0.5, h * 0.48, max(w, h) * 0.72)
        bg.setColorAt(0.0, QColor(preset["bg0"]))
        bg.setColorAt(1.0, QColor(preset["bg1"]))
        p.fillRect(0, 0, w, h, bg)

        yaw, elev = self._camera_params(t)
        cx = w * 0.5
        cy = h * lerp(0.50, 0.56, ease_in_out_cubic(clamp((t - 2.0) / 2.2)))
        sc = min(w, h) * 0.27

        # 1) Aura lunar circular detrás del loto (aparece en fase 02-03 como en el video)
        halo_p = smoothstep(3.8, 7.0, t)
        if halo_p > 0.01:
            hy = cy - sc * 0.62
            hr = sc * 0.96
            aura = QRadialGradient(cx, hy, hr * 1.45)
            aura.setColorAt(0.0, _qcol(p_rgb, 0.24 * halo_p))
            aura.setColorAt(0.55, _qcol(p_rgb, 0.09 * halo_p))
            aura.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(aura)
            p.drawEllipse(QPointF(cx, hy), hr * 1.45, hr * 1.45)

            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(_qcol(_mix(p_rgb, (255, 255, 255), 0.35), 0.38 * halo_p), 1.4))
            p.drawEllipse(QPointF(cx, hy), hr, hr)

        # 2) Anillos orbitales geométricos en el plano del agua/base (z = -0.15)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for rad_ring, alpha_r in ((0.65, 0.34), (1.18, 0.42), (1.72, 0.26), (2.25, 0.14)):
            ring_path = QPainterPath()
            segs = 72
            for s in range(segs + 1):
                ang = (s / segs) * math.tau
                px, py, _ = self._project_pt(math.cos(ang) * rad_ring, math.sin(ang) * rad_ring, -0.15, yaw, elev, cx, cy, sc)
                if s == 0:
                    ring_path.moveTo(px, py)
                else:
                    ring_path.lineTo(px, py)
            p.setPen(QPen(_qcol(r_rgb, alpha_r), 1.15))
            p.drawPath(ring_path)

        # 3) Tallo esmeralda-cian descendiendo desde el centro (aparece al inclinar cámara)
        stem_p = smoothstep(2.4, 4.2, t)
        if stem_p > 0.01:
            stem_pts: list[QPointF] = []
            for s in range(28):
                u = (s / 27.0) * stem_p
                zz = -0.02 - u * 1.18
                xx = 0.07 * math.sin(u * 3.2)
                yy = 0.04 * math.cos(u * 2.4)
                px, py, _ = self._project_pt(xx, yy, zz, yaw, elev, cx, cy, sc)
                stem_pts.append(QPointF(px, py))
            spath = QPainterPath()
            spath.moveTo(stem_pts[0])
            for pt in stem_pts[1:]:
                spath.lineTo(pt)
            p.setPen(QPen(_qcol(r_rgb, 0.28 * stem_p), 7.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPath(spath)
            p.setPen(QPen(_qcol(_mix(r_rgb, (210, 255, 248), 0.45), 0.92 * stem_p), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPath(spath)

        # 4) Fase 01: semillas en filotaxis 137.5° (se desvanecen al abrirse los pétalos)
        seed_fade = 1.0 - smoothstep(2.6, 4.2, t)
        if seed_fade > 0.01:
            visible_seeds = min(self._petal_count, int(clamp(t / 1.85) * self._petal_count) + 1)
            for k in range(visible_seeds):
                rad_s = 0.14 + 0.96 * math.sqrt((k + 0.5) / self._petal_count)
                ang_s = k * GOLD_ANGLE
                sx, sy, _ = self._project_pt(math.cos(ang_s) * rad_s, math.sin(ang_s) * rad_s, 0.0, yaw, elev, cx, cy, sc)
                age = clamp((t - (k / self._petal_count) * 1.85) / 0.45)
                col_s = _mix(p_rgb, (255, 255, 255), 0.5)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(_qcol(col_s, 0.9 * age * seed_fade))
                p.drawEllipse(QPointF(sx, sy), 3.4 * age, 3.4 * age)
                if k % 3 == 0:
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.setPen(QPen(_qcol(r_rgb, 0.45 * age * seed_fade), 1.0))
                    rr = (10.0 + 7.0 * (1.0 - age)) * age
                    p.drawEllipse(QPointF(sx, sy), rr, rr)

        # 5) Núcleo solar dorado central (se enciende al abrir los pétalos)
        t_open = max(0.0, t - 2.1)
        core_p = smoothstep(2.0, 3.6, t)
        if core_p > 0.01:
            kx, ky, _ = self._project_pt(0.0, 0.0, 0.20, yaw, elev, cx, cy, sc)
            kr = sc * 0.28 * (0.9 + 0.1 * math.sin(t * 2.6)) * core_p
            cg = QRadialGradient(kx, ky, kr * 2.4)
            cg.setColorAt(0.0, QColor(255, 255, 240, int(250 * core_p)))
            cg.setColorAt(0.32, _qcol(c_rgb, 0.92 * core_p))
            cg.setColorAt(0.68, _qcol(c_rgb, 0.25 * core_p))
            cg.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(cg)
            p.drawEllipse(QPointF(kx, ky), kr * 2.4, kr * 2.4)

        # 6) 34 pétalos 3D ordenados por profundidad (Painter's sort)
        if t_open > 0.0:
            wire_fade = (1.0 - 0.65 * smoothstep(5.8, 7.6, t)) if self._show_wire else 0.0
            bloom_soft = smoothstep(5.5, 7.5, t)
            petals_draw = []
            for k in range(self._petal_count):
                res = self._build_petal_mesh(k, self._petal_count, t_open)
                if res is None:
                    continue
                mesh, f_val, p_val = res
                nu, nv = mesh.shape[0], mesh.shape[1]
                proj = np.empty((nu, nv, 3), dtype=np.float32)
                for iu in range(nu):
                    for iv in range(nv):
                        px, py, pz = self._project_pt(float(mesh[iu, iv, 0]), float(mesh[iu, iv, 1]), float(mesh[iu, iv, 2]), yaw, elev, cx, cy, sc)
                        proj[iu, iv, 0] = px
                        proj[iu, iv, 1] = py
                        proj[iu, iv, 2] = pz
                avg_z = float(proj[:, :, 2].mean())
                petals_draw.append((avg_z, f_val, p_val, proj))

            petals_draw.sort(key=lambda item: item[0])

            for _avg_z, f_val, p_val, proj in petals_draw:
                nu, nv = proj.shape[0], proj.shape[1]
                # Contorno exterior del pétalo (lado izquierdo u=0..nu-1, lado derecho u=nu-1..0)
                poly_pts = [QPointF(float(proj[iu, 0, 0]), float(proj[iu, 0, 1])) for iu in range(nu)]
                poly_pts.extend(QPointF(float(proj[iu, nv - 1, 0]), float(proj[iu, nv - 1, 1])) for iu in range(nu - 1, -1, -1))
                poly = QPolygonF(poly_pts)

                base_pt = QPointF(float(proj[0, nv // 2, 0]), float(proj[0, nv // 2, 1]))
                tip_pt = QPointF(float(proj[nu - 1, nv // 2, 0]), float(proj[nu - 1, nv // 2, 1]))

                grad = QLinearGradient(base_pt, tip_pt)
                col_base = _mix(p_deep, c_rgb, 0.22 * f_val)
                col_mid = _mix(p_rgb, (255, 225, 240), 0.15 * f_val)
                col_tip = _mix(p_rgb, (255, 255, 255), 0.35 + 0.18 * bloom_soft)
                grad.setColorAt(0.0, _qcol(col_base, 0.56 + 0.14 * bloom_soft))
                grad.setColorAt(0.55, _qcol(col_mid, 0.48 + 0.18 * bloom_soft))
                grad.setColorAt(1.0, _qcol(col_tip, 0.72 + 0.14 * bloom_soft))

                p.setBrush(grad)
                p.setPen(QPen(_qcol(col_tip, 0.55 * p_val), 1.0))
                p.drawPolygon(poly)

                # Malla wireframe geométrica (firma visual de la fase `02 petals.open()`)
                if wire_fade > 0.04:
                    p.setPen(QPen(_qcol(_mix(p_rgb, (255, 255, 255), 0.6), 0.36 * wire_fade), 0.7))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    for iu in range(1, nu - 1, 2):
                        for iv in range(nv - 1):
                            p.drawLine(QPointF(float(proj[iu, iv, 0]), float(proj[iu, iv, 1])), QPointF(float(proj[iu, iv + 1, 0]), float(proj[iu, iv + 1, 1])))
                    for iv in (1, 2, 3):
                        for iu in range(nu - 1):
                            p.drawLine(QPointF(float(proj[iu, iv, 0]), float(proj[iu, iv, 1])), QPointF(float(proj[iu + 1, iv, 0]), float(proj[iu + 1, iv, 1])))

        # 7) Partículas bokeh flotantes luminosas (fase 02-03)
        bokeh_p = smoothstep(2.6, 5.4, t)
        if bokeh_p > 0.01:
            p.setPen(Qt.PenStyle.NoPen)
            for bx0, by0, bz0, br, bph, bspd, bpick in self._bokeh:
                bz = ((bz0 + t * 0.16 * bspd + 1.2) % 3.4) - 1.2
                bx = bx0 + 0.12 * math.sin(t * 0.7 + bph)
                by = by0 + 0.12 * math.cos(t * 0.6 + bph)
                sx, sy, _ = self._project_pt(bx, by, bz, yaw, elev, cx, cy, sc)
                tw = (0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.2 + bph))) * bokeh_p
                col_b = p_rgb if bpick < 0.45 else (c_rgb if bpick < 0.75 else r_rgb)
                g = QRadialGradient(sx, sy, br * 2.2)
                g.setColorAt(0.0, QColor(255, 255, 255, int(210 * tw)))
                g.setColorAt(0.35, _qcol(col_b, 0.75 * tw))
                g.setColorAt(1.0, QColor(0, 0, 0, 0))
                p.setBrush(g)
                p.drawEllipse(QPointF(sx, sy), br * 2.2, br * 2.2)

        # Estallidos interactivos
        for b in self._bursts:
            a = clamp(1.0 - b[4] / b[5])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(_qcol(c_rgb, a * 0.9))
            p.drawEllipse(QPointF(b[0], b[1]), 4.5 * a, 4.5 * a)

        # 8) HUD minimalista inferior izquierdo (como en el video, ocultable con `H`)
        if self._show_hud:
            if t < 2.2:
                step_title = "01  seed.place()"
                step_sub = f"k = {min(self._petal_count, int(clamp(t / 1.85) * self._petal_count) + 1)}   angle = 137.5°"
                prog = clamp(t / 2.2)
            elif t < 6.4:
                pct = int(clamp((t - 2.2) / 4.2) * 100)
                step_title = "02  petals.open()"
                step_sub = f"petal {min(self._petal_count, int((pct / 100.0) * self._petal_count))} / {self._petal_count}   open {pct}%"
                prog = clamp((t - 2.2) / 4.2)
            else:
                step_title = "03  light.bloom()"
                step_sub = f"{self._petal_count} petals   137.508° apart   procedural"
                prog = 1.0

            hx0, hy0 = 28.0, h - 98.0
            p.setFont(QFont("Monospace", 8, QFont.Weight.Bold))
            p.setPen(_qcol(r_rgb, 0.78))
            p.drawText(QPointF(hx0, hy0), "PROCEDURAL LOTUS")

            p.setFont(QFont("Monospace", 13, QFont.Weight.Bold))
            p.setPen(QColor(248, 250, 255, 235))
            p.drawText(QPointF(hx0, hy0 + 22), step_title)

            p.setFont(QFont("Monospace", 9))
            p.setPen(QColor(195, 220, 235, 175))
            p.drawText(QPointF(hx0, hy0 + 42), step_sub)

            # Barra de progreso sutil
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 36))
            p.drawRoundedRect(QRectF(hx0, hy0 + 54, 210, 3), 1.5, 1.5)
            p.setBrush(_qcol(p_rgb, 0.9))
            p.drawRoundedRect(QRectF(hx0, hy0 + 54, 210 * prog, 3), 1.5, 1.5)

    def _apply_bloom(self, img: QImage, t: float) -> QImage:
        if not self._glow_enabled:
            return img
        w, h = img.width(), img.height()
        if w < 16 or h < 16:
            return img
        rgba = img.convertToFormat(QImage.Format.Format_RGBA8888)
        ptr = rgba.constBits()
        ptr.setsize(h * rgba.bytesPerLine())
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape((h, rgba.bytesPerLine() // 4, 4))[:, :w, :3].copy()

        bw, bh = max(8, w // 4), max(8, h // 4)
        small = Image.fromarray(arr, mode="RGB").resize((bw, bh), Image.Resampling.BILINEAR)
        blurred = small.filter(ImageFilter.GaussianBlur(radius=max(3.5, bw * 0.024))).resize((w, h), Image.Resampling.BILINEAR)
        blur_arr = np.asarray(blurred, dtype=np.float32)

        strength = 0.42 + 0.32 * smoothstep(4.5, 7.2, t)
        base_f = arr.astype(np.float32)
        out = 255.0 - ((255.0 - base_f) * (255.0 - np.clip(blur_arr * strength * 1.25, 0.0, 255.0)) / 255.0)
        out_u8 = np.ascontiguousarray(np.clip(out, 0, 255).astype(np.uint8))
        return QImage(out_u8.data, w, h, w * 3, QImage.Format.Format_RGB888).copy()

    def render_frame(self, w: int, h: int, t: float) -> QImage:
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        self._draw_scene(p, w, h, t)
        p.end()
        return self._apply_bloom(img, t)

    def paintEvent(self, _event) -> None:  # noqa: N802
        frame = self.render_frame(self.width(), self.height(), self._elapsed)
        p = QPainter(self)
        p.drawImage(0, 0, frame)
        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self._drag = True
        self._last_pos = event.position()
        x, y = event.position().x(), event.position().y()
        for _ in range(16):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(30.0, 110.0)
            self._bursts.append([x, y, math.cos(ang) * spd, math.sin(ang) * spd - 18.0, 0.0, random.uniform(0.8, 1.5)])

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if not self._drag:
            return
        dx = event.position().x() - self._last_pos.x()
        dy = event.position().y() - self._last_pos.y()
        self._last_pos = event.position()
        self._yaw_offset += dx * 0.008
        self._pitch_offset = clamp(self._pitch_offset + dy * 0.006, -0.5, 0.9)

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
        elif k == Qt.Key.Key_W:
            self._show_wire = not self._show_wire
        elif k == Qt.Key.Key_H:
            self._show_hud = not self._show_hud
        elif Qt.Key.Key_1 <= k <= Qt.Key.Key_6:
            self._preset_key = PRESET_ORDER[int(k - Qt.Key.Key_1)]


def main() -> None:
    run_scene_app(LotoWidget, snapshot_size=(820, 920))


if __name__ == "__main__":
    main()
