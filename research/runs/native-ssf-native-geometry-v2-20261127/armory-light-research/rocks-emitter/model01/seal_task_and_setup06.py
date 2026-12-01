from pathlib import Path
import json,hashlib,re,struct
O=Path(__file__).resolve().parent
def pin(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def local(n):return pin(O/n)
wordseal=json.loads((O/'ALL_CAPTURED_ORIGINAL_WORD_JOIN06.json').read_bytes());known={x['address']:x for x in wordseal['captures']}
addresses=['0012ec50','0012f100','0012e670','0012e4e0','002fefc0','002ff060','002ff210','002e2b80','002ec530','002ec700','002ecd10','002fc840','002e95f0','003015e0','003011d0']
assert all(x in known for x in addresses)
e=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\research\inputs\SLUS_214.10').read_bytes()
gnu=[]
for name,lo,hi in [('00122a10.main-task-window06.objdump.txt',0x122a10,0x122ac0),('002ff8d0.group-destructor-window.objdump.txt',0x2ff8d0,0x2ff9c8)]:
 p=O/name;rows=[]
 for line in p.read_text().splitlines():
  m=re.match(r'\s*([0-9a-f]+):\s*([0-9a-f]{8})\s+(.*)',line)
  if not m:continue
  a,w=int(m[1],16),int(m[2],16)
  if not lo<=a<hi:continue
  assert e[a-0x100000+256:a-0x100000+260]==struct.pack('<I',w);rows.append(dict(address=f'{a:08x}',word=f'{w:08x}',text=m[3]))
 assert [int(r['address'],16) for r in rows]==list(range(lo,hi,4))
 gnu.append(dict(input=pin(p),range=[f'{lo:08x}',f'{hi:08x}'],instructions=rows))
out=dict(status='SOURCE_FIXED_FX_TASK_AND_SMOKE_SETUP_CLOSURE',original_word_seal=local('ALL_CAPTURED_ORIGINAL_WORD_JOIN06.json'),source_functions={a:known[a] for a in addresses},additional_original_windows=gnu,
 task_birth=dict(producer='2FEFC0',constructor='12EC50(4)',constructor_field='task+D0=4',kind='00000032',priority='00007777',body='002ff060',root='0064df60',owned_data='12F100 t0=0; D0bit0false, emptyE8allowed',return_step='2FF060 returnsfloat1;NativeTaskStep::returned(1.0f), same body is called again after ordinary wait countdown'),
 live_gate=dict(root_order=['64DF60','64DF5C','sweep64DF5C','clear selected/current scalars'],main_position='Main122740 call122A78 after210570; before328CE0 then3152C0',bit2='Task+D0 bit2 retention only:12E670 does not read it for readiness/execution',ordinary_bits={'0':'required firstE8 data','3':'scaled wait','4':'pause/root-wait bypass','5':'script context'},fixed4='Only bit2 set. Ordinary inhibit gates apply; wait subtract1; no requiredE8 data/script hooks/bypass/scaledwait.',cleanup='Source current/bit2 guards preserve payload; global cancellation clears retention before real cleanup. Reuse native retention handling.'),
 minimal_native_policy='Source-tagged fixed FX32 producer can setretain_flag2=true atpublication. Admit onlythispolicy through BOTH registry dispatch and NativeRetailTaskExecution retain-flag check. Linkflags remain0; no numeric-kind substitute for sourceproducer tag. Preserve traversal/reentry/cleanup andallotherflagrefusals.',
 RU=dict(source='2E2B80 +2EC700 +2ECD10',flags='source renderflags5,primarymask172',half='primarymask20forces0.5',base='2E2B80 defaultsourceframe transform of PFX right/up; halfwidth21/2 andhalfheight32/2',packet_R='2EC700 negatesrightbecauseflagbit3=0 =>-10.5 source-right basis',packet_U='2EC530 returns true becauseprimarymask40 rotation; noUnegation=>+16 source-up basis',setup='2ECD10 setupqwords5/6 carryR/U; theirw=64 actualtexturewidth/height; f12/f13carryframe21/32',micro='530900 loadsR/U; diagonalrotationandfourcornerstrip inSMOKE_STATIC_PACKET04; sourceUVorigin/framewidthheight dividedby actualtexture64',diagnostic_limit='Native typedcamera basis is explicitlydiagnostic unlessactualsourceframe matrixbindingproven. NooriginalVU/rasterequivalence.'),
 asset_ingress=local('SMOKE_ASSET_INGRESS06.json'),texture_atlas=local('SMOKE_TEXTURE_ATLAS06.json'),reference=pin(O/'reference05/REFERENCE_RESULT.json'),independent_reference_check=pin(O/'reference05/INDEPENDENT_CHECK.json'),model_status=local('SERVER_STATUS_AFTER_REFERENCE06.json'),canonical_edits=0,canonical_builds=0,private_reference_compiles=1,model_inference_requests=0,oracle_runs=0)
(O/'FX_TASK_AND_SMOKE_SETUP06.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(dict(receipt=local('FX_TASK_AND_SMOKE_SETUP06.json'),word_seal_functions=wordseal['total_functions'],word_seal_words=wordseal['total_words'])))
