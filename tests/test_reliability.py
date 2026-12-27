import unittest, tempfile, queue, threading, csv, os, sqlite3
from pathlib import Path
from unittest.mock import patch
import indexer as x

class Reliability(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory()
  self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name)/"data"
  self.root.mkdir()
  change=patch.object(x,"DB",Path(tmp.name)/"test.db")
  change.start()
  self.addCleanup(change.stop)
  self.c=x.connect()
  self.addCleanup(self.c.close)
 def scan(self,content=True,stop=None):
  events=queue.Queue()
  x.scan(str(self.root),content,stop or threading.Event(),events)
  self.assertEqual(events.queue[-1][0],"done")
  return events.queue[-1][1]
 def query(self,q="",body=False,ext="",**kw):
  return x.find(self.c,str(self.root),q,ext,body,**kw)
 def test_refresh(self):
  f=self.root/"Été.txt"
  f.write_text("éléphant",encoding="utf8")
  self.scan(False)
  self.assertEqual(len(self.query("elephant",True)),0)
  self.scan()
  self.assertEqual(len(self.query("elephant",True)),1)
  f.write_text("renouvellement")
  self.scan()
  self.assertFalse(self.query("elephant",True))
  self.assertEqual(len(self.query("renouv",True)),1)
  f=f.rename(self.root/"nouveau.txt")
  self.scan()
  self.assertEqual([r[1] for r in self.query()],["nouveau.txt"])
  f.unlink()
  self.scan()
  self.assertFalse(self.query())
  self.c.execute("INSERT INTO search(search,rank) VALUES('integrity-check',1)")
  self.assertEqual(self.c.execute("PRAGMA integrity_check").fetchone()[0],"ok")
 def test_unicode(self):
  (self.root/"Été.txt").write_text("été")
  self.scan()
  self.assertEqual(len(self.query("été")),1)
 def test_partial(self):
  f=self.root/"old.txt"
  f.write_text("old")
  self.scan()
  f.unlink()
  stop=threading.Event()
  stop.set()
  self.scan(stop=stop)
  self.assertEqual(len(self.query()),1)
  with patch.object(os,"scandir",side_effect=PermissionError("simulated")),self.assertLogs("application"):
   self.scan()
  self.assertEqual(len(self.query()),1)
  self.root.rmdir()
  with self.assertLogs("application"):self.scan()
  self.assertEqual(len(self.query()),1)
 def test_documents(self):
  import pymupdf, docx, openpyxl
  with pymupdf.open() as pdf:
   pdf.new_page().insert_text((50,50),"sampletoken")
   pdf.save(self.root/"good.pdf")
  doc=docx.Document()
  doc.add_paragraph("sampletoken")
  doc.save(self.root/"good.docx")
  book=openpyxl.Workbook()
  book.active["A1"]="sampletoken"
  book.save(self.root/"good.xlsx")
  book.close()
  (self.root/"broken.pdf").write_bytes(b"bad")
  (self.root/"notes.txt").write_text("sampletoken",encoding="utf-16")
  self.scan()
  self.assertEqual(len(self.query("sampletoken",True,cat="Documents")),4)
  self.assertTrue(self.query("broken")[0][-1].startswith("erreur"))
  self.assertEqual(len(self.query(ext=".PDF")),2)
 def test_dates(self):
  day=x.QDate(2026,3,29)
  a,b=x.filter_ui.bounds((day,day))
  for i,t in enumerate([a-1,a,b-1,b]):
   self.c.execute("INSERT INTO files(root,path,name,size,mtime) VALUES(?,?,?,?,?)",(str(self.root),str(i),str(i),i,t))
  self.assertEqual([r[3] for r in self.query(period=(day,day))],[1,2])
  self.assertEqual([r[3] for r in self.query(period=(day,day),min_bytes=2)],[2])
 def test_csv(self):
  dest=self.root/"out.csv"
  with patch.object(x.QFileDialog,"getSaveFileName",return_value=(str(dest),"")):
   from types import SimpleNamespace
   x.Window.export(SimpleNamespace(rows=[("a;b","=1+1",".txt",9,10,"été")]))
  with dest.open(encoding="utf-8-sig") as f:
   rows=list(csv.reader(f,delimiter=";"))
  self.assertEqual(rows[1],["a;b","'=1+1",".txt","9","10","été"])
 def test_pages(self):
  self.c.executemany("INSERT INTO files(root,path,name,ext,size,mtime,status) VALUES(?,?,?,?,?,?,?)",((str(self.root),str(i),str(i%37),str(i%3),i%9,i%101,"ok") for i in range(5003)))
  for col in range(6):
   for desc in (True,False):
    rows=[]
    for page in range(1,5):
     part,n,k=self.query(paged=True,limit=1379,column=col,descending=desc,page=page)
     self.assertEqual((n,k),(5003,page))
     rows.extend(part)
    self.assertEqual(len(set(r[0] for r in rows)),5003)
    values=[r[(1,2,3,4,0,5)[col]] for r in rows]
    self.assertEqual(values,sorted(values,reverse=desc))
  for limit in (1,7,5003,20000):
   rows,n,k=self.query(limit=limit,page=99999,paged=True)
   self.assertEqual(len(rows),5003%limit or limit)
  for limit in (0,-1,20001):
   with self.assertRaises(ValueError):self.query(limit=limit)
 def test_snapshot(self):
  self.c.execute("INSERT INTO files(root,path,name) VALUES(?,?,?)",(str(self.root),"first","first"))
  self.c.commit()
  other=sqlite3.connect(x.DB,timeout=2)
  self.addCleanup(other.close)
  done=[]
  def hook(sql):
   if " ORDER BY " in sql and not done:
    other.execute("INSERT INTO files(root,path,name) VALUES(?,?,?)",(str(self.root),"second","second"))
    other.commit()
    done.append(True)
  self.c.set_trace_callback(hook)
  rows,n,k=self.query(paged=True)
  self.assertEqual((len(rows),n),(1,1))
  self.assertTrue(done)
  self.assertEqual(len(self.query()),2)
 def test_cancel_mid_scan(self):
  for i in range(220):
   (self.root/f"{i}.txt").write_text("test")
  self.scan()
  (self.root/"219.txt").unlink()
  stop=threading.Event()
  class Events(queue.Queue):
   def put(self,item):
    if item[0]=="progress":stop.set()
    super().put(item)
  x.scan(str(self.root),True,stop,Events())
  self.assertTrue(stop.is_set())
  self.assertEqual(len(self.query()),220)
  self.scan()
  self.assertEqual(len(self.query()),219)
 def test_backup(self):
  (self.root/"file.txt").write_text("recoverytoken")
  self.scan()
  db=sqlite3.connect(self.root.parent/"backup.db")
  self.addCleanup(db.close)
  self.c.backup(db)
  self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
  self.assertEqual(len(x.find(db,str(self.root),"recoverytoken","",True)),1)
 def test_identical_clock(self):
  with patch.object(x.time,"time_ns",return_value=123):
   f=self.root/"sameclock.txt"
   f.write_text("test")
   self.scan()
   self.assertEqual(len(self.query()),1)
   f.unlink()
   self.scan()
   self.assertFalse(self.query())
