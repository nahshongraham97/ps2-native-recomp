import csv, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
import ctypes
_aff=ctypes.windll.kernel32;_aff.GetCurrentProcess.restype=ctypes.c_void_p;_aff.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert _aff.SetProcessAffinityMask(_aff.GetCurrentProcess(),15)

P = Path(r"C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation")
F = P / "external" / "forks" / "ps2-native-recomp"
B = Path(r"D:\Codex\work\mkar-pivot-20261201\build")
V = Path(r"D:\Codex\work\mkar-stageb-next-20261201\legacy-proof05")

import argparse
ap=argparse.ArgumentParser();ap.add_argument("--freeze-receipt",type=Path,required=True);ap.add_argument("--source-manifest",type=Path,required=True);ap.add_argument("--metadata-delta",type=Path,required=True);args=ap.parse_args()
freeze=json.loads(args.freeze_receipt.read_text());scope=json.loads(args.source_manifest.read_text())
assert freeze["schema"]=="mkar.stageb.full-suite.v1" and freeze["status"]=="PASS","Fresh successful full suite required"
assert freeze["build"]["exit_code"]==0 and not freeze["source_changed"] and not freeze["input_changed"]
assert Path(freeze["source_after"]["path"]).resolve()==args.source_manifest.resolve()
assert hashlib.sha256(args.source_manifest.read_bytes()).hexdigest()==freeze["source_after"]["sha256"]
assert isinstance(scope,dict) and scope and all(isinstance(v,str)and len(v)==64 for v in scope.values())

import csv
metadata=json.loads(args.metadata_delta.read_text());assert metadata['status']=='PASS_FIVE_EXISTING_CREDIT_ROWS_ONLY_EVIDENCE_LOCATORS_CORRECTED'
assert metadata['no_compiled_sources_changed']and metadata['functions_rows']==17510and metadata['changed_fields']==['evidence_path']
assert len(metadata['changes'])==5 and {x['address']for x in metadata['changes']}=={'001a0210','001a3190','001a3480','001a66a0','001b72b0'}
old_csv=args.metadata_delta.parent/'fork-functions.before.csv';old_evidence=args.metadata_delta.parent/'fork-evidence.before.json'
assert hashlib.sha256(old_csv.read_bytes()).hexdigest()==scope['research/ledger/functions.csv']
assert (P/'research/ledger/functions.csv').read_bytes()==(F/'research/ledger/functions.csv').read_bytes()
assert (P/'research/ledger/ported_function_evidence.json').read_bytes()==(F/'research/ledger/ported_function_evidence.json').read_bytes()
assert hashlib.sha256((F/'research/ledger/functions.csv').read_bytes()).hexdigest()==metadata['fork_functions_sha256']
assert hashlib.sha256((F/'research/ledger/ported_function_evidence.json').read_bytes()).hexdigest()==metadata['fork_evidence_sha256']
a=list(csv.DictReader(old_csv.open()));b=list(csv.DictReader((F/'research/ledger/functions.csv').open()));assert len(a)==len(b)==17510
actual=[]
for x,y in zip(a,b):
 assert x.keys()==y.keys()
 changed=[k for k in x if x[k]!=y[k]]
 if changed:
  assert changed==['evidence_path']and x['module']=='SLUS_214.10'and x['module']==y['module']and x['address']==y['address']
  actual.append(dict(address=x['address'],before=x['evidence_path'],after=y['evidence_path']))
assert actual==[{k:x[k]for k in ['address','before','after']}for x in metadata['changes']]
# Retain original Suite03 manifest. This local source measurement changes only
# the explicitly approved post-suite metadata CSV hash, never a compiled key.
original_suite_scope=dict(scope);scope=dict(scope);scope['research/ledger/functions.csv']=metadata['fork_functions_sha256']
assert (P/"tools/research/generate_ledgers.py").read_bytes()==(F/"tools/research/generate_ledgers.py").read_bytes(),"Synchronize final shared generator BEFORE source freeze, not after receipts"
for key,h in scope.items():
 q=Path(key);assert not q.is_absolute() and ".."not in q.parts
 assert hashlib.sha256((F/q).read_bytes()).hexdigest()==h,("SOURCE_FREEZE_CHANGED",key)

