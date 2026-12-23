"""Package the exact current release and compute its checksums."""
from pathlib import Path
import hashlib, shutil
from updater import VERSION
root=Path(__file__).resolve().parent
release=root/'release'
setup=release/f'FileIndexer-Setup-v{VERSION}-x64.exe'
if not setup.is_file(): raise SystemExit(f'Missing {setup}')
portable=release/f'FileIndexer-Portable-v{VERSION}-x64'
shutil.make_archive(str(portable),'zip',root/'dist','FileIndexer')
for p in (setup,Path(str(portable)+'.zip')):
    with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    p.with_name(p.name+'.sha256').write_text(f'{digest}  {p.name}\n',encoding='ascii')
    print(p.name,digest)
