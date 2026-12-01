import csv, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
import ctypes
_aff=ctypes.windll.kernel32;_aff.GetCurrentProcess.restype=ctypes.c_void_p;_aff.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert _aff.SetProcessAffinityMask(_aff.GetCurrentProcess(),15)

P = Path(r"C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation")
F = P / "external" / "forks" / "ps2-native-recomp"
B = Path(r"D:\Codex\work\mkar-pivot-20261201\build")
V = Path(r"D:\Codex\work\mkar-stageb-next-20261201\verification03")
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

old_receipt = json.loads(Path(r"D:\Codex\work\mkar-native-world-plugins-20261201\registry-publication01\prototype-refresh01\VERIFICATION02.json").read_text())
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
assert proof["tool_sha256"] == sources["tools/research/transform_generated_units.py"]

states = str(P.parent.parent / "milestone_work_verified_playable_20261110/games/mkarmageddon/disc/states")
ovls = str(P / "private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon")
checks = [dict(name="build", status="PASS", exit_code=0)]

r_diff = subprocess.run([str(B/"test_phase5_generated_transform.exe"), states, ovls],
                        cwd=F, env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert r_diff.returncode == 0
counts = {k: int(v) for k, v in re.findall(r'(states|generated_typed_comparisons|synthetic_comparisons|full_RAM_bytes)=(\d+)', r_diff.stdout)}
assert counts == dict(states=61, generated_typed_comparisons=122, synthetic_comparisons=8, full_RAM_bytes=33554432)
checks.append(dict(name="differential", status="PASS", exit_code=0, **counts))

r_pl = subprocess.run([str(B/"test_phase5_generated_transform.exe"), states, ovls, "--planted-failure-mode"],
                      cwd=F, env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert r_pl.returncode == 1
checks.append(dict(name="planted-mode", status="PASS", exit_code=1))

r_au = subprocess.run([sys.executable, "-B", str(F/"tools/research/transform_generated_units.py"),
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
r_ra = subprocess.run([sys.executable, "-B", str(F/"tools/research/transform_generated_units.py"),
                       "--repo", str(F), "--compiler", str(compiler), "--audit-native", str(plant_cpp)],
                      cwd=V, env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert r_ra.returncode == 1
checks.append(dict(name="renamed-accessor", status="PASS", exit_code=1))

archive = B / "libmka_transformed_overlay_initializers.a"
r_nm = subprocess.run([str(nm), "--undefined-only", str(archive)], env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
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
receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", newline="\n")

# Update memory_abi_transform.measurement in fork + parent aot_coverage_inventory.json identically
for inv_p in (F / "research/ledger/aot_coverage_inventory.json", P / "research/ledger/aot_coverage_inventory.json"):
    inv = json.loads(inv_p.read_text(encoding="utf-8"))
    inv["memory_abi_transform"]["measurement"] = dict(
        proof_path=str(proof_path),
        proof_sha256=sha(proof_path),
        receipt_path=str(receipt_path),
        receipt_sha256=sha(receipt_path),
        external_build_dir=str(B),
    )
    inv_p.write_text(json.dumps(inv, indent=2) + "\n", encoding="utf-8", newline="\n")

print("VERIFICATION_REFRESH_PASS=0 receipt_sha=" + sha(receipt_path), flush=True)


