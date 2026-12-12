import math, random, json, html, re
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QRectF, QSize, QStandardPaths, QElapsedTimer
from PySide6.QtGui import (QPainter, QColor, QFont, QImage, QPixmap, QIcon, QKeySequence, QShortcut, QFontMetrics, QGuiApplication, QPen, QTextDocument)
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton, QStackedWidget, QComboBox, QSpinBox, QCheckBox, QLineEdit, QListWidget, QListWidgetItem, QFileDialog, QDialogButtonBox, QMessageBox, QScrollArea, QSplitter, QSizePolicy, QPlainTextEdit, QInputDialog)
from PySide6.QtCore import QThreadPool
from . import config, exhibitions, kiosk
from .exhibit_ui import PlaylistEditor, AuditDialog
from .catalog import discover_roots
from .metadata import CAPTION_CHOICES, normalize_field
from .worker import Job, decode
from .style import STYLE
from .about import AboutDialog


def button(text, callback, name=None):
    b=QPushButton(text); b.clicked.connect(callback)
    if name: b.setObjectName(name)
    return b

def label(text, size=16, color='#f3ebdd', serif=False):
    l=QLabel(text); l.setTextFormat(Qt.TextFormat.PlainText); l.setStyleSheet(f'font-size:{size}px;color:{color};'+('font-family: "DejaVu Serif";' if serif else '')); return l

class Canvas(QWidget):
    def __init__(self, settings):
        super().__init__(); self.settings=settings; self.img=QImage(); self.previous=QImage(); self.caption=''; self.old_caption=''; self.message=''; self.zoom=1.; self.clock=QElapsedTimer(); self.duration=0
        self.timer=QTimer(self); self.timer.setInterval(16); self.timer.timeout.connect(self.tick)
        self.setMinimumSize(120,100); self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
    def tick(self):
        if self.clock.elapsed()>=self.duration: self.timer.stop(); self.previous=QImage()
        self.update()
    def show_image(self, image, caption, animate=True):
        self.previous=self.img; self.old_caption=self.caption; self.img=image; self.caption=caption; self.message=''; self.zoom=1.
        self.duration=self.settings['transition_ms'] if not self.settings.get('low_performance') and animate and not self.previous.isNull() else 0
        self.clock.start()
        if self.duration: self.timer.start()
        else: self.timer.stop(); self.previous=QImage()
        self.update()
    def status(self, msg): self.message=msg; self.update()
    def caption_box(self, painter, caption):
        if not self.settings['captions'] or not caption: return None
        margin=max(16,self.width()*max(.025,self.settings.get('safe_margin',3)/100)); width=max(40,self.width()-margin*2); pad=max(12,self.width()*.014)
        size=max(13,round(self.settings['caption_size']*self.width()/1200)); size=min(size,90)
        flag=Qt.TextFlag.TextWordWrap.value|Qt.AlignmentFlag.AlignLeft.value
        styles=self.settings.get('caption_line_styles','').splitlines()
        if any(x.strip() for x in styles):
            doc=QTextDocument(); doc.setDocumentMargin(0)
            while True:
                fragments=[]
                for i,line in enumerate(caption.splitlines()):
                    parts=styles[i].split() if i<len(styles) else []
                    relative=int(parts[0]) if parts and parts[0].isdigit() else 100
                    color=parts[1] if len(parts)>1 and re.fullmatch(r'#[0-9a-fA-F]{6}',parts[1]) else '#fff8ec'
                    px=max(11,min(100,round(size*max(50,min(200,relative))/100)))
                    fragments.append(f'<div style="font-size:{px}px;color:{color};font-family:DejaVu Sans">{html.escape(line)}</div>')
                doc.setHtml(''.join(fragments));doc.setTextWidth(max(20,width-2*pad-8));h=doc.size().height()+2*pad
                if h<=self.height()*.48 or size<=13:break
                size-=1
            top=margin if self.settings['caption_position']=='Top' else max(margin,self.height()-h-margin)
            return QRectF(margin,top,width,min(h,self.height()-2*margin)),doc,pad,flag
        while True:
            f=QFont('DejaVu Sans'); f.setPixelSize(size); painter.setFont(f)
            bounds=painter.fontMetrics().boundingRect(0,0,int(max(20,width-2*pad-8)),100000,int(flag),caption)
            h=bounds.height()+2*pad
            if h<=self.height()*.48 or size<=13: break
            size-=1
        top=margin if self.settings['caption_position']=='Top' else max(margin,self.height()-h-margin)
        h=min(h,self.height()-2*margin)
        return QRectF(margin,top,width,h),f,pad,flag
    def layer(self,p,im,caption,alpha):
        p.save(); p.setOpacity(alpha); p.fillRect(self.rect(),QColor('#080808'))
        box=self.caption_box(p,caption)
        available=QRectF(self.rect()); inset=min(self.width(),self.height())*self.settings.get('safe_margin',3)/100; available.adjust(inset,inset,-inset,-inset)
        if box and self.settings['caption_position']=='Below image': available.setBottom(box[0].top()-8)
        if not im.isNull():
            scale=min(available.width()/im.width(),available.height()/im.height())*self.zoom
            w,h=im.width()*scale,im.height()*scale
            r=QRectF(available.center().x()-w/2,available.center().y()-h/2,w,h)
            p.save(); p.setClipRect(available); p.drawImage(r,im); p.restore()
        if box:
            r,f,pad,flag=box; p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(10,9,8,round(255*self.settings['caption_opacity']/100))); p.drawRoundedRect(r,8,8)
            p.fillRect(QRectF(r.left()+pad/2,r.top()+pad,4,max(0,r.height()-2*pad)),QColor('#d3ab72'))
            p.setPen(QColor('#fff8ec')); p.save(); p.setClipRect(r)
            if isinstance(f,QTextDocument):
                p.translate(r.left()+pad+8,r.top()+pad); f.drawContents(p,QRectF(0,0,r.width()-2*pad-8,r.height()-2*pad))
            else:
                p.setFont(f); p.drawText(r.adjusted(pad+8,pad,-pad,-pad),int(flag),caption)
            p.restore()
        p.restore()
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); p.fillRect(self.rect(),QColor('#080808'))
        a=min(1.,self.clock.elapsed()/self.duration) if self.duration and self.clock.isValid() and not self.previous.isNull() else 1.
        if a<1: self.layer(p,self.previous,self.old_caption,1.)
        self.layer(p,self.img,self.caption,a)
        if self.message or self.img.isNull():
            f=QFont('DejaVu Sans'); f.setPixelSize(20); p.setFont(f); p.setPen(QColor('#e8d5b8')); p.drawText(self.rect().adjusted(30,20,-30,-20),Qt.AlignmentFlag.AlignCenter.value|Qt.TextFlag.TextWordWrap.value,self.message or 'Select a photograph')
        p.end()

