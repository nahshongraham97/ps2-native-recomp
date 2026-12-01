from pathlib import Path
import ast,difflib,hashlib,json
out=Path(__file__).resolve().parent
driver=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp\tools\research\verify_native_render_definitions.py')
def pin(p):
 b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
before=out/'DRIVER_BEFORE.py';assert pin(before)['sha256']=='6d116e61e36668ec34104eb4983d832c230299f72ceae09f2f2da876aacd751e'
ast.parse(driver.read_bytes())
patch=out/'DRIVER_QUOTE_SEARCH.patch'
patch.write_text(''.join(difflib.unified_diff(before.read_text().splitlines(True),driver.read_text().splitlines(True),fromfile='driver-before',tofile='driver-after')),encoding='utf-8',newline='\n')
failure=out.parent/'falsification01/RESULT.json'
value=dict(status='TOOL_ONLY_QUOTE_SEARCH_FIX_UNEXECUTED',before=pin(before),after=pin(driver),diff=pin(patch),
 preserved_failure=pin(failure),
 changes=['Add -iquote exact original CPP parent for each private source compile.','Require new private CPP directory to contain only candidate.cpp before compilation.','Record original_quote_directory per case.'],
 unchanged_guards=['Actual compiler/Ninja/SDK/dependency closure pinning.','Immutable original fixture object and source bytes.','Exact expected FAIL assertion plus READY and normal exit1; crash/timeout is not a rejection pass.'],
 canonical_CPP_or_test_changes=0,new_builds=0,new_runs=0)
receipt=out/'FIX_RECEIPT01.json';receipt.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(driver=pin(driver),receipt=pin(receipt),diff=pin(patch)),indent=2))
