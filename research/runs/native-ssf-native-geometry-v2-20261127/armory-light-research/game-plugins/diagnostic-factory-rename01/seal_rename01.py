from pathlib import Path
import difflib
import hashlib
import json

out=Path(__file__).resolve().parent
native=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp\runtime\src\native')
def pin(path):
    b=path.read_bytes();return dict(path=str(path),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
rows=[]
for stem,old_id,new_name,label in [
    ('texture_dictionaries','0409','texture_dictionaries','texture-dictionary'),
    ('materials','040a','materials','material'),
    ('geometry','040b','geometry','geometry'),
    ('world','0412','world','world')]:
    name='retail_renderer_'+stem+'.cpp';before=out/(name+'.before');after=native/name
    replacements=[('namespace renderer_required {','namespace renderer_diagnostic {'),
                  ('} // namespace renderer_required','} // namespace renderer_diagnostic'),
                  ('construct_core_plugin_'+old_id+'(','construct_'+new_name+'('),
                  ('destroy_core_plugin_'+old_id+'(','destroy_'+new_name+'('),
                  (old_id+' duplicate plugin registration','diagnostic '+label+' owner already constructed'),
                  (old_id+' construction failure','diagnostic '+label+' construction failure')]
    expected=before.read_text()
    for old,new in replacements:
        assert expected.count(old)==1,(name,old)
        expected=expected.replace(old,new,1)
    assert expected==after.read_text(),name+' has changes outside exact allowed namespace/name/error replacements'
    patch=out/(name+'.patch')
    patch.write_text(''.join(difflib.unified_diff(before.read_text().splitlines(True),after.read_text().splitlines(True),fromfile=name+'.before',tofile=name)),encoding='utf-8',newline='\n')
    rows.append(dict(source=pin(after),before=pin(before),diff=pin(patch),exact_allowed_replacements=replacements))
receipt=dict(status='PASS_EXACT_FOUR_DIAGNOSTIC_FACTORY_RENAMES',files=rows,
             scope='Host factory namespace/symbols and diagnostic error strings only. Full normalized source equals prescribed replacement; all service bodies, math, stream and platform logic preserved.',
             header_edits=0,builds=0,runs=0,oracle_runs=0,model_calls=0)
target=out/'RENAME_RECEIPT01.json'
target.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(receipt=pin(target),sources=[r['source'] for r in rows],diffs=[r['diff'] for r in rows]),indent=2))
