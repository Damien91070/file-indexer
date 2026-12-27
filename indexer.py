import filter_ui
import updater
import office_preview
from translations import EN
LANG="fr"
def tr(text): return EN.get(text,text) if LANG=="en" else text
import logging
import hashlib, datetime, os, sys, sqlite3, threading, time, csv, queue, subprocess
from pathlib import Path
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QLineEdit,QPushButton,QLabel,QCheckBox,QTableWidget,QTableWidgetItem,QFileDialog,QMessageBox,QHeaderView,QProgressBar,QComboBox,QSpinBox,QDateEdit,QStyle,QDialog,QPlainTextEdit,QTextBrowser,QScrollArea,QSplitter,QSlider,QTabWidget,QDialogButtonBox,QMenuBar,QMenu,QToolBar)
from PySide6.QtGui import QAction,QImage,QPixmap,QImageReader,QShortcut,QKeySequence,QIcon,QPainter,QPen,QColor
from PySide6.QtCore import QTimer, Qt, QDate, QEvent, QSettings, QPointF, QSize
BASE=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'FileIndexer'
LEGACY=BASE.with_name('Damien'+'FileIndexer')
DB=BASE/'index.sqlite3'
LOG_DIR=BASE
TEXT={'.txt','.log','.md','.csv','.json','.xml','.yaml','.yml','.ini','.conf','.py','.ps1','.sh','.html','.sql','.bat','.cfg'}
MAX=20*1024*1024
MEDIA={".mp4",".mkv",".avi",".mov",".wmv",".m4v",".webm",".mpeg",".mpg",".ts",".mp3",".flac",".wav",".aac",".ogg",".m4a",".opus"}

def connect():
 c=sqlite3.connect(DB,timeout=30); c.execute('PRAGMA journal_mode=WAL'); c.execute('CREATE TABLE IF NOT EXISTS files(id INTEGER PRIMARY KEY,path TEXT UNIQUE,root TEXT,name TEXT,ext TEXT,size INTEGER,mtime INTEGER,content TEXT,status TEXT,seen INTEGER)'); c.execute('CREATE INDEX IF NOT EXISTS root_idx ON files(root,seen)'); c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(name,path,content,content='files',content_rowid='id',tokenize='unicode61 remove_diacritics 2')")
 c.execute("CREATE INDEX IF NOT EXISTS results_size ON files(root,size)")
 c.execute("CREATE INDEX IF NOT EXISTS results_name ON files(root,name COLLATE NOCASE)")
 c.executescript('''CREATE TRIGGER IF NOT EXISTS ai AFTER INSERT ON files BEGIN INSERT INTO search(rowid,name,path,content) VALUES(new.id,new.name,new.path,new.content); END; CREATE TRIGGER IF NOT EXISTS ad AFTER DELETE ON files BEGIN INSERT INTO search(search,rowid,name,path,content) VALUES('delete',old.id,old.name,old.path,old.content); END; CREATE TRIGGER IF NOT EXISTS au AFTER UPDATE OF name,path,content ON files BEGIN INSERT INTO search(search,rowid,name,path,content) VALUES('delete',old.id,old.name,old.path,old.content); INSERT INTO search(rowid,name,path,content) VALUES(new.id,new.name,new.path,new.content); END;'''); return c

