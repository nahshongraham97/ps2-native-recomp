"""One source-pinned, silent headless diagnostic capture in a fresh D run capsule.

No producer compilation, translation repair, existing-cache alteration, original
card/save writes, or native-credit decision is performed by this collector.
"""
from __future__ import annotations
import argparse,copy,ctypes,json,os,re,shutil,subprocess,sys,time,uuid
from ctypes import wintypes as W
from pathlib import Path
sys.dont_write_bytecode=True
import authenticated_reference as auth

RESERVE=12*1024**3
K=ctypes.WinDLL("kernel32",use_last_error=True)
K.CreateToolhelp32Snapshot.argtypes=[W.DWORD,W.DWORD];K.CreateToolhelp32Snapshot.restype=W.HANDLE
K.CloseHandle.argtypes=[W.HANDLE];K.CloseHandle.restype=W.BOOL
K.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,ctypes.POINTER(W.DWORD)];K.QueryFullProcessImageNameW.restype=W.BOOL
K.GetProcessId.argtypes=[W.HANDLE];K.GetProcessId.restype=W.DWORD
K.SetProcessAffinityMask.argtypes=[W.HANDLE,ctypes.c_size_t];K.SetProcessAffinityMask.restype=W.BOOL
K.GetProcessTimes.argtypes=[W.HANDLE,ctypes.POINTER(W.FILETIME),ctypes.POINTER(W.FILETIME),ctypes.POINTER(W.FILETIME),ctypes.POINTER(W.FILETIME)];K.GetProcessTimes.restype=W.BOOL
K.CreateFileW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,ctypes.c_void_p,W.DWORD,W.DWORD,W.HANDLE];K.CreateFileW.restype=W.HANDLE
K.GetCurrentProcess.restype=W.HANDLE
K.ReadProcessMemory.argtypes=[W.HANDLE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)];K.ReadProcessMemory.restype=W.BOOL
class UnicodeString(ctypes.Structure):
    _fields_=[("length",W.USHORT),("maximum",W.USHORT),("buffer",ctypes.c_void_p)]
class ProcessParametersPrefix(ctypes.Structure):
    _fields_=[("reserved1",W.BYTE*16),("reserved2",ctypes.c_void_p*10),("image",UnicodeString),("command",UnicodeString)]
class PebPrefix(ctypes.Structure):
    _fields_=[("reserved1",W.BYTE*2),("debugged",W.BYTE),("reserved2",W.BYTE),("reserved3",ctypes.c_void_p*2),("loader",ctypes.c_void_p),("parameters",ctypes.c_void_p)]
class BasicProcessInformation(ctypes.Structure):
    _fields_=[("status",W.LONG),("peb",ctypes.c_void_p),("affinity",ctypes.c_size_t),("priority",W.LONG),("pid",ctypes.c_size_t),("parent",ctypes.c_size_t)]
def read_process_object(handle,address,kind):
    auth.need(bool(address),"LIVE_PROCESS_METADATA_NULL_POINTER");value=kind();read=ctypes.c_size_t()
    auth.need(K.ReadProcessMemory(handle,address,ctypes.byref(value),ctypes.sizeof(value),ctypes.byref(read))and read.value==ctypes.sizeof(value),"LIVE_PROCESS_METADATA_READ_FAILED");return value
