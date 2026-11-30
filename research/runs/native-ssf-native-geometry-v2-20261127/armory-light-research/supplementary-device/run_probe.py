"""Private D:-only independent compile/link; run only after root clears shared-build reads."""
from pathlib import Path
import ctypes,datetime,hashlib,json,os,subprocess,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
PARENT=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
FORK=PARENT/'external/forks/ps2-native-recomp'
BUILD=Path(r'D:\Codex\work\mkar-material-light-20261130\build')
sys.path.insert(0,str(FORK/'tools/research'))
from verify_native_ssf_animation import windows_argv
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):
    p=Path(p);return {'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
    receipt=ROOT/'RESULT.json';assert not receipt.exists(),'Preserve previous attempts: fresh directory required'
    temp=ROOT/'temp';temp.mkdir(exist_ok=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype=ctypes.c_void_p
    kernel.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    kernel.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
    process_mask=ctypes.c_size_t();system_mask=ctypes.c_size_t();handle=kernel.GetCurrentProcess()
    assert kernel.GetProcessAffinityMask(handle,ctypes.byref(process_mask),ctypes.byref(system_mask))
    one_core=process_mask.value&-process_mask.value
    assert kernel.SetProcessAffinityMask(handle,one_core)
    env=dict(os.environ,TEMP=str(temp),TMP=str(temp),PYTHONDONTWRITEBYTECODE='1',XDG_CACHE_HOME=str(temp/'cache'))
    command=['powershell.exe','-NoProfile','-Command','Get-Process | Where-Object { $_.ProcessName -match "^(ps2run|pcsx2|pcsx2-qt|pcsx2-avx2)$" } | Select-Object ProcessName,Id,Path | ConvertTo-Json -Compress']
    process=subprocess.run(command,capture_output=True,text=True,timeout=30)
    assert process.returncode==0,process.stderr
    assert not process.stdout.strip(),'Live oracle found: do not compile or probe; preserve it'
    rows=json.loads((BUILD/'compile_commands.json').read_text());row=next(x for x in rows if x['file'].replace('\\','/').endswith('/tests/test_retail_ssf_native_geometry.cpp'))
    original_compile=row['command'];compile=windows_argv(original_compile);compiler=Path(compile[0]);obj=ROOT/'device_probe.obj'
    index=next(i for i,x in enumerate(compile) if x.replace('\\','/').endswith('/tests/test_retail_ssf_native_geometry.cpp'))
    compile[index]=str(ROOT/'device_probe.cpp');compile[compile.index('-o')+1]=str(obj)
    if '-MF' in compile:compile[compile.index('-MF')+1]=str(ROOT/'device_probe.d')
    if '-MT' in compile:compile[compile.index('-MT')+1]=str(obj)
    ninja=PARENT.parent/'dependencies/ninja/ninja.exe'
    commands_argv=[str(ninja),'-C',str(BUILD),'-t','commands','test_native_retail_ssf_native_geometry.exe']
    commands=subprocess.check_output(commands_argv,text=True).splitlines()
    original_link=next(x for x in commands if ' -o test_native_retail_ssf_native_geometry.exe ' in x)
    offset=original_link.replace('\\','/').lower().index(str(compiler).replace('\\','/').lower())
    start=offset-1 if offset and original_link[offset-1]=='"' else offset
    end=original_link.find(' && ',offset)
    link=windows_argv(original_link[start:end if end>=0 else None])
    obj_index=next(i for i,x in enumerate(link) if x.replace('\\','/').endswith('/test_retail_ssf_native_geometry.cpp.obj'))
    link[obj_index]=str(obj);binary=ROOT/'device_probe.exe';link[link.index('-o')+1]=str(binary)
    for i,token in enumerate(link):
        if token.startswith('-Wl,--out-implib,'):link[i]='-Wl,--out-implib,'+str(ROOT/'device_probe.dll.a')
    # Pin the actual read-only link inputs before compilation, and verify all
    # identities again after linking. Do not invoke Ninja or alter shared files.
    libraries=[]
    for token in link[1:]:
        if token.lower().endswith(('.a','.lib')):
            path=Path(token);path=path if path.is_absolute() else BUILD/path
            if path.exists() and str(path) not in [v['path'] for v in libraries]:libraries.append(pin(path))
    source_pins=[pin(FORK/p) for p in ('runtime/src/native/retail_display_service.cpp','runtime/include/mka/retail_display_service.hpp','tests/test_retail_ssf_native_geometry.cpp')]
    factory_obj=BUILD/'CMakeFiles/mka_native_retail_startup.dir/runtime/src/native/retail_display_service.cpp.obj'
    result={'schema':'mkar.supplementary-native-display-device-probe.v1','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status':'PREPARED','scope':'Supplementary separate context from SAME NativeOffscreenDisplayService::create(64,48)+acquire_context; no flags or GPU selection overrides; not exact canonical fixture context or whole game',
        'driver':pin(__file__),'source':pin(ROOT/'device_probe.cpp'),'source_inputs':source_pins,
        'display_factory_object':pin(factory_obj),'read_only_link_libraries':libraries,
        'compiler':pin(compiler),'linker':pin(compiler.parent/'ld.lld.exe'),'ninja_read_only_tool':pin(ninja),
        'compile_commands':pin(BUILD/'compile_commands.json'),'ninja_build':pin(BUILD/'build.ninja'),
        'original_compile_command':original_compile,'original_link_command':original_link,'recipe_query':commands_argv,
        'compile_argv':compile,'link_argv':link,'canonical_writes':False,'oracle_or_model_executions':0,'inherited_cpu_affinity_mask':one_core,
        'process_check':{'argv':command,'exit_code':process.returncode,'stdout':process.stdout,'stderr':process.stderr},
        'inherited_graphics_environment':{k:env[k] for k in ('LIBGL_ALWAYS_SOFTWARE','MESA_LOADER_DRIVER_OVERRIDE','GALLIUM_DRIVER','MESA_GL_VERSION_OVERRIDE','__GLX_VENDOR_LIBRARY_NAME','QT_OPENGL','DRI_PRIME') if k in env}}
    def save():receipt.write_text(json.dumps(result,indent=2)+'\n')
    save()
    for name,argv in [('compile',compile),('link',link)]:
        run=subprocess.run(argv,cwd=BUILD,env=env,capture_output=True,timeout=90)
        log=ROOT/(name+'.log');log.write_bytes(run.stdout+run.stderr)
        result[name]={'exit_code':run.returncode,'log':pin(log)};save()
        if run.returncode:result['status']=name.upper()+'_FAILED';save();return run.returncode
    changed=[v['path'] for v in libraries+source_pins+[result['display_factory_object']] if sha(v['path'])!=v['sha256']]
    result['shared_inputs_unchanged_after_link']=not changed
    if changed:result.update(status='INPUT_RACE_REFUSED',changed=changed);save();return 1
    env['PATH']=str(BUILD)+os.pathsep+env['PATH']
    result['object']=pin(obj);result['binary']=pin(binary)
    run=subprocess.run([str(binary)],cwd=ROOT,env=env,capture_output=True,timeout=30)
    log=ROOT/'DEVICE.txt';log.write_bytes(run.stdout+run.stderr)
    fields=dict(line.split('=',1) for line in run.stdout.decode(errors='replace').splitlines() if '=' in line)
    result['run']={'argv':[str(binary)],'exit_code':run.returncode,'output':pin(log)};result['device']=fields
    module=fields.get('GLSL_ENTRY_MODULE')
    if module and Path(module).is_file():result['loaded_glsl_entry_module']=pin(Path(module))
    text=(fields.get('GL_VENDOR','')+' '+fields.get('GL_RENDERER','')).lower()
    software=any(x in text for x in ('llvmpipe','softpipe','software rasterizer','gdi generic','swrast','swiftshader'))
    result['device_interpretation']={'software_renderer_name_detected':software,
        'statement':'Driver-reported renderer strings and actual pixel-format flags. These do not measure GPU execution or identify a different existing context.',
        'hardware_claim':'NOT_CLAIMED' if software else 'Hardware-name identity may be reported from strings; no separate physical GPU execution measurement.'}
    result['status']='SUPPLEMENTARY_DEVICE_QUERY_PASS' if run.returncode==0 else 'DEVICE_QUERY_FAILED'
    save();print(json.dumps({'status':result['status'],'device':fields,'software_renderer_name_detected':software},indent=2));return run.returncode
if __name__=='__main__':raise SystemExit(main())