class Settings(QDialog):
    def __init__(self,parent,settings,base):
        super().__init__(parent); self.setWindowTitle('Strata · Settings'); self.resize(760,720); self.settings=settings.copy(); self.base=base; layout=QVBoxLayout(self)
        layout.addWidget(label('Exhibition settings',28,serif=True)); scroll=QScrollArea(); scroll.setWidgetResizable(True); content=QWidget(); form=QFormLayout(content); scroll.setWidget(content); layout.addWidget(scroll,1)
        self.dirs=QListWidget(); self.dirs.setMinimumHeight(120); self.dirs.addItems(settings['image_dirs']); form.addRow('Image directories',self.dirs)
        row=QHBoxLayout(); row.addWidget(button('Add folder…',self.add_dir)); row.addWidget(button('Remove selected',self.remove_dir)); row.addWidget(button('Restore default',self.default_dir)); form.addRow(row)
        hint=label('Folders are scanned recursively. Relative paths stay portable; absolute paths can point to any mounted disk or USB.',13,'#b8a995'); hint.setWordWrap(True); form.addRow(hint)
        self.fields={}
        self.caption_source=QComboBox()
        for title,value in CAPTION_CHOICES: self.caption_source.addItem(title,value)
        self.caption_source.addItem('Custom EXIF field…','Custom')
        index=self.caption_source.findData(settings['caption_field'])
        self.caption_source.setCurrentIndex(index if index>=0 else self.caption_source.count()-1)
        self.custom_caption=QLineEdit(settings['caption_field'] if index<0 else '')
        self.custom_caption.setPlaceholderText('e.g. ImageUniqueID, 37510, or 0x9286')
        form.addRow('Caption metadata field',self.caption_source)
        form.addRow('Custom EXIF field',self.custom_caption)
        self.caption_source.currentIndexChanged.connect(self.update_caption_source)
        self.update_caption_source()
        source_hint=label('Auto preserves the original metadata priority. A specific field uses only that field; missing captions remain blank unless filename fallback is enabled.',13,'#b8a995'); source_hint.setWordWrap(True); form.addRow(source_hint)
        self.template=QPlainTextEdit(settings['caption_template']); self.template.setMaximumHeight(125);self.template.setPlaceholderText('{ImageDescription}\nPhotographer: {Artist}');form.addRow('Multi-field caption template',self.template)
        self.line_styles=QPlainTextEdit(settings['caption_line_styles']);self.line_styles.setMaximumHeight(85);self.line_styles.setPlaceholderText('125 #e0bc84\n100 #fff8ec');form.addRow('Caption line styles (% #RRGGBB)',self.line_styles)
        hint=label('A nonempty template overrides the single field. Lines with all fields absent are omitted. Styles apply to displayed lines (100 = normal text size).',13,'#b8a995');hint.setWordWrap(True);form.addRow(hint)
        for key,title,lo,hi in [('safe_margin','Projector safe margin (%)',0,12),('seconds','Seconds per photograph',1,600),('caption_size','Caption text size',16,72),('caption_opacity','Caption background (%)',0,100),('transition_ms','Crossfade (milliseconds)',0,2000)]:
            w=QSpinBox(); w.setRange(lo,hi); w.setValue(settings[key]); form.addRow(title,w); self.fields[key]=w
        w=QComboBox(); w.addItems(['Bottom','Top','Below image']); w.setCurrentText(settings['caption_position']); form.addRow('Caption position',w); self.fields['caption_position']=w
        w=QComboBox(); w.addItem('Primary display');
        for i,s in enumerate(QGuiApplication.screens()): w.addItem(f'Display {i+1} · {s.name()}')
        w.setCurrentIndex(min(settings['display'],w.count()-1)); form.addRow('Presentation display',w); self.fields['display']=w
        for key,title in [('captions','Show captions'),('shuffle','Shuffle photographs'),('loop','Repeat collection'),('reading_time','Allow extra reading time for long captions'),('filename_fallback','Use filename if caption is missing'),('autostart','Start slideshow on launch')]:
            w=QCheckBox(title); w.setChecked(settings[key]); form.addRow(w); self.fields[key]=w
        for key,title in [('title','Exhibition title'),('subtitle','Subtitle'),('museum','Museum name')]:
            w=QLineEdit(settings[key]); form.addRow(title,w); self.fields[key]=w
        self.kiosk_mode=QComboBox();self.kiosk_mode.addItems(['Off','Exhibition','Interactive']);self.kiosk_mode.setCurrentText(settings['kiosk_mode']);form.addRow('Kiosk mode',self.kiosk_mode)
        self.pin=QLineEdit();self.pin.setEchoMode(QLineEdit.EchoMode.Password);self.pin.setPlaceholderText('Leave blank to retain existing PIN');form.addRow('Set / change staff PIN',self.pin)
        self.idle=QSpinBox();self.idle.setRange(10,3600);self.idle.setValue(settings['idle_seconds']);form.addRow('Idle resume (seconds)',self.idle)
        self.schedule_edit=QPlainTextEdit(settings['schedule']);self.schedule_edit.setPlaceholderText('Mon,Tue,Wed,Thu,Fri 09:00-17:00 | My exhibition\nSat 10:00-15:00 | Weekend exhibition');self.schedule_edit.setMaximumHeight(120);form.addRow('Schedule (one slot per line)',self.schedule_edit)
        hint=label('Use * for every day, comma-separated days otherwise. Blank playlist means all photographs. First matching row wins. Outside scheduled hours the exhibition shows a closed message.',13,'#b8a995');hint.setWordWrap(True);form.addRow(hint)
        for key,title in [('scheduled','Enable schedule in kiosk'),('resume','Resume last displayed slide after restart'),('inhibit_sleep','Request desktop idle/sleep inhibition'),('low_performance','Low-performance mode (smaller images, no crossfade)')]:
            w=QCheckBox(title);w.setChecked(settings[key]);form.addRow(w);self.fields[key]=w
        box=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel); box.accepted.connect(self.accept); box.rejected.connect(self.reject); layout.addWidget(box)
    def update_caption_source(self):
        self.custom_caption.setEnabled(self.caption_source.currentData()=='Custom')
    def chosen_caption_field(self):
        value=self.caption_source.currentData()
        return normalize_field(self.custom_caption.text() if value=='Custom' else value)
    def accept(self):
        try:
            self.chosen_caption_field(); exhibitions.template_fields(self.template.toPlainText()); kiosk.parse_schedule(self.schedule_edit.toPlainText())
            self.new_pin=kiosk.hash_pin(self.pin.text()) if self.pin.text() else self.settings['kiosk_pin']
            if self.kiosk_mode.currentText()!='Off' and not kiosk.valid_hash(self.new_pin):raise ValueError('Set a 4–12 digit staff PIN before enabling kiosk mode.')
            if self.fields['scheduled'].isChecked() and not kiosk.parse_schedule(self.schedule_edit.toPlainText()):raise ValueError('Add at least one opening-hours slot or disable scheduling.')
        except ValueError as exc:
            QMessageBox.warning(self,'Invalid setting',str(exc)); return
        super().accept()
    def add_dir(self):
        path=QFileDialog.getExistingDirectory(self,'Select image directory',str(self.base));
        if path:
            p=Path(path).resolve()
            try: value=str(p.relative_to(self.base)) or '.'
            except ValueError: value=str(p)
            if not any(self.dirs.item(i).text()==value for i in range(self.dirs.count())): self.dirs.addItem(value)
    def remove_dir(self):
        for it in self.dirs.selectedItems(): self.dirs.takeItem(self.dirs.row(it))
    def default_dir(self): self.dirs.clear(); self.dirs.addItem('Collections')
    def values(self):
        result=self.settings.copy(); result['image_dirs']=[self.dirs.item(i).text() for i in range(self.dirs.count())]
        result['kiosk_mode']=self.kiosk_mode.currentText();result['kiosk_pin']=self.new_pin;result['idle_seconds']=self.idle.value();result['schedule']=self.schedule_edit.toPlainText();result['caption_field']=self.chosen_caption_field();result['caption_template']=self.template.toPlainText().strip();result['caption_line_styles']=self.line_styles.toPlainText().strip()
        for k,w in self.fields.items():
            if isinstance(w,QSpinBox): result[k]=w.value()
            elif isinstance(w,QCheckBox): result[k]=w.isChecked()
            elif isinstance(w,QLineEdit): result[k]=w.text()
            elif k=='display': result[k]=w.currentIndex()
            else: result[k]=w.currentText()
        return result

