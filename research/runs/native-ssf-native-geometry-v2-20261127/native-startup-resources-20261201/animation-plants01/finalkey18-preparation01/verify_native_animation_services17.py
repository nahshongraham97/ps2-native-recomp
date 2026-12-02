"""Falsify pinned Registry/HAnim/Skin native component contracts with immutable native clients.

Only private D: CPP copies are compiled. No checkout/build mutation, header or
fixture mutation, oracle launch, GPU claim or source-constructor success credit.
"""
from __future__ import annotations
import argparse,ctypes,hashlib,json,os,re,shutil,subprocess,sys
from pathlib import Path

ALLOWED={'registry': ('test_native_retail_animation_types.exe', 'tests/test_retail_animation_types.cpp', 'NATIVE_ANIMATION_TYPES_READY', 'PASS_NATIVE_ANIMATION_TYPES', 'FAIL animation types: '), 'hanim': ('test_native_retail_hanim.exe', 'tests/test_retail_hanim.cpp', 'NATIVE_HANIM_READY', 'PASS_NATIVE_HANIM', 'FAIL HAnim: '), 'skin': ('test_native_retail_skin_plugins.exe', 'tests/test_retail_skin_plugins.cpp', 'NATIVE_SKIN_PLUGIN_RESOURCES_READY', 'PASS_NATIVE_SKIN_PLUGIN_RESOURCES', 'FAIL native Skin resources: ')}
SOURCES={'runtime/src/native/retail_animation_types.cpp','runtime/src/native/retail_skin_resources.cpp','runtime/src/native/retail_hanim.cpp','runtime/src/native/retail_renderer_core.cpp','runtime/src/native/retail_renderer_ssf_objects.cpp','runtime/src/native/retail_ssf_objects.cpp'}
EXPECTED_PLANTS=set(['hanim_empty_source_clears_destination', 'hanim_serialized_node_index_replaced', 'hanim_unproduced_palette_invented', 'registry_codec_refusal_swallowed', 'registry_duplicate_error_plugin_corrupt', 'registry_interpolator_source_arguments_swapped', 'skin_index255_weight_carry_wrong_bit', 'skin_native_influence_counts_dropped', 'skin_raw_weight_prefix_numeric_zero', 'skin_resource_reentry_guard_disabled', 'skin_retired_tombstone_after_parent_admission', 'source_pose_actual_binding_forced_false', 'source_pose_empty_binding_forced_true', 'source_pose_live_requirement_recheck_skipped', 'source_pose_move_invents_requirement', 'ssf504_core_pending_admission_bypassed', 'ssf504_finish_retry_skipped'])
RECEIPT_SCHEMA='mkar.animation-services.buildless-focus.v2'