def extract(p,ext,size):
 if ext not in TEXT|{'.pdf','.docx','.xlsx'}: return '', 'nom seul'
 if size>MAX: return '', 'trop volumineux'
 try:
  if ext in TEXT:
   with open(p,'rb') as f: b=f.read(500000)
   s=b.decode('utf-16' if b.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig',errors='replace')
  elif ext=='.pdf':
   import pymupdf
   with pymupdf.open(p) as d: s='\n'.join(x.get_text() for x in d[:100])
  elif ext=='.docx':
   from docx import Document
   d=Document(p); s='\n'.join([x.text for x in d.paragraphs]+[' '.join(c.text for c in r.cells) for t in d.tables for r in t.rows])
  else:
   from openpyxl import load_workbook
   w=load_workbook(p,read_only=True,data_only=True)
   try:
    parts=[]; n=0
    for sh in w:
     for r in sh.iter_rows(values_only=True):
      parts.append(' '.join(str(v) for v in r if v is not None)); n+=1
      if n>=10000: break
     if n>=10000: break
    s='\n'.join(parts)
   finally: w.close()
  return s[:200000], 'texte' if s.strip() else 'sans texte'
 except Exception as e: return '', 'erreur: '+str(e)[:150]

def safe_meta(st):
 size=int(st.st_size); mt=int(st.st_mtime_ns)
 return (size if 0<=size<=2**63-1 else None, mt if -2**63<=mt<=2**63-1 else None)

def fmt_size(n):
 if n is None: return tr('Inconnue')
 if n<1024: return f'{int(n)} '+('B' if LANG=='en' else ('octet' if n==1 else 'octets'))
 v=float(n)
 for unit in ('o','Kio','Mio','Gio','Tio','Pio'):
  if v<1024 or unit=='Pio': return f'{v:.1f} {tr(unit)}'
  v/=1024

def fmt_date(n):
 try: return time.strftime('%Y-%m-%d %H:%M',time.localtime(n/1e9)) if n is not None else 'Inconnue'
 except (ValueError,OverflowError,OSError): return tr('Inconnue')

CATS={'Documents':TEXT|{'.pdf','.docx','.xlsx','.doc','.xls','.pptx','.odt'},'Images':{'.jpg','.jpeg','.png','.gif','.webp','.heic','.bmp','.tiff'},'Vidéos':{'.mp4','.mkv','.avi','.mov','.wmv','.m4v'},'Audio':{'.mp3','.flac','.wav','.aac','.ogg'},'Archives':{'.zip','.rar','.7z','.tar','.gz','.iso'}}

def scan(root,content,stop,events):
 c=None; count=errors=0; stamp=__import__("secrets").randbits(63); complete=True; started=time.monotonic(); anomalies=0
 try:
  if not os.path.isdir(root): raise OSError('Lecteur inaccessible : index conservé')
  c=connect(); stack=[root]
  while stack and not stop.is_set():
   folder=stack.pop()
   try:
    with os.scandir(folder) as entries:
     for e in entries:
      if stop.is_set(): break
      try:
       if e.is_symlink() or (hasattr(e,'is_junction') and e.is_junction()): continue
       if e.is_dir(follow_symlinks=False): stack.append(e.path); continue
       if not e.is_file(follow_symlinks=False): continue
       st=e.stat(follow_symlinks=False); ext=Path(e.name).suffix.lower(); p=e.path
       size,mtime=safe_meta(st)
       if size is None or mtime is None: anomalies+=1
       old=c.execute('SELECT size,mtime,status FROM files WHERE path=?',(p,)).fetchone()
       if old and old[:2]==(size,mtime) and (not content or (old[2]!='désactivé' and not old[2].startswith('erreur:'))): c.execute('UPDATE files SET seen=? WHERE path=?',(stamp,p))
       else:
        txt,status=extract(p,ext,size) if content and size is not None else ('','désactivé')
        c.execute('INSERT INTO files(path,root,name,ext,size,mtime,content,status,seen) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(path) DO UPDATE SET root=excluded.root,name=excluded.name,ext=excluded.ext,size=excluded.size,mtime=excluded.mtime,content=excluded.content,status=excluded.status,seen=excluded.seen',(p,root,e.name,ext,size,mtime,txt,status,stamp))
       count+=1
       if count%100==0: c.commit(); events.put(('progress',tr('{count:,} fichiers • {errors} erreurs • {anomalies} métadonnées atypiques • {seconds:.0f} s').format(count=count,errors=errors,anomalies=anomalies,seconds=time.monotonic()-started))); time.sleep(.015)
      except (OSError,OverflowError,ValueError) as exc: errors+=1; complete=False; logging.getLogger("application").warning("Index scan: %s",exc)
   except (OSError,OverflowError,ValueError) as exc: errors+=1; complete=False; logging.getLogger("application").warning("Index scan: %s",exc)
  c.commit()
  if complete and not stop.is_set() and os.path.isdir(root): c.execute('DELETE FROM files WHERE root=? AND seen<>?',(root,stamp)); c.commit(); msg='Indexation terminée'
  else: msg='Indexation partielle — anciennes entrées conservées'
  events.put(('done',tr(msg)+' : '+tr('{count:,} fichiers • {errors} erreurs • {anomalies} métadonnées atypiques • {seconds:.0f} s').format(count=count,errors=errors,anomalies=anomalies,seconds=time.monotonic()-started)))
 except Exception as e: logging.getLogger('application').exception('Index scan failed'); events.put(('done',str(e)))
 finally:
  if c: c.close()

def find(c,root,q,ext,body,cat="Tous",minimum=0,days=0,period=None,*,column=0,descending=False,min_bytes=None,limit=5000,page=1,paged=False):
 sql='SELECT path,name,ext,size,mtime,status FROM files WHERE root=?'; args=[root]
 if cat in CATS:
  exts=sorted(CATS[cat]); sql+=' AND ext IN ('+','.join('?' for _ in exts)+')'; args.extend(exts)
 threshold=minimum*1048576 if min_bytes is None else min_bytes
 if threshold>2**63-1: return ([],0,1) if paged else []
 if threshold: sql+=' AND size>=?'; args.append(threshold)
 if period: sql+=' AND mtime>=? AND mtime<?'; args.extend(filter_ui.bounds(period))
 elif days: sql+=' AND mtime>=?'; args.append(time.time_ns()-days*86400*10**9)
 if ext.strip(): sql+=' AND ext=?'; args.append('.'+ext.strip().lower().lstrip('.'))
 if q.strip():
  if body:
   terms=' AND '.join('"'+t.replace('"','""')+'"*' for t in q.split()); sql+=' AND id IN (SELECT rowid FROM search WHERE search MATCH ?)'; args.append(terms)
  else:
   c.create_function("fi_fold",1,str.casefold,deterministic=True)
   sql+=' AND instr(fi_fold(path),?)>0'
   args.append(q.strip().casefold())
 fields=("name COLLATE NOCASE","ext COLLATE NOCASE","size","mtime","path COLLATE NOCASE","status COLLATE NOCASE")
 direction="DESC" if descending else "ASC"
 if not isinstance(limit,int) or not 1<=limit<=20000: raise ValueError("Invalid page size")
 c.execute("SAVEPOINT result_page")
 try:
  if paged:
   count=c.execute("SELECT COUNT(*) FROM ("+sql+")",args).fetchone()[0]
   page=max(1,min(page,(count+limit-1)//limit))
  rows=c.execute(sql+f" ORDER BY {fields[column]} {direction}, id {direction} LIMIT ? OFFSET ?",[*args,limit,(page-1)*limit]).fetchall()
 finally:
  c.execute("RELEASE result_page")
 return (rows,count,page) if paged else rows

class SortItem(QTableWidgetItem):
 def __init__(self,text,value): super().__init__(text); self.value=value
 def __lt__(self,other): return self.value<other.value if isinstance(other,SortItem) else super().__lt__(other)

def duplicates(root,stop,events,scope='',ext='',minimum=0,cache=False,other=''):
 from duplicate_engine import analyze
 try:
  c=connect()
  try:
   rows=c.execute('SELECT path,size,mtime FROM files WHERE root=? AND size>0',(root,)).fetchall()
   result=analyze(c,rows,stop,lambda i,n,e:events.put(('progress',tr('Doublons')+f' : {i}/{n} • {e} '+tr('erreurs'))),scope,ext,minimum,cache,other)
  finally: c.close()
  events.put(('duplicates',result))
 except Exception as e: events.put(('done',str(e)))

def load_preview(p,pos,engine="native"):
 ext=Path(p).suffix.lower(); size=os.stat(p).st_size
 if ext=='.pdf':
  if size>100*1024*1024: raise ValueError('PDF supérieur à 100 Mio.')
  import pymupdf
  with pymupdf.open(p) as doc:
   if doc.needs_pass or not len(doc): raise ValueError('PDF protégé ou vide.')
   pos=max(0,min(pos,len(doc)-1)); pg=doc[pos]; rect=pg.rect
   scale=min(1.6,1600/max(rect.width,rect.height,1)); pix=pg.get_pixmap(matrix=pymupdf.Matrix(scale,scale),colorspace=pymupdf.csRGB,alpha=False)
   return QImage(pix.samples,pix.width,pix.height,pix.stride,QImage.Format.Format_RGB888).copy(),pos,len(doc)
 if ext in {'.jpg','.jpeg','.png','.bmp','.webp','.gif','.tif','.tiff'}:
  if size>50*1024*1024: raise ValueError('Image supérieure à 50 Mio.')
  reader=QImageReader(p); reader.setAutoTransform(True); sz=reader.size()
  if not sz.isValid(): raise ValueError(reader.errorString())
  sz.scale(1600,1600,Qt.AspectRatioMode.KeepAspectRatio); reader.setScaledSize(sz); im=reader.read()
  if im.isNull(): raise ValueError(reader.errorString())
  return im,0,0
 if ext in office_preview.FORMATS:
  if size>MAX: raise ValueError('Document supérieur à 20 Mio.')
  if engine=='libreoffice' or (ext in office_preview.LEGACY and office_preview.libreoffice()):
   try:
    result=office_preview.render_pdf(p,lambda pdf:load_preview(pdf,pos))
    if result is not None:return result
   except Exception: logging.getLogger('application').warning('LibreOffice preview failed',exc_info=True)
  result=office_preview.native(p,pos)
  if result is not None:
   markup,position,total=result; return ('html',markup),position,total
  return tr('Format ancien : LibreOffice nécessaire.'),0,0
 if ext in TEXT:
  if size>MAX: raise ValueError('Document supérieur à 20 Mio.')
  txt,status=extract(p,ext,size); return txt or status,0,0
 return 'Aperçu indisponible pour ce format.',0,0

def preview_job(out,request):
 try: result=load_preview(*request)
 except Exception as e: result=('Aperçu impossible : '+str(e),0,0)
 out.put((request,result))


ICON_PATHS={'Prévisualiser': [[(2, 12), (7, 6), (12, 4), (17, 6), (22, 12), (17, 18), (12, 20), (7, 18), (2, 12)], [(12, 9), (15, 12), (12, 15), (9, 12), (12, 9)]], 'Ouvrir': [[(4, 4), (12, 4), (12, 10), (20, 10), (20, 20), (4, 20), (4, 4)], [(12, 4), (20, 10)], [(9, 15), (16, 15)]], 'Dossier': [[(2, 6), (9, 6), (11, 9), (22, 9), (20, 20), (2, 20), (2, 6)]], 'Exporter CSV': [[(4, 3), (15, 3), (20, 8), (20, 21), (4, 21), (4, 3)], [(8, 12), (16, 12)], [(8, 16), (16, 16)], [(15, 3), (15, 8), (20, 8)]], 'Statistiques': [[(3, 3), (3, 21), (22, 21)], [(7, 17), (7, 12)], [(12, 17), (12, 7)], [(17, 17), (17, 4)]], 'Doublons SHA-256': [[(3, 3), (15, 3), (15, 15), (3, 15), (3, 3)], [(8, 15), (8, 21), (21, 21), (21, 8), (15, 8)]], 'Réglages': [[(9, 2), (15, 2), (16, 6), (20, 5), (23, 11), (20, 14), (20, 18), (15, 22), (12, 19), (8, 22), (3, 18), (4, 14), (1, 11), (4, 5), (8, 6), (9, 2)], [(9, 9), (15, 9), (15, 15), (9, 15), (9, 9)]], 'Indexer / Actualiser': [[(20, 10), (18, 5), (12, 3), (6, 5), (3, 10)], [(15, 10), (20, 10), (20, 4)], [(4, 14), (6, 19), (12, 21), (18, 19), (21, 14)], [(4, 20), (4, 14), (9, 14)]], 'Arrêter': [[(6, 6), (18, 6), (18, 18), (6, 18), (6, 6)]], 'Lecture / Pause': [[(4, 4), (13, 12), (4, 20), (4, 4)], [(17, 5), (17, 19)], [(21, 5), (21, 19)]], 'Stop': [[(6, 6), (18, 6), (18, 18), (6, 18), (6, 6)]], 'Plein écran': [[(3, 9), (3, 3), (9, 3)], [(15, 3), (21, 3), (21, 9)], [(21, 15), (21, 21), (15, 21)], [(9, 21), (3, 21), (3, 15)]]}
ICON_PATHS["À propos"] = [[(12,2),(19,5),(22,12),(19,19),(12,22),(5,19),(2,12),(5,5),(12,2)],[(12,10),(12,17)],[(12,6),(12,7)]]
ICON_PATHS['calendar']=[[(3,5),(21,5),(21,21),(3,21),(3,5)],[(3,10),(21,10)],[(8,2),(8,7)],[(16,2),(16,7)],[(8,15),(10,15)],[(14,15),(16,15)]]
ICON_PATHS['reset']=[[(3,10),(6,5),(12,3),(18,5),(21,11),(20,17),(15,21),(9,21),(5,18)],[(3,4),(3,10),(9,10)]]
def action_icon(name):
 icon=QIcon()
 for mode,color in ((QIcon.Mode.Normal,'#e5e9f0'),(QIcon.Mode.Disabled,'#77808d')):
  pix=QPixmap(48,48); pix.setDevicePixelRatio(2); pix.fill(Qt.GlobalColor.transparent)
  painter=QPainter(pix); painter.setRenderHint(QPainter.RenderHint.Antialiasing); pen=QPen(QColor(color)); pen.setWidthF(1.7); pen.setCapStyle(Qt.PenCapStyle.RoundCap); pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin); painter.setPen(pen)
  for path in ICON_PATHS.get(name, ICON_PATHS["À propos"]):
   for a,b in zip(path,path[1:]): painter.drawLine(QPointF(*a),QPointF(*b))
  painter.end(); icon.addPixmap(pix,mode)
 return icon

def decorate(button,name):
 button.setIcon(action_icon(name)); button.setIconSize(QSize(18,18))

class Window(QWidget):
 def __init__(self):
  super().__init__(); self.setWindowTitle('File Indexer '+updater.VERSION); self.resize(1450,780); self.c=connect(); self.events=queue.Queue(); self.stop=threading.Event(); self.worker=None; self.rows=[]
  l=QVBoxLayout(self); l.setSpacing(4)
  r=QHBoxLayout(); self.root=QLineEdit(QSettings('FileIndexer','FileIndexer').value('index/root',str(Path.home()),type=str)); r.addWidget(self.root,1); self.browse=QPushButton(tr('Parcourir…')); decorate(self.browse,'Dossier'); self.browse.clicked.connect(self.browse_root); r.addWidget(self.browse); l.addLayout(r)
  self.content=QCheckBox(tr('Indexer le contenu des documents (plus lent)')); self.content.setChecked(False); l.addWidget(self.content)
  r=QHBoxLayout(); self.q=QLineEdit(); self.q.setClearButtonEnabled(True); self.q.setPlaceholderText(tr('Nom, chemin ou mots recherchés…')); r.addWidget(self.q,3); self.ext=QLineEdit(); self.ext.setClearButtonEnabled(True); self.ext.setPlaceholderText(tr('Extension : pdf')); r.addWidget(self.ext,1); self.body=QCheckBox(tr('Inclure le texte')); r.addWidget(self.body); l.addLayout(r)
  self.cat=QComboBox(); self.cat.addItems([tr(x) for x in ['Tous']+list(CATS)])
  filter_ui.filters(self,l,tr,action_icon)
  self.progress=QProgressBar(); self.progress.setRange(0,0); self.progress.hide(); l.addWidget(self.progress)
  self.table=QTableWidget(0,6); self.table.setHorizontalHeaderLabels([tr('Nom'),'Extension',tr('Taille'),tr('Modification'),tr('Chemin'),tr('Contenu')]); self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers); self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows); self.setup_preview(l)
  header=self.table.horizontalHeader()
  self.table.setSelectionMode(QTableWidget.ExtendedSelection)
  self.table.setHorizontalScrollMode(QTableWidget.ScrollPerPixel)
  header.setSectionResizeMode(QHeaderView.Interactive)
  header.setMinimumSectionSize(45)
  self.table.verticalHeader().setSectionResizeMode(QHeaderView.Interactive)
  self.table.verticalHeader().setMinimumSectionSize(20)
  self.reset_columns()
  state=self.settings.value("table/columns")
  if state: header.restoreState(state)
  self.table.verticalHeader().setDefaultSectionSize(max(20,min(160,self.settings.value("table/height",30,type=int))))
  self.table.verticalHeader().sectionResized.connect(self.resize_rows)
  header.setSortIndicatorShown(True)
  header.setSectionsClickable(True)
  header.setSortIndicator(0,Qt.AscendingOrder)
  self.sort_column,self.descending=0,False
  header.sectionClicked.connect(self.sort_results)
  self.root.editingFinished.connect(self.save_root)
  self.build_actions(l)
  self.status=QLabel(tr('Prêt')); l.addWidget(self.status); self.count=QLabel(); self.build_pages(l)
  self.debounce=QTimer(self); self.debounce.setSingleShot(True); self.debounce.timeout.connect(self.refresh)
  for w in [self.q,self.ext,self.root]: w.textChanged.connect(lambda:self.debounce.start(300))
  self.body.toggled.connect(lambda:self.debounce.start(100)); self.table.cellDoubleClicked.connect(lambda *_:self.open(False)); self.timer=QTimer(self); self.timer.timeout.connect(self.poll); self.timer.start(250); self.refresh()
  self.cat.currentIndexChanged.connect(lambda _:self.debounce.start(200)); self.minimum.textChanged.connect(lambda _:self.debounce.start(200)); self.auto_timer=QTimer(self); self.auto_timer.timeout.connect(self.start); self.auto.currentIndexChanged.connect(self.schedule)
  geometry=self.settings.value("window/geometry"); splitstate=self.settings.value("window/split")
  if geometry: self.restoreGeometry(geometry)
  if splitstate: self.split.restoreState(splitstate)
  self.update_label=QLabel(tr("Mises à jour : en attente")); l.addWidget(self.update_label); self.update_progress=QProgressBar(); self.update_progress.hide(); l.addWidget(self.update_progress)
  self.update_busy=False; self.update_events=queue.Queue(); self.update_timer=QTimer(self); self.update_timer.timeout.connect(self.poll_updates); self.update_timer.start(300)
  self.startup_check=QTimer(self)
  self.startup_check.setSingleShot(True)
  self.startup_check.timeout.connect(lambda:self.check_updates(False))
  if self.settings.value("updates/enabled",True,type=bool): self.startup_check.start(1500)
 def build_actions(self,l):
  self.menu=QMenuBar(self); l.setMenuBar(self.menu)
  self.toolbar=QToolBar(self); self.toolbar.setIconSize(QSize(16,16)); l.insertWidget(0,self.toolbar)
  menus={name:self.menu.addMenu(tr(name)) for name in ('Fichier','Indexation','Outils','Affichage','Aide')}
  self.actions={}
  def add(menu,title,fn,shortcut=None,tool=False):
   a=QAction(action_icon(title),tr(title),self); a.triggered.connect(lambda checked=False:fn()); a.setToolTip(tr(title)); menus[menu].addAction(a); self.actions[title]=a
   if shortcut: a.setShortcut(QKeySequence(shortcut)); a.setToolTip(tr(title)+' ('+shortcut+')'); self.addAction(a)
   if tool: self.toolbar.addAction(a)
   return a
  self.go=add('Indexation','Indexer / Actualiser',self.start,'F5',True); self.cancel=add('Indexation','Arrêter',self.request_stop,None,True); self.cancel.setEnabled(False); self.toolbar.addSeparator()
  add('Fichier','Prévisualiser',self.preview,'Ctrl+P',True); add('Fichier','Ouvrir',lambda:self.open(False),'Ctrl+O',True); add('Fichier','Dossier',lambda:self.open(True),None,True); self.toolbar.addSeparator(); add('Fichier','Exporter CSV',self.export,'Ctrl+E',True); add('Fichier','Quitter',self.close,'Ctrl+Q')
  add('Indexation','Statistiques',self.stats,None,True)
  add('Outils','Doublons SHA-256',self.dupes,None,True); self.toolbar.addSeparator(); add('Outils','Réglages',self.preferences,None,True)
  add('Aide','Rechercher une mise à jour',lambda:self.check_updates(True)); add('Aide','GitHub',lambda:__import__('webbrowser').open('https://github.com/'+updater.REPO)); add('Aide','À propos',self.about)
  add("Affichage","Réinitialiser les dimensions",self.reset_columns)
  self.remove_action=add("Fichier","Supprimer les fichiers…",self.delete_selected)
  self.remove_key=QShortcut(QKeySequence("Delete"),self.table)
  self.remove_key.setContext(Qt.WidgetShortcut)
  self.remove_key.activated.connect(self.delete_selected)
  self.show_toolbar=menus['Affichage'].addAction(tr('Afficher la barre d’outils')); self.show_toolbar.setCheckable(True); self.show_toolbar.setChecked(self.settings.value('ui/toolbar',True,type=bool)); self.show_toolbar.toggled.connect(self.toolbar_visibility)
  self.show_preview=menus['Affichage'].addAction(tr('Volet de prévisualisation')); self.show_preview.setCheckable(True); self.show_preview.setChecked(True); self.show_preview.toggled.connect(self.preview_panel.setVisible)
  self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu); self.table.customContextMenuRequested.connect(self.context_actions); self.table.itemSelectionChanged.connect(self.sync_actions)
  self.toolbar.widgetForAction(self.go).setObjectName('primary')
  self.toolbar.widgetForAction(self.cancel).setObjectName('stop')
  self.apply_toolbar(); self.sync_actions()
 def toolbar_visibility(self,value):
  self.settings.setValue('ui/toolbar',value); self.toolbar.setVisible(value)
 def apply_toolbar(self):
  mode=self.settings.value('ui/toolbar_mode','compact'); self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly if mode=='icons' else Qt.ToolButtonStyle.ToolButtonTextBesideIcon); self.toolbar.setIconSize(QSize(22,22) if mode=='normal' else QSize(16,16)); self.toolbar_visibility(self.settings.value('ui/toolbar',True,type=bool))
 def sync_actions(self):
  self.remove_action.setEnabled(self.go.isEnabled() and self.table.selectionModel().hasSelection())
  selected=self.table.currentRow()>=0 and self.table.item(self.table.currentRow(),4) is not None
  for name in ('Prévisualiser','Ouvrir','Dossier'): self.actions[name].setEnabled(selected)
  self.browse.setEnabled(self.root.isEnabled()); self.actions['Doublons SHA-256'].setEnabled(self.go.isEnabled())
 def context_actions(self,pos):
  item=self.table.itemAt(pos)
  if item is None:return
  if not item.isSelected(): self.table.selectRow(item.row())
  menu=QMenu(self)
  for name in ('Prévisualiser','Ouvrir','Dossier'): menu.addAction(self.actions[name])
  menu.addSeparator()
  menu.addAction(self.remove_action)
  menu.exec(self.table.viewport().mapToGlobal(pos))
 def resize_rows(self,index,old,height):
  v=self.table.verticalHeader()
  v.blockSignals(True)
  try:
   height=max(20,min(height,160))
   v.setDefaultSectionSize(height)
   v.resizeSection(index,height)
   self.settings.setValue("table/height",height)
  finally: v.blockSignals(False)
 def reset_columns(self):
  for col,width in enumerate((220,95,105,155,455,125)): self.table.setColumnWidth(col,width)
  self.table.verticalHeader().setDefaultSectionSize(30)
  if self.table.rowCount(): self.resize_rows(0,0,30)
 def confirm_removal(self,rows):
  d=QDialog(self)
  d.setWindowTitle(tr("Supprimer les fichiers…"))
  d.resize(760,390)
  layout=QVBoxLayout(d)
  warning=QLabel(tr("Supprimer définitivement ces fichiers du disque ou du NAS ? La corbeille Windows ne sera pas utilisée."))
  warning.setWordWrap(True)
  layout.addWidget(warning)
  paths=QPlainTextEdit()
  paths.setReadOnly(True)
  paths.setPlainText("\n".join(r[0] for r in rows))
  layout.addWidget(paths)
  word=tr("SUPPRIMER")
  layout.addWidget(QLabel(tr("Pour confirmer, saisissez ")+word))
  entry=QLineEdit()
  layout.addWidget(entry)
  buttons=QHBoxLayout()
  buttons.addStretch()
  cancel=QPushButton(tr("Annuler"))
  cancel.clicked.connect(d.reject)
  cancel.setDefault(True)
  buttons.addWidget(cancel)
  remove=QPushButton(tr("Supprimer")+" ("+str(len(rows))+")")
  remove.setAutoDefault(False)
  remove.setStyleSheet("QPushButton:enabled{background:#a22b40;color:white}")
  remove.setEnabled(False)
  entry.textChanged.connect(lambda t:remove.setEnabled(t==word))
  remove.clicked.connect(d.accept)
  buttons.addWidget(remove)
  layout.addLayout(buttons)
  entry.setFocus()
  return d.exec()==QDialog.Accepted
 def delete_selected(self):
  import removal
  if not self.go.isEnabled() or self.debounce.isActive(): return
  rows=tuple(self.rows[i.row()] for i in self.table.selectionModel().selectedRows())
  if not rows:return
  root=self.rootpath()
  if not self.confirm_removal(rows) or not self.go.isEnabled() or root!=self.rootpath():return
  self.stop_media()
  self.hover_timer.stop()
  self.preview_wanted=None
  self.stop.clear()
  self.go.setEnabled(False)
  self.root.setEnabled(False)
  self.cancel.setEnabled(True)
  self.progress.show()
  self.sync_actions()
  self.worker=threading.Thread(target=removal.run,args=(connect,root,rows,self.stop,self.events),daemon=True)
  self.worker.start()
 def about(self):
  box=QMessageBox(self); box.setWindowTitle(tr("À propos")); box.setTextFormat(Qt.TextFormat.RichText); box.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction); box.setText("<b>File Indexer "+updater.VERSION+"</b><br>"+tr("Recherche et prévisualisation locale et réseau")+"<br><a href=\"https://github.com/"+updater.REPO+"\">GitHub</a><br>"+tr("Licence du projet à confirmer avant publication.")); box.setIconPixmap(self.windowIcon().pixmap(64,64)); box.exec()
 def preferences(self):
  global DB, LOG_DIR
  d=QDialog(self); d.setWindowTitle(tr('Réglages')); d.resize(720,440); layout=QVBoxLayout(d); tabs=QTabWidget(); layout.addWidget(tabs)
  def tab(name):
   w=QWidget(); l=QVBoxLayout(w); tabs.addTab(w,name); return l
  general=tab(tr('Général')); hover=QCheckBox(tr('Prévisualiser au survol de la souris')); hover.setChecked(self.hover.isChecked()); general.addWidget(hover); general.addWidget(QLabel(tr('Le clic reste actif même si le survol est désactivé.'))); general.addStretch()
  language=QComboBox(); language.addItem('Français','fr'); language.addItem('English','en'); language.setCurrentIndex(1 if LANG=='en' else 0); general.addWidget(QLabel(tr('Langue (redémarrage requis)'))); general.addWidget(language)
  display=tab(tr('Affichage')); toolbar_visible=QCheckBox(tr('Afficher la barre d’outils')); toolbar_visible.setChecked(self.show_toolbar.isChecked()); display.addWidget(toolbar_visible); toolbar_mode=QComboBox()
  for label,value in [('Compacte','compact'),('Icônes seules','icons'),('Standard','normal')]: toolbar_mode.addItem(tr(label),value)
  toolbar_mode.setCurrentIndex(max(0,toolbar_mode.findData(self.settings.value('ui/toolbar_mode','compact')))); display.addWidget(toolbar_mode)
  display.addWidget(QLabel(tr("Résultats par page")))
  sizes=QSpinBox()
  sizes.setObjectName("resultsPerPage")
  sizes.setRange(1,20000)
  sizes.setValue(self.page_size)
  sizes.setAccelerated(True)
  sizes.setSuffix("   (1 – 20 000)")
  display.addWidget(sizes)
  display.addWidget(QLabel(tr("Les grandes pages peuvent ralentir l’affichage. Le CSV exporte la page visible.")))
  display.addStretch()
  updates=tab(tr('Mises à jour')); enabled=QCheckBox(tr('Vérifier au démarrage')); enabled.setChecked(self.settings.value('updates/enabled',True,type=bool)); automatic=QCheckBox(tr('Installer automatiquement')); automatic.setChecked(self.settings.value('updates/auto',False,type=bool)); automatic.setChecked(False); automatic.setEnabled(False); automatic.setToolTip(tr('Installation automatique suspendue : signature requise.')); updates.addWidget(enabled); updates.addWidget(automatic); updates.addWidget(QLabel('GitHub: '+updater.REPO+' — '+updater.VERSION)); check=QPushButton(tr('Rechercher une mise à jour')); check.clicked.connect(lambda:self.check_updates(True)); updates.addWidget(check); updates.addStretch()
  storage=tab(tr('Stockage et journaux'))
  def pathfield(label,value,file):
   storage.addWidget(QLabel(label)); row=QHBoxLayout(); field=QLineEdit(str(value)); row.addWidget(field); b=QPushButton(tr('Parcourir…')); row.addWidget(b); storage.addLayout(row)
   def browse():
    v=QFileDialog.getSaveFileName(d,label,field.text(),'SQLite (*.sqlite3 *.db)')[0] if file else QFileDialog.getExistingDirectory(d,label,field.text())
    if v: field.setText(v)
   b.clicked.connect(browse); return field
  db=pathfield(tr('Fichier de base SQLite'),DB,True); logs=pathfield(tr('Dossier des journaux (media.log et application.log)'),LOG_DIR,False)
  storage.addWidget(QLabel(tr('Les changements de stockage prennent effet au redémarrage.\nUne nouvelle destination SQLite reçoit une copie cohérente de l’index.\nUtilise de préférence un disque local, pas un partage SMB.'))); storage.addStretch()
  media=tab(tr('Multimédia')); media.addWidget(QLabel(tr('Mode de décodage vidéo (prochaine lecture)'))); decoder=QComboBox();
  for i in range(self.decoder.count()): decoder.addItem(self.decoder.itemText(i),self.decoder.itemData(i))
  decoder.setCurrentIndex(self.decoder.currentIndex()); media.addWidget(decoder); fallback=QCheckBox(tr('Repli automatique vers le CPU')); fallback.setChecked(self.settings.value('media/fallback',True,type=bool)); media.addWidget(fallback); media.addStretch()
  maintenance=tab(tr('Maintenance')); b=QPushButton(tr('Ouvrir le dossier des journaux actif')); b.clicked.connect(lambda:os.startfile(str(LOG_DIR))); maintenance.addWidget(b); b=QPushButton(tr('Ouvrir le dossier de la base active')); b.clicked.connect(lambda:os.startfile(str(DB.parent))); maintenance.addWidget(b); maintenance.addStretch()
  buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel); layout.addWidget(buttons); buttons.rejected.connect(d.reject); buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr('Enregistrer')); buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('Annuler'))
  def save():
   try:
    if not db.text().strip() or not logs.text().strip(): raise ValueError('Les chemins ne peuvent pas être vides.')
    target=Path(db.text()).expanduser().resolve(); logtarget=Path(logs.text()).expanduser().resolve()
    if target!=DB.resolve():
     if self.worker and self.worker.is_alive(): raise ValueError('Attends la fin de l’indexation ou de la recherche de doublons.')
     if target.exists(): raise ValueError('La destination existe déjà. Choisis un nouveau fichier pour éviter tout écrasement.')
     target.parent.mkdir(parents=True,exist_ok=True)
    logtarget.mkdir(parents=True,exist_ok=True)
    import tempfile
    with tempfile.NamedTemporaryFile(dir=logtarget): pass
    if target!=DB.resolve():
     if QMessageBox.question(d,tr('Copier la base'),tr('Copier l’index actuel vers ce nouveau fichier ? L’original sera conservé.'))!=QMessageBox.StandardButton.Yes: return
     with target.open('xb'): pass
     try:
      dest=sqlite3.connect(target)
      try: self.c.backup(dest)
      finally: dest.close()
     except Exception:
      target.unlink(missing_ok=True); raise
    if sizes.value()!=self.page_size:
     self.page_size=sizes.value()
     self.settings.setValue("ui/page_size",self.page_size)
     self.refresh()
    self.settings.setValue('ui/toolbar_mode' ,toolbar_mode.currentData()); self.show_toolbar.setChecked(toolbar_visible.isChecked()); self.apply_toolbar()
    self.settings.setValue('ui/language',language.currentData()); self.settings.setValue('updates/enabled',enabled.isChecked()); self.settings.setValue('updates/auto',enabled.isChecked() and automatic.isChecked())
    if language.currentData()!=LANG: QMessageBox.information(d,tr('Redémarrage requis'),tr('La langue sera appliquée au prochain démarrage.'))
    self.settings.setValue('storage/db',str(target)); self.settings.setValue('storage/logs',str(logtarget)); self.settings.setValue('media/fallback',fallback.isChecked()); self.hover.setChecked(hover.isChecked()); self.decoder.setCurrentIndex(decoder.currentIndex()); self.settings.sync()
    if target!=DB.resolve() or logtarget!=LOG_DIR.resolve():
     self.auto_timer.stop(); self.auto.setCurrentIndex(0); self.go.setEnabled(False); self.sync_actions(); QMessageBox.information(d,tr('Redémarrage requis'),tr('Ferme puis relance le logiciel avant de poursuivre l’indexation.'))
    d.accept()
   except Exception as e: QMessageBox.warning(d,tr('Réglages'),str(e))
  buttons.accepted.connect(save); d.exec()
 def check_updates(self,manual):
  if self.update_busy: return
  self.update_busy=True; self.update_label.setText(tr("Recherche de mise à jour…"))
  def job():
   try: self.update_events.put(('checked',updater.check(),manual))
   except updater.ReleaseUnavailable: self.update_events.put(('unavailable',None,manual))
   except Exception as e: self.update_events.put(('error',str(e),manual))
  threading.Thread(target=job,daemon=True).start()
 def poll_updates(self):
  try: kind,value,manual=self.update_events.get_nowait()
  except queue.Empty: return
  if kind=='progress':
   done,total=value; self.update_progress.show(); self.update_progress.setRange(0,100 if total else 0); self.update_progress.setValue(min(100,int(done*100/total)) if total else 0); return
  self.update_busy=False; self.update_progress.hide()
  if kind=='unavailable':
   msg=tr('Aucune release publique accessible sur GitHub.')
   self.update_label.setText(msg); self.update_label.setToolTip('https://github.com/'+updater.REPO+'/releases')
   if manual: QMessageBox.information(self,tr('Mises à jour'),msg)
   return
  if kind=='error':
   self.update_label.setText(tr('Erreur de mise à jour')); self.update_label.setToolTip(value)
   import logging
   logging.getLogger('application').warning('Update: %s',value)
   if manual: QMessageBox.warning(self,tr('Mises à jour'),value)
   return
  if kind=='checked':
   if not value:
    self.update_label.setText(tr("Aucune mise à jour disponible."))
    if manual: QMessageBox.information(self,tr('Mises à jour'),tr('Aucune mise à jour disponible.'))
    return
   self.update_label.setText(tr('Version disponible : ')+value[0])
   self.show_update_dialog(value)
 def show_update_dialog(self,info):
  box=QMessageBox(self)
  box.setIcon(QMessageBox.Icon.Information)
  box.setWindowTitle(tr('Une mise \u00e0 jour est disponible !'))
  box.setText(tr('Version install\u00e9e : ')+updater.VERSION+'\n'+tr('Nouvelle version : ')+info[0])
  if info[1] and info[2]:
   download=box.addButton(tr('T\u00e9l\u00e9charger'),QMessageBox.ButtonRole.ActionRole)
   install=box.addButton(tr('T\u00e9l\u00e9charger et installer'),QMessageBox.ButtonRole.ActionRole)
   install.setEnabled(False)
   install.setToolTip(tr('Installation suspendue : signature requise.'))
  else:
   box.setInformativeText(tr('Cette version est disponible uniquement sous forme de sources.'))
   download=box.addButton(tr('Ouvrir GitHub'),QMessageBox.ButtonRole.ActionRole)
  later=box.addButton(tr('Plus tard'),QMessageBox.ButtonRole.RejectRole)
  box.setDefaultButton(later)
  box.setEscapeButton(later)
  box.exec()
  if box.clickedButton()==download:
   __import__('webbrowser').open('https://github.com/'+updater.REPO+'/releases')
 def schedule(self,i):
  self.auto_timer.stop()
  if i: self.auto_timer.start(self.auto.itemData(i)*60000)
 def report(self,title,txt):
  d=QDialog(self); d.setWindowTitle(title); d.resize(850,550); l=QVBoxLayout(d); t=QPlainTextEdit(txt); t.setReadOnly(True); l.addWidget(t); d.exec()
 def stats(self):
  rows=self.c.execute('SELECT ext,count(*),total(size) FROM files WHERE root=? GROUP BY ext ORDER BY total(size) DESC',(self.rootpath(),)).fetchall(); self.report(tr('Statistiques de l’index'),f'{sum(r[1] for r in rows):,} fichiers • {fmt_size(sum(r[2] for r in rows))} (taille logique)\n\n'+'\n'.join(f'{e or "Sans extension"}: {n:,} fichiers • {fmt_size(s)}' for e,n,s in rows))
 def dupes(self):
  if self.worker and self.worker.is_alive(): return
  d=QDialog(self); d.setWindowTitle(tr('Doublons SHA-256')); l=QVBoxLayout(d)
  fields=[]
  for label in ('Dossier à analyser (vide = tout)','Second dossier à comparer (facultatif)','Extension (facultative)'):
   l.addWidget(QLabel(tr(label))); f=QLineEdit(); fields.append(f)
   if len(fields)<=2:
    row=QHBoxLayout(); row.addWidget(f,1); browse=QPushButton(tr('Parcourir…')); decorate(browse,'Dossier'); row.addWidget(browse); l.addLayout(row)
    def choose(checked=False,field=f):
     initial=field.text().strip() or self.root.text().strip()
     path=QFileDialog.getExistingDirectory(d,tr('Parcourir…'),initial if os.path.isdir(initial) else str(Path.home()))
     if path: field.setText(os.path.normpath(path))
    browse.clicked.connect(choose)
   else: l.addWidget(f)
  size_row=QHBoxLayout(); l.addLayout(size_row); minimum,unit=filter_ui.size_controls(size_row,tr)
  cache=QCheckBox(tr('Réutiliser les empreintes (taille et dates inchangées)')); cache.setChecked(self.settings.value('duplicates/cache',False,type=bool)); l.addWidget(cache)
  buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); l.addWidget(buttons); buttons.accepted.connect(d.accept); buttons.rejected.connect(d.reject)
  buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr('OK')); buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('Annuler'))
  if not d.exec():return
  if fields[1].text().strip() and not fields[0].text().strip():
   QMessageBox.warning(self,tr('Doublons'),tr('Indique les deux dossiers à comparer.')); return
  self.settings.setValue('duplicates/cache',cache.isChecked()); self.stop.clear(); self.cancel.setEnabled(True); self.go.setEnabled(False); self.root.setEnabled(False); self.progress.show(); self.worker=threading.Thread(target=duplicates,args=(self.rootpath(),self.stop,self.events,fields[0].text().strip(),fields[2].text(),filter_ui.byte_limit(minimum,unit),cache.isChecked(),fields[1].text().strip()),daemon=True); self.worker.start(); self.sync_actions()
 def duplicate_report(self,result):
  groups,errors,partial=result; d=QDialog(self); d.setWindowTitle(tr('Doublons SHA-256')); d.resize(950,550); l=QVBoxLayout(d)
  l.addWidget(QLabel(tr('Analyse partielle' if partial else 'Analyse terminée')+f' • {errors} '+tr('erreurs')))
  l.addWidget(QLabel(tr('Groupes')+f' : {len(groups)} • '+tr('Fichiers')+f' : {sum(len(paths) for _,_,paths in groups)} • '+tr('Espace logique récupérable estimé')+' : '+fmt_size(sum(size*(len(paths)-1) for size,_,paths in groups))))
  table=QTableWidget(0,3); table.setHorizontalHeaderLabels([tr('Groupes'),tr('Taille'),tr('Chemin')]); table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive); table.setColumnWidth(2,550); table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers); table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows); l.addWidget(table)
  for i,(size,digest,paths) in enumerate(groups,1):
   for path in paths:
    row=table.rowCount(); table.insertRow(row)
    for col,value in enumerate((str(i),fmt_size(size),path)): table.setItem(row,col,QTableWidgetItem(value))
  def selected():
   item=table.item(table.currentRow(),2); return item.text() if item else None
  def preview_selected():
   path=selected()
   if path: d.accept(); self.preview_panel.show(); self.show_preview.setChecked(True); self.request_preview(path,play=True)
  def folder():
   path=selected()
   if path: subprocess.Popen(['explorer.exe','/select,',path])
  def export_groups():
   path,_=QFileDialog.getSaveFileName(d,tr('Exporter les résultats'),'','CSV (*.csv)')
   if path:
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
     w=csv.writer(f,delimiter=';'); w.writerow(['Group','Bytes','SHA256','Path'])
     for i,(size,digest,paths) in enumerate(groups,1):
      for p in paths: w.writerow([i,size,digest,"'"+p if p.startswith(('=','+','-','@','\t','\r')) else p])
  r=QHBoxLayout(); l.addLayout(r); actions=[]
  for title,fn in [('Prévisualiser',preview_selected),('Dossier',folder),('Exporter CSV',export_groups)]:
   b=QPushButton(tr(title)); decorate(b,title); b.clicked.connect(fn); r.addWidget(b); actions.append(b)
  def sync():
   actions[0].setEnabled(bool(selected())); actions[1].setEnabled(bool(selected())); actions[2].setEnabled(bool(groups))
  table.itemSelectionChanged.connect(sync); table.currentCellChanged.connect(lambda *_:sync()); sync()
  d.exec()
 def browse_root(self):
  if not self.root.isEnabled(): return
  initial=self.root.text().strip()
  if not os.path.isdir(initial): initial=str(Path.home())
  path=QFileDialog.getExistingDirectory(self,tr('Parcourir…'),initial)
  if path:
   self.root.setText(os.path.normpath(path))
   self.save_root()
 def save_root(self):
  path=self.root.text().strip()
  if path:
   self.settings.setValue('index/root',path)
   self.settings.sync()
 def rootpath(self): return os.path.normcase(os.path.abspath(self.root.text().strip()))
 def start(self):
  if not self.go.isEnabled(): return
  if self.worker and self.worker.is_alive(): return
  self.settings.setValue('index/root',self.root.text().strip()); self.stop.clear(); self.cancel.setEnabled(True); self.go.setEnabled(False); self.root.setEnabled(False); self.status.setText(tr('Indexation en cours…')); self.progress.show(); self.worker=threading.Thread(target=scan,args=(self.rootpath(),self.content.isChecked(),self.stop,self.events),daemon=True); self.worker.start(); self.sync_actions()
 def request_stop(self):
  self.stop.set(); self.cancel.setEnabled(False); self.status.setText(tr("Arrêt demandé…")); self.sync_actions()
 def poll(self):
  while not self.events.empty():
   kind,msg=self.events.get();
   if kind=="deleted":
    removed,total,failures=msg
    self.cancel.setEnabled(False)
    self.progress.hide()
    self.go.setEnabled(True)
    self.root.setEnabled(True)
    self.refresh(self.current_page)
    self.status.setText(tr("Fichiers supprimés")+f" : {removed} / {total}")
    if failures:self.report(tr("Échecs de suppression"),"\n".join(failures))
    continue
   if kind != "duplicates" and (not self.stop.is_set() or kind != "progress"): self.status.setText(msg)
   if kind in ('done','duplicates'):
    self.cancel.setEnabled(False); self.progress.hide(); self.go.setEnabled(True); self.root.setEnabled(True); self.refresh()
    self.sync_actions()
    if kind=='duplicates': self.status.setText(tr('Analyse des doublons terminée')); self.duplicate_report(msg)
 def sort_results(self,column):
  header=self.table.horizontalHeader()
  descending=not self.descending if column==self.sort_column else column in (2,3)
  self.sort_column,self.descending=column,descending
  header.setSortIndicator(column,Qt.DescendingOrder if descending else Qt.AscendingOrder)
  self.debounce.stop()
  self.refresh()
  self.table.scrollToTop()
 def build_pages(self,layout):
  try: n=int(self.settings.value("ui/page_size",5000))
  except (TypeError,ValueError,OverflowError): n=5000
  self.page_size=n if 1<=n<=20000 else 5000
  self.current_page=self.last_page=1
  bar=QHBoxLayout()
  layout.addLayout(bar)
  bar.addWidget(self.count,1)
  def button(label,fn):
   b=QPushButton(tr(label))
   b.clicked.connect(lambda _:self.goto_page(fn()))
   bar.addWidget(b)
   return b
  self.first_btn=button("«",lambda:1)
  self.first_btn.setToolTip(tr("Première page"))
  self.back_btn=button("‹ Précédente",lambda:self.current_page-1)
  bar.addWidget(QLabel(tr("Page")))
  self.page_number=QSpinBox()
  self.page_number.setKeyboardTracking(False)
  self.page_number.setMinimumWidth(75)
  self.page_number.valueChanged.connect(self.goto_page)
  bar.addWidget(self.page_number)
  self.page_total=QLabel()
  bar.addWidget(self.page_total)
  self.forward_btn=button("Suivante ›",lambda:self.current_page+1)
  self.last_btn=button("»",lambda:self.last_page)
  self.last_btn.setToolTip(tr("Dernière page"))
 def goto_page(self,page):
  if self.debounce.isActive():
   self.debounce.stop()
   page=1
  self.refresh(page)
 def update_pages(self,count):
  self.last_page=max(1,(count+self.page_size-1)//self.page_size)
  self.page_number.blockSignals(True)
  self.page_number.setRange(1,self.last_page)
  self.page_number.setValue(self.current_page)
  self.page_number.blockSignals(False)
  self.page_number.setEnabled(self.last_page>1)
  self.page_total.setText(f"/ {self.last_page}")
  for b in (self.first_btn,self.back_btn): b.setEnabled(self.current_page>1)
  for b in (self.forward_btn,self.last_btn): b.setEnabled(self.current_page<self.last_page)
  offset=(self.current_page-1)*self.page_size
  fmt=lambda n:f"{n:,}".replace(","," ")
  self.count.setText(tr("{a}–{b} sur {n} résultats").format(a=fmt(offset+1 if count else 0),b=fmt(offset+len(self.rows)),n=fmt(count)))
 def refresh(self,page=1):
  self.stop_media(); self.hover_timer.stop(); self.hover_path=None; self.preview_wanted=None; self.preview_shown=None; self.preview_image=None; self.preview_scroll.hide(); self.preview_text.show(); self.preview_text.clear(); self.preview_info.setText(tr("Sélectionne un fichier")); self.page.clear(); self.prev.setEnabled(False); self.next.setEnabled(False); self.table.blockSignals(True)
  try:
   header=self.table.horizontalHeader()
   self.table.clearSelection()
   self.table.setCurrentCell(-1,-1)
   self.rows,matches,self.current_page=find(self.c,self.rootpath(),self.q.text(),self.ext.text(),self.body.isChecked(),(["Tous"]+list(CATS))[self.cat.currentIndex()],period=self.period,min_bytes=filter_ui.byte_limit(self.minimum,self.unit),column=header.sortIndicatorSection(),descending=header.sortIndicatorOrder()==Qt.DescendingOrder,limit=self.page_size,page=page,paged=True); self.table.setRowCount(len(self.rows))
   for i,(p,n,e,s,m,t) in enumerate(self.rows):
    for j,v in enumerate([n,e,fmt_size(s),fmt_date(m),p,t]): self.table.setItem(i,j,SortItem(v, (s if s is not None else -1) if j==2 else (m if m is not None else -2**63) if j==3 else v.casefold()))
   self.update_pages(matches)
   self.table.scrollToTop()
  except Exception as e:
   self.rows=[]
   self.table.setRowCount(0)
   self.current_page=1
   self.update_pages(0)
   self.count.setText(str(e))
  finally: self.table.blockSignals(False); self.sync_actions()
 def setup_preview(self,l):
  self.preview_out=queue.Queue(); self.preview_busy=False; self.preview_wanted=None; self.preview_shown=None; self.preview_image=None; self.hover_path=None
  self.split=QSplitter(Qt.Orientation.Horizontal); panel=QWidget(); panel.setMinimumWidth(220); pl=QVBoxLayout(panel)
  pl.addWidget(QLabel(tr('PRÉVISUALISATION'))); self.settings=QSettings('FileIndexer','FileIndexer'); self.hover=QCheckBox(tr('Prévisualiser au survol de la souris'),self); self.hover.setChecked(self.settings.value('preview/hover',True,type=bool)); self.hover.setToolTip(tr('Désactive uniquement les aperçus automatiques ; le clic reste actif.')); self.hover.hide()
  self.preview_info=QLabel(tr('Sélectionne un fichier')); self.preview_info.setWordWrap(True); pl.addWidget(self.preview_info)
  self.office_engine=QComboBox(); self.office_engine.addItem(tr("Aperçu intégré"),"native"); self.office_engine.addItem("LibreOffice (PDF)","libreoffice"); self.office_engine.setCurrentIndex(1 if self.settings.value("preview/office","native")=="libreoffice" else 0); pl.addWidget(self.office_engine); self.office_engine.currentIndexChanged.connect(self.change_office_engine)
  self.preview_text=QTextBrowser(); self.preview_text.setOpenLinks(False); self.preview_text.setOpenExternalLinks(False); self.preview_text.setReadOnly(True); self.preview_text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded); pl.addWidget(self.preview_text,1)
  self.preview_scroll=QScrollArea(); self.preview_scroll.setWidgetResizable(True); self.preview_label=QLabel(); self.preview_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop); self.preview_scroll.setWidget(self.preview_label); pl.addWidget(self.preview_scroll,1); self.preview_scroll.hide()
  self.media_panel=QWidget(); ml=QVBoxLayout(self.media_panel); self.video=QWidget(); self.video.setAttribute(Qt.WidgetAttribute.WA_NativeWindow); self.video.setMinimumHeight(160); self.video.setStyleSheet('background:black'); ml.addWidget(self.video,1)
  self.seek=QSlider(Qt.Orientation.Horizontal); self.seek.setRange(0,1000); ml.addWidget(self.seek); self.media_time=QLabel('00:00 / 00:00'); ml.addWidget(self.media_time)
  controls=QHBoxLayout(); self.play_button=QPushButton(tr('Lecture / Pause')); self.stop_button=QPushButton('Stop'); controls.addWidget(self.play_button); controls.addWidget(self.stop_button); ml.addLayout(controls)
  self.volume=QSlider(Qt.Orientation.Horizontal); self.volume.setRange(0,100); self.volume.setValue(self.settings.value('media/volume',50,type=int)); ml.addWidget(QLabel('Volume')); ml.addWidget(self.volume); pl.addWidget(self.media_panel,1); self.media_panel.hide()
  self.decoder=QComboBox(self); self.decoder.addItem(tr('GPU automatique'),'any'); self.decoder.addItem('Direct3D 11','d3d11va'); self.decoder.addItem('DXVA2','dxva2'); self.decoder.addItem(tr('CPU (logiciel)'),'none'); self.decoder.setCurrentIndex(max(0,self.decoder.findData(self.settings.value('media/decoder','any')))); self.decoder.setToolTip(tr('Appliqué à la prochaine lecture')); self.decoder.hide(); self.decoder.currentIndexChanged.connect(lambda _:self.settings.setValue('media/decoder',self.decoder.currentData()))
  self.full_button=QPushButton(tr('Plein écran')); self.mute=QCheckBox(tr('Couper le son')); self.mute.setChecked(self.settings.value('media/mute',False,type=bool)); ml.addWidget(self.mute); ml.addWidget(self.full_button); self.full_button.clicked.connect(self.toggle_fullscreen); self.mute.toggled.connect(self.mute_media)
  self.full_dialog=None; self.media_layout=ml; self.preview_layout=pl; self.fallback=False; self.active_decoder=None; self.resume_ms=0
  self.vlc_instance=None; self.player=None; self.media_path=None; self.media_obj=None; self.vlc_dll=None
  decorate(self.play_button,"Lecture / Pause"); decorate(self.stop_button,"Stop"); decorate(self.full_button,"Plein écran"); self.play_button.clicked.connect(self.toggle_media); self.stop_button.clicked.connect(self.pause_stop_media); self.seek.sliderReleased.connect(self.seek_media); self.volume.valueChanged.connect(self.volume_media)
  self.escape_shortcut=QShortcut(QKeySequence("Escape"),self); self.escape_shortcut.activated.connect(self.exit_fullscreen)
  self.media_timer=QTimer(self); self.media_timer.timeout.connect(self.update_media); self.media_timer.start(300)
  nav=QHBoxLayout(); self.prev=QPushButton('◀'); self.next=QPushButton('▶'); self.page=QLabel(); nav.addWidget(self.prev); nav.addWidget(self.page,1); nav.addWidget(self.next); pl.addLayout(nav); self.prev.setEnabled(False); self.next.setEnabled(False)
  self.prev.clicked.connect(lambda:self.preview_page(-1)); self.next.clicked.connect(lambda:self.preview_page(1))
  self.preview_panel=panel; self.split.addWidget(panel); self.split.addWidget(self.table); self.split.setSizes([400,1000]); self.split.setStretchFactor(1,1); l.addWidget(self.split,1)
  self.hover_timer=QTimer(self); self.hover_timer.setSingleShot(True); self.hover_timer.timeout.connect(self.hover_preview)
  self.table.setMouseTracking(True); self.table.viewport().setMouseTracking(True); self.table.viewport().installEventFilter(self); self.table.cellEntered.connect(self.hover_enter); self.table.cellClicked.connect(lambda *_:self.preview()); self.hover.toggled.connect(self.set_hover_enabled)
  self.preview_timer=QTimer(self); self.preview_timer.timeout.connect(self.preview_poll); self.preview_timer.start(100); self.split.splitterMoved.connect(lambda *_:self.fit_preview())
 def eventFilter(self,obj,event):
  if obj is self.table.viewport() and event.type()==QEvent.Type.Leave: self.hover_timer.stop(); self.hover_path=None
  return super().eventFilter(obj,event)
 def set_hover_enabled(self,enabled):
  self.settings.setValue('preview/hover',enabled); self.settings.sync(); self.hover_timer.stop(); self.hover_path=None
  if not enabled and getattr(self,'preview_from_hover',False):
   self.preview_wanted=None; self.preview_shown=None; self.preview_image=None; self.preview_scroll.hide(); self.preview_text.show(); self.preview_text.clear(); self.preview_info.setText(tr('Clique sur un fichier pour le prévisualiser')); self.page.clear(); self.prev.setEnabled(False); self.next.setEnabled(False); self.preview_from_hover=False
 def hover_enter(self,row,col):
  item=self.table.item(row,4); path=item.text() if item else None
  if self.hover.isChecked() and path and path!=self.hover_path:
   self.hover_path=path; self.hover_timer.start(500)
 def hover_preview(self):
  if self.hover.isChecked() and self.hover_path and not self.media_path: self.request_preview(self.hover_path,from_hover=True)
 def preview(self):
  self.hover_timer.stop(); self.hover_path=None; i=self.table.currentRow(); item=self.table.item(i,4) if i>=0 else None
  if item: self.show_preview.setChecked(True); self.request_preview(item.text(),play=True)
 def change_office_engine(self,*_):
  self.settings.setValue("preview/office",self.office_engine.currentData()); req=self.preview_wanted
  if req: self.preview_wanted=None; self.request_preview(req[0],req[1])
 def request_preview(self,p,pos=0,play=False,from_hover=False):
  self.preview_from_hover=from_hover
  if Path(p).suffix.lower() in MEDIA:
   if play and self.media_path==p: return
   self.stop_media(); self.preview_wanted=None; self.preview_shown=None; self.preview_image=None; self.preview_scroll.hide(); self.preview_text.show(); self.prev.setEnabled(False); self.next.setEnabled(False); self.page.clear(); self.preview_info.setText(Path(p).name)
   self.preview_text.setPlainText(tr('Fichier multimédia — clique pour lire avec VLC.'))
   if play: self.start_media(p)
   return
  self.stop_media()
  engine=self.office_engine.currentData()
  legacy=Path(p).suffix.lower() in office_preview.LEGACY and bool(office_preview.libreoffice())
  self.office_engine.setEnabled(not legacy)
  if legacy: engine="libreoffice"
  req=(p,pos,engine)
  if req==self.preview_wanted: return
  self.preview_wanted=req; self.preview_info.setText(Path(p).name+tr(' — chargement…')); self.preview_image=None; self.preview_scroll.hide(); self.preview_text.show(); self.preview_text.setPlainText(tr('Chargement…')); self.prev.setEnabled(False); self.next.setEnabled(False); self.page.clear(); self.launch_preview()
 def toggle_fullscreen(self):
  if self.full_dialog is not None: self.exit_fullscreen(); return
  if not self.media_path: return
  # Keep the native video HWND unchanged: expand the existing main window.
  self.full_dialog=True; self.normal_geometry=self.saveGeometry(); self.hidden_widgets=[]
  for w in self.findChildren(QWidget,options=Qt.FindChildOption.FindDirectChildrenOnly):
   if w is not self.split and w.isVisible(): self.hidden_widgets.append(w); w.hide()
  panel=self.split.widget(0)
  for w in panel.findChildren(QWidget,options=Qt.FindChildOption.FindDirectChildrenOnly):
   if w is not self.media_panel and w.isVisible(): self.hidden_widgets.append(w); w.hide()
  self.full_sizes=self.split.sizes(); self.table.hide(); self.showFullScreen(); self.full_button.setText(tr('Quitter le plein écran (Échap)'))
 def exit_fullscreen(self):
  if self.full_dialog is None: return
  self.full_dialog=None; self.showNormal(); self.restoreGeometry(self.normal_geometry)
  for w in self.hidden_widgets: w.show()
  self.table.show(); self.split.setSizes(self.full_sizes); self.full_button.setText(tr('Plein écran'))
 def mute_media(self,value):
  self.settings.setValue('media/mute',value)
  if self.player is not None: self.player.audio_set_mute(value)
 def release_engine(self):
  if self.player is not None: self.player.release(); self.player=None
  if self.vlc_instance is not None: self.vlc_instance.release(); self.vlc_instance=None
 def media_error(self,message):
  import logging
  logging.getLogger('media').warning('%s',message)
 def start_media(self,p,force_cpu=False,resume=0):
  mode='none' if force_cpu else self.decoder.currentData(); self.fallback=force_cpu; self.resume_ms=resume
  if self.active_decoder!=mode: self.release_engine()
  self.active_decoder=mode
  try:
   if self.vlc_instance is None:
    folder=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent/'vlc'
    if not (folder/'libvlc.dll').is_file(): raise RuntimeError('LibVLC embarqué absent : lance IntegrerVLC.cmd ou Compiler.cmd')
    os.environ['PYTHON_VLC_LIB_PATH']=str(folder/'libvlc.dll')
    os.environ['PYTHON_VLC_MODULE_PATH']=str(folder/'plugins')
    os.environ['VLC_PLUGIN_PATH']=str(folder/'plugins')
    if self.vlc_dll is None: self.vlc_dll=os.add_dll_directory(str(folder))
    import vlc
    self.vlc_instance=vlc.Instance('--no-plugins-cache','--no-video-title-show','--no-media-library','--no-osd','--avcodec-hw='+mode)
    if self.vlc_instance is None: raise RuntimeError('Initialisation VLC impossible')
    self.player=self.vlc_instance.media_player_new()
   self.media_panel.show(); self.preview_text.hide(); self.player.set_hwnd(int(self.video.winId())); self.media_obj=self.vlc_instance.media_new_path(p); self.player.set_media(self.media_obj); self.media_path=p; self.player.audio_set_volume(self.volume.value()); self.player.audio_set_mute(self.mute.isChecked()); self.player.video_set_key_input(False); self.player.video_set_mouse_input(False)
   if self.player.play()==-1: raise RuntimeError('Lecture VLC impossible')
  except Exception as e:
   self.media_error(str(e)); self.stop_media();
   if mode!='none' and self.settings.value('media/fallback',True,type=bool): self.start_media(p,True,resume); return
   self.preview_text.show(); self.preview_text.setPlainText('VLC indisponible : '+str(e)+'\nVérifie le dossier vlc embarqué.')
 def stop_media(self):
  self.exit_fullscreen()
  if self.player is not None and self.media_obj is not None:
   self.player.stop(); self.player.set_media(None)
   if self.media_obj is not None: self.media_obj.release()
  self.media_obj=None; self.media_path=None; self.media_panel.hide()
 def toggle_media(self):
  if self.player is not None and self.media_path:
   if self.player.is_playing(): self.player.set_pause(1)
   else: self.player.play()
 def pause_stop_media(self):
  if self.player is not None and self.media_path: self.player.stop()
 def seek_media(self):
  if self.player is not None and self.media_path and self.player.is_seekable(): self.player.set_position(self.seek.value()/1000)
 def volume_media(self,v):
  self.settings.setValue("media/volume",v)
  if self.player is not None: self.player.audio_set_volume(v)
 def update_media(self):
  if self.player is None or not self.media_path: return
  def clock(ms):
   sec=max(0,ms//1000); return f'{sec//3600:02}:{sec//60%60:02}:{sec%60:02}'
  self.media_time.setText(clock(self.player.get_time())+' / '+clock(self.player.get_length()))
  if not self.seek.isSliderDown(): self.seek.setValue(max(0,min(1000,int(self.player.get_position()*1000))))
  if self.resume_ms and self.player.is_seekable() and self.player.is_playing(): self.player.set_time(self.resume_ms); self.resume_ms=0
  if str(self.player.get_state()).endswith('Error'):
   p=self.media_path; pos=max(0,self.player.get_time()); self.media_error('Erreur VLC, mode '+str(self.active_decoder)); self.stop_media()
   if self.active_decoder!='none' and self.settings.value('media/fallback',True,type=bool): self.start_media(p,True,pos)
   else: self.preview_text.show(); self.preview_text.setPlainText(tr('Erreur de lecture VLC (CPU).'))
 def launch_preview(self):
  if not self.preview_busy and self.preview_wanted is not None:
   self.preview_busy=True; threading.Thread(target=preview_job,args=(self.preview_out,self.preview_wanted),daemon=True).start()
 def preview_poll(self):
  try: req,result=self.preview_out.get_nowait()
  except queue.Empty: return
  self.preview_busy=False
  if req!=self.preview_wanted: self.launch_preview(); return
  value,pos,total=result; self.preview_shown=req; self.preview_info.setText(Path(req[0]).name + (" — LibreOffice (PDF)" if Path(req[0]).suffix.lower() in office_preview.LEGACY and isinstance(value,QImage) else "")); self.preview_info.setToolTip(req[0]); self.page.setText(f'{pos+1} / {total}' if total else ''); self.prev.setEnabled(pos>0); self.next.setEnabled(pos+1<total)
  if isinstance(value,QImage):
   self.preview_image=value; self.preview_text.hide(); self.preview_scroll.show(); self.fit_preview()
  else:
   self.preview_scroll.hide(); self.preview_text.show()
   if isinstance(value,tuple) and value[0]=="html":
    self.preview_text.setLineWrapMode(QTextBrowser.LineWrapMode.WidgetWidth); self.preview_text.setHtml(value[1])
   else: self.preview_text.setPlainText(value)
 def fit_preview(self):
  if self.preview_image is not None:
   width=max(100,self.preview_scroll.viewport().width()-20); im=self.preview_image.scaledToWidth(min(width,self.preview_image.width()),Qt.TransformationMode.SmoothTransformation); self.preview_label.setPixmap(QPixmap.fromImage(im))
 def resizeEvent(self,event):
  super().resizeEvent(event)
  if hasattr(self,'preview_image'): self.fit_preview()
 def preview_page(self,delta):
  if self.preview_shown and self.preview_shown==self.preview_wanted: self.request_preview(self.preview_shown[0],self.preview_shown[1]+delta)
 def open(self,folder):
  i=self.table.currentRow()
  if i<0:return
  p=self.table.item(i,4).text()
  try:
   if folder: subprocess.Popen(['explorer.exe','/select,',p])
   else: os.startfile(p)
  except OSError as e: QMessageBox.warning(self,tr('Fichier inaccessible'),str(e))
 def export(self):
  p,_=QFileDialog.getSaveFileName(self,tr('Exporter les résultats'),'','CSV (*.csv)')
  if p:
   with open(p,'w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(['Chemin','Nom','Extension','Octets','Modification ns','Contenu']); w.writerows([["'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v for v in r] for r in self.rows])
 def closeEvent(self,e):
  if self.worker and self.worker.is_alive(): self.stop.set(); QMessageBox.information(self,tr('Indexation'),tr('Arrêt demandé. Attends la fin de la lecture réseau puis ferme la fenêtre.')); e.ignore()
  else:
   self.media_timer.stop(); self.startup_check.stop(); self.timer.stop(); self.debounce.stop(); self.preview_timer.stop(); self.auto_timer.stop(); self.hover_timer.stop(); self.update_timer.stop()
   self.settings.setValue("table/columns",self.table.horizontalHeader().saveState()); self.save_root(); self.stop_media(); self.settings.setValue("window/geometry",self.saveGeometry()); self.settings.setValue("window/split",self.split.saveState()); self.settings.sync()
   self.release_engine()
   if self.vlc_dll is not None: self.vlc_dll.close()
   self.c.close(); e.accept()

