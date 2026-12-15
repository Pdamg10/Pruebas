"""Lilium Orientalis & Stargazer 3D — Wireframe a Floración Botánica (PyQt6).

Paridad 1:1 con `web/lilium_orientalis.html` cubriendo tanto la estética
Amatista (`Lilium Orientalis`) como `Stargazer Rosa & Esmeralda`:
- Ramo 3D de 3 lirios + 1 capullo superior sobre tallos con hojas lanceoladas.
- Coreografía en 4 etapas: tallos/hojas en wireframe -> malla paramétrica 3D de pétalos ->
  relleno luminoso radial desde el corazón con pecas botánicas y 6 estambres ->
  floración suave con partículas flotantes y HUD botánico.

Controles:
    Arrastrar -> rotar el ramo en 3D
    1..6      -> cambiar paleta (Amatista, Stargazer Rosa, Lunar, Rubí, Oro, Sakura)
    W         -> mantener / auto-desvanecer malla wireframe
    H         -> mostrar / ocultar HUD botánico
    Click     -> estallido de chispas de luz
    Espacio   -> pausar / reanudar
    R         -> reiniciar floración desde los tallos
    Esc       -> salir
"""

from __future__ import annotations

import math
import random
import time

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

from love_core import center_window, clamp, ease_out_cubic, lerp, run_scene_app, smoothstep

PRESET_ORDER = ["amethyst", "stargazer", "lunar", "ruby", "gold", "sakura"]

PRESETS: dict[str, dict[str, str]] = {
    "amethyst": {
        "title": "LILIUM ORIENTALIS",
        "subtitle": "PARAMETRIC BOTANICAL MESH · WIREFRAME TO LUMINOUS BLOOM",
        "bg_top": "#0e0320",
        "bg_bot": "#05010d",
        "wire": "#b86bff",
        "throat": "#8b3dff",
        "petal": "#fff8ff",
        "stem": "#6d28d9",
        "stem_hi": "#c084fc",
        "anther": "#f5d0fe",
        "spot": "#4c1d95",
        "glow": "#a855f7",
    },
    "stargazer": {
        "title": "STARGAZER LILY",
        "subtitle": "LILIUM ORIENTALIS · COMPILED BOTANICAL BLOOM",
        "bg_top": "#050608",
        "bg_bot": "#010203",
        "wire": "#f9a8d4",
        "throat": "#e11d74",
        "petal": "#fff5f9",
        "stem": "#15803d",
        "stem_hi": "#4ade80",
        "anther": "#fbbf24",
        "spot": "#881337",
        "glow": "#f472b6",
    },
    "lunar": {
        "title": "LILIUM LUNARIS",
        "subtitle": "CELESTIAL WHITE PETALS · AZURE WIREFRAME",
        "bg_top": "#030b1c",
        "bg_bot": "#01040c",
        "wire": "#7dd3fc",
        "throat": "#0284c7",
        "petal": "#f8fdff",
        "stem": "#0f766e",
        "stem_hi": "#5eead4",
        "anther": "#fde047",
        "spot": "#0369a1",
        "glow": "#38bdf8",
    },
    "ruby": {
        "title": "LILIUM RUBRUM",
        "subtitle": "NOCTURNAL CRIMSON BLOOM · PROCEDURAL 3D",
        "bg_top": "#14020a",
        "bg_bot": "#060104",
        "wire": "#fb7185",
        "throat": "#e11d48",
        "petal": "#fff1f5",
        "stem": "#166534",
        "stem_hi": "#4ade80",
        "anther": "#fcd34d",
        "spot": "#881337",
        "glow": "#f43f5e",
    },
    "gold": {
        "title": "LILIUM AUREUM",
        "subtitle": "GOLDEN SOLAR FLORA · WIREFRAME SHADER",
        "bg_top": "#130b02",
        "bg_bot": "#060301",
        "wire": "#fcd34d",
        "throat": "#d97706",
        "petal": "#fffbeb",
        "stem": "#3f6212",
        "stem_hi": "#a3e635",
        "anther": "#fef08a",
        "spot": "#92400e",
        "glow": "#f59e0b",
    },
    "sakura": {
        "title": "LILIUM SAKURA",
        "subtitle": "SOFT BLOSSOM PETALS · 3D BOTANICAL FIELD",
        "bg_top": "#13040e",
        "bg_bot": "#060106",
        "wire": "#f9a8d4",
        "throat": "#db2777",
        "petal": "#fff5fb",
        "stem": "#047857",
        "stem_hi": "#6ee7b7",
        "anther": "#fde68a",
        "spot": "#9d174d",
        "glow": "#ec4899",
    },
}

