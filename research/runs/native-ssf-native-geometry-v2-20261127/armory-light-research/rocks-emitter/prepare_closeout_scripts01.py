from pathlib import Path
import json
E=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');R=Path(r'D:\Codex\work\mkar-armory-rocks-native-20261130')
for name in ['run_validation02.py','refresh_prototypes01.py','update_prototype_measurement01.py']:
 text=(R/name).read_text().replace(str(R),str(E))
 if name=='run_validation02.py': text=text.replace("validation-02","validation-01")
 (E/name).write_text(text,newline='\n')
print('prepared three D-only scripts')

