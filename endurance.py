import os,time,tempfile,threading,queue,datetime,traceback
os.environ["QT_QPA_PLATFORM"]="offscreen"
import indexer as x
from pathlib import Path
from unittest.mock import patch
def log(msg):
 with open("endurance.log","a",encoding="utf-8") as f:print(datetime.datetime.now().isoformat(),msg,file=f,flush=True)
def main():
 app=x.QApplication([])
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(os.path.normcase(tmp))/"data"
  root.mkdir()
  settings=x.QSettings(tmp+"/test.ini",x.QSettings.IniFormat)
  settings.setValue("updates/enabled",False)
  settings.setValue("index/root",str(root))
  settings.setValue("ui/page_size",17)
  x.DB=Path(tmp)/"test.db"
  with patch.object(x,"QSettings",return_value=settings):
   for i in range(101):(root/f"{i}.txt").write_text("endurance")
   w=x.Window()
   w.show()
   start=time.monotonic()
   i=0
   def cycle():
    nonlocal i
    try:
     (root/"0.txt").write_text("endurance "+str(i))
     events=queue.Queue()
     x.scan(str(root),True,threading.Event(),events)
     w.refresh()
     w.sort_results(2)
     w.last_btn.click()
     assert len(w.rows)==16 and w.current_page==6
     assert w.c.execute("pragma integrity_check").fetchone()[0]=="ok"
     assert w.c.execute("select count(*) from search where search match 'endurance'").fetchone()[0]==101
     i+=1
     log(f"cycle {i} OK")
     if time.monotonic()-start>=259200:
      log("72h OK")
      app.quit()
    except Exception:
     log(traceback.format_exc())
     app.quit()
   timer=x.QTimer()
   timer.timeout.connect(cycle)
   timer.start(300000)
   x.QTimer.singleShot(100,cycle)
   app.exec()
   w.close()
if __name__=="__main__":main()
