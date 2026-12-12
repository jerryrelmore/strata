# Third-party components and source

Strata uses Python (PSF license), PySide6 Essentials and shiboken6 (Qt for
Python, LGPL-3.0/GPL-3.0 or commercial), Qt (module-specific licenses), Pillow
(HPND and bundled library licenses), and PyInstaller (GPL-2.0 with bootloader
exception and other file-specific licenses). The build copies available
installed distribution license files and records exact versions. These
records are an inventory, not a complete audit of all embedded native code.

Upstream source locations:
- Python: https://www.python.org/downloads/source/
- Qt for Python: https://download.qt.io/official_releases/QtForPython/
- Qt: https://download.qt.io/official_releases/qt/
- Pillow: https://github.com/python-pillow/Pillow/releases
- PyInstaller: https://github.com/pyinstaller/pyinstaller/releases

Before public binary redistribution, audit the actual bundled Qt plugins,
Pillow codecs, Python runtime and bootloader; retain their complete notices,
provide exact corresponding source (including relevant build scripts and
modifications), and satisfy all applicable GPL/LGPL obligations. A link to
an upstream homepage or a dependency inventory alone is not sufficient.
Do not publish a draft release until these requirements are satisfied.
Users must be permitted to modify and rebuild the application.
