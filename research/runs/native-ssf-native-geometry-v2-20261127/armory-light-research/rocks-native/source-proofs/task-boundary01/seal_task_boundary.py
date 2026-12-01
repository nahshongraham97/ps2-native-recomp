"""Seal assigned task-boundary source edits and private original-helper proof. No build/test execution."""
from pathlib import Path
import hashlib,json,re,struct,subprocess
D=Path(__file__).parent;F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
P=F.parents[2];E=P/'research/inputs/SLUS_214.10'
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130\wall-visibility01')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
# Actual caller/callee object selection, independent from decompiler orientation.
elf=E.read_bytes();assert sha(elf)=='a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f'
phoff=struct.unpack_from('<I',elf,28)[0];ents,num=struct.unpack_from('<HH',elf,42)
loads=[p for i in range(num)if(p:=struct.unpack_from('<8I',elf,phoff+i*ents))[0]==1]
def raw(a,n):
 ps=[p for p in loads if p[2]<=a and a+n<=p[2]+p[4]];assert len(ps)==1;p=ps[0]
 return elf[p[1]+a-p[2]:p[1]+a-p[2]+n]
j=json.loads((D/'ins_00130700.json').read_bytes());assert not j['has_more'] and j['offset']==0 and len(j['items'])==j['total']
items=j['items'];pcs={int(x['address'],16)for x in items};start=min(pcs);end=max(pcs)+4
assert start==0x130700 and all(raw(int(x['address'],16),4)==bytes.fromhex(x['bytes'])for x in items)
gaps=[dict(pc=f'{a:08x}',original_hex=raw(a,4).hex())for a in range(start,end,4)if a not in pcs]
delays=[]
for pc in sorted(pcs):
 w=struct.unpack('<I',raw(pc,4))[0];op=w>>26
 if op in(1,2,3,4,5,6,7,20,21,22,23) or(op==0 and w&63 in(8,9)) or(op in(16,17,18)and(w>>21)&31==8):
  delays.append(dict(pc=f'{pc:08x}',delay_pc=f'{pc+4:08x}',listed=pc+4 in pcs,original_hex=raw(pc+4,4).hex()))
assert all(x['listed']for x in delays)
helper=dict(status='ORIGINAL_130700_WRAPPER_SELECTION_JOINED',elf_sha256=sha(elf),entry='00130700',start=f'{start:08x}',end_exclusive=f'{end:08x}',
 listed_words=len(items),span_sha256=sha(raw(start,end-start)),listing=pin(D/'ins_00130700.json'),gaps=gaps,delays=delays,
 meaning='130700 returns first wrapper whose nonnull object+4 equals cachedidentity; stale path pre-saves next,writescached1,conditionallyunlinks/invokesvirtualcleanupandrecycleswrapper.12E824thenloadsreturnedwrapperword0ascurrentdata.',
 native_mapping='Existing NativeRetailObserverList::first_live_from_130860 exposes that same first generation-valid ObservedObject directly. No virtual+4 cast or guest wrapper is introduced.',
 limits='Static original-word and consumer join only; not original execution or hardware/native equivalence.')
(D/'REQUIRED_DATA_SOURCE_JOIN.json').write_text(json.dumps(helper,indent=2)+'\n')
before=json.loads((D/'SOURCE_BEFORE.json').read_bytes())
for i,(name,expected)in enumerate(before.items()):
 assert pin(D/(str(i)+'.before.txt'))['sha256']==expected['sha256']
