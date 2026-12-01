from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04_remainder.py').read_text()
s=s.replace("R/'connected04-remainder'","R/'connected04-remainder02'")
s=s.replace("args.append(O/'camera-fixture')","args.extend([F,F/'research/runs/native-xbox-renderer-0405-20261122/depth-expected.tsv'])")
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04_remainder02.py').write_text(s,newline='\n')

