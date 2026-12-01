from pathlib import Path
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
for suffix,operation in [('texture_dictionaries','construct_texture_dictionaries'),('materials','construct_materials'),('geometry','construct_geometry'),('world','construct_world')]:
 p=F/('runtime/src/native/retail_renderer_'+suffix+'.cpp');t=p.read_text();start=t.index('bool '+operation+'(');before=t[:start];body=t[start:]
 old='if (!core.access(f)) return false;';assert body.count(old)==1
 body=body.replace(old,'if (!core.admit_diagnostic_service(f)) return false;',1)
 p.write_text(before+body,encoding='utf-8',newline='\n')
print('DIRECT_DIAGNOSTIC_CONSTRUCTORS_PROFILE_GUARDED')
