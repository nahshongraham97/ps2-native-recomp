"""Offline negative controls over an actually collected reference capsule."""
from __future__ import annotations
import argparse,copy,json,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
import authenticated_reference as auth
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--capsule",type=Path,required=True);parser.add_argument("--out",type=Path,required=True);args=parser.parse_args()
    original=json.loads(args.capsule.read_text());root=Path(original["run_root"]).resolve();out=auth.inside(args.out,root);auth.need(not out.exists(),"CONTROL_OUTPUT_REUSE");out.mkdir()
    verified=auth.verify_capsule(args.capsule);results=[]
    def write(name,value):
        path=out/(name+".json");path.write_text(json.dumps(value,indent=2)+"\n");return {"path":str(path),"sha256":auth.sha(path)}
    def reject(name,value,expected):
        pin=write(name,value)
        try:auth.verify_capsule(pin["path"])
        except ValueError as error:
            auth.need(expected in str(error),"WRONG_ORIGIN_REFUSAL:"+str(error));results.append({"name":name,"reason":str(error)});print("REJECTED "+name,flush=True);return
        raise ValueError("FORGED_ORIGIN_ACCEPTED:"+name)
    reject("forged_PASS_only",{"status":"PASS"},"ORIGIN_CAPSULE_REQUIRED_FIELDS")
    existing=root/"origin-negative-controls"
    for name,reason in (("outside_run_path","ORIGIN_PATH_OUTSIDE_RUN_ROOT"),("pid_reuse","ORIGIN_PID_MISMATCH"),("pid_creation_reuse","ORIGIN_PID_CREATION_MISMATCH"),("stale_producer","ORIGIN_STALE_PRODUCER"),("output_reuse","ORIGIN_OUTPUT_REUSE"),("stale_output_time","ORIGIN_OUTPUT_CREATION_INTERVAL")):
        reject(name,json.loads((existing/(name+".json")).read_text()),reason)
    prepared=json.loads(Path(original["prepared"]["path"]).read_text());live=json.loads(Path(original["live_process"]["path"]).read_text())
    prepared["argv"][prepared["argv"].index("--load-state")+1]=str(root/"inputs/forged-state.state")
    live["process"]["command_line"]=subprocess.list2cmdline(prepared["argv"])
    changed=copy.deepcopy(original);changed["prepared"]=write("forged_input_prepared",prepared);changed["live_process"]=write("forged_input_live",live)
    reject("command_agrees_but_unbound_state",changed,"ORIGIN_ARGUMENT_INPUT_JOIN")
    live=json.loads(Path(original["live_process"]["path"]).read_text());changed=copy.deepcopy(original);changed["captures"][0]["created_ns"]=live["resume_requested_ns"]+100
    reject("forged_output_birth_time",changed,"ORIGIN_OUTPUT_CREATION_METADATA")
    result={"schema":"mkar.actual-reference-origin-negative-controls/v1","status":"PASS_POSITIVE_AND_NINE_ORIGIN_REJECTIONS","positive_capsule":{"path":str(args.capsule.resolve()),"sha256":auth.sha(args.capsule)},"verified_capture_hashes":[item["sha256"]for item in verified["verified_captures"]],"controls":results,"verifier":{"path":str(Path(auth.__file__).resolve()),"sha256":auth.sha(auth.__file__)},"scope":"No producer/game process is started. Actual sealed capsule files and altered companion receipts pass through the same trusted verifier."}
    write("CONTROLS",result);print(result["status"]);return 0
if __name__=="__main__":raise SystemExit(main())
