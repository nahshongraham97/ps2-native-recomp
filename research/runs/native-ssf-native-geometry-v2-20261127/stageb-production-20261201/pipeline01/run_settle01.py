from pathlib import Path
import json,subprocess,sys
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');p=R/'pipeline01/build_settle01.py';text=(R/'focused02/build_stage.py').read_text(encoding='utf-8-sig').replace(r'\focused02',r'\pipeline01')
p.write_text(text,newline='\n')
targets=json.loads((R/'full-suite01/RESULT.json').read_text())['targets']
sys.exit(subprocess.call([sys.executable,'-B',str(p),'final-settle01',*targets]))
