"""Private-source notification falsifiers using the actual immutable Ninja fixture.

Never builds or changes the checkout/build tree. Only the pure Session client is
executed; this proves named helper checks, not GPU completion or device startup.
"""
from __future__ import annotations
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

TARGET = 'test_native_retail_renderer_notifications.exe'
HELPER = 'runtime/src/native/retail_renderer_notifications.cpp'
FIXTURE = 'tests/test_retail_renderer_notifications.cpp'
READY = 'NATIVE_RENDERER_NOTIFICATIONS_READY'
PASS = 'PASS_NATIVE_RENDERER_NOTIFICATIONS'
PINS = {HELPER: 'c7f78a6b2ccbc5454caf1fa6a4b1ee7d5cd5fa845319b4f363bb1a966be0dff6',
        FIXTURE: 'a64dc222f3542634a13d641c51b6fa3591182c2b119a3ac65271ff4ce4b4f12d'}

def need(value, message):
    if not value: raise RuntimeError(message)

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''): h.update(block)
    return h.hexdigest()

def pin(path):
    path = Path(path).resolve()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha(path))

def save(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2); stream.write('\n')

def argv(command):
    shell = ctypes.WinDLL('shell32', use_last_error=True)
    shell.CommandLineToArgvW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
    shell.CommandLineToArgvW.restype = ctypes.POINTER(ctypes.c_wchar_p)
    count = ctypes.c_int(); pointer = shell.CommandLineToArgvW(command, ctypes.byref(count))
    need(bool(pointer), 'parse actual Windows command')
    try: return [pointer[i] for i in range(count.value)]
    finally:
        free = ctypes.WinDLL('kernel32').LocalFree
        free.argtypes = [ctypes.c_void_p]; free(pointer)