def native_command_line(handle,expected_pid):
    # Public prefix layouts are reproduced from the installed Windows SDK's
    # winternl.h, not guessed numeric PEB/parameter offsets.
    query=ctypes.WinDLL("ntdll").NtQueryInformationProcess
    query.argtypes=[W.HANDLE,W.ULONG,ctypes.c_void_p,W.ULONG,ctypes.POINTER(W.ULONG)];query.restype=W.LONG
    basic=BasicProcessInformation();returned=W.ULONG()
    auth.need(query(handle,0,ctypes.byref(basic),ctypes.sizeof(basic),ctypes.byref(returned))==0,"LIVE_BASIC_PROCESS_QUERY_FAILED")
    auth.need(basic.pid==expected_pid,"LIVE_BASIC_PROCESS_PID_MISMATCH")
    peb=read_process_object(handle,basic.peb,PebPrefix);parameters=read_process_object(handle,peb.parameters,ProcessParametersPrefix)
    value=parameters.command;auth.need(0<value.length<=value.maximum<=65534 and value.length%2==0,"LIVE_COMMAND_LINE_BOUNDS")
    raw=(W.BYTE*value.length)();read=ctypes.c_size_t()
    auth.need(K.ReadProcessMemory(handle,value.buffer,raw,value.length,ctypes.byref(read))and read.value==value.length,"LIVE_COMMAND_LINE_READ_FAILED")
    return bytes(raw).decode("utf-16-le")
class ProcessEntry(ctypes.Structure):
    _fields_=[("size",W.DWORD),("usage",W.DWORD),("pid",W.DWORD),("heap",ctypes.c_size_t),("module",W.DWORD),("threads",W.DWORD),("parent",W.DWORD),("priority",W.LONG),("flags",W.DWORD),("name",W.WCHAR*260)]
K.Process32FirstW.argtypes=[W.HANDLE,ctypes.POINTER(ProcessEntry)];K.Process32FirstW.restype=W.BOOL
K.Process32NextW.argtypes=[W.HANDLE,ctypes.POINTER(ProcessEntry)];K.Process32NextW.restype=W.BOOL
def games(exclude=None):
    handle=K.CreateToolhelp32Snapshot(2,0);auth.need(handle!=ctypes.c_void_p(-1).value,"PROCESS_CENSUS_UNAVAILABLE")
    row=ProcessEntry();row.size=ctypes.sizeof(row);result=[]
    try:
        more=K.Process32FirstW(handle,ctypes.byref(row))
        while more:
            if row.name.lower()=="ps2run.exe"and row.pid!=exclude:result.append({"pid":row.pid,"parent_pid":row.parent,"name":row.name})
            more=K.Process32NextW(handle,ctypes.byref(row))
    finally:K.CloseHandle(handle)
    return result
def dump(path,value):
    with path.open("x",encoding="utf-8",newline="\n")as stream:json.dump(value,stream,indent=2);stream.write("\n")
def pin(path):return {"path":str(path),"sha256":auth.sha(path)}
def reserve(path,extra=0):auth.need(shutil.disk_usage(path).free>=RESERVE+extra,"D_12_GIB_RESERVE_REQUIRED")
def process_identity(process,expected_image,environment):
    handle=W.HANDLE(int(process._handle));size=W.DWORD(32768);buffer=ctypes.create_unicode_buffer(size.value)
    auth.need(K.QueryFullProcessImageNameW(handle,0,buffer,ctypes.byref(size)),"LIVE_IMAGE_QUERY_FAILED")
    times=[W.FILETIME()for _ in range(4)];auth.need(K.GetProcessTimes(handle,*[ctypes.byref(item)for item in times]),"LIVE_CREATION_QUERY_FAILED")
    creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
    actual_pid=K.GetProcessId(handle);auth.need(actual_pid==process.pid,"LIVE_PID_HANDLE_MISMATCH")
    command=f"Get-CimInstance Win32_Process -Filter 'ProcessId = {actual_pid}' | Select-Object ProcessId,ExecutablePath,CommandLine,CreationDate | ConvertTo-Json -Compress"
    ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    observed=subprocess.run([str(ps),"-NoProfile","-NonInteractive","-WindowStyle","Hidden","-Command",command],capture_output=True,text=True,env=environment,creationflags=subprocess.CREATE_NO_WINDOW,timeout=20)
    auth.need(observed.returncode==0 and observed.stdout.strip(),"LIVE_COMMAND_LINE_QUERY_FAILED")
    cim=json.loads(observed.stdout);auth.need(cim["ProcessId"]==actual_pid,"LIVE_CIM_PID_MISMATCH")
    auth.need(Path(buffer.value).resolve()==expected_image.resolve(),"LIVE_IMAGE_PATH_MISMATCH")
    if cim.get("ExecutablePath"):auth.need(Path(cim["ExecutablePath"]).resolve()==expected_image.resolve(),"LIVE_CIM_IMAGE_PATH_MISMATCH")
    command_line=native_command_line(handle,actual_pid)
    if cim.get("CommandLine"):auth.need(cim["CommandLine"]==command_line,"LIVE_CIM_COMMAND_LINE_MISMATCH")
    return {"pid":actual_pid,"creation_filetime":creation,"image_path":buffer.value,"image_sha256":auth.sha(expected_image),"command_line":command_line,"cim_creation_date":cim["CreationDate"],"cim_image_path":cim.get("ExecutablePath"),"metadata_method":"QueryFullProcessImageName/GetProcessId/GetProcessTimes plus SDK-defined NtQueryInformationProcess basic-info/PEB process-parameter prefix"}
