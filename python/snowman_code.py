"""snowman.py — Poema en Código Cinemático con Sia - Snowman Original (PyQt6).

Paridad 1:1 con `web/snowman_code.html`:
- Única referencia fija: `snowman.py` sincronizado con el verso original de `Sia - Snowman`
  (`web/assets/snowman_original.mp3`, por defecto 16 s exactos: "I want you to know... So come on, let's go!").
- Permite cargar cualquier otra canción con `O` (o `--music <ruta>`), recortándola
  automáticamente entre 15 y 30 segundos con fade-in y fade-out suaves vía `ffmpeg`.
- Editor cinematográfico inclinado con cámara macro siguiendo el cursor y transición Día → Noche.

Controles:
    O       -> cargar otra canción (.mp3/.wav/.ogg/.flac/.m4a) con auto-recorte 15–30 s
    M       -> silenciar / activar música
    [ / ]   -> disminuir / aumentar duración del recorte (15–30 s)
    T       -> alternar tema (Auto Día→Noche / Día / Noche)
    Espacio -> pausar / reanudar poema y música sincronizados
    R       -> reiniciar poema y música desde t = 0
    Esc     -> salir
"""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import time

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer, QUrl
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QKeyEvent,
    QPainter,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import QFileDialog, QWidget

from love_core import center_window, clamp, lerp, run_scene_app

try:
    from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
    HAS_MULTIMEDIA = True
except Exception:
    HAS_MULTIMEDIA = False

DEFAULT_AUDIO_PATH = Path(__file__).resolve().parent.parent / "web" / "assets" / "snowman_original.mp3"

REFERENCE_TIMED_LINES: list[tuple[str, float, float]] = [
    ("def snowman(you, me):", 0.00, 0.48),
    ("", 0.48, 0.52),
    ("    # a promise that never melts", 0.52, 0.90),
    ("    i_want_you_to_know(", 0.92, 2.38),
    ('        "I\'m never leaving"', 2.38, 4.18),
    ("    )", 4.18, 4.35),
    ("", 4.35, 4.40),
    ("    # forever has a name", 4.42, 4.86),
    ('    because = "Mrs. Snow"', 4.86, 6.18),
    ("", 6.18, 6.22),
    ("    if death.is_approaching():", 6.22, 7.08),
    ('        we.keep_freezing("together")', 7.08, 8.15),
    ("", 8.15, 8.18),
    ("    # home isn't just a place", 8.18, 8.50),
    ("    yeah()", 8.50, 8.85),
    ("", 8.85, 8.88),
    ("    you_are(", 8.88, 9.25),
    ('        "my home",', 9.25, 10.05),
    ('        "my home for all seasons"', 10.05, 11.95),
    ("    )", 11.95, 12.12),
    ("", 12.12, 12.16),
    ("    # then comes the only question", 12.16, 12.58),
    ("    if winter.is_ending():", 12.58, 13.18),
    ('        come_on("let\'s go")', 13.18, 14.32),
    ("", 14.32, 14.36),
    ('    return "forever_with_you"', 14.36, 14.95),
]

REFERENCE_SCRIPT = {
    "filename": "snowman.py",
    "night_line": 13,
    "lines": [row[0] for row in REFERENCE_TIMED_LINES],
}

KEYWORDS = {"def", "class", "if", "elif", "else", "return", "while", "for", "in", "yield", "True", "False", "None"}
PARAMS = {"self", "you", "me", "tu", "yo"}

DAY_TOK = {
    "keyword": "#2563eb", "func": "#0369a1", "string": "#b45309", "comment": "#7c91ab",
    "param": "#1d4ed8", "punct": "#475569", "ident": "#0f172a", "plain": "#1e293b",
}
NIGHT_TOK = {
    "keyword": "#38bdf8", "func": "#7dd3fc", "string": "#fbbf24", "comment": "#6482a6",
    "param": "#c084fc", "punct": "#94a3b8", "ident": "#e2f1ff", "plain": "#cbd5e1",
}


