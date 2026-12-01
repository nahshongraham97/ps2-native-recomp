from pathlib import Path
s=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected03.py').read_text()
s=s.replace("R/'connected03'","R/'connected04'")
start=s.index("targets=[")
end=s.index("\nrun([cmake",start)
names=['armory_rocks_motion','armory_rocks_transform','armory_rocks_render','renderer_frames','renderer_world','scene_archive','ssf_native_geometry','renderer_cameras','fx_random','armory_smoke_program','armory_smoke_rotation','armory_smoke_definition','armory_smoke_assets','ssf_texture','ssf_bundle']
s=s[:start]+'targets='+repr(['test_native_retail_'+n for n in names])+s[end:]
s=s.replace("for target in targets[:-1]:","for target in targets:\n if target=='test_native_retail_ssf_native_geometry':continue")
s=s.replace("{'test_native_retail_armory_rocks_render','test_native_retail_renderer_frames'}","{'test_native_retail_armory_rocks_render','test_native_retail_renderer_frames','test_native_retail_armory_smoke_assets'}")
s=s.replace("before=pin(args[0]);", """if target=='test_native_retail_renderer_cameras':args.append(O/'camera-fixture')
 if target=='test_native_retail_ssf_texture':args.append(volume/'mkda.pak')
 if target=='test_native_retail_ssf_bundle':args.append(volume)
 if target=='test_native_retail_armory_smoke_definition':args.append(Path('D:/Codex/work/mkar-retail-light-producers-20261130/mko-source/armory_fx.mko'))
 before=pin(args[0]);""")
Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130\resume_connected04.py').write_text(s,newline='\n')

