"""Read-only input/output, original-byte, module-denominator and replay gate."""
from __future__ import annotations
import argparse,csv,hashlib,json,os,re
from pathlib import Path
import subprocess,tempfile

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check(ok,why):
    if not ok:raise ValueError(why)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    root=args.run.resolve();out=args.out.resolve();check(out.drive.lower()=='d:','New outputs must be on D:');out.mkdir(parents=True,exist_ok=False)
    receipt=json.loads((root/'RUN_RECEIPT.json').read_text());check(receipt['status']=='ACTUAL_ANALYSIS_AND_EMISSION_MEASURED_NATIVE_ADMISSION_OPEN','Incomplete overlay run')
    for group in ('inputs','outputs'):
        for path,expected in receipt[group].items():check(sha(path)==expected,'Stale '+group+':'+path)
    rows=[json.loads(l)for l in(root/'overlay_conversion_rows.jsonl').read_text().splitlines()]
    check(len(rows)==2538,'Overlay denominator');seen=set()
    for r in rows:
        key=(r['module'],r['image_sha256'],r['address']);check(key not in seen,'Duplicate image-qualified entry');seen.add(key)
        module=receipt['modules'][r['module']];check(r['image_sha256']==module['image_sha256'],'Wrong image module')
        raw=Path(module['image_path']).read_bytes();b=r['original_bytes'];start=int(b['begin'],16)-int(module['load_base'],16);end=int(b['end_exclusive'],16)-int(module['load_base'],16)
        check(hashlib.sha256(raw[start:end]).hexdigest()==b['sha256'],'Original function byte/range mismatch')
        aot=r['aot_entry'];check(sha(aot['source'])==aot['source_sha256'],'AOT source changed')
        text=Path(aot['source']).read_text();target=re.search(r'case '+str(aot['switch_case'])+r'u: goto L_([0-9a-fA-F]+);',text)
        check(target is not None and int(target[1],16)==int(r['address'],16),'AOT exact switch target changed')
        array=re.search(r'const std::uint16_t '+re.escape(aot['entry_map'])+r'\[\d+\] = \{(.*?)\};',text,re.S)
        check(array is not None,'AOT map missing');values=[int(x.strip().removesuffix('u'))for x in array[1].split(',')if x.strip()]
        check(values[aot['map_index']]==aot['switch_case'],'AOT selected map slot changed')
    replays=[]
    env=dict(os.environ,TMP=str(out),TEMP=str(out),TMPDIR=str(out))
    for name,module in receipt['modules'].items():
        stem=name.removesuffix('.ovl');target=out/stem
        originals=[c['argv']for c in receipt['commands']if c['name']==stem]
        check(len(originals)==1 and len(originals[0])==8,'Missing actual resident-qualified module compiler command')
        original=originals[0]
        check(original[1]==module['image_path']and original[2]==stem and original[5]==module['image_sha256'],'Wrong original module compiler invocation')
        check(receipt['inputs'].get(original[6])==original[7]and sha(original[6])==original[7],'Unbound original resident context')
        argv=[str(root/'overlay_census.exe'),module['image_path'],stem,str(root/(stem+'_entries.txt')),str(target),module['image_sha256'],original[6],original[7]]
        p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True);(out/(stem+'.log')).write_text(p.stdout+p.stderr)
        check(p.returncode==0,'Actual overlay replay failed:'+name)
        for filename in ('overlay_census.jsonl','overlay_native.hpp','overlay_native.cpp'):
            original=root/stem/filename
            if original.exists():check(sha(target/filename)==sha(original),'Nondeterministic overlay replay:'+name+':'+filename)
        replays.append({'module':name,'argv':argv,'exit_code':p.returncode})
    result={'schema':'mkar.overlay-census-verification/v1','status':'ACCOUNTING_AND_ACTUAL_REPLAY_VERIFIED',
            'run_receipt_sha256':sha(root/'RUN_RECEIPT.json'),'producer_sha256':sha(__file__),'entries':len(rows),
            'replays':replays,'native_admission':'OPEN','credit_added':0}
    (out/'VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in ('status','entries','native_admission')}))
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError)as e:print('REFUSED:',e);raise SystemExit(2)
