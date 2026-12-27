"""GitHub stable releases; installer and checksum must be published together."""
import hashlib, json, re, tempfile, urllib.request, subprocess, sys
from pathlib import Path
from urllib.error import HTTPError
class ReleaseUnavailable(Exception): pass
VERSION='2.4.14'
REPO='Damien91070/file-indexer'
API=f'https://api.github.com/repos/{REPO}/releases/latest'
def version(s):
 m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)',s)
 return tuple(map(int,m.groups())) if m else None
def fetch(url):
 return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'FileIndexer/'+VERSION,'Accept':'application/json' if url==API else '*/*'}),timeout=30)
def check():
 try:
  with fetch(API) as r: release=json.load(r)
 except HTTPError as e:
  if e.code==404: raise ReleaseUnavailable() from e
  raise
 v=version(release['tag_name'])
 if release.get('draft') or release.get('prerelease') or not v or v<=version(VERSION): return None
 name='FileIndexer-Setup-v'+'.'.join(map(str,v))+'-x64.exe'
 assets={a['name']:a['browser_download_url'] for a in release['assets']}
 def asset(n):
  u=assets.get(n)
  if u is None: return None
  if not u.startswith(f'https://github.com/{REPO}/releases/download/'): raise ValueError('Unexpected asset URL')
  return u
 installer=asset(name)
 checksum=asset(name+'.sha256')
 if not installer or not checksum:
  return (release['tag_name'],None,None)
 return (release['tag_name'],installer,checksum)
def download(info,progress=None):
 if not info[1] or not info[2]:
  raise ReleaseUnavailable('No installer available for this release')
 with fetch(info[2]) as r: expected=r.read(4096).decode().split()[0].lower()
 if not re.fullmatch('[0-9a-f]{64}',expected): raise ValueError('Invalid SHA-256')
 folder=Path(tempfile.mkdtemp(prefix='FileIndexer-update-')); p=folder/'setup.exe'; h=hashlib.sha256()
 try:
  with fetch(info[1]) as r,p.open('xb') as f:
   total=int(r.headers.get("Content-Length") or 0); done=0
   while True:
    b=r.read(1024*1024)
    if not b: break
    h.update(b); f.write(b); done+=len(b)
    if progress: progress(done,total)
  if h.hexdigest()!=expected: raise ValueError('SHA-256 mismatch')
  return p
 except Exception:
  p.unlink(missing_ok=True); folder.rmdir(); raise

def launch(p,automatic):
 raise RuntimeError('Installer execution disabled pending independent signature verification')
