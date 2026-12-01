from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;P=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation');F=P/'external/forks/ps2-native-recomp'
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes());phase=d['native_armory_rocks_emitter_20261130']
phase['verified_current_components']={
 'connected_six_clients':pin(R/'connected03/RESULT.json'),
 'native_shared_fx_integer_stream':pin(R/'fx-raw01/RESULT.json'),
 'scope':'Connected native motion144778checks, full-transform34547checks, diagnostic render-owner215checks, Frames/World/Archive clients. Shared FX raw integer stream4105checks. These are component measurements, no admission/credit/gameplay.'}
phase['source_findings_in_progress']=[x.replace('Its actual degree/libm/matrix basis is still unbound. Position projection is separately proved; no default or caller-invented matrix substitutes for the missing basis.','Its full fixed-axis degree/libm/matrix mathematical basis now passes independently frozen retained-AOT comparisons and the connected native client; source cache/padding bits, physicalEE and whole-function admission remain OPEN.')for x in phase['source_findings_in_progress']]
phase['additional_source_findings']=[
 'BACKGROUND selector0x10 is serializedatomic103/sourceFrame14; atomic104 uses childFrame16. One clump-owned actual shared native frame graph is required. The earlier child15 summary was incorrect; original receipt data already had16.',
 'Actual generic owner updater is existing5001/priority0F task13C220:127120 prelude then Session e024/e020 observer traversal13C540->13B4F0->13B180. A010priority20 writes cachedlocalY after that task; next eligible5001 consumes it. Existing populated-player127120 branch remains a named refusal, not a fabricated missing player.',
 'Smoke is direct outerSSFsection2/type2 armory_fx.mko, not innerSEC. Native owned-script copy and fixed typed definition admission are implemented/unbuilt. Empty texture wrapper name on type2 ARMORY_SMOKEPUFF is authentic; name stays empty, directory key separate. Codec correction pending connected asset/census checks.',
 'Smoke output buffer order is new births in emitter/draw order THEN updated old particles, counts merge, then strictage>24 kill with combined-last swap and index recheck. Native runtime owner is being implemented to this order.',
 'Smoke R/U setup is -0.5 source-right/+0.5 source-up, not -10.5/+16. Atlas21x32 is UVspan, not geometryscale. The incorrect06 interpretation is retained and superseded by originalconstructor07 proof.',
 'Actual globalFXgroup construction is eight factory kinds/24children. Fixed smoke is only one resource; per-resource2FF210 code cannot stand in for complete15-group2FF060 execution. Dynamic first-free group key is not savedkey7. Complete globalgroup/body/native Main admission staysOPEN.'
]
phase['source_receipts']=[pin(R/'render-owner01/SOURCE_RENDER_OWNER_CONTRACT_02.json'),pin(R/'motion01/basis01/TRANSFORM_NATIVE_DERIVATION.json'),pin(R/'model01/SMOKE_ASSET_INGRESS06.json'),pin(R/'model01/SMOKE_TEXTURE_ATLAS06.json'),pin(R/'model01/SMOKE_RU_SCALE_CORRECTION07.json'),pin(R/'model01/SMOKE_PRODUCER_CHAIN09.json')]
phase['implementation_status']='Six connected clients and sharedFXinteger owner pass; shared-clump alias witness loader, script/empty-name texture ingress, smoke definition/program/rotation await connected checks. Actual resource/control/smoke pool/render/cadence/rollback integration and8+plants/fresh projectgates remain in progress. No publication/credit claim.'
p.write_text(json.dumps(d,indent=2)+'\n',newline='\n')
print('Current work item updated; measured components separate from unverified integration')
