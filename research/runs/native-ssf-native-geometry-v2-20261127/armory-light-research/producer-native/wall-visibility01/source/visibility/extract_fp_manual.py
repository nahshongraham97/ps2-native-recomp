from pathlib import Path
import hashlib,json
from pypdf import PdfReader
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\private-inputs\SLUS_214.10.Mortal_Kombat_Armageddon\.agents\skills\ps2-recomp\resources\pdfs\EE_Core_Instruction_Set_Manual.pdf')
b=P.read_bytes();assert hashlib.sha256(b).hexdigest()=='104205afc6f5a5071168d8bf693a6c8b4db9a02e1aa66eb51a828e8951f5c069'
pdf=PdfReader(P);rows=[]
for i,page in enumerate(pdf.pages):
 t=page.extract_text() or ''
 if i<36 or ('MULA.S' in t or 'MADDA.S' in t or 'MADD.S' in t or 'RSQRT.S' in t or 'round' in t.lower() and ('FPU' in t or 'floating-point' in t.lower())):
  p=R/f'EE-core-page-{i:03}.private.txt';p.write_text(t+'\n');rows.append(dict(pdf_index=i,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),path=str(p)))
  if i>=36:print('PAGE',i,t[:260].replace('\n',' '))
(R/'FP_MANUAL_PIN.json').write_text(json.dumps(dict(pdf=str(P),sha256=hashlib.sha256(b).hexdigest(),pages=rows),indent=2)+'\n')
