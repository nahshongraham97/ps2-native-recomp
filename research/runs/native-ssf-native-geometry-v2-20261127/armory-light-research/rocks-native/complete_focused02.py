from pathlib import Path
import hashlib,json,os,subprocess,time
R=Path(__file__).resolve().parent
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp';B=R/'build';O=R/'focused-02';O.mkdir()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=Path(p).stat().st_size,sha256=sha(p))
def read(p):return json.loads(p.read_bytes())
def save(p,j):p.write_text(json.dumps(j,indent=2)+'\n',newline='\n')
previous=read(R/'focused-01/COMMANDS.json')
assert len(previous)==10 and all(c['exit_code']==0 for c in previous[:-1])
assert previous[-1]['exit_code']==1 and previous[-1]['argv']==[str(B/'test_native_retail_random.exe')]
save(R/'focused-01/FAILURE.json',dict(status='RUNNER_MISSING_FROZEN_RANDOM_TSV_ARGUMENT',build_passed=True,
     native_component_failures=0,completed_unchanged_clients=7,failed_command=previous[-1],
     correction='Supply the already-pinned original random TSV; rerun only this refused invocation and the not-yet-run new adapter test. Preserve all earlier passed clients/build/source snapshots.'))
sources=read(R/'focused-01/SOURCES_BEFORE.json')
assert all(sha(F/p)==h for p,h in sources.items())
vector=P/'research/runs/native-retail-startup-20261120/connected-retail-entry-01/native-retail-random-12/reference-01/reference-vectors.tsv'
assert sha(vector)=='4077398fe5d5a4917c97c58c4204f31f4a8a1579a44d25aa4be8a26aed951f94'
env={k:v for k,v in os.environ.items()if not k.startswith(('PS2_','MKA_','SDL_'))}
temp=O/'temp';temp.mkdir()
env.update(TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp),PYTHONDONTWRITEBYTECODE='1',SDL_AUDIODRIVER='dummy')
env['PATH']=str(P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64/bin')+os.pathsep+str(B)+os.pathsep+env['PATH']
commands=previous[:-1]
for name,args in [('test_native_retail_random',[vector]),('test_native_retail_armory_rocks_random',[])]:
    exe=B/(name+'.exe');before=pin(exe);start=time.monotonic()
    with (O/(name+'.stdout.log')).open('xb')as out,(O/(name+'.stderr.log')).open('xb')as err:
        x=subprocess.run([str(exe),*map(str,args)],cwd=O,env=env,stdout=out,stderr=err,timeout=120,creationflags=subprocess.CREATE_NO_WINDOW)
    after=pin(exe)
    row=dict(argv=[str(exe),*map(str,args)],exit_code=x.returncode,seconds=time.monotonic()-start,
             stdout=pin(O/(name+'.stdout.log')),stderr=pin(O/(name+'.stderr.log')),binary_before_run=before,binary_after_run=after)
    commands.append(row);save(O/'COMMANDS.json',commands)
    assert x.returncode==0 and before==after,(name,x.returncode)
    print(name,'PASS',flush=True)
assert all(sha(F/p)==h for p,h in sources.items())
save(O/'RESULT.json',dict(status='PASS_NATIVE_ARMORY_DEPENDENCIES_ONLY',commands=commands,component_clients=9,
     measured_build=pin(R/'focused-01/BUILD.json'),source_snapshot=pin(R/'focused-01/SOURCES_BEFORE.json'),source_changes=[],
     frozen_integer_random_vectors=pin(vector),retained_prior_passes=7,new_corrected_invocations=2,
     earlier_wrapper_failure=pin(R/'focused-01/FAILURE.json'),game_run=False,audio='NONE',frames=0,whole_game_acceptance='OPEN',native_credit_added=0))
print('PASS_ALL_NINE_NATIVE_DEPENDENCY_CLIENTS',flush=True)
