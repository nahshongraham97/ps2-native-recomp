"""D-only authenticated MWo3 module-qualified typed-v2 analysis/emission census.

The existing MWo3 parser and typed ABI/IR are reused offline. No synthetic ELF,
inherited main GP, guessed read-only region or cross-module callee is admitted.
"""
from __future__ import annotations
import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(data): return hashlib.sha256(data).hexdigest()
def require(ok, why):
    if not ok: raise ValueError(why)
def write(path, value): Path(path).write_text(json.dumps(value, indent=2)+"\n", encoding="utf-8")
def verify_rows(rows, expected):
    keys=[(r['module'],r['image_sha256'],r['address']) for r in rows]
    require(len(keys)==len(set(keys)), 'duplicate module/image/entry')
    require(set(keys)==set(expected), 'omitted/extra/wrong-image module entry')
    for row in rows:
        require(row.get('analysis_status') in ('typed_analysis_pass','typed_analysis_refused'), 'missing actual analysis status')
        require(row['image_sha256']==expected[(row['module'],row['image_sha256'],row['address'])], 'wrong original image')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fork',type=Path,required=True);ap.add_argument('--build-reference',type=Path,required=True)
    ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--overlay-compiler',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args();root=args.fork.resolve();parent=root.parents[2];out=args.out.resolve()
    require(out.drive.lower()=='d:', 'New outputs must be on D:');out.mkdir(parents=True,exist_ok=False)
    pins={}
    def pin(p): p=Path(p).resolve();pins[str(p)]=sha(p);return p
    pin(__file__);actual_overlay_compiler=pin(args.overlay_compiler)
    inv_path=pin(root/'research/ledger/aot_coverage_inventory.json');inv=json.loads(inv_path.read_text())
    resident=pin(parent/inv['sources']['pinned_elf']['rel_path']);resident_sha=inv['sources']['pinned_elf']['sha256']
    require(sha(resident)==resident_sha,'Authenticated resident source context differs from pinned program image')
    baseline=json.loads(pin(args.baseline/'conversion_inventory.json').read_text())
    baseline_rows_path=pin(args.baseline/'conversion_rows.jsonl')
    require(sha(baseline_rows_path)==baseline['outputs'][str(baseline_rows_path)],'Sealed baseline rows changed')
    baseline_rows={r['identity']:r for r in map(json.loads,baseline_rows_path.read_text().splitlines()) if r['module'] in ('GAMER.ovl','MOVIER.ovl')}
    ledger=pin(root/'research/ledger/functions.csv')
    catalogue=list(csv.DictReader(ledger.open(encoding='utf-8',newline='')))
    selected=[r for r in catalogue if r['module'] in ('MOVIER.ovl','GAMER.ovl') and r['status']!='out-of-scope-stubbed']
    require(len(selected)==2538,'Overlay denominator changed')
    require({r['module']+':'+r['address'] for r in selected}==set(baseline_rows),'Overlay catalogue/baseline mismatch')
    sources=out/'source';sources.mkdir()
    for name in ('native_typed_v2.hpp','native_typed_v2.cpp','native_typed_v2_overlay_main.cpp','native_typed_ir.hpp','native_closure_codegen.hpp','native_closure_codegen.cpp','r5900.hpp','r5900.cpp','snr2.hpp','snr2.cpp','elf.hpp','elf.cpp'):
        original=pin(root/'recomp'/name);(sources/name).write_bytes(original.read_bytes())
    snr=root/'recomp/snr2.cpp'
    require('verify_native_typed_v2_source' in (sources/'native_typed_v2.hpp').read_text(), 'Canonical source-image authentication API prerequisite missing')
    require('is_overlay' in (sources/'native_typed_v2.cpp').read_text(), 'Canonical MWo3 source-image implementation prerequisite missing')
    require('native_field_views' in (sources/'native_typed_v2.hpp').read_text(), 'Canonical field-view ABI prerequisite missing')
    pin(root/'cmake/native_typed.cmake');pin(root/'runtime/include/ps2/os.hpp')
    for rel in ('runtime/src/memory.cpp','runtime/include/ps2/memory.hpp','runtime/src/dmac.cpp'):pin(root/rel)
    cache=(args.build_reference/'CMakeCache.txt').read_text();compiler=pin(Path(re.search(r'^CMAKE_CXX_COMPILER:[^=]+=(.+)$',cache,re.M)[1]))
    temp=out/'temp';temp.mkdir();env=dict(os.environ,TMP=str(temp),TEMP=str(temp),TMPDIR=str(temp),PYTHONDONTWRITEBYTECODE='1')
    env['PATH']=str(compiler.parent)+os.pathsep+env.get('PATH','')
    binary=actual_overlay_compiler;commands=[]
    (out/'overlay_census.exe').write_bytes(actual_overlay_compiler.read_bytes())
    def run(name,argv,expect=0):
        result=subprocess.run([str(a)for a in argv],cwd=out,env=env,capture_output=True,text=True)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr,encoding='utf-8')
        commands.append({'name':name,'argv':[str(a)for a in argv],'exit_code':result.returncode,'expected_exit_code':expect,'log':str(log),'log_sha256':sha(log)})
        write(out/'RUN_RECEIPT.json',{'schema':'mkar.overlay-census-run/v1','status':'RUNNING','commands':commands,'inputs':pins})
        require(result.returncode==expect,name+' failed: '+result.stdout+result.stderr)
        print(name+': '+str(result.returncode),flush=True)
    run('controls',[binary,'--self-test'])
    all_rows=[];modules={};expected={}
    for module in ('GAMER.ovl','MOVIER.ovl'):
        stem=module.removesuffix('.ovl');image=pin(parent/'private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon'/module)
        raw=image.read_bytes();image_sha=digest(raw);header=struct.unpack('<16I',raw[:64]);base=header[2]
        require(image_sha==inv['modules'][module]['source_ovl_sha256'],'Pinned overlay image mismatch')
        require(raw[:4]==b'MWo3' and 64+header[3]+header[4]==len(raw) and base%16==0 and base+len(raw)<=2**32,'MWo3 file mapping invalid')
        csv_path=pin(parent/'recomp/overlays'/(stem+'-functions.csv'));ranges={f"{int(r['Start'],16):08x}":r for r in csv.DictReader(csv_path.open())}
        module_rows=[r for r in selected if r['module']==module];entries=out/(stem+'_entries.txt')
        entries.write_text(''.join(r['address']+'\n' for r in module_rows),encoding='utf-8',newline='\n')
        run(stem,[binary,image,stem,entries,out/stem,image_sha,resident,resident_sha])
        result=[json.loads(l) for l in (out/stem/'overlay_census.jsonl').read_text().splitlines()]
        for row in result:
            key=(module,image_sha,row['address']);expected[key]=image_sha
            original_range=ranges[row['address']];start,end=int(original_range['Start'],16),int(original_range['End'],16)
            require(end-start==int(original_range['Size']) and base<=start<end<=base+len(raw),'Original overlay function range invalid')
            aot=baseline_rows[module+':'+row['address']]['aot']['entry'];unit=pin(aot['source'])
            require(sha(unit)==aot['source_sha256'],'Pinned AOT overlay unit changed')
            row.update(identity=module+':'+image_sha+':'+row['address'],
                original_bytes={'image_path':str(image),'file_offset':start-base,'begin':f'{start:08x}','end_exclusive':f'{end:08x}',
                                'sha256':digest(raw[start-base:end-base]),'range_source':str(csv_path)},
                aot_entry=aot,gp_contract='UNPROVED; no numeric GP supplied',rodata_contract='UNBOUND; no const regions supplied',
                relocation_contract='fixed MWo3 parser mapping; no fixups applied; external/cross-image callees unbound',
                production_binding='NOT_ESTABLISHED')
        require(len(result)==len(module_rows),'Module census omission')
        modules[module]={'image_path':str(image),'image_sha256':image_sha,'header_words':[f'{w:08x}'for w in header],
            'load_base':f'{base:08x}','file_bytes':len(raw),'declared_bss_bytes':header[5],
            'entry_count':len(result),'analysis_statuses':dict(Counter(r['analysis_status']for r in result)),
            'refusal_kinds':dict(Counter(r.get('error_kind')for r in result if r['analysis_status']=='typed_analysis_refused')),
            'parser_source':str(snr),'parser_sha256':sha(snr),'relocation_links':'none supplied by fixed-image parser',
            'rodata_partition':'unproved; raw header regions preserved without a guessed const-data role'}
        all_rows+=result
        if (out/stem/'overlay_native.cpp').exists():
            # Independent compilation of the emitted native candidate object.
            generated=(out/stem/'overlay_native.cpp').read_text()
            generated=generated.replace('#include "native_typed_retail_v2.hpp"','#include "overlay_native.hpp"')
            compile_source=out/stem/'overlay_compile.cpp';compile_source.write_text(generated,encoding='utf-8')
            run(stem+'_native_object',[compiler,'-std=c++23','-O1','-Wall','-Wextra','-Werror','-I',out/stem,'-I',root/'runtime/include','-c',compile_source,'-o',out/stem/'overlay_native.o'])
    verify_rows(all_rows,expected)
    plants=[]
    for label,rows in [('omission',all_rows[1:]),('duplicate',all_rows+[all_rows[0]]),
                       ('wrong_image',[dict(all_rows[0],image_sha256='0'*64)]+all_rows[1:]),
                       ('wrong_module',[dict(all_rows[0],module='NETR.ovl')]+all_rows[1:])]:
        try:verify_rows(rows,expected)
        except ValueError as error:plants.append({'plant':label,'status':'REJECTED','reason':str(error)})
        else:raise ValueError('Plant accepted: '+label)
    for path,value in pins.items():require(sha(path)==value,'Stale source/input during overlay census: '+path)
    rows_path=out/'overlay_conversion_rows.jsonl';rows_path.write_text(''.join(json.dumps(r,sort_keys=True)+'\n'for r in all_rows),encoding='utf-8')
    outputs={str(p):sha(p)for p in out.rglob('*')if p.is_file() and p.name!='RUN_RECEIPT.json'}
    receipt={'schema':'mkar.overlay-census-run/v1','status':'ACTUAL_ANALYSIS_AND_EMISSION_MEASURED_NATIVE_ADMISSION_OPEN',
             'inputs':pins,'commands':commands,'modules':modules,'outputs':outputs,'plants':plants,
             'built_compiler':{'target':'native_typed_v2_overlay_recomp','path':str(actual_overlay_compiler),'sha256':sha(actual_overlay_compiler)},'overlay_entries':len(all_rows),'analysis_passed':sum(r['analysis_status']=='typed_analysis_pass'for r in all_rows),
             'analysis_refused':sum(r['analysis_status']=='typed_analysis_refused'for r in all_rows),
             'same_vma_disambiguation':'module+image SHA+entry; separate per-image callee maps and generated names',
             'transformed_credit_added':0,'native_credit_added':0,'native_admission':'OPEN'}
    write(out/'RUN_RECEIPT.json',receipt);print(json.dumps({k:receipt[k]for k in ('overlay_entries','analysis_passed','analysis_refused','native_admission')}))


if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,AssertionError) as error:
        print('REFUSED: '+str(error),file=sys.stderr);raise SystemExit(2)