assert not V.exists(), "Preserve existing verification; choose a fresh D: attempt"
assert shutil.disk_usage(V.anchor).free >= 12*(1<<30)
V.mkdir(parents=True)
(V / "temp").mkdir()

compiler = Path(r"C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64\bin\clang++.exe")
nm = compiler.parent / "llvm-nm.exe"
env = dict(os.environ, TEMP=str(V/"temp"), TMP=str(V/"temp"), TMPDIR=str(V/"temp"), PYTHONDONTWRITEBYTECODE="1", XDG_CACHE_HOME=str(V/"temp"), CLANG_MODULE_CACHE_PATH=str(V/"temp"))
env["PATH"] = str(compiler.parent) + os.pathsep + str(B) + os.pathsep + env.get("PATH", "")

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p): p = Path(p); return dict(path=str(p), bytes=p.stat().st_size, sha256=sha(p))

old_receipt = json.loads(Path(r"D:\Codex\work\mkar-stageb-next-20261201\verification03\VERIFICATION.json").read_text())
proof_path = B / "native-overlay-initializers/transform_proof.json"
proof = json.loads(proof_path.read_text())
assert proof["native_audit"]["status"] == proof["self_tests"]["status"] == "PASS"

# Verify zero suspicious 005F/data constants in latest v2 cpp
active_dirs = set(re.findall(r"(native-typed-v2-[0-9a-f]{64})/native_typed_retail_v2\.cpp\b", (B / "build.ninja").read_text()))
assert len(active_dirs) == 1, active_dirs
latest_cpp = B / next(iter(active_dirs)) / "native_typed_retail_v2.cpp"
txt = latest_cpp.read_text()
funcs = re.split(r'\n(?=(?:std::|void |bool |float ))', txt)
non_ro_hits = []
for fn in funcs:
    m = re.match(r'.*?\b(fn_[0-9a-f]{8})\(', fn)
    if m:
        hits = [h for h in re.findall(r'0x00[4-9][0-9a-fA-F]{5}u?', fn) if h != '0x007F0000u']
        if hits and 'rodata_ld' not in fn:
            non_ro_hits.append((m.group(1), hits))
print(f"Verified v2 strict Stage-B count: {len(funcs)-1}; non-rodata 004..009 constants: {non_ro_hits}", flush=True)
assert len(non_ro_hits) == 0

# Build current source_sha256 manifest from old_receipt keys + new v2 keys
sources = {}
for k in old_receipt["source_sha256"]:
    p = (B / Path(k).relative_to("b")) if k.startswith("b/") else (F / k)
    sources[k] = sha(p)
for extra in ("recomp/native_typed_v2.hpp", "recomp/native_typed_v2.cpp", "recomp/native_typed_v2_main.cpp",
              "tests/test_native_typed_v2.cpp", "tests/test_native_typed_v2_e2.cpp", "tests/test_native_typed_v2_retail.cpp"):
    sources[extra] = sha(F / extra)
for name, h in proof["outputs"].items():
    sources["b/native-overlay-initializers/" + name] = h
for key,h in scope.items():
    assert sha(F/key)==h,("SOURCE_SCOPE_CHANGED",key)
    sources[key]=h
assert set(old_receipt["source_sha256"])<=set(sources)
assert proof["tool_sha256"] == sources["tools/research/transform_generated_units.py"]

states = str(P.parent.parent / "milestone_work_verified_playable_20261110/games/mkarmageddon/disc/states")
ovls = str(P / "private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon")
checks = [dict(name="build", status="PASS", exit_code=0, receipt=pin(args.freeze_receipt), source_manifest=pin(args.source_manifest))]


_subprocess_run=subprocess.run
command_rows=[]
def run_logged(argv,**kwargs):
 start=time.monotonic();result=_subprocess_run(argv,**kwargs);i=len(command_rows)
 for tag,value in [("stdout",result.stdout),("stderr",result.stderr)]:
  if value is None:value=b""
  if isinstance(value,str):value=value.encode()
  (V/f"command_{i:02d}.{tag}.log").write_bytes(value)
 row=dict(argv=list(map(str,argv)),exit_code=result.returncode,seconds=time.monotonic()-start,
  stdout=pin(V/f"command_{i:02d}.stdout.log"),stderr=pin(V/f"command_{i:02d}.stderr.log"))
 command_rows.append(row);(V/"COMMANDS.json").write_text(json.dumps(command_rows,indent=2)+"\n")
 return result

