from pathlib import Path
import csv, hashlib, json, os, re, shutil, subprocess, sys

R = Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
P = Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F = P / 'external/forks/ps2-native-recomp'
O = R / 'native-final-gates02'

def read(p): return json.loads(p.read_bytes())
def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as s:
        for b in iter(lambda: s.read(4 << 20), b''): h.update(b)
    return h.hexdigest()
def pin(p): return dict(path=str(p), sha256=sha(p), bytes=p.stat().st_size)
def dump(p, x): p.write_text(json.dumps(x, indent=2) + '\n', newline='\n')

def verify_receipts():
    baseline = read(R / 'baseline-03/RESULT.json')
    assert baseline['status'] == 'PASS' and baseline['targets'] == 59 and baseline['variants_passed'] == baseline['variants'] == 65
    assert baseline['source_changes_during_build_and_run'] == baseline['generated_changes_during_build_and_run'] == []
    for n in ('SOURCES_BEFORE.json', 'SOURCES_AFTER.json'):
        assert all(sha(F / p) == h for p, h in read(R / 'baseline-03' / n).items()), n
    for row in baseline['results']:
        assert sha(Path(row['binary']['path'])) == row['binary']['sha256']
    component = read(R / 'all-01/RESULT.json')
    assert component['status'] == 'PASS' and component['clients_passed'] == component['clients_total'] == 28
    snapshot = read(R / 'all-01/SOURCE_FILES.json')
    assert all(sha(F / p) == h for p, h in snapshot.items())
    for row in component['client_results']:
        assert sha(row['argv'][0]) == row['executable_sha256']
    for name in ('headless', 'negative'):
        x = read(R / (name + '-01/RESULT.json'))
        assert x['status'] == 'PASS' and x['exit'] == 0 and x['game_run'] is False
        assert x['source_manifest_sha256'] == component['source_manifest_sha256']
        assert sha(Path(x['argv'][0])) == x['executable_sha256']
    validation = read(R / 'validation-01/RESULT.json')
    assert validation['status'] == 'PASS' and validation['all_temporary_c_writes_restored'] is True
    assert sha(P / 'research/runs/test_full_existence_validation.py') == validation['original_checker_sha256']
    focused = read(R / 'producer-focused-build-03/BUILD.json')
    assert focused['exit_code'] == 0 and focused['source_changes'] == []
    assert all(sha(F / p) == h for p, h in focused['source_pins'].items())
    # Artifact pin keys are absolute paths in the focused-build producer schema.
    assert all(sha(Path(p)) == h for p, h in focused['artifact_pins'].items())
    mutants = read(R / 'producer-falsifier-02/RESULT.json')
    assert mutants['status'] == 'PASS_NAMED_NATIVE_CAPABILITIES_ONLY'
    assert mutants['source_changes'] == [] and mutants['source_plant_count'] == 18 and mutants['positive_count'] == 4
    assert len(mutants['cases']) == 22 and mutants['fixture_mutations'] == mutants['oracle_runs'] == mutants['native_credit_added'] == 0
    for c in mutants['cases']:
        assert c['status'] == 'PASS_EXPECTED_ASSERTION'
        assert all(x['exit_code'] == 0 and not x['timed_out'] for x in c['build'])
        assert c['run']['exit_code'] == c['expected_exit'] and not c['run']['timed_out']
        assert sha(Path(c['binary_after_run']['path'])) == c['binary_before_run']['sha256'] == c['binary_after_run']['sha256']
        output = c['run']['stdout'] + c['run']['stderr']
        assert c['required_ready_marker'] in output and c['required_assertion'] in output
    corrected = read(R / 'NATIVE_PRODUCER_COMPONENT_CORRECTED.json')
    assert corrected['status'] == 'PASS_DIAGNOSTIC_NATIVE_PRODUCER_COMPONENT; RETAIL_DRAW_ADMISSION_OPEN'
    assert corrected['forced_visibility'] is True and corrected['retail_draw_equivalence'] == 'NOT_ESTABLISHED'
    assert read(R / 'prototype-refresh-03/VERIFICATION.json')['status'] == 'PASS'
    return dict(compiled_source_pins=len(snapshot), focused_source_pins=len(focused['source_pins']), focused_artifact_pins=len(focused['artifact_pins']))

