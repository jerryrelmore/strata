"""Best-effort desktop idle inhibition; never alters persistent OS settings."""
import os, shutil, subprocess, sys
class Inhibitor:
    def __init__(self):self.cookies=[];self.process=None;self.xid=None;self.windows=False
    def acquire(self,window):
        self.release()
        if sys.platform == 'win32':
            try:
                import ctypes
                self.windows=bool(ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002))
            except Exception:pass
            return
        if sys.platform == 'darwin':
            try:self.process=subprocess.Popen(['/usr/bin/caffeinate','-di','-w',str(os.getpid())],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except OSError:pass
            return
        try:
            from PySide6.QtDBus import QDBusConnection,QDBusInterface,QDBusMessage
            from PySide6.QtGui import QGuiApplication
            from PySide6.QtCore import QMetaType
            bus=QDBusConnection.sessionBus()
            # Use the two-string freedesktop API, which avoids unsigned DBus arg conversion.
            for service,path,interface in [('org.freedesktop.ScreenSaver','/ScreenSaver','org.freedesktop.ScreenSaver'),('org.freedesktop.ScreenSaver','/org/freedesktop/ScreenSaver','org.freedesktop.ScreenSaver')]:
                iface=QDBusInterface(service,path,interface,bus)
                if iface.isValid():
                    reply=iface.call('Inhibit','Strata','Museum exhibition running')
                    if reply.type()==QDBusMessage.MessageType.ReplyMessage and reply.arguments():self.cookies.append((iface,reply.arguments()[0]));break
        except Exception:pass
        try:
            from PySide6.QtGui import QGuiApplication
            if QGuiApplication.platformName()=='xcb' and shutil.which('xdg-screensaver'):
                xid=str(int(window.winId()));r=subprocess.run(['xdg-screensaver','suspend',xid],timeout=3,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                if r.returncode==0:self.xid=xid
        except Exception:pass
        if shutil.which('systemd-inhibit'):
            try:self.process=subprocess.Popen(['systemd-inhibit','--what=idle:sleep','--mode=block','--who=Strata','--why=Museum exhibition','cat'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except OSError:pass
    def release(self):
        if self.windows:
            try:
                import ctypes
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
            except Exception:pass
            self.windows=False
        if sys.platform == 'darwin' and self.process:
            try:self.process.terminate();self.process.wait(timeout=2)
            except (OSError,subprocess.TimeoutExpired):pass
            self.process=None
        for iface,cookie in self.cookies:
            try:iface.call('UnInhibit',cookie)
            except Exception:pass
        self.cookies=[]
        if self.xid:
            try:subprocess.run(['xdg-screensaver','resume',self.xid],timeout=3,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except Exception:pass
            self.xid=None
        if self.process:
            try:
                self.process.stdin.close();self.process.wait(timeout=1)
            except Exception:
                try:self.process.terminate()
                except OSError:pass
            self.process=None
