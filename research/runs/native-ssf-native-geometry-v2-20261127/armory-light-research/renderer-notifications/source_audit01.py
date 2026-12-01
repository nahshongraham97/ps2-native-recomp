from pathlib import Path
import json,hashlib,re,subprocess,os
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp';O=R/'source-audit01';O.mkdir()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
names=['runtime/include/mka/retail_renderer_notifications.hpp','runtime/src/native/retail_renderer_notifications.cpp','runtime/src/native/retail_first_scene_notifications.cpp','runtime/src/native/retail_first_scene_game_plugins_required.cpp']
bad=[]
for name in names:
 text=(F/name).read_text()
 for pattern in (r'\bc\s*\.\s*r\s*\[',r'\bg_ram\b',r'\$gp',r'\breinterpret_cast\b',r'\b(?:EeInterpreter|VuInterpreter|IopInterpreter)\b'):
  if re.search(pattern,text):bad.append(dict(path=name,pattern=pattern))
assert not bad
cache=(R/'build/CMakeCache.txt').read_text();compiler=Path(re.search(r'^CMAKE_CXX_COMPILER:[^=]+=(.*)$',cache,re.M)[1]);nm=compiler.parent/'llvm-nm.exe';rows=[]
for name in names:
 if not name.endswith('.cpp'):continue
 obj=R/'build/CMakeFiles/mka_native_retail_startup.dir'/Path(name+'.obj');assert obj.is_file()
 x=subprocess.run([str(nm),'--undefined-only','--demangle',str(obj)],capture_output=True,check=True)
 out=O/(Path(name).stem+'.undefined.log');out.write_bytes(x.stdout+x.stderr);rows.append(dict(source=name,object=dict(path=str(obj),sha256=sha(obj)),undefined_log=dict(path=str(out),sha256=sha(out))))
result=dict(status='PASS_SCOPED_TYPED_NOTIFICATION_PREFIX_SOURCE_OBJECT_AUDIT',source_sha256={n:sha(F/n) for n in names},forbidden_matches=bad,objects=rows,compiler_sha256=sha(compiler),scope='Only new typed Session registration/notification and required126420 prefix. Native game boot still refuses; no accepted gameplay or whole-program equivalence claim.',guest_address_layouts=0,oracle_runs=0,ledger_delta=0)
(O/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',newline='\n');print(result['status'])
