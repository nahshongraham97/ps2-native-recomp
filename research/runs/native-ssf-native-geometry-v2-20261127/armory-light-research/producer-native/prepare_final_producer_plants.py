from pathlib import Path
import json
R=Path(r'D:\Codex\work\mkar-retail-light-producers-20261130')
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
d=json.loads((R/'PRODUCER_PLANTS.json').read_bytes())
d['families']['raster']['positive_assertion']='native_factory_vectors'
source='runtime/src/native/retail_directional_light_frame.cpp'
for name,before,after,assertion in [
 ('frame_normalization_step','n[i]=mul(0x36c90fdau,','n[i]=mul(0x36c90fdbu,','source fixed Armory Euler normalization matches saved exact bits'),
 ('frame_at_y_sign','value(x.sine^sign_bit)','value(x.sine)','saved Armory fixed directional AT matches exact refreshed model bits'),
 ('frame_multiply_rounding','if(m>>47){m>>=24;++e;}else m>>=23;','if(m>>47){m+=1ull<<23;m>>=24;++e;}else{m+=1ull<<22;m>>=23;}','saved Armory fixed directional AT matches exact refreshed model bits'),
 ('frame_yaw_reassociation','return value(add(relative,offset));','return value(opposed?add(add(yaw,offset),0xc0490fdbu):add(yaw,offset));','player yaw composition preserves source integer arithmetic and operation order'),
 ('frame_yaw_host_add','return value(add(relative,offset));','return value(bits(value(relative)+value(offset)));','player yaw composition preserves source integer arithmetic and operation order')]:
    assert (F/source).read_text().count(before)==1,name
    assert assertion in (F/d['families']['frame']['fixture']).read_text(),name
    d['plants'].append(dict(name=name,family='frame',source=source,before=before,after=after,
        expected_exit=1,expected_assertion=assertion))
d['limits']=[x for x in d['limits'] if not x.startswith('Source numeric/frame-unit plants')]
d['limits'].append('All18 source plants use the same immutable fixture-object/build-receipt verifier; no assertion mutation or compiler failure counts as rejection.')
for name,family in d['families'].items():
    fixture=(F/family['fixture']).read_text()
    assert family['ready_marker'] in fixture and family['positive_assertion'] in fixture, name
(R/'PRODUCER_PLANTS18.json').write_text(json.dumps(d,indent=2)+'\n',newline='\n')
print('FINAL_HARDENED_PLANTS',len(d['families']),len(d['plants']))
