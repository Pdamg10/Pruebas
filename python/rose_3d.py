"""Bloom — Rosa 3D de partículas en tiempo real (NumPy + OpenCV).

Fusiona la superficie paramétrica acopada de Paul Nylander con oclusión por
profundidad (Z-sort), tallo curvo con cáliz, dos hojas botánicas asimétricas
con nervadura, ensamblado ease-out, hélice de luz verde continua y bloom
Gaussiano rápido a 1/4 de resolución.

Uso:
    python rose_3d.py                                # ventana en tiempo real
    python rose_3d.py --save rosa.mp4                # previsualiza y guarda MP4
    python rose_3d.py --save rosa.mp4 --duration 12 --size 1080x1920 --headless

Controles en ventana:
    ESC / botón X -> salir
    Espacio       -> pausar / reanudar
    R             -> reiniciar ensamblado
"""

from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
import time

from love_core import center_window, import_cv2_safe

cv2 = import_cv2_safe()
import numpy as np

# ---------------------------------------------------------------------------
# Constantes configurables
# ---------------------------------------------------------------------------

WIDTH, HEIGHT = 450, 800
FPS = 60

N_PARTICLES = {
    "petals": 52_000,
    "stem": 9_000,
    "leaf_left": 9_500,
    "leaf_right": 8_000,
    "helix": 1_200,
}

# Colores en BGR normalizados (0..1) salvo bg en uint8 BGR
COLORS = {
    "bg": (12, 7, 5),               # fondo casi negro con matiz cálido sutil (BGR)
    "helix_tint": (0.76, 1.0, 0.82),# blanco-verdoso luminoso (BGR)
}

SPEED = {
    "assemble_duration": 2.4,       # segundos de ensamblado ease-out
    "yaw": 0.6,                     # rad/s rotación continua sobre eje Y
    "helix_orbit": 1.35,            # rad/s giro de la espiral de luz
    "helix_travel": 0.28,           # velocidad del pulso luminoso en la espiral
}

GLOW = {
    "enabled": True,
    "sigma": 14.0,
    "factor": 0.9,
}

CAMERA = {
    "distance": 4.65,
    "focal": 880.0,
    "tilt": 0.16,                   # inclinación suave para ver el interior del capullo
    "y_shift": 0.48,
}


def _ease_out_cubic(x: np.ndarray) -> np.ndarray:
    u = np.clip(x, 0.0, 1.0)
    return 1.0 - (1.0 - u) ** 3


# ---------------------------------------------------------------------------
# Clase principal Bloom
# ---------------------------------------------------------------------------


