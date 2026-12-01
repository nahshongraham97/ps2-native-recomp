# Execute only after successful frozen59/65 baseline; separate focused coverage.
from pathlib import Path
import hashlib,json,os,subprocess,time,ctypes,shutil,re,traceback
R=Path(__file__).resolve().parent;B=R/'build';O=R/'notifications-focused01'
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
TARGET='test_native_retail_renderer_notifications'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for block in iter(lambda:f.read(1<<20),b''):h.update(block)
 return h.hexdigest()
def pin(p):p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def main():
 assert not O.exists()
 baseline=json.loads((R/'baseline-after03/RESULT.json').read_bytes())
 assert baseline['status']=='PASS' and baseline['targets']==59 and baseline['variants_passed']==65
 sources=json.loads((R/'baseline-after03/SOURCES_AFTER.json').read_bytes())
 assert all((F/n).is_file() and sha(F/n)==h for n,h in sources.items())
 assert shutil.disk_usage(R).free>=12*(1<<30)
 configured=json.loads((R/'CONFIGURE_PRIVATE01.json').read_bytes());assert configured['status']=='PASS'
 ninja=Path(configured['ninja']['path']);compiler=Path(configured['compiler']['path'])
 O.mkdir();T=O/'temp';T.mkdir();dump(O/'SOURCE_FILES.json',sources)
 k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),15)
 env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','MKA_','SDL_'))}
 env.update(TEMP=str(T),TMP=str(T),TMPDIR=str(T),XDG_CACHE_HOME=str(T),CLANG_MODULE_CACHE_PATH=str(T),MESA_SHADER_CACHE_DIR=str(T),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy',GIT_OPTIONAL_LOCKS='0')
 env['PATH']=str(compiler.parent)+os.pathsep+str(B)+os.pathsep+str(F/'third_party/sdl2/bin')+os.pathsep+env['PATH']
 def command(label,argv,timeout):
  started=time.monotonic();x=subprocess.run(argv,cwd=F,env=env,capture_output=True,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
  (O/(label+'.stdout.log')).write_bytes(x.stdout);(O/(label+'.stderr.log')).write_bytes(x.stderr)
  row=dict(argv=argv,exit_code=x.returncode,seconds=time.monotonic()-started,stdout=pin(O/(label+'.stdout.log')),stderr=pin(O/(label+'.stderr.log')))
  dump(O/(label+'.json'),row);print(label,x.returncode,flush=True)
  return x,row
 built=None;ran=None;fatal=None;counts=None;exe=B/(TARGET+'.exe')
 try:
  x,recipe=command('RECIPES',[str(ninja),'-C',str(B),'-t','commands',TARGET+'.exe'],120);assert x.returncode==0
  x,built=command('BUILD',[str(ninja),'-C',str(B),'-j3','-k1','-v',TARGET+'.exe'],1200);assert x.returncode==0,x.stderr[-5000:]
  x,ran=command('RUN',[str(exe)],120);assert x.returncode==0,x.stderr[-5000:]
  out=x.stdout.decode(errors='replace');assert 'NATIVE_RENDERER_NOTIFICATIONS_READY' in out
  match=re.search(r'PASS_NATIVE_RENDERER_NOTIFICATIONS (\d+) checks; (\d+) constructed source-derived vectors;',out);assert match,out[-3000:]
  counts=dict(checks=int(match[1]),constructed_source_derived_vectors=int(match[2]))
 except BaseException:
  fatal=traceback.format_exc();(O/'FATAL.txt').write_text(fatal,encoding='utf-8');print(fatal,flush=True)
 unchanged=all((F/n).is_file() and sha(F/n)==h for n,h in sources.items())
 dump(O/'SOURCE_FILES_AFTER.json',{n:sha(F/n) if (F/n).is_file() else None for n in sources})
 result=dict(schema='mkar.renderer-notifications.focused.v1',status='PASS' if fatal is None and unchanged else 'FAIL_PRESERVED',target=TARGET,build=built,run=ran,actual_counts=counts,binary=pin(exe) if exe.is_file() else None,source_manifest=pin(O/'SOURCE_FILES.json'),sources_unchanged=unchanged,compiler=pin(compiler),ninja=pin(ninja),cache=pin(B/'CMakeCache.txt'),build_ninja=pin(B/'build.ninja'),baseline59_65=pin(R/'baseline-after03/RESULT.json'),affinity_mask=15,max_jobs=3,run_flags=[],live_oracle_runs=0,game_runs=0,scope='Separate actual native notification component/no-flags client. Existing59/65 baseline count unchanged. No GPU/completion/126F90 full-owner/gameplay or physical EE claim.')
 dump(O/'RESULT.json',result);print('NOTIFICATIONS_FOCUSED',result['status'],json.dumps(counts),flush=True)
 raise SystemExit(0 if result['status']=='PASS' else 1)
if __name__=='__main__':main()
