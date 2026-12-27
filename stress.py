import indexer as x
from unittest.mock import patch
import tempfile, time, threading, queue, os
from pathlib import Path
from types import SimpleNamespace
class Entry:
 def __init__(self,n,root):
  self.name=f"{n:08}.dat"
  self.path=os.path.join(root,self.name)
  self.n=n
 def is_symlink(self):return False
 def is_dir(self,**kw):return False
 def is_file(self,**kw):return True
 def stat(self,**kw):return SimpleNamespace(st_size=self.n,st_mtime_ns=1700000000000000000)
class Stream:
 def __init__(self,root):self.root=root
 def __enter__(self):return (Entry(i,self.root) for i in range(2000003))
 def __exit__(self,*args):pass
if __name__=="__main__":
 with tempfile.TemporaryDirectory() as tmp:
  x.DB=Path(tmp)/"stress.db"
  events=queue.Queue()
  start=time.monotonic()
  with patch.object(x.os,"scandir",Stream),patch.object(time,"sleep",lambda s:None):
   x.scan(tmp,False,threading.Event(),events)
  print(events.queue[-1],time.monotonic()-start,flush=True)
  c=x.connect()
  try:
   for page in [1,201,401]:
    t=time.monotonic()
    rows,n,k=x.find(c,tmp,"","",False,column=2,descending=True,paged=True,page=page)
    print(n,k,len(rows),rows[0][3],time.monotonic()-t,flush=True)
    assert n==2000003 and rows[0][3]==n-1-(page-1)*5000
   print(c.execute("pragma integrity_check").fetchone(),flush=True)
  finally:c.close()
