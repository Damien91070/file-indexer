import os,tempfile,threading,queue,unittest
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import indexer as x
import removal
class Removal(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory()
  self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name)/"data"
  self.root.mkdir()
  self.root=Path(os.path.normcase(self.root))
  self.files=[self.root/f"é-{i}.txt" for i in range(3)]
  for f in self.files:f.write_text("testtoken")
  change=patch.object(x,"DB",Path(tmp.name)/"test.db")
  change.start()
  self.addCleanup(change.stop)
  x.scan(str(self.root),True,threading.Event(),queue.Queue())
  self.c=x.connect()
  self.addCleanup(self.c.close)
  self.rows=self.matches()
 def matches(self):
  return x.find(self.c,str(self.root),"testtoken","",True)
 def remove(self,stop=False):
  event=threading.Event()
  if stop:event.set()
  events=queue.Queue()
  removal.run(x.connect,str(self.root),self.rows,event,events)
  return events.queue[-1][1]
 def test_changed_missing_and_locked(self):
  self.files[0].write_text("different")
  self.files[1].unlink()
  with self.files[2].open("rb"):
   n,total,fail=self.remove()
  self.assertEqual((n,total,len(fail)),(0,3,3))
  self.assertEqual(len(self.matches()),3)
  self.assertTrue(self.files[0].exists() and self.files[2].exists())
 def test_stop(self):
  self.assertEqual(self.remove(True)[0],0)
  self.assertTrue(all(f.exists() for f in self.files))
 def test_scope(self):
  with self.assertRaises(ValueError):removal.remove_checked(str(self.root/"sub"),str(self.files[0]),9,0)
  self.assertTrue(self.files[0].exists())
 def test_partial(self):
  self.files[0].write_text("different")
  self.assertEqual(self.remove()[0],2)
  self.assertEqual(len(self.matches()),1)
  self.assertEqual([p.exists() for p in self.files],[True,False,False])
 def test_ui(self):
  app=x.QApplication.instance() or x.QApplication([])
  settings=x.QSettings(str(self.root.parent/"test.ini"),x.QSettings.IniFormat)
  settings.setValue("updates/enabled",False)
  settings.setValue("index/root",str(self.root))
  with patch.object(x,"QSettings",return_value=settings):
   w=x.Window()
   w.show()
   app.processEvents()
   w.table.setColumnWidth(4,318)
   w.table.setRowHeight(0,48)
   self.assertEqual(w.table.rowHeight(1),48)
   from PySide6.QtWidgets import QTableWidgetSelectionRange
   w.table.setRangeSelected(QTableWidgetSelectionRange(0,0,1,5),True)
   with patch.object(w,"confirm_removal",return_value=False):
    w.delete_selected()
   self.assertTrue(all(f.exists() for f in self.files))
   with patch.object(w,"confirm_removal",return_value=True):
    w.delete_selected()
   w.worker.join(10)
   w.poll()
   self.assertEqual(w.table.rowCount(),1)
   self.assertEqual([p.exists() for p in self.files],[False,False,True])
   w.close()
   w=x.Window()
   self.assertEqual(w.table.columnWidth(4),318)
   self.assertEqual(w.table.rowHeight(0),48)
   w.close()