def protection():
    before = read(R / 'PROTECTED_BEFORE.json')
    assert len(before) == 4730
    changes = [p for p, v in before.items() if dict(bytes=Path(p).stat().st_size, sha256=sha(Path(p))) != v]
    assert not changes, changes
    assert sha(P / 'research/doc-audit-20261118/inventory.json') == 'd9bc544615a65ffe3701c9f22690f9e51a818264ba3fa9acab5461eab2325542'
    script = 'tools/research/prove_executed_library_ownership.py'
    assert sha(F / script) == '95e043bac3cf0d7ef9753ed5ecd6bf2e3d753125449c3885a1e3ef1659f02343'
    assert not subprocess.check_output(['git', 'ls-files', '--', script], cwd=F)
    frozen = '31d087fa59274d15e35dba1e6c62fe1c53001563'
    assert subprocess.check_output(['git', 'rev-parse', 'refs/heads/r192-aot-closure-proof'], cwd=F, text=True).strip() == frozen
    assert subprocess.check_output(['git', 'ls-remote', 'origin', 'refs/heads/r192-aot-closure-proof'], cwd=F, text=True).split()[0] == frozen
    assert shutil.disk_usage(R).free >= 12 * (1 << 30)
    return dict(status='PASS', protected_files=4730, changes=[], inventory_sha256=sha(P / 'research/doc-audit-20261118/inventory.json'), untracked_ownership_sha256=sha(F / script), frozen_branch=frozen, free_bytes=shutil.disk_usage(R).free)

def main():
    O.mkdir()
    env = dict(os.environ, TEMP=str(R/'temp'), TMP=str(R/'temp'), TMPDIR=str(R/'temp'), PYTHONDONTWRITEBYTECODE='1')
    checks = []
    for name, argv, code, token in [
        ('cpu-raster', ['tools/acceptance/check_acceptance.py', '--audit-cpu-raster', '--checkout', str(F)], 0, '0 violations'),
        ('acceptance-open', ['tools/acceptance/check_acceptance.py'], 1, 'acceptance.json required'),
        ('sync', ['tools/research/sync_verify.py'], 0, 'All 14 ledger artifacts and 3 synced docs match')]:
        x = subprocess.run([sys.executable, '-B', *argv], cwd=P, env=env, capture_output=True)
        log=O/(name+'.log'); log.write_bytes(x.stdout+x.stderr)
        assert x.returncode == code and token.encode() in x.stdout, (name,x.returncode,x.stdout[-1000:],x.stderr[-1000:])
        checks.append(dict(name=name, argv=argv, exit_code=x.returncode, expected_exit=code, log=pin(log)))
    receipts = verify_receipts()
    protected = protection(); dump(O/'PROTECTION.json', protected)
    for root in (P,F):
        assert subprocess.check_output(['git','branch','--show-current'],cwd=root,text=True).strip() == 'main'
        subprocess.run(['git','-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--check'],cwd=root,check=True,capture_output=True)
    sys.path.insert(0,str(P/'tools/research'))
    from generate_ledgers import validate_current_docs
    from aot_inventory import verify_transformed_functions
    validate_current_docs(P)
    rows=list(csv.DictReader((P/'research/ledger/functions.csv').open(newline='')))
    counts=dict(verified_owners=sum(r['ownership_status'].startswith('verified-') for r in rows),transformed=len(verify_transformed_functions(P,read(P/'research/ledger/aot_coverage_inventory.json'),rows)),native=read(P/'research/ledger/function_classification_inventory.json')['credited_total'])
    assert counts == dict(verified_owners=20,transformed=2,native=236), counts
    production = sorted({p for prefix in ('runtime/include/mka','runtime/src/native') for p in (F/prefix).glob('retail_*') if p.is_file() and (p.name.startswith(('retail_scene_light','retail_directional_light')) or p.relative_to(F).as_posix() in subprocess.check_output(['git','diff','--name-only'],cwd=F,text=True).splitlines())})
    assert len(production) >= 17, len(production)
    for p in production:
        text=p.read_text()
        historical='// - Global module count tracking: Xbox 0x005c761c, PS2 -23604($gp)'
        if historical in text:
            prior=subprocess.check_output(['git','show','HEAD:'+p.relative_to(F).as_posix()],cwd=F).decode()
            assert historical in prior and text.count(historical)==1
            text=text.replace(historical,'// Historical original-address provenance comment audited separately.')
        assert not re.search(r'c\.r\s*\[|\bg_ram\b|\$gp',text),str(p)
    dump(O/'RESULT.json',dict(status='PASS_DIAGNOSTIC_COMPONENT_CLOSEOUT_GATES', checks=checks, **receipts, baseline_targets=59,baseline_variants=65,clients=28,source_plants=18,positive_controls=4,earlier_plant_groups=25,production_files_audited=[pin(p) for p in production],ledger=counts,ledger_delta=dict(verified_owners=0,transformed=0,native=0),whole_game_acceptance='OPEN',retail_draw_admission='OPEN_FORCED_VISIBILITY_IS_DIAGNOSTIC',original_vu_equivalence='NOT_VERIFIED',validation=pin(R/'validation-01/RESULT.json'),protection=pin(O/'PROTECTION.json'),driver=pin(Path(__file__))))
    print('PASS_NATIVE_PRODUCER_CLOSEOUT',counts,receipts,flush=True)

if __name__ == '__main__': main()