def migrate_settings(settings):
 if settings.value('migration/v163',False,type=bool): return
 BASE.mkdir(parents=True,exist_ok=True)
 old=QSettings('Dam'+'ien','Dam'+'ienFileIndexer')
 source=Path(old.value('storage/db',str(LEGACY/'index.sqlite3')))
 target=BASE/'index.sqlite3'
 # Preserve explicitly selected custom storage; migrate only the old default.
 if not settings.contains('storage/db'):
  if source.resolve()==(LEGACY/'index.sqlite3').resolve():
   if source.is_file() and not target.exists():
    with target.open('xb'): pass
    try:
     src=sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)
     try:
      dst=sqlite3.connect(target)
      try: src.backup(dst)
      finally: dst.close()
     finally: src.close()
    except Exception:
     target.unlink(missing_ok=True); raise
   if target.is_file(): settings.setValue('storage/db',str(target))
  else:
   if not source.is_file(): raise RuntimeError('Ancienne base configurée introuvable : '+str(source))
   settings.setValue('storage/db',str(source))
 for key in old.allKeys():
  if key=='storage/db' or settings.contains(key): continue
  value=old.value(key)
  if key=='storage/logs' and Path(value).resolve()==LEGACY.resolve(): value=str(BASE)
  settings.setValue(key,value)
 settings.sync()
 if settings.status()!=QSettings.Status.NoError: raise RuntimeError('Impossible de sauvegarder les réglages migrés.')
 settings.setValue('migration/v163',True); settings.sync()

