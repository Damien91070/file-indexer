import os,time,tempfile,threading,queue,statistics
os.environ['QT_QPA_PLATFORM']='offscreen'
import indexer as x
from pathlib import Path
from unittest.mock import patch
app=x.QApplication([])
with tempfile.TemporaryDirectory() as tmp:
 settings=x.QSettings(tmp+'/settings.ini',x.QSettings.IniFormat)
 settings.setValue('updates/enabled',False)
 settings.setValue('index/root',tmp)
 x.DB=Path(tmp)/'index.db'
 with patch.object(x,'QSettings',return_value=settings):
  w=x.Window()
  root=w.rootpath()
  n=100003
  w.c.executemany("INSERT INTO files(root,path,name,ext,size,mtime,status) VALUES(?,?,?,?,?,?,?)",((root,f'{root}/Été/{i}.txt',str(i),'.txt',i%97,i,'ok') for i in range(n)))
  w.c.commit()
  w.show()
  app.processEvents()
  w.sort_results(2)
  for size in (1,1379,5000,20000):
   w.page_size=size
   t=time.perf_counter()
   w.refresh()
   app.processEvents()
   print(size,round(time.perf_counter()-t,3),'s')
   assert w.table.rowCount()==size
   w.last_btn.click()
   assert len(w.rows)==n%size or len(w.rows)==size
  ids=set()
  for k in range(1,7):
   w.refresh(k)
   ids.update(r[0] for r in w.rows)
  assert len(ids)==n
  print('unique',len(ids))
  w.c.close()
  w.hide()
