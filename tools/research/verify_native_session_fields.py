"""Replay the eight reviewed Specular faults against immutable real native clients.

Uses the existing source-object injection/immutable-fixture mechanism. Reads
actual CMake Ninja recipes as files; never invokes Ninja/CMake or edits checkout.
"""
import argparse,ctypes,hashlib,json,os,re,shutil,subprocess,sys,time
from pathlib import Path

EXPECTED={'wrong_auxiliary_gate_owner','wrong_independent_field_store','missing_session_thread_admission'}
FAMILIES={'actual_session':('test_native_typed_v2_retail','tests/test_native_typed_v2_retail.cpp','','PASS test_native_typed_v2_retail:','FAIL test_native_typed_v2_retail: ','runtime/src/native/retail_game_session.cpp')}
SOURCES={'runtime/src/native/retail_game_session.cpp'}

def need(v,s):
 if not v:raise RuntimeError(s)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):
 with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(x,f,indent=2);f.write('\n')
def winargv(s):
 shell=ctypes.WinDLL('shell32',use_last_error=True)
 shell.CommandLineToArgvW.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_int)]
 shell.CommandLineToArgvW.restype=ctypes.POINTER(ctypes.c_wchar_p)
 n=ctypes.c_int();ptr=shell.CommandLineToArgvW(s,ctypes.byref(n));need(bool(ptr),'actual Windows argument parse')
 try:return[ptr[i]for i in range(n.value)]
 finally:
  free=ctypes.WinDLL('kernel32').LocalFree;free.argtypes=[ctypes.c_void_p];free(ptr)
