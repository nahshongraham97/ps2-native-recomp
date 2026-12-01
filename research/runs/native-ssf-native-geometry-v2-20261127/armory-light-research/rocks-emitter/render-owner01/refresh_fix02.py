import hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
source=(D/'freeze_render_source.py').read_text()
source=source.replace('"tests/test_retail_renderer_world.cpp"]','"tests/test_retail_renderer_world.cpp","runtime/include/mka/retail_scene_archive.hpp","runtime/src/native/retail_scene_archive.cpp"]')
source=source.replace('CANONICAL_FREEZE_01.json','CANONICAL_FREEZE_02.json').replace('Nine assigned canonical files','Eleven assigned canonical files after direct loader seam approval')
(D/'freeze_render_source02.py').write_text(source,encoding='utf-8')
source=(D/'seal_render_contract.py').read_text()
source=source.replace('CANONICAL_FREEZE_01.json','CANONICAL_FREEZE_02.json').replace('SOURCE_RENDER_OWNER_CONTRACT.json','SOURCE_RENDER_OWNER_CONTRACT_02.json').replace('AUTHORED_EVIDENCE_MANIFEST.json','AUTHORED_EVIDENCE_MANIFEST_02.json')
source=source.replace('properties0 OR20003 with exact identity affine','properties0 OR3 with exact identity basis/finite translation OR20003 with exact identity affine')
source=source.replace('"No caller-provided order parameter. Fixed source-joined profile and actual geometry validation."','"No caller-provided order parameter. Fixed source-joined profile and actual geometry validation."')
source=source.replace('"creation":"Explicit diagnostic policy only;','"creation":"New diagnostic_initial_visibility is separate from armory_source_submission; retail-lit policy explicitly rejects this override. Explicit diagnostic policy only;')
source=source.replace('"controller":pin(Path(__file__))','"fix02":pin(D/"FIX02_CORRECTION_RECEIPT.json"),"controller":pin(Path(__file__))')
source=source.replace('"freeze_render_source.py"','"freeze_render_source02.py","refresh_fix02.py","seal_fix02.py","FIX02_CORRECTION_RECEIPT.json","CANONICAL_FREEZE_01.json","SOURCE_RENDER_OWNER_CONTRACT.json"')
source=source.replace('"seal_render_contract.py"','"seal_render_contract02.py"')
(D/'seal_render_contract02.py').write_text(source,encoding='utf-8')
