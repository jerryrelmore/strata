from PySide6.QtCore import QObject, Signal, QRunnable
from PySide6.QtGui import QImage
from .catalog import render_image

class Signals(QObject):
    done = Signal(object, object, object)
    progress = Signal(object, int, int)

class Job(QRunnable):
    def __init__(self, key, fn):
        super().__init__(); self.key=key; self.fn=fn; self.signals=Signals()
    def run(self):
        try: result=self.fn(lambda n,t:self.signals.progress.emit(self.key,n,t)); error=None
        except Exception as exc: result=None; error=str(exc)
        self.signals.done.emit(self.key,result,error)

def decode(path, edge):
    im=render_image(path,edge)
    raw=im.tobytes(); w,h=im.size
    return QImage(raw,w,h,w*3,QImage.Format.Format_RGB888).copy()