STEMS = [
    {"bx": -14.0, "by": -275.0, "bz": 22.0, "tx": -58.0, "ty": 54.0, "tz": 18.0, "cx": -32.0, "cy": -115.0, "r": 5.2, "delay": 0.0},
    {"bx": 0.0, "by": -280.0, "bz": 28.0, "tx": 12.0, "ty": 200.0, "tz": 24.0, "cx": 4.0, "cy": -30.0, "r": 5.0, "delay": 0.12},
    {"bx": 12.0, "by": -278.0, "bz": 16.0, "tx": 60.0, "ty": 16.0, "tz": 8.0, "cx": 34.0, "cy": -130.0, "r": 5.5, "delay": 0.24},
    {"bx": -6.0, "by": -278.0, "bz": 12.0, "tx": -36.0, "ty": -82.0, "tz": 4.0, "cx": -20.0, "cy": -180.0, "r": 4.6, "delay": 0.36},
]

LEAVES = [
    {"stem": 0, "t": 0.16, "side": -1, "len": 86.0, "wid": 21.0, "pitch": -0.32, "yaw": -0.35, "delay": 0.8},
    {"stem": 2, "t": 0.18, "side": 1, "len": 92.0, "wid": 22.0, "pitch": -0.28, "yaw": 0.35, "delay": 0.95},
    {"stem": 0, "t": 0.34, "side": -1, "len": 102.0, "wid": 23.0, "pitch": -0.18, "yaw": -0.2, "delay": 1.15},
    {"stem": 2, "t": 0.36, "side": 1, "len": 98.0, "wid": 22.0, "pitch": -0.15, "yaw": 0.25, "delay": 1.3},
    {"stem": 1, "t": 0.42, "side": -1, "len": 94.0, "wid": 21.0, "pitch": -0.1, "yaw": -0.5, "delay": 1.45},
    {"stem": 1, "t": 0.48, "side": 1, "len": 90.0, "wid": 20.0, "pitch": -0.05, "yaw": 0.48, "delay": 1.6},
    {"stem": 0, "t": 0.58, "side": -1, "len": 88.0, "wid": 20.0, "pitch": 0.05, "yaw": -0.28, "delay": 1.8},
    {"stem": 2, "t": 0.60, "side": 1, "len": 86.0, "wid": 19.0, "pitch": 0.08, "yaw": 0.3, "delay": 1.95},
    {"stem": 1, "t": 0.68, "side": -1, "len": 76.0, "wid": 17.0, "pitch": 0.18, "yaw": -0.35, "delay": 2.15},
    {"stem": 1, "t": 0.72, "side": 1, "len": 74.0, "wid": 17.0, "pitch": 0.2, "yaw": 0.35, "delay": 2.3},
]

FLOWERS = [
    {"pos": (-64.0, 64.0, -8.0), "dir": (-0.34, 0.22, -0.91), "size": 102.0, "roll": 0.22, "wire_s": 3.1, "fill_s": 6.9},
    {"pos": (64.0, 18.0, -32.0), "dir": (0.22, 0.12, -0.96), "size": 116.0, "roll": -0.18, "wire_s": 3.45, "fill_s": 7.35},
    {"pos": (-36.0, -84.0, -44.0), "dir": (-0.14, -0.06, -0.98), "size": 96.0, "roll": 0.52, "wire_s": 3.85, "fill_s": 7.8},
]

