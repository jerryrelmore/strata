"""Offline publisher information and license dialog."""
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap, QDesktopServices
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QPlainTextEdit, QDialogButtonBox
from . import VERSION, PUBLISHER, COPYRIGHT, MOTTO, LICENSE_ID, SOURCE_URL, paths

class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('About Strata'); self.setMinimumWidth(570)
        layout=QVBoxLayout(self); layout.setContentsMargins(26,26,26,26); layout.setSpacing(16)
        header=QHBoxLayout(); icon=QLabel(); icon.setPixmap(QPixmap(str(paths.asset('strata.png'))).scaled(94,94,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)); header.addWidget(icon)
        text=QVBoxLayout(); title=QLabel('S T R A T A'); title.setStyleSheet('font-size: 30px; color: #dfbf8a; font-weight: bold;'); text.addWidget(title)
        text.addWidget(QLabel('Archaeological Exhibition Viewer')); text.addWidget(QLabel('Version '+VERSION)); header.addLayout(text,1); layout.addLayout(header)
        for value, style in [('Developed by '+PUBLISHER,'font-size: 18px; color: #dfbf8a; font-weight: bold;'),(MOTTO,'color: #b8a995;'),(COPYRIGHT,''),('Licensed under the GNU General Public License v3.0 or later.',''),('Free and open-source software for museums, archaeological collections, historical societies and educational institutions.','')]:
            label=QLabel(value); label.setTextFormat(Qt.TextFormat.PlainText); label.setWordWrap(True); label.setStyleSheet(style); layout.addWidget(label)
        buttons=QHBoxLayout()
        for text, callback in [('View license',self.show_license),('Source code',lambda: QDesktopServices.openUrl(QUrl(SOURCE_URL))),('Report issue',lambda: QDesktopServices.openUrl(QUrl(SOURCE_URL+'/issues'))),('Close',self.accept)]:
            b=QPushButton(text); b.clicked.connect(callback); buttons.addWidget(b)
        layout.addLayout(buttons)
    def show_license(self):
        dialog=QDialog(self); dialog.setWindowTitle('GNU General Public License v3'); dialog.resize(720,600); layout=QVBoxLayout(dialog)
        text=QPlainTextEdit(); text.setReadOnly(True); text.setPlainText(paths.asset('LICENSE.txt').read_text(encoding='utf8')); layout.addWidget(text)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Close); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons); dialog.exec()