def split(s):return winargv('tool '+s)[1:]if s else[]
def deescape(s):return s.replace('$ ', ' ').replace('$:',':').replace('$$','$')
def source_map(root):
 return {p.relative_to(root).as_posix():sha(p)for d in ['runtime','tests','cmake']for p in (root/d).rglob('*')if p.is_file()and p.suffix in {'.cpp','.hpp','.h','.inc','.cmake'}}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ['source-root','build-dir','work-dir','plan','build-receipt','positive-receipt']:
  p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--affinity-mask',type=lambda x:int(x,0),default=16)
 p.add_argument('--prepare-only',action='store_true')
 a=p.parse_args();need(os.name=='nt','Windows measured SDK required')
 root,build,out=a.source_root.resolve(),a.build_dir.resolve(),a.work_dir.resolve()
 need(build.drive.upper()==out.drive.upper()=='D:'and build.is_dir()and not out.exists(),'existing D build/fresh D output')
 need(not out.is_relative_to(root)and not out.is_relative_to(build),'private output outside checkout/build')
 need(shutil.disk_usage(out.parent).free>=12*(1<<30),'12GiB reserve')
 kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=ctypes.c_void_p
 kernel.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
 need(0<a.affinity_mask and a.affinity_mask.bit_count()<=3 and kernel.SetProcessAffinityMask(kernel.GetCurrentProcess(),a.affinity_mask),'set bounded inherited CPU affinity')
 br,pr,plan=read(a.build_receipt),read(a.positive_receipt),read(a.plan)
 need(br['status']=='PASS'and br['exit_code']==0,'actual successful upstream build')
 need(pr['status']=='PASS'and pr['build_receipt_sha256']==sha(a.build_receipt),'actual positives join this build')
 need(plan['schema']=='mkar.session-scalar.source-plants.v1'and plan['count']==3 and {x['name']for x in plan['plants']}==EXPECTED,'closed reviewed eight-fault catalogue')
 out.mkdir()
 for d in ['temp','cache','cwd','sources']:(out/d).mkdir()
 env={k:v for k,v in os.environ.items()if not k.startswith(('MKA_','PS2_','SDL_'))}
 env.pop('MK_LMSTUDIO_API_TOKEN',None)
 env.update(TEMP=str(out/'temp'),TMP=str(out/'temp'),TMPDIR=str(out/'temp'),XDG_CACHE_HOME=str(out/'cache'),LLVM_CACHE_DIR=str(out/'cache'),CLANG_MODULE_CACHE_PATH=str(out/'cache'),PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1')
 cache=(build/'CMakeCache.txt').read_text()
 m=re.search(r'^CMAKE_CXX_COMPILER:[^=]+=(.*)$',cache,re.M);need(m,'actual configured compiler')
 compiler=Path(m[1]).resolve();env['PATH']=str(build)+os.pathsep+str(compiler.parent)+os.pathsep+env.get('PATH','')
 text=(build/'build.ninja').read_text();rules=(build/'CMakeFiles/rules.ninja').read_text()
 locked={};commands=[];cases=[];recipes={};families={};epoch_before=source_map(root)
 save(out/'SOURCE_EPOCH_BEFORE.json',epoch_before)
 result=dict(schema='mkar.session-scalar.falsification.v1',status='PREPARING',source_root=str(root),build_dir=str(build),upstream_build=pin(a.build_receipt),upstream_positive=pin(a.positive_receipt),authored_plan=pin(a.plan),controller=pin(__file__),affinity_mask=a.affinity_mask,sequential_private_compilers=True,fixture_mutations=0,ninja_invocations=0,canonical_writes=0,oracle_runs=0,new_credit=0)
 def lock(p):
  p=Path(p).resolve();need(p.is_file(),'existing consumed file '+str(p));h=sha(p)
  need(locked.setdefault(str(p),h)==h,'consumed input changed during seal '+str(p));return pin(p)
 def unchanged():return[p for p,h in locked.items()if not Path(p).is_file()or sha(p)!=h]
 def checkpoint(status=None):
  if status:result['status']=status
  result.update(cases=cases,commands=commands,locked=locked,changed_inputs=unchanged(),private_positive_count=sum(x['kind']=='positive'and x['status']=='PASS'for x in cases),source_plant_count=sum(x['kind']=='plant'and x['status']=='PASS'for x in cases))
  (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 def run(args,label,cwd=build,timeout=90):
  args=list(map(str,args));start=time.time();stdout_path=out/(label+'.stdout.log');stderr_path=out/(label+'.stderr.log')
  try:
   r=subprocess.run(args,cwd=cwd,env=env,capture_output=True,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
   code,stdout,stderr,timed=r.returncode,r.stdout,r.stderr,False
  except subprocess.TimeoutExpired as e:code,stdout,stderr,timed=None,e.stdout or b'',e.stderr or b'',True
  stdout_path.write_bytes(stdout);stderr_path.write_bytes(stderr)
  row=dict(argv=args,cwd=str(cwd),exit_code=code,timed_out=timed,seconds=time.time()-start,stdout=pin(stdout_path),stderr=pin(stderr_path));commands.append(row);checkpoint()
  return row,stdout,stderr
 def checked(args,label):
  row,so,se=run(args,label);need(row['exit_code']==0 and not row['timed_out'],'command failed; preserved '+label);return so,se
 def block(output):
  q=re.search(r'^build '+re.escape(output)+r':[^\n]*\n(?:  [^\n]*\n)*',text,re.M);need(q is not None,'actual Ninja edge '+output)
  b=q.group();props=dict(re.findall(r'^  ([A-Z_]+) = (.*)$',b,re.M));return b,props
 def compile_recipe(relative):
  if relative in recipes:return recipes[relative]
  source=root/relative;need(source.is_file(),'actual source '+relative)
  candidates=[]
  for line in text.splitlines():
   if line.startswith('build ')and ': CXX_COMPILER__'in line:
    tail=line.split(': ',1)[1].split(' ',1)[1].split(' || ',1)[0].strip()
    if Path(deescape(tail)).resolve()==source.resolve():candidates.append(line.split(': ',1)[0][6:])
  need(len(candidates)==1,'unique measured object recipe '+relative)
  obj=candidates[0];b,props=block(obj);rule=b.splitlines()[0].split(': ',1)[1].split(' ',1)[0]
  need('unscanned'in rule and not props.get('LAUNCHER')and not props.get('CODE_CHECK'),'plain actual C++ recipe')
  rr=re.search(r'^rule '+re.escape(rule)+r'\n(?:  [^\n]*\n)*',rules,re.M);need(rr and '$DEFINES $INCLUDES $FLAGS -MD -MT $out -MF $DEP_FILE -o $out -c $in'in rr.group(),'reviewed native compile rule')
  args=[str(compiler),*split(props.get('DEFINES','')),*split(props.get('INCLUDES','')),*split(props['FLAGS']),'-MD','-MT',obj,'-MF',props['DEP_FILE'],'-o',obj,'-c',str(source)]
  need(not any(x.startswith('@')or'flto'in x for x in args),'no response/LTO bypass')
  original=lock(build/obj);lock(source)
  private=out/'sources'/Path(relative).name;private.write_bytes(source.read_bytes())
  # A preprocessing-only compiler invocation discovers its real current source/
  # SDK include closure without invoking Ninja or creating any shared artifact.
  dep=out/(source.stem+'.original.d');pre=args[:args.index('-MD')]+['-M','-MT',obj,'-MF',str(dep),str(source)]
  checked(pre,'seal_'+source.stem)
  deps=dep.read_text().replace('\\\n',' ').split(': ',1)[1]
  dependency_pins=[]
  for token in re.findall(r'(?:\\.|[^\s])+',deps):
   pth=(build/re.sub(r'\\([ #:$\\])',r'\1',token)).resolve();dependency_pins.append(lock(pth))
  need(dependency_pins,'actual nonempty compiler dependency closure')
  recipes[relative]=dict(argv=args,source=pin(source),private_original=pin(private),object=original,dependencies=dependency_pins)
  return recipes[relative]
 def link_recipe(key,data):
  target,fixture,ready,passed,prefix,positive_source=data
  exe=build/(target+'.exe');need(exe.is_file(),'actual measured target exists')
  fr=compile_recipe(fixture);b,props=block(target+'.exe')
  need(props.get('PRE_LINK')=='cd .'and props.get('POST_BUILD')=='cd .','no hidden pre/post link execution')
  rule=b.splitlines()[0].split(': ',1)[1].split(' ',1)[0]
  rr=re.search(r'^rule '+re.escape(rule)+r'\n(?:  [^\n]*\n)*',rules,re.M)
  need(rr and '$FLAGS $LINK_FLAGS $in -o $TARGET_FILE -Wl,--out-implib,$TARGET_IMPLIB -Wl,--major-image-version,0,--minor-image-version,0 $LINK_PATH $LINK_LIBRARIES'in rr.group(),'actual native link rule')
  first=b.splitlines()[0].split(': ',1)[1].split(' ',1)[1].split(' | ',1)[0]
  inputs=split(deescape(first));need(inputs==[str(Path(fr['object']['path']).relative_to(build)).replace('\\','/')],'one immutable original fixture object')
  link=[str(compiler),*split(props['FLAGS']),*split(props.get('LINK_FLAGS','')),*inputs,'-o',props['TARGET_FILE'],'-Wl,--out-implib,'+props['TARGET_IMPLIB'],'-Wl,--major-image-version,0,--minor-image-version,0',*split(props.get('LINK_PATH','')),*split(props['LINK_LIBRARIES'])]
  need(not any(x.startswith('@')or'whole-archive'in x or'allow-multiple-definition'in x or'flto'in x for x in link),'ordinary archive link without duplicate/LTO bypass')
  for token in link:
   if not token.startswith('-')and Path(token).suffix.lower()in {'.obj','.o','.a','.lib'}:lock(build/token)
  _,selected=checked([*link,'-###'],'seal_'+target+'_sdk')
  lines=[x.strip()for x in selected.decode().splitlines()if x.strip().startswith('"')and('ld.lld'in x or'ld.exe'in x)]
  need(len(lines)==1,'one actual compiler-selected SDK linker')
  ld=winargv(lines[0]);lp=Path(ld[0]);lp=lp if lp.is_file()else Path(str(lp)+'.exe');lock(lp)
  outputs={i+1 for i,t in enumerate(ld)if t in {'-o','--output','--out-implib'}};search=[]
  for i,t in enumerate(ld):
   if t.startswith('-L')and len(t)>2:search.append((build/t[2:]).resolve())
   elif t=='-L':search.append((build/ld[i+1]).resolve())
   elif i not in outputs and not t.startswith('-')and Path(t).suffix.lower()in {'.obj','.o','.a','.lib'}:lock(build/t)
  static=False
  for t in ld:
   if t in {'-Bstatic','--Bstatic','-static'}:static=True
   if t in {'-Bdynamic','--Bdynamic'}:static=False
   if t.startswith('-l'):
    name=t[2:];names=[name[1:]]if name.startswith(':')else['lib'+name+'.a']if static else['lib'+name+'.dll.a','lib'+name+'.a']
    found=next((d/n for d in search for n in names if(d/n).is_file()),None);need(found is not None,'actual SDK library '+t);lock(found)
  lock(exe)
  families[key]=dict(target=target,fixture=fr,ready=ready,passed=passed,fail_prefix=prefix,positive_source=positive_source,binary=pin(exe),link=link,selected_linker=ld)
 try:
  for path in [__file__,a.plan,a.build_receipt,a.positive_receipt,build/'build.ninja',build/'CMakeCache.txt',build/'CMakeFiles/rules.ninja',build/'.ninja_log',build/'.ninja_deps',compiler]:lock(path)
  for path in compiler.parent.glob('*.dll'):lock(path)
  for n in ['clang-23.exe','clang-target-wrapper.exe','ld.lld.exe']:lock(compiler.parent/n)
  for path in build.glob('*.dll'):lock(path)
  # Keep all actual header inputs stable while Root's separately authored,
  # uncompiled Raster CPP change remains a separately recorded source delta.
  for directory in ['runtime/include','tests']:
   for path in(root/directory).rglob('*'):
    if path.is_file()and path.suffix in {'.h','.hpp','.inc'}:lock(path)
  for key,data in FAMILIES.items():link_recipe(key,data)
  normalized=[]
  for row in plan['plants']:
   relative='runtime/src/native/'+Path(row['source']['path']).name;need(relative in SOURCES,'closed actual source family')
   need(sha(root/relative)==row['source']['sha256'],'actual adopted source equals reviewed fault bytes')
   need((root/relative).read_text().count(row['match'])==1,'unique mutation '+row['name'])
   family=families[row['family']];fixture=Path(family['fixture']['source']['path']).read_text()
   need(fixture.count('"'+row['expected_assertion']+'"')==1,'unique immutable assertion '+row['name'])
   compile_recipe(relative);normalized.append(dict(row,relative_source=relative))
  # Verify each original full CPP object is exactly present in the measured
  # current startup archive, then retain its private original bytes/hash.
  ar=compiler.parent/'llvm-ar.exe';lock(ar)
  for relative in SOURCES:
   recipe=recipes[relative];name=Path(recipe['object']['path']).name
   raw,_=checked([ar,'p',build/'libmka_native_retail_game_session.a',name],'archive_'+Path(relative).stem)
   need(hashlib.sha256(raw).hexdigest()==recipe['object']['sha256'],'original object matches actual startup archive member '+name)
  seal=dict(schema='mkar.session-scalar.replay-seal.v1',source_root=str(root),build_dir=str(build),upstream_build=pin(a.build_receipt),upstream_positive=pin(a.positive_receipt),authored_plan=pin(a.plan),plants=normalized,recipes=recipes,families=families,locked=locked,source_epoch_before=pin(out/'SOURCE_EPOCH_BEFORE.json'))
  save(out/'SEAL.json',seal);need(not unchanged(),'locked closure changed before replay')
  if a.prepare_only:checkpoint('PREPARED_NO_PRIVATE_COMPILE_OR_TEST');return 0
  controls=[dict(name='positive_'+k,family=k,relative_source=f['positive_source'],expected_assertion=None)for k,f in families.items()]
  for case in controls+normalized:
   need(not unchanged(),'locked source/artifact/SDK drift before '+case['name'])
   family=families[case['family']];relative=case['relative_source'];recipe=recipes[relative]
   directory=out/case['name'];directory.mkdir();cpp=directory/'candidate.cpp';obj=directory/'candidate.obj';exe=directory/(family['target']+'.exe')
   payload=Path(recipe['private_original']['path']).read_bytes()
   mutant=case['expected_assertion']is not None
   if mutant:
    original=payload.decode('utf-8');need(original.count(case['match'])==1,'still unique original mutation');payload=original.replace(case['match'],case['replacement'],1).encode()
   cpp.write_bytes(payload);c=list(recipe['argv']);c[1:1]=['-iquote',str((root/relative).parent)]
   c[c.index('-c')+1]=str(cpp);c[c.index('-o')+1]=str(obj)
   for flag in ['-MF','-MT','-MQ']:
    if flag in c:c[c.index(flag)+1]=str(directory/('candidate.d'if flag=='-MF'else'candidate.obj'))
   checked(c,case['name']+'_compile')
   deptext=(directory/'candidate.d').read_text().replace('\\\n',' ').split(': ',1)[1];dep_pins=[]
   for token in re.findall(r'(?:\\.|[^\s])+',deptext):
    dep=(build/re.sub(r'\\([ #:$\\])',r'\1',token)).resolve();need(dep==cpp.resolve()or locked.get(str(dep))==sha(dep),'private dependency outside sealed actual closure');dep_pins.append(pin(dep))
   link=list(family['link']);link[link.index('-o')+1]=str(exe)
   for i,t in enumerate(link):
    if t.startswith('-Wl,--out-implib,'):link[i]='-Wl,--out-implib,'+str(directory/'isolated.dll.a')
   fixture=family['fixture']['object'];need(pin(Path(fixture['path']))==fixture,'immutable fixture object before link')
   fixture_token=next(t for t in link if not t.startswith('-')and(build/t).resolve()==Path(fixture['path']).resolve())
   link.insert(link.index(fixture_token)+1,str(obj));mapfile=directory/'actual-link.map';link.append('-Wl,-Map,'+str(mapfile))
   checked(link,case['name']+'_link');maptext=mapfile.read_text(errors='replace')
   need('candidate.obj'in maptext and ('.a('+Path(recipe['object']['path']).name+')')not in maptext,'private whole CPP selected without original archive member')
   binary=pin(exe);args=[exe]
   if case['family']=='actual_shared_gpu_service':args.append(directory/'gpu-output')
   row,so,se=run(args,case['name']+'_run',out/'cwd');stdout=so.decode('utf-8','replace');stderr=se.decode('utf-8','replace')
   okay=not row['timed_out']and family['ready']in stdout and binary==pin(exe)and not unchanged()
   if mutant:okay=okay and row['exit_code']==1 and family['fail_prefix']+case['expected_assertion']in stderr and family['passed']not in stdout
   else:okay=okay and row['exit_code']==0 and family['passed']in stdout
   if case['family']=='actual_shared_gpu_service':okay=okay and 'SPECULAR_GPU_ACTUAL_DRAW_REACHED'in stdout
   observed=dict(name=case['name'],family=case['family'],kind='plant'if mutant else'positive',status='PASS'if okay else'FAIL_PRESERVED',expected_assertion=case['expected_assertion'],original_source=recipe['source'],private_source=pin(cpp),original_object=recipe['object'],mutated_object=pin(obj),immutable_fixture=family['fixture']['source'],immutable_fixture_object=fixture,binary=binary,link_map=pin(mapfile),dependencies=dep_pins,run=row)
   cases.append(observed);save(directory/'RESULT.json',observed);checkpoint();print(case['name'],observed['status'],flush=True);need(okay,'private case failed; stopped '+case['name'])
  checkpoint('PASS_3_PLANTS_1_PRIVATE_POSITIVE')
 except Exception as e:
  result['error']=str(e);checkpoint('FAIL_PRESERVED');print('FAIL_PRESERVED',str(e),flush=True)
 finally:
  after=source_map(root);save(out/'SOURCE_EPOCH_AFTER.json',after)
  result['all_source_epoch_changes']=[p for p in sorted(set(epoch_before)|set(after))if epoch_before.get(p)!=after.get(p)]
  result['epoch_note']='Frozen scalar-fields build02/positive02 epoch: actual immutable retail-v2 fixture, Session CPP object/archive, compiler/SDK closure; no Ninja or canonical writes.'
  checkpoint()
 return 0 if result['status']in {'PASS_3_PLANTS_1_PRIVATE_POSITIVE','PREPARED_NO_PRIVATE_COMPILE_OR_TEST'}else 1
if __name__=='__main__':sys.exit(main())
