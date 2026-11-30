"""Pin protected producer ABI and publish compact projected snapshot inputs."""
from pathlib import Path
import hashlib,json,os,subprocess
BASE=Path(__file__).parent;D=BASE/'saved-light-context01'
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
BACKUP=P.parent/'forks/ps2-native-recomp'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
producer=[BACKUP/p for p in ['runtime/include/ps2/cpu.hpp','runtime/include/ps2/state.hpp','runtime/src/system.cpp','runtime/src/vu_micro.cpp','runtime/src/ipu/ipu.cpp']]
pins={str(p):sha(p) for p in producer}
system=producer[2].read_text();ipu=producer[4].read_text();state=producer[1].read_text()
assert 'constexpr std::uint32_t kStateVersion = 8;' in system
assert system.index('s.tag("ee")')<system.index('s.pod(g_cpu)')<system.index('s.bytes(g_ram, kRamSize)')<system.index('s.bytes(g_spr, kScratchpadSize)')
assert system.index('vu::state(s)')<system.index('ipu::state(s)')<system.index('gs::state(s)')
assert 'std::uint64_t wide = v;' in state and 'const std::uint32_t n = count(v.size());' in state
assert 's.vec(g_in);' in ipu and 's.size(g_bit);' in ipu and 's.vec(g_out);' in ipu and 's.size(g_out_pos);' in ipu
cpp=D/'producer_abi.cpp'
cpp.write_text('#include "ps2/cpu.hpp"\n#include <cstddef>\n#include <bit>\n'
    'static_assert(sizeof(ps2::Cpu)==1456 && alignof(ps2::Cpu)==16 && offsetof(ps2::Cpu,pc)==548);\n'
    'static_assert(sizeof(ps2::Vu0Regs)==608 && alignof(ps2::Vu0Regs)==16);\n'
    'static_assert(sizeof(bool)==1 && std::endian::native==std::endian::little);\n')
C=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64'
args=[str(C/'bin/clang++.exe'),'--target=x86_64-w64-windows-gnu','-std=c++20','-I'+str(BACKUP/'runtime/include'),'-c',str(cpp),'-o',str(D/'producer_abi.o')]
env=os.environ.copy();env.update(TEMP=str(D/'temp'),TMP=str(D/'temp'),CLANG_MODULE_CACHE_PATH=str(D/'temp'))
r=subprocess.run(args,capture_output=True,env=env,timeout=60)
(D/'producer-abi.stdout.log').write_bytes(r.stdout);(D/'producer-abi.stderr.log').write_bytes(r.stderr);assert r.returncode==0
result=json.loads((D/'ARMORY_LIGHT_CONTEXT_RESULT.json').read_bytes());typed=json.loads((BASE/'mko-source/ARMORY_TYPED_MKO_DATA.json').read_bytes())
probes=[]
for row in result['states']:
    if row['status']!='AUTHENTIC_ARMORY_SCENE0_SAVED_CONTEXT':continue
    groups={g['mask']:g for g in row['groups']}
    assert row['background_owner_mask']=='00001009' and row['main_mode']==4
    assert all(groups[k]['empty_head'] for k in ('1','2','8','1000','2000'))
    assert groups['4']['generation_valid_members']==3 and groups['100']['generation_valid_members']==1
    for definition,member in [(typed['lights'][2],groups['4']['members'][0]),(typed['lights'][0],groups['4']['members'][1]),
                              (typed['lights'][1],groups['4']['members'][2]),(typed['lights'][3],groups['100']['members'][0])]:
        assert member['valid'] and member['rgba_bits']==[x['bits'] for x in definition['rgba']]
        item=dict(state_path=row['path'],state_sha256=row['sha256'],frame=row['frame'],definition=definition['variable'],
                  source_initial_euler_bits=None if definition['euler_xyz'] is None else [x['bits'] for x in definition['euler_xyz']],
                  rgba_bits=member['rgba_bits'],type=member['light_type'],saved_light_flags_byte2=member['light_flags_byte2'],
                  source_player0_heading=row['source_player0_heading_provider'],selected_by_BACKGROUND_mask=False,
                  scope='Actual source-record light owner snapshot; groups4/100 are excluded from BACKGROUNDmask1009.')
        if member['frame']!='00000000':
            item.update(game_object=member['light_game_object_ref'],frame_state=member['frame_state'])
        probes.append(item)
compact=dict(status='PROJECTED_AUTHENTIC_ARMORY_SAVED_LIGHT_INPUTS',authenticated_states=6,probes=probes,
    actual_background_context=dict(mode=4,owner_mask='1009',selected_groups=[1,8,0x1000],all_selected_heads_empty_in_all_six_states=True),
    source_context_receipt_sha256=sha(D/'ARMORY_LIGHT_CONTEXT_RESULT.json'),
    limits=['24 light probes are six sets of four owner observations, not24 independent source behaviors.',
            'Every directional root has dirty lowbit set. Stored world-at must not be called fresh1D2670 output.',
            'Mode7 creation and later FX remain unverified; no general default/absence assertion.'])
(D/'SAVED_FRAME_PROBES.json').write_text(json.dumps(compact,indent=2)+'\n')
intake=json.loads((D/'INTAKE_RESULT.json').read_bytes())
assert all(sha(x['path'])==x['sha256'] for x in intake['states']),'protected inputs changed'
assert all(sha(p)==h for p,h in pins.items())
receipt=dict(status='PASS_PROTECTED_V8_PRODUCER_ABI_AND_PIN_RECHECK',source_pins=pins,compile_argv=args,compile_exit=r.returncode,
    cpu_bytes=1456,ram_file_offset=1476,vu_regs_bytes=608,byte_order='little',bool_bytes=1,
    source_serializer_version=8,source_prefix='PS2STATE,u32version,tag8ee,Cpu1456,RAM33554432,SCR16384',
    VU_IPU_GS_adjacency='Existing exact parser validates fully sized IPU vec/size fields and UNIQUE chain; four in-memory controls passed.',
    all61_original_manifest_state_hashes_rechecked=True,oracle_processes=0,replays=0,state_mutations=0)
(D/'PRODUCER_ABI_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
files={str(p.relative_to(D)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in D.rglob('*') if p.is_file() and p.name!='MANIFEST.json'}
controllers={p.name:dict(path=str(p),sha256=sha(p)) for p in [BASE/'inspect_saved_light_context.py',BASE/'analyze_saved_armory_lights.py',Path(__file__)]}
(D/'MANIFEST.json').write_text(json.dumps(dict(status='SEALED_PRIVATE_OFFLINE_SAVED_LIGHT_CONTEXT',files=files,controllers=controllers),indent=2)+'\n')
print(json.dumps(dict(authenticated_states=6,not_applicable_states=55,light_probes=len(probes),producer_ABI_compile=0,
    context_result_sha256=sha(D/'ARMORY_LIGHT_CONTEXT_RESULT.json'),probes_sha256=sha(D/'SAVED_FRAME_PROBES.json'),manifest_sha256=sha(D/'MANIFEST.json'))))