def need(value,message):
 if not value:raise RuntimeError(message)
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def pin(path):
 p=Path(path).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def save(path,value):
 with path.open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,indent=2);f.write('\n')
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def argv(command):
 shell=ctypes.WinDLL('shell32',use_last_error=True)
 shell.CommandLineToArgvW.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_int)]
 shell.CommandLineToArgvW.restype=ctypes.POINTER(ctypes.c_wchar_p)
 n=ctypes.c_int();ptr=shell.CommandLineToArgvW(command,ctypes.byref(n));need(bool(ptr),'parse Windows recipe')
 try:return [ptr[i] for i in range(n.value)]
 finally:
  free=ctypes.WinDLL('kernel32').LocalFree;free.argtypes=[ctypes.c_void_p];free(ptr)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('source-root','build-dir','work-dir','compiler','plan','build-receipt','artifact-manifest','original-volume'):
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--preflight-only',action='store_true')
 p.add_argument('--affinity-mask',type=lambda value:int(value,0),default=15)
 a=p.parse_args();need(os.name=='nt','actual Windows recipes required')
 need(a.affinity_mask>0 and a.affinity_mask.bit_count()<=4,'one to four inherited worker CPUs')
 kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=ctypes.c_void_p
 kernel.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
 need(kernel.SetProcessAffinityMask(kernel.GetCurrentProcess(),a.affinity_mask),'set inherited process affinity')
 root,build,out,compiler=a.source_root.resolve(),a.build_dir.resolve(),a.work_dir.resolve(),a.compiler.resolve()
 volume=a.original_volume.resolve();need(volume.is_dir(),'existing read-only native volume')
 need(build.drive.upper()==out.drive.upper()=='D:','build and output must be on D:')
 need(build.is_dir() and not out.exists() and not out.is_relative_to(build) and not out.is_relative_to(root),'fresh private output separate from checkout/build')
 need(shutil.disk_usage(build).free>=12*(1<<30),'12 GiB storage reserve')
 plan=read(a.plan);receipt=read(a.build_receipt);artifacts=read(a.artifact_manifest)
 need(plan.get('schema')=='mkar.animation-services.source-plans.v1' and Path(plan['source_root']).resolve()==root,'authored bounded plan and source identity')
 need(receipt.get('schema')==RECEIPT_SCHEMA and receipt.get('status')=='PASS' and receipt.get('source_changes')==[] and receipt.get('artifact_changes')==[] and receipt.get('sdk_dependency_changes')==[] and receipt.get('build_performed') is False and receipt['build']['status']=='NOT_RUN_BUILDLESS_REPLAY' and receipt['build']['exit_code'] is None,'passing actual buildless focused replay with immutable source/artifact/SDK snapshots')
 need(receipt.get('build_targets')==4 and receipt.get('targets_executed')==4 and receipt.get('targets_passed')==4 and {r['target'] for r in receipt['results']}=={'test_native_retail_world_object_services','test_native_retail_animation_types','test_native_retail_hanim','test_native_retail_skin_plugins'},'actual four-target/four-client focused batch')
 need(sha(a.artifact_manifest)==receipt['artifact_manifest']['sha256'] and Path(receipt['artifact_manifest']['path']).resolve()==a.artifact_manifest.resolve(),'actual focused receipt artifact manifest')
 source_manifest=Path(receipt['source_manifest']['path']);need(sha(source_manifest)==receipt['source_manifest']['sha256'],'frozen focused source manifest')
 measured_sources=read(source_manifest)
 dependency_manifest=Path(receipt['dependency_manifest']['path']);need(sha(dependency_manifest)==receipt['dependency_manifest']['sha256'],'measured actual dependency/SDK closure manifest')
 measured_dependencies=read(dependency_manifest)
 families=plan['families'];plants=plan['plants']
 need(set(families)==set(ALLOWED) and len(plants)==17,'exact three mutation families and seventeen plants')
 need({r['name'] for r in plants}==EXPECTED_PLANTS,'closed seventeen-plant catalogue')
 need(sha(a.build_receipt)==plan['build_receipt']['sha256'] and sha(a.artifact_manifest)==plan['artifact_manifest']['sha256'],'reviewed actual focused receipt and artifacts')
 for key,f in families.items():
  need(tuple(f[n] for n in ('target','fixture','ready','passed','fail_prefix'))==ALLOWED[key] and f['argv']==['{volume}'] and f['positive_source'] in SOURCES,'immutable allowed fixture/argv/markers')
 for name,digest in plan['frozen_source_pins'].items():
  path=(root/name).resolve();need(path.is_relative_to(root) and path.is_file() and sha(path)==digest and measured_sources.get(name)==digest,'source joins focused-build and authored pins: '+name)
 for row in plants:
  need(re.fullmatch('[a-z][a-z0-9_]*',row['name']) and row['family'] in families and row['source'] in SOURCES,'bounded private CPP plant')
  text=(root/row['source']).read_text();need(1<=len(row['edits'])<=4,'bounded exact edit count')
  for e in row['edits']:
   need(e['old']!=e['new'] and text.count(e['old'])==1,'unique source edit: '+row['name']);text=text.replace(e['old'],e['new'],1)
  fixture=(root/families[row['family']]['fixture']).read_text()
  need(fixture.count('"'+row['expected_assertion']+'"')==1,'immutable unique expected assertion')
 cache=(build/'CMakeCache.txt').read_text()
 def cached(name):
  m=re.search(r'^'+re.escape(name)+r':[^=]+=(.*)$',cache,re.M);need(m is not None,'actual configured tool: '+name);return Path(m[1]).resolve()
 need(compiler==cached('CMAKE_CXX_COMPILER') and sha(compiler)==receipt['compiler']['sha256'],'configured and measured compiler')
 ninja=cached('CMAKE_MAKE_PROGRAM');need(sha(ninja)==receipt['ninja']['sha256'],'measured Ninja')
 out.mkdir(parents=True)
 for name in ('temp','cache','cwd'):(out/name).mkdir()
 env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','MKA_','SDL_'))}
 env.pop('MK_LMSTUDIO_API_TOKEN',None)
 env.update(TEMP=str(out/'temp'),TMP=str(out/'temp'),TMPDIR=str(out/'temp'),XDG_CACHE_HOME=str(out/'cache'),
  CLANG_MODULE_CACHE_PATH=str(out/'cache'),PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
 env['PATH']=str(build)+os.pathsep+str(compiler.parent)+os.pathsep+env.get('PATH','')
 locked={};commands=[];cases=[];recipes={};links={};link_closures={}
 result=dict(schema='mkar.animation-services.falsification.v1',status='PREPARING',source_root=str(root),build_dir=str(build),
  fixture_mutations=0,oracle_runs=0,native_credit_added=0,affinity_mask=a.affinity_mask,sequential_compilers=True,plan=pin(a.plan),build_receipt=pin(a.build_receipt),artifact_manifest=pin(a.artifact_manifest))
 def lock(path,measured=True):
  path=Path(path).resolve();need(path.is_file(),'existing closure input: '+str(path));digest=sha(path)
  if measured and path.is_relative_to(build):
   relative=path.relative_to(build).as_posix();need(relative in artifacts and artifacts[relative]['sha256']==digest,'actual artifact joins focused-build manifest: '+relative)
  if str(path) in measured_dependencies:need(measured_dependencies[str(path)]['sha256']==digest,'actual dependency joins measured SDK/source closure: '+str(path))
  if path.is_relative_to(compiler.parent.parent):need(str(path) in measured_dependencies,'compiler SDK input was not measured in focused closure: '+str(path))
  old=locked.setdefault(str(path),digest);need(old==digest,'closure changed during inspection')
 def unchanged():return [n for n,h in locked.items() if not Path(n).is_file() or sha(n)!=h]
 def run(command,label,cwd=build,timeout=300):
  command=list(map(str,command))
  try:
   r=subprocess.run(command,cwd=cwd,env=env,capture_output=True,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
   code,stdout,stderr,expired=r.returncode,r.stdout,r.stderr,False
  except subprocess.TimeoutExpired as e:code,stdout,stderr,expired=None,e.stdout or b'',e.stderr or b'',True
  log=out/(label+'.log');log.write_bytes(stdout+b'\nSTDERR\n'+stderr)
  row=dict(argv=command,cwd=str(cwd),exit_code=code,timed_out=expired,log=pin(log));commands.append(row)
  return row,stdout.decode('utf-8','replace'),stderr.decode('utf-8','replace')
 def checked(command,label):
  row,stdout,stderr=run(command,label);need(row['exit_code']==0 and not row['timed_out'],'command failed, retained: '+label);return stdout,stderr
 def binary_lock(path):lock(path)
 try:
  for path in (compiler,ninja,a.plan,a.build_receipt,a.artifact_manifest,source_manifest,dependency_manifest,Path(__file__),build/'build.ninja',build/'CMakeCache.txt',build/'CMakeFiles/rules.ninja'):lock(path)
  for name in ('.ninja_deps','.ninja_log'):lock(build/name,False)
  for directory in ('runtime','tests'):
   for path in (root/directory).rglob('*'):
    if path.is_file() and path.suffix in ('.cpp','.hpp','.h','.inc'):lock(path)
  for directory in (build,compiler.parent):
   for path in directory.glob('*.dll'):lock(path)
  db=json.loads(checked([ninja,'-C',build,'-t','compdb'],'compdb')[0])
  def recipe(relative):
   if relative in recipes:return recipes[relative]
   found=[r for r in db if (build/r['file']).resolve()==(root/relative).resolve()]
   need(len(found)==1 and Path(found[0]['directory']).resolve()==build,'unique actual compile recipe: '+relative)
   row=found[0];args=argv(row['command'])
   need(Path(args[0]).resolve()==compiler and '-c' in args and '-o' in args and not any(x.startswith('@') or x.startswith('-flto') for x in args),'regular measured compile without response/LTO')
   binary_lock(build/row['output'])
   deps=checked([ninja,'-C',build,'-t','deps',row['output']],'deps_'+str(len(commands)))[0]
   need('(VALID)' in deps.splitlines()[0],'valid original compiler dependency closure')
   paths=[(build/line.strip()).resolve() for line in deps.splitlines()[1:] if line.startswith('    ')]
   need(paths,'nonempty dependency closure')
   for path in paths:lock(path)
   recipes[relative]=(row,args);return row,args
  def link_recipe(key,family):
   exe=build/family['target'];binary_lock(exe)
   prior=[r for r in receipt['results'] if r['target']+'.exe'==family['target']]
   need(len(prior)==1 and prior[0]['status']=='PASS' and prior[0]['exit_code']==0 and sha(exe)==prior[0]['binary']['sha256'],'immutable measured positive binary')
   need([str(Path(x).resolve()) for x in prior[0]['argv']]==[str(exe),str(volume)],'exact measured client argv/volume')
   raw=checked([ninja,'-C',build,'-t','commands',family['target']],key+'_actual_link')[0]
   matches=[s for s in raw.splitlines() if ' -o '+family['target']+' ' in s];need(len(matches)==1,'unique actual target link')
   line=matches[0];at=line.replace('\\','/').lower().index(str(compiler).replace('\\','/').lower());begin=at-1 if at and line[at-1]=='"' else at;end=line.find(' && ',at)
   need(end>=0,'actual CMake shell link boundary');link=argv(line[begin:end])
   need(Path(link[0]).resolve()==compiler and not any(x.startswith('@') or 'whole-archive' in x or 'allow-multiple-definition' in x or 'lto' in x for x in link),'regular native archive link without duplicate/LTO bypass')
   fixture,_=recipe(family['fixture']);need(link.count(fixture['output'])==1,'one immutable actual fixture object')
   for token in link[1:]:
    if not token.startswith('-') and Path(token).suffix.lower() in ('.a','.lib','.obj','.o','.dll'):binary_lock(build/token)
   _,dry=checked([*link,'-###'],key+'_selected_sdk_recipe')
   lines=[s.strip() for s in dry.splitlines() if s.strip().startswith('"') and ('ld.lld' in s or 'ld.exe' in s)];need(len(lines)==1,'unique compiler-selected linker recipe')
   ld=argv(lines[0]);raw_linker=Path(ld[0]);resolved=raw_linker;mode='exact_existing_driver_path'
   if not raw_linker.is_file():
    need(raw_linker.is_absolute() and raw_linker.suffix.lower()!='.exe','only exact Windows qualified .exe resolution')
    resolved=Path(str(raw_linker)+'.exe');need(resolved.is_file(),'exact qualified linker plus.exe');mode='windows_qualified_exe_suffix'
   lock(resolved);outputs=[];output_indices=set();search=[]
   for i,token in enumerate(ld):
    if token in ('-o','--output','--out-implib'):
     need(i+1<len(ld),'explicit linker output operand');output_indices.add(i+1);outputs.append(dict(option=token,raw=ld[i+1]))
   for i,token in enumerate(ld):
    if token.startswith('-L') and len(token)>2:search.append((build/token[2:]).resolve())
    elif token=='-L':search.append((build/ld[i+1]).resolve())
    elif i not in output_indices and not token.startswith('-') and Path(token).suffix.lower() in ('.a','.lib','.obj','.o'):lock(build/token)
   static=False;libraries=[]
   for token in ld:
    if token in ('-Bstatic','--Bstatic','-static'):static=True
    elif token in ('-Bdynamic','--Bdynamic'):static=False
    if token.startswith('-l'):
     name=token[2:];names=[name[1:]] if name.startswith(':') else ['lib'+name+'.a'] if static else ['lib'+name+'.dll.a','lib'+name+'.a']
     found=next((d/n for d in search for n in names if (d/n).is_file()),None);need(found is not None,'resolved exact SDK input: '+token);lock(found);libraries.append(dict(argument=token,static=static,input=pin(found)))
   links[key]=link;link_closures[key]=dict(raw_recipe=ld,linker_resolution=dict(raw_driver_name=ld[0],mode=mode,executable=pin(resolved)),outputs=outputs,libraries=libraries)
  for key,family in families.items():recipe(family['positive_source']);link_recipe(key,family)
  for row in plants:
   r,_=recipe(row['source']);need(r['output'] not in links[row['family']],'mutated full CPP object must be isolated inside original archive')
  positives=plan['positive_controls']
  for control in positives:
   for relative in control['sources']:recipe(relative)
  need(len(positives)==2 and {x['name'] for x in positives}=={'positive_registry_hanim','positive_skin'},'exact two reviewed private controls')
  need(positives[0]['family']=='hanim' and positives[0]['sources']==[families['registry']['positive_source'],families['hanim']['positive_source']] and positives[1]['family']=='skin' and positives[1]['sources']==[families['skin']['positive_source'],'runtime/src/native/retail_renderer_core.cpp','runtime/src/native/retail_renderer_ssf_objects.cpp','runtime/src/native/retail_ssf_objects.cpp'],'private controls cover every replacement source through actual HAnim and Skin fixture links')
  need(not unchanged(),'closure changed during preparation')
  save(out/'PLAN.json',dict(result,status='PINNED_PREFLIGHT',authored_plan=plan,locked=locked,recipes={k:dict(row=v[0],argv=v[1]) for k,v in recipes.items()},links=links,link_closures=link_closures))
  if a.preflight_only:result['status']='PREFLIGHT_ONLY_NO_COMPILE_OR_TEST'
  else:
   # Three immutable mutation-family clients; focused receipt additionally measured WorldObjectServices. Exactly two multi-source controls.
   for key,family in families.items():
    row,stdout,_=run([build/family['target'],volume],key+'_canonical_positive',out/'cwd')
    need(row['exit_code']==0 and not row['timed_out'] and family['ready'] in stdout and family['passed'] in stdout,'canonical positive refused; no plants')
   cases_to_run=positives+[dict(r,sources=[r['source']]) for r in plants]
   for case in cases_to_run:
    need(not unchanged(),'locked source/build changed before private case')
    key=case['family'];family=families[key];directory=out/case['name'];directory.mkdir();exe=directory/family['target']
    prepared=[];objects=[];compiled_dependencies=[]
    for index,relative in enumerate(case['sources']):
     original=root/relative;cpp=directory/f'candidate_{index}.cpp';obj=directory/f'candidate_{index}.obj';payload=original.read_bytes()
     if case['edits']:
      need(relative==case['source'],'one reviewed source receives plant edits');value=original.read_text()
      for edit in case['edits']:need(value.count(edit['old'])==1,'source edit still unique');value=value.replace(edit['old'],edit['new'],1)
      payload=value.encode('utf-8')
     cpp.write_bytes(payload);prepared.append((relative,original,cpp,obj))
    need(set(directory.iterdir())=={r[2] for r in prepared},'private directory contains only reviewed CPPs, no shadow headers')
    for index,(relative,original,cpp,obj) in enumerate(prepared):
     _,compile_args=recipes[relative];c=list(compile_args);c[1:1]=['-iquote',str(original.parent)]
     need(c.count('-o')==1 and c.count('-c')==1,'single compiler source/output')
     c[c.index('-o')+1]=str(obj);c[c.index('-c')+1]=str(cpp)
     for flag in ('-MF','-MT','-MQ'):
      if flag in c:c[c.index(flag)+1]=str(directory/(f'candidate_{index}.d' if flag=='-MF' else f'candidate_{index}.obj'))
     checked(c,case['name']+f'_compile_{index}')
     need('-MF' in c,'actual private compiler dependency output required')
     deptext=Path(c[c.index('-MF')+1]).read_text().replace('\\\n',' ');need(': ' in deptext,'dependency output delimiter')
     for token in re.findall(r'(?:\\.|[^\s])+',deptext.split(': ',1)[1]):
      dep=(build/re.sub(r'\\([ #:$\\])',r'\1',token)).resolve()
      need(dep==cpp.resolve() or locked.get(str(dep))==sha(dep),'private dependency joins canonical measured closure')
      compiled_dependencies.append(pin(dep))
     objects.append(obj)
    l=list(links[key]);l[l.index('-o')+1]=str(exe)
    for i,token in enumerate(l):
     if token.startswith('-Wl,--out-implib,'):l[i]='-Wl,--out-implib,'+str(directory/'isolated.dll.a')
    fixture=recipes[family['fixture']][0];at=l.index(fixture['output'])+1;l[at:at]=list(map(str,objects))
    checked(l,case['name']+'_link')
    binary=pin(exe);row,stdout,stderr=run([exe,volume],case['name']+'_run',out/'cwd');mutant=bool(case['edits'])
    okay=(not row['timed_out'] and family['ready'] in stdout and binary==pin(exe) and not unchanged() and
      ((row['exit_code']==1 and family['fail_prefix']+case['expected_assertion'] in stderr and family['passed'] not in stdout) if mutant else (row['exit_code']==0 and family['passed'] in stdout)))
    observed=dict(name=case['name'],family=key,status='PASS_EXPECTED_ASSERTION' if okay else 'FAIL_PRESERVED',expected_assertion=case.get('expected_assertion'),sources=[pin(r[2]) for r in prepared],original_quote_directories=[str(r[1].parent) for r in prepared],objects=list(map(pin,objects)),binary=binary,fixture_object=pin(build/fixture['output']),compiled_dependencies=compiled_dependencies,run=row)
    cases.append(observed);save(directory/'RESULT.json',observed);print(case['name'],observed['status'],flush=True)
    need(okay,'private case failed; preserved without further plants')
   result['status']='PASS_ANIMATION_SERVICES_FALSIFICATION' 
 except Exception as error:result['status']='FAIL_PRESERVED';result['error']=str(error)
 result.update(cases=cases,commands=commands,locked=locked,changed_inputs=unchanged(),private_positive_count=sum(not c['expected_assertion'] for c in cases),source_plant_count=sum(bool(c['expected_assertion']) for c in cases))
 if result['changed_inputs']:result['status']='FAIL_LOCKED_INPUTS_CHANGED'
 save(out/'RESULT.json',result);print(result['status'],flush=True)
 return 0 if result['status'] in ('PASS_ANIMATION_SERVICES_FALSIFICATION','PREFLIGHT_ONLY_NO_COMPILE_OR_TEST') else 1

if __name__=='__main__':sys.exit(main())