class Projection(QWidget):
    def __init__(self,owner):
        super().__init__(None,Qt.WindowType.Window); self.owner=owner; self.setWindowTitle('Strata presentation'); self.canvas=Canvas(owner.settings)
        self.setStyleSheet('background:#080808;'); self.setMouseTracking(True); self.canvas.setMouseTracking(True)
        layout=QVBoxLayout(self); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0); self.banner=label('',19,'#d3ab72',True); self.banner.setAlignment(Qt.AlignmentFlag.AlignCenter); layout.addWidget(self.banner); layout.addWidget(self.canvas,1)
        self.bar=QWidget(); controls=QHBoxLayout(self.bar); controls.addWidget(button('‹  Previous',lambda: owner.step(-1))); self.play=button('Pause / play',owner.toggle); controls.addWidget(self.play); controls.addWidget(button('Next  ›',lambda: owner.step(1))); controls.addWidget(button('Close presentation',owner.end_projection)); layout.addWidget(self.bar)
        self.hide_timer=QTimer(self); self.hide_timer.setSingleShot(True); self.hide_timer.timeout.connect(self.hide_controls); self.canvas.installEventFilter(self); self.bar.installEventFilter(self)
        for key,fn in [('Left',lambda:owner.step(-1)),('Right',lambda:owner.step(1)),('PageUp',lambda:owner.step(-1)),('PageDown',lambda:owner.step(1)),('Space',owner.toggle),('Escape',owner.end_projection),('F',owner.end_projection),('C',owner.toggle_caption),('Up',lambda:owner.caption_size(2)),('Down',lambda:owner.caption_size(-2)),('Home',lambda:owner.manual_select(0)),('End',lambda:owner.manual_select(len(owner.filtered)-1))]:
            shortcut=QShortcut(QKeySequence(key),self); shortcut.activated.connect(fn)
    def eventFilter(self,obj,event):
        from PySide6.QtCore import QEvent
        if event.type() in (QEvent.Type.MouseMove,QEvent.Type.Enter): self.reveal()
        return super().eventFilter(obj,event)
    def mouseMoveEvent(self,event): self.reveal(); super().mouseMoveEvent(event)
    def reveal(self):
        locked=getattr(self.owner,'locked',False);interactive=self.owner.settings.get('kiosk_mode')=='Interactive' and not getattr(self.owner,'closed_hours',False)
        if locked:
            for w in self.bar.findChildren(QPushButton):w.setVisible(w is getattr(self,'admin_button',None) or (interactive and w.text()!='Close presentation'))
        else:
            for w in self.bar.findChildren(QPushButton):w.setVisible(w is not getattr(self,'admin_button',None))
        self.bar.show(); self.unsetCursor(); self.hide_timer.start(3000)
    def hide_controls(self): self.bar.hide(); self.setCursor(Qt.CursorShape.BlankCursor)
    def closeEvent(self,event):
        if getattr(self.owner,'locked',False):event.ignore();return
        self.owner.end_projection();self.hide_timer.stop();event.accept()

