import json, os, shutil, subprocess, sys
from pathlib import Path
import ctypes
_aff=ctypes.windll.kernel32;_aff.GetCurrentProcess.restype=ctypes.c_void_p;_aff.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert _aff.SetProcessAffinityMask(_aff.GetCurrentProcess(),15)

P = Path(r"C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation")
F = P / "external" / "forks" / "ps2-native-recomp"
B = Path(r"D:\Codex\work\mkar-pivot-20261201\build")
OUT = Path(r"D:\Codex\work\mkar-stageb-next-20261201\full-suite01")
assert not OUT.exists(), "Preserve existing output; choose a fresh D: attempt"
assert shutil.disk_usage(OUT.anchor).free >= 12*(1<<30)
OUT.mkdir(parents=True)
(OUT / "temp").mkdir()

compiler_dir = Path(r"C:\Users\nahsh\mk port\Armageddon-backup\dependencies\compiler\llvm-mingw-20261006-ucrt-x86_64\bin")
env = {k: v for k, v in os.environ.items() if not k.startswith(("PS2_", "MKA_", "SDL_"))}
env.update(TEMP=str(OUT/"temp"), TMP=str(OUT/"temp"), TMPDIR=str(OUT/"temp"),
           SDL_AUDIODRIVER="dummy", PYTHONDONTWRITEBYTECODE="1", XDG_CACHE_HOME=str(OUT/"temp"), CLANG_MODULE_CACHE_PATH=str(OUT/"temp"))
env["PATH"] = str(compiler_dir) + os.pathsep + str(B) + os.pathsep + str(F / "third_party/sdl2/bin") + os.pathsep + env.get("PATH", "")

base_r = json.loads(Path(r"D:\Codex\work\mkar-native-world-plugins-20261201\registry-publication01\baseline-after01\RESULT.json").read_text())
all31_r = json.loads(Path(r"D:\Codex\work\mkar-native-world-plugins-20261201\registry-publication01\all-02\RESULT.json").read_text())

def remap_argv(argv, idx):
    out_argv = [str(B / Path(argv[0]).name)]
    for a in argv[1:]:
        sa = str(a)
        if ("mkar-" in sa or "registry-publication01" in sa or "baseline" in sa or "all-02" in sa or "D:\\Codex" in sa) and not sa.endswith(".tsv"):
            p = OUT / f"arg_{idx}_{Path(sa).name}"
            if Path(sa).name == "empty": p.mkdir(parents=True, exist_ok=True)
            else: p.parent.mkdir(parents=True, exist_ok=True)
            out_argv.append(str(p))
        elif sa.endswith(".tsv") and Path(sa).is_file():
            p = OUT / f"tsv_{idx}_{Path(sa).name}"
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(sa, p)
            out_argv.append(str(p))
        else:
            out_argv.append(sa)
    return out_argv

# Rebuild all 59+31+v2 targets first cleanly to ensure zero stale artifacts
base_targets = sorted({Path(r["argv"][0]).stem for r in base_r["results"]})
all31_targets = [r["target"] for r in all31_r["client_results"]]
v2_targets = ["test_native_typed_v2", "test_native_typed_v2_e2", "test_native_typed_v2_retail"]
all_t = sorted(set(base_targets) | set(all31_targets) | set(v2_targets))
ninja = Path(r"C:\Users\nahsh\MKPORT~1\ARMAGE~1\DEPEND~1\ninja\ninja.exe")
br = subprocess.run([str(ninja), "-C", str(B), "-j3", *[t + ".exe" for t in all_t]],
                    cwd=F, env=env, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert br.returncode == 0, (br.stdout + br.stderr)[-4000:]
print(f"BUILD_ALL_{len(all_t)}_TARGETS=PASS", flush=True)

base_pass = 0
for idx, row in enumerate(base_r["results"]):
    cwd = OUT / f"cwd_{idx}"
    cwd.mkdir(exist_ok=True)
    argv = remap_argv(row["argv"], f"b_{idx}")
    r = subprocess.run(argv, cwd=cwd if Path(row["cwd"]).name != F.name else F, env=env,
                       capture_output=True, text=True, timeout=180, creationflags=subprocess.CREATE_NO_WINDOW)
    if r.returncode == row["expected_exit"]: base_pass += 1
    else: print(f"BASE FAIL {row['name']}: got {r.returncode} exp {row['expected_exit']}\n{r.stdout}\n{r.stderr}", flush=True)
print(f"FINAL_BASELINE_65={base_pass}/{len(base_r['results'])}", flush=True)

c31_pass = 0
for idx, row in enumerate(all31_r["client_results"]):
    argv = remap_argv(row["argv"], f"c_{idx}")
    r = subprocess.run(argv, cwd=F, env=env, capture_output=True, text=True, timeout=120, creationflags=subprocess.CREATE_NO_WINDOW)
    if r.returncode == 0: c31_pass += 1
    else: print(f"C31 FAIL {row['target']}: exit {r.returncode}\n{r.stdout}\n{r.stderr}", flush=True)
print(f"FINAL_CLIENTS_31={c31_pass}/{len(all31_r['client_results'])}", flush=True)

assert base_pass == len(base_r["results"]) and c31_pass == len(all31_r["client_results"])
