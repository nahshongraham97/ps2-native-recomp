from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent;F=Path('C:/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/external/forks/ps2-native-recomp');ref=R/'model01/reference05/raw-stream.private.bin'
raw=ref.read_bytes();assert len(raw)==4096*12 and hashlib.sha256(raw).hexdigest()=='6d4746ba3cdcd452021d4568b5140a8174c93cfd3e39b41ac3a444739abf6594'
mantissas=[r[1]for r in struct.iter_unpack('<III',raw)];digest=hashlib.sha256(b''.join(struct.pack('<I',m)for m in mantissas)).hexdigest()
source='''#include "mka/retail_game_session.hpp"
#include "native_test_sha256.hpp"
#include <cstdio>
#include <stdexcept>
#include <thread>
using namespace mka::retail;
namespace {
std::size_t checks{};
void check(bool b,const char* why){++checks;if(!b)throw std::runtime_error(why);}
void add(NativeTestSha256& digest,std::uint32_t word){
 const std::array<unsigned char,4> le{static_cast<unsigned char>(word),static_cast<unsigned char>(word>>8),static_cast<unsigned char>(word>>16),static_cast<unsigned char>(word>>24)};digest.add(le.data(),le.size());
}
}
int main()try{
 // Expected digest is the mantissa-column projection of4096unchanged original
 // AOT2E3AA0 calls, frozen privately. No reference implementation lives here.
 NativeRetailFxRandom stream;RetailFxRandomFailure failure;NativeTestSha256 digest;
 for(unsigned i=0;i<4096;++i){auto m=stream.next_unit_mantissa(failure);check(m&&*m<0x800000u&&failure.kind==RetailFxRandomError::none,"bounded source mantissa");add(digest,*m);}
 check(digest.finish()=="EXPECTED_DIGEST","independent original particle stream digest");
 RetailGameSessionFailure sf;auto session=NativeRetailGameSession::create(sf);check(bool(session),"actual Session");
 auto* first=session->fx_random(sf);auto* second=session->fx_random(sf);check(first&&first==second,"one shared Session particle stream");
 check(first->next_unit_mantissa(failure)==FIRST_WORDu,"source ELF birth, first actual shared draw");
 bool raw_rejected=false,session_rejected=false;
 std::thread foreign([&]{RetailFxRandomFailure f;raw_rejected=!first->next_unit_mantissa(f)&&f.kind==RetailFxRandomError::wrong_thread;RetailGameSessionFailure g;session_rejected=!session->fx_random(g)&&g.kind==RetailGameSessionError::wrong_thread;});foreign.join();
 check(raw_rejected&&session_rejected,"foreign thread refuses before either shared state access");
 check(second->next_unit_mantissa(failure)==SECOND_WORDu,"repeated borrower and rejected call do not reseed/consume");
 auto independent=NativeRetailGameSession::create(sf);auto* other=independent?independent->fx_random(sf):nullptr;
 check(other&&other!=first&&other->next_unit_mantissa(failure)==FIRST_WORDu,"separate actual game Session owns its own source birth");
 RetailRandomFailure rf;auto* game=session->random(sf);auto* game_other=independent->random(sf);
 check(game&&game_other&&game->seed(1,rf)&&game_other->seed(1,rf),"actual separate rock streams");
 check(bool(first->next_unit_mantissa(failure))&&game->next(rf)==game_other->next(rf),"FX entropy never consumes the rock generator");
 std::printf("PASS native shared particle random %zu checks (4096 original stream words; source integer owner only)\\n",checks);return 0;
}catch(const std::exception& e){std::fprintf(stderr,"FAIL native particle random: %s\\n",e.what());return 1;}
'''.replace('EXPECTED_DIGEST',digest).replace('FIRST_WORD',str(mantissas[0])).replace('SECOND_WORD',str(mantissas[1]))
p=F/'tests/test_retail_fx_random.cpp';assert not p.exists();p.write_text(source,newline='\n')
out=dict(status='AUTHORED_EXPECTATIONS_FROM_FROZEN_ORIGINAL_STREAM_NOT_RUN',input_sha256=hashlib.sha256(raw).hexdigest(),mantissa_projection_sha256=digest,reference_result_sha256=hashlib.sha256((R/'model01/reference05/REFERENCE_RESULT.json').read_bytes()).hexdigest(),test_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),original_calls=4096,provenance='Original reference was after raw integer owner authoring but before bounded floating mapping candidate. Native raw owner is tested against original outputs, not claimed frozen-reference-before-authoring.')
(R/'FX_RAW_TEST_EXPECTATION01.json').write_text(json.dumps(out,indent=2)+'\n',newline='\n');print(out['status'],digest)
