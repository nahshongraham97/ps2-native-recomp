from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\effects_connected01.py').read_text()
s=s.replace("R/'effects-connected01'","R/'effects-connected02'")
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\effects_connected02.py').write_text(s,newline='\n')

