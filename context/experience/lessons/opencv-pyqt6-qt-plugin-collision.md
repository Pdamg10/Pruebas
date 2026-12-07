# Lesson: OpenCV + PyQt6 `QT_QPA_PLATFORM_PLUGIN_PATH` Collision

## Context
`python/rose_3d.py` combines **OpenCV (`cv2`)** for fast Gaussian bloom / `VideoWriter` MP4 encoding with **PyQt6** for interactive window display.

## Root Cause
When `opencv-python` is imported, its wheel initialization mutates `os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"]` to point at OpenCV's bundled Qt5 platform plugins. If PyQt6 initializes `QApplication` afterward, Qt6 attempts to load incompatible Qt5 plugins and aborts startup.

## Verified Guardrail
Always snapshot and restore `QT_QPA_PLATFORM_PLUGIN_PATH` immediately around `import cv2` (before importing or instantiating PyQt6):

```python
import os

_ORIG_QT_PLUGIN_PATH = os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH")

import cv2

if _ORIG_QT_PLUGIN_PATH is None:
    os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)
else:
    os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = _ORIG_QT_PLUGIN_PATH
```

## Where Applied
- `python/rose_3d.py` (top-level import guard before PyQt6 window setup).
