# Web MediaRecorder Duration Truncation & Broken Fragmented MP4 Headers

## Context
The shared exporter in `web/shared/scene-ui.js` records browser Canvas scenes to `.mp4`/`.webm` via `MediaRecorder` (`8 s`, `15 s`, custom `3–120 s`, and free recording) and to looping `.gif` via pure-JS GIF89a/LZW encoding, both directly and embedded inside `love_offline.html`.

## Problem
Two distinct layers caused exported videos to appear truncated despite the on-screen countdown finishing the full `8 s` / `15 s` / custom duration:
1. **Detached-canvas frame drops:** Recording from an off-DOM or GPU-occluded `<canvas>` caused Blink/Chromium to stall `captureStream()` commits and drop 25–50% of frames.
2. **Fragmented MP4 (`fMP4`) header truncation in real players (`recorder.start(250)`):** Passing a `timeslice` (`250 ms`) forced Chromium's `Mp4MuxerDelegate` into streaming fMP4 mode, emitting `ftyp + moov` as soon as fragment #1 finished (~3.8–4.0 s) with:
   - `mvhd.duration = 0`
   - `tkhd.duration ≈ 3781–4067 ms` (**first fragment only**, regardless of whether `8 s`, `15 s`, or `30 s` was recorded)
   - `mdhd.duration ≈ 3781–4067` at `timescale = 30000` (`0.13 s` — Chromium bug writing milliseconds into a 30 kHz `mdhd` box)
   - No `mehd` and no `mfra` index at EOF.
   - `ffprobe` still scanned all `moof` boxes and masked the bug, whereas real players (`gst-discoverer-1.0` / KDE / Android Gallery / WhatsApp / VLC / QuickTime) read `mvhd=0` / `tkhd=~3.9 s` and cut every video off around **4 seconds**.
3. **Additional lifecycle edge cases:** Starting `recordingStartedAt` before `recorder.onstart` subtracted encoder warmup time; mixing `rAF` timestamps with `performance.now()` risked clock-origin skew inside `srcdoc` iframes; `z-index:-1; contain:strict` could be GPU-occluded behind fullscreen canvases; revoking Blob URLs after `2.5 s` risked aborting slower saves.
4. **WebM & GIF timing:** Chromium `WebM` omitted EBML `Duration` (`ffprobe` reported `N/A`), and fixed GIF frame delays shortened playback when scenes ran under 12 FPS.

