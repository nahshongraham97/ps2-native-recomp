"""Explicit authored-only selection, not an automatic recursive copier."""
from pathlib import Path
import hashlib,json
R=Path(r'D:\Codex\work\mkar-stageb-next-20261201');F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
raw=R/'GP_RANK01.json';rank=json.loads(raw.read_text())
summary=dict(schema='mkar.stageb.gp-ranking-public-projection.v1',projection=True,original_private_receipt=pin(raw),
 projection_scope='Only numeric candidate identities/static counts/opcode-family counts retained. All raw instruction/reference row arrays omitted. This projection is not the complete original-word evidence.',
 ranking_method=rank['ranking_method'],existing_unmapped_candidates=[{k:v for k,v in row.items() if k!='references'} for row in rank['existing_unmapped_candidates']])
out=R/'renderer-words01/GP_RANK_PUBLIC_SUMMARY01.json';assert not out.exists();out.write_text(json.dumps(summary,indent=2)+'\n')
canonical=['runtime/include/mka/retail_game_session.hpp','runtime/src/native/retail_game_session.cpp','tests/test_native_typed_v2_retail.cpp']
authored=['rank_gp01.py','renderer-words01/BINDING_CONTRACT01.json','renderer-words01/GP_RANK_PUBLIC_SUMMARY01.json','renderer-words01/seal01.py','pipeline01/preview_computed_inventory01.py','inventory-preview01/PREVIEW01.json','strict-proof01/V2_STAGE_B_PROOF.json','strict-proof01/V2_STAGE_B_RECEIPT.json']
files=[dict(**pin(F/rel),destination_suffix=rel,role='canonical authored source; root stages actual file') for rel in canonical]
files += [dict(**pin(R/rel),destination_suffix='stageb-next-20261201/'+rel,role='authored proof/controller metadata; root chooses existing research package') for rel in authored]
ownership=F/'tools/research/prove_executed_library_ownership.py'
result=dict(schema='mkar.stageb.session-publication-selection.v1',status='EXPLICIT_AUTHORED_ALLOWLIST_ROOT_REVIEW',files=files,
 live_fixture_scope='All9 Session functions explicitly invoked, raw3word patterns/actualRecords aliases/foreign-thread no-effects. Focused02 actual PASS; actual125D60 zero-reset correction retained in root source and receipt. No physicalEE/whole-game claim.',
 root_owned_connected_files_required_for_complete_change=['recomp/native_typed_v2_main.cpp','recomp/native_typed_v2.cpp','tools/research/verify_native_typed_v2.py','cmake/native_typed.cmake','runtime/src/native/retail_game_records.cpp','runtime/src/native/retail_renderer_notifications.cpp','tests/test_native_typed_v2.cpp','tests/test_native_typed_v2_e2.cpp'],
 inventory_policy='Root applies reviewed candidate only after exact before-pin guard; this selection does not write/stage the inventory.',
 untouched_untracked_ownership_script=pin(ownership),ownership_script_disposition='Preserve in place, do not delete/overwrite/stage by this agent; separate root-owned publication decision.',
 exclusions=['Raw GP_RANK01 reference arrays','Original ELF/assets/listings/Ghidra exports/original word rows','D before.cpp/source snapshots duplicated by canonical history','Objects/executables/libraries/private states/captures','Other agents untracked skin source/test files; separate reviewed scope'],
 canonical_writes=0,builds=0,generators=0)
dest=R/'SESSION_PUBLICATION_SELECTION01.json';assert not dest.exists();dest.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(receipt=pin(dest),allowlisted_files=len(files),ownership_script=pin(ownership)),indent=2))
