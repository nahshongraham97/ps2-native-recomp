"""Real-process rejection tests for the offline overlay compiler CLI."""
from __future__ import annotations
import argparse,hashlib,json,os,subprocess
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--compiler',required=True,type=Path);ap.add_argument('--image',required=True,type=Path);ap.add_argument('--image-sha256',required=True);ap.add_argument('--resident-image',required=True,type=Path);ap.add_argument('--resident-sha256',required=True);ap.add_argument('--out',required=True,type=Path);a=ap.parse_args()
    out=a.out.resolve()
    if out.drive.lower()!='d:':raise ValueError('New outputs must be on requested D: storage')
    out.mkdir(parents=True,exist_ok=False);temp=out/'temp';temp.mkdir()
    env=dict(os.environ,TMP=str(temp),TEMP=str(temp),TMPDIR=str(temp));image=a.image.resolve();compiler=a.compiler.resolve()
    if sha(image)!=a.image_sha256:raise ValueError('Test image differs from pinned original')
    resident=a.resident_image.resolve()
    if sha(resident)!=a.resident_sha256:raise ValueError('Resident test source differs from pinned original')
    expected={'missing_file':'cannot open module entry list','empty_file':'must not be empty','malformed_hex':'malformed','trailing_junk':'exactly eight','overflow':'exactly eight','unaligned':'unaligned','duplicate':'duplicate module entry','blank_line':'exactly eight'}
    valid='007c4980\n';cases=[('missing_file',None),('empty_file',''),('malformed_hex','GGGGGGGG\n'),
        ('trailing_junk','007c4980junk\n'),('overflow','1007c4980\n'),('unaligned','007c4981\n'),
        ('duplicate',valid+valid),('blank_line',valid+'\n')]
    records=[]
    for label,content in cases:
        entries=out/(label+'.txt')
        if content is not None:entries.write_text(content,encoding='ascii',newline='\n')
        target=out/(label+'_output');argv=[str(compiler),str(image),'GAMER',str(entries),str(target),a.image_sha256,str(resident),a.resident_sha256]
        p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True);log=out/(label+'.log');log.write_text(p.stdout+p.stderr)
        if p.returncode!=2 or target.exists() or expected[label] not in p.stderr:raise ValueError(label+' did not refuse before publishing output')
        records.append({'case':label,'argv':argv,'exit_code':p.returncode,'expected_exit_code':2,'output_created':False,'log':str(log),'log_sha256':sha(log)})
    entries=out/'valid.txt';entries.write_text(valid,encoding='ascii',newline='\n')
    target=out/'existing_output';target.mkdir();sentinel=target/'prior_receipt.bin';sentinel.write_bytes(b'preserve-existing-receipt\0');before=sha(sentinel)
    argv=[str(compiler),str(image),'GAMER',str(entries),str(target),a.image_sha256,str(resident),a.resident_sha256]
    p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True);log=out/'existing_output.log';log.write_text(p.stdout+p.stderr)
    if p.returncode!=2 or sha(sentinel)!=before or len(list(target.iterdir()))!=1:raise ValueError('Existing output was accepted or changed')
    records.append({'case':'existing_output','argv':argv,'exit_code':p.returncode,'expected_exit_code':2,'sentinel_sha256_before':before,'sentinel_sha256_after':sha(sentinel),'log':str(log),'log_sha256':sha(log)})
    for label,rpath,rsha,marker in [('missing_resident',out/'absent_elf',a.resident_sha256,'missing input'),('stale_resident',resident,'0'*64,'SHA-256 mismatch'),('overlay_as_resident',image,a.image_sha256,'nonempty ELF PT_LOAD')]:
        target=out/(label+'_output');argv=[str(compiler),str(image),'GAMER',str(entries),str(target),a.image_sha256,str(rpath),rsha]
        p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True);log=out/(label+'.log');log.write_text(p.stdout+p.stderr)
        if p.returncode!=2 or target.exists() or marker not in p.stderr:raise ValueError(label+' did not reach resident source refusal')
        records.append({'case':label,'argv':argv,'exit_code':p.returncode,'expected_exit_code':2,'marker':marker,'log':str(log),'log_sha256':sha(log)})
    target=out/'valid_context_output';argv=[str(compiler),str(image),'GAMER',str(entries),str(target),a.image_sha256,str(resident),a.resident_sha256]
    p=subprocess.run(argv,cwd=out,env=env,capture_output=True,text=True);log=out/'valid_context.log';log.write_text(p.stdout+p.stderr)
    if p.returncode!=0 or not(target/'overlay_census.jsonl').is_file():raise ValueError('Valid authenticated context did not reach analysis')
    result={'schema':'mkar.overlay-cli-controls/v1','status':'REAL_PROCESS_REJECTIONS_VERIFIED','compiler':{'path':str(compiler),'sha256':sha(compiler)},
        'image':{'path':str(image),'sha256':sha(image)},'resident':{'path':str(resident),'sha256':sha(resident)},'positive_analysis':{'argv':argv,'exit_code':p.returncode,'log':str(log),'log_sha256':sha(log)},'producer_sha256':sha(__file__),'cases':records,'credit_added':0}
    (out/'CLI_CONTROLS.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'rejected_cases':len(records)}))
if __name__=='__main__':
    try:main()
    except ValueError as e:print('REFUSED:',e);raise SystemExit(2)