after={n:pin(F/n)for n in before}
old_test=(D/'3.before.txt').read_text();new_test=(F/'tests/test_retail_task_registry.cpp').read_text()
old_literals=re.findall(r'"(?:\\.|[^"\\])*"',old_test)
assert all(x in new_test for x in old_literals), 'Existing test strings/assertions must remain represented'
cpp=(F/'runtime/src/native/retail_task_registry.cpp').read_text();hdr=(F/'runtime/include/mka/retail_task_registry.hpp').read_text()
execution=F/'runtime/src/native/retail_task_execution.cpp';ex=execution.read_text()
assert cpp.count('new NativeRetailTaskObject(')==1
assert 'new NativeRetailTaskObject'not in ex and 'active_.splice'not in ex
assert 'publish_task_class('not in hdr.split('private:\n    friend class NativeRetailTaskExecution;')[0].split('class NativeRetailTaskRegistry final')[1]
# Only the exact four assigned paths are requested; other collaborators own unrelated worktree changes.
args=['git','-C',str(F),'diff','--check','--',*before]
check=subprocess.run(args,capture_output=True);(D/'diff-check.log').write_bytes(check.stdout+check.stderr);assert check.returncode==0
diff=subprocess.run(['git','-C',str(F),'diff','--',*before],capture_output=True);assert diff.returncode==0
(D/'ASSIGNED_SOURCE_DIFF.patch').write_bytes(diff.stdout)
refs=[R/'next-clock01/CLOCK_AND_A010_SOURCE_CONTRACT.json',R/'next-clock01/WORD_JOIN_RECEIPT.json',
 R/'invocation/rocks-boundary/ROCKS_BOUNDARY_CONTRACT.json',R/'invocation/rocks-boundary/WORD_JOINS.json']
assert sha(refs[0].read_bytes())=='71f6b7c57b16e947810d4fdbf86a6ca94873acfc41a1e43f7e9eaef0cdaa24b4'
reference_files=[execution,F/'runtime/src/native/retail_observer_list.cpp',F/'runtime/include/mka/retail_observer_list.hpp',
 F/'runtime/src/native/retail_task_domain.cpp',F/'runtime/include/mka/retail_task_domain.hpp']
