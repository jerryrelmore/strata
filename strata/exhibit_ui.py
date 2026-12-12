import json, uuid
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QComboBox,QListWidget,QListWidgetItem,QInputDialog,QMessageBox,QSpinBox,QDialogButtonBox,QPlainTextEdit,QFileDialog,QCheckBox,QLineEdit)
from . import exhibitions as ex

def btn(text,fn):
    b=QPushButton(text);b.clicked.connect(fn);return b

class PlaylistEditor(QDialog):
    def __init__(self,owner):
        super().__init__(owner);self.owner=owner;self.setWindowTitle('Strata · Exhibition playlists');self.resize(850,660)
        self.data=json.loads(json.dumps(owner.exhibitions)); self.name=None; self.loading=False
        lay=QVBoxLayout(self);lay.addWidget(QLabel('Curate virtual collections without copying or moving photographs.'))
        row=QHBoxLayout();self.names=QComboBox();row.addWidget(self.names,1);row.addWidget(btn('New playlist',self.new));row.addWidget(btn('Rename',self.rename));row.addWidget(btn('Delete',self.delete));lay.addLayout(row)
        self.items=QListWidget();lay.addWidget(self.items,1)
        row=QHBoxLayout();row.addWidget(btn('Add current photograph',self.add_current));row.addWidget(btn('Add visible photographs',self.add_visible));row.addWidget(btn('Add title slide',self.add_title));lay.addLayout(row)
        row=QHBoxLayout();row.addWidget(btn('Move up',lambda:self.move(-1)));row.addWidget(btn('Move down',lambda:self.move(1)));row.addWidget(btn('Edit slide',self.edit));row.addWidget(btn('Remove',self.remove));lay.addLayout(row)
        form=QFormLayout();self.seconds=QSpinBox();self.seconds.setRange(0,600);self.seconds.setSpecialValueText('Default');form.addRow('Selected slide duration (seconds)',self.seconds);lay.addLayout(form)
        box=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel);box.accepted.connect(self.accept);box.rejected.connect(self.reject);lay.addWidget(box)
        self.names.currentTextChanged.connect(self.switch);self.items.currentRowChanged.connect(self.selected);self.seconds.valueChanged.connect(self.set_duration);self.reload(owner.settings.get('active_playlist',''))
    def reload(self,name=''):
        self.names.blockSignals(True);self.names.clear();self.names.addItems(sorted(self.data['playlists']));i=self.names.findText(name);self.names.setCurrentIndex(max(0,i));self.names.blockSignals(False);self.switch(self.names.currentText())
    def switch(self,name):self.name=name if name in self.data['playlists'] else None;self.fill()
    def current(self):return self.data['playlists'].get(self.name,[])
    def fill(self,index=0):
        self.loading=True;self.items.clear()
        for item in self.current():
            desc='Title · '+item['title'] if item['kind']=='title' else Path(item['path']).name+'  —  '+item['path']
            self.items.addItem(desc+'   ['+(str(item['seconds'])+'s' if item['seconds'] else 'default')+']')
        self.items.setCurrentRow(min(index,self.items.count()-1));self.loading=False;self.selected(self.items.currentRow())
    def selected(self,i):
        self.seconds.blockSignals(True);self.seconds.setEnabled(0<=i<len(self.current()));self.seconds.setValue(self.current()[i]['seconds'] if 0<=i<len(self.current()) else 0);self.seconds.blockSignals(False)
    def set_duration(self,n):
        i=self.items.currentRow()
        if not self.loading and 0<=i<len(self.current()):self.current()[i]['seconds']=n;self.fill(i)
    def new(self):
        name,ok=QInputDialog.getText(self,'New exhibition','Playlist name:');name=name.strip()
        if ok and name and name not in self.data['playlists']:self.data['playlists'][name]=[];self.reload(name)
    def rename(self):
        if not self.name:return
        name,ok=QInputDialog.getText(self,'Rename exhibition','Playlist name:',text=self.name);name=name.strip()
        if ok and name and name not in self.data['playlists']:self.data['playlists'][name]=self.data['playlists'].pop(self.name);self.reload(name)
    def delete(self):
        if self.name and QMessageBox.question(self,'Delete playlist','Delete this playlist? Photographs will not be deleted.')==QMessageBox.StandardButton.Yes:del self.data['playlists'][self.name];self.reload()
    def ensure(self):
        if not self.name:self.new()
        return bool(self.name)
    def append_photos(self,entries):
        if not self.ensure():return
        for e in entries:
            if not e.title:self.current().append(dict(kind='photo',path=ex.path_ref(self.owner.base,e.path),seconds=0))
        self.fill(len(self.current())-1)
    def add_current(self):
        if 0<=self.owner.index<len(self.owner.filtered):self.append_photos([self.owner.filtered[self.owner.index]])
    def add_visible(self):
        if self.owner.filtered and QMessageBox.question(self,'Add photographs',f'Add all {len(self.owner.filtered):,} visible items (excluding title slides)?')==QMessageBox.StandardButton.Yes:self.append_photos(self.owner.filtered)
    def title_input(self,item=None):
        d=QDialog(self);d.setWindowTitle('Title / information slide');l=QFormLayout(d);t=QLineEdit(item['title'] if item else '');body=QPlainTextEdit(item['body'] if item else '');l.addRow('Title',t);l.addRow('Information',body);box=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);box.accepted.connect(d.accept);box.rejected.connect(d.reject);l.addRow(box)
        if d.exec()==QDialog.DialogCode.Accepted and t.text().strip():return dict(kind='title',title=t.text().strip(),body=body.toPlainText(),seconds=item['seconds'] if item else 0,id=item['id'] if item else uuid.uuid4().hex)
    def add_title(self):
        if self.ensure():
            item=self.title_input()
            if item:self.current().append(item);self.fill(len(self.current())-1)
    def edit(self):
        i=self.items.currentRow()
        if 0<=i<len(self.current()) and self.current()[i]['kind']=='title':
            item=self.title_input(self.current()[i])
            if item:self.current()[i]=item;self.fill(i)
    def move(self,delta):
        i=self.items.currentRow();j=i+delta;a=self.current()
        if 0<=i<len(a) and 0<=j<len(a):a[i],a[j]=a[j],a[i];self.fill(j)
    def remove(self):
        i=self.items.currentRow()
        if 0<=i<len(self.current()):self.current().pop(i);self.fill(i)

