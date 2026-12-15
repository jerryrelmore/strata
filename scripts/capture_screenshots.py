#!/usr/bin/env python3
"""Capture real Strata widgets using only the repository's synthetic demo collection.

Run on a graphical Linux desktop or under Xvfb. No museum data is accessed.
"""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUTPUT = ROOT / 'docs' / 'screenshots'
START = '<!-- strata-screenshots:start -->'
END = '<!-- strata-screenshots:end -->'
GALLERY = """## Screenshots

Actual Strata application captures, rendered on Ubuntu with the bundled synthetic
calibration images. These are not design mockups or genuine archaeological photographs.
The interface may vary slightly on Windows and macOS.

### Main menu

![Strata main menu with slideshow, browsing and settings controls](docs/screenshots/home.png)

### Collection browser

![Strata collection browser with thumbnails, search, image and metadata caption](docs/screenshots/browser.png)

### Full-screen exhibition

![Strata presentation showing an image and its embedded description](docs/screenshots/presentation.png)

<details>
<summary>Exhibition settings and About Strata</summary>

### Settings

![Strata settings with configurable image directories and metadata caption sources](docs/screenshots/settings.png)

### About Strata

![Strata About dialog with Deep Time Software branding and GPL license information](docs/screenshots/about.png)

</details>

[Regenerate screenshots](.github/workflows/screenshots.yml) using the actual Qt interface.
"""

def capture():
    # Isolate caches, configuration, logs and playback history from the user's account.
    with tempfile.TemporaryDirectory(prefix='strata-screenshots-') as directory:
        temp = Path(directory)
        for key, folder in [('XDG_DATA_HOME', 'data'), ('XDG_CACHE_HOME', 'cache'), ('XDG_CONFIG_HOME', 'config'), ('XDG_STATE_HOME', 'state')]:
            os.environ[key] = str(temp / folder)
        base = temp / 'exhibit'
        demo = ROOT / 'Collections' / 'DEMO - Synthetic test images'
        if not demo.is_dir():
            raise RuntimeError('Bundled synthetic demo collection is missing')
        shutil.copytree(demo, base / 'Collections' / demo.name)
        (base / 'Branding').mkdir()
        (base / 'Configuration').mkdir()
        (base / 'Configuration' / 'settings.json').write_text(json.dumps({
            'image_dirs': ['Collections'], 'kiosk_mode': 'Off',
            'autostart': False, 'captions': True, 'caption_field': 'Auto',
            'inhibit_sleep': False, 'transition_ms': 0
        }), encoding='utf8')

        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QIcon
        from strata import VERSION, PUBLISHER, paths
        from strata.kiosk_ui import Main
        from strata.ui import Settings
        from strata.about import AboutDialog
        from strata.style import STYLE

        app = QApplication([])
        app.setQuitOnLastWindowClosed(False)
        app.setApplicationName('Strata')
        app.setApplicationDisplayName('Strata — ' + PUBLISHER)
        app.setApplicationVersion(VERSION)
        app.setOrganizationName('Strata')
        app.setStyle('Fusion')
        app.setStyleSheet(STYLE)
        app.setWindowIcon(QIcon(str(paths.asset('strata.png'))))
        paths.set_root(base)
        win = Main()

        def settle(seconds=0.2):
            until = time.monotonic() + seconds
            while time.monotonic() < until:
                app.processEvents()
                time.sleep(0.015)
            app.processEvents()

        def wait_for(predicate, description, timeout=45):
            until = time.monotonic() + timeout
            while time.monotonic() < until:
                app.processEvents()
                if predicate():
                    settle()
                    return
                time.sleep(0.02)
            raise RuntimeError('Timed out waiting for ' + description)

        def save(widget, filename):
            settle()
            pixmap = widget.grab()
            if pixmap.isNull() or not pixmap.save(str(OUTPUT / filename), 'PNG'):
                raise RuntimeError('Could not capture ' + filename)
            print(f'{filename}: {pixmap.width()} x {pixmap.height()}', flush=True)

        OUTPUT.mkdir(parents=True, exist_ok=True)
        try:
            win.resize(1440, 900)
            win.show()
            wait_for(lambda: not win.scanning and bool(win.filtered)
                     and not win.current_image.isNull() and bool(win.current_caption),
                     'indexed demo and decoded captioned image')
            win.go_home()
            save(win, 'home.png')

            win.go_browse()
            wait_for(lambda: win.gallery.count() > 0 and all(
                not win.gallery.item(i).icon().isNull() for i in range(win.gallery.count())),
                'collection thumbnails')
            save(win, 'browser.png')

            win.open_projection()
            wait_for(lambda: win.projection.isVisible(), 'presentation window')
            win.projection.hide_timer.stop()
            win.projection.hide_controls()
            save(win.projection, 'presentation.png')
            win.end_projection()

            settings = Settings(win, win.settings, win.base)
            settings.resize(940, 900)
            settings.show()
            save(settings, 'settings.png')
            settings.reject()

            about = AboutDialog(win)
            about.show()
            save(about, 'about.png')
            about.reject()
        finally:
            win.close()
            for pool in (win.pool, win.thumbs, win.scan_pool):
                pool.waitForDone(10000)
            app.processEvents()
            app.quit()

def update_readme():
    path = ROOT / 'README.md'
    text = path.read_text(encoding='utf8')
    if text.count(START) != 1 or text.count(END) != 1:
        raise RuntimeError('README screenshot markers missing or ambiguous')
    before, rest = text.split(START, 1)
    _, after = rest.split(END, 1)
    path.write_text(before + START + '\n' + GALLERY + END + after, encoding='utf8')

if __name__ == '__main__':
    capture()
    update_readme()
