"""Seal authored selected-topology contract; no raw payload publication."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
p=json.loads((D/'OPTIMIZED_TOPOLOGY_PROJECTION.json').read_text())
batch_count=sum(len(x['batches'])for x in p['rows'])
optimized=[dict(geometry=x['geometry'],mesh=x['mesh'],**b)for x in p['rows']for b in x['batches']if b['header'][1]or b['header'][2]]
assert batch_count==36 and len(optimized)==8 and len(p['rows'])==5
out=dict(schema='mkar.selected-background-optimized-topology-source-contract.v1',
 status='BOUNDED_ATTRIBUTE_TOPOLOGY_SOURCE_PROPOSAL_NOT_VU_RASTER_EQUIVALENCE',
 selected=dict(resource='authentic BACKGROUND',atomic_ordinals=[103,104],geometry_ordinals=[103,104],
               material_dma_packets=5,batches=batch_count,optimized_batches=8),
 evidence=dict(words=pin(D/'VU_TOPOLOGY_WORD_JOIN.json'),native_packet_count_authority=pin(D/'NATIVE_PACKET_COUNT_AUTHORITY.json'),projection=pin(D/'OPTIMIZED_TOPOLOGY_PROJECTION.json'),
               projection_controller=pin(D/'verify_optimized_topology.py'),command_metadata=pin(D/'VIF_COMMAND_METADATA.private.json'),
               command_controller=pin(D/'inspect_vif103.py'),source_join_controller=pin(D/'join_optimized_topology_source.py')),
 source_equations=[
  dict(pcs=['0A08','0A28','0A30','0AB8','0AC0','0AC8','0D40','0D50'],claim='Q(TOP+1).x counts single-destination vertices, then .y counts dual-destination vertices; input vertex records have stride4 starting TOP+17. Input attribute count is x+y, not x alone.'),
  dict(pcs=['0AD0','0DE0','0DF8','0E60','0E68','0E98','0F08','0F18','0F38','0F40','0F48'],claim='Position.W low16 supplies first output address; Normal.W low16 supplies second address for the dual loop. The same computed ST/color/XYZ attributes are stored to both output records, with stride3 output layout.'),
  dict(pcs=['2CA8','2CB0','2CB8','2CC0','2CC8','2CD0','2CF0','2D30','2D58','2E80'],claim='Q(TOP+1).z counts V4_16 unsigned copy rows at TOP+2. Each row encodes two source,destination pairs (x,y) and(z,w). Common copy helper runs before current vertex arithmetic.'),
  dict(pcs=['2D00','2D18','2D20','2D28','2D38','2D40','2D48','2D50','2D88','2D90','2D98','2E90'],claim='Copy all three output attribute qwords; copy source XYZ.W low15 state, replacing high ADC bit with encoded source-address bit15. Destination is the row destination field. These are prior output references, not fresh input vertices.'),
  dict(pcs=['28C8','28D0','28D8','28E8','28F0','28F8','2900'],claim='Output GIF header is TOP+237 and vertex output starts TOP+238. Q(TOP+1).w gives output NLOOP. For every selected batch w=x+2*y+2*z.'),
  dict(pcs=['0208','0218','02B8','02C8'],claim='Original dispatch calls copy helper2CA8 before selected per-vertex family; common output helper28B8 kicks the reconstructed output stream.')],
 selected_native_decode_plan=[
  'Retain all four header fields and decode x+y complete input attributes, preserving current native quantized normals/colors/UVs.',
  'For selected optimized unskinned format only, resolve copy-pair source against the IMMEDIATELY PREVIOUS complete batch output before current writes. The independent controller asserts aligned ordinal/extent membership for every actual copy source in all36batches. Preserve copied vertex attributes and source-encoded ADC override; reject older-bank/self references.',
  'Place first x input records at first destinations; place following y records at both destinations. Reject absent, duplicate-conflicting, misaligned, undefined or out-of-interval references by name.',
  'Normalize source output-address tokens to ordinary native output ordinal descriptors; no shipping VU memory, microcode execution or guest pointers.',
  'Require complete output interval of w records written exactly once in THIS batch, with no stale older-bank gap filling, before publication. The independent controller asserts that exact set for all36batches. Then reuse existing diagnostic native triangle-strip policy. Keep source clip/cull/raster and lighting equivalence explicitly separate.',
  'Selected actual intervals alternate bases238/723, uniquely corroborating TOP0/485 here. Generic producer BASE/OFFSET correspondence is not established by these packet bytes alone; do not admit arbitrary intervals by minimum/gcd guessing.',
  'All selected copy sources resolve to previously produced output; no default vertices or silently dropped materials. Preserve five mesh/material associations.'],
 measured_meshes=[{k:v for k,v in x.items()if k!='batches'}for x in p['rows']],optimized_batch_vectors=optimized,
 unresolved=['Geometry104 generic RW header declares176 triangles, but its four actual native batches yield152 enabled triangles. Identity and equal-position degeneracy do not explain the24 difference. Complete source native reader/bridge joins independently prove native packet/DMA/NLOOP count authority rather than generic metadata as submission limit; preserve both counts and unknown reason, do not synthesize triangles or assert header-count equivalence.',
 'The result is source-shaped decoding, zero original-program executions and zero hardware comparisons. Full VU/GS raster equivalence remains open.',
 'A generic bridge BASE/OFFSET producer and generalized copy-context policy are outside this selected packet proof.'],
 corrections=[dict(claim='Earlier chat37 batches',correct='36 actual batches; five material packets, eight optimized batches',input_changed=False),
              dict(claim='Historical external decode_vu1.py lower disassembly',correct='Not authoritative: split imm15 and several lower special opcodes decode incorrectly; only original MPG-word joins and separately pinned source orientation used.',input_changed=False)],
 prior_sealed_contract=pin(D/'sealed-history01/OPTIMIZED_TOPOLOGY_SOURCE_CONTRACT.json'),
 revision='Strengthened actual immediately-previous batch and exact current-write-set assertions; original sealed projection/controller/contract retained unchanged in sealed-history01.',
 canonical_source_changes=False,builds=0,oracle_runs=0,credit_added=0)
(D/'OPTIMIZED_TOPOLOGY_SOURCE_CONTRACT.json').write_text(json.dumps(out,indent=2)+'\n')
files=['OPTIMIZED_TOPOLOGY_SOURCE_CONTRACT.json','VU_TOPOLOGY_WORD_JOIN.json','NATIVE_PACKET_COUNT_AUTHORITY.json','OPTIMIZED_TOPOLOGY_PROJECTION.json','verify_optimized_topology.py','join_optimized_topology_source.py','join_native_packet_consumers.py','seal_optimized_contract.py','inspect_vif103.py']
(D/'AUTHORED_MANIFEST.json').write_text(json.dumps(dict(schema='mkar.private-authored-evidence-manifest.v1',files=[pin(D/f)for f in files],private_raw_inputs_not_in_allowlist=['VU_TOPOLOGY_WORDS.private.json','VIF_COMMAND_METADATA.private.json']),indent=2)+'\n')
print(json.dumps(dict(contract=pin(D/'OPTIMIZED_TOPOLOGY_SOURCE_CONTRACT.json'),manifest=pin(D/'AUTHORED_MANIFEST.json')),indent=2))
