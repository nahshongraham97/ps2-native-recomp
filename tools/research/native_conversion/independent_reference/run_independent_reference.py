"""Offline comparison of existing unmodified eerecomp units, RefVm and typed C++."""
from __future__ import annotations
import argparse,ctypes,hashlib,json,os,re,shutil,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("--fork",type=Path,required=True)
ap.add_argument("--typed-generated",type=Path,required=True)
ap.add_argument("--compiler",type=Path,required=True)
ap.add_argument("--out",type=Path,required=True)
ap.add_argument("--reuse-objects",type=Path)
ap.add_argument("--phase",choices=("feasibility","smallest","twenty","eligible"),default="feasibility")
args=ap.parse_args();F=args.fork.resolve();G=args.typed_generated.resolve();OUT=args.out.resolve()
if OUT.drive.lower()!="d:":raise SystemExit("D-only output required")
if OUT.exists()and any(OUT.iterdir()):raise SystemExit("Output is nonempty; preserve the prior attempt and select a fresh output directory")
OUT.mkdir(parents=True,exist_ok=True);(OUT/"temp").mkdir(exist_ok=True);(OUT/"logs").mkdir(exist_ok=True)
env=dict(os.environ,TEMP=str(OUT/"temp"),TMP=str(OUT/"temp"),TMPDIR=str(OUT/"temp"),PYTHONDONTWRITEBYTECODE="1",CLANG_MODULE_CACHE_PATH=str(OUT/"temp/modules"))
commands=[]
author=OUT/"authored";author.mkdir(exist_ok=True)
for name in ("run_independent_reference.py","compare_reference.cpp","reference_refusals.cpp"):
    shutil.copyfile(Path(__file__).parent/name,author/name)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(value,message):
    if not value:raise RuntimeError(message)
