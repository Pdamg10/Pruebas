"""Code Sakura 3D — Árbol de Cerezo Fractal en 4 Fases (PyQt6).

Paridad 1:1 con `web/sakura_3d.html` (inspirado en `Code_Sakura`):
- Fase 1 (Skeleton): tronco y ramas fractales 3D en neón esmeralda + anillo luminoso y chispas en la base.
- Fase 2 (Bark): transición suave hacia corteza oscura y rocas zen en la base.
- Fase 3 (Blossoms): copa densa de flores rosadas luminosas brotando sobre las ramas externas.
- Fase 4 (Petals): lluvia continua de pétalos de cerezo flotando con brisa 3D.

Controles:
    Arrastrar -> orbitar cámara 3D
    1..4      -> saltar directo a fase (Skeleton / Bark / Blossoms / Petals)
    C         -> cambiar paleta de estación (6 paletas)
    N         -> generar un nuevo árbol procedural
    Espacio   -> pausar / reanudar
    R         -> reiniciar crecimiento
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
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

from love_core import center_window, clamp, ease_out_cubic, lerp, run_scene_app, smoothstep

PRESET_ORDER = ["classic", "cyber", "moonlight", "autumn", "amethyst", "crimson"]

PRESETS: dict[str, dict[str, str]] = {
    "classic": {
        "name": "Sakura Clásico",
        "bg": "#040407", "ground": "#120c10",
        "skel_core": "#d1fae5", "skel_glow": "#22c55e",
        "bark_dark": "#241410", "bark_light": "#543228",
        "blos_a": "#fff1f7", "blos_b": "#f9a8d4", "blos_c": "#ec4899",
        "rock": "#3f383d",
    },
    "cyber": {
        "name": "Neón Ciber",
        "bg": "#03030d", "ground": "#0c0a1e",
        "skel_core": "#cffafe", "skel_glow": "#06b6d4",
        "bark_dark": "#1b142c", "bark_light": "#433166",
        "blos_a": "#fae8ff", "blos_b": "#e879f9", "blos_c": "#a855f7",
        "rock": "#302b4a",
    },
    "moonlight": {
        "name": "Cerezo Lunar",
        "bg": "#02050d", "ground": "#0a111f",
        "skel_core": "#e0f2fe", "skel_glow": "#38bdf8",
        "bark_dark": "#141a24", "bark_light": "#334155",
        "blos_a": "#ffffff", "blos_b": "#bae6fd", "blos_c": "#60a5fa",
        "rock": "#334155",
    },
    "autumn": {
        "name": "Otoño Momiji",
        "bg": "#090403", "ground": "#180d07",
        "skel_core": "#fef3c7", "skel_glow": "#f59e0b",
        "bark_dark": "#26140c", "bark_light": "#5c3420",
        "blos_a": "#fde68a", "blos_b": "#fb923c", "blos_c": "#dc2626",
        "rock": "#45362e",
    },
    "amethyst": {
        "name": "Wisteria Amatista",
        "bg": "#06020e", "ground": "#130921",
        "skel_core": "#f3e8ff", "skel_glow": "#a855f7",
        "bark_dark": "#1d1226", "bark_light": "#472d5e",
        "blos_a": "#faf5ff", "blos_b": "#d8b4fe", "blos_c": "#9333ea",
        "rock": "#3c2e4d",
    },
    "crimson": {
        "name": "Rubí Nocturno",
        "bg": "#0a0205", "ground": "#1a080f",
        "skel_core": "#ffe4e6", "skel_glow": "#f43f5e",
        "bark_dark": "#241016", "bark_light": "#522531",
        "blos_a": "#fff1f2", "blos_b": "#fda4af", "blos_c": "#e11d48",
        "rock": "#472c34",
    },
}

PHASE_TIMES = [0.0, 3.5, 6.4, 9.6]
PHASE_LABELS = ["01 Skeleton", "02 Bark", "03 Blossoms", "04 Petals"]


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


class Sakura3DWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Code Sakura — Árbol de Cerezo 3D")
        center_window(self, 920, 760, max_h=840)

        self._preset_idx = 0
        self._seed = 42
        self._elapsed = 0.0
        self._paused = False
        self._yaw = 0.2
        self._pitch = 0.16
        self._drag = False
        self._last_pos = QPointF()
        self._last_tick = time.perf_counter()

        self._branches: list[dict[str, float]] = []
        self._blossoms: list[dict[str, float]] = []
        self._rocks: list[dict[str, float]] = []
        self._root_sparks: list[dict[str, float]] = []
        self._petals: list[dict[str, float]] = []
        self._build_tree(self._seed)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(16)

    def _build_tree(self, seed: int) -> None:
        rng = random.Random(seed)
        self._branches.clear()
        self._blossoms.clear()
        self._rocks.clear()
        self._root_sparks.clear()
        self._petals.clear()

        def grow(x: float, y: float, z: float, dx: float, dy: float, dz: float, length: float, rad: float, depth: int, max_d: int, sf: float) -> None:
            ex, ey, ez = x + dx * length, y + dy * length, z + dz * length
            ef = sf + 1.0 / (max_d + 1)
            self._branches.append({
                "x0": x, "y0": y, "z0": z,
                "x1": ex, "y1": ey, "z1": ez,
                "r0": rad, "r1": rad * 0.68,
                "depth": float(depth), "sf": sf, "ef": ef,
            })

            if depth >= max_d - 2:
                cnt = 24 if depth == max_d else 9
                spread = 34.0 if depth == max_d else 22.0
                for _ in range(cnt):
                    t = 0.2 + rng.random() * 0.98
                    self._blossoms.append({
                        "x": lerp(x, ex, t) + (rng.random() - 0.5) * spread * 2.1,
                        "y": lerp(y, ey, t) + (rng.random() - 0.45) * spread * 1.45,
                        "z": lerp(z, ez, t) + (rng.random() - 0.5) * spread * 2.1,
                        "size": 3.2 + rng.random() * 4.8,
                        "tone": float(rng.randint(0, 2)),
                        "delay": rng.random() * 0.72,
                        "phase": rng.random() * math.tau,
                    })

            if depth >= max_d:
                return

            kids = 3 if depth == 0 else (2 + (1 if rng.random() > 0.45 else 0) if depth < 3 else 2)
            for k in range(kids):
                az = (k * math.tau) / kids + (rng.random() - 0.5) * 0.85 + depth * 1.1
                sa = (0.62 + rng.random() * 0.26) if depth == 0 else (0.52 + rng.random() * 0.36)
                ndx = dx + math.cos(az) * sa
                ndy = dy * 0.76 + 0.12 + (rng.random() - 0.42) * 0.26
                ndz = dz + math.sin(az) * sa
                nl = math.sqrt(ndx * ndx + ndy * ndy + ndz * ndz) or 1.0
                grow(ex, ey, ez, ndx / nl, ndy / nl, ndz / nl, length * (0.72 + rng.random() * 0.12), rad * 0.68, depth + 1, max_d, ef)

        t1x, t1y, t1z = (rng.random() - 0.5) * 14.0, 58.0, (rng.random() - 0.5) * 10.0
        self._branches.append({"x0": 0.0, "y0": 0.0, "z0": 0.0, "x1": t1x, "y1": t1y, "z1": t1z, "r0": 15.5, "r1": 11.5, "depth": 0.0, "sf": 0.0, "ef": 0.14})
        grow(t1x, t1y, t1z, (rng.random() - 0.5) * 0.14, 0.98, (rng.random() - 0.5) * 0.14, 62.0, 11.5, 0, 5, 0.12)

        for i in range(11):
            ang = (i / 11.0) * math.tau + rng.random() * 0.4
            dist = 26.0 + rng.random() * 58.0
            self._rocks.append({"x": math.cos(ang) * dist, "y": 4.0 + rng.random() * 7.0, "z": math.sin(ang) * dist, "rx": 10.0 + rng.random() * 14.0, "ry": 7.0 + rng.random() * 9.0})

        for _ in range(72):
            self._root_sparks.append({"ang": rng.random() * math.tau, "rad": 16.0 + rng.random() * 95.0, "y": rng.random() * 28.0, "vy": 14.0 + rng.random() * 28.0, "r": 1.4 + rng.random() * 2.6})

        for _ in range(110):
            src = rng.choice(self._blossoms) if self._blossoms else {"x": 0.0, "y": 180.0, "z": 0.0}
            self._petals.append({
                "x": src["x"] + (rng.random() - 0.5) * 90.0,
                "y": src["y"] + rng.random() * 50.0,
                "z": src["z"] + (rng.random() - 0.5) * 90.0,
                "vx": 16.0 + rng.random() * 28.0,
                "vy": -(22.0 + rng.random() * 26.0),
                "vz": (rng.random() - 0.5) * 20.0,
                "size": 3.0 + rng.random() * 3.5,
                "rot": rng.random() * math.tau,
                "vrot": (rng.random() - 0.5) * 3.2,
                "phase": rng.random() * math.tau,
                "tone": float(rng.randint(0, 2)),
            })

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt
            if not self._drag:
                self._yaw += dt * 0.16
            if self._elapsed > 8.6 and self._blossoms:
                for idx, fp in enumerate(self._petals):
                    fp["x"] += (fp["vx"] + math.sin(self._elapsed * 1.8 + fp["phase"]) * 14.0) * dt
                    fp["y"] += fp["vy"] * dt
                    fp["z"] += (fp["vz"] + math.cos(self._elapsed * 1.4 + fp["phase"]) * 10.0) * dt
                    fp["rot"] += fp["vrot"] * dt
                    if fp["y"] < -15.0:
                        src = self._blossoms[idx % len(self._blossoms)]
                        fp["x"] = src["x"] + random.uniform(-35.0, 35.0)
                        fp["y"] = src["y"] + 10.0
                        fp["z"] = src["z"] + random.uniform(-35.0, 35.0)
        self.update()

    @staticmethod
    def _project(x: float, y: float, z: float, yaw: float, pitch: float, cx: float, cy: float, scale: float):
        cy_a, sy_a = math.cos(yaw), math.sin(yaw)
        cp_a, sp_a = math.cos(pitch), math.sin(pitch)
        x1 = x * cy_a + z * sy_a
        z1 = -x * sy_a + z * cy_a
        y2 = (y - 115.0) * cp_a - z1 * sp_a + 115.0
        z2 = (y - 115.0) * sp_a + z1 * cp_a
        persp = 680.0 / (760.0 + z2)
        return cx + x1 * scale * persp, cy - y2 * scale * persp, z2, persp

    def render_frame(self, w: int, h: int, t: float) -> QImage:
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        pr = PRESETS[PRESET_ORDER[self._preset_idx]]
        c_bg = QColor(pr["bg"])
        c_ground = _hex_rgb(pr["ground"])
        c_skel_core = _hex_rgb(pr["skel_core"])
        c_skel_glow = _hex_rgb(pr["skel_glow"])
        c_bark_d = _hex_rgb(pr["bark_dark"])
        c_bark_l = _hex_rgb(pr["bark_light"])
        c_rock = _hex_rgb(pr["rock"])
        c_blos = [_hex_rgb(pr["blos_a"]), _hex_rgb(pr["blos_b"]), _hex_rgb(pr["blos_c"])]

        cx, cy = w * 0.5, h * 0.72
        scale = min(w / 540.0, h / 520.0)
        yaw = self._yaw

        skel_grow = ease_out_cubic(clamp(t / 3.1))
        bark_p = smoothstep(3.2, 5.8, t)
        skel_energy = 1.0 - bark_p
        blossom_p = ease_out_cubic(clamp((t - 6.0) / 3.2))
        petal_p = smoothstep(8.6, 10.6, t)

        p.fillRect(0, 0, w, h, c_bg)

        gc = self._project(0.0, 0.0, 0.0, yaw, self._pitch, cx, cy, scale)
        fl_r = max(w, h) * 0.52
        fg = QRadialGradient(gc[0], gc[1] + 8.0 * scale, fl_r)
        tint = _mix_rgb(c_ground, c_skel_glow, skel_energy * 0.35) if skel_energy > 0.2 else _mix_rgb(c_ground, c_blos[2], blossom_p * 0.25)
        fg.setColorAt(0.0, _qcol(tint, 0.72))
        fg.setColorAt(0.55, _qcol(c_ground, 0.22))
        fg.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(0, 0, w, h, QBrush(fg))

        # Anillo base
        ring_alpha = lerp(0.18, 0.78, skel_energy)
        ring_col = _qcol(_mix_rgb(c_skel_core, c_skel_glow, 0.35), ring_alpha) if skel_energy > 0.15 else _qcol(c_blos[1], ring_alpha)
        p.setPen(QPen(ring_col, 1.5 if skel_energy > 0.15 else 1.0))
        prev = None
        for i in range(57):
            a = (i / 56.0) * math.tau
            pt = self._project(math.cos(a) * 118.0, 0.0, math.sin(a) * 118.0, yaw, self._pitch, cx, cy, scale)
            if prev is not None:
                p.drawLine(QPointF(prev[0], prev[1]), QPointF(pt[0], pt[1]))
            prev = pt

        if skel_energy > 0.03:
            p.setPen(Qt.PenStyle.NoPen)
            for idx, sp in enumerate(self._root_sparks):
                h_cur = (sp["y"] + t * sp["vy"]) % 44.0
                ang = sp["ang"] + t * 0.35
                pt = self._project(math.cos(ang) * sp["rad"], h_cur, math.sin(ang) * sp["rad"], yaw, self._pitch, cx, cy, scale)
                fade = (1.0 - h_cur / 44.0) * skel_energy
                p.setBrush(_qcol(c_skel_core if idx % 2 == 0 else c_skel_glow, fade * 0.88))
                rr = sp["r"] * pt[3] * scale
                p.drawEllipse(QPointF(pt[0], pt[1]), rr, rr)

        ops: list[tuple[float, str, object]] = []
        rock_appear = smoothstep(2.4, 4.8, t)
        if rock_appear > 0.02:
            for rk in self._rocks:
                pt = self._project(rk["x"], rk["y"] * rock_appear, rk["z"], yaw, self._pitch, cx, cy, scale)
                ops.append((pt[2] + 4.0, "rock", (pt, rk, rock_appear)))

        for b in self._branches:
            sg = clamp((skel_grow - b["sf"]) / max(0.08, b["ef"] - b["sf"]))
            if sg <= 0.01:
                continue
            ex, ey, ez = lerp(b["x0"], b["x1"], sg), lerp(b["y0"], b["y1"], sg), lerp(b["z0"], b["z1"], sg)
            p0 = self._project(b["x0"], b["y0"], b["z0"], yaw, self._pitch, cx, cy, scale)
            p1 = self._project(ex, ey, ez, yaw, self._pitch, cx, cy, scale)
            ops.append(((p0[2] + p1[2]) * 0.5, "branch", (b, p0, p1)))

        if blossom_p > 0.01:
            for bl in self._blossoms:
                lp = ease_out_cubic(clamp((blossom_p - bl["delay"] * 0.65) / 0.38))
                if lp <= 0.01:
                    continue
                sway = math.sin(t * 1.4 + bl["phase"]) * 2.2
                pt = self._project(bl["x"] + sway, bl["y"], bl["z"], yaw, self._pitch, cx, cy, scale)
                ops.append((pt[2] - 2.0, "blossom", (pt, bl, lp)))

        ops.sort(key=lambda item: item[0], reverse=True)
        for _z, kind, payload in ops:
            if kind == "rock":
                pt, rk, ap = payload
                rc = _mix_rgb(c_rock, c_skel_glow, skel_energy * 0.55) if skel_energy > 0.25 else _mix_rgb(c_rock, c_blos[1], blossom_p * 0.16)
                p.setBrush(_qcol(rc, 0.9 * ap))
                p.setPen(QPen(_qcol(c_skel_core, 0.45 * skel_energy), 1.0) if skel_energy > 0.25 else QPen(QColor(255, 255, 255, 30), 1.0))
                p.drawEllipse(QPointF(pt[0], pt[1]), rk["rx"] * scale * pt[3] * ap, rk["ry"] * scale * pt[3] * ap)
            elif kind == "branch":
                b, p0, p1 = payload
                wb = max(1.0, ((b["r0"] + b["r1"]) * 0.5) * scale * ((p0[3] + p1[3]) * 0.5))
                bc = _mix_rgb(c_bark_d, c_bark_l, clamp(0.25 + b["depth"] * 0.12))
                col = _mix_rgb(bc, c_skel_glow, skel_energy * 0.9)
                pen = QPen(_qcol(col, 0.95), wb, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.drawLine(QPointF(p0[0], p0[1]), QPointF(p1[0], p1[1]))
                if skel_energy > 0.06:
                    pen2 = QPen(_qcol(c_skel_core, 0.82 * skel_energy), max(0.8, wb * 0.34), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                    p.setPen(pen2)
                    p.drawLine(QPointF(p0[0], p0[1]), QPointF(p1[0], p1[1]))
            else:
                pt, bl, lp = payload
                sz = bl["size"] * scale * pt[3] * lp
                bc = c_blos[int(bl["tone"])]
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(_qcol(bc, 0.26 * lp))
                p.drawEllipse(QPointF(pt[0], pt[1]), sz * 1.45, sz * 1.45)
                p.setBrush(_qcol(bc, 0.86 * lp))
                p.drawEllipse(QPointF(pt[0], pt[1]), sz * 0.68, sz * 0.68)

        if petal_p > 0.01:
            p.setPen(Qt.PenStyle.NoPen)
            for fp in self._petals:
                pt = self._project(fp["x"], fp["y"], fp["z"], yaw, self._pitch, cx, cy, scale)
                fg_a = clamp((fp["y"] + 15.0) / 45.0)
                s = fp["size"] * scale * pt[3]
                p.save()
                p.translate(pt[0], pt[1])
                p.rotate(math.degrees(fp["rot"]))
                p.setBrush(_qcol(c_blos[int(fp["tone"])], 0.88 * petal_p * fg_a))
                p.drawEllipse(QPointF(0.0, 0.0), s * 1.45, s * 0.72)
                p.restore()

        # HUD de fases arriba centrado
        cur_phase = 0 if t < 3.4 else (1 if t < 6.2 else (2 if t < 9.3 else 3))
        p.setFont(QFont("Monospace", 9, QFont.Weight.Bold))
        hud_text = "   ·   ".join(f"[{lbl}]" if idx == cur_phase else lbl for idx, lbl in enumerate(PHASE_LABELS))
        p.setPen(_qcol(c_skel_core if cur_phase == 0 else c_blos[1], 0.86))
        p.drawText(QRectF(0, 16, w, 26), Qt.AlignmentFlag.AlignCenter, hud_text)

        p.end()
        return img

    def paintEvent(self, _event) -> None:  # noqa: N802
        frame = self.render_frame(self.width(), self.height(), self._elapsed)
        qp = QPainter(self)
        qp.drawImage(0, 0, frame)
        qp.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = True
            self._last_pos = event.position()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if not self._drag:
            return
        dx = event.position().x() - self._last_pos.x()
        dy = event.position().y() - self._last_pos.y()
        self._last_pos = event.position()
        self._yaw += dx * 0.008
        self._pitch = clamp(self._pitch + dy * 0.005, -0.25, 0.65)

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
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_C:
            self._preset_idx = (self._preset_idx + 1) % len(PRESET_ORDER)
        elif k == Qt.Key.Key_N:
            self._seed = (self._seed * 1664525 + 1013904223) & 0xFFFFFFFF
            self._build_tree(self._seed)
            self._elapsed = 0.0
        elif Qt.Key.Key_1 <= k <= Qt.Key.Key_4:
            self._elapsed = PHASE_TIMES[int(k - Qt.Key.Key_1)]


def main() -> None:
    run_scene_app(Sakura3DWidget, snapshot_size=(920, 760))


if __name__ == "__main__":
    main()
