from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
def pin(p):p=Path(p);d=p.read_bytes();return dict(path=str(p),bytes=len(d),sha256=hashlib.sha256(d).hexdigest())
def main():
 names=['SOURCE_RASTER_CONTRACT.json','WORD_JOIN_RECEIPT.json','DEPTH_SOURCE_PAIR_JOINS.json','SOURCE_RASTER_VECTORS.json','NATIVE_SOURCE_FREEZE.json','native-build01.log','join_producer_sources.py','derive_source_raster_contract.py','run_small_matching.py','matching-small-01/RESULT.json','native_source_raster_vectors.cpp','run_native_source_vectors.py','native-factory-vectors01/RESULT.json','native-factory-vectors01/compile.log','native-factory-vectors01/run.log','REFERENCE_PINS.json','scan_device_setup.py','DEVICE_SETUP_IMMEDIATE_HITS.json','scan_extended_raster.py','RAW_EXTENDED_REFERENCES.json','finalize_raster_delivery.py']
 rows=[pin(R/n) for n in names]
 current=[]
 for row in json.loads((R/'NATIVE_SOURCE_FREEZE.json').read_text(encoding='utf-8-sig')):
  now=pin(row['path']);assert now['sha256']==row['sha256'] and now['bytes']==row['bytes'];current.append(now)
 result=dict(schema='mkar.armory.raster-producers.delivery.v1',status='ASSIGNED_IMPLEMENTATION_FROZEN_SOURCE_AND_NATIVE_FACTORY_VECTORS_COMPLETE',authored_receipts_controllers_and_logs=rows,native_frozen_sources=current,private_original_evidence_inventory=[pin(p) for p in sorted(R.glob('ins_*.json'))]+[pin(p) for p in sorted(R.glob('meta_*.json'))],explicit_exclusions=['small_raster_candidates.private.c and all matching drafts remain private outside committed trees','matching objects, compiler binaries, vectors.exe and static libraries','original ELF/payload/image/mask/rawbody bytes and private objdump/listings unless separately reviewed by source checkpoint owner'],limits=['No original VU/GS program comparisons; zero oracle/model calls.','Matching0/18; native factory23checks PASS does not establish wholefunction/nativeGPU/gameplay equivalence.','Only bounded explicit source raster opt-in implemented; actual live descriptor ownership after MKO mutations remains root integration obligation.','Exact GS quantization/filtering/interpolation equivalence remains OPEN.'],live_owned_process_handles=[])
 (R/'DELIVERABLES_MANIFEST.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(pin(R/'DELIVERABLES_MANIFEST.json'),indent=2))
if __name__=='__main__':main()
