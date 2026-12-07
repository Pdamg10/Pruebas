"""Bloom — Procedural botanical animation engine with real optical glow.

Implements the `bloom` API (`scene`, `glow`) using PyQt6, NumPy, and Pillow
so procedural floral scripts render as smooth 60 FPS animations with genuine
multi-scale bloom post-processing.
"""

from __future__ import annotations

import math
import os
import sys
import time
from dataclasses import dataclass, field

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
# Easing & Geometry Utilities
# ---------------------------------------------------------------------------


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return low if value < low else (high if value > high else value)


def _ease_out_cubic(t: float) -> float:
    t = _clamp(t)
    return 1.0 - (1.0 - t) ** 3


def _ease_in_out_cubic(t: float) -> float:
    t = _clamp(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def _ease_out_back(t: float, overshoot: float = 1.25) -> float:
    t = _clamp(t)
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + overshoot * ((t - 1.0) ** 2)


def _cubic_bezier(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    t: float,
) -> tuple[float, float]:
    u = 1.0 - t
    tt = t * t
    uu = u * u
    uuu = uu * u
    ttt = tt * t
    x = uuu * p0[0] + 3.0 * uu * t * p1[0] + 3.0 * u * tt * p2[0] + ttt * p3[0]
    y = uuu * p0[1] + 3.0 * uu * t * p1[1] + 3.0 * u * tt * p2[1] + ttt * p3[1]
    return x, y


def _cubic_bezier_tangent(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    t: float,
) -> tuple[float, float]:
    u = 1.0 - t
    dx = (
        3.0 * u * u * (p1[0] - p0[0])
        + 6.0 * u * t * (p2[0] - p1[0])
        + 3.0 * t * t * (p3[0] - p2[0])
    )
    dy = (
        3.0 * u * u * (p1[1] - p0[1])
        + 6.0 * u * t * (p2[1] - p1[1])
        + 3.0 * t * t * (p3[1] - p2[1])
    )
    return dx, dy


# ---------------------------------------------------------------------------
# Color Palettes
# ---------------------------------------------------------------------------

BACKGROUNDS: dict[str, tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = {
    "midnight": ((16, 26, 56), (7, 11, 26), (2, 4, 10)),
    "night": ((18, 22, 44), (8, 10, 22), (3, 4, 10)),
    "twilight": ((38, 24, 62), (16, 12, 34), (5, 5, 14)),
    "obsidian": ((20, 20, 26), (10, 10, 14), (3, 3, 5)),
    "black": ((10, 10, 12), (4, 4, 6), (0, 0, 0)),
}


# ---------------------------------------------------------------------------
# Scene Data Model (Public API)
# ---------------------------------------------------------------------------


@dataclass
class _StemSpec:
    height: float = 620.0
    curve: float = 0.35


@dataclass
class _LeavesSpec:
    pairs: int = 2
    size: float = 210.0


@dataclass
class _PetalSpec:
    angle_deg: float
    index: int
    length: float | None = None
    width: float | None = None


@dataclass
class _SeedSpec:
    radius: float
    angle_rad: float
    index: int


@dataclass
class Scene:
    """Declarative botanical scene collected before rendering."""

    bg: str = "midnight"
    width: int = 1000
    height: int = 1080
    stem_spec: _StemSpec | None = None
    leaves_spec: _LeavesSpec | None = None
    petals: list[_PetalSpec] = field(default_factory=list)
    seeds: list[_SeedSpec] = field(default_factory=list)

    def stem(self, height: float = 620.0, curve: float = 0.35) -> "Scene":
        self.stem_spec = _StemSpec(height=float(height), curve=float(curve))
        return self

    def leaves(self, pairs: int = 2, size: float = 210.0) -> "Scene":
        self.leaves_spec = _LeavesSpec(pairs=int(pairs), size=float(size))
        return self

    def petal(
        self,
        angle: float,
        length: float | None = None,
        width: float | None = None,
    ) -> "Scene":
        self.petals.append(
            _PetalSpec(
                angle_deg=float(angle),
                index=len(self.petals),
                length=length,
                width=width,
            )
        )
        return self

    def seed(self, radius: float, angle: float) -> "Scene":
        self.seeds.append(
            _SeedSpec(
                radius=float(radius),
                angle_rad=float(angle),
                index=len(self.seeds),
            )
        )
        return self

    def render(self, glow_intensity: float = 0.0) -> None:
        GlowEffect(self, intensity=glow_intensity).render()


class GlowEffect:
    """Post-processing optical bloom wrapper around a Scene."""

    def __init__(self, target: Scene, intensity: float = 0.9) -> None:
        self.scene = target
        self.intensity = _clamp(float(intensity), 0.0, 2.0)

    def render(self) -> None:
        export_spec = os.environ.get("BLOOM_EXPORT_FRAMES", "").strip()
        app = QApplication.instance() or QApplication(sys.argv)

        widget = _BloomCanvasWidget(self.scene, self.intensity)

        if export_spec:
            # Format: "1.5:/tmp/f1.png,4.0:/tmp/f2.png"
            for entry in export_spec.split(","):
                if ":" not in entry:
                    continue
                t_str, out_path = entry.split(":", 1)
                frame_img = widget.render_snapshot(float(t_str))
                frame_img.save(out_path.strip())
            return

        widget.show()
        app.exec()


def scene(bg: str = "midnight", width: int = 1000, height: int = 1080) -> Scene:
    """Create a new botanical Scene."""
    return Scene(bg=bg, width=width, height=height)


def glow(target: Scene, intensity: float = 0.9) -> GlowEffect:
    """Apply an optical bloom/glow pass to a Scene."""
    return GlowEffect(target=target, intensity=intensity)


# ---------------------------------------------------------------------------
# Botanical Renderer & Multi-Scale Optical Bloom
# ---------------------------------------------------------------------------


class _BloomRenderer:
    """Renders the blooming sunflower at time `t` with cached seed layer + bloom."""

    LOGICAL_W = 1000
    LOGICAL_H = 1080

    def __init__(self, scene_obj: Scene, glow_intensity: float) -> None:
        self.scene = scene_obj
        self.glow_intensity = glow_intensity

        self._rng = np.random.default_rng(42)

        # Layout & stem Bezier points
        stem_h = scene_obj.stem_spec.height if scene_obj.stem_spec else 620.0
        curve = scene_obj.stem_spec.curve if scene_obj.stem_spec else 0.35

        self.stem_base = (488.0, 1068.0)
        self.head_center = (504.0, max(340.0, 1068.0 - stem_h))
        dy = self.stem_base[1] - self.head_center[1]
        self.stem_c1 = (self.stem_base[0] - 185.0 * curve, self.stem_base[1] - dy * 0.34)
        self.stem_c2 = (self.head_center[0] + 165.0 * curve, self.stem_base[1] - dy * 0.72)

        # Seed geometry metrics
        self.max_seed_r = max((s.radius for s in scene_obj.seeds), default=145.0)
        self.petal_inner_r = self.max_seed_r * 0.78
        self.petal_default_len = max(135.0, self.max_seed_r * 1.16)
        self.petal_default_w = max(36.0, self.petal_default_len * 0.28)

        # Precompute deterministic stars for the midnight sky
        n_stars = 95
        self._stars = [
            (
                float(self._rng.uniform(20, self.LOGICAL_W - 20)),
                float(self._rng.uniform(20, self.LOGICAL_H - 120)),
                float(self._rng.uniform(0.8, 2.2)),
                float(self._rng.uniform(0.0, math.tau)),
                float(self._rng.uniform(0.6, 1.8)),
                float(self._rng.uniform(0.28, 0.85)),
            )
            for _ in range(n_stars)
        ]

        # Precompute drifting golden pollen/firefly motes
        n_motes = 34
        self._motes = [
            (
                float(self._rng.uniform(-290, 290)),
                float(self._rng.uniform(-260, 280)),
                float(self._rng.uniform(1.8, 4.4)),
                float(self._rng.uniform(14.0, 36.0)),
                float(self._rng.uniform(0.0, math.tau)),
                float(self._rng.uniform(0.4, 1.1)),
            )
            for _ in range(n_motes)
        ]

        # Precompute per-petal subtle organic variation (deterministic)
        self._petal_jitter = [
            (
                float(self._rng.uniform(0.95, 1.06)),  # length scale
                float(self._rng.uniform(0.93, 1.07)),  # width scale
                float(self._rng.uniform(-0.08, 0.08)),  # tip bend
            )
            for _ in range(max(1, len(scene_obj.petals)))
        ]

        # Precompute per-seed start/end timing and colors
        total_seeds = max(1, len(scene_obj.seeds))
        self._seed_meta: list[tuple[float, float, float, float, float, QColor, QColor]] = []
        for s in scene_obj.seeds:
            r_norm = _clamp(s.radius / max(1.0, self.max_seed_r))
            x = s.radius * math.cos(s.angle_rad)
            y = s.radius * math.sin(s.angle_rad)

            # Seed bloom wave sweeps smoothly from center outward (t = 2.8s -> 6.1s)
            frac = s.index / total_seeds
            t_start = 2.8 + frac * 2.85
            t_dur = 0.48

            # Rich botanical center-to-outer color ramp (deep espresso -> copper -> warm honey-gold)
            if r_norm < 0.36:
                u = r_norm / 0.36
                cr = int(38 + u * 44)
                cg = int(15 + u * 18)
                cb = int(6 + u * 6)
            elif r_norm < 0.74:
                u = (r_norm - 0.36) / 0.38
                cr = int(82 + u * 78)
                cg = int(33 + u * 45)
                cb = int(12 + u * 6)
            else:
                u = (r_norm - 0.74) / 0.26
                cr = int(160 + u * 68)
                cg = int(78 + u * 74)
                cb = int(18 + u * 16)

            base_col = QColor(cr, cg, cb)
            hi_col = QColor(
                min(255, cr + 54),
                min(255, cg + 44),
                min(255, cb + 18),
                195,
            )
            dot_size = 2.6 + (r_norm ** 0.85) * 3.4
            self._seed_meta.append((x, y, s.angle_rad, dot_size, t_start, base_col, hi_col))
            self._seed_t_dur = t_dur

        # Cached background + incremental settled-seeds layer + settled-petals layer for 60 FPS
        self._bg_cache: QImage | None = None
        self._seed_cache_size = int(math.ceil(self.max_seed_r * 2.35))
        if self._seed_cache_size % 2 != 0:
            self._seed_cache_size += 1
        self._settled_seeds_img = QImage(
            self._seed_cache_size,
            self._seed_cache_size,
            QImage.Format.Format_ARGB32_Premultiplied,
        )
        self._petal_cache_size = int(math.ceil((self.petal_inner_r + self.petal_default_len * 1.15) * 2.1))
        if self._petal_cache_size % 2 != 0:
            self._petal_cache_size += 1
        self._petals_cache_img: QImage | None = None
        self._petals_bloom_done_t = 5.35
        self.reset_caches()

    def reset_caches(self) -> None:
        self._settled_seeds_img.fill(Qt.GlobalColor.transparent)
        self._settled_count = 0
        self._petals_cache_img = None
        self._last_t = -1.0

    # ---- Background -------------------------------------------------------

    def _ensure_bg_cache(self, w: int, h: int) -> QImage:
        if self._bg_cache is not None and self._bg_cache.width() == w and self._bg_cache.height() == h:
            return self._bg_cache

        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        c_inner, c_mid, c_outer = BACKGROUNDS.get(self.scene.bg.lower(), BACKGROUNDS["midnight"])
        grad = QRadialGradient(w * 0.50, h * 0.40, max(w, h) * 0.78)
        grad.setColorAt(0.0, QColor(*c_inner))
        grad.setColorAt(0.45, QColor(*c_mid))
        grad.setColorAt(1.0, QColor(*c_outer))
        p.fillRect(0, 0, w, h, grad)
        p.end()

        self._bg_cache = img
        return img

    # ---- Subtle Sway Calculation ------------------------------------------

    def _sway_offset(self, t: float) -> tuple[float, float]:
        """Gentle living wind sway that fades in after stem reaches height."""
        sway_amp = _ease_in_out_cubic((t - 2.0) / 3.0)
        dx = math.sin(t * 0.85) * 9.5 * sway_amp
        angle_deg = math.sin(t * 0.85 - 0.35) * 1.8 * sway_amp
        return dx, angle_deg

    def _animated_stem_points(self, t: float) -> tuple[
        tuple[float, float],
        tuple[float, float],
        tuple[float, float],
        tuple[float, float],
    ]:
        dx, _ = self._sway_offset(t)
        p0 = self.stem_base
        p1 = (self.stem_c1[0] + dx * 0.25, self.stem_c1[1])
        p2 = (self.stem_c2[0] + dx * 0.65, self.stem_c2[1])
        p3 = (self.head_center[0] + dx, self.head_center[1])
        return p0, p1, p2, p3

    # ---- Drawing Passes ---------------------------------------------------

    def _draw_stars(self, p: QPainter, t: float) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        for sx, sy, sr, phase, speed, base_alpha in self._stars:
            twinkle = 0.55 + 0.45 * math.sin(t * speed + phase)
            alpha = int(255 * base_alpha * twinkle)
            p.setBrush(QColor(215, 228, 255, alpha))
            p.drawEllipse(QPointF(sx, sy), sr, sr)

    def _draw_ambient_halo(self, p: QPainter, head: tuple[float, float], t: float) -> None:
        bloom_strength = _ease_out_cubic((t - 1.8) / 4.2)
        if bloom_strength <= 0.001 or self.glow_intensity <= 0.0:
            return
        pulse = 0.94 + 0.06 * math.sin(t * 1.4)
        intensity = min(1.3, self.glow_intensity) * bloom_strength * pulse
        radius = (self.max_seed_r + self.petal_default_len) * 1.55

        grad = QRadialGradient(head[0], head[1], radius)
        grad.setColorAt(0.0, QColor(255, 200, 70, int(92 * intensity)))
        grad.setColorAt(0.35, QColor(255, 148, 28, int(52 * intensity)))
        grad.setColorAt(0.68, QColor(120, 72, 22, int(18 * intensity)))
        grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawEllipse(QPointF(head[0], head[1]), radius, radius)

    def _draw_stem(self, p: QPainter, pts: tuple, t: float) -> None:
        if self.scene.stem_spec is None:
            return
        grow = _ease_in_out_cubic(t / 1.85)
        if grow <= 0.005:
            return

        p0, p1, p2, p3 = pts
        steps = max(12, int(44 * grow))
        left_pts: list[QPointF] = []
        right_pts: list[QPointF] = []
        center_pts: list[QPointF] = []

        for i in range(steps + 1):
            s = (i / steps) * grow
            x, y = _cubic_bezier(p0, p1, p2, p3, s)
            tx, ty = _cubic_bezier_tangent(p0, p1, p2, p3, s)
            mag = math.hypot(tx, ty) or 1.0
            nx, ny = -ty / mag, tx / mag
            half_w = (8.8 - 3.0 * s)

            center_pts.append(QPointF(x, y))
            left_pts.append(QPointF(x + nx * half_w, y + ny * half_w))
            right_pts.append(QPointF(x - nx * half_w, y - ny * half_w))

        # Smooth continuous tapered ribbon polygon (zero segmentation artifacts)
        ribbon = QPainterPath()
        ribbon.moveTo(left_pts[0])
        for pt in left_pts[1:]:
            ribbon.lineTo(pt)
        for pt in reversed(right_pts):
            ribbon.lineTo(pt)
        ribbon.closeSubpath()

        grad = QLinearGradient(p0[0] - 12.0, p0[1], p3[0] + 12.0, p3[1])
        grad.setColorAt(0.0, QColor(20, 62, 32))
        grad.setColorAt(0.5, QColor(36, 102, 48))
        grad.setColorAt(1.0, QColor(58, 134, 60))

        p.setBrush(grad)
        p.setPen(QPen(QColor(13, 38, 20, 235), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(ribbon)

        # Single continuous sunlit highlight spline along the stem
        hi_path = QPainterPath()
        hi_path.moveTo(center_pts[0].x() - 2.2, center_pts[0].y())
        for pt in center_pts[1:]:
            hi_path.lineTo(pt.x() - 2.2, pt.y())
        hi_pen = QPen(QColor(126, 198, 96, 115), 2.4)
        hi_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        hi_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(hi_pen)
        p.drawPath(hi_path)

    def _draw_single_leaf(
        self,
        p: QPainter,
        anchor: tuple[float, float],
        base_angle_deg: float,
        length: float,
        side: int,
        progress: float,
    ) -> None:
        if progress <= 0.005:
            return

        scale = _ease_out_back(progress, overshoot=0.65)
        scale = max(0.0, scale)
        # Unfurl angle gently opens outward as the leaf grows
        unfurl_angle = base_angle_deg + side * (1.0 - _ease_out_cubic(progress)) * 24.0

        L = length * scale
        W = L * 0.44

        p.save()
        p.translate(anchor[0], anchor[1])
        p.rotate(unfurl_angle)

        # Botanical cordate-lanceolate sunflower leaf silhouette
        path = QPainterPath()
        path.moveTo(0.0, 0.0)
        path.cubicTo(
            L * 0.16, -W * 0.85,
            L * 0.62, -W * 0.72,
            L, -W * 0.04 * side,
        )
        path.cubicTo(
            L * 0.64, W * 0.70,
            L * 0.18, W * 0.82,
            0.0, 0.0,
        )
        path.closeSubpath()

        grad = QLinearGradient(0.0, 0.0, L, 0.0)
        grad.setColorAt(0.0, QColor(20, 58, 30))
        grad.setColorAt(0.45, QColor(42, 112, 54))
        grad.setColorAt(0.85, QColor(74, 152, 70))
        grad.setColorAt(1.0, QColor(112, 184, 88))

        p.setBrush(grad)
        p.setPen(QPen(QColor(18, 48, 25, 220), 2.0))
        p.drawPath(path)

        # Central glowing midrib vein
        vein_pen = QPen(QColor(150, 218, 112, 155), max(1.2, 2.6 * scale))
        vein_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(vein_pen)
        midrib = QPainterPath()
        midrib.moveTo(L * 0.02, 0.0)
        midrib.quadTo(L * 0.52, -W * 0.05 * side, L * 0.90, -W * 0.03 * side)
        p.drawPath(midrib)

        # Subtle lateral veins
        sub_pen = QPen(QColor(140, 206, 108, 92), max(0.8, 1.3 * scale))
        sub_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(sub_pen)
        for frac in (0.24, 0.44, 0.64):
            vx = L * frac
            span = W * (0.52 - abs(frac - 0.36) * 0.65)
            p.drawLine(QPointF(vx, 0.0), QPointF(vx + L * 0.13, -span))
            p.drawLine(QPointF(vx, 0.0), QPointF(vx + L * 0.13, span))

        p.restore()

    def _draw_leaves(self, p: QPainter, pts: tuple, t: float) -> None:
        if self.scene.leaves_spec is None or self.scene.leaves_spec.pairs <= 0:
            return

        pairs = self.scene.leaves_spec.pairs
        size = self.scene.leaves_spec.size
        p0, p1, p2, p3 = pts
        stem_grow = _ease_in_out_cubic(t / 1.85)

        for pair_idx in range(pairs):
            # Keep leaves balanced cleanly below the lower petal crown
            base_s = 0.22 + (pair_idx / max(1, pairs)) * 0.34
            pair_scale = 0.96 - pair_idx * 0.17

            for side in (-1, 1):
                # Slight natural stagger between left & right leaf
                s_pos = _clamp(base_s + (0.032 if side > 0 else 0.0), 0.16, 0.54)
                if stem_grow < s_pos * 0.95:
                    continue

                anchor = _cubic_bezier(p0, p1, p2, p3, s_pos)
                tx, ty = _cubic_bezier_tangent(p0, p1, p2, p3, s_pos)
                stem_ang = math.degrees(math.atan2(ty, tx))
                # Leaf angles gracefully outward with clear breathing space
                leaf_angle = stem_ang + side * (62.0 + pair_idx * 8.0)

                t_leaf_start = 0.72 + pair_idx * 0.42 + (0.14 if side > 0 else 0.0)
                leaf_prog = _clamp((t - t_leaf_start) / 1.15)
                self._draw_single_leaf(
                    p,
                    anchor,
                    leaf_angle,
                    size * pair_scale,
                    side,
                    leaf_prog,
                )

    def _draw_calyx(self, p: QPainter, head: tuple[float, float], t: float, sway_deg: float) -> None:
        prog = _ease_out_cubic((t - 1.55) / 0.85)
        if prog <= 0.01:
            return

        p.save()
        p.translate(head[0], head[1])
        p.rotate(sway_deg)

        n_sepals = 14
        r_base = self.max_seed_r * 0.88 * prog
        r_tip = self.max_seed_r * 1.16 * prog

        for i in range(n_sepals):
            ang = i * (360.0 / n_sepals)
            p.save()
            p.rotate(ang)
            path = QPainterPath()
            path.moveTo(r_base * 0.65, -18.0 * prog)
            path.quadTo(r_base * 1.02, -12.0 * prog, r_tip, 0.0)
            path.quadTo(r_base * 1.02, 12.0 * prog, r_base * 0.65, 18.0 * prog)
            path.closeSubpath()
            p.setBrush(QColor(28, 76, 36, 235))
            p.setPen(QPen(QColor(15, 42, 20), 1.4))
            p.drawPath(path)
            p.restore()

        p.restore()

    def _render_petals_to_painter(self, p: QPainter, t: float, static_bake: bool = False) -> None:
        n = len(self.scene.petals)
        # Render in two depth tiers: back petals first (odd), front petals second (even)
        for layer in (0, 1):
            is_front = layer == 1
            for petal in self.scene.petals:
                if (petal.index % 2 == 0) != is_front:
                    continue

                if static_bake:
                    raw_prog = 1.0
                    grow = 1.0
                    flutter = 0.0
                else:
                    order_frac = ((petal.index * 13) % max(1, n)) / max(1, n)
                    t_start = (1.85 if not is_front else 2.25) + order_frac * 1.75
                    raw_prog = _clamp((t - t_start) / 1.15)
                    if raw_prog <= 0.005:
                        continue
                    grow = max(0.0, _ease_out_back(raw_prog, overshoot=0.55))
                    flutter = math.sin(t * 1.5 + petal.index * 0.7) * 0.65 * _ease_out_cubic(raw_prog)

                j_len, j_w, j_bend = self._petal_jitter[petal.index]
                base_len = (petal.length or self.petal_default_len) * j_len
                base_w = (petal.width or self.petal_default_w) * j_w

                L = base_len * grow * (1.03 if not is_front else 0.97)
                W = base_w * (0.35 + 0.65 * _ease_out_cubic(raw_prog))
                r0 = self.petal_inner_r * (0.92 if not is_front else 0.96)

                p.save()
                p.rotate(petal.angle_deg + flutter)

                path = QPainterPath()
                path.moveTo(r0, 0.0)
                path.cubicTo(
                    r0 + L * 0.28, -W * 0.62,
                    r0 + L * 0.74, -W * 0.46,
                    r0 + L, L * j_bend,
                )
                path.cubicTo(
                    r0 + L * 0.74, W * 0.46,
                    r0 + L * 0.28, W * 0.62,
                    r0, 0.0,
                )
                path.closeSubpath()

                grad = QLinearGradient(r0, 0.0, r0 + L, 0.0)
                if not is_front:
                    grad.setColorAt(0.0, QColor(148, 52, 6))
                    grad.setColorAt(0.32, QColor(206, 108, 10))
                    grad.setColorAt(0.76, QColor(238, 164, 18))
                    grad.setColorAt(1.0, QColor(252, 206, 62))
                    edge_col = QColor(124, 54, 8, 175)
                else:
                    grad.setColorAt(0.0, QColor(186, 74, 8))
                    grad.setColorAt(0.28, QColor(236, 138, 12))
                    grad.setColorAt(0.74, QColor(252, 196, 30))
                    grad.setColorAt(1.0, QColor(255, 232, 104))
                    edge_col = QColor(186, 104, 10, 145)

                p.setBrush(grad)
                p.setPen(QPen(edge_col, 1.25))
                p.drawPath(path)

                # Delicate central luminous crease on each petal
                crease_pen = QPen(
                    QColor(255, 236, 150, 82 if is_front else 46),
                    1.1,
                )
                crease_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(crease_pen)
                p.drawLine(
                    QPointF(r0 + L * 0.10, 0.0),
                    QPointF(r0 + L * 0.84, L * j_bend * 0.8),
                )

                p.restore()

    def _draw_petals(self, p: QPainter, head: tuple[float, float], t: float, sway_deg: float) -> None:
        if not self.scene.petals:
            return

        p.save()
        p.translate(head[0], head[1])
        p.rotate(sway_deg)

        if t >= self._petals_bloom_done_t:
            # Once fully bloomed, bake the 34 petals once and draw via single blit + subtle breathing scale
            if self._petals_cache_img is None:
                size = self._petal_cache_size
                cache = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
                cache.fill(Qt.GlobalColor.transparent)
                cp = QPainter(cache)
                cp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                cp.translate(size * 0.5, size * 0.5)
                self._render_petals_to_painter(cp, t, static_bake=True)
                cp.end()
                self._petals_cache_img = cache

            breathe = 1.0 + 0.008 * math.sin(t * 1.35)
            p.scale(breathe, breathe)
            half = self._petal_cache_size * 0.5
            p.drawImage(QPointF(-half, -half), self._petals_cache_img)
        else:
            self._render_petals_to_painter(p, t, static_bake=False)

        p.restore()

    def _draw_seed_disk_base(self, p: QPainter, head: tuple[float, float], t: float) -> None:
        prog = _ease_out_cubic((t - 2.2) / 1.5)
        if prog <= 0.01:
            return
        r = self.max_seed_r * 1.03 * prog
        grad = QRadialGradient(head[0], head[1], max(1.0, r))
        grad.setColorAt(0.0, QColor(24, 10, 4, 245))
        grad.setColorAt(0.62, QColor(48, 20, 8, 248))
        grad.setColorAt(0.88, QColor(92, 42, 12, 242))
        grad.setColorAt(1.0, QColor(160, 86, 16, 180))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawEllipse(QPointF(head[0], head[1]), r, r)

    def _paint_single_seed(
        self,
        p: QPainter,
        cx: float,
        cy: float,
        x: float,
        y: float,
        angle_rad: float,
        size: float,
        scale: float,
        base_col: QColor,
        hi_col: QColor,
    ) -> None:
        rx = size * 1.12 * scale
        ry = size * 0.78 * scale
        p.save()
        p.translate(cx + x, cy + y)
        p.rotate(math.degrees(angle_rad))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(base_col)
        p.drawEllipse(QPointF(0.0, 0.0), rx, ry)
        if size > 3.2:
            p.setBrush(hi_col)
            p.drawEllipse(QPointF(rx * 0.22, -ry * 0.14), rx * 0.36, ry * 0.32)
        p.restore()

    def _draw_seeds(self, p: QPainter, head: tuple[float, float], t: float, sway_deg: float) -> None:
        if not self._seed_meta:
            return

        # If time jumped backwards (replay), reset incremental cache
        if t < self._last_t:
            self.reset_caches()
        self._last_t = t

        half = self._seed_cache_size * 0.5
        t_dur = self._seed_t_dur

        # Stamp newly settled seeds once onto the offscreen seed layer
        newly_settled: list[int] = []
        active_indices: list[tuple[int, float]] = []
        for idx in range(self._settled_count, len(self._seed_meta)):
            _, _, _, _, t_start, _, _ = self._seed_meta[idx]
            if t < t_start:
                break
            prog = (t - t_start) / t_dur
            if prog >= 1.0:
                newly_settled.append(idx)
            else:
                active_indices.append((idx, prog))

        if newly_settled:
            sp = QPainter(self._settled_seeds_img)
            sp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            for idx in newly_settled:
                x, y, ang, size, _, base_col, hi_col = self._seed_meta[idx]
                self._paint_single_seed(sp, half, half, x, y, ang, size, 1.0, base_col, hi_col)
            sp.end()
            # Advance contiguous settled watermark
            while self._settled_count < len(self._seed_meta):
                if t >= self._seed_meta[self._settled_count][4] + t_dur:
                    self._settled_count += 1
                else:
                    break

        p.save()
        p.translate(head[0], head[1])
        p.rotate(sway_deg)

        # Single blit for all settled seeds
        if self._settled_count > 0:
            p.drawImage(QPointF(-half, -half), self._settled_seeds_img)

        # Draw currently popping-in seeds live
        for idx, prog in active_indices:
            x, y, ang, size, _, base_col, hi_col = self._seed_meta[idx]
            scale = max(0.05, _ease_out_back(prog, overshoot=1.1))
            self._paint_single_seed(p, 0.0, 0.0, x, y, ang, size, scale, base_col, hi_col)

        p.restore()

    def _draw_pollen_motes(self, p: QPainter, head: tuple[float, float], t: float) -> None:
        mote_vis = _ease_out_cubic((t - 3.0) / 2.5)
        if mote_vis <= 0.01:
            return

        p.setPen(Qt.PenStyle.NoPen)
        for ox, oy, radius, speed, phase, alpha_mul in self._motes:
            # Soft upward drift looping seamlessly around the flower
            y_cycle = ((oy - t * speed + 280.0) % 560.0) - 280.0
            x_drift = ox + math.sin(t * 0.9 + phase) * 26.0
            fade_edge = 1.0 - abs(y_cycle) / 280.0
            twinkle = 0.55 + 0.45 * math.sin(t * 2.2 + phase)
            alpha = int(235 * mote_vis * fade_edge * twinkle * alpha_mul)
            if alpha <= 4:
                continue

            px = head[0] + x_drift
            py = head[1] + y_cycle

            grad = QRadialGradient(px, py, radius * 3.0)
            grad.setColorAt(0.0, QColor(255, 246, 180, alpha))
            grad.setColorAt(0.4, QColor(255, 198, 66, int(alpha * 0.55)))
            grad.setColorAt(1.0, QColor(255, 160, 20, 0))
            p.setBrush(grad)
            p.drawEllipse(QPointF(px, py), radius * 3.0, radius * 3.0)

    # ---- Real Optical Bloom Post-Processing -------------------------------

    def _apply_optical_bloom(self, canvas: QImage, intensity: float) -> None:
        """Fast multi-scale bright-pass Gaussian bloom composited additively onto canvas."""
        if intensity <= 0.01:
            return

        w, h = canvas.width(), canvas.height()
        # Direct 5x stride downsample from native ARGB32 (BGRA) buffer for zero-overhead bloom
        ptr = canvas.constBits()
        ptr.setsize(canvas.sizeInBytes())
        bgra = np.frombuffer(ptr, dtype=np.uint8).reshape((h, canvas.bytesPerLine() // 4, 4))[:, :w, :]
        sub_rgb = bgra[::5, ::5, 2::-1]
        bh, bw, _ = sub_rgb.shape

        # Soft luminance threshold: radiates golden aura without clipping petal detail
        rgb = sub_rgb.astype(np.float32) * (1.0 / 255.0)
        luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
        mask = np.clip((luma - 0.36) / 0.56, 0.0, 1.0) ** 1.6
        bright = np.clip(rgb * mask[:, :, None] * 255.0, 0, 255).astype(np.uint8)

        pil_bright = Image.fromarray(bright, mode="RGB")

        # Tight golden shimmer + wide atmospheric halo
        blur_tight = np.asarray(pil_bright.filter(ImageFilter.GaussianBlur(radius=3.5)), dtype=np.float32)
        blur_wide = np.asarray(
            pil_bright.resize((max(32, bw // 2), max(32, bh // 2)), Image.Resampling.BILINEAR)
            .filter(ImageFilter.GaussianBlur(radius=7.5))
            .resize((bw, bh), Image.Resampling.BILINEAR),
            dtype=np.float32,
        )

        combined = np.clip((blur_tight * 0.32 + blur_wide * 0.46) * intensity, 0, 255).astype(np.uint8)
        # Keep native BGRA (Format_ARGB32_Premultiplied) to avoid software conversion during Plus blit
        bgra_out = np.empty((bh, bw, 4), dtype=np.uint8)
        bgra_out[:, :, 0] = combined[:, :, 2]
        bgra_out[:, :, 1] = combined[:, :, 1]
        bgra_out[:, :, 2] = combined[:, :, 0]
        bgra_out[:, :, 3] = 255
        bgra_bytes = bgra_out.tobytes()

        bloom_img = QImage(bgra_bytes, bw, bh, bw * 4, QImage.Format.Format_ARGB32_Premultiplied)

        p = QPainter(canvas)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
        p.drawImage(QRectF(0.0, 0.0, float(w), float(h)), bloom_img)
        p.end()

    # ---- Frame Entry Point ------------------------------------------------

    def render_frame(self, width: int, height: int, t: float, show_hud: bool = True) -> QImage:
        img = self._ensure_bg_cache(width, height).copy()

        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        # Aspect-preserving centered logical coordinate transform
        scale = min(width / self.LOGICAL_W, height / self.LOGICAL_H)
        off_x = (width - self.LOGICAL_W * scale) * 0.5
        off_y = (height - self.LOGICAL_H * scale) * 0.5

        p.save()
        p.translate(off_x, off_y)
        p.scale(scale, scale)

        stem_pts = self._animated_stem_points(t)
        head = stem_pts[3]
        _, sway_deg = self._sway_offset(t)

        self._draw_stars(p, t)
        self._draw_ambient_halo(p, head, t)
        self._draw_stem(p, stem_pts, t)
        self._draw_leaves(p, stem_pts, t)
        self._draw_calyx(p, head, t, sway_deg)
        self._draw_petals(p, head, t, sway_deg)
        self._draw_seed_disk_base(p, head, t)
        self._draw_seeds(p, head, t, sway_deg)
        self._draw_pollen_motes(p, head, t)

        p.restore()
        p.end()

        # Real optical bloom pass
        if self.glow_intensity > 0.0:
            bloom_fade = 0.35 + 0.65 * _ease_out_cubic((t - 1.5) / 3.5)
            self._apply_optical_bloom(img, self.glow_intensity * bloom_fade)

        # Ultra-subtle minimal HUD hint that gently fades out after 8s
        if show_hud and t < 9.5:
            hud_alpha = int(115 * _clamp((9.5 - t) / 2.2) * _clamp(t / 1.0))
            if hud_alpha > 4:
                hp = QPainter(img)
                hp.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                font = QFont("Sans Serif", 9)
                hp.setFont(font)
                hp.setPen(QColor(210, 222, 245, hud_alpha))
                hp.drawText(
                    QRectF(0, height - 30, width - 16, 22),
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    "Click / R: repetir  ·  Espacio: pausa  ·  Esc: salir",
                )
                hp.end()

        return img


# ---------------------------------------------------------------------------
# Interactive PyQt6 Window
# ---------------------------------------------------------------------------


class _BloomCanvasWidget(QWidget):
    def __init__(self, scene_obj: Scene, glow_intensity: float) -> None:
        super().__init__()
        self._renderer = _BloomRenderer(scene_obj, glow_intensity)
        self._elapsed = 0.0
        self._last_tick = time.perf_counter()
        self._paused = False
        self._frame: QImage | None = None

        self.setWindowTitle("Sunflower — Bloom")
        self.setStyleSheet("background-color: #02040a;")

        # Tamaño equilibrado y exacto al aspecto 1000:1080, centrado en pantalla
        screen = QApplication.primaryScreen()
        aspect = self._renderer.LOGICAL_W / self._renderer.LOGICAL_H
        if screen is not None:
            avail = screen.availableGeometry()
            target_h = min(760, int(avail.height() * 0.80))
            target_w = int(round(target_h * aspect))
            self.resize(target_w, target_h)
            self.move(avail.x() + (avail.width() - target_w) // 2, avail.y() + (avail.height() - target_h) // 2)
        else:
            self.resize(704, 760)

        self._timer = QTimer(self)
        self._timer.setInterval(16)  # ~60 FPS
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def render_snapshot(self, t: float, width: int = 820, height: int = 886) -> QImage:
        return self._renderer.render_frame(width, height, t, show_hud=False)

    def _restart(self) -> None:
        self._elapsed = 0.0
        self._last_tick = time.perf_counter()
        self._paused = False
        self._renderer.reset_caches()
        self.update()

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, now - self._last_tick)
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt
        self._frame = self._renderer.render_frame(
            max(1, self.width()),
            max(1, self.height()),
            self._elapsed,
            show_hud=True,
        )
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        if self._frame is None:
            self._frame = self._renderer.render_frame(
                max(1, self.width()),
                max(1, self.height()),
                self._elapsed,
                show_hud=True,
            )
        painter = QPainter(self)
        painter.drawImage(0, 0, self._frame)
        painter.end()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.close()
        elif key == Qt.Key.Key_Space:
            self._paused = not self._paused
            self._last_tick = time.perf_counter()
        elif key == Qt.Key.Key_R:
            self._restart()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._restart()
