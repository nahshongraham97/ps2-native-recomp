from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04.py').read_text()
s=s.replace("R/'connected04'","R/'helpers-decoder-connected01'")
start=s.index('targets=[');end=s.index("\nrun([cmake",start)
s=s[:start]+"targets=['test_native_retail_initial_game_tasks','test_native_retail_task_registry','test_native_retail_scene_archive']"+s[end:]
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\helpers_decoder_connected01.py').write_text(s,newline='\n')