def lock_input(path):
    handle=K.CreateFileW(str(path),0x80000000,1,None,3,0,None)
    auth.need(handle!=ctypes.c_void_p(-1).value,"INPUT_READ_LOCK_FAILED:"+str(path));return handle
def sidecar_header(path):
    text=path.read_text();auth.need(text.startswith("ps2-inputs 1\n"),"SIDECAR_FORMAT")
    start=re.search(r'^start state (\S+) frame (\d+)\s*$',text,re.M);end=re.search(r'^e (\d+)\s*$',text,re.M)
    auth.need(start and end and int(end[1])>int(start[2]),"SIDECAR_STATE_BOUNDS")
    auth.need(re.search(r'^card none\s*$',text,re.M),"SIDECAR_REQUIRES_UNPROVED_CARD_RECIPE")
    return {"state":start[1],"begin":int(start[2]),"end":int(end[1]),"sha256":auth.sha(path),"card":"none"}
def negative_controls(capsule_path,root):
    positive=json.loads(capsule_path.read_text());tests=[];folder=root/"origin-negative-controls";folder.mkdir()
    def reject(name,changed,expected):
        path=folder/(name+".json");dump(path,changed)
        try:auth.verify_capsule(path)
        except ValueError as error:
            auth.need(expected in str(error),"NEGATIVE_WRONG_REFUSAL:"+name+":"+str(error));tests.append({"name":name,"refusal":str(error)});return
        raise ValueError("NEGATIVE_WAS_ACCEPTED:"+name)
    changed=copy.deepcopy(positive);changed["captures"][0]["path"]=str(root.parent/"stale-output.bin");reject("outside_run_path",changed,"ORIGIN_PATH_OUTSIDE_RUN_ROOT")
    original_live=json.loads(Path(positive["live_process"]["path"]).read_text())
    changed_live=copy.deepcopy(original_live);changed_live["process"]["pid"]+=1;path=folder/"changed_pid_live.json";dump(path,changed_live)
    changed=copy.deepcopy(positive);changed["live_process"]=pin(path);reject("pid_reuse",changed,"ORIGIN_PID_MISMATCH")
    changed_live=copy.deepcopy(original_live);changed_live["process"]["creation_filetime"]+=1;path=folder/"changed_creation_live.json";dump(path,changed_live)
    changed=copy.deepcopy(positive);changed["live_process"]=pin(path);reject("pid_creation_reuse",changed,"ORIGIN_PID_CREATION_MISMATCH")
    changed_live=copy.deepcopy(original_live);changed_live["process"]["image_sha256"]="0"*64;path=folder/"stale_producer_live.json";dump(path,changed_live)
    changed=copy.deepcopy(positive);changed["live_process"]=pin(path);reject("stale_producer",changed,"ORIGIN_STALE_PRODUCER")
    prepared=json.loads(Path(positive["prepared"]["path"]).read_text());prepared["output_preexisting_entries"]=["cap_001a7510_0000.bin"]
    path=folder/"reused_output_prepared.json";dump(path,prepared);changed=copy.deepcopy(positive);changed["prepared"]=pin(path);reject("output_reuse",changed,"ORIGIN_OUTPUT_REUSE")
    changed=copy.deepcopy(positive);changed["captures"][0]["created_ns"]=1;reject("stale_output_time",changed,"ORIGIN_OUTPUT_CREATION_INTERVAL")
    return tests

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("fork","original-manifest","states-dir","program","disc","out"):ap.add_argument("--"+key,type=Path,required=True)
    ap.add_argument("--sidecar",required=True);ap.add_argument("--frame-budget",type=int,default=3);ap.add_argument("--wall-seconds",type=int,default=90)
    args=ap.parse_args();F=args.fork.resolve();root=args.out.resolve();auth.need(root.drive.lower()=="d:","OUTPUT_NOT_D")
    auth.need(K.SetProcessAffinityMask(K.GetCurrentProcess(),128),"COLLECTOR_AFFINITY_128_FAILED")
    auth.need(not root.exists(),"OUTPUT_REUSE");root.mkdir(parents=True);reserve(root)
    process=None;locks=[];run_id=str(uuid.uuid4());copied=[]
    try:
        before=games();auth.need(not before,"EXISTING_PS2RUN_PROCESS_NO_NEW_RUN")
        record_path=F/"research/runs/phase7_capture_hashes.json";auth.need(auth.sha(record_path)==auth.PUBLISHED_SHA,"PUBLISHED_PRODUCER_RECORD_CHANGED")
        record=json.loads(record_path.read_text())["correction_phase_20261126"]
        source=F/"b/phase7-capture-src";producer=F/record["producer_binary"]["path"]
        auth.need(auth.sha(producer)==auth.PRODUCER_SHA,"PRODUCER_BINARY_IDENTITY")
        auth.need(auth.sha(args.original_manifest)==auth.ORIGINAL_MANIFEST_SHA,"ORIGINAL_INPUT_MANIFEST_IDENTITY")
        manifest=json.loads(args.original_manifest.read_text());sidecar=args.states_dir/args.sidecar;meta=sidecar_header(sidecar);state=args.states_dir/meta["state"]
        for item in (state,sidecar):
            expected=manifest["games/mkarmageddon/disc/states/"+item.name]
            auth.need(item.stat().st_size==expected["size"]and auth.sha(item)==expected["sha256"],"PROTECTED_STATE_OR_SIDECAR_IDENTITY")
        needed=[("producer",producer,Path("producer/ps2run.exe")),("program",args.program,Path("program/SLUS_214.10")),("disc",args.disc,Path("content/disc.iso")),("state",state,Path("inputs")/state.name),("sidecar",sidecar,Path("inputs")/sidecar.name)]
        needed += [("dependency:"+name,producer.parent/name,Path("producer")/name)for name in ("SDL2.dll","dxcompiler.dll","dxil.dll")]
        for item in record["producer_sources"]:
            path=source/item["path"];auth.need(auth.sha(path)==item["instrumented_sha256"],"INSTRUMENTED_PRODUCER_SOURCE_IDENTITY")
            needed.append(("instrumented_source:"+item["path"],path,Path("producer-source")/item["path"]))
        for name in ("host/main.cpp","host/window.cpp","runtime/src/quick_keys.inc","runtime/src/iop/spu2.cpp","runtime/src/iop/sio2.cpp","runtime/src/iop/io.cpp","runtime/include/ps2/cpu.hpp","runtime/include/ps2/state.hpp","runtime/src/system.cpp","runtime/src/gs/gs.cpp"):
            needed.append(("source_contract:"+name,source/name,Path("producer-source")/name))
        needed.append(("entry_map",F/"build/generated-aot/phase4-all/unit_0029.cpp",Path("producer-source/unit_0029.cpp")))
        needed.append(("collector_windows_metadata_ABI",Path(r"C:\Program Files (x86)\Windows Kits\10\Include\10.0.26100.0\um\winternl.h"),Path("collector-source/windows-sdk-winternl.h")))
        reserve(root,sum(path.stat().st_size for role,path,destination in needed))
        for role,path,relative in needed:
            reserve(root,path.stat().st_size);destination=root/relative;destination.parent.mkdir(parents=True,exist_ok=True)
            print("COPY "+role,flush=True);digest=auth.sha(path);shutil.copyfile(path,destination);auth.need(auth.sha(destination)==digest,"PRIVATE_COPY_HASH_MISMATCH")
            copied.append({"role":role,"original_path":str(path.resolve()),"private_path":str(destination),"sha256":digest,"bytes":destination.stat().st_size})
        published=root/"published-producer-record.json";shutil.copyfile(record_path,published)
        original_manifest=root/"original-input-manifest.json";shutil.copyfile(args.original_manifest,original_manifest)
        code=root/"collector-source";code.mkdir(exist_ok=True)
        for name in (Path(__file__).name,"authenticated_reference.py"):shutil.copyfile(Path(__file__).parent/name,code/name)
        entry_text=(root/"producer-source/unit_0029.cpp").read_text();auth.need(re.search(r'case 265u: goto L_001A7510;',entry_text),"TARGET_ENTRY_MAP_MISMATCH")
        by_role={item["role"]:item for item in copied};producer_copy=Path(by_role["producer"]["private_path"])
        case=root/"case";case.mkdir();captures=case/"captures";captures.mkdir();temporary=root/"temp";temporary.mkdir()
        requested=min(meta["end"]+1,meta["begin"]+args.frame_budget)
        auth.need(0<args.frame_budget<=30 and 0<args.wall_seconds<=300,"BOUNDED_RUN_LIMIT_REQUIRED")
        environment={key:value for key,value in os.environ.items()if not key.startswith(("PS2_","MKA_","SDL_","WGPU_"))}
        environment.update(TEMP=str(temporary),TMP=str(temporary),TMPDIR=str(temporary),PYTHONDONTWRITEBYTECODE="1",PS2_CAPTURE_COUNT="1",PS2_CAPTURE_MAX="1",PS2_CAPTURE_TARGETS="29:265:001a7510",PS2_CAPTURE_REQUIRE_RETURN="1",PS2_CAPTURE_DIR=str(captures),PS2_RECORD="0",PS2_EE_LIVE="0",PS2_VU_LIVE="0",PS2_THREADS="0",PS2_GS="off")
        argv=[str(producer_copy),by_role["program"]["private_path"],"--disc",by_role["disc"]["private_path"],"--load-state",by_role["state"]["private_path"],"--replay",by_role["sidecar"]["private_path"],"--replay-continue","--frames",str(requested),"--quick-dir",str(case/"quick"),"--misses",str(case/"misses.txt"),"--no-record"]
        prepared={"run_id":run_id,"run_root":str(root),"ps2run_before_copy":before,"copied_inputs":copied,"published_record":pin(published),"original_manifest":pin(original_manifest),"sidecar":meta,"requested_last_frame":requested,"argv":argv,"environment":{key:value for key,value in environment.items()if key.startswith(("PS2_","TEMP","TMP","PYTHONDONT"))},"output_preexisting_entries":list(captures.iterdir()),"producer_source_association":"Published correction record binds retained producer binary SHA and six instrumented source hashes; auxiliary headless/audio/serializer sources are separately pinned.","diagnostic_policy":"No window, no audio sink, source PS2_GS off branch, single-thread headless, EE/VU live disabled. Frame request is a bounded subset of the sidecar and is not replay parity."}
        dump(root/"PREPARED.json",prepared)
        for item in copied:locks.append(lock_input(Path(item["private_path"])))
        auth.need(not games(),"EXISTING_PS2RUN_PROCESS_NO_NEW_RUN");reserve(root)
        with (case/"producer.log").open("xb")as log:
            process=subprocess.Popen(argv,cwd=case,env=environment,stdout=log,stderr=subprocess.STDOUT,creationflags=0x08000004)
            auth.need(K.SetProcessAffinityMask(W.HANDLE(int(process._handle)),128),"PROCESS_AFFINITY_128_FAILED")
            identity=process_identity(process,producer_copy,environment);other=games(process.pid);auth.need(not other,"COMPETING_PS2RUN_BEFORE_RESUME")
            live={"run_id":run_id,"owner_child_pid":process.pid,"process":identity,"creation_flags":0x08000004,"affinity_mask":128,"other_ps2run_before_resume":other,"resume_requested_ns":time.time_ns()}
            dump(root/"LIVE_PROCESS.json",live)
            resume=ctypes.WinDLL("ntdll").NtResumeProcess;resume.argtypes=[W.HANDLE];resume.restype=W.LONG
            auth.need(resume(W.HANDLE(int(process._handle)))==0,"SUSPENDED_PROCESS_RESUME_FAILED")
            start=time.monotonic();competing=[];stop_reason=None
            print("START pid="+str(process.pid)+" selector=29:265:001a7510",flush=True)
            while process.poll()is None:
                competing=games(process.pid)
                if competing:stop_reason="COMPETING_USER_PS2RUN_OBSERVED"
                elif shutil.disk_usage(root).free<RESERVE:stop_reason="D_12_GIB_RESERVE"
                elif time.monotonic()-start>args.wall_seconds:stop_reason="OWNED_DIAGNOSTIC_TIMEOUT"
                if stop_reason:process.terminate();process.wait(timeout=15);break
                time.sleep(0.1)
        ended={"run_id":run_id,"pid":process.pid,"creation_filetime":identity["creation_filetime"],"exit_code":process.returncode,"observed_exit_ns":time.time_ns(),"wall_seconds":time.monotonic()-start,"stop_reason":stop_reason,"competing_ps2run_observed":competing}
        dump(root/"PROCESS_EXIT.json",ended)
        for handle in locks:K.CloseHandle(handle)
        locks.clear()
        outputs=[]
        for path in sorted(captures.glob("cap_*.bin")):
            stat=path.stat();outputs.append({"path":str(path),"sha256":auth.sha(path),"bytes":stat.st_size,"created_ns":getattr(stat,"st_birthtime_ns",stat.st_ctime_ns)})
        capsule={"schema":"mkar.authenticated-reference-run/v1","run_id":run_id,"run_root":str(root),"prepared":pin(root/"PREPARED.json"),"live_process":pin(root/"LIVE_PROCESS.json"),"process_exit":pin(root/"PROCESS_EXIT.json"),"captures":outputs,"diagnostic_outputs":[pin(path)for path in sorted(case.rglob("*"))if path.is_file()],"scope":"One fresh actual reference run. Ordinary target return, requested replay extent, observed endpoint and checkpoint parity are separate. No native credit or original61-state-cohort equivalence is asserted."}
        dump(root/"CAPSULE.json",capsule)
        verified=auth.verify_capsule(root/"CAPSULE.json");dump(root/"VERIFIED_ORIGIN.json",verified)
        controls=negative_controls(root/"CAPSULE.json",root);dump(root/"NEGATIVE_ORIGIN_CONTROLS.json",{"status":"PASS","controls":controls})
        print("AUTHENTICATED_CAPTURES "+str(len(verified["verified_captures"])),flush=True);return 0
    except Exception as error:
        if process is not None and process.poll()is None:process.terminate();process.wait(timeout=15)
        for handle in locks:K.CloseHandle(handle)
        dump(root/"FAILED.json",{"run_id":run_id,"status":"NAMED_REFUSAL","reason":str(error),"copied_inputs":copied,"process_pid":process.pid if process else None,"process_exit":process.returncode if process else None,"scope":"No capture or native-admission pass is claimed. Preserved outputs are diagnostic."})
        print("REFUSED "+str(error),flush=True);return 1
if __name__=="__main__":raise SystemExit(main())