## Durable Solution (`web/shared/scene-ui.js` & `scripts/build_portable.py`)
1. **Call `recorder.start()` without `timeslice` and without premature `recorder.requestData()` before `stop()`:** Prevents Chromium from emitting a premature `moov` header truncated to the first ~4 s fragment.
2. **Remux fragmented MP4 → standard progressive faststart MP4 (`remuxFragmentedMp4ToFlat(blob, expectedDurationMs)`):** Pure zero-dependency JS ISO-BMFF remuxer converts Chromium's `ftyp + moov + moof[] + mdat[] + mfra` into a single-`mdat` flat MP4 (`ftyp` + `moov` with exact `mvhd`, `tkhd`, `mdhd` scaled to `mdhd.timescale`, `stts`, optional `ctts`, `stss` keyframe index, `stsc`, `stsz`, `stco` + `mdat`). If a mobile hardware encoder (`MediaCodec`) stamped fixed-FPS ticks on fewer rendered frames (e.g. compressing an 8 s recording into ~5 s fast-forward), `remuxFragmentedMp4ToFlat` proportionally rescales `stts` sample durations to match `expectedDurationMs` at 1.0× real speed. Already-flat MP4s (e.g. Safari) pass through untouched, and any unexpected multi-track structure safely falls back to the original blob.
3. **Mount `recCanvas` above the scene canvas (`1×1 px`, `opacity: 0.004`, `z-index: 2147483000`, `pointer-events: none`):** Invisible to the user yet immune to GPU occlusion culling, paired with `captureStream(0)` + explicit `videoTrack.requestFrame()` at 30 FPS with adaptive mobile encoding budget (`960 px` / `2.8 Mbps` + `220 ms` tail flush + `160 ms` stop settle on phones; `1280 px` / `4.5 Mbps` on desktop, even dimensions, `alpha: false`).
4. **Synchronize recording clock in `recorder.onstart` using `performance.now()` everywhere:** Eliminates encoder-warmup loss and `rAF`/`srcdoc` clock-origin mismatches, with a `120–150 ms` tail flush + `90 ms` final frame encode margin before `recorder.stop()`.
5. **Keep Blob URLs alive for `60 s`** in both `web/shared/scene-ui.js` (`deliverBlob`) and `scripts/build_portable.py` (`triggerRawBlobDownload`).
6. **Preserve WebM EBML `Duration` patching (`patchWebmDuration`)** and **real per-frame timestamps (`delaysCs[]`)** in `encodeAnimatedGif()`.
7. **WhatsApp-ready MP4-only export with automatic audio detection, 0.5 s chunk interleaving & direct AAC-LC (`mp4a.40.2`) injection (`web/shared/scene-ui.js`, `web/snowman_code.html`, `web/assets/snowman_original.m4a`):**
   - Removed WebM entirely from format selection, UI labels, and muxing (`patchWebmDuration` deleted); all video recordings export exclusively as **`.mp4`** (`video/mp4`).
   - **Why WhatsApp muted videos that played fine in Android Gallery & Telegram:** Two causes: (1) Linux Chromium lacks an AAC encoder and emits `Opus` inside MP4 — Gallery/Telegram (ExoPlayer/FFmpeg) decode Opus-in-MP4, while WhatsApp's strict transcoder drops any non-AAC audio track; (2) writing all video in 1 giant chunk before 1 giant audio chunk at EOF (zero interleaving) can cause mobile streaming transcoders to drop the second track.
   - **Durable fix:**
     - Generated `web/assets/snowman_original.m4a` (44.1 kHz stereo `aac` LC `mp4a.40.2`, 128 kbps) and embedded it in `web/assets/snowman_audio_data.js`. Always pass `.slice(0)` to `decodeAudioData()` so Chromium never detaches the raw `.m4a` `Uint8Array`.
     - Added `extractAacTrackFromMp4(mp4Bytes, startSec, durationSec)` and `customExporter.getAacAudioSource()` (used for the original track and any user-uploaded `.m4a`/`.mp4` track) so `remuxFragmentedMp4ToFlat()` injects true AAC-LC (`mp4a.40.2`) frames clipped to `[trimStartSec, trimStartSec + videoDurSec]` — replacing Opus/re-encoded audio with zero quality loss across Linux, Android, iOS, Windows, and macOS.
     - Extended `remuxFragmentedMp4ToFlat()` to group samples into **0.5 s interleaved chunks** sorted chronologically in `mdat`, emit run-length `stsc` + multi-entry `stco`, assign sequential `track_ID`s (`1, 2, ...`) in `tkhd`, and update `mvhd.next_track_ID`. Verified with `ffprobe` + `ffmpeg -v error -f null -` + `volumedetect` (`h264 High avc1` + `aac LC mp4a 44100 Hz stereo`, 30+30 interleaved chunks, 0 decode errors, `-10.2 dB` RMS).
   - Never call `.clone()` on a `MediaStreamAudioDestinationNode` track in Chromium (produces silent audio); create a fresh `createMediaStreamDestination()` per recording with an inaudible `1e-5` keep-alive oscillator and disconnect it in `cleanup()`.
   - Keep `recCanvas.captureStream(0)` + explicit `videoTrack.requestFrame()` even when muxing audio (switching to passive `captureStream(30)` on a `2×2 px` `opacity: 0.01` canvas produces black video with working audio in Chromium).
   - When the user stops a timed recording early (`stoppedManually === true`), set `expectedDurMs = finalDurMs` instead of `Math.max(targetMs, finalDurMs)` so headers never stretch/loop the clip to the original target duration.