class Main(QMainWindow):
    PAGE=48
    def __init__(self):
        super().__init__(); self.base=config.base_path(); self.settings=config.load(self.base); self.setWindowTitle('Strata · Archaeological Exhibition Viewer'); self.resize(1280,800); self.setMinimumSize(820,540)
        self.exhibitions=exhibitions.read(self.base); self.raw_entries=[]; self.entries=[]; self.filtered=[]; self.index=-1; self.page=0; self.generation=0; self.selection_generation=0; self.playing=False; self.scanning=False; self.current_image=QImage(); self.current_caption=''; self.thumb_generation=0; self.thumb_items={}; self.failed=set(); self.cache={}; self.order=[]
        self.pool=QThreadPool(self); self.pool.setMaxThreadCount(1); self.thumbs=QThreadPool(self); self.thumbs.setMaxThreadCount(1); self.scan_pool=QThreadPool(self); self.scan_pool.setMaxThreadCount(1)
        self.timer=QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(lambda:self.step(1,True)); self.stack=QStackedWidget(); self.setCentralWidget(self.stack); self.home=QWidget(); self.browser=QWidget(); self.stack.addWidget(self.home); self.stack.addWidget(self.browser)
        self.build_home(); self.build_browser(); self.projection=Projection(self); self.refresh_brand(); self.refresh()
        for key,fn in [('Left',lambda:self.step(-1)),('Right',lambda:self.step(1)),('PageUp',lambda:self.step(-1)),('PageDown',lambda:self.step(1)),('Space',self.toggle),('F',self.open_projection),('C',self.toggle_caption),('Up',lambda:self.caption_size(2)),('Down',lambda:self.caption_size(-2)),('Home',lambda:self.select(0)),('End',lambda:self.select(len(self.filtered)-1)),('Escape',self.go_home)]:
            shortcut=QShortcut(QKeySequence(key),self); shortcut.activated.connect(lambda f=fn: f() if self.stack.currentWidget()==self.browser and not isinstance(QApplication.focusWidget(),QLineEdit) else None)
    def build_home(self):
        l=QVBoxLayout(self.home); l.setContentsMargins(60,40,60,35); l.addStretch(1)
        self.logo=QLabel(); self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter); self.logo.hide(); l.addWidget(self.logo)
        self.home_title=label('S T R A T A',58,'#e0bc84',True); self.home_title.setAlignment(Qt.AlignmentFlag.AlignCenter); l.addWidget(self.home_title)
        self.home_sub=label('',20,'#eee1cc'); self.home_sub.setAlignment(Qt.AlignmentFlag.AlignCenter); l.addWidget(self.home_sub); l.addSpacing(32)
        center=QWidget(); center.setMaximumWidth(650); c=QVBoxLayout(center); c.setSpacing(12)
        self.start_btn=button('▶   Start Slideshow',self.start_exhibit,'menuPrimary'); c.addWidget(self.start_btn)
        c.addWidget(button('▦   Browse Collection',self.go_browse,'menu')); c.addWidget(button('▤   Choose Collection',self.choose_collection,'menu')); c.addWidget(button('⚙   Settings',self.open_settings,'menu')); c.addWidget(button('↪   Exit',self.close,'menu')); l.addWidget(center,0,Qt.AlignmentFlag.AlignHCenter); l.addStretch(1)
        self.home_status=label('',14,'#b8a995'); self.home_status.setWordWrap(True); self.home_status.setAlignment(Qt.AlignmentFlag.AlignCenter); l.addWidget(self.home_status); l.addWidget(button('About Strata · Deep Time Software',self.open_about),0,Qt.AlignmentFlag.AlignHCenter)
    def build_browser(self):
        outer=QVBoxLayout(self.browser); outer.setContentsMargins(18,14,18,14); outer.setSpacing(12); nav=QHBoxLayout(); self.brand=label('Strata',26,'#e0bc84',True); nav.addWidget(self.brand); nav.addStretch(); nav.addWidget(button('Home',self.go_home)); nav.addWidget(button('Settings',self.open_settings)); nav.addWidget(button('Refresh folders',self.refresh)); nav.addWidget(button('Exhibitions',self.exhibition_menu)); nav.addWidget(button('About',self.open_about)); outer.addLayout(nav)
        splitter=QSplitter(); outer.addWidget(splitter,1); sidebar=QWidget(); sidebar.setMinimumWidth(260); side=QVBoxLayout(sidebar); side.setContentsMargins(0,0,8,0); side.addWidget(label('Collection',20,serif=True)); self.combo=QComboBox(); self.combo.currentIndexChanged.connect(self.apply_filter); self.combo.currentIndexChanged.connect(self.save_selection); side.addWidget(self.combo); self.search=QLineEdit(); self.search.setPlaceholderText('Search captions or filenames…'); self.search.textChanged.connect(self.apply_filter); side.addWidget(self.search)
        self.gallery=QListWidget(); self.gallery.setViewMode(QListWidget.ViewMode.IconMode); self.gallery.setResizeMode(QListWidget.ResizeMode.Adjust); self.gallery.setMovement(QListWidget.Movement.Static); self.gallery.setIconSize(QSize(104,78)); self.gallery.setGridSize(QSize(123,105)); self.gallery.setWordWrap(True); self.gallery.itemClicked.connect(lambda item:self.select(item.data(Qt.ItemDataRole.UserRole))); side.addWidget(self.gallery,1)
        row=QHBoxLayout(); row.addWidget(button('‹ Page',lambda:self.change_page(-1))); self.page_label=label('',13); row.addWidget(self.page_label,1); row.addWidget(button('Page ›',lambda:self.change_page(1))); side.addLayout(row); splitter.addWidget(sidebar)
        main=QWidget(); right=QVBoxLayout(main); right.setContentsMargins(8,0,0,0); head=QHBoxLayout(); head.addWidget(label('Browse Collection',26,serif=True)); head.addStretch(); self.counter=label('',14,'#d3ab72'); head.addWidget(self.counter); right.addLayout(head)
        self.canvas=Canvas(self.settings); right.addWidget(self.canvas,1); self.caption_info=label('',13,'#b8a995'); self.caption_info.setWordWrap(True); right.addWidget(self.caption_info)
        row=QHBoxLayout(); row.addWidget(button('‹ Previous',lambda:self.step(-1))); self.play_btn=button('▶ Play',self.toggle,'primary'); row.addWidget(self.play_btn); row.addWidget(button('Next ›',lambda:self.step(1))); row.addStretch(); row.addWidget(button('Captions',self.toggle_caption)); row.addWidget(button('−',lambda:self.zoom(.8))); row.addWidget(button('+',lambda:self.zoom(1.25))); row.addWidget(button('Project / Full screen',self.open_projection,'primary')); right.addLayout(row); splitter.addWidget(main); splitter.setSizes([350,900]); self.status=label('',13,'#b8a995'); outer.addWidget(self.status)
    def refresh_brand(self):
        logo=QPixmap(str(self.base/'Branding'/'museum-logo.png')); self.logo.setVisible(not logo.isNull());
        if not logo.isNull(): self.logo.setPixmap(logo.scaled(200,100,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        self.home_title.setText('  '.join(self.settings['title'].upper()) if len(self.settings['title'])<14 else self.settings['title']); self.home_sub.setText(' · '.join(filter(None,[self.settings['subtitle'],self.settings['museum']]))); self.brand.setText(self.settings['title']); self.projection.banner.setText(self.settings['museum']); self.projection.banner.setVisible(bool(self.settings['museum']))
    def open_about(self):
        self.stop(); AboutDialog(self).exec()
    def go_home(self): self.stop(); self.stack.setCurrentWidget(self.home)
    def go_browse(self): self.stack.setCurrentWidget(self.browser); self.canvas.setFocus()
    def choose_collection(self): self.go_browse(); self.combo.showPopup()
    def open_settings(self):
        self.stop(); d=Settings(self,self.settings,self.base)
        if d.exec()!=QDialog.DialogCode.Accepted: return
        new=d.values(); changed=any(new[k]!=self.settings[k] for k in ('image_dirs','caption_field','caption_template')); self.settings.update(new)
        try: config.save(self.base,self.settings)
        except OSError as e: QMessageBox.warning(self,'Settings not saved',f'Changes apply for this session only.\n{e}')
        self.refresh_brand(); self.canvas.caption=self.current_caption=self.caption_for(self.filtered[self.index]) if 0<=self.index<len(self.filtered) else ''; self.projection.canvas.caption=self.current_caption; self.canvas.update(); self.projection.canvas.update()
        if changed: self.refresh()
        elif self.settings['kiosk_mode']!='Off' and hasattr(self,'enter_kiosk'):QTimer.singleShot(0,self.enter_kiosk)
    def refresh(self):
        self.pending_playlist=self.settings.get('active_playlist',''); self.stop(); self.generation+=1; gen=self.generation; self.scanning=True; self.start_btn.setEnabled(False); self.home_status.setText('Scanning image directories…'); self.status.setText('Scanning image directories…'); self.selection_generation+=1; self.thumb_generation+=1; self.entries=[]; self.failed.clear(); self.cache.clear(); self.combo.blockSignals(True); self.combo.clear(); self.combo.blockSignals(False); self.apply_filter(); roots=config.roots(self.base,self.settings); missing=[str(p) for p in roots if not p.is_dir()]; self.missing=missing
        cache=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation))/'catalog'
        caption_field=self.settings['caption_field']; template=self.settings['caption_template']; job=Job(gen,lambda progress:discover_roots(roots,cache,progress,caption_field,template)); job.signals.done.connect(self.scan_done); job.signals.progress.connect(self.scan_progress); self.scan_pool.start(job)
    def scan_progress(self,gen,n,t):
        if gen==self.generation: self.home_status.setText(f'Indexing photographs… {n:,} / {t:,}'); self.status.setText(self.home_status.text())
    def scan_done(self,gen,result,error):
        if gen!=self.generation:return
        self.scanning=False; self.raw_entries=result or []; self.entries=[e for e in self.raw_entries if not e.error]; bad=len(result or [])-len(self.entries); text=f'{len(self.entries):,} photographs · {len(set(e.collection for e in self.entries))} collections';
        if bad:text+=f' · {bad} unreadable'
        if self.missing:text+=' · Missing folders: '+', '.join(self.missing)
        if error:text+=' · '+error
        if not self.entries:text+=' · Add image folders in Settings.'
        self.home_status.setText(text); self.status.setText(text); self.start_btn.setEnabled(bool(self.entries)); self.populate_collections(self.pending_playlist); self.start_btn.setEnabled(bool(self.filtered or self.entries))
        if self.settings['autostart'] and self.settings['kiosk_mode']=='Off' and self.filtered and self.stack.currentWidget()==self.home:self.start_exhibit()
    def apply_filter(self,*args):
        self.stop(); self.selection_generation+=1; self.cache.clear(); coll=self.combo.currentData(); q=self.search.text().strip().casefold(); self.filtered=self.filtered_entries(coll,q); self.index=-1; self.page=0; self.order=list(range(len(self.filtered))); self.fill_page(); self.current_image=QImage(); self.current_caption=''; self.canvas.show_image(QImage(),''); self.projection.canvas.show_image(QImage(),''); self.counter.setText(f'{len(self.filtered):,} photographs'); self.caption_info.setText('')
        if self.filtered:self.select(0)
        if not self.scanning:self.start_btn.setEnabled(bool(self.filtered or self.entries))
    def change_page(self,delta):
        last=max(0,(len(self.filtered)-1)//self.PAGE); self.page=max(0,min(last,self.page+delta)); self.fill_page()
    def fill_page(self):
        self.thumb_generation+=1; gen=self.thumb_generation; self.thumbs.clear(); self.gallery.clear(); self.thumb_items={}; start=self.page*self.PAGE
        for i in range(start,min(start+self.PAGE,len(self.filtered))):
            e=self.filtered[i]; it=QListWidgetItem(e.title or e.path.name); it.setData(Qt.ItemDataRole.UserRole,i); it.setToolTip(e.caption or e.path.name); self.gallery.addItem(it); self.thumb_items[i]=it
            if e.title:it.setIcon(QIcon(QPixmap.fromImage(self.title_image(e.title,e.caption).scaled(180,102,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))))
            else:
                j=Job((gen,i),lambda _,p=e.path:decode(p,180)); j.signals.done.connect(self.thumb_done); self.thumbs.start(j)
        self.page_label.setText(f'{self.page+1} / {max(1,math.ceil(len(self.filtered)/self.PAGE))}'); self.highlight()
    def thumb_done(self,key,img,error):
        gen,i=key
        if gen==self.thumb_generation and i in self.thumb_items and not error:self.thumb_items[i].setIcon(QIcon(QPixmap.fromImage(img)))
    def highlight(self):
        if self.index in self.thumb_items:self.gallery.setCurrentItem(self.thumb_items[self.index])
    def caption_for(self,e):return '' if e.title else e.caption or (e.path.stem if self.settings['filename_fallback'] else '')
    def select(self,i):
        if not 0<=i<len(self.filtered):return
        self.timer.stop(); self.index=i; self.selection_generation+=1; token=self.selection_generation; e=self.filtered[i]; self.counter.setText(f'{i+1:,} of {len(self.filtered):,}'); self.caption_info.setText(f'{e.path.name}  ·  {e.source or "No caption in selected metadata source"}'); 
        if self.page!=i//self.PAGE:self.page=i//self.PAGE; self.fill_page()
        self.highlight()
        if e.title:self.image_done((token,e.path),self.title_image(e.title,e.caption),None);return
        if e.path in self.cache:self.image_done((token,e.path),self.cache[e.path],None);return
        self.canvas.status('Loading photograph…'); self.projection.canvas.status('Loading photograph…'); self.pool.clear(); j=Job((token,e.path),lambda _,edge=2048 if self.settings['low_performance'] else 4096:decode(e.path,edge)); j.signals.done.connect(self.image_done); self.pool.start(j)
    def image_done(self,key,img,error):
        token,path=key
        if token!=self.selection_generation:return
        if error:
            self.failed.add(path); self.canvas.status('Cannot display '+path.name); self.projection.canvas.status('Cannot display '+path.name)
            if self.playing:
                if all(e.path in self.failed for e in self.filtered):self.stop()
                else:self.timer.start(300)
            return
        self.current_image=img; self.current_caption=self.caption_for(self.filtered[self.index]); self.cache[path]=img
        while len(self.cache)>3:self.cache.pop(next(iter(self.cache)))
        self.canvas.show_image(img,self.current_caption); self.projection.canvas.show_image(img,self.current_caption)
        if self.playing:self.schedule()
    def schedule(self):
        e=self.filtered[self.index]; seconds=e.seconds or self.settings['seconds'];
        if not e.seconds and self.settings['reading_time']:seconds=max(seconds,min(120,2+len((e.caption if e.title else self.current_caption).split())/3))
        self.timer.start(round(seconds*1000))
    def step(self,delta,automatic=False):
        if not self.filtered:return
        order=self.order if self.playing else list(range(len(self.filtered))); pos=order.index(self.index) if self.index in order else 0
        for _ in order:
            pos+=delta
            if automatic and not self.settings['loop'] and not getattr(self,'locked',False) and not 0<=pos<len(order):self.stop();return
            pos%=len(order); i=order[pos]
            if not automatic or self.filtered[i].path not in self.failed:self.select(i);return
        self.stop()
    def start(self):
        if not self.filtered:return
        self.playing=True; self.order=list(range(len(self.filtered)))
        if self.settings['shuffle'] and not isinstance(self.combo.currentData(),(tuple,list)):
            random.shuffle(self.order)
            if self.index in self.order: self.order.remove(self.index); self.order.insert(0,self.index)
        self.play_btn.setText('Ⅱ Pause'); self.projection.play.setText('Ⅱ Pause'); self.select(self.index if self.index>=0 else self.order[0])
    def stop(self):
        self.playing=False; self.timer.stop()
        if hasattr(self,'play_btn'):self.play_btn.setText('▶ Play')
        if hasattr(self,'projection'):self.projection.play.setText('▶ Play')
    def toggle(self):
        if self.playing:self.stop()
        else:self.start()
    def start_exhibit(self):
        if not self.filtered:self.go_browse();return
        self.go_browse(); self.open_projection(); self.start()
    def open_projection(self):
        if not self.filtered:return
        screens=QGuiApplication.screens(); n=self.settings['display']; screen=screens[n-1] if 0<n<=len(screens) else QGuiApplication.primaryScreen(); self.projection.winId(); self.projection.windowHandle().setScreen(screen); self.projection.setGeometry(screen.geometry()); self.projection.showFullScreen(); self.projection.canvas.show_image(self.current_image,self.current_caption,False); self.projection.reveal(); self.projection.raise_(); self.projection.activateWindow()
    def end_projection(self):self.stop(); self.projection.hide(); self.activateWindow()
    def toggle_caption(self):self.settings['captions']=not self.settings['captions']; self.canvas.update(); self.projection.canvas.update()
    def caption_size(self,delta):self.settings['caption_size']=max(16,min(72,self.settings['caption_size']+delta)); self.canvas.update(); self.projection.canvas.update()
    def zoom(self,factor):self.canvas.zoom=max(1,min(5,self.canvas.zoom*factor)); self.canvas.update()
    def save_selection(self,*args):
        if not self.scanning:
            try:config.save(self.base,self.settings)
            except OSError:pass
    def populate_collections(self,preferred=''):
        self.combo.blockSignals(True);self.combo.clear();self.combo.addItem('All collections',None)
        for name in dict.fromkeys(e.collection for e in self.entries):self.combo.addItem(name,name)
        self.combo.addItem('★ Favorites',('favorites',''))
        for name in sorted(self.exhibitions['playlists']):self.combo.addItem('Exhibition · '+name,('playlist',name))
        if preferred:
            for i in range(self.combo.count()):
                if isinstance(self.combo.itemData(i),(tuple,list)) and tuple(self.combo.itemData(i))==('playlist',preferred):self.combo.setCurrentIndex(i);break
        self.combo.blockSignals(False);self.apply_filter()
    def filtered_entries(self,coll,q):
        if isinstance(coll,(tuple,list)) and coll[0]=='playlist':
            entries,missing=exhibitions.playlist_entries(self.base,self.entries,self.exhibitions['playlists'].get(coll[1],[]))
            self.settings['active_playlist']=coll[1]
            if missing:self.status.setText(f'{len(missing)} exhibition items unavailable (not in scanned folders).')
        elif isinstance(coll,(tuple,list)) and coll[0]=='favorites':
            paths={exhibitions.resolve_ref(self.base,p) for p in self.exhibitions['favorites']};entries=[e for e in self.entries if e.path in paths];self.settings['active_playlist']=''
        else:
            entries=[e for e in self.entries if coll is None or e.collection==coll];self.settings['active_playlist']=''
        return [e for e in entries if not q or q in (e.caption+' '+(e.title or e.path.name)).casefold()]
    def title_image(self,title,body):
        img=QImage(1600,900,QImage.Format.Format_RGB32);img.fill(QColor('#131210'));p=QPainter(img);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setPen(QColor('#d3ab72'));p.drawLine(170,220,1430,220);p.drawLine(170,740,1430,740)
        f=QFont('DejaVu Serif');f.setPixelSize(68);p.setFont(f);flags=Qt.AlignmentFlag.AlignCenter.value|Qt.TextFlag.TextWordWrap.value;p.drawText(QRectF(170,245,1260,180),flags,title)
        f=QFont('DejaVu Sans');f.setPixelSize(34);p.setFont(f);p.setPen(QColor('#fff8ec'));p.drawText(QRectF(190,445,1220,270),flags,body);p.end();return img
    def persist_exhibitions(self):
        try:exhibitions.write(self.base,self.exhibitions);config.save(self.base,self.settings)
        except OSError as e:QMessageBox.warning(self,'Not saved','Changes remain in memory only. '+str(e))
    def exhibition_menu(self):
        self.stop();d=QDialog(self);d.setWindowTitle('Exhibition tools');l=QVBoxLayout(d)
        for title,fn in [('Manage playlists / virtual collections',self.manage_playlists),('Toggle favorite for current photograph',self.favorite),('Metadata discovery / validation',self.audit_collection),('Compare two photographs',self.compare),('Exhibition diagnostics',self.diagnostics),('Export exhibition configuration',self.export_exhibition),('Import exhibition configuration',self.import_exhibition)]:
            l.addWidget(button(title,lambda checked=False,f=fn:(setattr(d,'action',f),d.accept())))
        l.addWidget(button('Close',d.reject));d.exec()
        if hasattr(d,'action'):d.action()
    def manage_playlists(self):
        d=PlaylistEditor(self)
        if d.exec()==QDialog.DialogCode.Accepted:
            self.exhibitions=d.data;self.populate_collections(d.name or '');self.persist_exhibitions()
    def favorite(self):
        if not 0<=self.index<len(self.filtered) or self.filtered[self.index].title:return
        ref=exhibitions.path_ref(self.base,self.filtered[self.index].path);fav=self.exhibitions['favorites'];added=ref not in fav
        if added:fav.append(ref)
        else:fav.remove(ref)
        self.persist_exhibitions();self.status.setText('Added to favorites' if added else 'Removed from favorites')
        if isinstance(self.combo.currentData(),(tuple,list)) and tuple(self.combo.currentData())==('favorites',''):self.apply_filter()
    def audit_collection(self):
        d=AuditDialog(self);d.exec()
    def compare(self):
        if not 0<=self.index<len(self.filtered) or self.filtered[self.index].title:return
        left=self.filtered[self.index];path,_=QFileDialog.getOpenFileName(self,'Select comparison photograph',str(left.path.parent),'Images (*.jpg *.jpeg *.tif *.tiff *.png)')
        if not path:return
        d=QDialog(self);d.setWindowTitle('Compare photographs');d.resize(1200,750);l=QHBoxLayout(d)
        from .catalog import description
        from PIL import Image
        for p in (left.path,Path(path)):
            col=QVBoxLayout();c=Canvas(self.settings);col.addWidget(label(p.name,14));col.addWidget(c,1);l.addLayout(col,1)
            try:
                with Image.open(p) as im:caption=exhibitions.template_caption(im,self.settings['caption_template']) if self.settings['caption_template'] else description(im,self.settings['caption_field'])[0]
                c.show_image(decode(p,2048),caption,False)
            except Exception as e:c.status(str(e))
        d.exec()
    def diagnostics(self):
        d=QDialog(self);d.setWindowTitle('Exhibition diagnostics');d.resize(780,500);l=QVBoxLayout(d);text=QPlainTextEdit();text.setReadOnly(True);l.addWidget(text)
        log=getattr(self,'local_dir',self.base)/'exhibition.log'
        try:tail=log.read_text(encoding='utf8',errors='replace')[-20000:]
        except OSError:tail='No local log yet.'
        text.setPlainText(f'Local diagnostics: {log}\nScanned photos: {len(self.raw_entries)}\nMissing roots: {self.missing}\nImage failures this session: {len(self.failed)}\n\n{tail}');d.exec()
    def export_exhibition(self):
        p,_=QFileDialog.getSaveFileName(self,'Export configuration','strata-exhibition.json','JSON (*.json)')
        if p:
            try:Path(p).write_text(json.dumps({'format':1,'settings':{k:v for k,v in self.settings.items() if k!='kiosk_pin'},'exhibitions':self.exhibitions},ensure_ascii=False,indent=2),encoding='utf8')
            except OSError as e:QMessageBox.warning(self,'Export failed',str(e))
    def import_exhibition(self):
        p,_=QFileDialog.getOpenFileName(self,'Import configuration','','JSON (*.json)')
        if not p:return
        try:
            data=json.loads(Path(p).read_text(encoding='utf8'));assert data['format']==1;new=exhibitions.sanitize(data['exhibitions']);incoming=data['settings'];assert isinstance(incoming,dict)
            if QMessageBox.question(self,'Replace exhibition configuration','Replace current playlists, favorites and presentation preferences? Images are not changed.')!=QMessageBox.StandardButton.Yes:return
            merged=self.settings.copy();merged.update({k:v for k,v in incoming.items() if k in config.DEFAULTS and k not in ('kiosk_pin','kiosk_mode') and type(v) is type(config.DEFAULTS[k])});config.save(self.base,merged);self.settings.update(config.load(self.base));self.exhibitions=new;self.persist_exhibitions();self.refresh_brand();self.refresh()
        except (OSError,ValueError,KeyError,TypeError,AssertionError) as e:QMessageBox.warning(self,'Import failed',str(e) or 'Invalid exhibition configuration')
    def closeEvent(self,event):
        self.stop(); self.projection.hide(); self.pool.clear(); self.thumbs.clear(); self.scan_pool.clear(); event.accept()
