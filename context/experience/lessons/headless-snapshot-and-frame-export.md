# Lesson: Headless Visual Verification & Deterministic Frame Export

## Context
Interactive PyQt6 scenes normally open a desktop GUI window, which blocks automated regression checks or verification in headless/terminal sessions.

## Built-In Verification Hooks
The codebase already provides three non-interactive verification paths that work with `QT_QPA_PLATFORM=offscreen`:

1. **Standard PyQt6 scenes (`python/carta.py`, `python/corazon.py`, `python/corazon_mariposas.py`, `python/gatito.py`, `python/peces_koi.py`, `python/vela.py`):**
   ```bash
   QT_QPA_PLATFORM=offscreen LOVE_SNAPSHOT=4.0:/tmp/scene_snap.png .venv/bin/python python/carta.py
   ```
   Parses `<seconds>:<output_path>`, renders that exact timestamp into an offscreen `QImage`, saves PNG, and exits cleanly.

2. **Bloom botanical engine (`python/bloom.py` + `python/sunflower.py`):**
   ```bash
   QT_QPA_PLATFORM=offscreen BLOOM_EXPORT_FRAMES=1 .venv/bin/python python/sunflower.py
   ```
   Triggers the frame-export branch in `python/bloom.py` without needing manual GUI interaction.

3. **3D Particle Rose (`python/rose_3d.py`):**
   ```bash
   .venv/bin/python python/rose_3d.py --save /tmp/test_rose.mp4 --duration 2 --size 450x800 --headless
   ```
   Renders frames directly to MP4 without opening a Qt window.

## Rule for New Scenes
Whenever adding a new PyQt6 scene under `python/`, always implement the `LOVE_SNAPSHOT=<t>:<out.png>` hook in `main()` so every scene stays headlessly verifiable.