if __name__=='__main__':
 import logging
 from logging.handlers import RotatingFileHandler
 if sys.argv[1:]==["--self-test"]:
  import tempfile
  os.environ["QT_QPA_PLATFORM"]="offscreen"
  app=QApplication([])
  with tempfile.TemporaryDirectory() as tmp:
   isolated=QSettings(tmp+"/test.ini",QSettings.IniFormat)
   isolated.setValue("updates/enabled",False)
   isolated.setValue("index/root",tmp)
   isolated.setValue("ui/page_size",7)
   QSettings=lambda *args:isolated
   DB=Path(tmp)/"test.db"
   w=Window()
   w.show()
   app.processEvents()
   w.c.executemany("INSERT INTO files(path,root,name,ext,size,mtime,status) VALUES(?,?,?,'txt',?,0,'ok')",[(str(i),w.rootpath(),str(i),i) for i in range(17)])
   w.refresh()
   w.sort_results(2)
   ok=len(w.rows)==7 and w.rows[0][3]==16
   w.last_btn.click()
   ok=ok and len(w.rows)==3 and w.rows[-1][3]==0 and w.table.rowCount()==3
   w.hide()
   w.c.close()
  sys.exit(0 if ok else 1)
 app=QApplication(sys.argv)
 if os.name=='nt':
  import ctypes
  from ctypes import wintypes
  kernel=ctypes.WinDLL('kernel32',use_last_error=True)
  kernel.CreateMutexW.argtypes=[ctypes.c_void_p,wintypes.BOOL,wintypes.LPCWSTR]
  kernel.CreateMutexW.restype=wintypes.HANDLE
  mutex=kernel.CreateMutexW(None,False,'Local\\FileIndexerApplication')
  if not mutex or ctypes.get_last_error()==183:
   QMessageBox.warning(None,'File Indexer','File Indexer is already running or cannot acquire its lock.'); sys.exit(1)
 app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent/'file-indexer.ico')))
 settings=QSettings('FileIndexer','FileIndexer')
 try:
  migrate_settings(settings)
  LANG=settings.value("ui/language","fr")
  DB=Path(settings.value('storage/db',str(DB))); LOG_DIR=Path(settings.value('storage/logs',str(BASE)))
  if settings.contains('storage/db') and not DB.is_file(): raise RuntimeError('Base configurée introuvable : '+str(DB))
  LOG_DIR.mkdir(parents=True,exist_ok=True)
  for name in ('media','application'):
   handler=RotatingFileHandler(LOG_DIR/(name+'.log'),maxBytes=1000000,backupCount=2,encoding='utf-8'); handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s')); logger=logging.getLogger(name); logger.addHandler(handler); logger.setLevel(logging.INFO)
  logging.getLogger('application').info('Démarrage, base : %s',DB)
 except Exception as e:
  QMessageBox.critical(None,'Configuration inaccessible',str(e)); sys.exit(1)
 def report_exception(kind,value,tb):
  logging.getLogger('application').error('Exception Python',exc_info=(kind,value,tb))
  QMessageBox.critical(None,'File Indexer — erreur',str(value))
 sys.excepthook=report_exception
 app.setStyle('Fusion'); app.setStyleSheet('QWidget {background:#171c25;color:#e5e9f0;font-size:13px;} QLineEdit,QTableWidget {background:#222a36;border:1px solid #394658;padding:5px;} QPushButton {background:#304966;border:1px solid #486583;padding:8px;border-radius:5px;} QPushButton:disabled {color:#777;background:#252b35;border-color:#343b46;} QHeaderView::section {background:#293546;padding:6px;} QTableWidget::item:selected {background:#355d85;}'+filter_ui.STYLE); w=Window(); w.show(); sys.exit(app.exec())