def _tokenize(line: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    i, n = 0, len(line)
    while i < n:
        ch = line[i]
        if ch == "#":
            out.append(("comment", line[i:]))
            break
        if ch in ('"', "'"):
            q = ch
            j = i + 1
            while j < n and line[j] != q:
                if line[j] == "\\":
                    j += 1
                j += 1
            if j < n:
                j += 1
            out.append(("string", line[i:j]))
            i = j
            continue
        if ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (line[j].isalnum() or line[j] == "_"):
                j += 1
            w = line[i:j]
            if w in KEYWORDS:
                tk = "keyword"
            elif j < n and line[j] == "(":
                tk = "func"
            elif w in PARAMS:
                tk = "param"
            else:
                tk = "ident"
            out.append((tk, w))
            i = j
            continue
        if ch in "()[]:.,=":
            out.append(("punct", ch))
            i += 1
            continue
        out.append(("plain", ch))
        i += 1
    return out


def _mix_qcol(c1: str, c2: str, t: float) -> QColor:
    a, b = QColor(c1), QColor(c2)
    t = clamp(t)
    return QColor(
        int(a.red() + (b.red() - a.red()) * t),
        int(a.green() + (b.green() - a.green()) * t),
        int(a.blue() + (b.blue() - a.blue()) * t),
    )


def _fmt_sec(sec: float) -> str:
    total = max(0, int(sec))
    return f"{total // 60}:{total % 60:02d}"


def trim_audio_clip(src_path: Path, out_path: Path, start_sec: float, duration_sec: int) -> Path | None:
    """Recorta cualquier audio con ffmpeg a exactamente `duration_sec` (15-30s) con fade-in/out."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not src_path.exists():
        return None
    dur = int(clamp(duration_sec, 15, 30))
    fade_out_st = max(0.5, dur - 1.0)
    af = f"afade=t=in:st=0:d=0.25,afade=t=out:st={fade_out_st:.2f}:d=1.0"
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{max(0.0, start_sec):.2f}",
        "-i", str(src_path),
        "-t", str(dur),
        "-af", af,
        "-ac", "2", "-ar", "44100",
        str(out_path),
    ]
    res = subprocess.run(cmd, check=False)
    return out_path if res.returncode == 0 and out_path.exists() else None


class SnowmanCodeWidget(QWidget):
    def __init__(self, music_path: str | None = None, clip_duration: int = 15, trim_start: float = 0.0) -> None:
        super().__init__()
        self.setWindowTitle("snowman.py — Poema en Código Cinemático")
        center_window(self, 920, 680, max_h=780)

        self._theme_mode = "auto"  # "auto" | "day" | "night"
        self._clip_duration = int(clamp(clip_duration, 15, 30))
        self._trim_start = max(0.0, trim_start)
        self._is_custom_track = bool(music_path)
        if music_path:
            self._audio_source = Path(music_path)
            self._track_name = self._audio_source.stem
        else:
            self._audio_source = DEFAULT_AUDIO_PATH
            self._track_name = "Sia — Snowman (Original)"
        self._music_enabled = True
        self._paused = False
        self._elapsed = 0.0
        self._last_tick = time.perf_counter()

        self._tmp_dir = Path(tempfile.mkdtemp(prefix="love_snowman_audio_"))
        self._player: QMediaPlayer | None = None
        self._audio_out: QAudioOutput | None = None
        self._is_headless = os.environ.get("QT_QPA_PLATFORM") == "offscreen" or bool(os.environ.get("LOVE_SNAPSHOT"))

        self._events: list[tuple[int, int, float]] = []
        self._total_w = 1.0
        self._rebuild_timeline()

        rng = random.Random(24)
        self._snow = [
            [rng.random(), rng.random(), 0.7 + rng.random() * 2.0, (rng.random() - 0.5) * 0.025, 0.025 + rng.random() * 0.055, rng.random() * math.tau]
            for _ in range(100)
        ]

        if HAS_MULTIMEDIA and not self._is_headless:
            self._player = QMediaPlayer(self)
            self._audio_out = QAudioOutput(self)
            self._audio_out.setVolume(0.82)
            self._player.setAudioOutput(self._audio_out)
            self._prepare_audio_clip(autoplay=True)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(16)

    def _rebuild_timeline(self) -> None:
        lines: list[str] = REFERENCE_SCRIPT["lines"]
        self._events.clear()
        acc = 0.0
        for li, ln in enumerate(lines):
            for ci in range(len(ln) + 1):
                ch = ln[ci] if ci < len(ln) else "\n"
                if ci == len(ln):
                    w = 1.8 if not ln.strip() else 3.0
                elif ch == " " and ci < 4:
                    w = 0.25
                elif ch in ",):":
                    w = 1.9
                else:
                    w = 1.0
                acc += w
                self._events.append((li, ci, acc))
        self._total_w = max(1.0, acc)

    def _cursor_at_time(self, t: float) -> tuple[int, int]:
        # Sincronía vocal exacta frase por frase para Sia - Snowman original
        if not self._is_custom_track and self._trim_start < 0.25:
            if t <= REFERENCE_TIMED_LINES[0][1]:
                return 0, 0
            for idx, (txt, t0, t1) in enumerate(REFERENCE_TIMED_LINES):
                if t < t1:
                    frac = clamp((t - t0) / max(0.01, t1 - t0))
                    return idx, int(round(frac * len(txt)))
            last = len(REFERENCE_TIMED_LINES) - 1
            return last, len(REFERENCE_TIMED_LINES[last][0])

        typing_span = max(5.0, self._clip_duration - 0.9)
        target_w = clamp(t / typing_span) * self._total_w
        lo, hi = 0, len(self._events) - 1
        while lo < hi:
            mid = (lo + hi) >> 1
            if self._events[mid][2] < target_w:
                lo = mid + 1
            else:
                hi = mid
        li, ci, _ = self._events[lo]
        return li, ci

    def _prepare_audio_clip(self, autoplay: bool = True) -> None:
        if not self._player or not self._audio_source.exists():
            return
        self._player.stop()
        target = self._tmp_dir / f"clip_{int(time.time() * 1000)}.wav"
        built = trim_audio_clip(self._audio_source, target, self._trim_start, self._clip_duration)
        play_path = built if built is not None else self._audio_source
        self._player.setSource(QUrl.fromLocalFile(str(play_path)))
        if autoplay and self._music_enabled and not self._paused:
            self._player.setPosition(0)
            self._player.play()

    def _restart_sync(self) -> None:
        self._elapsed = 0.0
        self._paused = False
        self._last_tick = time.perf_counter()
        if self._player and self._music_enabled:
            self._player.setPosition(0)
            self._player.play()

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now
        if not self._paused:
            if (
                self._player is not None
                and self._music_enabled
                and HAS_MULTIMEDIA
                and self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
                and self._player.position() > 0
            ):
                self._elapsed = self._player.position() / 1000.0
            else:
                self._elapsed += dt
            if self._elapsed >= self._clip_duration:
                self._restart_sync()
        self.update()

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._player:
            self._player.stop()
        shutil.rmtree(self._tmp_dir, ignore_errors=True)
        super().closeEvent(event)

    def render_frame(self, w: int, h: int, t: float) -> QImage:
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        lines: list[str] = REFERENCE_SCRIPT["lines"]
        cur_line, cur_col = self._cursor_at_time(t)

        if self._theme_mode == "night":
            night_mix = 1.0
        elif self._theme_mode == "day":
            night_mix = 0.0
        else:
            night_mix = 1.0 if cur_line >= REFERENCE_SCRIPT["night_line"] else 0.0
        is_night = night_mix > 0.5

        bg = QRadialGradient(w * 0.5, h * 0.45, max(w, h) * 0.8)
        bg.setColorAt(0.0, _mix_qcol("#f7fbff", "#061528", night_mix))
        bg.setColorAt(1.0, _mix_qcol("#e3eef8", "#020712", night_mix))
        p.fillRect(0, 0, w, h, QBrush(bg))

        font_sz = int(clamp(min(w * 0.028, h * 0.036), 14, 26))
        line_h = font_sz * 1.68
        font = QFont("Monospace", font_sz, QFont.Weight.Medium)
        fm = QFontMetricsF(font)
        char_w = fm.horizontalAdvance("M")

        cam_x = clamp(cur_col * char_w * 0.42, 0.0, 220.0)
        cam_y = cur_line * line_h

        p.save()
        p.translate(w * 0.48, h * 0.48)
        p.rotate(-5.5)

        origin_x = -min(w * 0.24, 190.0) - cam_x * 0.55
        origin_y = -cam_y

        tab_font = QFont("Monospace", max(10, int(font_sz * 0.54)), QFont.Weight.DemiBold)
        p.setFont(tab_font)
        tab_fm = QFontMetricsF(tab_font)
        tab_w = tab_fm.horizontalAdvance(REFERENCE_SCRIPT["filename"]) + 24.0
        tab_h = max(24.0, font_sz * 1.08)
        tab_rect = QRectF(origin_x + 26.0, origin_y - line_h * 1.5, tab_w, tab_h)
        p.setBrush(QColor(12, 28, 52, 225) if is_night else QColor(255, 255, 255, 232))
        p.setPen(QPen(QColor(56, 189, 248, 95) if is_night else QColor(100, 128, 165, 78), 1.0))
        p.drawRoundedRect(tab_rect, 7.0, 7.0)
        p.setPen(QColor("#bae6fd") if is_night else QColor("#475569"))
        p.drawText(tab_rect, Qt.AlignmentFlag.AlignCenter, REFERENCE_SCRIPT["filename"])

        tok_pal = NIGHT_TOK if is_night else DAY_TOK
        num_font = QFont("Monospace", max(10, int(font_sz * 0.72)))
        code_x = origin_x + font_sz * 2.5

        for idx in range(min(cur_line + 1, len(lines))):
            ly = origin_y + idx * line_h
            if abs(ly) > h * 0.95:
                continue
            dist_l = abs(idx - cur_line)
            p.setOpacity(clamp(1.0 - dist_l * 0.145, 0.18, 1.0))

            if idx == cur_line:
                p.fillRect(QRectF(origin_x - 16.0, ly - line_h * 0.46, w * 1.4, line_h * 0.92), QColor(56, 189, 248, 32) if is_night else QColor(14, 165, 233, 22))
                p.fillRect(QRectF(origin_x - 16.0, ly - line_h * 0.46, 3.0, line_h * 0.92), QColor(56, 189, 248, 150))

            p.setFont(num_font)
            p.setPen(QColor("#47607f") if is_night else QColor("#94a3b8"))
            p.drawText(QPointF(origin_x, ly + font_sz * 0.3), f"{idx + 1:02d}")

            p.setFont(font)
            max_len = len(lines[idx]) if idx < cur_line else cur_col
            drawn = 0
            xp = code_x
            for tk_type, tk_text in _tokenize(lines[idx]):
                if drawn >= max_len:
                    break
                take = min(len(tk_text), max_len - drawn)
                sl = tk_text[:take]
                p.setPen(QColor(tok_pal.get(tk_type, tok_pal["plain"])))
                p.drawText(QPointF(xp, ly + font_sz * 0.34), sl)
                xp += fm.horizontalAdvance(sl)
                drawn += take

            if idx == cur_line and (math.sin(t * 7.2) > -0.35 or t < self._clip_duration - 1.1):
                p.fillRect(QRectF(xp + 2.0, ly - font_sz * 0.56, max(2.5, font_sz * 0.11), font_sz * 1.12), QColor("#38bdf8" if is_night else "#06b6d4"))

        p.setOpacity(1.0)
        p.restore()

        p.setPen(Qt.PenStyle.NoPen)
        snow_op = lerp(0.28, 0.85, night_mix)
        for s in self._snow:
            sx = (s[0] + (s[3] + math.sin(t * 0.8 + s[5]) * 0.008) * t) % 1.0
            sy = (s[1] + s[4] * t) % 1.0
            tw = 0.45 + 0.55 * math.sin(t * 2.5 + s[5])
            col = QColor(214, 240, 255, int(snow_op * tw * 210)) if is_night else QColor(148, 185, 224, int(snow_op * tw * 145))
            p.setBrush(col)
            p.drawEllipse(QPointF(sx * w, sy * h), s[2], s[2])

        pad_x = max(18.0, w * 0.025)
        bar_w = min(260.0, w * 0.36)
        bar_y = h - 24.0
        prog = clamp(t / self._clip_duration)
        p.fillRect(QRectF(pad_x, bar_y, bar_w, 2.5), QColor(255, 255, 255, 36) if is_night else QColor(15, 23, 42, 36))
        p.fillRect(QRectF(pad_x, bar_y, bar_w * prog, 2.5), QColor("#38bdf8" if is_night else "#0284c7"))
        p.setFont(QFont("Monospace", 9, QFont.Weight.DemiBold))
        p.setPen(QColor("#bae6fd") if is_night else QColor("#334155"))
        icon = "♫" if self._music_enabled else "🔇"
        p.drawText(QPointF(pad_x, bar_y - 8.0), f"{_fmt_sec(t)} / {_fmt_sec(self._clip_duration)} · {icon} {self._track_name[:28]}  [O: cambiar canción · [/]: 15-30s]")

        p.end()
        return img

    def paintEvent(self, _event) -> None:  # noqa: N802
        frame = self.render_frame(self.width(), self.height(), self._elapsed)
        qp = QPainter(self)
        qp.drawImage(0, 0, frame)
        qp.end()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self.close()
        elif k == Qt.Key.Key_Space:
            self._paused = not self._paused
            self._last_tick = time.perf_counter()
            if self._player:
                if self._paused:
                    self._player.pause()
                elif self._music_enabled:
                    self._player.play()
        elif k == Qt.Key.Key_R:
            self._restart_sync()
        elif k == Qt.Key.Key_M:
            self._music_enabled = not self._music_enabled
            if self._player:
                if self._music_enabled and not self._paused:
                    self._player.setPosition(int(self._elapsed * 1000))
                    self._player.play()
                else:
                    self._player.pause()
        elif k == Qt.Key.Key_T:
            order = ["auto", "day", "night"]
            self._theme_mode = order[(order.index(self._theme_mode) + 1) % len(order)]
        elif k == Qt.Key.Key_BracketLeft:
            self._clip_duration = max(15, self._clip_duration - 1)
            self._prepare_audio_clip(autoplay=True)
            self._restart_sync()
        elif k == Qt.Key.Key_BracketRight:
            self._clip_duration = min(30, self._clip_duration + 1)
            self._prepare_audio_clip(autoplay=True)
            self._restart_sync()
        elif k == Qt.Key.Key_O:
            path, _ = QFileDialog.getOpenFileName(
                self,
                "Cambiar canción (auto-recorte 15–30 s)",
                str(Path.home()),
                "Audio (*.mp3 *.wav *.ogg *.flac *.m4a *.aac);;Todos (*.*)",
            )
            if path:
                self._audio_source = Path(path)
                self._track_name = self._audio_source.stem
                self._is_custom_track = True
                self._trim_start = 0.0
                self._music_enabled = True
                self._prepare_audio_clip(autoplay=True)
                self._restart_sync()


def main() -> None:
    parser = argparse.ArgumentParser(description="snowman.py — Poema en Código Cinemático con Sia - Snowman")
    parser.add_argument("--music", type=str, default=None, help="Ruta a otra canción (.mp3/.wav/.ogg/.flac/.m4a)")
    parser.add_argument("--duration", type=int, default=15, help="Duración del recorte y poema en segundos (15..30)")
    parser.add_argument("--start", type=float, default=0.0, help="Segundo de inicio del recorte en el audio")
    args, _unknown = parser.parse_known_args()
    run_scene_app(
        lambda: SnowmanCodeWidget(music_path=args.music, clip_duration=args.duration, trim_start=args.start),
        snapshot_size=(920, 680),
    )


if __name__ == "__main__":
    main()
