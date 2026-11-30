"""Prepare an explicit authored-source publication allowlist; do not publish or run source verifiers.
Only D scratch outputs are written. Original receipts and all canonical files remain untouched.
"""
from pathlib import Path
import hashlib,json,copy,collections
R=Path(__file__).parent
OUT=R/'SOURCE_EVIDENCE_PACKAGE_SELECTION.json'
PREFIX='research/runs/armory-wall-visibility-source-20261130'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
folders=['visibility','invocation','invocation/callback31','invocation/rocks-boundary','queue']
# Exact names only. No glob, recursive manifest interpretation or extension-based admission.
exact={
'visibility':{
 'VISIBILITY_SOURCE_CONTRACT.json':'full authored source contract',
 'WORD_JOIN_RECEIPT.json':'authored word-join ranges/body hashes/counts/delay/constant summary; no instruction listing arrays',
 'AUTHENTIC_RULE_PAYLOAD.json':'authored decoded selected command/typed-rule metadata; no original binary asset',
 'AXIS_PREDICATE_PROOF.json':'authored finite-domain source predicate derivation',
 'SOURCE_BRANCH_VECTORS.json':'authored source-derived and constructed branch vectors with limits',
 'FP_MANUAL_PIN.json':'primary reference PDF/page path-size-hash pins only; no manual or extracted page text',
 'join_visibility_source.py':'authored original-word verifier; requires excluded private original inputs',
 'seal_visibility_evidence.py':'authored source contract/verifier controller; no execution authorized by publication',
 'extract_fp_manual.py':'authored primary-reference extraction/pin controller; manual and extracted text stay private',
 'PRESEAL_COUNT_FAILURE.json':'retained46-to47 decoded-command count correction',
 'MANIFEST.json':'historical source manifest metadata only; references do not authorize copying'},
'invocation':{
 'INVOCATION_RECEIPT.json':'full authored preliminary invocation receipt, preserve stated then-open limits',
 'INVOCATION_FINAL_RECEIPT.json':'full authored final invocation receipt; supersedes named preliminary gap only',
 'FX_FIELD_REFERENCE_RECEIPT.json':'full authored typed-field reference/producer obligation receipt',
 'prove_wall_invocation.py':'authored corrected invocation verifier',
 'prove_wall_invocation.FAILED-COMMAND-COUNT.py':'historical failed-count authored controller; explicitly not successful evidence',
 'prove_fx_field_references.py':'authored field-reference verifier',
 'seal_invocation_complete.py':'authored final receipt sealer',
 'COMMAND_COUNT_PREPARATION_FAILURE.json':'failed-count correction provenance',
 'MANIFEST.json':'historical source manifest metadata only; references do not authorize copying'},
'invocation/callback31':{
 'CALLBACK31_RECEIPT.json':'full authored callback ABI/state/effect contract and explicit required-owner limits',
 'prove_callback31.py':'authored callback original-word/decoded-command verifier',
 'MANIFEST.json':'historical metadata-only private/source file manifest; no transitive copy authority'},
'invocation/rocks-boundary':{
 'ROCKS_BOUNDARY_CONTRACT.json':'full authored owner/layout/effect dependency contract; FX implementation remainsOPEN',
 'WORD_JOINS.json':'authored body/range/delay/direct-call hashes and counts; no embedded raw listing arrays',
 'RESOURCE_RANGE_JOIN.json':'actual named resource range/size/hash and typed wrapper metadata; resource bytes excluded',
 'NATIVE_SERVICE_INVENTORY.json':'native counterpart path/hash/capability inventory; availability is not live binding',
 'seal_rocks_boundary.py':'authored original-word/range/native inventory verifier',
 'PREFLIGHT_FAILURE.json':'retained literal-terminator authored assertion correction',
 'MANIFEST.json':'historical metadata-only private/source file manifest; no transitive copy authority'},
'queue':{
 'ORIGINAL_WORD_JOIN.json':'authored queue/view helper complete-body hash/range/count/limit summary',
 'GP_IDENTITY.json':'authored primary ELF reginfo/selected signed-immediate proof receipt',
 'VIEW_QUEUE_OBSERVATIONS.json':'authored projected6 saved-state observations; source states/captures excluded',
 'join_original_source.py':'authored original-word verifier',
 'verify_gp_identity.py':'authored ELF reginfo/signed-immediate verifier',
 'inspect_view_context.py':'authored offline projection controller; private authenticated saved states required'}
}
original_files={p for d in folders for p in (R/d).iterdir() if p.is_file()}
before={str(p):pin(p) for p in original_files}
entries=[];manifest_checks=[];projections=[]
def add(p,destination,category,reason,**extra):
    assert p.is_file()
    assert p.suffix in ('.json','.py') and '.private.' not in p.name
    entries.append(dict(source=pin(p),destination_relative=destination,category=category,publication_reason=reason,**extra))
