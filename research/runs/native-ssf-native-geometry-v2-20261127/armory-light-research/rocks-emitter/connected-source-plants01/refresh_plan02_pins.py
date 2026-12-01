import pathlib,json,hashlib,copy
E=pathlib.Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');O=E/'connected-source-plants01';F=pathlib.Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
def pin(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
oldpath=O/'CONNECTED_CONTROL_PLANT_PLAN01.json';review=O/'PLANT_DRIVER_REVIEW01.json';driver=O/'verify_native_ssf_animation.py';oldpins=[pin(p)for p in (oldpath,review,driver)];old=json.loads(oldpath.read_text());new=copy.deepcopy(old);assert len(new['plants'])==13
checks=[]
for name,family in new['families'].items():
 p=F/family['fixture'];s=p.read_text();assert family['ready_marker'] in s and family['positive_assertion'] in s
 checks.append({'family':name,'fixture':family['fixture'],'marker_and_positive_present':True,'pin':pin(p)})
for plant in new['plants']:
 s=(F/plant['source']).read_text();assert s.count(plant['before'])==1,plant['name'];assert plant['before']!=plant['after'];assert plant['expected_exit']==1
 f=F/new['families'][plant['family']]['fixture'];assert plant['expected_assertion'] in f.read_text(),plant['name']
 checks.append({'plant':plant['name'],'source':plant['source'],'unique_before_count':1,'unchanged_exact_expected_assertion':plant['expected_assertion'],'assertion_present':True})
changes=[]
for relative,oldhash in old['frozen_source_pins'].items():
 # Preserve history by checking old hashes against the original sealed copy.
 assert pin(O/'frozen-source'/relative)['sha256']==oldhash
 current=F/relative;record=pin(current);new['frozen_source_pins'][relative]=record['sha256']
 dest=O/'frozen-source02'/relative;dest.parent.mkdir(exist_ok=True,parents=True);assert not dest.exists();dest.write_bytes(current.read_bytes())
 if oldhash!=record['sha256']:changes.append({'source':relative,'before':oldhash,'after':record['sha256']})
a=copy.deepcopy(old);b=copy.deepcopy(new);a.pop('frozen_source_pins');b.pop('frozen_source_pins');assert a==b
out=O/'CONNECTED_CONTROL_PLANT_PLAN02.json';assert not out.exists();out.write_text(json.dumps(new,indent=2)+'\n')
assert oldpins==[pin(p)for p in (oldpath,review,driver)]
r={'status':'REFRESHED_PLAN02_PINS_ONLY_NOT_EXECUTED','plan02':pin(out),'plan01_unchanged':pin(oldpath),'review01_unchanged':pin(review),'driver_unchanged':pin(driver),'only_changed_plan_field':'frozen_source_pins','changed_canonical_pin_rows':changes,'all_source_and_fixture_pin_count':len(new['frozen_source_pins']),'rechecks':checks,'root_reported_positive_results_not_new_agent_runs':{'emitter_checks':211,'topology_checks':250751,'topology_negatives':17,'gpu_checks':3661,'gpu_dimensions':[1024,768],'camera':[0,3,-40],'passes':500,'max_primary_secondary_smoke':[42,85,12],'changed_pixels':2114,'rock_depth_pixels':11,'smoke_color_pixels':1169},'scope':'Parent reports positives PASS and historical closer-camera failure preserved. No measurement or source change performed here. Root runs full gates before focused plants.','canonical_edits':0,'builds':0,'plant_runs':0,'positive_runs':0,'gpu_runs':0,'oracle_runs':0,'model_calls':0,'credit_change':0}
receipt=O/'PLAN02_PIN_REFRESH_RECEIPT.json';assert not receipt.exists();receipt.write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(pin(out)));print(json.dumps(pin(receipt)));print('CHANGED',changes)
