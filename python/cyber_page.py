"""Cyber Page — Dedicatoria Interactiva & Matrix Rain (PyQt6).

Versión de escritorio equivalente a `web/cyber_page.html` y `apps/cyber-page/`:
lluvia digital estilo Matrix de película (columnas escalonadas en grilla,
cabezas blancas incandescentes, estelas fósforo con shimmer en vivo y 5
alfabetos) con una tarjeta de dedicatoria siempre visible y personalizable.

Controles:
    1..6      -> cambiar tema (Cyber Pink, Matrix, Synthwave, Crimson, Gold, Ice)
    C         -> rotar alfabeto de lluvia (Matrix, Español, Binario, Romántico, Palabra)
    E         -> editar título, mensaje, firma y palabra de la lluvia
    G         -> activar / desactivar brillo de cabezas de lluvia
    Espacio   -> pausar / reanudar lluvia
    R         -> reiniciar lluvia
    Esc       -> salir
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
    QKeyEvent,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QTextEdit,
    QWidget,
)

from love_core import center_window, clamp, run_scene_app

CHARSETS: dict[str, str] = {
    "matrix": "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ0123456789:・.=*+-<>¦｜",
    "es": "abcdefghijklmnñopqrstuvwxyzáéíóúüABCDEFGHIJKLMNÑOPQRSTUVWXYZÁÉÍÓÚÜ0123456789",
    "binary": "01",
    "romantic": "♡♥✦✧★☆∞·•◦AMORLOVE",
}
CHARSET_ORDER = ["matrix", "es", "binary", "romantic", "custom"]

THEME_ORDER = ["cyberPink", "matrix", "synthwave", "crimson", "gold", "ice"]
THEMES: dict[str, dict[str, object]] = {
    "cyberPink": {
        "name": "Cyber Pink", "accent": "#ff69b4", "rain": "#ff69b4",
        "card_bg": "#080812", "text": "#fae6f0", "deco": "♥", "deco_count": 5, "charset": "matrix", "radius": 26,
    },
    "matrix": {
        "name": "Matrix", "accent": "#00ff66", "rain": "#00ff66",
        "card_bg": "#04120a", "text": "#dcfce7", "deco": "✦", "deco_count": 3, "charset": "matrix", "radius": 14,
    },
    "synthwave": {
        "name": "Synthwave", "accent": "#c084fc", "rain": "#22d3ee",
        "card_bg": "#0a071a", "text": "#f3e8ff", "deco": "✧", "deco_count": 5, "charset": "matrix", "radius": 24,
    },
    "crimson": {
        "name": "Crimson", "accent": "#fb7185", "rain": "#f43f5e",
        "card_bg": "#14040c", "text": "#ffe4e6", "deco": "♥", "deco_count": 5, "charset": "romantic", "radius": 28,
    },
    "gold": {
        "name": "Gold", "accent": "#fbbf24", "rain": "#f59e0b",
        "card_bg": "#120d05", "text": "#fef3c7", "deco": "✦", "deco_count": 5, "charset": "es", "radius": 26,
    },
    "ice": {
        "name": "Ice", "accent": "#22d3ee", "rain": "#38bdf8",
        "card_bg": "#041118", "text": "#e0f2fe", "deco": "∞", "deco_count": 3, "charset": "binary", "radius": 22,
    },
}


def _mix_white(col: QColor, factor: float) -> QColor:
    return QColor(
        int(round(col.red() + (255 - col.red()) * factor)),
        int(round(col.green() + (255 - col.green()) * factor)),
        int(round(col.blue() + (255 - col.blue()) * factor)),
    )


@dataclass
class _RainStream:
    col_idx: int
    rank: float
    head_row: float
    speed: float
    trail_len: int
    word_offset: int
    chars: list[str]


class _EditDialog(QDialog):
    def __init__(self, parent: QWidget, title: str, message: str, signature: str, custom_word: str) -> None:
        super().__init__(parent)
        self.setWindowTitle("Editar dedicatoria — Cyber Page")
        self.setMinimumWidth(420)
        layout = QFormLayout(self)

        self.title_in = QLineEdit(title)
        self.msg_in = QTextEdit(message)
        self.msg_in.setMinimumHeight(90)
        self.from_in = QLineEdit(signature)
        self.word_in = QLineEdit(custom_word)

        layout.addRow("Título:", self.title_in)
        layout.addRow("Mensaje:", self.msg_in)
        layout.addRow("Firma:", self.from_in)
        layout.addRow("Palabra lluvia:", self.word_in)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)


class CyberPageWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Cyber Page — Dedicatoria Interactiva")
        center_window(self, 1024, 700, max_h=780)

        self._theme_key = "cyberPink"
        self._charset_key = "matrix"
        self._custom_word = "TE AMO"
        self._title = "Feliz Cumpleaños"
        self._message = (
            "En este día tan especial, quiero desearte toda la felicidad del mundo. "
            "Que cada momento esté lleno de alegría, amor y sueños cumplidos."
        )
        self._from = "Con cariño"

        self._rain_font_size = 15
        self._col_step = 18
        self._row_step = 19
        self._rain_density = 0.82
        self._rain_trail = 18
        self._rain_speed = 1.0
        self._rain_glow = True
        self._paused = False

        self._rng = random.Random(1337)
        self._streams: list[_RainStream] = []
        self._grid_cols = 0
        self._grid_rows = 0
        self._rebuild_streams(1024, 700)

        self._elapsed = 0.0
        self._last_tick = time.perf_counter()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(16)

    def _active_alphabet(self) -> str:
        if self._charset_key == "custom":
            clean = " ".join(self._custom_word.split()).strip()
            return clean if clean else "TE AMO"
        return CHARSETS.get(self._charset_key, CHARSETS["matrix"])

    def _pick_char(self, stream: _RainStream, row_idx: int) -> str:
        alpha = self._active_alphabet()
        if self._charset_key == "custom":
            ch = alpha[(row_idx + stream.word_offset) % len(alpha)]
            return "·" if ch == " " else ch
        return self._rng.choice(alpha)

    def _rebuild_streams(self, w: int, h: int) -> None:
        self._grid_cols = max(1, math.ceil(w / self._col_step))
        self._grid_rows = max(1, math.ceil(h / self._row_step))
        self._streams = []
        for c in range(self._grid_cols):
            trail = max(5, int(round(self._rain_trail * (0.72 + self._rng.random() * 0.56))))
            st = _RainStream(
                col_idx=c,
                rank=((c * 7919 + 104729) % 1000) / 1000.0,
                head_row=self._rng.random() * (self._grid_rows + trail) - trail * 0.6,
                speed=0.65 + self._rng.random() * 0.85,
                trail_len=trail,
                word_offset=self._rng.randint(0, 63),
                chars=["0"] * (self._grid_rows + 8),
            )
            for r in range(len(st.chars)):
                st.chars[r] = self._pick_char(st, r)
            self._streams.append(st)

    def _refresh_chars(self) -> None:
        for st in self._streams:
            for r in range(len(st.chars)):
                st.chars[r] = self._pick_char(st, r)

    def _step_rain(self, dt: float) -> None:
        base_rate = self._rain_speed * 13.5
        is_custom = self._charset_key == "custom"
        for s in self._streams:
            if s.rank > self._rain_density:
                continue
            prev_i = int(math.floor(s.head_row))
            s.head_row += s.speed * base_rate * dt
            cur_i = int(math.floor(s.head_row))
            if cur_i != prev_i and 0 <= cur_i < len(s.chars):
                s.chars[cur_i] = self._pick_char(s, cur_i)
            if not is_custom and self._rng.random() < 0.08:
                mut_r = cur_i - 1 - self._rng.randint(0, max(0, min(s.trail_len, 14) - 1))
                if 0 <= mut_r < len(s.chars):
                    s.chars[mut_r] = self._pick_char(s, mut_r)
            if cur_i - s.trail_len > self._grid_rows + 2:
                s.head_row = -self._rng.random() * 14.0
                s.speed = 0.65 + self._rng.random() * 0.85
                s.trail_len = max(5, int(round(self._rain_trail * (0.72 + self._rng.random() * 0.56))))

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt
            self._step_rain(dt)
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._rebuild_streams(self.width(), self.height())

    def render_to_painter(self, p: QPainter, w: int, h: int, t: float) -> None:
        if math.ceil(w / self._col_step) != self._grid_cols or math.ceil(h / self._row_step) != self._grid_rows:
            self._rebuild_streams(w, h)
        # Avance determinista en capturas headless
        if self._elapsed == 0.0 and t > 0.0:
            steps = min(120, int(t * 25))
            for _ in range(steps):
                self._step_rain(0.04)

        theme = THEMES[self._theme_key]
        accent = QColor(str(theme["accent"]))
        rain_col = QColor(str(theme["rain"]))
        card_bg = QColor(str(theme["card_bg"]))
        text_col = QColor(str(theme["text"]))
        bright_tint = _mix_white(rain_col, 0.58)

        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.fillRect(0, 0, w, h, QColor("#020306"))

        # 1) Lluvia Matrix cinematográfica
        rain_font = QFont("Monospace", self._rain_font_size - 2, QFont.Weight.DemiBold)
        p.setFont(rain_font)

        for i, s in enumerate(self._streams):
            if s.rank > self._rain_density:
                continue
            head_i = int(math.floor(s.head_row))
            x = i * self._col_step
            max_k = min(s.trail_len, max(6, int(round(self._rain_trail * 1.35))))
            for k in range(max_k, 0, -1):
                row = head_i - k
                if row < 0 or row > self._grid_rows:
                    continue
                y = row * self._row_step
                frac = 1.0 - k / (max_k + 1.0)
                alpha = frac ** 1.55
                if alpha < 0.04:
                    continue
                ch = s.chars[row % len(s.chars)]
                if k <= 2:
                    col = QColor(bright_tint)
                    col.setAlpha(int(clamp(0.72 + alpha * 0.28) * 255))
                else:
                    col = QColor(rain_col.red(), rain_col.green(), rain_col.blue(), int(clamp(alpha) * 255))
                p.setPen(col)
                p.drawText(QRectF(x, y, self._col_step, self._row_step), Qt.AlignmentFlag.AlignCenter, ch)

            if 0 <= head_i <= self._grid_rows:
                y = head_i * self._row_step
                ch = s.chars[head_i % len(s.chars)]
                if self._rain_glow:
                    halo = QRadialGradient(x + self._col_step * 0.5, y + self._row_step * 0.5, self._col_step * 0.95)
                    halo.setColorAt(0.0, QColor(rain_col.red(), rain_col.green(), rain_col.blue(), 130))
                    halo.setColorAt(1.0, QColor(0, 0, 0, 0))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(halo)
                    p.drawEllipse(QPointF(x + self._col_step * 0.5, y + self._row_step * 0.5), self._col_step * 0.95, self._col_step * 0.95)
                p.setPen(QColor("#ffffff"))
                p.drawText(QRectF(x, y, self._col_step, self._row_step), Qt.AlignmentFlag.AlignCenter, ch)

        # 2) Tarjeta central de dedicatoria
        card_w = min(w * 0.78, 560.0)
        card_h = min(h * 0.64, 380.0)
        cx = (w - card_w) * 0.5
        cy = (h - card_h) * 0.5
        rect = QRectF(cx, cy, card_w, card_h)
        radius = float(theme["radius"])

        # Halo neon exterior de la tarjeta
        glow_r = max(card_w, card_h) * 0.68
        glow = QRadialGradient(w * 0.5, h * 0.5, glow_r)
        glow.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 75))
        glow.setColorAt(0.65, QColor(accent.red(), accent.green(), accent.blue(), 20))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(w * 0.5, h * 0.5), glow_r, glow_r)

        # Cuerpo translúcido + borde brillante
        card_path = QPainterPath()
        card_path.addRoundedRect(rect, radius, radius)
        fill = QColor(card_bg.red(), card_bg.green(), card_bg.blue(), 230)
        p.setBrush(fill)
        p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 210), 2.0))
        p.drawPath(card_path)

        # Línea acento superior sutil
        top_grad = QLinearGradient(cx + 32, cy, cx + card_w - 32, cy)
        top_grad.setColorAt(0.0, QColor(0, 0, 0, 0))
        top_grad.setColorAt(0.5, _mix_white(accent, 0.5))
        top_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(QPen(top_grad, 2.2))
        p.drawLine(QPointF(cx + 36, cy + 1.5), QPointF(cx + card_w - 36, cy + 1.5))

        # Fila decorativa superior
        deco_ch = str(theme["deco"])
        deco_n = int(theme["deco_count"])
        p.setFont(QFont("Sans Serif", 15, QFont.Weight.Bold))
        spacing = 24.0
        start_x = w * 0.5 - ((deco_n - 1) * spacing) * 0.5
        for idx in range(deco_n):
            op = 1.0 if deco_n == 1 else (0.4 + 0.6 * idx / (deco_n - 1))
            dc = QColor(accent.red(), accent.green(), accent.blue(), int(op * 255))
            p.setPen(dc)
            p.drawText(QRectF(start_x + idx * spacing - 14, cy + 24, 28, 28), Qt.AlignmentFlag.AlignCenter, deco_ch)

        # Título
        title_font = QFont("Sans Serif", 26, QFont.Weight.Bold)
        p.setFont(title_font)
        p.setPen(_mix_white(accent, 0.45))
        p.drawText(QRectF(cx + 28, cy + 66, card_w - 56, 56), Qt.AlignmentFlag.AlignCenter, self._title)

        # Mensaje con salto automático
        msg_font = QFont("Sans Serif", 13)
        p.setFont(msg_font)
        p.setPen(text_col)
        p.drawText(
            QRectF(cx + 36, cy + 132, card_w - 72, card_h - 216),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap,
            self._message,
        )

        # Firma
        sig_font = QFont("Georgia", 13)
        sig_font.setItalic(True)
        p.setFont(sig_font)
        p.setPen(_mix_white(accent, 0.35))
        p.drawText(QRectF(cx + 32, cy + card_h - 68, card_w - 64, 34), Qt.AlignmentFlag.AlignCenter, f"— {self._from} —")

        # Hint discreto en la parte inferior
        hint_font = QFont("Sans Serif", 9)
        p.setFont(hint_font)
        p.setPen(QColor(255, 255, 255, 115))
        p.drawText(
            QRectF(0, h - 30, w, 24),
            Qt.AlignmentFlag.AlignCenter,
            f"Tema [{theme['name']}] (1-6) · [C] Alfabeto ({self._charset_key}) · [E] Editar · [G] Glow · [Espacio] Pausa · [R] Reiniciar",
        )

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        self.render_to_painter(p, self.width(), self.height(), self._elapsed)
        p.end()

    def _open_editor(self) -> None:
        dlg = _EditDialog(self, self._title, self._message, self._from, self._custom_word)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._title = dlg.title_in.text().strip() or self._title
            self._message = dlg.msg_in.toPlainText().strip() or self._message
            self._from = dlg.from_in.text().strip() or self._from
            self._custom_word = dlg.word_in.text().strip() or "TE AMO"
            self._refresh_chars()
            self.update()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self.close()
        elif k == Qt.Key.Key_Space:
            self._paused = not self._paused
            self._last_tick = time.perf_counter()
        elif k == Qt.Key.Key_R:
            self._rebuild_streams(self.width(), self.height())
            self._paused = False
        elif k == Qt.Key.Key_G:
            self._rain_glow = not self._rain_glow
        elif k == Qt.Key.Key_C:
            idx = (CHARSET_ORDER.index(self._charset_key) + 1) % len(CHARSET_ORDER)
            self._charset_key = CHARSET_ORDER[idx]
            self._refresh_chars()
        elif k == Qt.Key.Key_E:
            self._open_editor()
        elif Qt.Key.Key_1 <= k <= Qt.Key.Key_6:
            self._theme_key = THEME_ORDER[int(k - Qt.Key.Key_1)]
            self._charset_key = str(THEMES[self._theme_key]["charset"])
            self._refresh_chars()


def main() -> None:
    run_scene_app(CyberPageWidget, snapshot_size=(1024, 700))


if __name__ == "__main__":
    main()
