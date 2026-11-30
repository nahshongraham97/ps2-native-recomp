"""Read-only saved-state context intake using the exact existing C++ v8 parser."""
from pathlib import Path
import hashlib,json,os,struct,subprocess
P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
F=P/'external/forks/ps2-native-recomp'
D=Path(__file__).parent/'saved-light-context01'
assert not D.exists();D.mkdir();(D/'temp').mkdir()
SOURCE=F/'tests/test_phase4_aot_equivalence.cpp'
text=SOURCE.read_text();section=text[text.index('struct OracleVuLayout {'):text.index('bool load_oracle_ee_vu(')]
assert 'vector_bytes()' in section and 'candidates != 1' in section and 'source_vu_regions(x)' in section
header='#include <algorithm>\n#include <cstdint>\n#include <cstring>\n#include <cstdio>\n#include <fstream>\n#include <iterator>\n#include <string>\n#include <vector>\n'
body=r'''
std::vector<std::uint8_t> read(const char* p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
std::uint32_t word(const std::vector<std::uint8_t>& b,std::size_t p){std::uint32_t n;std::memcpy(&n,b.data()+p,4);return n;}
int main(int argc,char**argv){
 for(int i=1;i<argc;++i){auto raw=read(argv[i]);OracleVuLayout x;std::string why;
  if(!parse_oracle_ee_vu_regions_v8(raw,x,why)){std::fprintf(stderr,"REFUSED %s: %s\n",argv[i],why.c_str());return 1;}
  if(i==1){auto bad=raw;bad[8]=9;OracleVuLayout y;
   if(parse_oracle_ee_vu_regions_v8(bad,y,why))return 3;
   bad=raw;bad[x.ipu_tag]='X';if(parse_oracle_ee_vu_regions_v8(bad,y,why))return 4;
   bad=raw;bad.insert(bad.begin()+x.ipu_tag,0);if(parse_oracle_ee_vu_regions_v8(bad,y,why))return 5;
   bad=raw;const auto n=word(raw,x.ipu_tag+8);const auto at=x.ipu_tag+12+n;
   bad.insert(bad.begin()+at,4,0);auto count=n+4;std::memcpy(bad.data()+x.ipu_tag+8,&count,4);
   if(!parse_oracle_ee_vu_regions_v8(bad,y,why)||y.gs_tag!=x.gs_tag+4||y.code1!=x.code1)return 6;
  }
  std::printf("{\"ordinal\":%d,\"ram\":%zu,\"scratch\":%zu,\"vu_tag\":%zu,\"ipu_tag\":%zu,\"gs_tag\":%zu,\"frame\":%llu,\"pc\":%u}\n",i-1,x.ram,x.scratch,x.vu_tag,x.ipu_tag,x.gs_tag,(unsigned long long)x.frame,word(raw,20+548));
 }
 return 0;
}
'''
cpp=D/'offline_v8_inspector.cpp';cpp.write_text(header+section+body)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
states=P.parent.parent/'milestone_work_verified_playable_20261110/games/mkarmageddon/disc/states'
paths=sorted(states.glob('*.state'));assert len(paths)==61
manifest_path=P/'launchers/oracle_original_manifest.json';manifest=json.loads(manifest_path.read_bytes())
pins=[]
for p in paths:
    old=manifest['games/mkarmageddon/disc/states/'+p.name]
    digest=sha(p);assert digest==old['sha256'] and p.stat().st_size==old['size']
    pins.append(dict(path=str(p),sha256=digest,bytes=p.stat().st_size))
C=P.parent/'dependencies/compiler/llvm-mingw-20261006-ucrt-x86_64'
env=os.environ.copy();env.update(TEMP=str(D/'temp'),TMP=str(D/'temp'),TMPDIR=str(D/'temp'),CLANG_MODULE_CACHE_PATH=str(D/'temp'))
env['PATH']=str(C/'bin')+os.pathsep+env.get('PATH','')
exe=D/'offline_v8_inspector.exe'
commands=[]
def run(argv,name):
    r=subprocess.run([str(x) for x in argv],cwd=D,env=env,capture_output=True,timeout=120)
    (D/(name+'.stdout.log')).write_bytes(r.stdout);(D/(name+'.stderr.log')).write_bytes(r.stderr)
    commands.append(dict(argv=[str(x) for x in argv],exit_code=r.returncode))
    assert r.returncode==0,(name,r.stderr.decode(errors='replace')[-1500:]);return r
run([C/'bin/clang++.exe','--target=x86_64-w64-windows-gnu','-std=c++20','-O2',cpp,'-o',exe],'build')
r=run([exe,*paths],'inspect')
layouts=[json.loads(line) for line in r.stdout.splitlines()];assert len(layouts)==61
rows=[]
for pin,layout in zip(pins,layouts):
    p=Path(pin['path'])
    with p.open('rb') as f:f.seek(layout['ram']);ram=f.read(33554432)
    def u32(a):return struct.unpack_from('<I',ram,a)[0]
    row=dict(**pin,layout=layout,globals={f'{a:08x}':f'{u32(a):08x}' for a in (0x64dea4,0x66008c,0x660090,0x6600a0,0x6600ac,0x64e010,0x64dff4)},applicability='IDENTITY_NOT_YET_AUTHENTICATED')
    obj=u32(0x6600a0)
    if 0<obj<=len(ram)-0x94:
        row['mko_object_words']={f'{a:02x}':f'{u32(obj+a):08x}' for a in range(0x4c,0x94,4)}
    rows.append(row)
result=dict(status='READ_ONLY_SOURCE_PARSER_61_STATE_INTAKE',parser_source=str(SOURCE),parser_sha256=sha(SOURCE),
            extracted_exact_section_sha256=hashlib.sha256(section.encode()).hexdigest(),harness_sha256=sha(cpp),binary_sha256=sha(exe),
            manifest_sha256=sha(manifest_path),commands=commands,parser_controls=['unsupported_version_refused','missing_IPU_refused','undeclared_VU_IPU_gap_refused','sized_IPU_vector_growth_preserves_code_moves_GS'],states=rows,
            oracle_processes=0,replays=0,savedstate_mutations=0)
(D/'INTAKE_RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
print('PARSED',len(rows),'states; modes',sorted({r['globals']['0064dea4'] for r in rows}))
for row in rows:print(Path(row['path']).name,row['globals'],row.get('mko_object_words',{}))