class Bloom:
    """Generador y renderizador 3D vectorizado de la rosa de partículas."""

    def __init__(self, seed: int = 7) -> None:
        self.rng = np.random.default_rng(seed)

        p_pts, p_col = self.petals()
        s_pts, s_col = self.stem()
        l1_pts, l1_col = self.leaf(
            n=N_PARTICLES["leaf_left"],
            attach_u=0.36,
            side=-1.0,
            length=0.96,
            width=0.38,
            up_angle=0.46,
            tilt=0.34,
        )
        l2_pts, l2_col = self.leaf(
            n=N_PARTICLES["leaf_right"],
            attach_u=0.56,
            side=1.0,
            length=0.84,
            width=0.33,
            up_angle=0.34,
            tilt=-0.32,
        )

        self.pts = np.vstack([p_pts, s_pts, l1_pts, l2_pts]).astype(np.float32)
        self.col = np.vstack([p_col, s_col, l1_col, l2_col]).astype(np.float32)
        self.n = len(self.pts)

        # Nube inicial dispersa en esfera + pequeño retraso por partícula
        r = 2.2 + 3.0 * (self.rng.random(self.n) ** 0.5)
        d = self.rng.normal(size=(self.n, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
        self.start = (d * r[:, None]).astype(np.float32)
        self.delay = (self.rng.random(self.n) * 0.42).astype(np.float32)

    # ---- Geometría --------------------------------------------------------

    def surface(
        self,
        th: np.ndarray,
        r: np.ndarray,
        phi: np.ndarray,
        X: np.ndarray,
    ) -> np.ndarray:
        """Superficie paramétrica acopada de la rosa de Nylander (x, y_arriba, z)."""
        y = 2.0 * ((X ** 2 - X) ** 2) * np.sin(phi)
        rr = X * (X * np.sin(phi) + y * np.cos(phi))
        x = rr * np.sin(th)
        z_depth = rr * np.cos(th)
        h = X * (X * np.cos(phi) - y * np.sin(phi))
        # Grosor suave para dar volumen aterciopelado al cáliz de pétalos
        k = 0.78 + 0.22 * r
        return np.stack([x * k, h * k, z_depth * k], axis=1)

    def petals(self) -> tuple[np.ndarray, np.ndarray]:
        """Genera ~52.000 partículas sobre los pétalos en rojo carmesí profundo."""
        n = N_PARTICLES["petals"]
        th = self.rng.uniform(0.0, 20.0 * np.pi, n)
        r = np.sqrt(self.rng.random(n))
        phi = (np.pi * 0.5) * np.exp(-th / (8.0 * np.pi))
        X = 1.0 - 0.5 * ((5.0 / 4.0) * (1.0 - ((3.6 * th) % (2.0 * np.pi)) / np.pi) ** 2 - 0.25) ** 2

        P = self.surface(th, r, phi, X)

        # Centrar horizontalmente, base del capullo en y=0, proporción alta de rosa real
        P[:, 0] -= P[:, 0].mean()
        P[:, 2] -= P[:, 2].mean()
        P *= 0.86 / (np.abs(P[:, [0, 2]]).max() + 1e-6)
        P[:, 1] -= P[:, 1].min()
        P[:, 1] *= 1.68

        # Sombreado rico: corazón más oscuro, pétalos exteriores vibrantes + bordes iluminados
        outer = np.clip(th / (20.0 * np.pi), 0.0, 1.0)
        edge = r ** 0.85
        shade = 0.20 + 0.58 * (outer ** 0.72) + 0.26 * edge + self.rng.normal(0.0, 0.06, n)
        shade = np.clip(shade, 0.14, 1.0)
        col = np.stack([
            0.09 * shade,
            0.06 * shade + 0.05 * (edge ** 2),
            1.00 * shade,
        ], axis=1)  # BGR
        return P, col

    def _stem_spine(self, u: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Curva central del tallo para u in [0, 1] (0 = cáliz, 1 = base)."""
        cx = 0.11 * np.sin(u * 2.5) - 0.03 * (u ** 2)
        cy = 0.08 - u * 2.55
        cz = 0.05 * np.sin(u * 3.1)
        return cx, cy, cz

    def stem(self) -> tuple[np.ndarray, np.ndarray]:
        """Genera ~9.000 partículas para el tallo verde curvo con cáliz cónico."""
        n = N_PARTICLES["stem"]
        u = self.rng.random(n)
        ang = self.rng.uniform(0.0, 2.0 * np.pi, n)

        cx, cy, cz = self._stem_spine(u)
        calyx = 0.055 * np.exp(-((u / 0.045) ** 2))
        radius = (0.048 * (1.0 + 0.22 * (1.0 - u)) + calyx) * (0.85 + 0.15 * np.sqrt(self.rng.random(n)))

        P = np.stack([cx + radius * np.cos(ang), cy, cz + radius * np.sin(ang)], axis=1)
        shade = np.clip(0.45 + 0.35 * np.cos(ang) + 0.16 * (1.0 - u) + self.rng.normal(0.0, 0.04, n), 0.25, 1.0)
        col = np.stack([0.20 * shade, 0.78 * shade, 0.14 * shade], axis=1)  # BGR
        return P, col

    def leaf(
        self,
        n: int,
        attach_u: float = 0.38,
        side: float = 1.0,
        length: float = 0.92,
        width: float = 0.36,
        up_angle: float = 0.42,
        tilt: float = 0.32,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Genera una hoja botánica 3D con nervadura central y borde ligeramente aserrado."""
        u = np.sqrt(self.rng.random(n)) * 0.98 + 0.01
        v = self.rng.uniform(-1.0, 1.0, n)

        serration = 1.0 + 0.05 * np.sin(u * 12.0 * np.pi)
        half_w = width * (np.sin(np.pi * (u ** 0.85)) ** 0.9) * (1.08 - 0.32 * u) * serration
        along = length * u

        # Arco natural de la hoja + leve concavidad transversal
        lx = side * along * math.cos(up_angle)
        ly = along * math.sin(up_angle) - 0.28 * (u ** 2.1) + 0.04 * (v ** 2) * np.sin(np.pi * u)
        lz = v * half_w * math.cos(tilt) + 0.12 * u * tilt
        ly += v * half_w * math.sin(tilt)

        ax, ay, az = self._stem_spine(np.array([attach_u]))
        P = np.stack([lx + ax[0], ly + ay[0], lz + az[0]], axis=1)

        midrib = np.exp(-((v / 0.11) ** 2))
        veins = np.exp(-((np.sin((u * 8.0 - np.abs(v) * 2.0) * np.pi)) ** 2) * 14.0) * (1.0 - np.abs(v) * 0.65)
        shade = np.clip(
            0.38 + 0.34 * (1.0 - np.abs(v)) + 0.18 * u + 0.22 * midrib + 0.10 * veins + self.rng.normal(0.0, 0.04, n),
            0.22,
            1.0,
        )
        col = np.stack([0.18 * shade, 0.76 * shade, 0.12 * shade], axis=1)  # BGR
        return P, col

    # ---- Animación --------------------------------------------------------

    def assemble(self, t: float) -> np.ndarray:
        """Ensamblado ease-out cúbico con retraso suave por partícula (~2.4 s)."""
        dur = max(0.05, SPEED["assemble_duration"])
        if t >= dur * 1.45:
            return self.pts
        k = _ease_out_cubic((t / dur - self.delay) / (1.0 - 0.42))
        return self.start + (self.pts - self.start) * k[:, None]

    def helix(self, t: float) -> tuple[np.ndarray, np.ndarray]:
        """Espiral verde fina continua que orbita la rosa con estela luminosa."""
        m = N_PARTICLES["helix"]
        # Espiral continua completa (sin cortes al dar la vuelta) con pulso de luz viajero
        u = np.linspace(0.0, 1.0, m, dtype=np.float32)
        ang = u * (5.2 * np.pi) + t * SPEED["helix_orbit"]
        rad = 1.08 + 0.38 * np.sin(u * np.pi) + 0.16 * np.exp(-(((u - 0.78) / 0.18) ** 2))
        y = -2.35 + u * 3.85

        P = np.stack([rad * np.cos(ang), y, rad * np.sin(ang) * 0.92], axis=1)

        # Pulso de luz tipo cometa recorriendo la espiral de abajo hacia arriba
        head = (t * SPEED["helix_travel"]) % 1.0
        dist_behind = (head - u) % 1.0
        comet = np.exp(-((dist_behind / 0.24) ** 1.7))
        base_ribbon = 0.22 * (np.maximum(0.0, np.sin(u * np.pi)) ** 0.6)
        fade = np.clip(base_ribbon + 0.95 * comet, 0.0, 1.0)
        fade *= float(np.clip((t - SPEED["assemble_duration"] * 0.65) / 0.85, 0.0, 1.0))
        return P.astype(np.float32), fade.astype(np.float32)

    @staticmethod
    def rotate(P: np.ndarray, yaw: float, tilt: float = CAMERA["tilt"]) -> np.ndarray:
        """Rotación vectorizada en eje Y (yaw) + inclinación de cámara en X (tilt)."""
        cy, sy = math.cos(yaw), math.sin(yaw)
        ct, st = math.cos(tilt), math.sin(tilt)
        rot = np.array(
            [
                [cy, 0.0, sy],
                [sy * st, ct, -cy * st],
                [-sy * ct, st, cy * ct],
            ],
            dtype=np.float32,
        )
        return P @ rot.T

    def project(self, P: np.ndarray, w: int, h: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Proyección en perspectiva simple con recorte seguro de plano cercano."""
        z = P[:, 2] + CAMERA["distance"]
        valid = z > 0.35
        f = CAMERA["focal"] * (h / 960.0)
        inv_z = np.where(valid, f / np.where(valid, z, 1.0), 0.0)
        sx = (P[:, 0] * inv_z + w * 0.5).astype(np.int32)
        sy = (h * 0.52 - (P[:, 1] + CAMERA["y_shift"]) * inv_z).astype(np.int32)
        return sx, sy, z, valid

    # ---- Render -----------------------------------------------------------

    def render(self, t: float, w: int = WIDTH, h: int = HEIGHT) -> np.ndarray:
        """Renderiza un frame BGR uint8 de tamaño (h, w) en el instante `t`."""
        frame = np.empty((h, w, 3), dtype=np.uint8)
        frame[:] = COLORS["bg"]

        # 1) Flor con oclusión real por profundidad (de lejos a cerca)
        P = self.rotate(self.assemble(t), t * SPEED["yaw"])
        sx, sy, z, valid = self.project(P, w, h)

        # Escalar splat según resolución para mantener pétalos densos y sin huecos en 1080x1920+
        hi_res = h >= 1400
        margin = 3 if hi_res else 2

        # Filtrar partículas visibles ANTES de ordenar (más rápido y seguro)
        in_view = valid & (sx >= 0) & (sx < w - margin) & (sy >= 0) & (sy < h - margin)
        sx_v = sx[in_view]
        sy_v = sy[in_view]
        z_v = z[in_view]
        col_v = self.col[in_view]

        if len(z_v) > 0:
            zn = (z_v - z_v.min()) / (np.ptp(z_v) + 1e-6)
            light = (1.16 - 0.56 * zn)[:, None]
            rgb = np.clip(col_v * light * 255.0, 0.0, 255.0).astype(np.uint8)

            order = np.argsort(-z_v)
            sx_v = sx_v[order]
            sy_v = sy_v[order]
            rgb = rgb[order]
            near = zn[order] < 0.58

            # Partículas lejanas: 1x2 (o 2x2 en HD); cercanas: 2x2 (o 3x3 en HD)
            frame[sy_v, sx_v] = rgb
            frame[sy_v, sx_v + 1] = rgb
            if hi_res:
                frame[sy_v + 1, sx_v] = rgb
                frame[sy_v + 1, sx_v + 1] = rgb
            if np.any(near):
                sx_n, sy_n, rgb_n = sx_v[near], sy_v[near], rgb[near]
                frame[sy_n + 1, sx_n] = rgb_n
                frame[sy_n + 1, sx_n + 1] = rgb_n
                if hi_res:
                    frame[sy_n, sx_n + 2] = rgb_n
                    frame[sy_n + 1, sx_n + 2] = rgb_n
                    frame[sy_n + 2, sx_n] = rgb_n
                    frame[sy_n + 2, sx_n + 1] = rgb_n
                    frame[sy_n + 2, sx_n + 2] = rgb_n

        # 2) Espiral verde de luz (aditiva sobre la rosa)
        hp, hi = self.helix(t)
        if hi.max() > 0.01:
            hp_rot = self.rotate(hp, -t * 0.25, tilt=CAMERA["tilt"] + 0.10)
            hx, hy, _, hval = self.project(hp_rot, w, h)
            ok = hval & (hx >= 0) & (hx < w - 1) & (hy >= 0) & (hy < h - 1) & (hi > 0.01)
            if np.any(ok):
                glowline = np.zeros((h, w, 3), dtype=np.uint8)
                tint = np.array(COLORS["helix_tint"], dtype=np.float32)
                vals = np.clip(hi[ok, None] * tint * 255.0, 0.0, 255.0).astype(np.uint8)
                glowline[hy[ok], hx[ok]] = vals
                glowline = cv2.dilate(glowline, np.ones((2, 2), dtype=np.uint8))
                frame = cv2.add(frame, glowline)

        # 3) Resplandor rápido a 1/4 de resolución (GaussianBlur sigma ~14, factor 0.9)
        if GLOW["enabled"]:
            bw, bh = max(32, w // 4), max(32, h // 4)
            small = cv2.resize(frame, (bw, bh), interpolation=cv2.INTER_AREA)
            sigma = float(GLOW["sigma"]) * 0.25 * (h / 960.0)
            small = cv2.GaussianBlur(small, (0, 0), sigmaX=sigma, sigmaY=sigma)
            glow = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
            return cv2.addWeighted(frame, 1.0, glow, float(GLOW["factor"]), 0)

        return frame


# ---------------------------------------------------------------------------
# Ejecución en ventana nativa PyQt6 y exportación a .mp4
# ---------------------------------------------------------------------------


class _Mp4Writer:
    """Escritor MP4 de alta calidad: H.264 High Profile (CRF 16 + faststart) vía ffmpeg con fallback OpenCV."""

    def __init__(self, path: str, w: int, h: int, fps: int = FPS) -> None:
        self._proc: subprocess.Popen[bytes] | None = None
        self._cv_writer: cv2.VideoWriter | None = None
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            cmd = [
                ffmpeg_bin,
                "-y",
                "-loglevel", "error",
                "-f", "rawvideo",
                "-vcodec", "rawvideo",
                "-pix_fmt", "bgr24",
                "-s", f"{w}x{h}",
                "-r", str(fps),
                "-i", "-",
                "-c:v", "libx264",
                "-profile:v", "high",
                "-crf", "18",
                "-maxrate", "24M",
                "-bufsize", "48M",
                "-preset", "medium",
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                path,
            ]
            try:
                self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
                return
            except OSError:
                self._proc = None

        self._cv_writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
        if not self._cv_writer.isOpened():
            raise RuntimeError(f"No se pudo abrir VideoWriter para: {path}")

    def write(self, frame_bgr: np.ndarray) -> None:
        if self._proc is not None and self._proc.stdin is not None:
            self._proc.stdin.write(np.ascontiguousarray(frame_bgr).tobytes())
        elif self._cv_writer is not None:
            self._cv_writer.write(frame_bgr)

    def release(self) -> None:
        if self._proc is not None:
            if self._proc.stdin is not None:
                self._proc.stdin.close()
            self._proc.wait()
            self._proc = None
        if self._cv_writer is not None:
            self._cv_writer.release()
            self._cv_writer = None


def run_window(bloom: Bloom, w: int, h: int, save_path: str | None, duration: float) -> None:
    from PyQt6.QtCore import Qt, QTimer
    from PyQt6.QtGui import QImage, QKeyEvent, QPainter
    from PyQt6.QtWidgets import QApplication, QWidget

    app = QApplication(sys.argv)

    class Rose3DWindow(QWidget):
        def __init__(self) -> None:
            super().__init__()
            self.setWindowTitle("Bloom — Rosa 3D")
            self.setStyleSheet("background-color: #05070c;")

            # Tamaño cómodo en proporción exacta (w:h), centrado en el monitor
            center_window(self, w, h, max_h=780, ratio=0.82)

            self._writer: _Mp4Writer | None = None
            if save_path:
                self._writer = _Mp4Writer(save_path, w, h, FPS)

            self._paused = False
            self._elapsed = 0.0
            self._last_tick = time.perf_counter()
            self._recorded = 0
            self._max_frames = int(round(duration * FPS))
            self._frame_bgr: np.ndarray | None = None
            self._qimg: QImage | None = None

            self._timer = QTimer(self)
            self._timer.setInterval(max(1, int(round(1000 / FPS))))
            self._timer.timeout.connect(self._on_tick)
            self._timer.start()

        def _render_current(self) -> None:
            t_render = (self._recorded / FPS) if self._writer is not None else self._elapsed
            rw = w if self._writer is not None else max(64, self.width())
            rh = h if self._writer is not None else max(64, self.height())
            bgr = np.ascontiguousarray(bloom.render(t_render, rw, rh))
            self._frame_bgr = bgr
            self._qimg = QImage(bgr.data, rw, rh, rw * 3, QImage.Format.Format_BGR888)

            if self._writer is not None:
                self._writer.write(bgr)
                self._recorded += 1
                if self._recorded >= self._max_frames:
                    self._writer.release()
                    self._writer = None
                    print(f"Video exportado: {save_path} ({self._recorded} frames @ {FPS} FPS)")

        def _on_tick(self) -> None:
            now = time.perf_counter()
            dt = min(0.05, now - self._last_tick)
            self._last_tick = now
            if not self._paused:
                self._elapsed += dt
            self._render_current()
            self.update()

        def paintEvent(self, _event) -> None:  # noqa: N802
            if self._qimg is None:
                self._render_current()
            if self._qimg is None:
                return
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.drawImage(self.rect(), self._qimg)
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

        def closeEvent(self, event) -> None:  # noqa: N802
            self._timer.stop()
            if self._writer is not None:
                self._writer.release()
                self._writer = None
            super().closeEvent(event)

    win = Rose3DWindow()
    win.show()
    try:
        app.exec()
    except KeyboardInterrupt:
        win.close()


def run_video(bloom: Bloom, path: str, w: int, h: int, seconds: float) -> None:
    writer = _Mp4Writer(path, w, h, FPS)
    total = int(round(seconds * FPS))
    for i in range(total):
        writer.write(bloom.render(i / FPS, w, h))
        if i % FPS == 0:
            print(f"  {i // FPS + 1}/{int(round(seconds))} s", flush=True)
    writer.release()
    print(f"Listo: {path} ({total} frames @ {FPS} FPS)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Rosa 3D de partículas (NumPy + OpenCV)")
    ap.add_argument("--save", "--video", dest="video", help="ruta .mp4 de salida")
    ap.add_argument("--duration", "--seconds", dest="seconds", type=float, default=12.0, help="duración en segundos")
    ap.add_argument("--size", default=f"{WIDTH}x{HEIGHT}", help="ANCHOxALTO, ej. 1080x1920")
    ap.add_argument("--headless", action="store_true", help="exporta .mp4 sin abrir ventana")
    args = ap.parse_args()

    w, h = (int(v) for v in args.size.lower().split("x"))
    bloom = Bloom()

    if args.video and args.headless:
        run_video(bloom, args.video, w, h, args.seconds)
    else:
        run_window(bloom, w, h, args.video, args.seconds)


if __name__ == "__main__":
    main()
