"""Animación de Amor — Nubes, Corazones y Mensajes Aleatorios (PyQt6).

Escena generativa romántica equivalente a `web/aleatorio.html`:
cielo radial rosa pastel (`#ffebf0 → #ffc3d1`), 3 nubes blancas en paralaje,
30 corazones flotantes elevándose en ciclo continuo y burbujas de chat con
mensajes aleatorios de amor que aparecen suavemente cada ~2.4 s.

Controles:
    Click     -> generar una burbuja de amor adicional al instante
    Espacio   -> pausar / reanudar
    R         -> reiniciar burbujas
    Esc       -> salir
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

from love_core import center_window, clamp, ease_out_back, lerp, run_scene_app

MESSAGES: list[str] = [
    "Te amo ❤️",
    "Eres mi todo ✨",
    "Mi razón de sonreír 😊",
    "Siempre juntos 💑",
    "Me haces muy feliz 🥰",
    "Mi sol ☀️",
    "Mi vida 💖",
    "Te quiero muchísimo 💝",
    "Eres mi luz 🌟",
    "Mi persona favorita 💕",
    "Contigo todo es mejor 🌸",
    "Magia pura ✨",
    "Mi dulce amor 🍬",
    "Para siempre ♾️",
    "Me encantas 😍",
    "Solo tú 💘",
    "Contigo todo compila ✨",
    "Eres mi mejor versión 🚀",
    "Mi mundo funciona contigo 🌍💖",
    "Eres mi constante 🔒",
    "Mi corazón late por ti 💓",
    "Eres mi lugar seguro 🏡💞",
    "Mi felicidad eres tú 😊💘",
    "Siempre tú, sin bugs 💕🐞",
    "Eres mi destino ✨💫",
    "Mi paz eres tú 🌙💖",
    "Tú haces todo mejor 🌸💞",
    "Eres mi razón diaria ☀️❤️",
    "Mi amor crece contigo 🌱💘",
    "Eres mi casualidad favorita 🎯💕",
]


def _draw_floating_heart(p: QPainter, cx: float, cy: float, size: float, color: QColor) -> None:
    p.save()
    p.translate(cx, cy)
    s = size * 0.55
    path = QPainterPath()
    path.moveTo(0, s * 0.35)
    path.cubicTo(-s * 0.1, -s * 0.35, -s, -s * 0.35, -s, s * 0.15)
    path.cubicTo(-s, s * 0.65, -s * 0.25, s * 0.95, 0, s * 1.15)
    path.cubicTo(s * 0.25, s * 0.95, s, s * 0.65, s, s * 0.15)
    path.cubicTo(s, -s * 0.35, s * 0.1, -s * 0.35, 0, s * 0.35)
    path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawPath(path)
    p.restore()


@dataclass
class _FloatingHeart:
    ux: float
    size: float
    duration: float
    progress: float
    color: QColor


@dataclass
class _LoveBubble:
    text: str
    ux: float
    uy: float
    font_size: int
    age: float
    life: float


class AleatorioWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Animación de Amor")
        center_window(self, 960, 680, max_h=780)

        self._rng = random.Random(2026)
        palette = ["#ff4b72", "#ff1a4b", "#ff7a98", "#fc2865", "#ff8da1"]

        self._clouds = [
            (0.15, 140.0, 50.0, 1.0, 40.0, 0.15),
            (0.45, 180.0, 60.0, 0.85, 55.0, 0.62),
            (0.75, 120.0, 40.0, 1.18, 30.0, 0.38),
        ]
        self._hearts: list[_FloatingHeart] = [
            _FloatingHeart(
                ux=self._rng.random(),
                size=self._rng.uniform(12.0, 26.0),
                duration=self._rng.uniform(10.0, 22.0),
                progress=self._rng.random(),
                color=QColor(self._rng.choice(palette)),
            )
            for _ in range(30)
        ]
        self._bubbles: list[_LoveBubble] = []
        self._next_msg_in = 0.5

        self._elapsed = 0.0
        self._paused = False
        self._last_tick = time.perf_counter()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(16)

    def _spawn_bubble(self, ux: float | None = None, uy: float | None = None) -> None:
        self._bubbles.append(
            _LoveBubble(
                text=self._rng.choice(MESSAGES),
                ux=ux if ux is not None else self._rng.uniform(0.14, 0.84),
                uy=uy if uy is not None else self._rng.uniform(0.14, 0.84),
                font_size=int(self._rng.uniform(18, 25)),
                age=0.0,
                life=4.5,
            )
        )

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt
            for fh in self._hearts:
                fh.progress += dt / fh.duration
                if fh.progress >= 1.0:
                    fh.progress -= 1.0
                    fh.ux = self._rng.random()

            self._next_msg_in -= dt
            if self._next_msg_in <= 0.0:
                self._spawn_bubble()
                self._next_msg_in = self._rng.uniform(2.0, 3.0)

            self._bubbles = [b for b in self._bubbles if b.age + dt < b.life]
            for b in self._bubbles:
                b.age += dt
        self.update()

    def _draw_cloud(self, p: QPainter, cx: float, cy: float, cw: float, ch: float, scale: float) -> None:
        p.save()
        p.translate(cx, cy)
        p.scale(scale, scale)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 230))
        p.drawRoundedRect(QRectF(-cw * 0.5, -ch * 0.5, cw, ch), ch * 0.5, ch * 0.5)
        r1 = ch * 0.72
        r2 = ch * 0.52
        p.drawEllipse(QPointF(-cw * 0.16, -ch * 0.45), r1, r1)
        p.drawEllipse(QPointF(cw * 0.22, -ch * 0.25), r2, r2)
        p.restore()

    def render_to_painter(self, p: QPainter, w: int, h: int, t: float) -> None:
        if self._elapsed == 0.0 and t > 0.0 and not self._bubbles:
            self._bubbles = [
                _LoveBubble("Te amo ❤️", 0.28, 0.28, 22, 1.1, 4.5),
                _LoveBubble("Contigo todo compila ✨", 0.68, 0.46, 21, 1.6, 4.5),
                _LoveBubble("Siempre tú, sin bugs 💕🐞", 0.42, 0.74, 20, 0.8, 4.5),
            ]

        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        # Fondo radial rosa pastel
        bg = QRadialGradient(w * 0.5, h * 0.5, max(w, h) * 0.72)
        bg.setColorAt(0.0, QColor("#ffebf0"))
        bg.setColorAt(1.0, QColor("#ffc3d1"))
        p.fillRect(0, 0, w, h, bg)

        # 1) Nubes flotando en paralaje
        for uy, cw, ch, sc, dur, phase0 in self._clouds:
            u = (phase0 + t / dur) % 1.0
            cx = lerp(-240.0, w + 240.0, u)
            self._draw_cloud(p, cx, uy * h, cw, ch, sc)

        # 2) Corazones flotando hacia arriba
        for fh in self._hearts:
            u = (fh.progress + (t / fh.duration if self._elapsed == 0.0 else 0.0)) % 1.0
            y = lerp(h + 40.0, -h * 0.18, u)
            sc = lerp(1.0, 1.5, u)
            alpha = lerp(0.75, 0.0, u)
            col = QColor(fh.color)
            col.setAlpha(int(clamp(alpha) * 255))
            _draw_floating_heart(p, fh.ux * w, y, fh.size * sc, col)

        # 3) Burbujas de amor (estilo cursiva elegante)
        for b in self._bubbles:
            u = clamp(b.age / b.life)
            if u < 0.15:
                k = u / 0.15
                op = k
                sc = lerp(0.3, 1.1, ease_out_back(k))
                dy = lerp(30.0, 0.0, k)
                rot = lerp(-5.0, 3.0, k)
            elif u < 0.25:
                k = (u - 0.15) / 0.10
                op = 1.0
                sc = lerp(1.1, 1.0, k)
                dy = 0.0
                rot = lerp(3.0, 0.0, k)
            elif u < 0.75:
                k = (u - 0.25) / 0.50
                op = 1.0
                sc = 1.0
                dy = lerp(0.0, -15.0, k)
                rot = 0.0
            else:
                k = (u - 0.75) / 0.25
                op = 1.0 - k
                sc = lerp(1.0, 0.82, k)
                dy = lerp(-15.0, -40.0, k)
                rot = 0.0

            font = QFont("Georgia", b.font_size, QFont.Weight.Bold)
            font.setItalic(True)
            p.setFont(font)
            fm = QFontMetricsF(font)
            tw = fm.horizontalAdvance(b.text)
            th = fm.height()
            bw = min(w * 0.8, tw + 48.0)
            bh = th + 24.0
            cx = clamp(b.ux * w, bw * 0.5 + 20.0, w - bw * 0.5 - 20.0)
            cy = clamp(b.uy * h + dy, bh * 0.5 + 20.0, h - bh * 0.5 - 24.0)

            p.save()
            p.setOpacity(clamp(op))
            p.translate(cx, cy)
            p.rotate(rot)
            p.scale(sc, sc)
            br = QRectF(-bw * 0.5, -bh * 0.5, bw, bh)

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(209, 0, 90, 38))
            p.drawRoundedRect(br.translated(0, 5), 24.0, 24.0)

            p.setBrush(QColor(255, 255, 255, 242))
            p.drawRoundedRect(br, 24.0, 24.0)

            # Cola izquierda de la burbuja
            tail = QPainterPath()
            tail.moveTo(-bw * 0.5 + 24, bh * 0.5 - 1)
            tail.lineTo(-bw * 0.5 + 36, bh * 0.5 - 1)
            tail.lineTo(-bw * 0.5 + 24, bh * 0.5 + 11)
            tail.closeSubpath()
            p.drawPath(tail)

            p.setPen(QColor("#d1005a"))
            p.drawText(br, Qt.AlignmentFlag.AlignCenter, b.text)
            p.restore()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        self.render_to_painter(p, self.width(), self.height(), self._elapsed)
        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._spawn_bubble(
                ux=clamp(event.position().x() / max(1, self.width()), 0.14, 0.86),
                uy=clamp(event.position().y() / max(1, self.height()), 0.14, 0.86),
            )

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self.close()
        elif k == Qt.Key.Key_Space:
            self._paused = not self._paused
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_R:
            self._bubbles.clear()
            self._next_msg_in = 0.2
            self._paused = False
            self._last_tick = time.perf_counter()


def main() -> None:
    run_scene_app(AleatorioWidget, snapshot_size=(960, 680))


if __name__ == "__main__":
    main()