8. **Deterministic `t = 0` restart across all 22 scenes (`web/shared/scene-ui.js`, `web/snowman_code.html`, `web/rose_3d.html`):**
   - `restartSceneFromBeginning(opts)` blurs `document.activeElement` first (prevents the custom-duration `<input>` from swallowing synthetic `R` shortcuts), invokes `customExporter.restart(opts)`, or falls back to `#btn-replay` / `#btnRestart` / `#btnReplayDrawer` or `KeyR`.
   - Both `startVideoRecording()` and `startGifRecording()` wait **2 animation frames (`waitAnimationFrames(2, ...)`)** after restarting so each scene's own `rAF` loop paints genuine Frame 0 (`t = 0`) onto its canvas before `paintRecCanvas()` or `captureOneFrame()` copies it.
   - In `web/snowman_code.html`, `restart(false)` calls `stopAudioPlayback()` so an already-playing audio clock can never overwrite `elapsed = 0` during Video pre-roll or GIF capture, `loadOriginalTrack()` triggers `tryAutoplayOnEntry()` non-blocking (fire-and-forget) so blocked autoplay never hangs decoding, `prepareAudioForRecording()` is guarded by `Promise.race` timeouts (1.8–3.0 s) on both scene and `scene-ui.js` sides, and `onRecordingEnd()` clears `isRecordingMode` when recording finishes.
   - In `web/rose_3d.html`, `restart()` sets `dirty = true` and immediately calls `renderFrame(0)`.
   - In `buildStandaloneHtml()` (`file://` fallback), strip `.love-menu-trigger`, `.love-modal-backdrop`, and `.love-export-menu` so offline exported HTML files always boot cleanly from `t = 0`.

## Verification
Verified end-to-end in headless Chromium + `ffprobe` + **`gst-discoverer-1.0`** + **`ffmpeg -v error -f null -`** + MP4 atom parser + HTML5 `<video>` end-seek across 6 cases:
- `web/sunflower.html` 8 s MP4 → `ffprobe: 8.385 s`, `gst-discoverer: 0:00:08.385` (was `3.779 s`), flat `ftyp/moov/mdat` (`moof: 0`, `mvhd/tkhd/mdhd = 8.385 s`), `ffmpeg` errors: `NONE`, `<video>` seek OK
- `web/loto.html` 15 s MP4 → `ffprobe: 15.365 s`, `gst-discoverer: 0:00:15.365` (was `3.986 s` + 50 DTS warnings), flat `ftyp/moov/mdat` (`moof: 0`, `mvhd/tkhd/mdhd = 15.365 s`), `ffmpeg` errors: `NONE`, `<video>` seek OK
- `web/neo_galaxia.html` Custom 10 s MP4 → `ffprobe: 10.372 s`, `gst-discoverer: 0:00:10.372`, flat `ftyp/moov/mdat` (`moof: 0`), `ffmpeg` errors: `NONE`, `<video>` seek OK
- `web/cyber_page.html` Free 6 s MP4 (custom exporter) → `ffprobe: 5.840 s`, `gst-discoverer: 0:00:05.840`, flat `ftyp/moov/mdat` (`moof: 0`), `ffmpeg` errors: `NONE`, `<video>` seek OK
- `web/sunflower.html` 8 s WebM fallback → `ffprobe: 8.217 s`, `gst-discoverer: 0:00:08.217`, `ffmpeg` errors: `NONE`, `<video>` seek OK
- `love_offline.html` (`srcdoc` iframe) 8 s MP4 → `ffprobe: 8.302 s`, `gst-discoverer: 0:00:08.302`, flat `ftyp/moov/mdat` (`moof: 0`), `ffmpeg` errors: `NONE`
