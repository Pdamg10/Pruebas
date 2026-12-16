# Lesson: Dynamic Song Lyrics & Trim-Window Synchronization in Poema en Código

## Context
`web/snowman_code.html` (and desktop `python/snowman_code.py`) originally hardcoded `REFERENCE_SCRIPT` ("snowman.py" / **Sia — Snowman**) even after the user uploaded a different song (`📁 Cambiar canción` / `O`), and sliding the `15–30 s` trim window only shifted the audio offset without changing the displayed lyrics or synchronizing them to the selected verse/chorus.

## Root Causes
1. `audioFileInput` (`change` handler) updated `state.trackName`, `customBuffer`, and `state.trimStart`, but never replaced `state.filename`, `state.code`, or `activeTimedLines`.
2. `cursorAtTime(t)` only checked `REFERENCE_TIMED_LINES` for the original Snowman clip and fell back to linear character weighting over `state.code` for any custom track, ignoring both real song lyrics and `state.trimStart`.

## Durable Solution & Invariants
1. **3-Tier Zero-Dependency Lyrics Resolution (`web/snowman_code.html`):**
   - **Tier 1 (100% Offline Embedded Audio Tags):** Pure-JS binary parser (`parseEmbeddedAudioMetadata`) extracts `title`, `artist`, `USLT`/`SYLT` (ID3v2.3/v2.4 MP3), `©nam`/`©ART`/`©lyr` (MP4/M4A ISO-BMFF), and `TITLE`/`ARTIST`/`LYRICS` (FLAC & OGG Vorbis/Opus comments).
   - **Tier 2 (Online Synced Lyrics Lookup):** On custom song upload or user search (`🔍 Buscar letra`), queries `https://lrclib.net/api/search` (CORS-enabled, zero API key, 5.5 s timeout), ranking candidates by `syncedLyrics` availability, duration match against `customBuffer.duration`, and artist/title similarity. Also supports manual `.lrc`/`.txt` file upload (`📄 Cargar .LRC / .TXT`) and pasting `[mm:ss.xx]` LRC directly into the editor textarea.
   - **Tier 3 (Instant Clean Fallback):** Immediately replaces "snowman.py" with `<song_slug>.py` on song change so Sia — Snowman never lingers when offline or when a track has a generic filename.
2. **Dynamic Trim-Window Slicing & Hardware-Clock Sync (`syncLyricsToTrimWindow`):**
   - Whenever `trimStart` (waveform click/drag or slider) or `clipDuration` (`15–30 s`) changes, slices `trackLyrics.syncedLines` strictly to `[trimStart, trimStart + clipDuration]` (including any phrase already active right before `trimStart`), formats an ultra-compact header (`# ♪ Artista — Título` max 16/20 chars + `def <slug>():` max 16 chars) capped to `0.04–0.22 s` so the intro never delays the first lyric line, converts phrases into poetic Python code (`🐍 Estilo: Código`) or clean lyrics (`🎤 Estilo: Letra`), and preserves exact clip-relative `[t0, t1]` timestamps locked to the Web Audio hardware clock (`audioCtx.currentTime - audioOriginCtxTime`).
   - For unsynced `plainLines`, maps lines across the full song duration, slices the chosen window, and aligns onset timing to the segment's RMS audio energy.
   - Draws subtle lyric-timestamp markers along the bottom of `#waveCanvas` so users can visually target verses and choruses.
3. **Desktop Parity (`python/snowman_code.py`):**
   - Probes audio metadata/lyrics via `ffprobe` and sibling `.lrc`/`.txt` files (plus `--lyrics` CLI flag and `L` shortcut), shifts `trim_start` via `,` / `.` keys, and dynamically slices/formats `<slug>.py` timed lines for the active window.

## Verification
- Verified in headless Chromium with an embedded-LRC `.m4a` ("Luna Nova - Midnight Melody.m4a"): uploading immediately replaced "snowman.py" → "midnight_melody.py" showing Verse 1 (`0:00 → 0:15`); moving `trimStart` to `20 s` dynamically switched to Chorus (`0:20 → 0:35`); LRCLIB live search ("Coldplay - Yellow") loaded 37 synced lines ("yellow.py"); toggling code/lyrics style and restoring `❄️ Snowman original` worked with 0 runtime errors.
- Verified `python/snowman_code.py` headless snapshots at `--start 0` vs `--start 20` showing distinct synced verses under "midnight_melody.py".
