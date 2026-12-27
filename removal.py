"""Only remove regular files whose indexed metadata still matches."""
import os, stat, sqlite3, ctypes, msvcrt
from pathlib import Path
from ctypes import wintypes as w

kernel=ctypes.WinDLL("kernel32",use_last_error=True)
open_file=kernel.CreateFileW
open_file.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
open_file.restype=w.HANDLE
dispose=kernel.SetFileInformationByHandle
dispose.argtypes=[w.HANDLE,ctypes.c_int,w.LPVOID,w.DWORD]
dispose.restype=w.BOOL
kernel.CloseHandle.argtypes=[w.HANDLE]

def remove_checked(root,path,size,mtime):
    base,p=Path(root),Path(path)
    if not base.is_absolute() or not p.is_absolute() or not p.is_relative_to(base):
        raise ValueError("Hors du dossier indexé")
    if p==base or ".." in p.parts or any(":" in s for s in p.parts[1:]):
        raise ValueError("Chemin non autorisé")
    if not p.resolve(strict=True).is_relative_to(base.resolve(strict=True)):
        raise ValueError("Redirection hors du dossier indexé")
    for parent in p.parents:
        if parent==base: break
        if parent.is_symlink() or parent.is_junction():
            raise ValueError("Lien ou jonction")
    # DELETE | FILE_READ_ATTRIBUTES, share read only, OPEN_EXISTING, OPEN_REPARSE_POINT
    h=open_file(str(p),0x10080,1,None,3,0x00200000,None)
    if h==w.HANDLE(-1).value: raise ctypes.WinError(ctypes.get_last_error())
    try:
        fd=msvcrt.open_osfhandle(h,os.O_RDONLY)
    except Exception:
        kernel.CloseHandle(h)
        raise
    try:
        info=os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Fichier spécial ou lien")
        if (info.st_size,info.st_mtime_ns)!=(size,mtime):
            raise ValueError("Fichier modifié depuis l’indexation")
        flag=w.BOOL(1)
        if not dispose(h,4,ctypes.byref(flag),ctypes.sizeof(flag)):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        os.close(fd)
    try: os.lstat(path)
    except FileNotFoundError: return
    raise OSError("Suppression non confirmée")

def run(connect,root,rows,stop,events):
    failures=[]
    removed=0
    c=None
    try:
        c=connect()
        for i,(path,_,_,size,mtime,_) in enumerate(rows):
            if stop.is_set(): break
            try:
                match=c.execute("SELECT id FROM files WHERE root=? AND path=? AND size=? AND mtime=?",(root,path,size,mtime)).fetchone()
                if not match: raise ValueError("Index modifié ou incomplet")
                remove_checked(root,path,size,mtime)
                removed+=1
                with c:
                    c.execute("DELETE FROM files WHERE id=? AND path=? AND size=? AND mtime=?",(match[0],path,size,mtime))
            except (OSError,ValueError) as err:
                failures.append(f"{path} — {err}")
                if getattr(err,"winerror",None) in (53,59,64,67,121,1231,1232): break
            if i%10==0: events.put(("progress",f"Suppression : {i+1} / {len(rows)}"))
    except Exception as err:
        failures.append(f"Opération interrompue. Actualiser l’index. {err}")
    finally:
        if c: c.close()
        events.put(("deleted",(removed,len(rows),failures)))
