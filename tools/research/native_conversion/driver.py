"""Canonical-main and MWo3 conversion measurement driver; native gaps refuse.

All roots are explicit. --accounting-only returns success for a completed
measurement whose native completion remains refused; the default exits 2.
The reference VM is linked only into the diagnostic E2 executable.
"""
from __future__ import annotations
import argparse,hashlib,json,os,re,subprocess,sys
from pathlib import Path

def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def known_entry_accounting(run,validation,verifier):
    """Require current source-label accounting; labels confer no function credit.

    Regenerate ledgers before this terminal measurement. Never exempt a changed
    ledger pin or feed this receipt back into its own ledger inputs.
    """
    report_path=run/'RUN_RECEIPT.json'
    report=json.loads(report_path.read_text());checked=json.loads((validation/'VALIDATION.json').read_text())
    if (report['status']!='ALL_PINNED_AOT_MAP_ENTRIES_ACCOUNTED_NATIVE_COMPLETION_REFUSED' or
        report['native_completion'] is not False or report['native_credit_added']!=0 or
        report['catalogue_denominator_unchanged'] is not True or not report['open_obligations']):
        raise ValueError('Known source-entry accounting cannot grant native completion or function credit')
    if (checked['status']!='SOURCE_LABEL_ACCOUNTING_AND_CONTROLS_PASS_NATIVE_COMPLETION_REFUSED' or
        checked['native_credit_added']!=0 or checked['input_report_sha256']!=sha(report_path) or
        checked['producer_sha256']!=sha(verifier) or
        checked['records_verified']!=report['noncatalogue_static_dispatch_entries']):
        raise ValueError('Known source-entry validation missing, changed or not joined to this report')
    total=report['all_nonzero_dispatch_entries']
    if (total!=sum(report['module_dispatch_counts'].values()) or
        total!=report['catalogue_dispatch_entries_covered_including_excluded']+
            report['noncatalogue_static_dispatch_entries']+sum(report['existing_dynamic_reference_entries_separate'].values())):
        raise ValueError('Known source-entry accounting denominator mismatch')
    # The producer/verifier already check source words/maps. Recheck their exact
    # input/output pins at the completion boundary, including mutable ledgers.
    for path,expected in {**report['inputs'],**report['outputs']}.items():
        if sha(path)!=expected:raise ValueError('Known source-entry accounting stale input/output: '+path)
    return report
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fork',required=True,type=Path)
    ap.add_argument('--build-reference',required=True,type=Path)
    ap.add_argument('--storage-registry',type=Path)
    ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--accounting-only',action='store_true',help='Exit 0 after complete accounting; native completion still refused')
    args=ap.parse_args();out=args.out.resolve();here=Path(__file__).resolve().parent
    if out.drive.lower()!='d:':raise ValueError('Task-controlled outputs must be on the requested D: storage')
    out.mkdir(parents=True,exist_ok=False);temp=out/'temp';temp.mkdir()
    env=dict(os.environ,TMP=str(temp),TEMP=str(temp),TMPDIR=str(temp),PYTHONDONTWRITEBYTECODE='1',PYTHONPYCACHEPREFIX=str(temp/'pycache'))
    source_root=args.fork.resolve()
    fork=args.fork.resolve();build=args.build_reference.resolve()
    cache=(build/'CMakeCache.txt').read_text()
    def cache_path(key):
        match=re.search(r'^'+re.escape(key)+r':[^=]+=(.+)$',cache,re.M)
        if not match:raise ValueError('Build reference lacks '+key)
        return Path(match[1])
    cmake,compiler,ninja=[cache_path(k)for k in('CMAKE_COMMAND','CMAKE_CXX_COMPILER','CMAKE_MAKE_PROGRAM')]
    env['PATH']=str(compiler.parent)+os.pathsep+env.get('PATH','')
    compiler_build=out/'compiler-build';overlay_binary=compiler_build/'native_typed_v2_overlay_recomp.exe'
    def py(name,*argv):return[sys.executable,str(here/name),*[str(x)for x in argv]]
    inventory=json.loads((fork/'research/ledger/aot_coverage_inventory.json').read_text());resident=fork.parents[2]/inventory['sources']['pinned_elf']['rel_path'];resident_sha=inventory['sources']['pinned_elf']['sha256']
    if sha(resident)!=resident_sha:raise ValueError('Pinned resident source context changed')
    census,base,overlay,e2,audit,joined=[out/n for n in('census','baseline','overlay','e2','abi_audit','joined')]
    known,known_validation=out/'known_source_entries',out/'known_source_entries_validation'
    steps=[
        ('configure_actual_compiler_targets',[str(cmake),'-S',str(fork),'-B',str(compiler_build),'-G','Ninja',
            '-DCMAKE_CXX_COMPILER='+str(compiler),'-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DCMAKE_BUILD_TYPE=Release'],0),
        ('build_actual_compiler_targets',[str(cmake),'--build',str(compiler_build),'--target',
            'native_typed_v2_recomp','native_typed_v2_overlay_recomp','--parallel','2'],0),
        ('overlay_CLI_negative_controls',py('test_overlay_cli.py','--compiler',overlay_binary,
            '--image',fork.parents[2]/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon/GAMER.ovl',
            '--image-sha256','70714c6f147128fb6462ac57bfe28e3e27a0dcf90730c4054e90c70908feba89','--resident-image',resident,'--resident-sha256',resident_sha,'--out',out/'CLI_controls'),0),
        ('canonical_main_census',py('census.py','--fork',fork,'--build-reference',build,'--compiler-source-root',source_root,'--out',census),0),
        ('full_catalogue_join',py('inventory.py','build','--fork',fork,'--census-receipt',census/'census_receipt.json','--out',base)
            +(['--storage-registry',str(args.storage_registry)]if args.storage_registry else[]),0),
        ('catalogue_negative_controls',py('inventory.py','self-test','--out',base),0),
        ('qualified_MWo3_analysis',py('overlay.py','--fork',fork,'--build-reference',build,'--baseline',base,'--overlay-compiler',overlay_binary,'--out',overlay),0),
        ('overlay_replay_and_entry_maps',py('verify_overlay.py','--run',overlay,'--out',out/'overlay_verification'),0),
        ('overlay_actual_E2',py('e2.py','--fork',fork,'--run',overlay,'--build-reference',build,'--out',e2),0),
        ('E2_membership_negative_controls',py('verify_e2.py','--e2',e2,'--out',out/'e2_verification'),0),
        ('source_ABI_prerequisites',py('audit.py','--e2',e2,'--out',audit),0),
        ('all_module_attempt_coverage',py('join.py','--baseline',base,'--overlay-run',overlay,'--e2',e2,'--abi-audit',audit/'ABI_PREREQUISITES.json','--out',joined),0),
        ('known_AOT_source_entry_accounting',py('known_entries.py','--fork',fork,'--out',known),0),
        ('known_AOT_source_entry_validation',py('verify_known_entries.py','--fork',fork,'--run',known,'--out',known_validation),0),
        ('native_completion_gate',py('inventory.py','verify','--out',base,'--require-native-complete'),2),
    ]
    producer={str(p):sha(p)for p in sorted(here.iterdir())if p.suffix in('.py','.cpp')}
    receipt={'schema':'mkar.native-conversion-driver/v1','status':'RUNNING','source_root':str(source_root),
        'fork':str(fork),'source_heads_observed':{k:subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()
            for k,p in(('fork',fork),('parent',fork.parents[2]))},
        'producer_sources':producer,'commands':[],'native_admission':'OPEN','native_credit_added':0}
    receipt['build_tools']={str(p):sha(p)for p in(cmake,compiler,ninja)}
    receipt_path=out/'RUN_RECEIPT.json'
    def publish():receipt_path.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    publish()
    for name,argv,expected in steps:
        p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8')
        receipt['commands'].append({'name':name,'argv':argv,'exit_code':p.returncode,'expected_exit_code':expected,'log':str(log),'log_sha256':sha(log)})
        publish();print(f'{name}: observed={p.returncode} expected={expected}',flush=True)
        if p.returncode!=expected:
            receipt['status']='SOURCE_OR_MEASUREMENT_GATE_REFUSED';publish();print(p.stdout+p.stderr,file=sys.stderr);return 2
    if 'NATIVE_COMPLETION_OPEN'not in(out/'native_completion_gate.log').read_text():
        receipt['status']='WRONG_NATIVE_REFUSAL_GATE';publish();return 2
    for p,h in producer.items():
        if sha(p)!=h:receipt['status']='PRODUCER_CHANGED_DURING_RUN';publish();return 2
    try:known_report=known_entry_accounting(known,known_validation,here/'verify_known_entries.py')
    except (ValueError,KeyError,OSError) as error:
        receipt['status']='KNOWN_SOURCE_ENTRY_ACCOUNTING_REFUSED';receipt['refusal']=str(error);publish();return 2
    coverage=json.loads((joined/'COVERAGE.json').read_text());comparisons=json.loads((e2/'E2_RECEIPT.json').read_text())
    receipt.update(status='ACCOUNTING_COMPLETE_NATIVE_COMPLETION_REFUSED',
        actual_callable_attempts=coverage['actual_callable_attempts'],unattempted_in_scope_callable=coverage['unattempted_in_scope_callable'],
        overlay_actual_analysis_pass=coverage['overlay_actual_analysis_pass'],overlay_actual_analysis_refused=coverage['overlay_actual_analysis_refused'],
        overlay_constructed_all_measured_modes_pass_only=comparisons['constructed_all_measured_modes_pass'],
        overlay_unverified_candidate_functions=comparisons['unverified_candidate_functions'],
        known_AOT_dispatch_entries_accounted=known_report['all_nonzero_dispatch_entries'],
        known_noncatalogue_static_dispatch_entries_accounted=known_report['noncatalogue_static_dispatch_entries'],
        known_source_entry_open_obligations=known_report['open_obligations'],
        original_game_state_comparisons_added=0,
        outputs={str(p):sha(p)for p in(joined/'COVERAGE.json',e2/'E2_RECEIPT.json',e2/'FUNCTION_MATRIX.json',audit/'ABI_PREREQUISITES.json',known/'RUN_RECEIPT.json',known/'NONCATALOGUE_SOURCE_ENTRIES.jsonl',known/'SOURCE_PROVED_EXTRA_STARTS.json',known_validation/'VALIDATION.json')})
    publish();print(json.dumps({k:receipt[k]for k in('status','actual_callable_attempts','unattempted_in_scope_callable','overlay_actual_analysis_pass','overlay_actual_analysis_refused','overlay_constructed_all_measured_modes_pass_only','overlay_unverified_candidate_functions')}),flush=True)
    return 0 if args.accounting_only else 2
if __name__=='__main__':
    try:raise SystemExit(main())
    except(ValueError,KeyError)as e:print('REFUSED:',e,file=sys.stderr);raise SystemExit(2)
