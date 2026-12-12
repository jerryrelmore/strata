"""Kiosk-enabled main window. Application-level lock, not an OS security boundary."""
import logging, time
from logging.handlers import RotatingFileHandler
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import QEvent,QTimer,QStandardPaths,Qt
from PySide6.QtGui import QShortcut,QKeySequence,QGuiApplication,QImage
from PySide6.QtWidgets import QApplication,QInputDialog,QLineEdit,QMessageBox,QDialog
from .ui import Main as BaseMain, button
from . import config, exhibitions, kiosk
from .power import Inhibitor

class Main(BaseMain):
    def __init__(self):
        self.locked=False;self.admin_override=False;self.slot_key=object();self.last_input=time.monotonic();self.last_unlock=0.;self.manual_pause=False;self.recovery_used=False;self.closed_hours=False;self.kiosk_started=False;self.fail_retry=0.;self.state={};self.inhibitor=Inhibitor();self.inhibit_active=False
        super().__init__()
        # Isolate recovery between different USB installations, not per application version.
        import hashlib
        key=hashlib.sha256(str(self.base).encode()).hexdigest()[:16]
        self.local_dir=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))/key;self.state_file=self.local_dir/'playback.json';self.state=kiosk.load_state(self.state_file)
        self.log=logging.getLogger('strata.kiosk.'+key);self.log.setLevel(logging.INFO)
        try:
            self.local_dir.mkdir(parents=True,exist_ok=True);h=RotatingFileHandler(self.local_dir/'exhibition.log',maxBytes=512000,backupCount=2,encoding='utf8');h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'));self.log.addHandler(h)
        except OSError:pass
        self.tick_timer=QTimer(self);self.tick_timer.setInterval(1000);self.tick_timer.timeout.connect(self.monitor);self.tick_timer.start()
        self.unlock_shortcut=QShortcut(QKeySequence('Ctrl+Shift+U'),self.projection);self.unlock_shortcut.activated.connect(self.unlock)
        self.unlock_main=QShortcut(QKeySequence('Ctrl+Shift+U'),self);self.unlock_main.activated.connect(self.unlock)
        self.projection.admin_button=button('Staff unlock',self.unlock);self.projection.bar.layout().addWidget(self.projection.admin_button);self.projection.admin_button.hide()
        self.projection.admin_shortcut=QShortcut(QKeySequence('Ctrl+Shift+K'),self.projection);self.projection.admin_shortcut.activated.connect(self.enter_kiosk)
        self.browser.layout().itemAt(0).layout().addWidget(button('Kiosk',self.enter_kiosk))
        QApplication.instance().aboutToQuit.connect(self.inhibitor.release);QApplication.instance().installEventFilter(self);QGuiApplication.instance().screenRemoved.connect(self.screen_removed);QGuiApplication.instance().screenAdded.connect(self.screen_removed)
    def eventFilter(self,obj,event):
        if getattr(self,'locked',False) and event.type() in (QEvent.Type.MouseButtonPress,QEvent.Type.MouseMove,QEvent.Type.KeyPress,QEvent.Type.TouchBegin,QEvent.Type.Wheel):self.last_input=time.monotonic()
        return super().eventFilter(obj,event)
    def scan_done(self,gen,result,error):
        super().scan_done(gen,result,error)
        if gen!=self.generation:return
        if hasattr(self,'log'):self.log.info('Indexed %s photographs; unreadable=%s',len(self.entries),len(self.raw_entries)-len(self.entries))
        if self.locked:
            self.slot_key=object();self.monitor()
        elif self.settings['kiosk_mode']!='Off' and not self.admin_override:
            QTimer.singleShot(0,self.enter_kiosk)
    def enter_kiosk(self):
        if self.locked or self.scanning:return
        if self.settings['kiosk_mode']=='Off' or not kiosk.valid_hash(self.settings['kiosk_pin']):
            QMessageBox.information(self,'Kiosk setup','Choose Exhibition or Interactive kiosk and set a staff PIN in Settings first.');return
        self.admin_override=False;self.kiosk_playlist=self.settings.get('active_playlist','');self.locked=True;self.kiosk_started=True;self.slot_key=object();self.closed_hours=False;self.manual_pause=False;self.last_input=time.monotonic();self.search.clear();self.projection.admin_button.show();self.show_kiosk_window();self.hide();self.log.info('Kiosk entered: %s',self.settings['kiosk_mode']);self.monitor()
    def show_kiosk_window(self):
        screens=QGuiApplication.screens();n=self.settings['display'];screen=screens[n-1] if 0<n<=len(screens) else QGuiApplication.primaryScreen()
        if screen is None:return
        self.projection.winId();self.projection.windowHandle().setScreen(screen);self.projection.setGeometry(screen.geometry());self.projection.showFullScreen();self.projection.raise_();self.projection.activateWindow();self.projection.reveal()
        if self.settings['inhibit_sleep'] and not self.inhibit_active:self.inhibitor.acquire(self.projection);self.inhibit_active=True
    def select_playlist(self,name):
        self.combo.blockSignals(True);self.combo.setCurrentIndex(0)
        if name:
            for i in range(self.combo.count()):
                data=self.combo.itemData(i)
                if isinstance(data,(tuple,list)) and tuple(data)==('playlist',name):self.combo.setCurrentIndex(i);break
            else:self.combo.blockSignals(False);return False
        self.combo.blockSignals(False);self.apply_filter();return True
    def activate_slot(self,key,name):
        self.slot_key=key;self.closed_hours=False;self.manual_pause=False;self.failed.clear();self.stop()
        if not self.select_playlist(name) or not self.filtered:
            self.blank('Exhibition unavailable · Please contact museum staff');self.fail_retry=time.monotonic()+60;return
        i=0
        if self.settings['resume'] and not self.recovery_used:i=kiosk.recovery_index(self.filtered,self.base,self.state,name)
        self.recovery_used=True;self.fail_retry=0.;self.select(i);self.start();self.log.info('Exhibition activated: %s',name or 'all photographs')
    def blank(self,message):
        self.stop();self.selection_generation+=1;self.closed_hours=True;self.current_image=QImage();self.current_caption='';self.projection.canvas.show_image(QImage(),'',False);self.projection.canvas.status(message);self.projection.hide_controls()
    def monitor(self):
        if not self.locked or self.scanning:return
        if not self.projection.isVisible():self.show_kiosk_window()
        if self.settings['scheduled']:
            slot=kiosk.active_slot(kiosk.parse_schedule(self.settings['schedule']),datetime.now())
            if slot is None:
                if self.slot_key is not None:self.slot_key=None;self.blank('Exhibition closed · Please visit during opening hours');self.log.info('Outside scheduled opening hours')
                return
            key=slot;name=slot[2]
        else:key=('unscheduled',);name=getattr(self,'kiosk_playlist',self.settings.get('active_playlist',''))
        if self.slot_key!=key:
            self.kiosk_playlist=name;self.activate_slot(key,name)
        elif self.closed_hours:
            if time.monotonic()>=self.fail_retry:self.refresh()
            return
        if not self.playing and self.filtered and not self.closed_hours:
            if self.manual_pause and time.monotonic()-self.last_input>=self.settings['idle_seconds']:
                self.manual_pause=False;self.start();self.log.info('Resumed after inactivity')
            elif not self.manual_pause and time.monotonic()>=self.fail_retry:
                if all(e.path in self.failed for e in self.filtered):self.blank('Exhibition temporarily unavailable');self.fail_retry=time.monotonic()+60
                else:self.start()
    def refresh(self):
        if getattr(self,'locked',False):self.slot_key=object();self.fail_retry=time.monotonic()+60
        super().refresh()
    def unlock(self):
        if not self.locked:return
        if time.monotonic()-self.last_unlock<2:return
        self.last_unlock=time.monotonic();pin,ok=QInputDialog.getText(self.projection,'Staff access','Enter staff PIN:',QLineEdit.EchoMode.Password)
        if not ok:return
        if not kiosk.verify_pin(pin,self.settings['kiosk_pin']):QMessageBox.warning(self.projection,'Access denied','Incorrect PIN.');return
        self.locked=False;self.admin_override=True;self.closed_hours=False;self.manual_pause=False;self.stop();self.show();self.projection.hide();self.projection.admin_button.hide();self.inhibitor.release();self.inhibit_active=False;self.activateWindow();self.log.info('Staff unlocked kiosk')
    def end_projection(self):
        if self.locked:return
        super().end_projection();self.inhibitor.release();self.inhibit_active=False
    def open_projection(self):
        super().open_projection()
        if self.projection.isVisible() and self.settings['inhibit_sleep'] and not self.inhibit_active:self.inhibitor.acquire(self.projection);self.inhibit_active=True
    def step(self,delta,automatic=False):
        if self.locked and not automatic:
            if self.closed_hours or self.settings['kiosk_mode']!='Interactive':return
            self.stop();self.manual_pause=True;self.last_input=time.monotonic()
        super().step(delta,automatic)
    def toggle(self):
        if self.locked:
            if self.closed_hours or self.settings['kiosk_mode']!='Interactive':return
            self.manual_pause=self.playing;self.last_input=time.monotonic()
        super().toggle()
    def manual_select(self,i):
        if self.locked:
            if self.closed_hours or self.settings['kiosk_mode']!='Interactive':return
            self.stop();self.manual_pause=True;self.last_input=time.monotonic()
        self.select(i)
    def toggle_caption(self):
        if not self.locked:super().toggle_caption()
    def caption_size(self,delta):
        if not self.locked:super().caption_size(delta)
    def image_done(self,key,img,error):
        super().image_done(key,img,error)
        if key[0]!=self.selection_generation:return
        if error:
            if hasattr(self,'log'):self.log.warning('Image decode failed: %s',error)
            return
        if self.locked and self.settings['resume'] and 0<=self.index<len(self.filtered):
            state={'playlist':getattr(self,'kiosk_playlist',''),'index':self.index,'path':exhibitions.path_ref(self.base,self.filtered[self.index].path)}
            try:kiosk.save_state(self.state_file,state)
            except OSError:pass
    def screen_removed(self,screen):
        if self.locked or self.projection.isVisible():QTimer.singleShot(500,self.relocate)
    def relocate(self):
        if self.locked:self.show_kiosk_window()
        elif self.projection.isVisible():self.open_projection()
    def closeEvent(self,event):
        if self.locked:event.ignore();return
        self.inhibitor.release();self.inhibit_active=False;super().closeEvent(event)