# Verify actual manifests rather than assuming "authored" in their status means publication-safe.
for d in folders:
    p=R/d/'MANIFEST.json'
    if not p.exists():continue
    j=json.loads(p.read_bytes());checked=0;missing=[]
    if 'authored_files' in j:
        rows=[(Path(x['path']),x) for x in j['authored_files']]
    else:
        rows=[(p.parent/name,x) for name,x in j['files'].items()]
    for target,x in rows:
        if not target.exists():missing.append(str(target));continue
        assert target.stat().st_size==x['bytes'] and sha(target.read_bytes())==x['sha256'],str(target)
        checked+=1
    assert not missing
    manifest_checks.append(dict(manifest=pin(p),checked_entries=checked,missing=missing,
        scope='Historical manifest integrity only; selected files are independently pinned and references are not followed for publication.'))
for d,names in exact.items():
    for name,reason in names.items():
        p=R/d/name
        add(p,PREFIX+'/'+d+'/'+name,'authored_script' if p.suffix=='.py' else 'authored_receipt',reason)
def strip_listing_arrays(x,path='$',removed=None):
    if removed is None:removed=[]
    if isinstance(x,dict):
        out={}
        for k,v in x.items():
            if isinstance(v,list) and v and all(isinstance(z,dict) for z in v) and any('instruction' in z for z in v):
                removed.append(dict(json_path=path+'.'+k,rows=len(v),row_keys=sorted(set().union(*(z.keys() for z in v)))))
                continue
            out[k]=strip_listing_arrays(v,path+'.'+k,removed)
        return out
    if isinstance(x,list):return [strip_listing_arrays(v,path+'['+str(i)+']',removed) for i,v in enumerate(x)]
    return x
for name in ['invocation/WORD_JOINS.json','invocation/callback31/WORD_JOINS.json']:
    source=R/name;original=json.loads(source.read_bytes());removed=[]
    summary=strip_listing_arrays(original,removed=removed);assert len(removed)==6
    # All nonlisting fields are preserved byte-for-value after JSON decoding.
    assert strip_listing_arrays(original)==summary
    dest=R/'publication-projections'/Path(name).parent/'WORD_JOINS_PUBLICATION_SUMMARY.json'
    dest.parent.mkdir(parents=True,exist_ok=True)
    projected=dict(schema='mkar.source-word-join.publication-projection.v1',
        status='AUTHORED_SUMMARY_PROJECTION_NOT_FULL_WORD_EVIDENCE',
        private_original_receipt=pin(source),
        reason='Strip only embedded raw instruction listing row arrays; semantics, limits, body hashes, PC ranges, delay evidence and counts are preserved.',
        removed_listing_arrays=removed,
        limits=['This publication projection is not the private full-word evidence and does not replace its pin.',
                'Raw Ghidra/objdump listings, decompilation, original ELF/MKO/assets/states remain private.',
                'Run the authored verifier only with separately available correctly pinned private inputs; do not infer execution or correctness from this file.'],
        authored_summary=summary)
    dest.write_text(json.dumps(projected,indent=2)+'\n')
    relative=Path(name).parent/'WORD_JOINS_PUBLICATION_SUMMARY.json'
    add(dest,PREFIX+'/'+relative.as_posix(),'authored_publication_projection',
        'Labelled summary with exact private original receipt pin; only raw embedded instruction row arrays removed.',
        private_original_receipt=pin(source),removed_arrays=len(removed),removed_rows=sum(x['rows'] for x in removed))
    projections.append(pin(dest))
# This controller is also the exact reproducibility mechanism for the allowlist.
add(Path(__file__),PREFIX+'/prepare_source_evidence_selection.py','authored_selection_controller',
    'Exact nonrecursive source list, manifest verification, listing-row projection and pinning controller; no repository writes or builds.')
