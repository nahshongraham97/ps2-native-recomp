from pathlib import Path
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130')
s=(R/'effects_connected03.py').read_text().replace("R/'effects-connected03'","R/'effects-connected04'")
(R/'effects_connected04.py').write_text(s,newline='\n')