BUD = {"pos": (12.0, 200.0, 22.0), "len": 80.0, "rad": 22.0, "wire_s": 3.25, "fill_s": 7.1}


def _hex_rgb(h: str) -> tuple[int, int, int]:
    s = h.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _mix_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = clamp(t)
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def _qcol(rgb: tuple[int, int, int], alpha: float = 1.0) -> QColor:
    return QColor(rgb[0], rgb[1], rgb[2], int(clamp(alpha) * 255))


def _make_basis(dx: float, dy: float, dz: float):
    dl = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    f = (dx / dl, dy / dl, dz / dl)
    up = (0.0, 0.0, 1.0) if abs(f[1]) > 0.92 else (0.0, 1.0, 0.0)
    rx = up[1] * f[2] - up[2] * f[1]
    ry = up[2] * f[0] - up[0] * f[2]
    rz = up[0] * f[1] - up[1] * f[0]
    rl = math.sqrt(rx * rx + ry * ry + rz * rz) or 1.0
    r = (rx / rl, ry / rl, rz / rl)
    u = (f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0])
    return f, r, u


def _eval_stem(s: dict[str, float], t: float) -> tuple[float, float, float]:
    it = 1.0 - t
    x = it * it * s["bx"] + 2.0 * it * t * s["cx"] + t * t * s["tx"]
    y = it * it * s["by"] + 2.0 * it * t * s["cy"] + t * t * s["ty"]
    z = lerp(s["bz"], s["tz"], t)
    return x, y, z


class LiliumOrientalisWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Lilium Orientalis & Stargazer 3D")
        center_window(self, 820, 920, max_h=940)

        self._preset_key = "amethyst"
        self._wire_always = False
        self._show_hud = True
        self._paused = False
        self._elapsed = 0.0
        self._yaw = 0.0
        self._pitch = 0.04
        self._drag = False
        self._last_pos = QPointF()
        self._last_tick = time.perf_counter()

        rng = random.Random(137)
        self._spots: list[list[tuple[int, float, float, float]]] = []
        for _ in FLOWERS:
            arr: list[tuple[int, float, float, float]] = []
            for p in range(6):
                for _ in range(14):
                    u = 0.14 + rng.random() * 0.48
                    v = (rng.random() - 0.5) * 1.15 * math.sin(u * math.pi)
                    arr.append((p, u, v, 1.0 + rng.random() * 1.5))
            self._spots.append(arr)

        self._motes = [
            [rng.random(), rng.random(), 1.0 + rng.random() * 2.4, (rng.random() - 0.5) * 0.02, -(0.015 + rng.random() * 0.025), rng.random() * math.tau]
            for _ in range(72)
        ]
        self._bursts: list[list[float]] = []

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(16)

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt
            for m in self._motes:
                m[0] = (m[0] + m[3] * dt) % 1.0
                m[1] = (m[1] + m[4] * dt) % 1.0
            alive: list[list[float]] = []
            for b in self._bursts:
                b[4] += dt
                if b[4] < b[5]:
                    b[0] += b[2] * dt
                    b[1] += b[3] * dt
                    b[2] *= 0.96
                    b[3] *= 0.96
                    alive.append(b)
            self._bursts = alive
        self.update()

    @staticmethod
    def _project(x: float, y: float, z: float, yaw: float, pitch: float, cx: float, cy: float, scale: float):
        cy_a, sy_a = math.cos(yaw), math.sin(yaw)
        cp_a, sp_a = math.cos(pitch), math.sin(pitch)
        x1 = x * cy_a + z * sy_a
        z1 = -x * sy_a + z * cy_a
        y2 = y * cp_a - z1 * sp_a
        z2 = y * sp_a + z1 * cp_a
        persp = 760.0 / (850.0 + z2)
        return cx + x1 * scale * persp, cy - y2 * scale * persp, z2, persp

    @staticmethod
    def _petal_pt(fl: dict, basis, petal_idx: int, u: float, v: float, bloom_open: float):
        f, r, up = basis
        is_inner = (petal_idx % 2) == 1
        ang = fl["roll"] + (petal_idx * math.tau) / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        rx = r[0] * ca + up[0] * sa
        ry = r[1] * ca + up[1] * sa
        rz = r[2] * ca + up[2] * sa
        tx = -r[0] * sa + up[0] * ca
        ty = -r[1] * sa + up[1] * ca
        tz = -r[2] * sa + up[2] * ca

        op = lerp(0.45, 1.0, bloom_open)
        ln = fl["size"] * (0.96 if is_inner else 1.02) * (0.72 + 0.28 * bloom_open)
        wmax = fl["size"] * (0.34 if is_inner else 0.29)
        wprof = (math.sin(min(1.0, u) * math.pi) ** 0.78) * (1.0 - 0.12 * u)
        wv = v * wmax * wprof
        radial = ln * (u * 0.94 * op + 0.08 * math.sin(u * math.pi))
        fwd = ln * (
            (0.38 if is_inner else 0.29) * (u ** 0.75) * (1.28 - 0.42 * bloom_open)
            - 0.34 * (u ** 2.35) * op
            + 0.06 * abs(v) * wprof
        )
        px, py, pz = fl["pos"]
        return (
            px + rx * radial + tx * wv + f[0] * fwd,
            py + ry * radial + ty * wv + f[1] * fwd,
            pz + rz * radial + tz * wv + f[2] * fwd,
        )

    def render_frame(self, w: int, h: int, t: float) -> QImage:
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        pr = PRESETS[self._preset_key]
        c_wire = _hex_rgb(pr["wire"])
        c_throat = _hex_rgb(pr["throat"])
        c_petal = _hex_rgb(pr["petal"])
        c_stem = _hex_rgb(pr["stem"])
        c_stem_hi = _hex_rgb(pr["stem_hi"])
        c_anther = _hex_rgb(pr["anther"])
        c_spot = _hex_rgb(pr["spot"])
        c_glow = _hex_rgb(pr["glow"])

        cx, cy = w * 0.5, h * 0.53
        scale = min(w / 470.0, h / 660.0)

        bg = QRadialGradient(cx, cy * 0.85, max(w, h) * 0.78)
        bg.setColorAt(0.0, QColor(pr["bg_top"]))
        bg.setColorAt(1.0, QColor(pr["bg_bot"]))
        p.fillRect(0, 0, w, h, QBrush(bg))

        aura_p = smoothstep(1.5, 9.0, t)
        if aura_p > 0.01:
            ar = min(w, h) * 0.46
            ag = QRadialGradient(cx, cy - 20 * scale, ar)
            ag.setColorAt(0.0, _qcol(c_glow, 0.22 * aura_p))
            ag.setColorAt(0.55, _qcol(c_throat, 0.07 * aura_p))
            ag.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.fillRect(0, 0, w, h, QBrush(ag))

        cur_yaw = self._yaw + math.sin(t * 0.35) * 0.14
        cur_pitch = self._pitch + math.cos(t * 0.28) * 0.03

        # Partículas ambientales
        p.setPen(Qt.PenStyle.NoPen)
        for idx, m in enumerate(self._motes):
            tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.2 + m[5]))
            p.setBrush(_qcol(c_petal if idx % 3 == 0 else c_wire, tw * 0.62))
            p.drawEllipse(QPointF(m[0] * w, m[1] * h), m[2], m[2])

        draw_ops: list[tuple[float, int, object]] = []
        stem_fill = smoothstep(5.5, 9.8, t)
        stem_wire_fade = 0.55 if self._wire_always else (1.0 - smoothstep(9.5, 13.0, t) * 0.85)

        # Tallos
        for s in STEMS:
            grow = ease_out_cubic(clamp((t - s["delay"]) / 2.2))
            if grow <= 0.01:
                continue
            segs = 12
            max_seg = max(1, int(segs * grow))
            for k in range(max_seg):
                t0, t1 = k / segs, min(grow, (k + 1) / segs)
                p0, p1 = _eval_stem(s, t0), _eval_stem(s, t1)
                r0, r1 = s["r"] * (1.0 - t0 * 0.25), s["r"] * (1.0 - t1 * 0.25)
                aL = self._project(p0[0] - r0, p0[1], p0[2], cur_yaw, cur_pitch, cx, cy, scale)
                aR = self._project(p0[0] + r0, p0[1], p0[2], cur_yaw, cur_pitch, cx, cy, scale)
                bR = self._project(p1[0] + r1, p1[1], p1[2], cur_yaw, cur_pitch, cx, cy, scale)
                bL = self._project(p1[0] - r1, p1[1], p1[2], cur_yaw, cur_pitch, cx, cy, scale)
                za = (aL[2] + bR[2]) * 0.5 + 15.0
                if stem_fill > 0.02:
                    col = _mix_rgb(c_stem, c_stem_hi, 0.25 + 0.35 * t1)
                    st_c = _qcol(c_stem_hi, 0.42 * stem_wire_fade) if stem_wire_fade > 0.06 else None
                    draw_ops.append((za, 0, ([aL, aR, bR, bL], _qcol(col, 0.88 * stem_fill), st_c)))
                else:
                    wc = _qcol(c_stem_hi, 0.72)
                    draw_ops.append((za, 1, (aL, bL, wc, 1.0)))
                    draw_ops.append((za, 1, (aR, bR, wc, 1.0)))
                    draw_ops.append((za, 1, (aL, aR, _qcol(c_stem_hi, 0.45), 0.8)))

        # Hojas lanceoladas
        for lf in LEAVES:
            grow = ease_out_cubic(clamp((t - lf["delay"]) / 1.5))
            if grow <= 0.02:
                continue
            base = _eval_stem(STEMS[lf["stem"]], lf["t"])
            nu = 7
            grid = []
            for iu in range(nu + 1):
                u = (iu / nu) * grow
                arch_y = math.sin(u * math.pi * 0.78) * lf["len"] * 0.34 - (u ** 2.1) * lf["len"] * 0.28 + lf["pitch"] * u * lf["len"] * 0.5
                ox = lf["side"] * u * lf["len"]
                oz = math.sin(lf["yaw"]) * u * lf["len"] * 0.55
                wv = math.sin(min(1.0, u / max(0.05, grow)) * math.pi) * lf["wid"] * (0.45 + 0.55 * grow)
                c_pt = (base[0] + ox, base[1] + arch_y, base[2] + oz)
                grid.append([
                    self._project(c_pt[0], c_pt[1] + wv * 0.62, c_pt[2] + wv * 0.45, cur_yaw, cur_pitch, cx, cy, scale),
                    self._project(c_pt[0], c_pt[1], c_pt[2], cur_yaw, cur_pitch, cx, cy, scale),
                    self._project(c_pt[0], c_pt[1] - wv * 0.62, c_pt[2] - wv * 0.45, cur_yaw, cur_pitch, cx, cy, scale),
                ])
            for iu in range(nu):
                um = (iu + 0.5) / nu
                for iv in range(2):
                    p00, p01, p11, p10 = grid[iu][iv], grid[iu][iv + 1], grid[iu + 1][iv + 1], grid[iu + 1][iv]
                    za = (p00[2] + p01[2] + p11[2] + p10[2]) * 0.25 + 10.0
                    if stem_fill > 0.02:
                        col = _mix_rgb(c_stem, c_stem_hi, 0.42 - um * 0.15 if iv == 0 else 0.18)
                        st_c = _qcol(c_stem_hi, 0.42 * stem_wire_fade) if stem_wire_fade > 0.06 else None
                        draw_ops.append((za, 0, ([p00, p01, p11, p10], _qcol(col, (0.72 + 0.18 * (1.0 - um)) * stem_fill), st_c)))
                    else:
                        wc = _qcol(c_stem_hi, 0.58)
                        draw_ops.append((za, 1, (p00, p10, wc, 0.9)))
                        draw_ops.append((za, 1, (p01, p11, wc, 0.9)))
                        draw_ops.append((za, 1, (p00, p01, _qcol(c_stem_hi, 0.45), 0.75)))

        # Capullo superior
        bud_wire = ease_out_cubic(clamp((t - BUD["wire_s"]) / 2.2))
        bud_fill = ease_out_cubic(clamp((t - BUD["fill_s"]) / 3.4))
        bud_wf = 0.65 if self._wire_always else (1.0 - smoothstep(10.8, 13.6, t) * 0.92)
        if bud_wire > 0.01:
            nu, nv = 8, 8
            bgrid = []
            for iu in range(nu + 1):
                u = (iu / nu) * bud_wire
                rad = math.sin((u ** 0.72) * math.pi) * BUD["rad"]
                yy = BUD["pos"][1] + u * BUD["len"]
                row = []
                for iv in range(nv + 1):
                    ang = (iv / nv) * math.tau
                    row.append(self._project(BUD["pos"][0] + math.cos(ang) * rad, yy, BUD["pos"][2] + math.sin(ang) * rad, cur_yaw, cur_pitch, cx, cy, scale))
                bgrid.append(row)
            for iu in range(nu):
                um = (iu + 0.5) / nu
                cf = clamp((bud_fill * 1.25 - um) * 3.5)
                for iv in range(nv):
                    p00, p01, p11, p10 = bgrid[iu][iv], bgrid[iu][iv + 1], bgrid[iu + 1][iv + 1], bgrid[iu + 1][iv]
                    za = (p00[2] + p01[2] + p11[2] + p10[2]) * 0.25
                    shade = 0.45 + 0.55 * math.sin((iv / nv) * math.pi)
                    if cf > 0.02:
                        col = _mix_rgb(c_throat, c_petal, clamp(um * 0.5 + shade * 0.45))
                        st_c = _qcol(c_wire, 0.48 * bud_wf) if bud_wf > 0.06 else None
                        draw_ops.append((za, 0, ([p00, p01, p11, p10], _qcol(col, 0.9 * cf), st_c)))
                    else:
                        draw_ops.append((za, 1, (p00, p10, _qcol(c_wire, 0.65), 0.95)))
                        draw_ops.append((za, 1, (p00, p01, _qcol(c_wire, 0.48), 0.8)))

        # Tres lirios 3D
        wf_global = 0.65 if self._wire_always else (1.0 - smoothstep(10.8, 14.0, t) * 0.94)
        for fi, fl in enumerate(FLOWERS):
            wg = ease_out_cubic(clamp((t - fl["wire_s"]) / 2.6))
            if wg <= 0.01:
                continue
            fw = ease_out_cubic(clamp((t - fl["fill_s"]) / 3.8))
            bo = ease_out_cubic(clamp((t - fl["wire_s"] - 0.4) / 5.2))
            basis = _make_basis(*fl["dir"])
            nu, nv = 9, 6
            for pi in range(6):
                pgrid = []
                for iu in range(nu + 1):
                    u = (iu / nu) * wg
                    row = []
                    for iv in range(nv + 1):
                        v = (iv / nv) * 2.0 - 1.0
                        pt = self._petal_pt(fl, basis, pi, u, v, bo)
                        row.append(self._project(pt[0], pt[1], pt[2], cur_yaw, cur_pitch, cx, cy, scale))
                    pgrid.append(row)
                for iu in range(nu):
                    um = (iu + 0.5) / nu
                    fa = clamp((fw * 1.28 - um) * 3.8)
                    for iv in range(nv):
                        vm = abs(((iv + 0.5) / nv) * 2.0 - 1.0)
                        p00, p01, p11, p10 = pgrid[iu][iv], pgrid[iu][iv + 1], pgrid[iu + 1][iv + 1], pgrid[iu + 1][iv]
                        za = (p00[2] + p01[2] + p11[2] + p10[2]) * 0.25
                        if fa > 0.02:
                            tw = clamp(1.0 - um * 1.48 - vm * 0.42)
                            mr = (1.0 - vm) * (1.0 - um * 0.65) * 0.25
                            bc = _mix_rgb(c_petal, c_throat, clamp(tw * 0.92 + mr * 0.35))
                            ec = _mix_rgb(bc, (255, 255, 255), clamp((um - 0.45) * 0.45 + vm * 0.22, 0.0, 0.55))
                            st_c = _qcol(c_wire, 0.46 * wf_global) if wf_global > 0.05 else None
                            draw_ops.append((za, 0, ([p00, p01, p11, p10], _qcol(ec, (0.86 + 0.14 * (1.0 - vm * 0.4)) * fa), st_c)))
                        else:
                            draw_ops.append((za, 1, (p00, p10, _qcol(c_wire, 0.62 * wg), 0.95)))
                            draw_ops.append((za, 1, (p00, p01, _qcol(c_wire, 0.46 * wg), 0.78)))

            if fw > 0.22:
                sa_sp = smoothstep(0.22, 0.78, fw)
                for sp_p, sp_u, sp_v, sp_r in self._spots[fi]:
                    if sp_u > fw * 1.05:
                        continue
                    pt = self._petal_pt(fl, basis, sp_p, sp_u, sp_v, bo)
                    pr_pt = self._project(pt[0], pt[1], pt[2], cur_yaw, cur_pitch, cx, cy, scale)
                    draw_ops.append((pr_pt[2] - 2.5, 2, (pr_pt[0], pr_pt[1], sp_r * scale * pr_pt[3] * 0.85, _qcol(c_spot, 0.76 * sa_sp))))

            st_p = smoothstep(0.18, 0.82, fw)
            if st_p > 0.02:
                f_b, r_b, u_b = basis
                for k in range(6):
                    ang = fl["roll"] + ((k + 0.5) * math.tau) / 6.0
                    ca, sa_v = math.cos(ang), math.sin(ang)
                    rx = r_b[0] * ca + u_b[0] * sa_v
                    ry = r_b[1] * ca + u_b[1] * sa_v
                    rz = r_b[2] * ca + u_b[2] * sa_v
                    sl = fl["size"] * 0.44 * st_p
                    p0 = self._project(*fl["pos"], cur_yaw, cur_pitch, cx, cy, scale)
                    p1 = self._project(
                        fl["pos"][0] + rx * sl * 0.45 + f_b[0] * sl * 0.62,
                        fl["pos"][1] + ry * sl * 0.45 + f_b[1] * sl * 0.62,
                        fl["pos"][2] + rz * sl * 0.45 + f_b[2] * sl * 0.62,
                        cur_yaw, cur_pitch, cx, cy, scale,
                    )
                    p2 = self._project(
                        fl["pos"][0] + rx * sl * 0.82 + f_b[0] * sl * 0.85,
                        fl["pos"][1] + ry * sl * 0.82 + f_b[1] * sl * 0.85,
                        fl["pos"][2] + rz * sl * 0.82 + f_b[2] * sl * 0.85,
                        cur_yaw, cur_pitch, cx, cy, scale,
                    )
                    draw_ops.append((p1[2] - 3.0, 1, (p0, p1, _qcol(c_petal, 0.82 * st_p), 1.4)))
                    draw_ops.append((p2[2] - 3.0, 1, (p1, p2, _qcol(c_petal, 0.82 * st_p), 1.2)))
                    draw_ops.append((p2[2] - 4.0, 2, (p2[0], p2[1], 3.1 * scale * p2[3], _qcol(c_anther, 0.95 * st_p))))

        draw_ops.sort(key=lambda item: item[0], reverse=True)
        for _z, kind, payload in draw_ops:
            if kind == 0:
                pts, fill_c, stroke_c = payload
                poly = QPolygonF([QPointF(pt[0], pt[1]) for pt in pts])
                p.setBrush(fill_c)
                p.setPen(QPen(stroke_c, 0.75) if stroke_c is not None else Qt.PenStyle.NoPen)
                p.drawPolygon(poly)
            elif kind == 1:
                a_pt, b_pt, col_c, lw = payload
                p.setPen(QPen(col_c, lw))
                p.drawLine(QPointF(a_pt[0], a_pt[1]), QPointF(b_pt[0], b_pt[1]))
            else:
                dx, dy, dr, col_c = payload
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(col_c)
                p.drawEllipse(QPointF(dx, dy), max(0.8, dr), max(0.8, dr))

        # Chispas por click
        p.setPen(Qt.PenStyle.NoPen)
        for b in self._bursts:
            a = clamp(1.0 - b[4] / b[5])
            p.setBrush(_qcol(c_petal if b[6] > 0.5 else c_wire, a * 0.92))
            p.drawEllipse(QPointF(b[0], b[1]), 2.5 * (0.4 + a), 2.5 * (0.4 + a))

        # HUD botánico minimalista
        if self._show_hud:
            pad_x = max(20.0, w * 0.036)
            p.setFont(QFont("Monospace", 11, QFont.Weight.Bold))
            p.setPen(QColor(255, 250, 255, 225))
            p.drawText(QPointF(pad_x, 36.0), pr["title"])
            p.setFont(QFont("Monospace", 8))
            p.setPen(_qcol(c_wire, 0.72))
            p.drawText(QPointF(pad_x, 52.0), pr["subtitle"])

            prog = clamp(t / 13.8)
            bar_w = min(260.0, w * 0.36)
            bar_y = h - 32.0
            p.fillRect(QRectF(pad_x, bar_y, bar_w, 2.0), QColor(255, 255, 255, 36))
            p.fillRect(QRectF(pad_x, bar_y, bar_w * prog, 2.0), _qcol(c_petal, 0.9))
            stage = (
                "STAGE 01 · STEM WIREFRAME" if t < 3.2 else
                "STAGE 02 · PETAL MESH" if t < 6.8 else
                "STAGE 03 · RADIAL SHADER BLOOM" if t < 11.4 else
                "STAGE 04 · FULL BOTANICAL RENDER"
            )
            p.drawText(QPointF(pad_x, bar_y - 8.0), stage)

        p.end()
        return img

    def paintEvent(self, _event) -> None:  # noqa: N802
        frame = self.render_frame(self.width(), self.height(), self._elapsed)
        qp = QPainter(self)
        qp.drawImage(0, 0, frame)
        qp.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self._drag = True
        self._last_pos = event.position()
        for _ in range(18):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(28.0, 120.0)
            self._bursts.append([event.position().x(), event.position().y(), math.cos(ang) * spd, math.sin(ang) * spd, 0.0, random.uniform(0.8, 1.5), random.random()])

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if not self._drag:
            return
        dx = event.position().x() - self._last_pos.x()
        dy = event.position().y() - self._last_pos.y()
        self._last_pos = event.position()
        self._yaw += dx * 0.008
        self._pitch = clamp(self._pitch + dy * 0.006, -0.65, 0.65)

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
            self._paused = False
            self._bursts.clear()
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_W:
            self._wire_always = not self._wire_always
        elif k == Qt.Key.Key_H:
            self._show_hud = not self._show_hud
        elif Qt.Key.Key_1 <= k <= Qt.Key.Key_6:
            self._preset_key = PRESET_ORDER[int(k - Qt.Key.Key_1)]


def main() -> None:
    run_scene_app(LiliumOrientalisWidget, snapshot_size=(820, 920))


if __name__ == "__main__":
    main()
