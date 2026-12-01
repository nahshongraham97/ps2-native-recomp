from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04.py').read_text()
s=s.replace("R/'connected04'","R/'archive-diagnostic05'")
start=s.index('targets=[');end=s.index("\nrun([cmake",start)
s=s[:start]+"targets=['test_native_retail_scene_archive']"+s[end:]
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\archive_diagnostic05.py').write_text(s,newline='\n')

