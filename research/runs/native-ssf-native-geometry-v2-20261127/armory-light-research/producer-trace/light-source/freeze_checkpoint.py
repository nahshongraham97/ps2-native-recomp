"""Seal the current bounded source trace without further queries or execution."""
from pathlib import Path
import hashlib
import json
D=Path(__file__).parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
joins=json.loads((D/'SOURCE_WORD_JOINS.json').read_bytes())
data=json.loads((D/'DATA_JOINS.json').read_bytes())
receipt=dict(status='FROZEN_BOUNDED_RESEARCH_CHECKPOINT_NOT_IMPLEMENTATION',
    source_word_join=dict(path=str(D/'SOURCE_WORD_JOINS.json'),sha256=sha(D/'SOURCE_WORD_JOINS.json')),
    data_join=dict(path=str(D/'DATA_JOINS.json'),sha256=sha(D/'DATA_JOINS.json')),
    controller=dict(path=str(D/'prove_light_source.py'),sha256=sha(D/'prove_light_source.py')),
    elf_sha256=joins['elf_sha256'],unique_bodies=joins['unique_body_count'],listed_original_words=joins['listed_word_count'],
    omitted_span_words=sum(len(b['omitted_span_words']) for b in joins['bodies']),
    missing_listed_branch_delay_slots=sum(not d['delay_listed'] for b in joins['bodies'] for d in b['branch_delay_slots']),
    saved_body_metadata_files=len(list(D.glob('meta_*.json'))),saved_instruction_listing_files=len(list(D.glob('ins_*.json'))),
    metadata_scope='Each unique joined body has saved metadata and complete returned listing(has_morefalse); eleven span gaps are retained as exact rawwords rather than silently treated as listed instructions. Duplicate query at13F81C belongs to13F6E0 and is deduplicated.',
    initial_data_tables='File-backed5A0450 fourteen mask/list/cache rows;5F5480 seven record-dispatch targets;5A0A30 filenamejoin proves Armorysceneindex2 armory.mko. ELF.reginfo authenticatesGP6540F0.',
    current_bounded_findings=[
        '128140 recordtag1->Rwtype2 ambient;tag3->Rwtype1 directional;RGBAdirectcopy fromrecord+0C;1CF6D0 worldattachment precedeslowflagclear.',
        'Ctor1CB630 initializeswhiteRGBA andflags3;128140 clearslow2lightflags before wrapperregistration. Creation must not imply enabled.',
        '13F6E0 selects14lightgroups by currentgameobject+30mask, ORs3/clearslow2bits, called31CE60 immediatelybefore31D7B0 draw;31CE10 endswithnull-maskdeactivation.',
        '1280D0 consumes3recordslots in order;1CF6D0 prepends worldlist,12FD80 appends groupwrapperlist.127CC0 updatesexisting ambient/directional colors/rotation in place.',
        'Ambientcreation can succeed while128140returnszero;do not usezero as a universal failure test.',
        '151C50 loadsselectedMKO via2152A0/2163C0;runtime66008C/660090 are BSS-owned resource pointers,neveroriginalELFcolorconstants.'
    ],
    limits=['Actual ArmoryMKO object/cameraentry/lightrecord bytes, colors and Euler values remain UNVERIFIED.',
            'No source-equivalence execution, native implementation, productionbinding, oracleprocess, matching refinement or credit was performed.',
            'Some exploratory decompilation queries returned FUNCTION_NOT_FOUND or enclosing-function aliases; these saved errors are not promoted to proof.',
            'Decompiler text is orientation only. Wordjoins prove sourceidentity and the boundedtrace remains research, not whole-game acceptance.'],
    next_candidate='Typed owner creation/orderedregistration and in-placeRGBA/frameupdate for validated ambient/directional records, preservingflag0 until explicit13F6E0 group activation. ActualMKOselection/values and optionaltaskcontexts must remain unbound until proved.',
    live_process_handles=[],oracle_runs=0,native_credit_added=0,canonical_edits=0)
path=D/'FROZEN_CHECKPOINT.json'
path.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
pins={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(D.iterdir()) if p.is_file() and p.name!='MANIFEST.json'}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='FROZEN_CURRENT_FILES',files=pins),indent=2)+'\n',encoding='utf-8')
print('FROZEN',receipt['unique_bodies'],receipt['listed_original_words'],receipt['omitted_span_words'],len(pins),'files')
print('CHECKPOINT_SHA256',sha(path))
print('MANIFEST_SHA256',sha(D/'MANIFEST.json'))
