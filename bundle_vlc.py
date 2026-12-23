import os, sys, shutil, struct
from pathlib import Path

def amd64(p):
    with p.open('rb') as f:
        if f.read(2)!=b'MZ': return False
        f.seek(60); offset=struct.unpack('<I',f.read(4))[0]; f.seek(offset)
        return f.read(6)==b'PE\0\0\x64\x86'

def valid(p):
    return all((p/n).is_file() and amd64(p/n) for n in ('libvlc.dll','libvlccore.dll')) and (p/'plugins').is_dir() and any((p/'plugins').rglob('*.dll'))

def main():
    dest=Path(__file__).resolve().parent/'vlc'
    if valid(dest):
        (dest/'plugins'/'plugins.dat').unlink(missing_ok=True)
        print('LibVLC local deja disponible ; ancien cache supprime.'); return
    candidates=[Path(x)/'VideoLAN'/'VLC' for x in (os.getenv('ProgramW6432'),os.getenv('ProgramFiles'),os.getenv('LOCALAPPDATA')) if x]
    if len(sys.argv)>1: candidates.insert(0,Path(sys.argv[1]))
    source=next((p for p in candidates if valid(p)),None)
    if source is None: raise RuntimeError('VLC x64 introuvable. Indique son dossier en argument.')
    if dest.exists(): raise RuntimeError('Dossier vlc incomplet : renomme-le avant de recommencer.')
    temp=dest.with_name('vlc-staging')
    if temp.exists(): raise RuntimeError('Renomme le dossier vlc-staging avant de recommencer.')
    temp.mkdir()
    for p in source.glob('*.dll'): shutil.copy2(p,temp/p.name)
    shutil.copytree(source/'plugins',temp/'plugins',ignore=shutil.ignore_patterns('plugins.dat'))
    for p in source.iterdir():
        if p.is_file() and p.name.lower().startswith(('copying','license','licence','copyright','authors','thanks','notice')): shutil.copy2(p,temp/p.name)
    for name in ('locale','licenses','lua'):
        if (source/name).is_dir(): shutil.copytree(source/name,temp/name)
    if not valid(temp): raise RuntimeError('Copie invalide')
    temp.rename(dest); print('LibVLC x64 copie depuis',source)
if __name__=='__main__': main()
