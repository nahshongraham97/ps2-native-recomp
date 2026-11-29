#include "mka/retail_ssf_animation.hpp"
#include "mka/retail_ssf_bundle.hpp"
#include "mka/retail_file_paths.hpp"
#include "mka/content_volume.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <limits>
#include <map>
#include <new>
#include <stdexcept>
#include <vector>
using namespace mka::retail;
namespace { thread_local long fail_after=-1;thread_local std::ptrdiff_t live_allocations=0;std::size_t checks=0; }
void* operator new(std::size_t n){if(fail_after==0)throw std::bad_alloc();if(fail_after>0)--fail_after;if(auto p=std::malloc(n?n:1)){++live_allocations;return p;}throw std::bad_alloc();}
void operator delete(void* p) noexcept {if(p){--live_allocations;std::free(p);}}
void operator delete(void* p,std::size_t) noexcept {::operator delete(p);}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete[](void* p) noexcept {::operator delete(p);}
void operator delete[](void* p,std::size_t) noexcept {::operator delete(p);}
namespace {
void check(bool ok,const char* why){++checks;if(!ok){std::fprintf(stderr,"MKA_ASSERTION: %s\n",why);throw std::runtime_error(why);}}
using Bytes=std::vector<std::byte>;
void word(Bytes& b,std::size_t at,std::uint32_t v){for(unsigned i=0;i<4;++i)b.at(at+i)=std::byte(v>>(i*8));}
void half(Bytes& b,std::size_t at,std::uint16_t v){b.at(at)=std::byte(v);b.at(at+1)=std::byte(v>>8);}
Bytes constructed(){
    Bytes b(112);b[0]=std::byte{'M'};b[1]=std::byte{'K'};b[2]=std::byte{'A'};b[3]=std::byte{11};b[4]=std::byte{'T'};
    word(b,24,65536);word(b,28,1);word(b,60,1);word(b,64,0x0003ffff);word(b,68,84);word(b,80,100);
    // The remaining twelve bytes are not track storage; they remain opaque.
    half(b,84,0x8000);half(b,86,0x8000);half(b,88,0);half(b,90,0x7fff);
    half(b,92,0xffff);half(b,94,0x7fff);half(b,96,0xffff);half(b,98,0);
    return b;
}
Bytes named_section(){
    const auto clip=constructed();Bytes b(44+64+clip.size());
    word(b,0,0x53454320);word(b,4,4);word(b,16,1);word(b,24,static_cast<std::uint32_t>(b.size()));
    word(b,28,3);word(b,32,44);word(b,36,static_cast<std::uint32_t>(b.size()-44));
    const std::size_t at=44;word(b,at,0x53454320);word(b,at+4,4);word(b,at+8,3);word(b,at+16,2);word(b,at+20,4);word(b,at+24,static_cast<std::uint32_t>(b.size()-44));
    word(b,at+28,5);word(b,at+32,64);word(b,at+36,static_cast<std::uint32_t>(clip.size()));word(b,at+44,5);word(b,at+56,2);
    b[at+60]=std::byte{'A'};b[at+62]=std::byte{'B'};std::copy(clip.begin(),clip.end(),b.begin()+at+64);return b;
}
void section_units(){
    auto input=named_section();RetailSsfBundleFailure f;auto b=NativeRetailSsfBundle::parse(input,f);check(bool(b),"constructed animation outer valid");
    auto s=b->open_animation_section(0,f);check(s&&s->records().size()==2,"constructed animation named table valid");
    auto clip=s->resource("A",f);check(clip&&clip->bytes().size()==112,"named type5 exact declared extraction");
    check(!s->resource("B",f)&&f.kind==RetailSsfBundleError::missing_payload,"empty animation directory slot is not a clip");
    check(!b->open_art_section(0,f),"animation outer section cannot be opened as art");
    const auto reject=[&](std::size_t at,std::uint32_t v,const char* why){auto x=input;word(x,at,v);auto root=NativeRetailSsfBundle::parse(std::move(x),f);check(bool(root),"malformed inner retains bounded outer");check(!root->open_animation_section(0,f),why);};
    reject(44,0,"animation SEC magic rejected");reject(48,5,"animation SEC version rejected");reject(52,1,"animation SEC class rejected");
    reject(60,0xffffffff,"animation section table overflow rejected");reject(64,0xffffffff,"animation name table overflow rejected");reject(68,0,"animation declared size rejected");
    reject(76,1,"animation payload metadata overlap rejected");reject(80,0xffffffff,"animation record extent overflow rejected");reject(84,0xffffffff,"animation name offset rejected");
    auto overlap=input;word(overlap,44+48,64);word(overlap,44+52,112);auto root=NativeRetailSsfBundle::parse(std::move(overlap),f);check(root&&!root->open_animation_section(0,f),"overlapping animation records rejected");
    auto name=input;name[44+63]=std::byte{'X'};auto bad=NativeRetailSsfBundle::parse(std::move(name),f);check(bad&&!bad->open_animation_section(0,f),"unterminated animation name rejected");
}
void units(){
    std::puts("MKA_INPUT_READY");std::fflush(stdout);
    section_units();
    auto b=constructed();RetailSsfAnimationFailure f;auto a=decode_retail_ssf_animation(b,f);
    check(bool(a),"constructed sparse keys decode");
    check(a->tracks.size()==1&&a->tracks[0].node_id==65535&&a->tracks[0].target_model==3,"source target is low16 plus independent model selector");
    const auto& k=a->tracks[0].keyframes;
    check(k.size()==2&&k[0].time==32768&&k[1].time==65535,"unsigned LHU key times retained");
    check(k[0].translation==std::array<float,3>{-32,0,32767.0f/1024}&&k[1].translation[1]==-1.0f/1024,"signed translation width and dequantization");
    auto offset=b;word(offset,48,0x7fffffff);word(offset,52,0x80000000);word(offset,56,0x55555555);
    auto no_add=decode_retail_ssf_animation(offset,f);
    check(no_add&&no_add->tracks[0].keyframes[0].translation==k[0].translation,"opaque header words do not invent root translation");
    auto sample=evaluate_retail_ssf_animation(*a,32768,f);
    check(sample&&sample->at(0).translation==k[0].translation,"exact sparse key bypasses interpolation");
    sample=evaluate_retail_ssf_animation(*a,49151.5f,f);
    check(sample&&sample->at(0).translation[0]==(-32.0f+32767.0f/1024)*0.5f,"source first-weight translation interpolation");
    auto rotation=b;word(rotation,60,4);word(rotation,24,11);half(rotation,84,0);half(rotation,86,0x800);half(rotation,88,0);half(rotation,90,0);
    half(rotation,92,10);half(rotation,94,0);half(rotation,96,0x80);half(rotation,98,0);
    auto ra=decode_retail_ssf_animation(rotation,f);check(bool(ra),"constructed packed rotation decodes");
    auto rq=evaluate_retail_ssf_animation(*ra,8,f);
    check(rq&&std::bit_cast<std::uint32_t>(rq->at(0).rotation[0])==0xbe9e36e2u&&std::bit_cast<std::uint32_t>(rq->at(0).rotation[1])==0xbf737930u,"source polynomial rotation and time weight preserve exact constructed vector");
    std::puts("MKA_UNIT_READY");
    for(std::size_t n=0;n<84;++n){auto x=std::span<const std::byte>(b).first(n);check(!decode_retail_ssf_animation(x,f),"truncated header or directory refused");}
    const auto bad=[&](std::size_t at,std::uint32_t value,const char* why){auto x=b;word(x,at,value);check(!decode_retail_ssf_animation(x,f),why);};
    bad(0,0,"non-MKA texture input refused");bad(3,0x31,"unadmitted version refused");bad(24,0,"zero duration refused");bad(28,0xffffffff,"directory overflow refused");
    bad(68,76,"payload overlapping directory refused");bad(80,0xffffffff,"terminal out of record refused");bad(80,84,"empty or reversed track refused");bad(80,99,"partial eight-byte record refused");bad(60,6,"unproved track6 is explicit unsupported type");
    auto backwards=b;half(backwards,92,0x7000);check(!decode_retail_ssf_animation(backwards,f),"decreasing key time refused");
    auto duplicate=b;half(duplicate,92,0x8000);check(!decode_retail_ssf_animation(duplicate,f),"duplicate key time refused");
    auto packed=*a;packed.format_flags|=1;check(!evaluate_retail_ssf_animation(packed,0,f)&&f.kind==RetailSsfAnimationError::unsupported_sampling_mode,"unadmitted frame-packed sampler refused");
    check(!evaluate_retail_ssf_animation(*a,std::numeric_limits<float>::quiet_NaN(),f),"NaN query refused");
    auto nan=*a;nan.tracks[0].keyframes[0].translation[0]=std::numeric_limits<float>::quiet_NaN();check(!evaluate_retail_ssf_animation(nan,0,f),"NaN constructed key refused");
    auto inf=*a;inf.tracks[0].keyframes[0].rotation[2]=std::numeric_limits<float>::infinity();check(!evaluate_retail_ssf_animation(inf,0,f),"nonfinite constructed quaternion refused");
    std::size_t cuts=0;bool complete=false;
    for(long n=0;n<100;++n){const auto baseline=live_allocations;{fail_after=n;auto v=decode_retail_ssf_animation(b,f);fail_after=-1;if(v){complete=true;}else{check(f.kind==RetailSsfAnimationError::allocation,"allocation prefix named error");++cuts;}}check(live_allocations==baseline,"allocation failure leaves zero live allocations");if(complete)break;}
    check(complete&&cuts>=2,"all decoder allocation prefixes exercised");
    std::printf("MKA_UNIT_COMPLETE allocation_cuts=%zu\n",cuts);
}
std::uint64_t fnv(std::span<const std::byte> b){std::uint64_t h=14695981039346656037ull;for(auto x:b)h=(h^std::to_integer<unsigned>(x))*1099511628211ull;return h;}
void corpus(const std::filesystem::path& root){
    mka::content::ContentVolumeFailure vf;auto volume=mka::content::NativeContentVolume::open(root,vf);check(bool(volume),"open original native content root");
    RetailFilePathFailure pf;auto paths=NativeRetailFilePaths::create(pf);auto file=paths?paths->open(*volume,"/game/mkda.pak",pf):std::nullopt;check(bool(file),"open original PAK read-only");
    RetailArchiveFailure af;auto pak=NativeRetailArchive::open(std::move(*file),af);check(bool(pak)&&pak->member_count()==245,"245 actual members");
    std::size_t sections=0,records=0,empty=0,nonempty=0,decoded=0,unsupported=0,selector_clips=0,selector_keys=0,sampled_selector_clips=0;bool selected=false;std::map<std::string,std::size_t> refusals;
    for(std::size_t mi=0;mi<pak->member_count();++mi){
        RetailSsfBundleFailure bf;auto bundle=NativeRetailSsfBundle::open(*pak,mi,bf);check(bool(bundle),"actual bounded SSF member");
        for(std::size_t si=0;si<bundle->sections().size();++si){if(bundle->sections()[si].raw_type!=3)continue;
            ++sections;auto section=bundle->open_animation_section(si,bf);check(bool(section),"actual named SEC4 class3 animation directory");
            for(std::size_t ri=0;ri<section->records().size();++ri){const auto& rec=section->records()[ri];++records;check(rec.raw_type==5,"actual class3 records are type5");
                if(!rec.payload_offset&&!rec.raw_word_08){++empty;continue;}
                ++nonempty;auto resource=section->resource(ri,bf);check(bool(resource),"actual bounded type5 payload");
                const auto b=resource->bytes();check(b.size()>=4&&b[0]==std::byte{'M'}&&b[1]==std::byte{'K'}&&b[2]==std::byte{'A'}&&b[3]==std::byte{11},"actual type5 payload MKA v0B identity");
                RetailSsfAnimationFailure f;auto a=decode_retail_ssf_animation(b,f);
                if(a)++decoded;else {++unsupported;++refusals[f.operation];if(f.kind!=RetailSsfAnimationError::unsupported_track_type&&unsupported<10)std::printf("MKA_REFUSAL member=%zu section=%zu record=%zu kind=%d operation=%s offset=%zu\n",mi,si,ri,int(f.kind),f.operation,f.offset);check(f.kind!=RetailSsfAnimationError::none,"corpus refusal is named");}
                if(a&&std::any_of(a->tracks.begin(),a->tracks.end(),[](const auto& t){return t.track_type==5;})){
                    ++selector_clips;float begin=0,end=std::numeric_limits<float>::infinity();
                    for(std::size_t ti=0;ti<a->tracks.size();++ti){const auto& t=a->tracks[ti];if(t.track_type!=5)continue;
                        begin=std::max(begin,float(t.selector_keys.front().time));end=std::min(end,float(t.selector_keys.back().time));
                        const std::size_t data=std::to_integer<unsigned>(b[68+ti*12])|(std::to_integer<unsigned>(b[69+ti*12])<<8)|
                            (std::to_integer<unsigned>(b[70+ti*12])<<16)|(std::size_t(std::to_integer<unsigned>(b[71+ti*12]))<<24);
                        for(std::size_t ki=0;ki<t.selector_keys.size();++ki){const auto at=data+ki*4;const auto& key=t.selector_keys[ki];++selector_keys;
                            check(key.time==(std::to_integer<unsigned>(b[at])|(std::to_integer<unsigned>(b[at+1])<<8))&&
                                key.marker_low==std::to_integer<unsigned>(b[at+2])&&key.selector==std::to_integer<unsigned>(b[at+3]),"authentic four-byte selector fields match original payload");}
                    }
                    check(begin<=end,"authentic selector tracks have a shared query extent");
                    auto frame=sample_retail_ssf_animation_frame(*a,begin,f);check(frame&&frame->size()==a->tracks.size(),"complete ordered real type1/4/5 frame retains controls");
                    for(std::size_t ti=0;ti<a->tracks.size();++ti)check(std::holds_alternative<RetailMkaSelectorSample>((*frame)[ti])==(a->tracks[ti].track_type==5),"authentic channel directory order preserved");
                    check(!evaluate_retail_ssf_animation(*a,begin,f)&&f.kind==RetailSsfAnimationError::unbound_linked_animation_control,"real selector clip cannot enter pose-only production path");++sampled_selector_clips;
                }
                if(mi==3&&si==9&&ri==0){
                    check(rec.name=="CHAR_ANI_1__PT_ASHRAH_1"&&fnv(b)==0x25b0d4aec5b0520dull,"selected authentic Ashrah payload hash and directory name");
                    check(a&&a->name=="PT_ashrah_1.mka"&&a->duration_frames==46&&a->tracks.size()==26,"selected authentic Ashrah MKA shape");
                    check(a->tracks[0].keyframes[0].translation==std::array<float,3>{65.0f/1024,1062.0f/1024,-63.0f/1024},"selected source root key words without invented header addition");
                    const auto& q=a->tracks[1].keyframes[0].rotation;
                    check(q==std::array<float,4>{204.0f/2048,-580.0f/2048,-7.0f/2048,1954.0f/2048},"selected original signed12 packed quaternion, no conjugation or normalization");
                    auto t0=evaluate_retail_ssf_animation(*a,0,f),t1=evaluate_retail_ssf_animation(*a,23,f);check(t0&&t1,"authentic sparse keysets evaluate at t0 and t1");
                    std::size_t changed=0;for(std::size_t n=0;n<t0->size();++n)changed+=((*t0)[n].rotation!=(*t1)[n].rotation||(*t0)[n].translation!=(*t1)[n].translation);
                    check(changed>10,"authentic source keysets change across t0 and t1");selected=true;
                    std::printf("MKA_SELECTED member=3 section=9 record=0 bytes=%zu tracks=%zu changed_tracks=%zu t0=0 t1=23\n",b.size(),a->tracks.size(),changed);
                }
            }
        }
    }
    check(selected,"selected clip reached through directory without signature scanning");
    check(sections==687&&records==156850&&empty==112885&&nonempty==43965,"full named-directory census exact denominators");
    check(decoded==37861&&unsupported==6104,"full type1/4/5 data decode and named refusal counts");
    check(selector_clips==30339&&sampled_selector_clips==selector_clips,"entire largest group sampled without dropping its controls");
    std::printf("MKA_SELECTOR_CORPUS clips=%zu sampled=%zu keys_checked=%zu production_pose_admissions=0\n",selector_clips,sampled_selector_clips,selector_keys);
    for(const auto& [op,n]:refusals)std::printf("MKA_REFUSAL_GROUP count=%zu operation=%s\n",n,op.c_str());
    std::printf("MKA_FULL_CENSUS members=245 sections=%zu records=%zu empty=%zu nonempty=%zu sparse_keys_decoded=%zu unsupported_track_sets=%zu\n",sections,records,empty,nonempty,decoded,unsupported);
}
}
int main(int argc,char** argv) try {
    check(argc==2||argc==3,"usage: <original_pak_root> [--unit-only]");
    check(argc!=3||std::string(argv[2])=="--unit-only","unknown test option refused");
    units();if(argc!=3)corpus(std::filesystem::absolute(argv[1]));
    std::printf("PASS retail MKA bounded keys checks=%zu\n",checks);return 0;
}catch(const std::exception& e){fail_after=-1;std::fprintf(stderr,"FAIL retail MKA: %s\n",e.what());return 1;}
