from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04.py').read_text()
s=s.replace("R/'connected04'","R/'connected04-remainder'")
s=s.replace("run([cmake,'--build',B,'--target',*targets,'--parallel','3'],'build')","# Existing connected04 binaries; do not rebuild during agent link.")
s=s.replace("if target=='test_native_retail_ssf_native_geometry':continue","if target in {'test_native_retail_ssf_native_geometry','test_native_retail_armory_rocks_motion','test_native_retail_armory_rocks_transform','test_native_retail_armory_rocks_render','test_native_retail_renderer_frames','test_native_retail_renderer_world','test_native_retail_scene_archive'}:continue")
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04_remainder.py').write_text(s,newline='\n')

