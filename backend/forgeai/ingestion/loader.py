from pathlib import Path
from hashlib import sha256
from ..models import Document
def _read(p):
 s=p.suffix.lower()
 if s in {'.txt','.md','.csv'}: return p.read_text(errors='ignore')
 if s=='.pdf':
  from pypdf import PdfReader; return '\n'.join((x.extract_text() or '') for x in PdfReader(str(p)).pages)
 if s=='.docx':
  from docx import Document as D; return '\n'.join(x.text for x in D(str(p)).paragraphs)
 raise ValueError(s)
def ingest(folder):
 root=Path(folder)
 if not root.exists(): raise FileNotFoundError(folder)
 out=[]; seen=set()
 for p in sorted(root.iterdir()):
  if not p.is_file(): continue
  try: text=_read(p).strip()
  except Exception: continue
  if not text: continue
  h=sha256(p.read_bytes()).hexdigest()
  if h in seen: continue
  seen.add(h); out.append(Document(name=p.name,path=str(p),text=text,sha256=h))
 if not out: raise ValueError('No readable documents found')
 return out
