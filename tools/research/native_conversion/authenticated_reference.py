"""Recompute a fresh reference capture's producer/input/process/output joins.

This verifies a trusted collector's local observation capsule. It is not remote
attestation, saved-state equivalence, native admission, or historical provenance.
"""
from __future__ import annotations
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True

PRODUCER_SHA="edb832f791588ae8c8dfd844e04eeae9f1afa2dba7ca6495b993100a5b356ce0"
PUBLISHED_SHA="b2fe00631ad85f3e51e0234e02a1a5b3db259c5a7384ccd0ecf5913e8beacf46"
ORIGINAL_MANIFEST_SHA="52cd712d696a091d8ab0c389c599afbb183b83c27c9ab59b270e149ec925294a"
PROGRAM_SHA="a2d205b4be9d7bb08fa32de56d2b30652fbdf29d7f104adde181f8ad222cff7f"
BODY_SHA="624ddc6f40f31d001aa72a3b386aa2ce2754f08918b32646261f254348ac5906"

def need(value,reason):
    if not value:raise ValueError(reason)
def sha(path):
    digest=hashlib.sha256()
    with Path(path).open("rb")as stream:
        for block in iter(lambda:stream.read(8<<20),b""):digest.update(block)
    return digest.hexdigest()
def inside(path,root):
    path=Path(path).resolve();root=Path(root).resolve()
    need(path.is_relative_to(root),"ORIGIN_PATH_OUTSIDE_RUN_ROOT:"+str(path));return path
def load_pin(pin,root):
    path=inside(pin["path"],root);need(path.is_file(),"ORIGIN_PIN_MISSING:"+str(path))
    need(sha(path)==pin["sha256"],"ORIGIN_PIN_CHANGED:"+str(path));return json.loads(path.read_text())
def elf_bytes(program,va,size):
    raw=Path(program).read_bytes();need(raw[:7]==b"\x7fELF\x01\x01\x01","ORIGIN_ELF_FORMAT")
    phoff=struct.unpack_from("<I",raw,28)[0];ents,num=struct.unpack_from("<HH",raw,42)
    for index in range(num):
        entry=phoff+index*ents;kind,offset,vaddr,paddr,filesz=struct.unpack_from("<IIIII",raw,entry)
        if kind==1 and va>=vaddr and va-vaddr+size<=filesz:return raw[offset+va-vaddr:offset+va-vaddr+size]
    raise ValueError("ORIGIN_ELF_RANGE_UNMAPPED")
def capture_details(path,program):
    raw=Path(path).read_bytes();need(raw[:8]==b"PS2CAP01","ORIGIN_CAPTURE_MAGIC")
    need(hashlib.sha256(raw[:-32]).digest()==raw[-32:],"ORIGIN_CAPTURE_PAYLOAD_SHA")
    pc,entry,frame,cpu_size,ram_size,spr_size=struct.unpack_from("<IIQIII",raw,8)
    need((pc,entry,cpu_size,ram_size,spr_size)==(0x1a7510,265,1456,32<<20,16<<10),"ORIGIN_CAPTURE_TARGET_OR_ABI")
    entry_cpu=raw[36:36+cpu_size];entry_ram_at=36+cpu_size
    exit_cpu_at=36+cpu_size+ram_size+spr_size;exit_cpu=raw[exit_cpu_at:exit_cpu_at+cpu_size]
    count_at=36+2*(cpu_size+ram_size+spr_size);stores=struct.unpack_from("<I",raw,count_at)[0]
    need(len(raw)==count_at+4+stores*8+32,"ORIGIN_CAPTURE_SERIALIZER_EXTENT")
    saved_ra=struct.unpack_from("<I",entry_cpu,31*16)[0];exit_pc=struct.unpack_from("<I",exit_cpu,548)[0]
    need(saved_ra%4==0 and exit_pc==saved_ra,"ORIGIN_CAPTURE_NOT_ORDINARY_RETURN")
    need(entry_cpu[29*16:30*16]==exit_cpu[29*16:30*16],"ORIGIN_CAPTURE_FULL128_SP_NOT_RESTORED")
    original_body=elf_bytes(program,pc,0x68)
    need(hashlib.sha256(original_body).hexdigest()==BODY_SHA,"ORIGIN_ORIGINAL_BODY_IDENTITY")
    need(raw[entry_ram_at+pc:entry_ram_at+pc+0x68]==original_body,"ORIGIN_CAPTURE_BODY_DIFFERS_FROM_ORIGINAL")
    call_pc=saved_ra-8;original_call=elf_bytes(program,call_pc,4)
    need(raw[entry_ram_at+call_pc:entry_ram_at+call_pc+4]==original_call,"ORIGIN_CALLER_WORD_IDENTITY")
    word=struct.unpack("<I",original_call)[0]
    need(word>>26==3 and (((call_pc+4)&0xf0000000)|((word&0x3ffffff)<<2))==pc,"ORIGIN_CALLER_NOT_DIRECT_JAL_TO_TARGET")
    return {"pc":"001a7510","entry":entry,"frame":frame,"saved_ra":f"{saved_ra:08x}","exit_pc":f"{exit_pc:08x}",
        "all128_sp_restored":True,"source_body_sha256":BODY_SHA,"caller_pc":f"{call_pc:08x}","caller_word":f"{word:08x}","store_records":stores}

