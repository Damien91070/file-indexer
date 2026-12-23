"""Read-only duplicate analysis; optional metadata-based hash cache."""
import os, hashlib
from collections import Counter, defaultdict

def inside(path, folder):
    if not folder: return True
    try: return os.path.commonpath([os.path.normcase(os.path.abspath(path)),os.path.normcase(os.path.abspath(folder))]) == os.path.normcase(os.path.abspath(folder))
    except ValueError: return False

def analyze(c, rows, stop, progress, scope='', ext='', minimum=0, cache=False, other=''):
    ext=ext.strip().lower().lstrip('.')
    rows=[(p,s,m) for p,s,m in rows if s>=minimum and (not ext or os.path.splitext(p)[1].lower()=='.'+ext) and (inside(p,scope) or (other and inside(p,other)))]
    counts=Counter(s for p,s,m in rows); rows=[r for r in rows if counts[r[1]]>1]
    c.execute('CREATE TABLE IF NOT EXISTS duplicate_hash(path TEXT PRIMARY KEY, stamp TEXT, digest TEXT)')
    groups=defaultdict(list); errors=0
    def stamp(st): return repr((st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_dev,st.st_ino))
    for i,(p,size,mt) in enumerate(rows,1):
        if stop.is_set(): break
        try:
            st=os.stat(p); key=stamp(st)
            if (st.st_size,st.st_mtime_ns)!=(size,mt): raise OSError('Index metadata changed')
            hit=c.execute('SELECT digest FROM duplicate_hash WHERE path=? AND stamp=?',(p,key)).fetchone() if cache else None
            if hit: digest=hit[0]
            else:
                h=hashlib.sha256()
                with open(p,'rb') as f:
                    while not stop.is_set():
                        b=f.read(1024*1024)
                        if not b: break
                        h.update(b)
                digest=h.hexdigest()
            if stop.is_set(): break
            if stamp(os.stat(p))!=key: raise OSError('File changed')
            if cache: c.execute('INSERT OR REPLACE INTO duplicate_hash VALUES(?,?,?)',(p,key,digest))
            groups[size,digest].append(p)
        except OSError: errors+=1
        progress(i,len(rows),errors)
    c.commit()
    return [(s,h,paths) for (s,h),paths in groups.items() if len(paths)>1 and (not other or (any(inside(p,scope) for p in paths) and any(inside(p,other) for p in paths)))],errors,stop.is_set()
