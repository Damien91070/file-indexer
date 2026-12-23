"""Local Office previews. No external resources are loaded by the native renderer."""
import base64, html, os, shutil, subprocess, tempfile, zipfile, posixpath
from pathlib import Path
from lxml import etree

LEGACY={'.doc','.xls','.ppt'}
FORMATS={'.docx','.xlsx','.xlsm','.pptx','.odt','.ods','.odp','.doc','.xls','.ppt'}
LIMIT=100*1024*1024
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','text':'urn:oasis:names:tc:opendocument:xmlns:text:1.0','table':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','draw':'urn:oasis:names:tc:opendocument:xmlns:drawing:1.0','xlink':'http://www.w3.org/1999/xlink'}
def xml(z,name):
 return etree.fromstring(z.read(name),etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
def image(z,name):
 if name not in z.namelist() or z.getinfo(name).file_size>8*1024*1024: return ''
 ext=Path(name).suffix.lower(); mime={'.png':'png','.jpg':'jpeg','.jpeg':'jpeg','.gif':'gif','.bmp':'bmp'}.get(ext)
 if not mime:return ''
 return '<img width="320" src="data:image/'+mime+';base64,'+base64.b64encode(z.read(name)).decode()+'" />'
def table(rows):
 return '<table border="1" cellspacing="0" cellpadding="4">'+''.join('<tr>'+''.join('<td width="100">'+html.escape(str(v or '') if v is None else str(v))+'</td>' for v in row)+'</tr>' for row in rows)+'</table>'
def native(p,pos):
 ext=Path(p).suffix.lower(); esc=html.escape
 if ext in LEGACY: return None
 with zipfile.ZipFile(p) as z:
  if sum(i.file_size for i in z.infolist())>LIMIT: raise ValueError('Office archive exceeds 100 MiB unpacked')
  if ext in {'.xlsx','.xlsm'}:
   from openpyxl import load_workbook
   w=load_workbook(p,read_only=True,data_only=True)
   try:
    pos=max(0,min(pos,len(w.sheetnames)-1)); sh=w[w.sheetnames[pos]]
    return '<h3>'+esc(sh.title)+'</h3>'+table(sh.iter_rows(max_row=min(sh.max_row or 200,200),max_col=min(sh.max_column or 30,30),values_only=True)),pos,len(w.sheetnames)
   finally:w.close()
  if ext=='.docx':
   root=xml(z,'word/document.xml'); rel={}
   if 'word/_rels/document.xml.rels' in z.namelist():
    rel={e.get('Id'):posixpath.normpath(posixpath.join('word',e.get('Target',''))) for e in xml(z,'word/_rels/document.xml.rels') if e.get('TargetMode')!='External'}
   def paragraph(e):
    out=[]
    for n in e.iter():
     if n.tag=='{'+NS['w']+'}t':out.append(esc(n.text or ''))
     elif n.tag=='{'+NS['w']+'}tab':out.append('&nbsp;&nbsp;&nbsp;&nbsp;')
     elif n.tag in {'{'+NS['w']+'}br','{'+NS['w']+'}cr'}:out.append('<br/>')
     elif n.tag=='{'+NS['a']+'}blip':out.append(image(z,rel.get(n.get('{'+NS['r']+'}embed'),'')))
    return '<p>'+''.join(out)+'</p>'
   parts=[]
   for e in root.xpath('//w:body/*',namespaces=NS):
    if e.tag.endswith('}tbl'):
     parts.append('<table border="1" cellpadding="4">'+''.join('<tr>'+''.join('<td width="100">'+''.join(paragraph(p) for p in c.xpath('./w:p',namespaces=NS))+'</td>' for c in r.xpath('./w:tc',namespaces=NS))+'</tr>' for r in e.xpath('./w:tr',namespaces=NS))+'</table>')
    elif e.tag.endswith('}p'):parts.append(paragraph(e))
   return ''.join(parts),0,0
  if ext=='.pptx':
   names=sorted((n for n in z.namelist() if __import__('re').fullmatch(r'ppt/slides/slide\d+\.xml',n)),key=lambda n:int(Path(n).stem[5:])); pos=max(0,min(pos,len(names)-1)); name=names[pos]; root=xml(z,name); relname=posixpath.join(posixpath.dirname(name),'_rels',Path(name).name+'.rels'); rel={}
   if relname in z.namelist():rel={e.get('Id'):posixpath.normpath(posixpath.join(posixpath.dirname(name),e.get('Target',''))) for e in xml(z,relname) if e.get('TargetMode')!='External'}
   return ''.join('<p>'+esc(n.text or '')+'</p>' if n.tag.endswith('}t') else image(z,rel.get(n.get('{'+NS['r']+'}embed'),'')) for n in root.xpath('//a:t|//a:blip',namespaces=NS)),pos,len(names)
  root=xml(z,'content.xml')
  if ext=='.ods':
   sheets=root.xpath('//table:table',namespaces=NS); pos=max(0,min(pos,len(sheets)-1)); rows=[]
   for r in sheets[pos].xpath('./table:table-row',namespaces=NS)[:200]:
    row=[]
    for c in r.xpath('./table:table-cell|./table:covered-table-cell',namespaces=NS):
     row.extend([' '.join(c.xpath('.//text:p//text()',namespaces=NS))]*min(30,int(c.get('{'+NS['table']+'}number-columns-repeated','1'))));
     if len(row)>=30:break
    rows.append(row[:30])
   return table(rows),pos,len(sheets)
  pages=root.xpath('//draw:page',namespaces=NS) if ext=='.odp' else [root]; pos=max(0,min(pos,len(pages)-1)); parts=[]
  for n in pages[pos].xpath('.//text:p|.//text:h|.//draw:image',namespaces=NS):
   if n.tag.endswith('}image'):parts.append(image(z,n.get('{'+NS['xlink']+'}href','').removeprefix('./')))
   else:parts.append('<p>'+esc(''.join(n.itertext()))+'</p>')
  return ''.join(parts),pos,len(pages) if ext=='.odp' else 0

def libreoffice():
 for base in (os.environ.get('ProgramFiles'),os.environ.get('ProgramFiles(x86)')):
  if base:
   p=Path(base)/'LibreOffice/program/soffice.com'
   if p.is_file():return str(p)
 return shutil.which('libreoffice') or shutil.which('soffice')

def render_pdf(p,callback):
 exe=libreoffice()
 if not exe:return None
 with tempfile.TemporaryDirectory(prefix='fileindexer-office-') as tmp:
  root=Path(tmp); profile=root/'profile'; user=profile/'user'; user.mkdir(parents=True)
  (user/'registrymodifications.xcu').write_text('''<?xml version="1.0"?><oor:items xmlns:oor="http://openoffice.org/2001/registry"><item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item><item oor:path="/org.openoffice.Office.Writer/Content/Update"><prop oor:name="Link" oor:op="fuse"><value>0</value></prop></item></oor:items>''',encoding='utf-8')
  src=root/('document'+Path(p).suffix.lower()); shutil.copyfile(p,src)
  subprocess.run([exe,'-env:UserInstallation='+profile.as_uri(),'--headless','--nologo','--nodefault','--norestore','--convert-to','pdf','--outdir',tmp,str(src)],timeout=25,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  pdf=root/'document.pdf'
  return callback(str(pdf)) if pdf.is_file() else None