result=dict(schema='mkar.armory-rocks.native-task-boundary.v1',status='SOURCE_IMPLEMENTED_STATIC_CHECKED_NOT_BUILT_NOT_RUN',
 assigned_sources_before=before,assigned_sources_after=after,source_diff=pin(D/'ASSIGNED_SOURCE_DIFF.patch'),
 source_evidence=[pin(p)for p in refs]+[pin(D/'REQUIRED_DATA_SOURCE_JOIN.json')],
 existing_reference_pins=[pin(p)for p in reference_files],
 API=dict(data='NativeRetailArmoryRockTaskData : NativeRetailObservedObject; actual producer supplies fields/sourcecookie/cleanup',
 publish='NativeRetailTaskRegistry::publish_armory_rocks_task_from_12de80(source_cookie,body,data,f)',
 policy='FixedA010,priority32,plain12EC50(1),requiredownedE8data,fixed1wait,no laterflags/hooks. Apublicationcapability,notanemitteroractualMainbinding.',
 failure='Publication is native staging: caller retains actual data/body rollback responsibility until success. No fabricatedcleanupsourceonfailedpublication. Zero task/data cookies explicitlyrefusedasoutsidecurrentexecutionadmission.'),
 per_source_mapping=[
 dict(source='291C00/12DE80 +12EC50 +12F100',native='fixedtypedA010publication',proof='Pinnedpreviousfactory/clockbodies. Realcookie/body/data/poolrequired;12FEE0ownedE8attachmentbeforepublication;distinctECroot. Incomingdataweakidentity+capturedsourcecookiepreventsreplacementorrelinknewlifetime.'),
 dict(source='12E670:6F0..72C,748..780,7A4..864',native='required-datareadiness andcleanup_missing_required_data',proof='Existingstable-passgateinputs,fixed1countdown,firstvalidE8objectby130700/nativeobservertraversal;missingdatacleansbeforebody;unboundreplacementrefuses. Observerlookupguardspreventunprovedordinaryregistrymutation;knownMaintransferpropagates.'),
 dict(source='12EFB0/12EE70 existing release order',native='reuse release_task_payload',proof='Newmissingdataplainpathzerosrealcookiebeforecleanup,drainsE8thenECthenbodycleanup. No immediatewrapperrecycle;laterstaletaskpassrecycleswithoutreplayingcleanup. Existingnormal/exception/transferpathsretained.'),
 dict(source='12E670:6B8 and8F0/8F4',native='stale savedsuccessor vs live next-after-callout',proof='CurrentnativeTaskObjectstrongidentityretainedacrossbody. Findstill-activecurrentlinkthenstd::nextreflectsneighborinsert/remove. Stalepathusespresavedsuccessoridentity. Currentunlink/replacementisnamedafter-effectrefusal.'),
 dict(source='native lifetime/reentry safety boundary',native='dispatch_active_/execution_call_active guard',proof='Recursivedispatchrefusedbeforecurrent/selected/waitstores. Scopeguardrestoresonordinaryreturn,error,Maintransfer. No guessedrecycledguestlinkmodel.'),
 dict(source='current public/native API identity',native='find_active(task) invariant',proof='TaskObjectconstructorprivate;everypublicpublicationallocatesanewTaskObjectandstagedLinkthroughoneprivatepublish_task_class. NoAPIrelinksexistingTaskObject. TaskExecutionfrienddoesnotinsert/relink. Strongreferencepreventsaddressreuse;numericcookieisnotlinkidentity.')],
 tests_added_not_run=[
 'live successor/predecessor insertion and updatednextpassorder','append after previouslylastcurrentlink in samepass',
 'neighbor unlink/cleanup andnewnext','stalenextcookie1cleanupandpresavedsuccessor',
 'self-unlink namedaftereffectno-replay','recursive dispatch pre-storeguard',
 'actualpool/E8requireddata lookup and fixedA010class/kind/priority','requireddata missingpool/null/zerocookie refusal',
 'unknownlaterlinkflags namedrefusal','bothstablepausegates andfixed1readiness',
 'negative return E8-before-bodycleanup andlaterstale recycle','expireddata0skipbody/cleanup/no2168E0clear',
 'cookie1effectful data retirement before taskcleanup andcleanupreentryguard','replacementfirstdata nofallback',
 'sameobjectdifferent-lifetime relink refusal','Maintransfer frommissingdatacleanup no replay',
 'ordinarymissingdatacleanupfailure latched','per-allocationcut A010atomicstaging rollback preservingproducer data'],
 static_checks=dict(diff_check_exit=check.returncode,old_test_literals_preserved=len(old_literals),
 single_task_constructor_site=True,TaskExecution_inserts_or_relinks=False),
 critical_open_limits=[
 'Actual live-control ingestion:original12E670reloadsgatesforeachlive node;currentDomainpassesonesnapshotpairforthepass. Noarbitrarymixed-callbackgate-stabilitycorrespondenceoractualA010/Mainingressclaim. SubsequentDomainproviderworkrequired.',
 'Sourcecurrentwrapperrecycleduringbodyremainsunbound;explicitnamedafter-effectrefusalpreservespartialnativeeffectswithoutguestfreelistemulation.',
 'ActualArmoryRockowner/datafieldproducer/body/resource/transform/random/smoke/render/lifetimefactoryandrealcookieproducerstillrequired. Thiscapabilitydoesnotcreateanemitter.',
 'LaterD0flags/scaledwait/pausebypass/scriptcontext/pre/posthooksremainunsupported;no genericflagacceptanceadded.',
 'Publicationfailureproducerrollbackisexplicit;actualfactoryfailure/freebehaviorisnotreplacedwithanunprovedsuccessfulowner.',
 'No builds/tests/oracle/originalexecution or behavioral/nativecredit claimed;rootcoordinatescurrentbuild/Session/regressionverification.'],
 canonical_files_changed=list(before),canonical_edits_outside_assigned_files=0,builds_run=0,tests_run=[],oracle_runs=0,commits=0,live_process_handles=[])
(D/'IMPLEMENTATION_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n')
files={str(p.relative_to(D)):dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()))for p in sorted(D.rglob('*'))if p.is_file()and p.name!='MANIFEST.json'}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='SEALED_UNBUILT_ASSIGNED_TASK_BOUNDARY',files=files),indent=2)+'\n')
print(json.dumps(dict(receipt=pin(D/'IMPLEMENTATION_RECEIPT.json'),manifest=pin(D/'MANIFEST.json'),sources=after,helper_words=len(items)),indent=2))

