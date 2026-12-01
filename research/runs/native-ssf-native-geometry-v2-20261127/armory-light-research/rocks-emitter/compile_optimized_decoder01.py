from pathlib import Path
import hashlib,json,os,subprocess,time,ctypes
R=Path(r'D:\Codex\work\mkar-armory-rocks-emitter-20261130');O=R/'optimized-decoder01'
F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
p=O/'proposal/runtime/src/native/retail_ssf_geometry.cpp';text=p.read_text();(O/'draft01-measured-before-refinement.cpp').write_bytes(p.read_bytes())
def change(a,b):
 global text
 assert text.count(a)==1,(a[:90],text.count(a));text=text.replace(a,b)
change('        result.geometry_flags=r.word(geometry.begin+12);','''        result.geometry_flags=r.word(geometry.begin+12);
        r.need(!optimized||(result.geometry_flags&0x01000000u),RetailSsfGeometryError::selection,
            "SSF optimized topology requires native serialized geometry",geometry.at);''')
change('                result.geometry_index==selection.atomic_index&&result.frame_index==(selection.atomic_index==103?14u:16u)),','''                !result.right_to_render&&result.geometry_index==selection.atomic_index&&
                result.frame_index==(selection.atomic_index==103?14u:16u)&&
                result.atomic_plugin_words==std::array<std::uint32_t,4>{3u,selection.atomic_index==103?16u:15u,0u,135u}),''')
change('                std::uint32_t cl=1,stmask=0;','                std::uint32_t cl=1,wl=1,stmask=0;')
change('                            cl=vw&0xffu;\n                            vp+=4;','                            cl=vw&0xffu;wl=(vw>>8)&0xffu;\n                            vp+=4;')
change('                                    r.need(addr==0x011u||addr==0x012u,RetailSsfGeometryError::unsupported_unpack_format,','''                                    r.need((addr==0x011u||addr==0x012u)&&!usn&&cl==4u&&wl==1u&&stmask==0x3f3f3f3fu,
                                        RetailSsfGeometryError::unsupported_unpack_format,''')
p.write_text(text,newline='\n')
C=F.parents[2].parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin/clang++.exe'
out=O/'static01';out.mkdir();tmp=out/'temp';tmp.mkdir()
k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=(ctypes.c_void_p,ctypes.c_size_t);assert k.SetProcessAffinityMask(k.GetCurrentProcess(),32)
env=dict(os.environ,TEMP=str(tmp),TMP=str(tmp),TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE='1',CLANG_MODULE_CACHE_PATH=str(tmp))
argv=[str(C),'-std=c++20','-fsyntax-only','-I'+str(O/'proposal/runtime/include'),'-I'+str(F/'runtime/include'),str(p)]
t=time.monotonic();run=subprocess.run(argv,env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
(out/'stdout.log').write_bytes(run.stdout);(out/'stderr.log').write_bytes(run.stderr)
report={'status':'PASS_STATIC_ONLY'if run.returncode==0 else'FAIL_STATIC_PRESERVED','argv':argv,'exit_code':run.returncode,'seconds':time.monotonic()-t,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'gpu_run':False,'canonical_edits':0}
(out/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n');print(report['status'],run.returncode,run.stderr.decode()[-3000:])
raise SystemExit(run.returncode)

