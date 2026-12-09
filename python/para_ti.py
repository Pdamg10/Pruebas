"""Burbujas de Amor — Pulsa para Ti (PyQt6).

Escena romántica interactiva equivalente a `web/Para_Ti.html`:
fondo rosa pastel `#ffd1dc` con corazones flotantes continuos, botón central
"PULSAR" con degradado rosa coral y brillo al pasar el cursor, que al hacer
click o pulsar Enter dispara burbujas de chat flotantes con las 34 frases de
amor y una explosión radial de corazones.

Controles:
    Click / Enter -> mostrar mensaje romántico + explosión de corazones
    Espacio       -> pausar / reanudar
    R             -> limpiar burbujas y reiniciar
    Esc           -> salir
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
)
from PyQt6.QtWidgets import QWidget

from love_core import center_window, clamp, ease_out_back, ease_out_cubic, lerp, run_scene_app

MENSAJES: list[str] = [
    "¡Eres lo mejor que me ha pasado! 💖",
    "Te quiero más de lo que las palabras pueden expresar. 💕",
    "Cada día a tu lado es un regalo. 🎁",
    "Mi lugar favorito es contigo. 🏡",
    "Haces que mi mundo sea más bonito. 🌸",
    "Tú y yo, siempre. 💑",
    "Eres mi sol en días nublados. ☀️",
    "Me haces sonreír sin darme cuenta. 😊",
    "Eres mi persona favorita. 🌟",
    "Contigo, todo es mejor. ✨",
    "Mi corazón late por ti. 💓",
    "Eres la casualidad más bonita. 🌹",
    "Me pierdo en tu mirada. 😍",
    "A tu lado, la vida es un sueño. 💭",
    "Mi amor por ti crece cada día. 📈❤️",
    "Eres el pedacito de magia que le faltaba a mi vida. ✨💖",
    "Si mil vidas tuviera, en las mil te elegiría. 💫",
    "Estar contigo es como escuchar mi canción favorita. 🎶",
    "Me haces inmensamente feliz. 🥰",
    "Eres mi pensamiento antes de dormir y al despertar. 🌙",
    "Cada instante contigo vale oro. ⏳💛",
    "No necesito nada más si te tengo a ti. 🌍",
    "Eres la poesía más bonita que he leído. 📖🖋️",
    "Tu sonrisa es mi debilidad. 😁",
    "En tus abrazos encuentro mi paz. ☮",
    "Te amo de aquí a la luna... ¡Y a pasitos de tortuga! 🐢🌕",
    "Eres el 'ojalá te vea hoy' de todos mis días. 🥺",
    "Mi mundo es perfecto porque tú estás en él. 🌎❤️",
    "Si el amor tiene un nombre, es el tuyo. 💌",
    "Contigo hasta el fin del mundo. 🚀",
    "Eres mi refugio seguro en este mundo loco. 🏰",
    "Me encantas más que ayer, pero menos que mañana. ♾️",
    "Eres el sueño del que nunca quiero despertar. 😴",
    "Amo cada pequeño detalle de ti. 🔍❤️",
]


def _draw_heart_shape(p: QPainter, cx: float, cy: float, size: float, angle_deg: float, color: QColor) -> None:
    p.save()
    p.translate(cx, cy)
    p.rotate(angle_deg)
    s = size * 0.5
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
class _BgHeart:
    ux: float
    uy: float
    size: float
    age: float
    life: float
    color: QColor


@dataclass
class _BurstHeart:
    x: float
    y: float
    tx: float
    ty: float
    size: float
    age: float
    life: float
    color: QColor


@dataclass
class _Bubble:
    text: str
    ux: float
    uy: float
    age: float
    life: float


class ParaTiWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Burbujas de Amor — Pulsa para Ti")
        self.setMouseTracking(True)
        center_window(self, 960, 680, max_h=780)

        self._rng = random.Random(314)
        self._bg_hearts: list[_BgHeart] = []
        self._bursts: list[_BurstHeart] = []
        self._bubbles: list[_Bubble] = []

        self._hover_btn = False
        self._press_anim = 0.0
        self._spawn_acc = 0.0
        self._paused = False
        self._elapsed = 0.0
        self._last_tick = time.perf_counter()

        # Sembrar corazones de fondo iniciales
        for _ in range(22):
            self._spawn_bg_heart(random_age=True)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(16)

    def _btn_rect(self, w: int, h: int) -> QRectF:
        bw = clamp(w * 0.26, 200.0, 270.0)
        bh = clamp(h * 0.12, 66.0, 84.0)
        return QRectF((w - bw) * 0.5, (h - bh) * 0.5, bw, bh)

    def _spawn_bg_heart(self, random_age: bool = False) -> None:
        palette = ["#ff4b72", "#ff758c", "#ff8da1", "#fc2865", "#ffffff"]
        life = self._rng.uniform(4.0, 8.0)
        self._bg_hearts.append(
            _BgHeart(
                ux=self._rng.uniform(0.03, 0.97),
                uy=self._rng.uniform(0.15, 0.98),
                size=self._rng.uniform(16.0, 38.0),
                age=self._rng.uniform(0.0, life * 0.85) if random_age else 0.0,
                life=life,
                color=QColor(self._rng.choice(palette)),
            )
        )

    def _trigger_message(self) -> None:
        msg = self._rng.choice(MENSAJES)
        ux, uy = 0.2, 0.2
        for _ in range(24):
            ux = self._rng.uniform(0.14, 0.86)
            uy = self._rng.uniform(0.14, 0.84)
            if not (0.34 < ux < 0.66 and 0.36 < uy < 0.64):
                break
        self._bubbles.append(_Bubble(text=msg, ux=ux, uy=uy, age=0.0, life=4.5))
        self._press_anim = 1.0

        cx, cy = self.width() * 0.5, self.height() * 0.5
        palette = ["#ff2e63", "#ff4b72", "#ff7eb3"]
        for _ in range(10):
            ang = self._rng.uniform(0.0, math.tau)
            vel = self._rng.uniform(65.0, 185.0)
            self._bursts.append(
                _BurstHeart(
                    x=cx,
                    y=cy,
                    tx=math.cos(ang) * vel,
                    ty=math.sin(ang) * vel,
                    size=self._rng.uniform(14.0, 28.0),
                    age=0.0,
                    life=1.0,
                    color=QColor(self._rng.choice(palette)),
                )
            )

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt
            self._press_anim = max(0.0, self._press_anim - dt * 4.5)
            self._spawn_acc += dt
            while self._spawn_acc >= 0.45:
                self._spawn_acc -= 0.45
                self._spawn_bg_heart(random_age=False)

            self._bg_hearts = [h for h in self._bg_hearts if h.age + dt < h.life]
            for h in self._bg_hearts:
                h.age += dt

            self._bursts = [b for b in self._bursts if b.age + dt < b.life]
            for b in self._bursts:
                b.age += dt

            self._bubbles = [m for m in self._bubbles if m.age + dt < m.life]
            for m in self._bubbles:
                m.age += dt
        self.update()

    def render_to_painter(self, p: QPainter, w: int, h: int, t: float) -> None:
        # En capturas headless sin clicks previos, sembrar 3 burbujas lindas para vista representativa
        if self._elapsed == 0.0 and t > 0.0 and not self._bubbles:
            self._bubbles = [
                _Bubble(MENSAJES[0], 0.26, 0.24, 1.0, 4.5),
                _Bubble(MENSAJES[8], 0.74, 0.28, 1.4, 4.5),
                _Bubble(MENSAJES[10], 0.50, 0.78, 0.9, 4.5),
            ]

        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.fillRect(0, 0, w, h, QColor("#ffd1dc"))

        # 1) Corazones de fondo flotando suavemente
        for bh in self._bg_hearts:
            u = clamp(bh.age / bh.life)
            alpha = (u / 0.3) * 0.55 if u < 0.3 else (0.55 if u < 0.7 else ((1.0 - u) / 0.3) * 0.55)
            scale = lerp(0.5, 1.5, u)
            dy = lerp(20.0, -120.0, u)
            rot = lerp(-10.0, 25.0, u)
            col = QColor(bh.color)
            col.setAlpha(int(clamp(alpha) * 255))
            _draw_heart_shape(p, bh.ux * w, bh.uy * h + dy, bh.size * scale, rot, col)

        # 2) Corazones explosión desde el botón
        for b in self._bursts:
            u = ease_out_cubic(clamp(b.age / b.life))
            col = QColor(b.color)
            col.setAlpha(int(clamp(1.0 - u) * 255))
            _draw_heart_shape(p, b.x + b.tx * u, b.y + b.ty * u, b.size * (0.35 + 0.85 * u), u * 18.0, col)

        # 3) Botón central "PULSAR"
        rect = self._btn_rect(w, h)
        scale_btn = 1.0 - 0.05 * self._press_anim + (0.05 if self._hover_btn else 0.0)
        lift_y = -4.0 if self._hover_btn else 0.0

        p.save()
        p.translate(rect.center().x(), rect.center().y() + lift_y)
        p.scale(scale_btn, scale_btn)
        local_r = QRectF(-rect.width() * 0.5, -rect.height() * 0.5, rect.width(), rect.height())
        rad = rect.height() * 0.5

        # Sombra suave
        shadow_r = local_r.translated(0, 10)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 117, 140, 110))
        p.drawRoundedRect(shadow_r, rad, rad)

        grad = QLinearGradient(local_r.topLeft(), local_r.bottomRight())
        grad.setColorAt(0.0, QColor("#ff758c"))
        grad.setColorAt(1.0, QColor("#ff7eb3"))
        p.setBrush(grad)
        p.drawRoundedRect(local_r, rad, rad)

        # Brillo sutil superior
        p.setPen(QPen(QColor(255, 255, 255, 95), 1.6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(local_r.adjusted(1.5, 1.5, -1.5, -1.5), rad, rad)

        btn_font = QFont("Sans Serif", 22, QFont.Weight.Bold)
        btn_font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 112)
        p.setFont(btn_font)
        p.setPen(QColor("#ffffff"))
        p.drawText(local_r, Qt.AlignmentFlag.AlignCenter, "PULSAR")
        p.restore()

        # 4) Burbujas de mensajes flotando
        msg_font = QFont("Sans Serif", 14, QFont.Weight.DemiBold)
        p.setFont(msg_font)
        fm = QFontMetricsF(msg_font)
        max_bw = min(w * 0.72, 460.0)

        for mb in self._bubbles:
            u = clamp(mb.age / mb.life)
            if u < 0.14:
                op = u / 0.14
                sc = lerp(0.35, 1.08, ease_out_back(u / 0.14))
                dy = lerp(36.0, 0.0, u / 0.14)
            elif u < 0.80:
                op = 1.0
                sc = 1.0
                dy = lerp(0.0, -40.0, (u - 0.14) / 0.66)
            else:
                k = (u - 0.80) / 0.20
                op = 1.0 - k
                sc = lerp(1.0, 0.82, k)
                dy = lerp(-40.0, -80.0, k)

            bounds = fm.boundingRect(QRectF(0, 0, max_bw - 44, 200), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, mb.text)
            bw = max(140.0, min(max_bw, bounds.width() + 48.0))
            bh = max(50.0, bounds.height() + 28.0)
            cx = clamp(mb.ux * w, bw * 0.5 + 16.0, w - bw * 0.5 - 16.0)
            cy = clamp(mb.uy * h + dy, bh * 0.5 + 16.0, h - bh * 0.5 - 24.0)

            p.save()
            p.setOpacity(clamp(op))
            p.translate(cx, cy)
            p.scale(sc, sc)
            br = QRectF(-bw * 0.5, -bh * 0.5, bw, bh)

            # Sombra
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 30))
            p.drawRoundedRect(br.translated(0, 8), 22.0, 22.0)

            # Burbuja + piquito inferior
            p.setBrush(QColor(255, 255, 255, 244))
            p.setPen(QPen(QColor(255, 255, 255, 160), 2.0))
            p.drawRoundedRect(br, 22.0, 22.0)

            tail = QPainterPath()
            tail.moveTo(-11, bh * 0.5 - 1)
            tail.lineTo(11, bh * 0.5 - 1)
            tail.lineTo(0, bh * 0.5 + 12)
            tail.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPath(tail)

            p.setPen(QColor("#ff4b72"))
            p.drawText(br.adjusted(18, 8, -18, -8), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, mb.text)
            p.restore()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        self.render_to_painter(p, self.width(), self.height(), self._elapsed)
        p.end()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._hover_btn = self._btn_rect(self.width(), self.height()).contains(event.position())
        self.setCursor(Qt.CursorShape.PointingHandCursor if self._hover_btn else Qt.CursorShape.ArrowCursor)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._trigger_message()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self.close()
        elif k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._trigger_message()
        elif k == Qt.Key.Key_Space:
            self._paused = not self._paused
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_R:
            self._bubbles.clear()
            self._bursts.clear()
            self._paused = False
            self._last_tick = time.perf_counter()


def main() -> None:
    run_scene_app(ParaTiWidget, snapshot_size=(960, 680))


if __name__ == "__main__":
    main()
