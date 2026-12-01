from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parent
P=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def pin(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)
record=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';data=json.loads(record.read_bytes());phase=data['native_armory_rocks_emitter_20261130']
phase['start_recheck']=pin(R/'START_RECHECK01.json')
phase['source_findings_in_progress']=[
 'Actual291C00->300050->301700 fresh stream source path preserves primary descriptor order selectors1..6 after the two proved prepend operations; secondary selector1 is serialized atomic0.',
 'ARMORY_ROCKS uses atomic pipeline83 / material callback275110 / microprogram587F40. The existing BACKGROUND137/5818D0 lighting policy is not admitted for rocks. Native diagnostic unlit rawRGBA8 remains explicit.',
 'Texture identity is resource73 A_rocks;42 was its wrapper range, not the texture resource identity. The retained wrapper interpretation word16-as-byte-offset is disproved; rootRW chunk16 starts at8. No original payload/hash changed.',
 '157F40 transform parameter order is X,Z,Y. Its actual degree/libm/matrix basis is still unbound. Position projection is separately proved; no default or caller-invented matrix substitutes for the missing basis.',
 '2927D0 preserves the asymmetric source wrap: angle0 check/subtract; spin1 check then angle1 subtract; spin2 check/subtract spin2. Motion is per callback, not step-scaled.',
 'Descriptor+34 is cached local translationY from the actual Frame constructor, not an invented shader scalar. Original dirty-position consumer/native Background owner is being joined.',
 'Smoke reset2E3AA0 uses a separate shared particle LCG, not26D4A0/NativeRetailRandom. Actual fixed emitter duration2/jitter0 still consumes that stream on each source factory slot and acquisition reset. No replacement with the rock RNG is admitted.'
]
phase['matching_attempts']=[pin(R/'matching01/FAILURE.json'),pin(R/'matching02/RESULT.json'),pin(R/'matching03/RESULT.json')]
phase['matching_scope']='Two eight-byte forwarding bodies match all six CW cells;292030 remains a full-body mismatch in both source drafts, retained as failure. No native equivalence/admission is claimed. Original130D00 word join proves allocation before shared cookie generation; source extent and instructions remain private on D:.'
phase['implementation_status']='Renderer transaction/resource owner under implementation; motion reference frozen before candidate. Actual emitter/full-transform/smoke/GPU/falsification/fresh closeout remain in progress, not passed.'
phase['constraints_and_contradictions']=[
 'Use existing bounded mapping for rock draws. Smoke has an independently source-proved separate particle stream: do not force it through the rock generator or silently remove its draws. Its native owner/algorithm remains a named dependency until proved and verified.',
 'Prior source summary scalar label was descriptive, not recovered field semantics; constructor now proves local translationY. Cached wrapper offset inference is superseded without editing sealed original measurements.',
 'Existing LiveGate bool arguments remain stable-pass component inputs, not actual mutable per-node gate ingress. Corrected live task traversal is retained.'
]
record.write_text(json.dumps(data,indent=2)+'\n',newline='\n')
for q in (P,F):
 subprocess.run(['git','-c','core.whitespace=cr-at-eol,-blank-at-eof','diff','--check'],cwd=q,check=True,capture_output=True)
print('Updated existing canonical work item; no ledger/credit or protected data changes')
