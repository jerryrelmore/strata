STYLE = '''
QWidget { background-color: #141313; color: #f3ebdd; font-family: "DejaVu Sans"; font-size: 15px; }
QMainWindow, QDialog { background: #141313; }
QLabel { background: transparent; }
QPushButton { background: #272421; border: 1px solid #655747; border-radius: 8px; padding: 11px 17px; font-weight: 600; min-height: 24px; }
QPushButton:hover { background: #3c3428; border: 1px solid #d5ab6e; }
QPushButton:pressed, QPushButton:checked { background: #514027; border: 1px solid #e0b36e; }
QPushButton:focus { border: 2px solid #e0b36e; }
QPushButton:disabled { color: #827b71; background: #201e1c; border-color: #393531; }
QPushButton#primary { background: #795629; color: #fff7e8; border: 1px solid #e5b46c; }
QPushButton#primary:hover { background: #98703a; }
QPushButton#menu { font-size: 23px; min-height: 50px; text-align: left; padding-left: 32px; }
QPushButton#menuPrimary { font-size: 23px; min-height: 50px; text-align: left; padding-left: 32px; background: #795629; border: 2px solid #e5b46c; }
QPushButton#menuPrimary:hover { background: #98703a; }
QLineEdit,QComboBox,QSpinBox { background: #242220; border: 1px solid #655747; border-radius: 6px; padding: 9px; selection-background-color: #795629; }
QComboBox QAbstractItemView { background: #242220; selection-background-color: #795629; }
QListView { background: #191817; border: 1px solid #39332d; border-radius: 6px; outline: 0; }
QListView::item:selected { background: #624923; color: white; }
QListView::item:hover { background: #393027; }
QScrollBar:vertical { background: #201e1b; width: 12px; }
QScrollBar::handle:vertical { background: #75634d; min-height: 28px; border-radius: 5px; }
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical { height: 0; }
QCheckBox { spacing: 10px; }
QCheckBox::indicator { width: 20px; height: 20px; }
QToolTip { background: #272421; color: white; border: 1px solid #b38b53; }
QMessageBox QLabel { min-width: 300px; }
'''
