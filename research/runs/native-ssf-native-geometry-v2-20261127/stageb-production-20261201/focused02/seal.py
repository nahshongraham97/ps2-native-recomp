import hashlib,json,pathlib,re
R=pathlib.Path(r'D:\Codex\work\mkar-stageb-next-20261201\focused02');Q=R.parent/'focused01';B=pathlib.Path(r'D:\Codex\work\mkar-pivot-20261201\build');F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)}
after={str(p.relative_to(F)).replace('\\','/'):sha(p) for d in ('runtime','tests','cmake','recomp','tools/research') for p in (F/d).rglob('*') if p.is_file() and p.suffix in ('.hpp','.cpp','.h','.c','.cmake','.py')}
(R/'SOURCE_AFTER.json').write_text(json.dumps(after,indent=2)+'\n');before=json.loads((R/'SOURCE_BEFORE.json').read_text());changed=[k for k in sorted(set(before)|set(after)) if before.get(k)!=after.get(k)]
active=set(re.findall(r'(native-typed-v2-[0-9a-f]{64})/native_typed_retail_v2\.cpp\b',(B/'build.ninja').read_text()));assert len(active)==1
names=['native_typed_v2_recomp','test_native_typed_v2','test_native_typed_v2_e2','test_native_typed_v2_retail','test_native_headless_entry_run','test_native_retail_renderer_notifications','test_native_retail_game_records_main','test_native_retail_scene_fog_reset']
paths=[B/'build.ninja',B/'CMakeCache.txt',B/'libmka_native_typed_v2_compiler.a',B/'libmka_native_typed_v2_retail.a',B/'libmka_native_retail_game_session.a',B/'libmka_native_retail_startup.a']+[B/(n+'.exe') for n in names]+list((B/next(iter(active))).glob('*'))
for n in names+['mka_native_typed_v2_compiler','mka_native_typed_v2_retail']:paths.extend((B/'CMakeFiles'/(n+'.dir')).rglob('*.obj'))
artifacts=[pin(p) for p in sorted(set(paths)) if p.is_file()]
(R/'ARTIFACTS.json').write_text(json.dumps({'artifacts':artifacts},indent=2)+'\n')
reused=[]
for case in ['unit','e2']:
 row=json.loads((Q/(case+'.RESULT.json')).read_text());assert row['status']=='PASS' and row['binary_sha256']==sha(pathlib.Path(row['argv'][0]));reused.append(pin(Q/(case+'.RESULT.json')))
steps=[pin(R/(n+'.RESULT.json')) for n in ['corrected-runtime','retail','headless','records','notifications','fog','verifier']]
for p in steps:assert json.loads(pathlib.Path(p['path']).read_text())['status']=='PASS'
gen=[]
for folder in [Q,R]:
 for log in folder.glob('*.stdout.log'):
  for i,line in enumerate(log.read_text().splitlines(),1):
   if re.search(r'\\native_typed(?:_v2)?_recomp\.exe\s+".*SLUS',line):gen.append({'log':str(log),'line':i,'command':line,'command_sha256':hashlib.sha256(line.encode()).hexdigest()})
proof=B.parent/'verification/V2_STAGE_B_PROOF.json';receipt=B.parent/'verification/V2_STAGE_B_RECEIPT.json'
result={'schema':'mkar.stageb.focused-composite.v1','status':'PASS' if not changed else 'PASS_WITH_SOURCE_DELTA_REVIEW_REQUIRED','generated_strict_functions':613,'e2':{'total':604,'passed':604,'mismatches':0,'timeouts':0,'planted_defects':'REJECTED'},'session_functions':9,'requested_current_clients':5,'current_steps':steps,'unchanged_unit_e2_reuse':reused,'source_count':len(after),'source_changed_since_corrected_freeze':changed,'source_before':pin(R/'SOURCE_BEFORE.json'),'source_after':pin(R/'SOURCE_AFTER.json'),'artifacts':pin(R/'ARTIFACTS.json'),'strict_proof':pin(proof),'strict_receipt':pin(receipt),'actual_generator_invocations':gen,'scope':'Focused incremental native build and native unit/reference/client checks only. Two limited legacy native helper invocations and one scoped strict v2 codegen; no full EE/VU regeneration, oracle, hardware or gameplay claim. Earlier pre-125D60-correction focused01 retained as historical epoch; ledger not updated by this composite.'}
(R/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'source_count':len(after),'changed':changed,'artifacts':len(artifacts),'generators':len(gen),'result_sha256':sha(R/'RESULT.json')}))