r_diff = run_logged([str(B/"test_phase5_generated_transform.exe"), states, ovls],
                        cwd=F, env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert r_diff.returncode == 0
counts = {k: int(v) for k, v in re.findall(r'(states|generated_typed_comparisons|synthetic_comparisons|full_RAM_bytes)=(\d+)', r_diff.stdout)}
assert counts == dict(states=61, generated_typed_comparisons=122, synthetic_comparisons=8, full_RAM_bytes=33554432)
checks.append(dict(name="differential", status="PASS", exit_code=0, **counts))

r_pl = run_logged([str(B/"test_phase5_generated_transform.exe"), states, ovls, "--planted-failure-mode"],
                      cwd=F, env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert r_pl.returncode == 1
checks.append(dict(name="planted-mode", status="PASS", exit_code=1))

r_au = run_logged([sys.executable, "-B", str(F/"tools/research/transform_generated_units.py"),
                       "--repo", str(F), "--compiler", str(compiler), "--audit-native", str(B/"native-overlay-initializers")],
                      cwd=V, env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert r_au.returncode == 0
checks.append(dict(name="native-audit", status="PASS", exit_code=0))

src_text = (B / "native-overlay-initializers/native_overlay_initializers.cpp").read_text()
inc_hpp = (B / "native-overlay-initializers/native_overlay_initializers.hpp").as_posix()
plant_text = src_text.replace('#include "native_overlay_initializers.hpp"', f'#include "{inc_hpp}"', 1)\
    .replace("namespace mka::retail::generated {\n", "namespace mka::retail::generated {\nstatic unsigned char store[33554432];\nstatic void innocuous(unsigned v){store[v]=1;}\n", 1)\
    .replace(" noexcept {\n", " noexcept {\n    innocuous(17);\n", 1)
plant_cpp = V / "renamed_accessor.cpp"
plant_cpp.write_text(plant_text, newline="\n")
r_ra = run_logged([sys.executable, "-B", str(F/"tools/research/transform_generated_units.py"),
                       "--repo", str(F), "--compiler", str(compiler), "--audit-native", str(plant_cpp)],
                      cwd=V, env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert r_ra.returncode == 1
checks.append(dict(name="renamed-accessor", status="PASS", exit_code=1))

archive = B / "libmka_transformed_overlay_initializers.a"
r_nm = run_logged([str(nm), "--undefined-only", str(archive)], env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert r_nm.returncode == 0
undef = [l for l in r_nm.stdout.splitlines() if l.strip() and not l.strip().endswith(":")]
assert len(undef) == 0
checks.append(dict(name="native-object", status="PASS", exit_code=0, undefined_symbols=0, archive_sha256=sha(archive)))

receipt_path = V / "VERIFICATION.json"
receipt = dict(
    status="PASS",
    proof_sha256=sha(proof_path),
    functions=old_receipt["functions"],
    binary_path="b/test_phase5_generated_transform.exe",
    binary_sha256=sha(B / "test_phase5_generated_transform.exe"),
    source_sha256=sources,
    checks=checks,
    input_manifest_sha256=sha(P / "launchers/oracle_original_manifest.json"),
    external_build_dir=str(B),
)
receipt['approved_post_suite_metadata_delta']=dict(delta=pin(args.metadata_delta),evidence_json=pin(F/'research/ledger/ported_function_evidence.json'),before_csv=pin(old_csv),before_evidence=pin(old_evidence),original_suite_source_manifest=pin(args.source_manifest),metadata_changed_keys=['research/ledger/functions.csv'],other_suite_keys_unchanged=len(scope)-1,scope='Original Suite03 compiled/source epoch retained; five evidence locators corrected afterward, current CSV and anchorJSON independently authenticated. No old receipt repin.')
receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", newline="\n")


assert receipt["functions"]==old_receipt["functions"]
assert sources=={k:sha((B/Path(k).relative_to("b"))if k.startswith("b/")else(F/k))for k in sources}
print("FRESH_LEGACY05_PASS; no canonical inventory writes",pin(receipt_path),flush=True)
