from pathlib import Path
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
for suffix,operation,identity in [('texture_dictionaries','construct_texture_dictionaries','0x409'),('materials','construct_materials','0x40a'),('geometry','construct_geometry','0x40b'),('world','construct_world','0x412')]:
 p=F/('runtime/src/native/retail_renderer_'+suffix+'.cpp');t=p.read_text();start=t.index('bool '+operation+'(');before=t[:start];body=t[start:]
 old='if (!core.admit_diagnostic_service(f)) return false;';assert body.count(old)==1
 body=body.replace(old,'auto operation=core.begin_diagnostic_service('+identity+',f);\n    if (!operation) return false;',1)
 p.write_text(before+body,encoding='utf-8',newline='\n')
print('DIAGNOSTIC_FACTORY_LEASES_WIRED')
