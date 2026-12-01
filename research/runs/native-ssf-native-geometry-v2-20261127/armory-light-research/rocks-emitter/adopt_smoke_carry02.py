from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;F=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/external/forks/ps2-native-recomp');B=R/'smoke-program01';O=R/'adopted-program-firstdraft01';O.mkdir()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
rows=[('runtime/include/mka/retail_armory_smoke_program.hpp','559298207b82191eebe82ae5e6a8a3b30b4591664e8d04f5f96b2e949cf18e41','626b248dad67cb04bda5eb4050690f1267724a1a8d53107176dd3000bd45bac9'),('runtime/src/native/retail_armory_smoke_program.cpp','57ab2069e9cb9c06b4fe1e05db2cf319a4017fc8a274bbe66d926063ff4cdea0','964fbd558529e1f2967293ce4b8d09ec39f787f9fe40db4980523fe19a00c6f6'),('tests/test_retail_armory_smoke_program.cpp','558ee59b15c5bbb1c84cfd295d2cb9d22b6c8935322c168fa58fa00324a61596','637e47ecfb487ab797b0075a1773dc6bb997787ef886d526d5497e082171e5da')]
for rel,old,new in rows:assert sha(F/rel)==old and sha(B/'proposal'/rel)==new
preserved=[]
for rel,old,new in rows:
 archive=O/rel;archive.parent.mkdir(parents=True,exist_ok=True);archive.write_bytes((F/rel).read_bytes());assert sha(archive)==old;preserved.append(pin(archive))
for rel,old,new in rows:(F/rel).write_bytes((B/'proposal'/rel).read_bytes())
out=dict(status='CORRECTED_SOURCE_DOMAIN_ADOPTED_CONNECTED_BUILD_PENDING',previous_main_bytes=preserved,current=[pin(F/rel)for rel,old,new in rows],evidence=pin(B/'corrected-comparison02/CORRECTED_CARRY_COMPARISON.json'),reason='Original source epsilon permits carry in(-1,epsilon], including smallpositive residues. First candidate validation refused those valid continuations.37new original controls froze before correcting candidate. Prior58,720,256range and728case measurements retained with their limits; corrected765cases x3hostroundingmodes passed privately.',chronology='Initial main adoption crossed reviewer notification; firstdraft was not connected-built/committed/pushed or called verified by root. Both versions retained;no earlierreceipt hash repinned.',ledger_delta=0)
(R/'SMOKE_PROGRAM_ADOPTION02.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n')
p=F/'research/runs/native-ssf-native-geometry-v2-20261127.json';d=json.loads(p.read_bytes());d['native_armory_rocks_emitter_20261130']['smoke_program_correction']=out;p.write_text(json.dumps(d,indent=2)+'\n',newline='\n');print(out['status'])
