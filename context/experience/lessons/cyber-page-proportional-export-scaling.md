# Lesson: Proportional Canvas Export Scaling & Unified Popup Studio Modal

## Context
When exporting **Cyber Page** (`web/cyber_page.html`) on portrait phones (`350×760` GIF, `592×1280` Video, `1080×1920` PNG), cards rendered misaligned and overflowed vertically/horizontally. At the same time, separate floating chrome (`← Categoría`, `Descargar ▾`, `Editar`, `.phase-bar`, and bottom `.controls`) occupied ~25% of mobile viewports.

## Root Causes
1. **Hardcoded pixel constants inside `renderCardToCanvas`:** Corner radii (`* 2.0`), cyber brackets (`m=34, cLen=58`), decoration icon gap/size (`gap=62, size=42`), eyebrow font (`24px`), and vertical gap (`curY += 36`) ignored the active `scale` factor (`0.58` on mobile GIF vs `2.0` on PNG).
2. **Non-proportional `getVideoSize` clamping:** Independent `Math.max(720, ...)` clamping on width and height distorted narrow mobile aspect ratios (`360×800`) and stretched `liveRain`.
3. **Fragmented chrome:** Multiple overlaid floating bars competed for viewport space on phones and tablets.

## Durable Rules
1. **100% scale-proportional Canvas compositing + 2-pass auto-fit:** Every metric inside custom image/GIF/video renderers MUST scale with `scale`, run a bounded 2-pass fit (`cardH <= baseH * 0.86`), and draw live background canvases with aspect-preserving `"cover"` crop.
2. **Unified Popup Studio Modal (`web/shared/scene-ui.{css,js}`):** Keep only two minimal corner pills on screen (`← <Categoría>` top-left + `✦ Menú` top-right). Automatically adopt legacy `#editorDrawer`, `.phase-bar`, and `.controls` DOM nodes (without cloning, preserving all listeners) into a centered modal on PC/tablet and safe-area bottom-sheet on phones (`<= 640px`), housing `✨ Editar`, `🎮 Controles`, and `⬇ Descargar` together.
3. **Tiered Editability (`LoveSceneUI.registerEditor`):** Use full editors for creative/dedication scenes, lightweight `registerEditor()` palettes/phrases for semi-editable scenes (`rose_3d`, `corazon_3d`, `kokoro`, `Para_Ti`, `aleatorio`), and pure `Controles + Descargar` for closed art pieces (`sunflower`, `corazon`, `carta`, `peces_koi`, `gatito`, `vela`).
4. **Web Audio + MediaRecorder muxing (never clone tracks, never Opus-in-MP4, never `file://` CORS-tainted `<audio>`):**
   - Decode bundled audio via a CORS-free base64 JS asset (`web/assets/snowman_audio_data.js`) so Web Audio `decodeAudioData` works identically on `file://`, `localhost`, and GitHub Pages (avoiding Chromium's silent zeroing of `createMediaElementSource` on `null` origin).
   - Instantiate a fresh uncloned `createMediaStreamDestination()` per recording with a tiny `1e-5` keep-alive oscillator and **keep `recCanvas.captureStream(0)` + explicit `videoTrack.requestFrame()`** (switching to `captureStream(30)` without `requestFrame()` on a tiny `0.01`-opacity canvas causes Chromium to emit black video frames!).
   - Only choose `.mp4` when real AAC (`mp4a.40.2`) is supported; otherwise use `.webm` with Opus (`vp9,opus` / `vp8,opus`) — never put Opus inside `.mp4`.
   - When the user stops a timed recording early (`stoppedManually`), write `finalDurMs` (not `Math.max(targetMs, finalDurMs)`) into the container duration header.
