from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04.py').read_text()
s=s.replace("R/'connected04'","R/'smoke-owner-connected01'")
start=s.index('targets=[');end=s.index("\nrun([cmake",start)
s=s[:start]+"targets=['test_native_retail_armory_rocks_smoke']"+s[end:]
s=s.replace("'test_native_retail_armory_rocks_render','test_native_retail_renderer_frames'","'test_native_retail_armory_rocks_smoke','test_native_retail_armory_rocks_render','test_native_retail_renderer_frames'")
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\smoke_owner_connected01.py').write_text(s,newline='\n')