class AuditDialog(QDialog):
    def __init__(self,owner):
        super().__init__(owner);self.setWindowTitle('Strata · Collection inspection');self.resize(840,650);self.owner=owner;self.report=None
        l=QVBoxLayout(self);self.verify=QCheckBox('Decode image pixels as well (slower, detects more damaged files)');l.addWidget(self.verify);self.run=btn('Scan metadata and validate collection',self.start);l.addWidget(self.run);self.text=QPlainTextEdit();self.text.setReadOnly(True);l.addWidget(self.text,1);self.export=btn('Export report JSON…',self.save);self.export.setEnabled(False);l.addWidget(self.export)
    def start(self):
        from .worker import Job
        self.run.setEnabled(False);self.verify.setEnabled(False);self.text.setPlainText('Inspecting…');self.report=None;self.export.setEnabled(False)
        entries=list(self.owner.raw_entries);verify=self.verify.isChecked();self.job=Job(0,lambda progress:ex.audit(entries,progress,verify));self.job.signals.progress.connect(self.progress);self.job.signals.done.connect(self.done);self.owner.scan_pool.start(self.job)
    def progress(self,key,n,t):self.text.setPlainText(f'Inspecting {n:,} / {t:,} photographs…')
    def done(self,key,result,error):
        self.run.setEnabled(True);self.verify.setEnabled(True)
        if error:self.text.setPlainText(error);return
        self.report=result;self.export.setEnabled(True);n=result['total'];lines=[f'{n:,} photographs · {len(result["missing_captions"]):,} missing captions · {len(result["unreadable"]):,} unreadable','', 'METADATA COVERAGE (field · count · percentage · samples)','']
        for name,row in sorted(result['fields'].items(),key=lambda x:(-x[1]['count'],x[0])):lines.append(f'{name} · {row["count"]:,} · {100*row["count"]/max(n,1):.1f}%\n    '+' | '.join(row['samples']))
        lines+=['','MISSING CAPTIONS',*result['missing_captions'],'','UNREADABLE',*(f'{p}: {err}' for p,err in result['unreadable'])];self.text.setPlainText('\n'.join(lines))
    def save(self):
        p,_=QFileDialog.getSaveFileName(self,'Export inspection report','collection-report.json','JSON (*.json)')
        if p:
            try:Path(p).write_text(json.dumps(self.report,ensure_ascii=False,indent=2),encoding='utf8')
            except OSError as e:QMessageBox.warning(self,'Export failed',str(e))