def plants(text):
    assignment = ('state->renderer_notification_registration=\n'
                  '        RetailRendererNotificationRegistration::scene_poll_225d50;')
    poll = 'if(state->renderer_notice==1u)state->renderer_notice|=2u;'
    none = ('case RetailRendererNotificationRegistration::none:\n'
            '        return reject(failure,RetailRendererNotificationError::unregistered,\n'
            '            "225D50 notification dispatch requires actual225D40 registration");')
    register_gate = ('auto* state=values(session,failure);\n    if(!state)return false;\n'
                     '    state->renderer_notification_registration=')
    identity_assertion = 'registration preserves notice, source flag and all other game records'
    flag_assertion = '225DA0 writes exactly1 to flag and preserves every other field'
    golden = 'source-derived complete-word notice golden'
    specs = [
        ('registration_omitted', assignment, assignment.replace('::scene_poll_225d50', '::none'), identity_assertion),
        ('registration_wrong_identity', assignment, 'state->renderer_notification_registration=static_cast<RetailRendererNotificationRegistration>(2u);', identity_assertion),
        ('flag_zero', 'state->renderer_source_flag=1u;', 'state->renderer_source_flag=0u;', flag_assertion),
        ('flag_two', 'state->renderer_source_flag=1u;', 'state->renderer_source_flag=2u;', flag_assertion),
        ('notice_bit_test', poll, 'if((state->renderer_notice&1u)!=0u)state->renderer_notice|=2u;', golden),
        ('notice_wrong_or', poll, 'if(state->renderer_notice==1u)state->renderer_notice|=4u;', golden),
        ('notice_store_omitted', poll, '(void)state->renderer_notice;', golden),
        ('absent_registration_accepted', none, 'case RetailRendererNotificationRegistration::none:\n        return true;', 'known callback dispatch requires actual registration first'),
        ('foreign_thread_accepted', register_gate, register_gate.replace('if(!state)return false;', 'if(!state)return failure.session.kind==RetailGameSessionError::wrong_thread;'), 'each helper rejects actual foreign thread through Session affinity'),
    ]
    for name, old, new, assertion in specs:
        need(text.count(old) == 1, 'exact unique plant site: ' + name)
        need(old != new, 'actual semantic source mutation')
    return specs

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build-dir', type=Path, required=True)
    p.add_argument('--work-dir', type=Path, required=True)
    p.add_argument('--compiler', type=Path, required=True)
    p.add_argument('--preflight-only', action='store_true')
    args = p.parse_args()
    need(os.name == 'nt', 'actual Windows toolchain required')
    root = Path(__file__).resolve().parents[2]
    build, out, compiler = args.build_dir.resolve(), args.work_dir.resolve(), args.compiler.resolve()
    need(build.drive.upper() == out.drive.upper() == 'D:', 'build and all outputs must be on D:')
    need(build.is_dir() and not out.exists() and not out.is_relative_to(build) and not out.is_relative_to(root), 'fresh private work directory outside source and build')
    need(shutil.disk_usage(build).free >= 12 * (1 << 30), '12 GiB storage reserve')
    cache = (build / 'CMakeCache.txt').read_text()
    def cached(name):
        found = re.search(r'^' + re.escape(name) + r':[^=]+=(.*)$', cache, re.M)
        need(found is not None, 'actual CMake tool identity: ' + name)
        return Path(found[1]).resolve()
    need(compiler == cached('CMAKE_CXX_COMPILER') and compiler.is_file(), 'explicit compiler equals actual configured tool')
    ninja = cached('CMAKE_MAKE_PROGRAM')
    for name, digest in PINS.items(): need(sha(root / name) == digest, 'frozen source mismatch: ' + name)
    source = (root / HELPER).read_text()
    specs = plants(source)
    fixture_text = (root / FIXTURE).read_text()
    for _, _, _, label in specs: need(fixture_text.count('"' + label + '"') == 1, 'immutable unique fixture assertion: ' + label)
    out.mkdir(parents=True)
    for name in ('temp', 'cache', 'cwd'): (out / name).mkdir()
    env = {k:v for k,v in os.environ.items() if not k.startswith(('PS2_', 'MKA_', 'SDL_'))}
    env.update(TEMP=str(out/'temp'), TMP=str(out/'temp'), TMPDIR=str(out/'temp'),
               CLANG_MODULE_CACHE_PATH=str(out/'cache'), XDG_CACHE_HOME=str(out/'cache'),
               PYTHONDONTWRITEBYTECODE='1', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    env['PATH'] = str(build) + os.pathsep + str(compiler.parent) + os.pathsep + env.get('PATH', '')
    locked = {}; commands = []; cases = []
    def lock(path):
        path = Path(path).resolve(); need(path.is_file(), 'existing actual closure input: ' + str(path))
        digest = sha(path); previous = locked.setdefault(str(path), digest)
        need(previous == digest, 'input changed while inspecting: ' + str(path))
    def unchanged(): return [name for name,digest in locked.items() if not Path(name).is_file() or sha(name) != digest]
    def run(command, label, cwd=build, timeout=300):
        command = list(map(str, command))
        try:
            r = subprocess.run(command, cwd=cwd, env=env, capture_output=True, timeout=timeout,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            code, stdout, stderr, expired = r.returncode, r.stdout, r.stderr, False
        except subprocess.TimeoutExpired as error:
            code, stdout, stderr, expired = None, error.stdout or b'', error.stderr or b'', True
        log = out / (label + '.log'); log.write_bytes(stdout + b'\nSTDERR\n' + stderr)
        row = dict(argv=command, cwd=str(cwd), exit_code=code, timed_out=expired, log=pin(log))
        commands.append(row)
        return row, stdout.decode('utf-8', 'replace'), stderr.decode('utf-8', 'replace')
    def checked(command, label):
        row, stdout, stderr = run(command, label)
        need(row['exit_code'] == 0 and not row['timed_out'], 'command failed, retained: ' + label)
        return stdout, stderr
    for path in [compiler,ninja,build/'build.ninja',build/'CMakeCache.txt',build/'CMakeFiles/rules.ninja',build/'.ninja_deps',build/TARGET,root/HELPER,root/FIXTURE,Path(__file__)]: lock(path)
    # Snapshot native/test sources and headers as well as the real dependency closure.
    for directory in ('runtime', 'tests'):
        for path in (root/directory).rglob('*'):
            if path.is_file() and path.suffix in ('.cpp','.hpp','.h','.inc'): lock(path)
    result = {'schema':'mkar.renderer-notifications.falsifier.v1', 'status':'PREPARING', 'scope':'pure Session notification helpers only',
              'source_root':str(root),'build_dir':str(build),'fixture_mutations':0,'oracle_runs':0,'native_credit_added':0}
    try:
        db = json.loads(checked([ninja,'-C',build,'-t','compdb'], 'compdb')[0])
        def recipe(relative):
            matches = [r for r in db if (build/r['file']).resolve() == (root/relative).resolve()]
            need(len(matches) == 1, 'unique actual compile recipe: ' + relative)
            r = matches[0]; need(Path(r['directory']).resolve() == build, 'actual build recipe directory')
            a = argv(r['command'])
            need(Path(a[0]).resolve() == compiler and '-c' in a and '-o' in a and '-flto' not in a and not any(x.startswith('@') for x in a), 'bounded real compiler recipe without LTO/response files')
            lock(build/r['output'])
            deps = checked([ninja,'-C',build,'-t','deps',r['output']], 'deps_'+str(len(commands)))[0]
            need('(VALID)' in deps.splitlines()[0], 'actual compiled dependency closure valid')
            paths = [(build/line.strip()).resolve() for line in deps.splitlines()[1:] if line.startswith('    ')]
            need(paths, 'nonempty compiler dependency closure')
            for path in paths: lock(path)
            return r,a
        helper, compile_command = recipe(HELPER)
        fixture, _ = recipe(FIXTURE)
        raw = checked([ninja,'-C',build,'-t','commands',TARGET], 'actual_link_commands')[0]
        matches = [line for line in raw.splitlines() if ' -o '+TARGET+' ' in line]
        need(len(matches) == 1, 'unique actual target link command')
        line = matches[0]
        at = line.replace('\\','/').lower().index(str(compiler).replace('\\','/').lower())
        begin = at-1 if at and line[at-1]=='"' else at
        end = line.find(' && ',at); need(end >= 0, 'actual CMake linker shell boundary')
        link = argv(line[begin:end])
        need(Path(link[0]).resolve() == compiler and not any(x.startswith('@') or 'whole-archive' in x or 'allow-multiple-definition' in x or 'lto' in x for x in link), 'unaltered regular native link, no whole-archive/duplicate/LTO bypass')
        need(link.count(fixture['output']) == 1 and helper['output'] not in link, 'immutable fixture object and archive-contained isolated helper')
        for token in link[1:]:
            if not token.startswith('-') and Path(token).suffix.lower() in ('.a','.lib','.obj','.o','.dll'): lock(build/token)
        # Inspect compiler-selected linker/SDK inputs without invoking a link.
        _, dry = checked([*link,'-###'], 'linker_sdk_dry_recipe')
        driver_lines = [line.strip() for line in dry.splitlines() if line.strip().startswith('"') and ('ld.lld' in line or 'ld.exe' in line)]
        need(len(driver_lines) == 1, 'unique compiler-resolved native linker recipe')
        ld = argv(driver_lines[0])
        raw_linker = Path(ld[0])
        resolved_linker = raw_linker
        resolution = 'exact_existing_driver_path'
        if not raw_linker.is_file():
            need(os.name == 'nt' and raw_linker.is_absolute() and raw_linker.suffix.lower() != '.exe',
                 'only exact Windows qualified executable suffix resolution permitted')
            resolved_linker = Path(str(raw_linker) + '.exe')
            need(resolved_linker.is_file(), 'exact driver-qualified executable plus .exe must exist')
            resolution = 'windows_qualified_exe_suffix'
        lock(resolved_linker)
        result['linker_resolution'] = dict(raw_driver_name=ld[0], resolution=resolution,
                                           resolved_executable=pin(resolved_linker))
        search = []
        output_indices = set()
        declared_outputs = []
        for i,token in enumerate(ld):
            if token in ('-o','--output','--out-implib'):
                need(i+1 < len(ld), 'explicit linker output operand')
                output_indices.add(i+1)
                declared_outputs.append(dict(option=token, raw=ld[i+1], path=str((build/ld[i+1]).resolve())))
        result['driver_declared_outputs'] = declared_outputs
        for i,token in enumerate(ld):
            if token.startswith('-L') and len(token)>2: search.append(Path(token[2:]).resolve())
            elif token == '-L': search.append(Path(ld[i+1]).resolve())
            elif i not in output_indices and not token.startswith('-') and Path(token).suffix.lower() in ('.a','.lib','.obj','.o'):
                lock(build/token)
        static = False
        selected_libraries = []
        for token in ld:
            if token in ('-Bstatic','--Bstatic','-static'): static = True
            elif token in ('-Bdynamic','--Bdynamic'): static = False
            if token.startswith('-l'):
                name=token[2:]
                names=([name[1:]] if name.startswith(':') else
                       ['lib'+name+'.a'] if static else ['lib'+name+'.dll.a','lib'+name+'.a'])
                found=next((directory/name for directory in search for name in names if (directory/name).is_file()),None)
                need(found is not None,'resolved actual SDK/runtime library: '+token); lock(found)
                selected_libraries.append(dict(argument=token, static=static, input=pin(found)))
        result['selected_sdk_libraries'] = selected_libraries
        need(not unchanged(), 'closure changed during preflight')
        plan = dict(result, status='PINNED_PREFLIGHT', fixture_source=pin(root/FIXTURE), fixture_object=pin(build/fixture['output']),
                    helper_object=pin(build/helper['output']), compile_recipe=compile_command, link_recipe=link,
                    selected_linker_recipe=ld, locked=locked,
                    plants=[dict(name=n,old=o,new=v,expected_assertion=e) for n,o,v,e in specs])
        save(out/'PLAN.json',plan)
        if args.preflight_only:
            result['status']='PREFLIGHT_ONLY_NO_COMPILE_OR_TEST'
        else:
            # The actual already-built client must pass before private compilation.
            row,stdout,_=run([build/TARGET], 'canonical_positive', out/'cwd')
            need(row['exit_code']==0 and not row['timed_out'] and READY in stdout and PASS in stdout, 'canonical positive fixture failed; no plants permitted')
            for name,old,new,label in [('positive',None,None,None),*specs]:
                need(not unchanged(), 'locked input changed before private case')
                case=out/name; case.mkdir(); cpp=case/'notifications.cpp'; obj=case/'notifications.obj'; exe=case/TARGET
                cpp.write_text(source if old is None else source.replace(old,new,1),encoding='utf-8',newline='\n')
                c=list(compile_command)
                need(c.count('-o')==1 and c.count('-c')==1,'unique actual compile output/source arguments')
                c[c.index('-o')+1]=str(obj); c[c.index('-c')+1]=str(cpp)
                for flag in ('-MF','-MT','-MQ'):
                    if flag in c: c[c.index(flag)+1]=str(case/('notifications.d' if flag=='-MF' else 'notifications.obj'))
                checked(c,name+'_compile')
                need('-MF' in c, 'actual compile must expose dependency output')
                depfile=Path(c[c.index('-MF')+1])
                deptext=depfile.read_text().replace('\\\n',' ')
                need(': ' in deptext,'private compiler dependency delimiter')
                dependencies=[]
                for token in re.findall(r'(?:\\.|[^\s])+',deptext.split(': ',1)[1]):
                    dep=(build/re.sub(r'\\([ #:$\\])',r'\1',token)).resolve()
                    need(dep==cpp.resolve() or locked.get(str(dep))==sha(dep),
                         'actual private dependency must match pinned canonical closure: '+str(dep))
                    dependencies.append(pin(dep))
                l=list(link); l[l.index('-o')+1]=str(exe)
                for i,token in enumerate(l):
                    if token.startswith('-Wl,--out-implib,'): l[i]='-Wl,--out-implib,'+str(case/'isolated.dll.a')
                l.insert(l.index(fixture['output'])+1,str(obj))
                checked(l,name+'_link')
                before=pin(exe); row,stdout,stderr=run([exe],name+'_run',out/'cwd')
                okay=(not row['timed_out'] and READY in stdout and before==pin(exe) and not unchanged() and
                      ((row['exit_code']==0 and PASS in stdout) if old is None else
                       (row['exit_code']==1 and ('FAIL native renderer notifications: '+label) in stderr and PASS not in stdout)))
                cases.append(dict(name=name,status='PASS_EXPECTED_ASSERTION' if okay else 'FAIL_PRESERVED',expected_assertion=label,
                                  source=pin(cpp),object=pin(obj),binary=before,run=row,compiled_dependencies=dependencies))
                save(case/'RESULT.json',cases[-1]); print(name,cases[-1]['status'],flush=True)
                need(okay,'private case failed; retained without admission: '+name)
            result['status']='PASS_NOTIFICATION_HELPER_FALSIFICATION'
    except Exception as error:
        result['status']='FAIL_PRESERVED'; result['error']=str(error)
    result.update(cases=cases,commands=commands,locked=locked,changed_inputs=unchanged(),
                  source_plant_count=sum(c['name']!='positive' for c in cases),positive_count=sum(c['name']=='positive' for c in cases))
    if result['changed_inputs']: result['status']='FAIL_LOCKED_INPUTS_CHANGED'
    save(out/'RESULT.json',result)
    print(result['status'],flush=True)
    return 0 if result['status'] in ('PASS_NOTIFICATION_HELPER_FALSIFICATION','PREFLIGHT_ONLY_NO_COMPILE_OR_TEST') else 1

if __name__ == '__main__':
    sys.exit(main())
