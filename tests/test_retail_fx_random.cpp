#include "mka/retail_game_session.hpp"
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
 check(digest.finish()=="d83fe738d9443cc180ceb1ce321287054e2e67708a5f1b11312907ba9a28050e","independent original particle stream digest");
 RetailGameSessionFailure sf;auto session=NativeRetailGameSession::create(sf);check(bool(session),"actual Session");
 auto* first=session->fx_random(sf);auto* second=session->fx_random(sf);check(first&&first==second,"one shared Session particle stream");
 check(first->next_unit_mantissa(failure)==6201736u,"source ELF birth, first actual shared draw");
 bool raw_rejected=false,session_rejected=false;
 std::thread foreign([&]{RetailFxRandomFailure f;raw_rejected=!first->next_unit_mantissa(f)&&f.kind==RetailFxRandomError::wrong_thread;RetailGameSessionFailure g;session_rejected=!session->fx_random(g)&&g.kind==RetailGameSessionError::wrong_thread;});foreign.join();
 check(raw_rejected&&session_rejected,"foreign thread refuses before either shared state access");
 check(second->next_unit_mantissa(failure)==7012726u,"repeated borrower and rejected call do not reseed/consume");
 auto independent=NativeRetailGameSession::create(sf);auto* other=independent?independent->fx_random(sf):nullptr;
 check(other&&other!=first&&other->next_unit_mantissa(failure)==6201736u,"separate actual game Session owns its own source birth");
 RetailRandomFailure rf;auto* game=session->random(sf);auto* game_other=independent->random(sf);
 check(game&&game_other&&game->seed(1,rf)&&game_other->seed(1,rf),"actual separate rock streams");
 check(bool(first->next_unit_mantissa(failure))&&game->next(rf)==game_other->next(rf),"FX entropy never consumes the rock generator");
 std::printf("PASS native shared particle random %zu checks (4096 original stream words; source integer owner only)\n",checks);return 0;
}catch(const std::exception& e){std::fprintf(stderr,"FAIL native particle random: %s\n",e.what());return 1;}