def verify_capsule(path)->dict:
    capsule_path=Path(path).resolve();capsule=json.loads(capsule_path.read_text())
    need(isinstance(capsule,dict)and all(key in capsule for key in ("schema","run_root","run_id","prepared","live_process","process_exit","captures","diagnostic_outputs")),"ORIGIN_CAPSULE_REQUIRED_FIELDS")
    root=Path(capsule["run_root"]).resolve()
    need(root.drive.lower()=="d:","ORIGIN_RUN_NOT_D");inside(capsule_path,root)
    need(capsule["schema"]=="mkar.authenticated-reference-run/v1","ORIGIN_CAPSULE_SCHEMA")
    prepared=load_pin(capsule["prepared"],root);live=load_pin(capsule["live_process"],root);end=load_pin(capsule["process_exit"],root)
    need(capsule["run_id"]==prepared["run_id"]==live["run_id"]==end["run_id"],"ORIGIN_RUN_ID_MISMATCH")
    published=prepared["published_record"];need(published["sha256"]==PUBLISHED_SHA,"ORIGIN_UNKNOWN_PUBLISHED_RECORD")
    record=load_pin(published,root)["correction_phase_20261126"]
    need(record["producer_binary"]["sha256"]==PRODUCER_SHA,"ORIGIN_PUBLISHED_PRODUCER_MISMATCH")
    expected_sources={row["path"]:row["instrumented_sha256"]for row in record["producer_sources"]}
    pin_outputs=[]
    for pin in prepared["copied_inputs"]:
        private=inside(pin["private_path"],root)
        need(sha(private)==pin["sha256"],"ORIGIN_PRIVATE_INPUT_CHANGED:"+pin["role"])
        need(sha(pin["original_path"])==pin["sha256"],"ORIGIN_ORIGINAL_INPUT_CHANGED:"+pin["role"])
        if pin["role"]=="producer":need(pin["sha256"]==PRODUCER_SHA,"ORIGIN_STALE_PRODUCER")
        if pin["role"].startswith("instrumented_source:"):
            key=pin["role"].split(":",1)[1];need(expected_sources.get(key)==pin["sha256"],"ORIGIN_INSTRUMENTED_SOURCE_MISMATCH")
        pin_outputs.append({"path":str(private),"sha256":pin["sha256"],"role":pin["role"]})
    need(set(expected_sources)=={pin["role"].split(":",1)[1]for pin in prepared["copied_inputs"]if pin["role"].startswith("instrumented_source:")},"ORIGIN_SIX_SOURCE_PINS_INCOMPLETE")
    original_manifest=prepared["original_manifest"];need(original_manifest["sha256"]==ORIGINAL_MANIFEST_SHA,"ORIGIN_ORIGINAL_MANIFEST_IDENTITY")
    expected_inputs=load_pin(original_manifest,root)
    by_role={pin["role"]:pin for pin in prepared["copied_inputs"]}
    need(by_role["program"]["sha256"]==PROGRAM_SHA,"ORIGIN_RETAIL_PROGRAM_IDENTITY")
    for role in ("state","sidecar"):
        pin=by_role[role];key="games/mkarmageddon/disc/states/"+Path(pin["original_path"]).name
        need(expected_inputs[key]["sha256"]==pin["sha256"],"ORIGIN_PROTECTED_INPUT_HASH")
    sidecar_text=Path(by_role["sidecar"]["private_path"]).read_text()
    start=re.search(r'^start state (\S+) frame (\d+)\s*$',sidecar_text,re.M);finish=re.search(r'^e (\d+)\s*$',sidecar_text,re.M)
    need(start and finish and start[1]==Path(by_role["state"]["private_path"]).name,"ORIGIN_PAIRED_STATE_SIDECAR")
    need(prepared["sidecar"]["begin"]==int(start[2])and prepared["sidecar"]["end"]==int(finish[1]),"ORIGIN_SIDECAR_BOUNDS_JOIN")
    producer=by_role["producer"];process=live["process"]
    need(process["pid"]==live["owner_child_pid"]==end["pid"],"ORIGIN_PID_MISMATCH")
    need(process["creation_filetime"]==end["creation_filetime"] and process["creation_filetime"]>0,"ORIGIN_PID_CREATION_MISMATCH")
    created_ns=(process["creation_filetime"]-116444736000000000)*100
    need(created_ns<=live["resume_requested_ns"]<=end["observed_exit_ns"],"ORIGIN_PROCESS_TIME_ORDER")
    need(Path(process["image_path"]).resolve()==Path(producer["private_path"]).resolve(),"ORIGIN_PROCESS_IMAGE_PATH")
    need(process["image_sha256"]==producer["sha256"]==PRODUCER_SHA,"ORIGIN_STALE_PRODUCER")
    need(live["creation_flags"]==0x08000004 and live["affinity_mask"]==128,"ORIGIN_PROCESS_CONTROL_CONTRACT")
    need(process["command_line"]==subprocess.list2cmdline(prepared["argv"]),"ORIGIN_COMMAND_LINE_JOIN")
    need(not live["other_ps2run_before_resume"] and not prepared["ps2run_before_copy"],"ORIGIN_COMPETING_GAME_PROCESS")
    need(not end["competing_ps2run_observed"],"ORIGIN_COMPETING_GAME_DURING_RUN")
    need(prepared["output_preexisting_entries"]==[],"ORIGIN_OUTPUT_REUSE")
    environment=prepared["environment"]
    wanted={"PS2_CAPTURE_COUNT":"1","PS2_CAPTURE_MAX":"1","PS2_CAPTURE_TARGETS":"29:265:001a7510","PS2_CAPTURE_REQUIRE_RETURN":"1","PS2_RECORD":"0","PS2_EE_LIVE":"0","PS2_VU_LIVE":"0","PS2_THREADS":"0","PS2_GS":"off"}
    for key,value in wanted.items():need(environment.get(key)==value,"ORIGIN_UNSAFE_ENVIRONMENT:"+key)
    need({key for key in environment if key.startswith("PS2_")}==set(wanted)|{"PS2_CAPTURE_DIR"},"ORIGIN_UNRECOGNIZED_GAME_ENVIRONMENT")
    need(not any(arg in prepared["argv"]for arg in ("--window","--fullscreen","--record")),"ORIGIN_VISIBLE_OR_RECORDING_ARGUMENT")
    for key in ("--load-state","--replay","--quick-dir","--disc","--misses"):
        need(key in prepared["argv"],"ORIGIN_REQUIRED_ARGUMENT_MISSING:"+key);inside(prepared["argv"][prepared["argv"].index(key)+1],root)
    case=root/"case"
    expected_argv=[producer["private_path"],by_role["program"]["private_path"],"--disc",by_role["disc"]["private_path"],"--load-state",by_role["state"]["private_path"],"--replay",by_role["sidecar"]["private_path"],"--replay-continue","--frames",str(prepared["requested_last_frame"]),"--quick-dir",str(case/"quick"),"--misses",str(case/"misses.txt"),"--no-record"]
    need(prepared["argv"]==expected_argv,"ORIGIN_ARGUMENT_INPUT_JOIN")
    need(prepared["sidecar"]["begin"]<prepared["requested_last_frame"]<=prepared["sidecar"]["begin"]+30,"ORIGIN_BOUNDED_FRAME_REQUEST")
    need(Path(environment["PS2_CAPTURE_DIR"]).resolve()==case/"captures","ORIGIN_CAPTURE_DIRECTORY_JOIN")
    captures=[]
    for output in capsule["diagnostic_outputs"]:
        output_path=inside(output["path"],root);need(sha(output_path)==output["sha256"],"ORIGIN_DIAGNOSTIC_OUTPUT_CHANGED")
    for output in capsule["captures"]:
        capture=inside(output["path"],root);need(sha(capture)==output["sha256"],"ORIGIN_CAPTURE_OUTPUT_CHANGED")
        need(output["created_ns"]>=live["resume_requested_ns"] and output["created_ns"]<=end["observed_exit_ns"],"ORIGIN_OUTPUT_CREATION_INTERVAL")
        stat=capture.stat();need(output["created_ns"]==getattr(stat,"st_birthtime_ns",stat.st_ctime_ns),"ORIGIN_OUTPUT_CREATION_METADATA")
        details=capture_details(capture,by_role["program"]["private_path"])
        need(prepared["sidecar"]["begin"]<=details["frame"]<=prepared["requested_last_frame"],"ORIGIN_CAPTURE_FRAME_OUTSIDE_RUN")
        captures.append({"path":str(capture),"sha256":output["sha256"],"bytes":capture.stat().st_size,**details})
    need(bool(captures),"ORIGIN_NO_AUTHENTICATED_TARGET_CAPTURE")
    observed_path=case/"captures/observed_end.tsv";observed=None
    if observed_path.is_file():
        observed_text=observed_path.read_text().split();need(len(observed_text)==2 and observed_text[0]=="frame_end","ORIGIN_ENDPOINT_FORMAT");observed=int(observed_text[1])
    return {"schema":"mkar.verified-reference-origin/v1","status":"VERIFIED_FRESH_LOCAL_PRODUCER_RUN_OUTPUT_JOIN",
        "run_id":capsule["run_id"],"producer_sha256":PRODUCER_SHA,"verified_captures":captures,"verified_input_pins":pin_outputs,
        "process_identity":process,"capsule_sha256":sha(capsule_path),
        "replay_scope":{"start_frame":prepared["sidecar"]["begin"],"requested_last_frame":prepared["requested_last_frame"],"observed_end_frame":observed,"sidecar_end_frame":prepared["sidecar"]["end"],"producer_exit_code":end["exit_code"],"full_sidecar_completed":observed is not None and observed>=prepared["sidecar"]["end"],"checkpoint_parity":"NOT_ESTABLISHED_BY_BOUNDED_SUBSET"},
        "scope":"Trusted local collector observations and recomputed source/input/output joins; native equivalence and historical provenance remain separate."}
