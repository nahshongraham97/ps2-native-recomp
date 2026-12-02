"""D-only fault plants through the unchanged successful three-way comparison gate."""
from __future__ import annotations
import argparse,ctypes,hashlib,json,os,re,shutil,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
ap=argparse.ArgumentParser(description=__doc__)
for key in ("fork","reference-run","compiler","out"):ap.add_argument("--"+key,type=Path,required=True)
args=ap.parse_args();F=args.fork.resolve();BASE=args.reference_run.resolve();OUT=args.out.resolve()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def need(value,message):
    if not value:raise RuntimeError(message)
def write(path,text):path.write_text(text,encoding="utf-8",newline="\n")
need(OUT.drive.lower()=="d:","D-only output required");OUT.mkdir(parents=True,exist_ok=False);(OUT/"temp").mkdir()
proof=json.loads((BASE/"COMPARISON.json").read_text());need(proof["status"]=="PASS_CONSTRUCTED_ACTUAL_AOT_VM_NATIVE","positive comparison required")
for path,digest in proof["artifacts"].items():need(sha(path)==digest,"positive artifact changed: "+path)
for path,digest in proof["inputs"].items():
    if str(F)in path or "native_typed_retail_v2"in path or "e2_dispatch.inc"in path:need(sha(path)==digest,"consumed reference input changed: "+path)
env=dict(os.environ,TEMP=str(OUT/"temp"),TMP=str(OUT/"temp"),TMPDIR=str(OUT/"temp"),PYTHONDONTWRITEBYTECODE="1",CLANG_MODULE_CACHE_PATH=str(OUT/"temp/modules"))
records=[];results={};generated=F/"build/generated-aot/ee"
native_header=next(Path(path)for path in proof["inputs"]if path.endswith("native_typed_retail_v2.hpp"));G=native_header.parent
def run(name,argv,expected=0):
    need(shutil.disk_usage(OUT).free>=12*1024**3,"12 GiB reserve required");log=OUT/(name+".log");start=time.monotonic()
    with log.open("w",encoding="utf-8")as stream:
        process=subprocess.Popen(list(map(str,argv)),env=env,cwd=OUT,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        need(ctypes.windll.kernel32.SetProcessAffinityMask(int(process._handle),64),"CPU affinity64 failed");code=process.wait()
    records.append({"name":name,"argv":list(map(str,argv)),"exit_code":code,"expected_exit_code":expected,"seconds":round(time.monotonic()-start,3),"log":str(log),"sha256":sha(log)})
    print(name,code,flush=True);need(code==expected,log.read_text());return log.read_text()
def replace_once(text,needle,changed):need(text.count(needle)==1,"plant shape changed; refuse rather than repin");return text.replace(needle,changed)
try:
    # The actual generated JR delay slot stores a word. Removing that exact
    # effect must fail the all-register/all-SPR AOT-vs-current-VM comparison.
    original_unit=(generated/"unit_0000.cpp").read_bytes().decode()
    removed=replace_once(original_unit,'{ const std::uint32_t t = c.r[31].w[0]; st32((c.r[4].w[0] + 4u), c.r[5].w[0]);  if ((t) & 3u) stop(c, t, "misaligned raw EE JR return target");  c.pc = t; return; }',
        '{ const std::uint32_t t = c.r[31].w[0]; /* planted removed delay-slot store */ if ((t) & 3u) stop(c, t, "misaligned raw EE JR return target"); c.pc = t; return; }')
    plant_unit=OUT/"removed_aot_delay_store.cpp";write(plant_unit,removed);plant_obj=OUT/"removed_aot_delay_store.obj"
    run("compile_removed_aot_delay_store",[args.compiler,"-std=c++20","-O1","-I",generated,"-isystem",F/"runtime/include","-c",plant_unit,"-o",plant_obj])
    # Replacing the current RefVm's sign extension catches negative/sign-bit
    # values without altering any original AOT instruction body or helper.
    vm=(F/"tests/test_native_typed_v2_e2.cpp").read_bytes().decode()
    vm=replace_once(vm,'void wr32(std::uint32_t reg, std::uint32_t v) { if (reg) r[reg] = sext32(v); }',
        'void wr32(std::uint32_t reg, std::uint32_t v) { if (reg) r[reg] = v; }')
    vm_path=OUT/"zeroext_RefVm.cpp";write(vm_path,vm)
    harness=(BASE/"compare_reference.cpp").read_text()
    vm_harness=OUT/"zeroext_RefVm_harness.cpp";write(vm_harness,replace_once(harness,(F/"tests/test_native_typed_v2_e2.cpp").as_posix(),vm_path.as_posix()))
    # The native source body also has to be observed separately by the gate.
    native=(BASE/"actual_native_owner.cpp").read_bytes().decode();start=native.index("std::uint32_t fn_00369390() {");end=native.index("\n}",start)+2
    body=native[start:end];bad_body=replace_once(body,"return static_cast<std::uint32_t>(r2);","return static_cast<std::uint32_t>(r2) ^ 1u;")
    native_path=OUT/"changed_native_return.cpp";write(native_path,native[:start]+bad_body+native[end:]);native_obj=OUT/"changed_native_return.obj"
    run("compile_changed_native_return",[args.compiler,"-std=c++20","-O1","-I",G,"-isystem",F/"runtime/include","-c",native_path,"-o",native_obj])
    units=[BASE/(name+".obj")for name in ("unit_0000","unit_000E","unit_00CB","unit_009A")]
    variants=[("removed_aot_delay_store",BASE/"compare_reference.cpp",[plant_obj,*units[1:]],BASE/"actual_native_owner.obj",3),
        ("zeroext_RefVm",vm_harness,units,BASE/"actual_native_owner.obj",3),
        ("changed_native_return",BASE/"compare_reference.cpp",units,native_obj,4)]
    for name,runner,objects,owner_obj,summary_group in variants:
        exe=OUT/(name+".exe")
        run("link_"+name,[args.compiler,"-std=c++20","-O1","-static","-DE2_NO_MEMSPAN=1","-I",BASE,"-I",G,"-I",generated,"-I",F/"recomp","-isystem",F/"runtime/include",runner,BASE/"reference_refusals.cpp",F/"recomp/r5900.cpp",*objects,owner_obj,"-o",exe])
        result=run(name,[exe,F.parents[2]/"research/inputs/SLUS_214.10"],1)
        summary=re.search(r'SUMMARY functions=(\d+) cases=(\d+) aot_vm_mismatches=(\d+) native_vm_mismatches=(\d+) refusals=(\d+)',result)
        need(summary is not None and int(summary[summary_group])>0 and int(summary[5])==0,"fault plant did not reach ordinary mismatch gate")
        results[name]={"aot_vm_mismatches":int(summary[3]),"native_vm_mismatches":int(summary[4]),"refusals":int(summary[5]),"binary_sha256":sha(exe)}
    receipt={"schema":"mkar.independent-reference-source-plants/v1","status":"PASS_THREE_REAL_COMPARISON_PLANTS_CAUGHT","credit_delta":0,
        "positive_receipt":{"path":str(BASE/"COMPARISON.json"),"sha256":sha(BASE/"COMPARISON.json")},"results":results,"commands":records,
        "artifacts":{str(path):sha(path)for path in OUT.iterdir()if path.is_file()},"scope":"Fault plants intentionally modify disposable copies only. Ordinary positive comparison inputs remain unchanged."}
    write(OUT/"PLANTS.json",json.dumps(receipt,indent=2)+"\n")
except Exception:
    write(OUT/"FAILED.json",json.dumps({"commands":records},indent=2)+"\n");raise
