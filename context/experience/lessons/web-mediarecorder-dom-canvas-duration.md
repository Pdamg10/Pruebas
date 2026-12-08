# Web MediaRecorder Duration Truncation on Detached Canvas

## Context
The shared exporter in `web/shared/scene-ui.js` records browser Canvas scenes to `.mp4`/`.webm` via `MediaRecorder` (`8 s`, `15 s`, custom seconds, and free recording) and to looping `.gif` via pure-JS GIF89a/LZW encoding.

## Problem
When recording `8 s`, `15 s`, or free-duration videos in Chromium, the on-screen countdown reached the full duration, yet the saved video file was heavily truncated (e.g. `8 s` saved as `4.4–6.7 s`, `15 s` saved as `7–10 s`). In addition:
- `WebM` fallbacks produced by Chromium `MediaRecorder` omitted the EBML `Duration` header (`ffprobe` reported `duration: N/A`).
- `GIF` recordings used a fixed centisecond delay (`delayCs = 8` for 12 FPS), speeding up or shortening playback when heavy scenes dropped below 12 FPS.

## Root Cause
1. **Detached `recCanvas` (`document.createElement("canvas")` never mounted in DOM):** Chromium's `HTMLCanvasElement.captureStream()` depends on Blink compositor commits to push timestamped video frames into `MediaStreamVideoTrack`. An off-DOM canvas receives irregular/stalled commits, causing `MediaRecorder` to drop frames and cut total video duration by 25–50%.
2. **Unthrottled `requestAnimationFrame` + 1080p saturation:** Copying up to `1920×1080` on every `rAF` (60–144 Hz) into a `captureStream(30)` stream starved the software H.264/VP9 encoder on heavy scenes (`web/sunflower.html`, `web/lirio_arana.html`, `web/rose_3d.html`).
3. **Abrupt `recorder.stop()` without encoder tail flush:** Stopping synchronously on a wall-clock `setTimeout` dropped frames still buffered in the encoder pipeline.

## Durable Solution (`web/shared/scene-ui.js`)
1. **Mount `recCanvas` in `document.body` while recording** with invisible non-blocking CSS (`position:fixed; left:0; top:0; width:2px; height:2px; opacity:0.004; pointer-events:none; z-index:-1; contain:strict;` — never `display:none` or `opacity:0`, which skip compositor commits) and remove it in `cleanupResources()`.
2. **Cap video resolution to 720p HD (`maxDim = 1280`, even dimensions, `alpha: false`, `4.5 Mbps`)** while keeping full native resolution for static PNG/JPG/WebP photos.
3. **Use `captureStream(0)` + explicit `videoTrack.requestFrame()`** (falling back to `captureStream(30)` when unsupported), driven by a 30 FPS throttled `rAF` loop plus a `50 ms` heartbeat timer.
4. **Align `PTS = 0` with `t = 0` of the scene:** Call `restartSceneFromBeginning()`, wait 1 `rAF`, paint Frame 0, synchronize `recordingStartedAt = performance.now()` right at `recorder.start(250)` + `requestFrame()`, and perform a short tail flush (`120–150 ms`) + `requestData()` before `recorder.stop()`.
5. **Patch WebM EBML `Duration` in pure JS (`patchWebmDuration`)** when recording `.webm`, and use **real per-frame elapsed timestamps (`delaysCs[]`)** in `encodeAnimatedGif()`.

## Verification
Verified end-to-end in headless Chromium + `ffprobe` across 6 cases:
- `web/sunflower.html` 8 s MP4 → `8.52 s`
- `web/lirio_arana.html` 15 s MP4 → `15.30 s`
- `web/rose_3d.html` Custom 10 s MP4 → `9.82 s`
- `web/cyber_page.html` Free 7 s MP4 (custom exporter) → `7.18 s`
- `web/sunflower.html` 6 s GIF → `6.15 s`
- `web/sunflower.html` 8 s WebM fallback → `8.51 s` (valid EBML `Duration` header)
