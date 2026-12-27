import os,unittest
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import indexer as x
from PySide6.QtTest import QTest
from PySide6.QtCore import QPoint
from unittest.mock import patch

class Results(unittest.TestCase):
 def test_header_and_filters(self):
  app=x.QApplication.instance() or x.QApplication([])
  with patch.object(x,"DB",":memory:"),patch.object(x.Window,"check_updates"):
   w=x.Window()
   w.page_size=5000
   w.show()
   app.processEvents()
   w.c.executemany("insert into files(path,root,name,ext,size,mtime,status) values(?,?,?,'.txt',?,0,'ok')",[(str(i),w.rootpath(),str(i),i) for i in range(5100)]+[('zzz',w.rootpath(),'zzz',10**13)])
   w.refresh()
   self.assertEqual(len(w.rows),5000)
   self.assertNotIn('zzz',[r[0] for r in w.rows])
   h=w.table.horizontalHeader()
   for size in (10**13,0,10**13):
    QTest.mouseClick(h.viewport(),x.Qt.LeftButton,pos=QPoint(h.sectionViewportPosition(2)+20,10))
    self.assertEqual(w.rows[0][3],size)
   first=set(r[0] for r in w.rows)
   w.forward_btn.click()
   self.assertEqual((w.current_page,len(w.rows)),(2,101))
   self.assertFalse(w.forward_btn.isEnabled())
   self.assertFalse(first.intersection(r[0] for r in w.rows))
   w.page_size=100
   w.refresh()
   w.last_btn.click()
   self.assertEqual((w.current_page,len(w.rows)),(52,1))
   w.page_number.setValue(30)
   self.assertEqual(w.current_page,30)
   w.back_btn.click()
   self.assertEqual(w.current_page,29)
   w.q.setText("zzz")
   w.refresh()
   self.assertEqual((w.current_page,w.last_page,len(w.rows)),(1,1,1))
   w.q.setText("no match")
   w.refresh()
   self.assertFalse(w.rows)
   w.q.clear()
   w.page_size=10000
   w.refresh()
   self.assertEqual(len(w.rows),5101)
   w.minimum.setText("1,5")
   for i in range(5):
    w.unit.setCurrentIndex(i)
    self.assertEqual(x.filter_ui.byte_limit(w.minimum,w.unit),max(2,15*1000**i//10))
   w.refresh()
   self.assertEqual(len(w.rows),1)
   d=x.filter_ui.Dates(w,None,x.tr)
   day=x.QDate(2026,12,25)
   d.pick(day)
   d.pick(day.addDays(1))
   self.assertEqual([e.date() for e in d.edits],[day,day.addDays(1)])
   w.hide()
   w.c.close()
   w.deleteLater()

 def test_saved_size(self):
  from tempfile import TemporaryDirectory
  from pathlib import Path
  app=x.QApplication.instance() or x.QApplication([])
  with TemporaryDirectory() as tmp:
   settings=x.QSettings(tmp+"/test.ini",x.QSettings.IniFormat)
   settings.setValue("updates/enabled",False)
   with patch.object(x,"QSettings",return_value=settings),patch.object(x,"DB",Path(tmp)/"test.db"),patch.object(x,"LOG_DIR",Path(tmp)):
    w=x.Window()
    def choose():
     d=app.activeModalWidget()
     d.findChild(x.QTabWidget).setCurrentIndex(1)
     spin=d.findChild(x.QSpinBox,"resultsPerPage")
     spin.selectAll()
     QTest.keyClicks(spin,"1379")
     d.findChild(x.QDialogButtonBox).button(x.QDialogButtonBox.Save).click()
    x.QTimer.singleShot(20,choose)
    x.QTimer.singleShot(1500,lambda:app.activeModalWidget() and app.activeModalWidget().reject())
    w.preferences()
    self.assertEqual(w.page_size,1379)
    w.c.close()
    w2=x.Window()
    self.assertEqual(w2.page_size,1379)
    w2.c.close()