def write(path,text):path.write_text(text,encoding="utf-8",newline="\n")
def run(name,argv,expected=0):
    need(shutil.disk_usage(OUT).free>=12*1024**3,"12 GiB reserve required")
    log=OUT/"logs"/(name+".log");need(not log.exists(),"preserve prior command logs: "+str(log));start=time.monotonic()
    with log.open("w",encoding="utf-8") as stream:
        proc=subprocess.Popen(list(map(str,argv)),cwd=OUT,env=env,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        need(ctypes.windll.kernel32.SetProcessAffinityMask(int(proc._handle),64),"CPU affinity64 failed")
        code=proc.wait()
    commands.append({"name":name,"argv":list(map(str,argv)),"exit_code":code,"expected_exit_code":expected,"seconds":round(time.monotonic()-start,3),"log":str(log),"sha256":sha(log)})
    print(name,code,flush=True)
    if expected is not None:need(code==expected,log.read_text())
    return log.read_text()

try:
    generated=F/"build/generated-aot/ee";unit=generated/"unit_009A.cpp"
    pinned=[F/"tests/test_native_typed_v2_e2.cpp",F/"recomp/r5900.cpp",F/"recomp/r5900.hpp",G/"e2_dispatch.inc",G/"native_typed_retail_v2.cpp",G/"native_typed_retail_v2.hpp",generated/"table.cpp",generated/"units.hpp",args.compiler]
    pinned+=list((F/"runtime/include/ps2").glob("*.hpp"))
    initial_pins={str(path):sha(path)for path in pinned}
    cache_proof=None
    if args.reuse_objects:
        cache_receipt=args.reuse_objects/"COMPARISON.json"
        need(cache_receipt.is_file(),"reusing unit objects requires the prior complete comparison receipt, including measured refusals")
        cache_proof=json.loads(cache_receipt.read_text())
        for path,digest in cache_proof["inputs"].items():
            if path in initial_pins:need(initial_pins[path]==digest,"cached compiler/header/generated source identity changed: "+path)
    if args.phase=="feasibility":
        obj=OUT/"unit_009A.obj"
        run("compile_smallest_actual_unit",[args.compiler,"-std=c++20","-O1","-I",generated,"-isystem",F/"runtime/include","-c",unit,"-o",obj])
        symbols=run("smallest_actual_unit_undefined",[args.compiler.parent/"llvm-nm.exe","-u","-C",obj])
        write(OUT/"FEASIBILITY.json",json.dumps({"status":"ACTUAL_UNCHANGED_UNIT_COMPILES","unit":{"path":str(unit),"sha256":sha(unit)},"object":{"path":str(obj),"sha256":sha(obj)},"undefined_symbols":symbols,"commands":commands},indent=2)+"\n")
        raise SystemExit(0)
    selected=[0x00369390] if args.phase=="smallest" else [
        0x00102418,0x00102b68,0x00102b78,0x00102be0,0x00102e10,
        0x00138010,0x00138050,0x00138080,0x001380c0,
        0x0042c010,0x0042c030,0x0042c040,0x0042c060,0x0042c070,
        0x0042c080,0x0042c1b0,0x0042c1d0,0x0042c220,0x0042c270,0x00369390]
    dispatch=(G/"e2_dispatch.inc").read_text();table=(generated/"table.cpp").read_text()
    rows={int(m.group(1),16):m for m in re.finditer(r'^    \{0x([0-9a-f]+)u, "(fn_[0-9a-f]+)", (\d+)u, (\d+)u, (\d+), &invoke_(\d+),.*$',dispatch,re.M)}
    units=[(int(a,16),int(size),name)for a,size,name in re.findall(r'\{0x([0-9A-F]+)u, (\d+)u, &(unit_[0-9A-F]+),',table)]
    structural=[]
    if args.phase=="eligible":
        # Decode-only candidate inventory runs no AOT body and no instruction
        # VM. It uses the existing ELF reader and original r5900 decoder.
        metadata=OUT/"metadata";metadata.mkdir()
        write(metadata/"e2_dispatch.inc",'static const E2Entry kE2Entries[] = {{0,"unused",0,0,0,nullptr,{}}};\n')
        harness=(author/"compare_reference.cpp").read_text()
        cfg=harness[harness.index("void log_original_control_flow("):harness.index("int refusal_controls()")]
        metadata_code='#define main retained_e2_original_main\n#include "'+(F/"tests/test_native_typed_v2_e2.cpp").as_posix()+'"\n#undef main\n#include <stdexcept>\n'+cfg+'\nint main(int argc,char**argv){if(argc!=3)return 2;const auto elf=read_file(argv[1]);const auto segs=parse_elf(elf);std::ifstream input(argv[2]);std::uint32_t address;while(input>>std::hex>>address){try{E2Entry e{};e.entry=address;log_original_control_flow(e,elf,segs);std::printf("ELIGIBLE %08x\\n",address);}catch(const std::exception&e){std::printf("REFUSED_CFG %08x %s\\n",address,e.what());}}}\n'
        write(metadata/"metadata.cpp",metadata_code);candidates=[]
        for address,row in sorted(rows.items()):
            reason=None
            widths=[int(value)for value in re.findall(r'(\d+)u',row[0].split('&invoke_')[1].split('{',1)[1])]
            if row[3]!="0":reason="unproved_RefVm_stack_backing"
            elif int(row[5])>=4:reason="unproved_pointer_return_contract"
            elif sum((max(512,widths[k])+15)&~15 for k in range(8)if int(row[4])&(1<<k))>16384:reason="unproved_actual_reference_SPR_capacity"
            structural.append({"address":f"{address:08x}","status":"candidate"if reason is None else "refused","reason":reason})
            if reason is None:candidates.append(address)
        write(metadata/"entries.txt","".join(f"{a:08x}\n"for a in candidates))
        meta_exe=metadata/"metadata.exe"
        run("compile_structural_metadata",[args.compiler,"-std=c++20","-O1","-static","-DE2_NO_MEMSPAN=1","-I",metadata,"-I",G,"-I",F/"recomp","-isystem",F/"runtime/include",metadata/"metadata.cpp",F/"recomp/r5900.cpp","-o",meta_exe])
        meta_result=run("structural_metadata",[meta_exe,F.parents[2]/"research/inputs/SLUS_214.10",metadata/"entries.txt"])
        cfg_allowed={int(a,16)for a in re.findall(r'^ELIGIBLE ([0-9a-f]{8})$',meta_result,re.M)}
        cfg_refused={int(a,16):reason for a,reason in re.findall(r'^REFUSED_CFG ([0-9a-f]{8}) (.*)$',meta_result,re.M)}
        helper_ops={"Cfc1","Ctc1","Cfc2","Ctc2","Mfc0","Mtc0","Syscall","Break","Ei","Di","Eret"}
        by_function={}
        for address,pc,word,opcode in re.findall(r'^SOURCE ([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8}) ([A-Za-z0-9]+)$',meta_result,re.M):by_function.setdefault(int(address,16),set()).add(opcode)
        for item in structural:
            address=int(item["address"],16)
            if item["status"]!="candidate":continue
            if address in cfg_refused:item.update(status="refused",reason=cfg_refused[address])
            elif address not in cfg_allowed:item.update(status="refused",reason="missing_source_CFG_inventory")
            elif by_function.get(address,set())&helper_ops:item.update(status="refused",reason="unbound_actual_reference_helper_opcode:"+",".join(sorted(by_function[address]&helper_ops)))
            else:item.update(status="eligible",reason=None)
        selected=[int(item["address"],16)for item in structural if item["status"]=="eligible"]
        write(OUT/"STRUCTURAL_ELIGIBILITY.json",json.dumps({"total_strict_E2_entries":len(rows),"eligible":len(selected),"refused":len(rows)-len(selected),"functions":structural},indent=2)+"\n")
    selected_units={};inventory=[];pieces=[]
    for address in selected:
        need(address in rows,f"entry not currently strict-emitted: {address:08x}");row=rows[address]
        need(row[3]=="0","actual RefVm stack backing has no proved reference mapping")
        index=row[6];start=dispatch.index("static E2Result invoke_"+index+"(")
        end=re.search(r"\n(?:static E2Result |(?:static )?const E2Entry\s+kE2Entries\[)",dispatch[start+1:])
        need(end is not None,"generated adapter has no following wrapper/table boundary")
        pieces.append(dispatch[start:start+1+end.start()])
        matches=[(base,size,name)for base,size,name in units if base<=address<base+size];need(len(matches)==1,"ambiguous exact unit map")
        base,size,name=matches[0];path=generated/(name+".cpp");code=path.read_text()
        entry_array=re.search(r'const std::uint16_t entries_[0-9A-F]+\[\d+\] = \{(.*?)\};',code,re.S)
        need(entry_array is not None,"entry array absent");entries=[int(n)for n in re.findall(r'\d+',entry_array[1])]
        label_index=entries[(address-base)//4];need(label_index!=0,"entry map contains zero")
        need(re.search(r'case '+str(label_index)+r'u: goto L_'+f"{address:08X}"+r';',code),"entry map does not reach exact generated label")
        selected_units[name]=(base,size,path)
        inventory.append({"address":f"{address:08x}","unit":name,"unit_path":str(path),"unit_sha256":sha(path),
            "unit_base":f"{base:08x}","entry_index":label_index,"exact_label":f"L_{address:08X}",
            "entry_row":row[0],"frame_size":0,"mem_mask":int(row[4]),"return_kind":int(row[5]),"adapter_sha256":hashlib.sha256(pieces[-1].encode()).hexdigest()})
    if args.phase=="eligible":
        # A real function may continue across a unit boundary. Compile every
        # known source-CFG unit, rather than supply a successful call substitute.
        for address,pc in re.findall(r'^SOURCE ([0-9a-f]{8}) ([0-9a-f]{8}) ',meta_result,re.M):
            if int(address,16)not in selected:continue
            matches=[(base,size,name)for base,size,name in units if base<=int(pc,16)<base+size]
            need(len(matches)==1,"source CFG continuation has no unique actual unit")
            base,size,name=matches[0];selected_units[name]=(base,size,generated/(name+".cpp"))
    write(OUT/"e2_dispatch.inc","\n".join(pieces)+"\nstatic const E2Entry kE2Entries[] = {\n"+"\n".join(rows[a][0]for a in selected)+"\n};\n")
    unit_include="inline void run_original_unit(ps2::Cpu& c,std::uint32_t pc) {\n"
    for name,(base,size,path)in selected_units.items():
        unit_include+=f" if(pc>=0x{base:08x}u && pc<0x{base+size:08x}u) {{gen::{name}(c,gen::entries_{name[5:]}[(pc-0x{base:08x}u)/4u],0);return;}}\n"
    unit_include+=' throw std::runtime_error("unbound_actual_reference_unit");\n}\n'
    write(OUT/"selected_units.inc",unit_include)
    objects=[];undefined=""
    reused=[]
    for name,(base,size,path)in selected_units.items():
        obj=OUT/(name+".obj")
        cached=args.reuse_objects/(name+".obj")if args.reuse_objects else None
        if cached and cached.is_file():
            need(cache_proof["artifacts"].get(str(cached))==sha(cached),"cached unit object changed")
            need(cache_proof["inputs"].get(str(path))==sha(path),"cached original unit source changed")
            shutil.copyfile(cached,obj);reused.append({"object":str(cached),"object_sha256":sha(cached),"source":str(path),"source_sha256":sha(path),"compiler_sha256":sha(args.compiler),"prior_attempt":"unchanged original unit compiled successfully; prior overall link result remains separately recorded"})
        else:run("compile_"+name,[args.compiler,"-std=c++20","-O1","-I",generated,"-isystem",F/"runtime/include","-c",path,"-o",obj])
        objects.append(obj)
        undefined+=run("undefined_"+name,[args.compiler.parent/"llvm-nm.exe","-u","-C",obj])
    unresolved=sorted(set(re.findall(r'U gen::(unit_[0-9A-F]+)\(',undefined))-set(selected_units))
    write(OUT/"unknown_units.inc","namespace gen {\n"+"".join(f'void {name}(ps2::Cpu&,std::uint32_t,std::uint32_t){{missing("{name}");}}\n'for name in unresolved)+"}\n")
    portable=author;harness=(portable/"compare_reference.cpp").read_text()
    write(OUT/"compare_reference.cpp",harness.replace("CURRENT_E2_TEST_SOURCE",(F/"tests/test_native_typed_v2_e2.cpp").as_posix()))
    shutil.copyfile(portable/"reference_refusals.cpp",OUT/"reference_refusals.cpp")
    # Keep each production native body byte-for-byte, with its generated local
    # helpers. The full native object also contains unrelated Session functions
    # whose undefined symbols COFF linking resolves before section collection.
    native_text=(G/"native_typed_retail_v2.cpp").read_bytes().decode("utf-8")
    need(native_text.isascii(),"native body byte offsets require ASCII source")
    definitions={};first=None
    for match in re.finditer(r'^[^\r\n]*\b(fn_[0-9a-f]{8}(?:_native_view)?)\([^\r\n]*\) \{\r?$',native_text,re.M):
        if first is None:first=match.start()
        start=match.start();pos=native_text.index("{",start);depth=0;quoted=False;escape=False
        for end in range(pos,len(native_text)):
            char=native_text[end]
            if quoted:
                if escape:escape=False
                elif char=="\\":escape=True
                elif char=='"':quoted=False
                continue
            if char=='"':quoted=True
            elif char=="{":depth+=1
            elif char=="}":
                depth-=1
                if depth==0:break
        need(depth==0,"native body extraction unbalanced")
        definitions[match[1]]=(start,end+1,native_text[start:end+1])
    wanted={"fn_"+f"{a:08x}"for a in selected};done=set()
    while wanted-done:
        for name in sorted(wanted-done):
            need(name in definitions,"native exact definition unavailable: "+name)
            wanted.update(re.findall(r'\b(fn_[0-9a-f]{8}(?:_native_view)?)\(',definitions[name][2]));done.add(name)
    native_bodies=[{"name":name,"begin_byte":definitions[name][0],"end_byte_exclusive":definitions[name][1],"sha256":hashlib.sha256(definitions[name][2].encode()).hexdigest()}for name in sorted(wanted)]
    selected_native=OUT/"actual_native_owner.cpp"
    write(selected_native,native_text[:first]+"\n\n".join(definitions[name][2]for name in sorted(wanted))+"\n} // namespace mka::retail::generated_v2\n")
    write(OUT/"NATIVE_BODY_EXTRACTION.json",json.dumps({"source":str(G/"native_typed_retail_v2.cpp"),"source_sha256":sha(G/"native_typed_retail_v2.cpp"),"bodies":native_bodies},indent=2)+"\n")
    native_obj=OUT/"actual_native_owner.obj"
    run("compile_actual_native_owner",[args.compiler,"-std=c++20","-O1","-ffunction-sections","-fdata-sections","-I",G,"-isystem",F/"runtime/include","-c",selected_native,"-o",native_obj])
    exe=OUT/"independent_reference.exe"
    run("link_actual_reference",[args.compiler,"-std=c++20","-O1","-static","-ffunction-sections","-fdata-sections","-Wl,--gc-sections","-DE2_NO_MEMSPAN=1",
        "-I",OUT,"-I",G,"-I",generated,"-I",F/"recomp","-isystem",F/"runtime/include",OUT/"compare_reference.cpp",OUT/"reference_refusals.cpp",F/"recomp/r5900.cpp",*objects,native_obj,"-o",exe])
    elf=F.parents[2]/"research/inputs/SLUS_214.10"
    # Keep a mismatching run as measured failure; never change expectations.
    result=run("compare_actual_reference",[exe,elf],expected=0 if args.phase!="eligible"else None)
    negatives=run("reference_refusal_controls",[exe,"--refusal-controls"])
    source_rows=re.findall(r'^SOURCE ([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8}) ([A-Za-z0-9]+)$',result,re.M)
    unit_texts={name:path.read_text()for name,(base,size,path)in selected_units.items()}
    for function in inventory:
        words=[{"pc":pc,"word":word,"opcode":opcode}for address,pc,word,opcode in source_rows if address==function["address"]]
        need(words,"original word provenance missing");opcodes=sorted({item["opcode"]for item in words})
        for word in words:
            matches=[(base,size,name)for base,size,name in units if base<=int(word["pc"],16)<base+size]
            need(len(matches)==1,"original word has no unique source unit")
            path=generated/(matches[0][2]+".cpp");body=unit_texts[matches[0][2]]
            need("L_"+word["pc"].upper()+":"in body,"original CFG word has no actual AOT label")
            word["aot_unit"]=matches[0][2]
        function["original_words"]=words;function["original_words_sha256"]=hashlib.sha256("".join(word["pc"]+word["word"]for word in words).encode()).hexdigest()
        function["opcodes"]=opcodes
    inputs=[portable/"run_independent_reference.py",portable/"compare_reference.cpp",portable/"reference_refusals.cpp",F/"tests/test_native_typed_v2_e2.cpp",F/"recomp/r5900.cpp",F/"recomp/r5900.hpp",G/"e2_dispatch.inc",G/"native_typed_retail_v2.cpp",G/"native_typed_retail_v2.hpp",generated/"table.cpp",generated/"units.hpp",elf,args.compiler]
    inputs+=[value[2]for value in selected_units.values()]+list((F/"runtime/include/ps2").glob("*.hpp"))
    for path,digest in initial_pins.items():need(sha(path)==digest,"consumed input changed during comparison; rebuild required: "+path)
    summary=re.search(r'SUMMARY functions=(\d+) cases=(\d+) aot_vm_mismatches=(\d+) native_vm_mismatches=(\d+) refusals=(\d+)',result)
    need(summary is not None,"comparison summary unavailable")
    complete=all(int(summary[index])==0 for index in (3,4,5))
    receipt={"schema":"mkar.actual-generated-aot-refvm-native/v1","status":"PASS_CONSTRUCTED_ACTUAL_AOT_VM_NATIVE"if complete else "MEASURED_FAILURES_PRESERVED",
        "selected_functions":len(selected),"constructed_cases":len(selected)*16,"credit_delta":0,"functions":inventory,
        "scope":"Unchanged real eerecomp unit bodies vs unchanged current RefVm; actual typed native owners compared separately on identical constructed scalar/field inputs.",
        "memory_binding":"Real memory.hpp inline SPR fast path at0x70000000; unchanged RefVm spans[6] at the same address. Declared per-argument extents (at least512bytes) are packed to disjoint16byte-aligned offsets within the actual reference SPR. This is a test-reference capacity prerequisite, never a native capacity limit.",
        "comparison":"All32low64GPRs,all32FPRbitpatterns,HI/LOpairs,FPUcondition,entire16KiBSPR,andreturnPC vsVM; actual native return and declared field effects vsVM.",
        "refusals":"Every unbound external runtime helper or outbound unlinked generated unit throws by name. No successful substitute services.",
        "limits":["Constructed-only; no captures or retail caller authentication.","RefVm stack mapping is unproved against actual memory helpers: frame_size0 only.","No native admission credit, EE-live path, whole-game closure or AOT closure work.","Native input adapters are existing generated constructed-test adapters; distinct owner inputs do not prove real alias ownership."],
        "incoming_register_scope":"Adapter storage and dispatch use uint64_t. This independent comparison deliberately supplies only sign-extended32bit patterns to both explicitu32 and inferredu64 scalar arguments. Arbitrary low64bit u64 inputs and upper64lanes of128bitGPRs are unverified by this receipt; true64 E2 has a separate measured corpus.",
        "shared_helper_limit":"Original AOT and RefVm both use the real ps2/fpu.hpp numerical policy. This comparison validates execution/dataflow, not independent physical-EE arithmetic fidelity.",
        "structural_eligibility":structural,"reused_original_unit_objects":reused,"summary":{"functions":int(summary[1]),"cases_completed":int(summary[2]),"aot_vm_mismatches":int(summary[3]),"native_vm_mismatches":int(summary[4]),"refusals":int(summary[5])},
        "native_body_extraction":native_bodies,"refusal_controls":negatives,"result":result,"commands":commands,"inputs":{str(p):sha(p)for p in inputs},"artifacts":{str(p):sha(p)for p in OUT.iterdir()if p.is_file()and p.suffix in(".exe",".obj",".cpp",".inc")}}
    write(OUT/"COMPARISON.json",json.dumps(receipt,indent=2)+"\n")
    if not complete:raise SystemExit(1)
except Exception:
    write(OUT/"FAILED.json",json.dumps({"commands":commands},indent=2)+"\n");raise
