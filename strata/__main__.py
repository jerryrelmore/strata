import argparse
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from PySide6.QtGui import QIcon
from PySide6.QtCore import QTimer
from . import paths, VERSION, PUBLISHER
from .kiosk_ui import Main
from .style import STYLE

def main():
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument('--data-dir', type=Path)
    parser.add_argument('--smoke-test', type=Path)
    args, qt_args=parser.parse_known_args(sys.argv[1:])
    if sys.platform=='win32':
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Strata.ExhibitionViewer')
        except Exception:pass
    app=QApplication([sys.argv[0], *qt_args]); app.setApplicationDisplayName('Strata — '+PUBLISHER); app.setApplicationName('Strata'); app.setApplicationVersion(VERSION); app.setOrganizationName('Strata'); app.setStyle('Fusion'); app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(str(paths.asset('strata.png'))))
    if args.data_dir is not None:
        if not args.data_dir.is_dir():
            QMessageBox.critical(None,'Strata','The selected exhibition directory does not exist.');return 2
        paths.set_root(args.data_dir)
    elif getattr(sys,'frozen',False) and sys.platform=='darwin' and not paths.looks_like_package(paths.base_path()):
        # Finder may translocate unsigned/quarantined apps; never infer the USB from CWD.
        folder=QFileDialog.getExistingDirectory(None,'Choose Strata exhibition folder (contains Collections and Configuration)',str(Path.home()))
        if not folder:return 0
        paths.set_root(folder)
    win=Main(); win.show()
    if args.smoke_test:
        import time
        from .about import AboutDialog
        from PySide6.QtWidgets import QLabel
        about=AboutDialog(win)
        branded=any(PUBLISHER in label.text() for label in about.findChildren(QLabel))
        if not branded or not paths.asset('LICENSE.txt').is_file():return 1
        about.deleteLater()
        deadline=time.monotonic()+45
        def check():
            if not win.scanning and win.filtered and win.current_image.isNull() and win.index<0:win.select(0)
            if not win.scanning and win.filtered and not win.current_image.isNull():
                args.smoke_test.write_text(f'OK: {len(win.entries)} photos; image decoded; icon loaded={not app.windowIcon().isNull()}\n',encoding='utf8');app.exit(0 if not app.windowIcon().isNull() else 1)
            elif time.monotonic()>deadline:app.exit(1)
            else:QTimer.singleShot(100,check)
        QTimer.singleShot(100,check)
    return app.exec()

if __name__=='__main__': sys.exit(main())
