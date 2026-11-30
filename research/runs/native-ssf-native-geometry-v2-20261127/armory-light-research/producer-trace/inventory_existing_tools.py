from pathlib import Path
import json,subprocess,hashlib
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130');B=Path(r'C:\Users\nahsh\mk port\Armageddon-backup')
out=[]
for folder in ['forks/mkoasm','forks/SSFExplorer','forks/ps2-re-tools','forks/ccc','forks/CodeMatcher','forks/MK-3D-Era-Decompilation','dependencies/decomp-kit','dependencies/librw']:
 p=B/folder
 def git(*a):
  x=subprocess.run(['git','-C',str(p),*a],capture_output=True,text=True)
  assert x.returncode==0,(folder,a,x.stderr)
  return x.stdout.strip()
 out.append(dict(path=str(p),exists=p.is_dir(),head=git('rev-parse','HEAD'),origin=git('remote','get-url','origin'),tracked_state=git('status','--porcelain','--untracked-files=no'),role='Existing read-only tool/reference; availability is not format/behavior verification'))
x=subprocess.run(['wsl','-d','MKAR-Decomp','--','find','/opt/mkar-decomp','-maxdepth','2','-iname','*light*'],capture_output=True)
assert x.returncode==0,(x.returncode,x.stderr)
(R/'WSL_LIGHT_SCRATCH_DIRECTORIES.log').write_bytes(x.stdout+x.stderr)
dirs=[p.name for p in (B/'forks').iterdir() if p.is_dir() and any(s in p.name.lower()for s in ('mko','ssf','ps2-re-tools','ccc','code'))]
report=dict(status='EXISTING_TOOL_AND_SCRATCH_AVAILABILITY_RECORDED',tools=out,wsl_light_scratch=x.stdout.decode(),windows_selected_work_roots=[str(p)for p in Path(r'D:\Codex\work').iterdir()if p.is_dir()and p.name.startswith('mkar-')and any(s in p.name for s in ('light','material'))],forks_selected_directories=dirs,canonical_tracked_source_edits=0,scope='Read-only bounded inventory; legacy sources remain unverified until selected code/data are joined.')
(R/'TOOL_AND_UNPUBLISHED_INVENTORY.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
print('EXISTING_TOOL_CHECKOUTS',len(out));print('WSL_LIGHT_SCRATCH',x.stdout.decode().strip())
