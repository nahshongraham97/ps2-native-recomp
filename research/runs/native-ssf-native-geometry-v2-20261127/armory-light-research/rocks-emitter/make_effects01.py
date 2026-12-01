from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04.py').read_text()
s=s.replace("R/'connected04'","R/'effects-connected01'")
start=s.index('targets=[');end=s.index("\nrun([cmake",start)
s=s[:start]+"targets=['test_native_retail_armory_rocks_emitter','test_native_retail_armory_rocks_gpu']"+s[end:]
s=s.replace("for target in targets:","for target in targets:")
s=s.replace("if target in {'test_native_retail_armory_rocks_render'","if target in {'test_native_retail_armory_rocks_emitter','test_native_retail_armory_rocks_gpu','test_native_retail_armory_rocks_render'")
s=s.replace("before=pin(args[0]);","if target=='test_native_retail_armory_rocks_gpu':args.append(O/'gpu-output')\n before=pin(args[0]);")
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\effects_connected01.py').write_text(s,newline='\n')

