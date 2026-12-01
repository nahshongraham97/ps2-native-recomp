from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\smoke_owner_connected01.py').read_text()
s=s.replace("R/'smoke-owner-connected01'","R/'billboard-negative-connected01'")
s=s.replace("targets=['test_native_retail_armory_rocks_smoke']","targets=['test_native_retail_renderer_world']")
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\billboard_negative_connected01.py').write_text(s,newline='\n')

