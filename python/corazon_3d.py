"""Corazón 3D — Diamante & Partículas (PyQt6 + NumPy).

Escena 3D interactiva equivalente a `web/corazon_3d.html`:
corazón diamante central con malla facetada biselada (flat-shading Phong +
especular + Painter's sort), rodeado de 1,100 partículas paramétricas en forma
de corazón, 750 partículas de polvo estelar 3D, 60 corazoncitos parpadeantes y
el título luminoso "PARA TI".

Controles:
    Arrastrar -> rotar cámara 3D
    Espacio   -> pausar / reanudar
    R         -> centrar ángulo y reiniciar
    Esc       -> salir
"""

from __future__ import annotations

import math
import random
import time

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

from love_core import center_window, clamp, parametric_heart_xy, run_scene_app


def _make_heart_sprite(color_hex: str) -> QPixmap:
    pm = QPixmap(48, 48)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.translate(24.0, 17.0)
    p.scale(0.32, 0.32)

    col = QColor(color_hex)
    glow = QRadialGradient(0.0, 18.0, 68.0)
    glow.setColorAt(0.0, col)
    glow.setColorAt(1.0, QColor(0, 0, 0, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(glow)
    p.drawEllipse(QPointF(0.0, 18.0), 68.0, 68.0)

    path = QPainterPath()
    path.moveTo(0, 0)
    path.cubicTo(0, -10, -15, -25, -35, -25)
    path.cubicTo(-65, -25, -65, 10, -65, 10)
    path.cubicTo(-65, 30, -35, 50, 0, 75)
    path.cubicTo(35, 50, 65, 30, 65, 10)
    path.cubicTo(65, 10, 65, -25, 35, -25)
    path.cubicTo(15, -25, 0, -10, 0, 0)
    p.setBrush(col)
    p.drawPath(path)
    p.end()
    return pm


class Corazon3DWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Corazón 3D — Diamante & Partículas")
        center_window(self, 960, 720, max_h=780)

        self._sprites = [
            _make_heart_sprite("#ff0055"),
            _make_heart_sprite("#ff748c"),
            _make_heart_sprite("#ffffff"),
        ]

        # Malla 3D facetada del corazón diamante (SEG = 22)
        seg = 22
        ring_outer: list[tuple[float, float]] = []
        ring_bevel: list[tuple[float, float]] = []
        ring_inner: list[tuple[float, float]] = []
        for i in range(seg):
            t = (i / seg) * math.tau
            hx, hy = parametric_heart_xy(t)
            x = hx * 0.088
            y = hy * 0.088 + 0.16
            ring_outer.append((x, y))
            ring_bevel.append((x * 0.72, y * 0.72 + 0.05))
            ring_inner.append((x * 0.34, y * 0.34 + 0.09))

        verts: list[tuple[float, float, float]] = []
        faces: list[tuple[int, int, int]] = []

        def add_v(vx: float, vy: float, vz: float) -> int:
            verts.append((vx, vy, vz))
            return len(verts) - 1

        v_fc = add_v(0.0, 0.12, 0.62)
        v_bc = add_v(0.0, 0.12, -0.62)
        idx_fi = [add_v(px, py, 0.50) for px, py in ring_inner]
        idx_fb = [add_v(px, py, 0.32) for px, py in ring_bevel]
        idx_fo = [add_v(px, py, 0.09) for px, py in ring_outer]
        idx_bo = [add_v(px, py, -0.09) for px, py in ring_outer]
        idx_bb = [add_v(px, py, -0.32) for px, py in ring_bevel]
        idx_bi = [add_v(px, py, -0.50) for px, py in ring_inner]

        for i in range(seg):
            n = (i + 1) % seg
            faces.append((v_fc, idx_fi[i], idx_fi[n]))
            faces.append((idx_fi[i], idx_fb[i], idx_fb[n]))
            faces.append((idx_fi[i], idx_fb[n], idx_fi[n]))
            faces.append((idx_fb[i], idx_fo[i], idx_fo[n]))
            faces.append((idx_fb[i], idx_fo[n], idx_fb[n]))
            faces.append((idx_fo[i], idx_bo[i], idx_bo[n]))
            faces.append((idx_fo[i], idx_bo[n], idx_fo[n]))
            faces.append((v_bc, idx_bi[n], idx_bi[i]))
            faces.append((idx_bi[n], idx_bb[n], idx_bb[i]))
            faces.append((idx_bi[n], idx_bb[i], idx_bi[i]))
            faces.append((idx_bb[n], idx_bo[n], idx_bo[i]))
            faces.append((idx_bb[n], idx_bo[i], idx_bb[i]))

        self._verts = np.asarray(verts, dtype=np.float32)
        self._faces = np.asarray(faces, dtype=np.int32)

        # Partículas 3D (vectorizadas en NumPy)
        rng = np.random.default_rng(42)
        self._n_heart = 1100
        n_stars = 750
        total = self._n_heart + n_stars

        t_arr = rng.uniform(0.0, math.tau, self._n_heart)
        s = np.sin(t_arr)
        hx = 16.0 * (s ** 3)
        hy = 13.0 * np.cos(t_arr) - 5.0 * np.cos(2.0 * t_arr) - 2.0 * np.cos(3.0 * t_arr) - np.cos(4.0 * t_arr)

        px = np.empty(total, dtype=np.float32)
        py = np.empty(total, dtype=np.float32)
        pz = np.empty(total, dtype=np.float32)
        px[: self._n_heart] = hx * 0.145 + rng.uniform(-0.04, 0.04, self._n_heart)
        py[: self._n_heart] = hy * 0.145 + 0.16 + rng.uniform(-0.04, 0.04, self._n_heart)
        pz[: self._n_heart] = rng.uniform(-0.09, 0.09, self._n_heart)
        px[self._n_heart :] = rng.uniform(-8.0, 8.0, n_stars)
        py[self._n_heart :] = rng.uniform(-7.0, 7.0, n_stars)
        pz[self._n_heart :] = rng.uniform(-6.0, 6.0, n_stars)

        self._p_base = np.stack([px, py, pz], axis=1)
        self._p_color = rng.integers(0, 3, size=total)
        self._p_phase = rng.uniform(0.0, math.tau, size=total).astype(np.float32)
        self._p_is_heart = np.arange(total) < self._n_heart

        # 60 corazoncitos flotantes de fondo
        py_rng = random.Random(77)
        self._float_hearts = [
            [
                py_rng.uniform(-6.0, 6.0),
                py_rng.uniform(-5.0, 5.0),
                py_rng.uniform(-4.7, 2.3),
                py_rng.uniform(0.0, math.tau),
                i % 2,
                10.0 + py_rng.random() * 10.0,
            ]
            for i in range(60)
        ]

        self._elapsed = 0.0
        self._rot_y = 0.25
        self._rot_x = 0.12
        self._paused = False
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
            if not self._drag:
                self._rot_y += dt * 0.42
                self._rot_x = math.sin(self._elapsed * 0.45) * 0.22
            for fh in self._float_hearts:
                prev_s = math.sin(fh[3])
                fh[3] += 0.018
                if math.sin(fh[3]) <= 0.0 < prev_s:
                    fh[0] = random.uniform(-6.0, 6.0)
                    fh[1] = random.uniform(-5.0, 5.0)
                    fh[2] = random.uniform(-4.7, 2.3)
        self.update()

    def render_to_painter(self, p: QPainter, w: int, h: int, t: float) -> None:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Fondo radial profundo
        bg = QRadialGradient(w * 0.5, h * 0.52, max(w, h) * 0.65)
        bg.setColorAt(0.0, QColor("#1d0412"))
        bg.setColorAt(0.45, QColor("#09010b"))
        bg.setColorAt(1.0, QColor("#020004"))
        p.fillRect(0, 0, w, h, bg)

        cam_z = 5.4
        focal = min(w, h) * 0.92
        cx_scr = w * 0.5
        cy_scr = h * 0.53

        rot_y = self._rot_y if self._drag else (0.25 + t * 0.42)
        rot_x = self._rot_x if self._drag else (math.sin(t * 0.45) * 0.22)
        cy, sy = math.cos(rot_y), math.sin(rot_y)
        cx, sx = math.cos(rot_x), math.sin(rot_x)
        pulse = 1.0 + math.sin(t * 2.1) * 0.032

        # A) Corazoncitos flotantes de fondo
        p.save()
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        for fh in self._float_hearts:
            s_val = math.sin(fh[3] + t * 0.6)
            if s_val <= 0.02:
                continue
            pz = fh[2] + cam_z
            if pz <= 0.6:
                continue
            sc = focal / pz
            sxp = cx_scr + fh[0] * sc
            syp = cy_scr - fh[1] * sc
            sz = clamp(fh[5] * (5.2 / pz), 4.0, 28.0)
            p.setOpacity(s_val * 0.72)
            p.drawPixmap(QRectF(sxp - sz * 0.5, syp - sz * 0.5, sz, sz), self._sprites[int(fh[4])], QRectF(0, 0, 48, 48))
        p.restore()

        # B) Partículas 3D vectorizadas (detrás / delante del diamante)
        drift = np.where(self._p_is_heart, 0.08, 0.14).astype(np.float32)
        scale_p = np.where(self._p_is_heart, pulse, 1.0).astype(np.float32)
        bx = self._p_base[:, 0] * scale_p + np.sin(t * 1.9 + self._p_phase) * drift
        by = self._p_base[:, 1] * scale_p + np.cos(t * 2.4 + self._p_phase) * drift
        bz = self._p_base[:, 2] + np.sin(t * 1.4 + self._p_phase) * drift

        x1 = bx * cy + bz * sy
        z1 = -bx * sy + bz * cy
        y2 = by * cx - z1 * sx
        z2 = by * sx + z1 * cx

        pz_arr = z2 + cam_z
        valid = pz_arr > 0.5
        inv = np.where(valid, focal / np.maximum(0.5, pz_arr), 0.0)
        sx_arr = cx_scr + x1 * inv
        sy_arr = cy_scr - y2 * inv
        in_view = valid & (sx_arr > -24) & (sx_arr < w + 24) & (sy_arr > -24) & (sy_arr < h + 24)

        front_indices: list[int] = []
        p.save()
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        for i in np.flatnonzero(in_view):
            idx = int(i)
            is_h = bool(self._p_is_heart[idx])
            pz_v = float(pz_arr[idx])
            sz = clamp((11.5 if is_h else 8.5) * (5.0 / pz_v), 2.5, 20.0)
            alpha = clamp(0.95 - (pz_v - cam_z) * 0.08, 0.35, 0.95) if is_h else clamp(0.55 - (pz_v - cam_z) * 0.04, 0.12, 0.65)
            if float(z2[idx]) < 0.05:
                p.setOpacity(alpha)
                p.drawPixmap(QRectF(float(sx_arr[idx]) - sz * 0.5, float(sy_arr[idx]) - sz * 0.5, sz, sz), self._sprites[int(self._p_color[idx])], QRectF(0, 0, 48, 48))
            else:
                front_indices.append(idx)
        p.restore()

        # C) Corazón Diamante 3D facetado central
        v = self._verts * pulse
        vx1 = v[:, 0] * cy + v[:, 2] * sy
        vz1 = -v[:, 0] * sy + v[:, 2] * cy
        vy2 = v[:, 1] * cx - vz1 * sx
        vz2 = v[:, 1] * sx + vz1 * cx
        vpz = np.maximum(0.5, vz2 + cam_z)
        vinv = focal / vpz
        vsx = cx_scr + vx1 * vinv
        vsy = cy_scr - vy2 * vinv

        # Halo suave detrás de la joya
        halo_r = min(w, h) * 0.34
        halo = QRadialGradient(cx_scr, cy_scr, halo_r)
        halo.setColorAt(0.0, QColor(255, 77, 109, 72))
        halo.setColorAt(0.6, QColor(255, 0, 85, 20))
        halo.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(halo)
        p.drawEllipse(QPointF(cx_scr, cy_scr), halo_r, halo_r)

        # Iluminación Phong vectorizada por cara
        a_idx, b_idx, c_idx = self._faces[:, 0], self._faces[:, 1], self._faces[:, 2]
        rot_v = np.stack([vx1, vy2, vz2], axis=1)
        va, vb, vc = rot_v[a_idx], rot_v[b_idx], rot_v[c_idx]
        norms = np.cross(vb - va, vc - va)
        nlen = np.maximum(1e-6, np.linalg.norm(norms, axis=1, keepdims=True))
        norms = norms / nlen
        flip = norms[:, 2] < 0
        norms[flip] *= -1.0

        light = np.array([0.52, 0.58, 0.63], dtype=np.float32)
        half_v = np.array([0.52, 0.58, 1.63], dtype=np.float32)
        half_v /= np.linalg.norm(half_v)
        diff = np.maximum(0.0, norms @ light)
        spec = np.maximum(0.0, norms @ half_v) ** 26.0
        avg_z = (vpz[a_idx] + vpz[b_idx] + vpz[c_idx]) / 3.0
        order = np.argsort(-avg_z)

        amb = 0.24
        for fi in order:
            f_i = int(fi)
            ia, ib, ic = int(a_idx[f_i]), int(b_idx[f_i]), int(c_idx[f_i])
            df = float(diff[f_i])
            sp = float(spec[f_i])
            r = int(clamp(round(255 * (amb + 0.78 * df) + 255 * sp * 0.85), 0, 255))
            g = int(clamp(round(77 * (amb + 0.72 * df) + 255 * sp * 0.85), 0, 255))
            bl = int(clamp(round(109 * (amb + 0.75 * df) + 255 * sp * 0.90), 0, 255))

            p.setBrush(QColor(r, g, bl, 210))
            p.setPen(QPen(QColor(255, 200, 220, int(clamp(0.12 + sp * 0.45) * 255)), 0.75))
            poly = QPolygonF([
                QPointF(float(vsx[ia]), float(vsy[ia])),
                QPointF(float(vsx[ib]), float(vsy[ib])),
                QPointF(float(vsx[ic]), float(vsy[ic])),
            ])
            p.drawPolygon(poly)

        # D) Partículas frente al diamante
        p.save()
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        for idx in front_indices:
            is_h = bool(self._p_is_heart[idx])
            pz_v = float(pz_arr[idx])
            sz = clamp((11.5 if is_h else 8.5) * (5.0 / pz_v), 2.5, 20.0)
            alpha = clamp(0.95 - (pz_v - cam_z) * 0.08, 0.35, 0.95) if is_h else clamp(0.55 - (pz_v - cam_z) * 0.04, 0.12, 0.65)
            p.setOpacity(alpha)
            p.drawPixmap(QRectF(float(sx_arr[idx]) - sz * 0.5, float(sy_arr[idx]) - sz * 0.5, sz, sz), self._sprites[int(self._p_color[idx])], QRectF(0, 0, 48, 48))
        p.restore()

        # Título luminoso "PARA TI"
        font = QFont("Sans Serif", int(clamp(w * 0.028, 18, 30)), QFont.Weight.DemiBold)
        font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 134)
        p.setFont(font)
        title_rect = QRectF(0, h * 0.06, w, 54)
        p.setPen(QColor(255, 77, 109, 130))
        p.drawText(title_rect.translated(0, 2), Qt.AlignmentFlag.AlignCenter, "PARA TI")
        p.setPen(QColor(255, 245, 250, 240))
        p.drawText(title_rect, Qt.AlignmentFlag.AlignCenter, "PARA TI")

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        self.render_to_painter(p, self.width(), self.height(), self._elapsed)
        p.end()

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
        self._rot_y += dx * 0.008
        self._rot_x = clamp(self._rot_x + dy * 0.006, -1.1, 1.1)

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
            self._rot_y = 0.25
            self._rot_x = 0.12
            self._paused = False
            self._last_tick = time.perf_counter()


def main() -> None:
    run_scene_app(Corazon3DWidget, snapshot_size=(960, 720))


if __name__ == "__main__":
    main()
