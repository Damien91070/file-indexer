import sqlite3, tempfile, threading, unittest
from pathlib import Path
from duplicate_engine import analyze

class Duplicates(unittest.TestCase):
    def test_equal_and_different_content_cache(self):
        with tempfile.TemporaryDirectory() as tmp, sqlite3.connect(':memory:') as db:
            paths=[Path(tmp)/n for n in ('a.txt','b.txt','c.txt')]
            for p,b in zip(paths,(b'abc',b'abc',b'xyz')): p.write_bytes(b)
            rows=[(str(p),p.stat().st_size,p.stat().st_mtime_ns) for p in paths]
            for cache in (False,True,True):
                groups,errors,partial=analyze(db,rows,threading.Event(),lambda *_:None,tmp,cache=cache)
                self.assertEqual((len(groups),errors,partial),(1,0,False))
                self.assertEqual(set(groups[0][2]),set(map(str,paths[:2])))
            self.assertEqual(db.execute('select count(*) from duplicate_hash').fetchone()[0],3)
            stop=threading.Event(); stop.set()
            self.assertTrue(analyze(db,rows,stop,lambda *_:None)[2])
