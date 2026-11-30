from pathlib import Path
import csv,json,os,re,subprocess,sys
from verify_current_receipts import W,F,P,read,pin,save,verify

def main():
    out=W/'final-gates02';out.mkdir()
    env=dict(os.environ,TEMP=str(W/'regression-temp02'),TMP=str(W/'regression-temp02'),PYTHONDONTWRITEBYTECODE='1')
    checks=[]
    for name,argv,expected,token in [
        ('cpu-raster',['tools/acceptance/check_acceptance.py','--audit-cpu-raster','--checkout',str(F)],0,'0 violations'),
        ('acceptance-open',['tools/acceptance/check_acceptance.py'],1,'acceptance.json required'),
        ('sync',['tools/research/sync_verify.py'],0,'All 14 ledger artifacts and 3 synced docs match')]:
        result=subprocess.run([sys.executable,'-B',*argv],cwd=P,env=env,capture_output=True)
        log=out/(name+'.log');log.write_bytes(result.stdout+result.stderr)
        assert result.returncode==expected and token.encode() in result.stdout,(name,result.returncode,result.stdout[-500:])
        checks.append(dict(name=name,argv=argv,exit_code=result.returncode,expected_exit=expected,log=pin(log)))
    sys.path.insert(0,str(P/'tools/research'))
    from generate_ledgers import validate_current_docs
    from aot_inventory import verify_transformed_functions
    validate_current_docs(P)
    rows=list(csv.DictReader((P/'research/ledger/functions.csv').open(newline='')))
    counts=dict(verified_owners=sum(r['ownership_status'].startswith('verified-')for r in rows),transformed=len(verify_transformed_functions(P,read(P/'research/ledger/aot_coverage_inventory.json'),rows)),native=read(P/'research/ledger/function_classification_inventory.json')['credited_total'])
    assert counts==dict(verified_owners=20,transformed=2,native=236),counts
    changed=set(subprocess.check_output(['git','diff','--name-only'],cwd=F,text=True).splitlines())
    changed.update(('runtime/include/mka/retail_scene_queue.hpp','runtime/include/mka/retail_scene_visibility.hpp','runtime/src/native/retail_scene_submission.cpp'))
    production=[F/n for n in sorted(changed)if n.startswith(('runtime/include/','runtime/src/'))]
    expected={'runtime/include/mka/retail_renderer_world.hpp','runtime/include/mka/retail_scene_archive.hpp','runtime/include/mka/retail_scene_queue.hpp','runtime/include/mka/retail_scene_visibility.hpp','runtime/src/native/retail_initial_movie_path.cpp','runtime/src/native/retail_renderer_cameras.cpp','runtime/src/native/retail_renderer_world.cpp','runtime/src/native/retail_scene_archive.cpp','runtime/src/native/retail_scene_submission.cpp'}
    assert {p.relative_to(F).as_posix() for p in production}==expected
    for p in production:
        t=p.read_text();historical='// - Global module count tracking: Xbox 0x005c761c, PS2 -23604($gp)'
        if historical in t:
            assert historical in subprocess.check_output(['git','show','HEAD:'+p.relative_to(F).as_posix()],cwd=F,text=True)
            t=t.replace(historical,'// Separately audited historical provenance comment.')
        assert not re.search(r'c\.r\s*\[|\bg_ram\b|\$gp',t),str(p)
    for root in (P,F):
        assert subprocess.check_output(['git','branch','--show-current'],cwd=root,text=True).strip()=='main'
        subprocess.run(['git','-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--check'],cwd=root,check=True,capture_output=True)
    identities=verify()
    protected=read(W/'CURRENT_RECEIPTS_AND_PROTECTION.json')['protection']
    assert protected['status']=='PASS' and protected['protected_files']==4730
    result=dict(status='PASS_BOUNDED_COMPONENT_CLOSEOUT_GATES',checks=checks,ledger=counts,ledger_delta=0,
                production_source_audit=[pin(p)for p in production],verified_receipts=identities,
                protection=pin(W/'CURRENT_RECEIPTS_AND_PROTECTION.json'),whole_game_acceptance='OPEN',driver=pin(Path(__file__)))
    save(out/'RESULT.json',result);print(result['status'],counts,flush=True)

if __name__=='__main__':main()