add(R/'inspect_publication_schemas.py',PREFIX+'/inspect_publication_schemas.py','authored_selection_controller',
    'Read-only authored schema inspection for embedded listing arrays.')
after={str(p):pin(p) for p in original_files};assert before==after
assert len({x['destination_relative'] for x in entries})==len(entries)
assert all(not any(v in x['destination_relative'].split('/') for v in ('..','')) for x in entries)
selected_original={x['source']['path'] for x in entries}
excluded=[]
for p in sorted(original_files):
    if str(p) in selected_original:continue
    if p.name=='WORD_JOINS.json' and p.parent in (R/'invocation',R/'invocation/callback31'):
        reason='Private full receipt includes selected raw listing arrays; publish explicitly labelled projection only.'
    elif p.name.startswith(('dec_','ins_','meta_','refs_','PROGRAM_INFO')):
        reason='Raw Ghidra output/listing/decompile/metadata/xrefs; use authored source summaries and pins.'
    elif '.private.' in p.name or p.name.endswith('.joined.txt'):
        reason='Private original disassembly/manual extraction/source-derived raw listing; not authored publication narrative.'
    else:reason='Not explicitly selected; no automatic extension or manifest admission.'
    excluded.append(dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes()),reason=reason))
result=dict(schema='mkar.source-evidence.explicit-publication-allowlist.v1',
    status='EXPLICIT_AUTHORED_ONLY_SELECTION_NOT_AUTOMATIC_PROOF',
    source_root=str(R),proposed_repository_relative_prefix=PREFIX,
    allowlist_semantics='Copy only exact source entries after rechecking bytes/SHA256. No recursive directory, manifest, receipt-reference, script-execution or private-input admission. Destination prefix may be explicitly changed during review; per-file relative structure and labels must remain intact.',
    entries=entries,selected_files=len(entries),selected_bytes=sum(x['source']['bytes'] for x in entries),
    groups=dict(collections.Counter(x['destination_relative'].removeprefix(PREFIX+'/').split('/')[0] for x in entries)),
    verified_historical_manifests=manifest_checks,
    private_originals_preserved=True,original_files_rehashed_before_and_after=len(original_files),canonical_source_changes_by_this_task=0,builds_run=0,oracle_runs=0,
    projections=projections,
    coverage=['Visibility predicates/gates/transition/lifecycle contracts and47-command selected source payload metadata.',
        'Actual scene/config invocation ordering, callback31 state argument and suppressed-emission mapping, typed FX-field obligations.',
        'ARMORY_ROCKS data/layout/CPU update/random/render/teardown boundary and explicitly required unknown services.',
        'Queue/view source provenance and projected6 authenticated saved-context observations, distinct from actual running gameplay.',
        'Primary ELF/manual/page/range/body pins, authored verifier scripts, retained failed-count/literal corrections.'],
    limitations=['This is a publication allowlist, not an independent proof that receipt claims or scripts are correct.',
        'No automatic numerical equivalence, full effect implementation, gameplay/queue ingress/scheduler/FX closure, or new native credit.',
        'Historical original manifests may name excluded private files; they provide provenance only.',
        'Full contracts retain references to private original receipt/listing hashes. Publication projections must not be substituted under original filenames/hashes.',
        'Source verifier scripts require excluded private original inputs and existing tools. They have not been rerun for this packaging task.',
        'Public decoded numeric/typed metadata and source-derived vectors are authored evidence; no original binary asset/state payload is selected.'],
    exclusions=['Raw Ghidra decompile/listing/metadata/xref outputs; raw objdump/joined instruction listings.',
        'Original ELF/MKO/SSF/PAK/assets/states/manual PDF/manual page text and captures.',
        'Executable/object/library/DLL/build/cache/model outputs and all other unlisted siblings.',
        'Private full invocation and callback31 word receipts containing raw embedded listings; their authored projections are listed explicitly.'],
    excluded_in_scoped_source_directories=excluded,
    live_process_handles=[])
OUT.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(path=str(OUT),bytes=OUT.stat().st_size,sha256=sha(OUT.read_bytes()),
    selected_files=len(entries),selected_bytes=result['selected_bytes'],originals_unchanged=len(original_files),projection_rows=sum(x.get('removed_rows',0) for x in entries),
    manifest_entries_verified=sum(x['checked_entries'] for x in manifest_checks))))

