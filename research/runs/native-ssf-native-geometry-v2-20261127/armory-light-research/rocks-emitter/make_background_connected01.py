from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04.py').read_text()
s=s.replace("R/'connected04'","R/'background-topology-connected01'")
start=s.index('targets=[');end=s.index("\nrun([cmake",start)
s=s[:start]+"targets=['test_native_retail_armory_background_topology']"+s[end:]
s=s.replace("if target in {'test_native_retail_armory_rocks_render'","if target in {'test_native_retail_armory_background_topology','test_native_retail_armory_rocks_render'")
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\background_topology_connected01.py').write_text(s,newline='\n')

