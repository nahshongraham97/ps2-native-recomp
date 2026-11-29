#include "mka/retail_ssf_animation.hpp"
#include <array>
#include <bit>
#include <cmath>
#include <cstdio>
#include <limits>
#include <stdexcept>
using namespace mka::retail;
namespace {
std::size_t checks{};
void check(bool value,const char* why){++checks;if(!value){std::fprintf(stderr,"MKA_SELECTOR_ASSERTION: %s\n",why);throw std::runtime_error(why);}}
using Bytes=std::vector<std::byte>;
void word(Bytes& b,std::size_t p,std::uint32_t x){for(unsigned i=0;i<4;++i)b.at(p+i)=std::byte(x>>(i*8));}
Bytes make_keys(std::initializer_list<RetailMkaSelectorKey> keys,std::uint32_t target=0x18){
    Bytes b(84+keys.size()*4);b[0]=std::byte{'M'};b[1]=std::byte{'K'};b[2]=std::byte{'A'};b[3]=std::byte{11};
    word(b,24,65536);word(b,28,1);word(b,60,5);word(b,64,target);word(b,68,84);word(b,80,static_cast<std::uint32_t>(b.size()));
    std::size_t p=84;for(const auto& k:keys){b[p]=std::byte(k.time);b[p+1]=std::byte(k.time>>8);b[p+2]=std::byte(k.marker_low);b[p+3]=std::byte(k.selector);p+=4;}return b;
}
RetailMkaSelectorSample control(const RetailSsfAnimationData& clip,float frame){
    RetailSsfAnimationFailure f;auto out=sample_retail_ssf_animation_frame(clip,frame,f);
    check(out&&out->size()==1&&std::holds_alternative<RetailMkaSelectorSample>(out->front()),"selector sample is a distinct ordered channel");return std::get<RetailMkaSelectorSample>(out->front());
}
void decoding(){
    RetailSsfAnimationFailure f;
    auto one=decode_retail_ssf_animation(make_keys({{0,0,7}}),f);
    check(one&&one->tracks[0].selector_keys.size()==1,"single selector key has four-byte source width");
    auto bytes=make_keys({{0x8000,0,7},{0xffff,0xff,0xff}},0x0003ffff);auto a=decode_retail_ssf_animation(bytes,f);
    check(a&&a->tracks[0].keyframes.empty()&&a->tracks[0].selector_keys.size()==2,"four-byte selector records have separate native storage");
    check(a->tracks[0].node_id==65535&&a->tracks[0].target_model==3,"selector source target widths retained");
    check(a->tracks[0].selector_keys[0]==RetailMkaSelectorKey{32768,0,7}&&a->tracks[0].selector_keys[1].time==65535,"selector unsigned LHU time and byte order");
    check(!evaluate_retail_ssf_animation(*a,32768,f)&&f.kind==RetailSsfAnimationError::unbound_linked_animation_control,"pose-only entry refuses to discard live controls");
    auto sample=control(*a,40000);check(!sample.crossfade&&sample.previous.selector==7,"next FFFF marker holds previous exact selector");
    sample=control(*a,65535);check(sample.previous.is_marker()&&!sample.crossfade,"exact FFFF marker stays explicit");
    auto x=make_keys({{0,0,7},{20,0,16}});a=decode_retail_ssf_animation(x,f);check(bool(a),"selector interpolation fixture decodes");
    sample=control(*a,5);check(sample.crossfade&&sample.previous.selector==7&&sample.next.selector==16&&sample.next_weight==0.25f,"source next weight is one minus previous weight");
    sample=control(*a,20);check(!sample.crossfade&&sample.previous==sample.next&&sample.next.selector==16,"exact next key bypasses blending");
    auto same=decode_retail_ssf_animation(make_keys({{0,0xff,7},{20,0,7}}),f);sample=control(*same,5);
    check(!sample.crossfade&&sample.previous.marker_low==0xff,"equal selector byte holds previous despite low-byte difference");
    auto high_ff=decode_retail_ssf_animation(make_keys({{0,0,0xff},{20,0xff,0xff}}),f);sample=control(*high_ff,5);
    check(!sample.previous.is_marker(),"selector FF alone is not the FFFF marker");
    auto marker_to_clip=decode_retail_ssf_animation(make_keys({{0,0xff,0xff},{20,0,7}}),f);sample=control(*marker_to_clip,5);
    check(sample.crossfade&&sample.previous.is_marker()&&sample.next.selector==7,"previous marker participates in a real crossfade");
    for(const auto end:{85u,87u,89u}){auto bad=x;word(bad,80,end);check(!decode_retail_ssf_animation(bad,f),"partial four-byte selector extent refused");}
    auto duplicate=make_keys({{7,0,7},{7,0,8}});check(!decode_retail_ssf_animation(duplicate,f),"duplicate selector times refused");
    auto reversed=make_keys({{20,0,7},{0,0,8}});check(!decode_retail_ssf_animation(reversed,f),"reversed selector times refused");
    auto wrong=x;word(wrong,60,6);check(!decode_retail_ssf_animation(wrong,f),"unproved track6 remains refused");
    check(!sample_retail_ssf_animation_frame(*a,21,f)&&f.kind==RetailSsfAnimationError::unsupported_sampling_mode,"selector extrapolation is an explicit unproved mode");
    check(!sample_retail_ssf_animation_frame(*a,std::numeric_limits<float>::quiet_NaN(),f),"selector NaN query refused");
    a->format_flags=1;check(!sample_retail_ssf_animation_frame(*a,5,f),"frame-packed selector mode refused");
}
void requests(){
    RetailSsfAnimationFailure f;
    std::vector<RetailMkaClip> shared,local;
    for(unsigned i=0;i<70;++i){auto p=std::make_shared<RetailSsfAnimationData>();p->duration_frames=i+1;shared.push_back(p);}
    for(unsigned i=0;i<31;++i){auto p=std::make_shared<RetailSsfAnimationData>();p->duration_frames=i+100;local.push_back(p);}
    RetailMkaLinkedSelectionBindings b;b.owner_present=b.model_present=b.node_present=true;b.source_slot_count=126;b.shared_clips=shared;b.local_clips=local;
    RetailMkaSelectorSample unbound;unbound.node_id=0x18;
    check(!prepare_retail_mka_linked_selection(unbound,0,1,b,f)&&f.kind==RetailSsfAnimationError::unbound_linked_animation_control,
        "unbound source context cannot impersonate absent retail owner");b.source_context_bound=true;
    for(auto pair:{&b.channel_10,&b.channel_18,&b.channel_19,&b.channel_48,&b.channel_55}){
        pair->primary=std::make_shared<RetailMkaLinkedSelectionState>();pair->secondary=std::make_shared<RetailMkaLinkedSelectionState>();
        for(auto player:{pair->primary,pair->secondary}){player->current_clip=shared[2];player->pending_previous=shared[3];player->pending_next=shared[4];player->next_weight=.7f;player->layer_weight=.9f;player->options=99;}
    }
    RetailMkaSelectorSample s{0x18,0,{0,0,7},{20,0,16},.25f,true};
    auto out=prepare_retail_mka_linked_selection(s,0,.75f,b,f);
    check(out&&out->disposition==RetailMkaSelectionDisposition::requires_native_dispatch&&out->destination==b.channel_18.primary,"original slot18 resolves the primary linked player");
    check(out->previous_clip==shared[7]&&out->next_clip==shared[16]&&out->next_weight==.25f&&out->layer_weight==.75f&&out->options==0,"source literal linked request values");
    check(b.channel_18.primary->pending_previous==shared[3]&&b.channel_18.primary->pending_next==shared[4]&&b.channel_18.primary->options==99,"preparation cannot masquerade as executed159660 task");
    b.secondary_pass=true;out=prepare_retail_mka_linked_selection(s,0,1,b,f);check(out&&out->destination==b.channel_18.secondary,"secondary pass chooses distinct native owner");b.secondary_pass=false;
    const std::array<unsigned,5> slots{0x10,0x18,0x19,0x48,0x55};
    const std::array<RetailMkaLinkedSelectionPair*,5> pairs{&b.channel_10,&b.channel_18,&b.channel_19,&b.channel_48,&b.channel_55};
    for(std::size_t i=0;i<slots.size();++i){s.node_id=slots[i];out=prepare_retail_mka_linked_selection(s,0,1,b,f);
        check(out&&out->destination==pairs[i]->primary&&out->options==((slots[i]==0x19||slots[i]==0x55)?8u:0u),"original five channel routes and options");
        check(out->next_clip==(slots[i]==0x10?local[16]:shared[16]),"slot10 uses local31 table, others shared70");}
    s.node_id=0x10;s.next.selector=31;out=prepare_retail_mka_linked_selection(s,0,1,b,f);
    check(out&&out->next_clip==shared[4],"local selector31 retains pending field at exact boundary");s.next.selector=16;
    s.node_id=0x10;out=prepare_retail_mka_linked_selection(s,0x8000,1,b,f);check(out&&out->disposition==RetailMkaSelectionDisposition::requires_native_dispatch,"slot10 is independent of flag8000");
    out=prepare_retail_mka_linked_selection(s,0x4000,1,b,f);check(out&&out->disposition==RetailMkaSelectionDisposition::source_skipped,"slot10 flag4000 suppresses source request");
    s.node_id=0x18;out=prepare_retail_mka_linked_selection(s,0x8000,1,b,f);check(out&&out->disposition==RetailMkaSelectionDisposition::source_skipped,"other channel flag8000 suppresses source request");
    // Full finite byte domain from the LBU/LBU marker/limit instructions.
    // Expected values use original source predicates, not a second sampler.
    for(unsigned channel:{0x10u,0x18u})for(unsigned low=0;low<256;++low)for(unsigned high=0;high<256;++high){
        RetailMkaSelectorSample key;key.node_id=channel;key.previous=key.next={0,static_cast<std::uint8_t>(low),static_cast<std::uint8_t>(high)};
        auto request=prepare_retail_mka_linked_selection(key,0,1,b,f);
        const bool marker=low==255&&high==255;
        check(request&&((request->disposition==RetailMkaSelectionDisposition::source_skipped)==marker),"full65536 byte-pair source marker domain");
        if(!marker){const auto& table=channel==0x10?local:shared;const auto pending=shared[4];
            check(request->next_clip==(high<(channel==0x10?31u:70u)?table[high]:pending),"full selector limit and retention domain");}
    }
    s.target_model=3;out=prepare_retail_mka_linked_selection(s,0x800,.5,b,f);check(out&&out->disposition==RetailMkaSelectionDisposition::source_skipped,"secondary model flag800 with partial layer is skipped");
    out=prepare_retail_mka_linked_selection(s,0x800,1,b,f);check(out&&out->destination==b.channel_18.primary,"secondary model full layer remains admitted");s.target_model=0;
    s.previous={0,0xff,0xff};out=prepare_retail_mka_linked_selection(s,0,1,b,f);check(out&&out->previous_clip==shared[2],"previous FFFF uses retained current clip");
    s.previous={0,0,70};s.next={20,0,71};out=prepare_retail_mka_linked_selection(s,0,1,b,f);
    check(out&&out->previous_clip==shared[3]&&out->next_clip==shared[4],"out-of-range selectors retain each pending field");
    s.previous={0,0,7};s.next={20,0,16};b.shared_clips=std::span(shared).first(16);check(!prepare_retail_mka_linked_selection(s,0,1,b,f)&&f.kind==RetailSsfAnimationError::unbound_selector_lookup,"missing in-range native lookup is refused by name");b.shared_clips=shared;
    s.crossfade=false;s.next=s.previous;s.next_weight=1;out=prepare_retail_mka_linked_selection(s,0,.5,b,f);
    check(out&&out->previous_clip==shared[3]&&out->next_clip==shared[7]&&out->next_weight==1,"exact key updates next only, preserving pending previous");
    s.previous=s.next={0,0,0xff};out=prepare_retail_mka_linked_selection(s,0,1,b,f);check(out&&out->disposition==RetailMkaSelectionDisposition::requires_native_dispatch&&out->next_clip==shared[4],"non-marker FF selector still schedules retained next");
    s.previous=s.next={0,0xff,0xff};out=prepare_retail_mka_linked_selection(s,0,1,b,f);check(out&&out->disposition==RetailMkaSelectionDisposition::source_skipped,"exact full marker makes no linked request");
    s.previous=s.next={0,0,7};b.owner_present=false;out=prepare_retail_mka_linked_selection(s,0,1,b,f);check(out&&out->disposition==RetailMkaSelectionDisposition::source_skipped,"absent source owner is distinct from missing native lookup");b.owner_present=true;
    b.node_present=false;out=prepare_retail_mka_linked_selection(s,0,1,b,f);check(out&&out->disposition==RetailMkaSelectionDisposition::source_skipped,"missing source node skips");b.node_present=true;
    b.source_slot_count=0x18;out=prepare_retail_mka_linked_selection(s,0,1,b,f);check(out&&out->disposition==RetailMkaSelectionDisposition::source_skipped,"original unsigned slot-count check");b.source_slot_count=126;
    b.mirrored_or_remapped=true;check(!prepare_retail_mka_linked_selection(s,0,1,b,f),"unproved remap refuses instead of inventing a target");b.mirrored_or_remapped=false;
    s.next_weight=std::numeric_limits<float>::quiet_NaN();check(!prepare_retail_mka_linked_selection(s,0,1,b,f),"NaN request weight refused");s.next_weight=1;
    s.next.selector=16;check(!prepare_retail_mka_linked_selection(s,0,1,b,f),"invented exact selector shape refused");s.next=s.previous;
    out=prepare_retail_mka_linked_selection(s,0,1,b,f);std::weak_ptr<RetailMkaLinkedSelectionState> weak=b.channel_18.primary;b={};shared.clear();local.clear();
    check(out&&out->destination&&out->next_clip&&out->next_clip->duration_frames==8&&!weak.expired(),"pending native request retains destination and clip lifetime");out.reset();check(weak.expired(),"pending owner releases after request retirement");
}
}
int main()try{
    std::puts("MKA_SELECTOR_INPUT_READY");std::fflush(stdout);decoding();requests();
    std::printf("PASS retail MKA selectors checks=%zu; request component only, live dispatch unbound\n",checks);return 0;
}catch(const std::exception& e){std::fprintf(stderr,"FAIL retail MKA selectors: %s\n",e.what());return 1;}
