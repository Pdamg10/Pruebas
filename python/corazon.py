"""Love Heart — Corazón paramétrico en 64 idiomas (PyQt6).

Empaquetado real con detección de colisiones (QFontMetricsF) y balanceo
anti-repetición para que ninguna palabra se monte sobre otra ni queden idiomas
repetidos juntos.

Controles:
    Click   -> chispas rojas
    Espacio -> pausar / reanudar
    R       -> repetir animación
    Esc     -> salir
"""

from __future__ import annotations

import math
import os
import random
import sys
import time
from dataclasses import dataclass

from PyQt6.QtCore import QPointF, Qt, QTimer
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QRadialGradient,
)
from PyQt6.QtWidgets import QApplication, QWidget

# ---------------------------------------------------------------------------
# Configuración personalizable
# ---------------------------------------------------------------------------

CONFIG = {
    "phrases": [
        "Te amo", "I love you", "Je t'aime", "Ti amo", "Eu te amo",
        "Ich liebe dich", "Seni seviyorum", "Ik hou van jou", "Jag älskar dig",
        "Jeg elsker deg", "Jeg elsker dig", "Minä rakastan sinua", "Ég elska þig",
        "Kocham cię", "Miluji tě", "Ľúbim ťa", "Szeretlek", "Te iubesc",
        "Σ' αγαπώ", "Я тебя люблю", "Я тебе кохаю", "Обичам те", "Volim te",
        "Ljubim te", "Aš tave myliu", "Es tevi mīlu", "Ma armastan sind",
        "Të dua", "T'estimo", "Maite zaitut", "Quérote", "Rwy'n dy garu di",
        "Tá grá agam duit", "Amo te", "Mi amas vin", "愛してる", "사랑해",
        "我爱你", "ฉันรักคุณ", "Anh yêu em", "Aku cinta kamu",
        "Saya cinta padamu", "Mahal kita", "मैं तुमसे प्यार करता हूँ",
        "আমি তোমায় ভালোবাসি", "أحبك", "دوستت دارم", "אני אוהב אותך",
        "Nakupenda", "Ngiyakuthanda", "Mo nifẹ rẹ", "Ek is lief vir jou",
        "Aloha au iā ʻoe", "Aroha ahau ki a koe", "Kuyayki", "Rohayhu",
        "Nimitztlazohtla", "მიყვარხარ", "Ես սիրում եմ քեզ", "Мен сені сүйемін",
        "Би чамд хайртай", "Te quiero", "Wo ai ni", "Saranghae",
    ],
    "colors": [
        "#ff384c", "#ff4d5e", "#f23548", "#ff6675",
        "#e62e42", "#ff7a88", "#ff5468", "#d9263a",
    ],
    "pad_x": 7.0,
    "pad_y": 5.0,
    "min_same_phrase_dist": 210.0,
    "contour_duration": 5.8,
    "fill_duration": 7.2,
    "heartbeat": True,
    "glow_strength": 0.55,
    "speed": 1.0,
}

LOGICAL = 1000.0
CENTER_X = LOGICAL * 0.5
CENTER_Y = LOGICAL * 0.47
HEART_SCALE = 25.0


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _ease_out_cubic(t: float) -> float:
    u = _clamp(t)
    return 1.0 - (1.0 - u) ** 3


def _ease_out_back(t: float, s: float = 1.15) -> float:
    u = _clamp(t)
    return 1.0 + (s + 1.0) * ((u - 1.0) ** 3) + s * ((u - 1.0) ** 2)


def heart_point(t: float, scale: float = 1.0) -> tuple[float, float]:
    s = math.sin(t)
    x = 16.0 * (s ** 3)
    y = 13.0 * math.cos(t) - 5.0 * math.cos(2.0 * t) - 2.0 * math.cos(3.0 * t) - math.cos(4.0 * t)
    return CENTER_X + x * HEART_SCALE * scale, CENTER_Y - y * HEART_SCALE * scale


HEART_POLY = [heart_point((i / 180.0) * math.tau, 0.96) for i in range(180)]


def point_in_heart(px: float, py: float) -> bool:
    inside = False
    n = len(HEART_POLY)
    j = n - 1
    for i in range(n):
        xi, yi = HEART_POLY[i]
        xj, yj = HEART_POLY[j]
        if (yi > py) != (yj > py) and px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def box_inside_heart(x: float, y: float, hw: float, hh: float) -> bool:
    return (
        point_in_heart(x, y)
        and point_in_heart(x - hw, y - hh)
        and point_in_heart(x + hw, y - hh)
        and point_in_heart(x - hw, y + hh)
        and point_in_heart(x + hw, y + hh)
    )


@dataclass
class WordItem:
    x: float
    y: float
    text: str
    font_size: int
    color: QColor
    appear_at: float = 0.0


class LoveHeartWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Love Heart — 64 Idiomas")
        self.setStyleSheet("background-color: #000000;")

        screen = QApplication.primaryScreen()
        aspect = 880.0 / 850.0
        if screen:
            avail = screen.availableGeometry()
            h = min(740, int(avail.height() * 0.80))
            w = int(round(h * aspect))
            self.resize(w, h)
            self.move(avail.x() + (avail.width() - w) // 2, avail.y() + (avail.height() - h) // 2)
        else:
            self.resize(766, 740)

        self._fonts: dict[int, QFont] = {}
        self._items, self._total_duration = self._build_layout()
        self._sparks: list[list[float | QColor]] = []

        self._elapsed = 0.0
        self._paused = False
        self._last_tick = time.perf_counter()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def _get_font(self, size: int) -> QFont:
        f = self._fonts.get(size)
        if f is None:
            f = QFont("Noto Sans", size, QFont.Weight.Bold)
            f.setStyleHint(QFont.StyleHint.SansSerif)
            self._fonts[size] = f
        return f

    def _build_layout(self) -> tuple[list[WordItem], float]:
        rng = random.Random(2026)
        phrases: list[str] = CONFIG["phrases"]
        colors = [QColor(c) for c in CONFIG["colors"]]

        placed_boxes: list[tuple[float, float, float, float]] = []
        usage_count: dict[str, int] = {p: 0 for p in phrases}
        phrase_pos: dict[str, list[tuple[float, float]]] = {p: [] for p in phrases}
        measure_cache: dict[tuple[int, str], tuple[float, float]] = {}

        contour_items: list[WordItem] = []
        fill_items: list[WordItem] = []

        def measure(text: str, sz: int) -> tuple[float, float]:
            key = (sz, text)
            res = measure_cache.get(key)
            if res is None:
                fm = QFontMetricsF(self._get_font(sz))
                res = (fm.horizontalAdvance(text), fm.height() * 0.92)
                measure_cache[key] = res
            return res

        def collides(x0: float, y0: float, x1: float, y1: float) -> bool:
            for bx0, by0, bx1, by1 in placed_boxes:
                if x0 < bx1 and x1 > bx0 and y0 < by1 and y1 > by0:
                    return True
            return False

        def too_close(text: str, x: float, y: float, min_dist: float) -> bool:
            md2 = min_dist * min_dist
            for px, py in phrase_pos[text]:
                dx, dy = x - px, y - py
                if dx * dx + dy * dy < md2:
                    return True
            return False

        def try_place(x: float, y: float, min_sz: int, max_sz: int, inside: bool, target: list[WordItem]) -> bool:
            sz = rng.randint(min_sz, max_sz)
            cands = sorted(phrases, key=lambda p: (usage_count[p], rng.random()))
            for factor in (1.0, 0.65):
                min_d = CONFIG["min_same_phrase_dist"] * factor
                for text in cands:
                    if too_close(text, x, y, min_d):
                        continue
                    w, h = measure(text, sz)
                    hw, hh = w * 0.5, h * 0.5
                    if inside and not box_inside_heart(x, y, hw * 0.88, hh * 0.80):
                        continue
                    x0 = x - hw - CONFIG["pad_x"]
                    x1 = x + hw + CONFIG["pad_x"]
                    y0 = y - hh - CONFIG["pad_y"]
                    y1 = y + hh + CONFIG["pad_y"]
                    if not collides(x0, y0, x1, y1):
                        placed_boxes.append((x0, y0, x1, y1))
                        usage_count[text] += 1
                        phrase_pos[text].append((x, y))
                        target.append(WordItem(x, y, text, sz, rng.choice(colors)))
                        return True
            return False

        # Fase 1: Contorno exterior horario
        start_t = 0.22
        for i in range(260):
            t = start_t + (i / 260.0) * math.tau
            px, py = heart_point(t, 1.0)
            try_place(px, py, 10, 13, False, contour_items)

        # Fase 2: Anillos concéntricos interiores
        for si, sc in enumerate((0.86, 0.73, 0.60, 0.47, 0.34, 0.21)):
            samples = max(40, round(200 * sc))
            off_t = start_t + si * 0.35
            for i in range(samples):
                px, py = heart_point(off_t + (i / samples) * math.tau, sc)
                try_place(px, py, 9, 12, True, fill_items)

        # Fase 3: Filas limpias para huecos restantes
        for y in range(185, 845, 22):
            for x in range(130, 875, 22):
                if not point_in_heart(float(x), float(y)):
                    continue
                try_place(x + rng.uniform(-4, 4), y + rng.uniform(-2, 2), 8, 11, True, fill_items)

        c_len = max(1, len(contour_items) - 1)
        for i, item in enumerate(contour_items):
            item.appear_at = 0.2 + (i / c_len) * CONFIG["contour_duration"]

        f_len = max(1, len(fill_items) - 1)
        fill_start = 0.2 + CONFIG["contour_duration"] * 0.82
        for i, item in enumerate(fill_items):
            item.appear_at = fill_start + (i / f_len) * CONFIG["fill_duration"]

        return contour_items + fill_items, fill_start + CONFIG["fill_duration"] + 0.5

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, now - self._last_tick)
        self._last_tick = now
        if not self._paused:
            self._elapsed += dt * CONFIG["speed"]
            for sp in self._sparks:
                sp[4] = float(sp[4]) + dt
                sp[0] = float(sp[0]) + float(sp[2]) * dt
                sp[1] = float(sp[1]) + float(sp[3]) * dt
                sp[3] = float(sp[3]) - 20.0 * dt
            self._sparks = [sp for sp in self._sparks if float(sp[4]) < float(sp[5])]
        self.update()

    def render_to_painter(self, p: QPainter, w: int, h: int, elapsed: float) -> None:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.fillRect(0, 0, w, h, QColor(0, 0, 0))

        # Encuadre ajustado exactamente al contorno del corazón (sin bordes negros vacíos)
        scale = min(w / 880.0, h / 850.0)
        view_cx, view_cy = 500.0, 515.0

        done_ratio = _ease_out_cubic(elapsed / self._total_duration)
        if CONFIG["glow_strength"] > 0 and done_ratio > 0.01:
            aura = QRadialGradient(w * 0.5, h * 0.5, 450.0 * scale)
            aura.setColorAt(0.0, QColor(180, 18, 42, int(38 * CONFIG["glow_strength"] * done_ratio)))
            aura.setColorAt(0.55, QColor(90, 8, 22, int(16 * CONFIG["glow_strength"] * done_ratio)))
            aura.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.fillRect(0, 0, w, h, aura)

        beat_scale = 1.0
        if CONFIG["heartbeat"] and elapsed > self._total_duration + 0.3:
            bt = (elapsed - (self._total_duration + 0.3)) % 1.48
            p1 = math.exp(-(((bt - 0.14) / 0.075) ** 2))
            p2 = 0.62 * math.exp(-(((bt - 0.34) / 0.085) ** 2))
            beat_scale = 1.0 + 0.024 * (p1 + p2)

        p.save()
        p.translate(w * 0.5, h * 0.5)
        p.scale(scale * beat_scale, scale * beat_scale)
        p.translate(-view_cx, -view_cy)

        for item in self._items:
            if elapsed < item.appear_at:
                continue
            prog = _clamp((elapsed - item.appear_at) / 0.38)
            alpha = _ease_out_cubic(prog)
            pop = _ease_out_back(prog, 1.15) if prog < 1.0 else 1.0

            p.save()
            p.translate(item.x, item.y)
            if pop != 1.0:
                p.scale(pop, pop)
            p.setOpacity(alpha)
            font = self._get_font(item.font_size)
            p.setFont(font)
            fm = QFontMetricsF(font)
            tw = fm.horizontalAdvance(item.text)
            th = fm.ascent() * 0.35

            if CONFIG["glow_strength"] > 0:
                glow_c = QColor(item.color)
                glow_c.setAlpha(70)
                p.setPen(glow_c)
                p.drawText(QPointF(-tw * 0.5, th + 1.0), item.text)

            p.setPen(item.color)
            p.drawText(QPointF(-tw * 0.5, th), item.text)
            p.restore()

        p.setPen(Qt.PenStyle.NoPen)
        for sp in self._sparks:
            a = 1.0 - float(sp[4]) / float(sp[5])
            col = QColor(sp[6])  # type: ignore[arg-type]
            col.setAlpha(int(255 * a))
            p.setBrush(col)
            r = 3.2 * (0.5 + 0.5 * a)
            p.drawEllipse(QPointF(float(sp[0]), float(sp[1])), r, r)

        p.restore()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        self.render_to_painter(p, self.width(), self.height(), self._elapsed)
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

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        scale = min(self.width() / 880.0, self.height() / 850.0)
        lx = (event.position().x() - self.width() * 0.5) / scale + 500.0
        ly = (event.position().y() - self.height() * 0.5) / scale + 515.0
        for _ in range(12):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(30, 110)
            self._sparks.append([
                lx, ly, math.cos(ang) * spd, math.sin(ang) * spd - 24.0,
                0.0, random.uniform(0.7, 1.25), QColor(random.choice(CONFIG["colors"])),
            ])


def main() -> None:
    app = QApplication(sys.argv)
    w = LoveHeartWidget()
    snap = os.environ.get("LOVE_SNAPSHOT", "").strip()
    if snap and ":" in snap:
        t_s, out = snap.split(":", 1)
        img = QImage(800, 800, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        w.render_to_painter(p, 800, 800, float(t_s))
        p.end()
        img.save(out.strip())
        return
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
