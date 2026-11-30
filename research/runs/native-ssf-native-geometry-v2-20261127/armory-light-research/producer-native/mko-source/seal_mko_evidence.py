"""Seal current data/schema/source receipts; no new tracing or execution."""
from pathlib import Path
import hashlib,json
D=Path(__file__).parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
word=json.loads((D/'MKO_CONSUMER_WORD_JOINS.json').read_bytes())
layout=json.loads((D/'MKO_LAYOUT_JOINS.json').read_bytes())
typed=json.loads((D/'ARMORY_TYPED_MKO_DATA.json').read_bytes())
pins=json.loads((D/'TOOL_SOURCE_PINS.json').read_bytes())
assert all(sha(p)==h for p,h in pins.items()),'unchangedtoolsource check'
frozen=D.parent/'light-source'
assert sha(frozen/'MANIFEST.json')=='f321122d33350b870e029082a45aa21edc06eab18ef83c4a3929c3f2fb52d837'
prior=json.loads((frozen/'MANIFEST.json').read_bytes())['files']
assert all(sha(frozen/name)==item['sha256'] for name,item in prior.items()),'frozenlight-source changed'
key_files=['ARMORY_TYPED_MKO_DATA.json','PORTABLE_LIGHTING_ASSET_CONTRACT.json','MKO_DECODE_SPECIFICATION.txt',
           'EULER_PRODUCER_CONTRACT.json','INDEPENDENT_ASSET_EXPECTATIONS.json','MKO_LAYOUT_JOINS.json',
           'MKO_CONSUMER_WORD_JOINS.json','INTAKE.json','ELF_SSF_NAME_JOINS.json','COMMON_1000_DIRECT_CALL_SCAN.json',
           'MODE7_GROUP_FACTORY_CONTRACT.json','export_portable_armory_lighting.py','check_portable_armory_export.py',
           'portable-output/canonical-01/EXPORT_RECEIPT.json','portable-output/controls-01/RESULT.json']
for name in key_files:
    if name.endswith('.json'):json.loads((D/name).read_bytes())
summary=dict(status='BOUNDED_MKO_SOURCE_DATA_SCHEMA_READY_COMMON_CONTEXT_OPEN',key_artifacts={name:dict(path=str(D/name),sha256=sha(D/name)) for name in key_files},
    original_mko_sha256=typed['mko']['sha256'],mko_bytes=typed['mko']['bytes'],function_count=44,variable_count=59,
    original_consumer_bodies=word['unique_bodies'],listed_original_words=word['listed_words'],omitted_span_words=word['omitted_span_words'],missing_listed_delays=word['missing_listed_delays'],
    source_tool_extent_agreement_typed_variables=typed['source_tool_extent_agreement_count'],inspected_typed_variables=typed['inspected_typed_variable_count'],
    default_variable=dict(one_based_id=29,zero_based_index=28,name='armory_data'),scene_entry=dict(initial_index=0,serialized_entries=2,second_entry='zero sentinel'),
    known_background_data='MKOgroup1existswiththreeNULLslots;sourceBACKGROUNDmask1009 selects1/8/1000. Character/specular groups4/100 are not substitutes.',
    common1000_result='AuthenticatedmainMKOcode structuralwalk resolves2009nativecommands;zero directcalls tofive known1000creatorwrappers. NestednativeFX/otherMKO/taskclosure isOPEN; this is not groupabsence proof.',
    limitations=['Commongroups8/1000 actualdrawcontents andlifetimes remain unbound.',
       'Finalunusedscratchvariable tool8B/schema12B conflict retainedandrefusedifrequired; no globally reinterpretedextent.',
       'GeneralCOP1/VU numeric equivalence, CVT.W.S edgeauthority, postbindingrasterstates andcompletecamera fieldsemantics remainOPEN.',
       'TypedcallbackrequiresinitialPRODUCEDEulerY offset, actualnativeP0heading owner andsource taskresumption; no inventedwakeunits.',
       'Nativeportableassetroutecanreuseofflineexistingparser; no parser/interpreter/runtimeencodedtokenfallback is proposed.'],
    portable_export=dict(path=str(D/'portable-output/canonical-01/armory.lit'),bytes=(D/'portable-output/canonical-01/armory.lit').stat().st_size,
                         sha256=sha(D/'portable-output/canonical-01/armory.lit'),independent_controls=16,all_refused_before_output_directory=True,
                         group_execution_order=['100','4','1'],required_common=['8','1000']),
    frozen_light_source_unchanged=True,tool_source_changes=[],oracle_runs=0,canonical_edits=0,native_credit_added=0,live_process_handles=[])
(D/'MKO_EVIDENCE_RESULT.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
files={str(p.relative_to(D)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(D.rglob('*')) if p.is_file() and p.name!='MANIFEST.json'}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='CURRENT_BOUNDED_MKO_EVIDENCE',files=files),indent=2)+'\n',encoding='utf-8')
print(summary['status'],word['unique_bodies'],word['listed_words'],'originalwords;',len(files),'privatefiles')
print('RESULT_SHA256',sha(D/'MKO_EVIDENCE_RESULT.json'))
print('CONTRACT_SHA256',sha(D/'PORTABLE_LIGHTING_ASSET_CONTRACT.json'))
