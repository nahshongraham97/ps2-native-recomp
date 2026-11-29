#include "mka/retail_ssf_animation.hpp"
#include "mka/retail_mka_interpolation.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <limits>
#include <new>
#include <stdexcept>

namespace mka::retail {
namespace {
struct Rejected {};
struct Reader {
    std::span<const std::byte> bytes;
    RetailSsfAnimationFailure& failure;
    void need(bool ok, RetailSsfAnimationError e, const char* op, std::size_t at) {
        if(!ok){failure={e,op,at};throw Rejected{};}
    }
    void extent(std::size_t at,std::size_t count) {
        need(at<=bytes.size()&&count<=bytes.size()-at,RetailSsfAnimationError::range,"MKA bounded read",at);
    }
    std::uint16_t half(std::size_t at){extent(at,2);return std::to_integer<std::uint16_t>(bytes[at])|(std::to_integer<std::uint16_t>(bytes[at+1])<<8);}
    std::uint32_t word(std::size_t at){extent(at,4);return half(at)|(std::uint32_t(half(at+2))<<16);}
};
float signed_half(std::uint16_t v) noexcept {return static_cast<float>(std::bit_cast<std::int16_t>(v));}
float signed12(std::uint32_t v) noexcept {v&=0xfffu;return static_cast<float>(v>=0x800u?static_cast<std::int32_t>(v)-4096:static_cast<std::int32_t>(v));}
bool finite_key(const RetailSsfKeyframe& k) noexcept {
    if(!std::isfinite(k.time)||k.time<0)return false;
    for(auto v:k.rotation)if(!std::isfinite(v))return false;
    for(auto v:k.translation)if(!std::isfinite(v))return false;
    return true;
}
}

std::optional<RetailSsfAnimationData> decode_retail_ssf_animation(
    std::span<const std::byte> bytes,RetailSsfAnimationFailure& failure) noexcept {
    failure={};try {
        Reader r{bytes,failure};r.extent(0,60);
        r.need(bytes[0]==std::byte{'M'}&&bytes[1]==std::byte{'K'}&&bytes[2]==std::byte{'A'},RetailSsfAnimationError::format,"MKA magic required; art texture is not animation",0);
        r.need(bytes[3]==std::byte{0x0b},RetailSsfAnimationError::unsupported_keyframe_compression,"MKA version not admitted (only v0B)",3);
        RetailSsfAnimationData out;
        for(std::size_t i=4;i<24&&bytes[i]!=std::byte{0};++i)out.name.push_back(static_cast<char>(std::to_integer<unsigned char>(bytes[i])));
        out.duration_frames=r.word(24);out.track_count=r.word(28);
        r.need(out.duration_frames>0&&out.duration_frames<=std::uint32_t(std::numeric_limits<std::int32_t>::max()),RetailSsfAnimationError::duration,"MKA positive signed frame count",24);
        r.need(out.track_count>0&&std::size_t(out.track_count)+1<=(bytes.size()-60)/12,RetailSsfAnimationError::track,"MKA directory including terminal bounded",28);
        // 15E960 consumes v0B directory+3C. Header+24/+28 describe event
        // ranges, not the track-payload terminal. Preserve all seven words;
        // no unproved header+30 addition is applied to translation samples.
        for(std::size_t i=0;i<7;++i)out.opaque_header_words[i]=r.word(32+i*4);
        out.format_flags=r.half(44);
        out.serialized_bytes=bytes.size();
        const std::size_t directory=60, table_end=60+(std::size_t(out.track_count)+1)*12;
        std::vector<std::uint32_t> offsets;
        offsets.reserve(std::size_t(out.track_count)+1);
        for(std::size_t i=0;i<=out.track_count;++i)offsets.push_back(r.word(directory+i*12+8));
        r.need(offsets.front()>=table_end,RetailSsfAnimationError::range,"MKA payload overlaps directory",offsets.front());
        r.need(offsets.back()<=bytes.size(),RetailSsfAnimationError::range,"MKA terminal exceeds record",offsets.back());
        for(std::size_t i=0;i<out.track_count;++i)
            r.need(offsets[i]<offsets[i+1]&&offsets[i+1]<=bytes.size(),RetailSsfAnimationError::range,"MKA monotonic track extents",directory+i*12+8);
        out.track_payload_end=offsets.back();
        out.tracks.reserve(out.track_count);
        for(std::size_t i=0;i<out.track_count;++i){
            const auto at=directory+i*12;const auto type=r.word(at),raw=r.word(at+4);
            r.need(type==1||type==4||type==5,RetailSsfAnimationError::unsupported_track_type,"MKA track not admitted (only translation1/rotation4/selector5)",at);
            const std::size_t begin=offsets[i],end=offsets[i+1];
            const std::size_t width=type==5?4:8;
            r.need((end-begin)%width==0,RetailSsfAnimationError::track,"MKA source track record width",begin);
            RetailSsfAnimationTrack track;track.track_type=type;track.raw_target=raw;
            track.node_id=raw&0xffffu;track.target_model=(raw>>16)&15u;
            if(type==5){
                track.selector_keys.reserve((end-begin)/4);
                for(std::size_t kp=begin;kp<end;kp+=4){
                    RetailMkaSelectorKey key{r.half(kp),std::to_integer<std::uint8_t>(bytes[kp+2]),std::to_integer<std::uint8_t>(bytes[kp+3])};
                    r.need(track.selector_keys.empty()||key.time>track.selector_keys.back().time,RetailSsfAnimationError::keyframe,"MKA strictly increasing selector LHU times",kp);
                    track.selector_keys.push_back(key);
                }
                out.tracks.push_back(std::move(track));continue;
            }
            track.keyframes.reserve((end-begin)/8);
            for(std::size_t kp=begin;kp<end;kp+=8){
                RetailSsfKeyframe key;key.time=static_cast<float>(r.half(kp)); // LHU, not LH.
                key.rotation={0,0,0,1};key.translation={0,0,0};
                if(type==1){
                    key.translation={signed_half(r.half(kp+2))*(1.0f/1024.0f),signed_half(r.half(kp+4))*(1.0f/1024.0f),signed_half(r.half(kp+6))*(1.0f/1024.0f)};
                }else{
                    const auto c1=r.half(kp+2);const auto packed=r.word(kp+4);
                    const auto sy=std::bit_cast<std::int8_t>(std::uint8_t(packed));
                    // 15CC44..15CD84: signed12 x,z,w and signed8 y*16+nibble.
                    // No conjugation, mirror selection, or normalization is
                    // smuggled into the asset decoder. Those are runtime effects.
                    key.rotation={signed12(c1)*(1.0f/2048.0f),static_cast<float>(static_cast<std::int32_t>(sy)*16+((c1>>12)&15))*(1.0f/2048.0f),signed12(packed>>8)*(1.0f/2048.0f),signed12(packed>>20)*(1.0f/2048.0f)};
                }
                r.need(track.keyframes.empty()||key.time>track.keyframes.back().time,RetailSsfAnimationError::keyframe,"MKA strictly increasing unsigned key times",kp);
                track.keyframes.push_back(key);
            }
            out.tracks.push_back(std::move(track));
        }
        return out;
    }catch(const Rejected&){return {};}
    catch(const std::length_error&){failure={RetailSsfAnimationError::allocation,"MKA host capacity",0};}
    catch(const std::bad_alloc&){failure={RetailSsfAnimationError::allocation,"MKA allocation",0};}
    catch(...){failure={RetailSsfAnimationError::native_exception,"MKA decode exception",0};}return {};
}

std::optional<std::vector<RetailMkaSample>> sample_retail_ssf_animation_frame(
    const RetailSsfAnimationData& anim,float frame,RetailSsfAnimationFailure& failure) noexcept {
    failure={};try {
        Reader r{{},failure};
        r.need(std::isfinite(frame)&&frame>=0,RetailSsfAnimationError::interpolation,"MKA finite nonnegative query",0);
        r.need((anim.format_flags&1u)==0,RetailSsfAnimationError::unsupported_sampling_mode,"MKA frame-packed mode not admitted",44);
        // Explicit sparse, unmirrored track evaluation only. Playback flags,
        // remaps, root motion, events and skin binding are separate contracts.
        std::vector<RetailMkaSample> out;out.reserve(anim.tracks.size());
        for(const auto& track:anim.tracks){
            if(track.track_type==5){
                r.need(track.keyframes.empty()&&!track.selector_keys.empty(),RetailSsfAnimationError::keyframe,"MKA selector storage is distinct from pose keys",track.node_id);
                std::optional<std::uint16_t> last;
                for(const auto& key:track.selector_keys){r.need(!last||key.time>*last,RetailSsfAnimationError::keyframe,"MKA evaluated selector times ordered",track.node_id);last=key.time;}
                // The source cursor assumes a query within the key extent.
                // Do not invent clamping/extrapolation for selector controls.
                r.need(frame>=track.selector_keys.front().time&&frame<=track.selector_keys.back().time,
                    RetailSsfAnimationError::unsupported_sampling_mode,"MKA selector query outside proved key extent",track.node_id);
                const auto hi=std::lower_bound(track.selector_keys.begin(),track.selector_keys.end(),frame,[](const auto& k,float f){return k.time<f;});
                RetailMkaSelectorSample sample;sample.node_id=track.node_id;sample.target_model=track.target_model;
                if(hi==track.selector_keys.begin()||hi->time==frame){sample.previous=sample.next=*hi;}
                else{
                    sample.previous=*(hi-1);sample.next=*hi;
                    if(sample.previous.selector!=sample.next.selector&&!sample.next.is_marker()){
                        const float previous_weight=(sample.next.time-frame)/(sample.next.time-sample.previous.time);
                        sample.next_weight=1.0f-previous_weight;sample.crossfade=true;
                    }else{sample.next=sample.previous;}
                }
                out.emplace_back(sample);continue;
            }
            r.need(track.track_type==1||track.track_type==4,RetailSsfAnimationError::unsupported_track_type,"MKA evaluated track not admitted",track.node_id);
            r.need(track.selector_keys.empty()&&!track.keyframes.empty(),RetailSsfAnimationError::keyframe,"MKA evaluated pose storage is distinct and nonempty",track.node_id);
            float last=-1;
            for(const auto& key:track.keyframes){r.need(finite_key(key)&&key.time>last,RetailSsfAnimationError::keyframe,"MKA evaluated keys finite and ordered",track.node_id);last=key.time;}
            auto hi=std::lower_bound(track.keyframes.begin(),track.keyframes.end(),frame,[](const auto& k,float f){return k.time<f;});
            RetailSsfPoseSample sample;sample.node_id=track.node_id;sample.target_model=track.target_model;sample.track_type=track.track_type;
            sample.rotation={0,0,0,1};sample.translation={0,0,0};
            if(hi==track.keyframes.begin()||hi==track.keyframes.end()||hi->time==frame){
                const auto& key=hi==track.keyframes.end()?track.keyframes.back():*hi;
                sample.rotation=key.rotation;sample.translation=key.translation;
            }else{
                const auto& prev=*(hi-1);const float w=(hi->time-frame)/(hi->time-prev.time);
                if(track.track_type==1){for(std::size_t n=0;n<3;++n)sample.translation[n]=prev.translation[n]*w+hi->translation[n]*(1.0f-w);}
                else{auto q=interpolate_retail_mka_rotation(prev.rotation,hi->rotation,w);r.need(bool(q),RetailSsfAnimationError::interpolation,"MKA retail quaternion interpolation refused",track.node_id);sample.rotation=*q;}
            }
            for(auto v:sample.rotation)r.need(std::isfinite(v),RetailSsfAnimationError::interpolation,"MKA rotation result finite",track.node_id);
            for(auto v:sample.translation)r.need(std::isfinite(v),RetailSsfAnimationError::interpolation,"MKA translation result finite",track.node_id);
            out.push_back(sample);
        }
        return out;
    }catch(const Rejected&){return {};}
    catch(const std::bad_alloc&){failure={RetailSsfAnimationError::allocation,"MKA sample allocation",0};}
    catch(...){failure={RetailSsfAnimationError::native_exception,"MKA sample exception",0};}return {};
}

std::optional<std::vector<RetailSsfPoseSample>> evaluate_retail_ssf_animation(
    const RetailSsfAnimationData& anim,float frame,RetailSsfAnimationFailure& failure) noexcept {
    failure={};
    for(const auto& track:anim.tracks)if(track.track_type==5){
        failure={RetailSsfAnimationError::unbound_linked_animation_control,
            "MKA pose-only path cannot discard linked-animation selectors",track.node_id};return {};
    }
    auto samples=sample_retail_ssf_animation_frame(anim,frame,failure);if(!samples)return {};
    try{
        std::vector<RetailSsfPoseSample> poses;poses.reserve(samples->size());
        for(const auto& sample:*samples)poses.push_back(std::get<RetailSsfPoseSample>(sample));
        return poses;
    }catch(const std::bad_alloc&){failure={RetailSsfAnimationError::allocation,"MKA pose projection allocation",0};}
    catch(...){failure={RetailSsfAnimationError::native_exception,"MKA pose projection exception",0};}return {};
}

std::optional<RetailMkaLinkedSelectionRequest> prepare_retail_mka_linked_selection(
    const RetailMkaSelectorSample& sample,std::uint32_t flags,float layer_weight,
    const RetailMkaLinkedSelectionBindings& bindings,RetailSsfAnimationFailure& failure) noexcept {
    failure={};try{
        Reader r{{},failure};RetailMkaLinkedSelectionRequest out;
        r.need(bindings.source_context_bound,RetailSsfAnimationError::unbound_linked_animation_control,
            "MKA linked selection source context unbound",sample.node_id);
        r.need(std::isfinite(layer_weight)&&layer_weight>=0&&layer_weight<=1&&std::isfinite(sample.next_weight)&&sample.next_weight>=0&&sample.next_weight<=1,
            RetailSsfAnimationError::interpolation,"MKA linked selection finite unit weights",sample.node_id);
        r.need(sample.node_id<=0xffffu&&
            (sample.crossfade?(sample.previous.time<sample.next.time&&sample.previous.selector!=sample.next.selector&&
                !sample.next.is_marker()&&sample.next_weight>0&&sample.next_weight<1):
                (sample.previous==sample.next&&sample.next_weight==1)),
            RetailSsfAnimationError::keyframe,"MKA linked selection sample shape unproved",sample.node_id);
        if(!bindings.model_present||!bindings.node_present||sample.target_model>3||sample.node_id>=bindings.source_slot_count||
            (sample.target_model!=0&&(flags&0x800u)&&layer_weight<1)||!bindings.owner_present)return out;
        r.need(!bindings.mirrored_or_remapped,RetailSsfAnimationError::unbound_linked_animation_control,"MKA linked selection mirror/remap binding unproved",sample.node_id);
        if(!sample.crossfade&&sample.previous.is_marker())return out;
        const RetailMkaLinkedSelectionPair* pair=nullptr;
        switch(sample.node_id){
        case 0x10: if(flags&0x4000u)return out;pair=&bindings.channel_10;break;
        case 0x18: pair=&bindings.channel_18;break;
        case 0x19: pair=&bindings.channel_19;out.options=8;break;
        case 0x48: pair=&bindings.channel_48;break;
        case 0x55: pair=&bindings.channel_55;out.options=8;break;
        default:return out;
        }
        if(sample.node_id!=0x10&&(flags&0x8000u))return out;
        out.destination=bindings.secondary_pass?pair->secondary:pair->primary;
        if(!out.destination)return out;
        out.previous_clip=out.destination->pending_previous;out.next_clip=out.destination->pending_next;
        const std::size_t source_limit=sample.node_id==0x10?31:70;
        const auto table=sample.node_id==0x10?bindings.local_clips:bindings.shared_clips;
        const auto resolve=[&](const RetailMkaSelectorKey& key,RetailMkaClip& destination){
            if(key.is_marker())destination=out.destination->current_clip;
            else if(key.selector<source_limit){
                r.need(key.selector<table.size(),RetailSsfAnimationError::unbound_selector_lookup,"MKA source selector table entry unbound",key.selector);
                destination=table[key.selector];
            } // Original out-of-range selector leaves this pending field alone.
        };
        if(sample.crossfade)resolve(sample.previous,out.previous_clip);
        resolve(sample.next,out.next_clip);
        out.next_weight=sample.crossfade?sample.next_weight:1.0f;
        out.layer_weight=layer_weight;out.disposition=RetailMkaSelectionDisposition::requires_native_dispatch;
        return out;
    }catch(const Rejected&){return {};}
    catch(...){failure={RetailSsfAnimationError::native_exception,"MKA linked selection exception",0};return {};}
}

std::optional<std::vector<RetailRendererAffine>> compose_retail_ssf_skin_palette(
    const RetailSsfAnimationData&,const std::vector<RetailSsfGeometryFrame>&,
    const RetailSsfSkinData&,float,RetailSsfAnimationFailure& failure) noexcept {
    failure={RetailSsfAnimationError::unbound_retail_bone_mapping,
        "MKA model-slot/remap/resource-row to HAnim/RpSkin binding unproved",0};
    return {};
}

std::optional<std::vector<RetailRendererAffine>> evaluate_retail_ssf_bound_world(
    const RetailSsfAnimationData& animation,const RetailSsfSkinBinding& binding,const RetailSsfSkinData& skin,
    float frame,RetailSsfAnimationFailure& failure) noexcept {
    failure={};try {
        Reader r{{},failure};const auto count=binding.nodes.size();
        r.need(binding.policy==RetailSsfSkinBindingPolicy::diagnostic_unmirrored_no_remap&&count>0&&
            count==skin.bone_count&&count==skin.inv_bind_matrices.size(),
            RetailSsfAnimationError::unbound_retail_bone_mapping,"SSF explicit source-node binding required",0);
        auto samples=evaluate_retail_ssf_animation(animation,frame,failure);if(!samples)return {};
        std::vector<std::array<float,4>> local_q(count,{0,0,0,1}),world_q(count,{0,0,0,1});
        std::vector<std::array<float,3>> local_t(count,{0,0,0});
        std::vector<RetailRendererAffine> world(count);
        for(std::size_t row=0;row<count;++row)if(binding.nodes[row].parent_row){
            const auto parent=*binding.nodes[row].parent_row;
            r.need(parent<count,RetailSsfAnimationError::hierarchy,"SSF bound parent row out of range",row);
            const auto& child=skin.inv_bind_matrices[row].translation;const auto& p=skin.inv_bind_matrices[parent].translation;
            // 15F74C..15F7BC stores -SkinToBone[row].translation and then
            // subtracts the parent's stored value. FrameList local TRS is not used.
            local_t[row]={-child.x+p.x,-child.y+p.y,-child.z+p.z};
        }
        std::vector<std::array<bool,2>> channels(count,{false,false});
        for(const auto& sample:*samples){
            r.need(sample.target_model==0&&sample.node_id<binding.model_slot_rows.size()&&binding.model_slot_rows[sample.node_id],
                RetailSsfAnimationError::unbound_retail_bone_mapping,"SSF unknown selected model or source target slot",sample.node_id);
            const auto row=*binding.model_slot_rows[sample.node_id];
            r.need(row<count&&!binding.nodes[row].alias_row,RetailSsfAnimationError::hierarchy,"SSF animated target row invalid",row);
            const auto channel=sample.track_type==1?0u:1u;
            r.need((sample.track_type==1||sample.track_type==4)&&!channels[row][channel],RetailSsfAnimationError::track,"SSF duplicate or unsupported target channel",row);
            channels[row][channel]=true;
            if(sample.track_type==1)local_t[row]=sample.translation;else local_q[row]=sample.rotation;
        }
        const auto point=[](const RetailRendererAffine& matrix,const std::array<float,3>& t){return std::array<float,3>{
            ((matrix.translation.x+matrix.right.x*t[0])+matrix.up.x*t[1])+matrix.at.x*t[2],
            ((matrix.translation.y+matrix.right.y*t[0])+matrix.up.y*t[1])+matrix.at.y*t[2],
            ((matrix.translation.z+matrix.right.z*t[0])+matrix.up.z*t[1])+matrix.at.z*t[2]};};
        const auto matrix=[](const std::array<float,4>& q,const std::array<float,3>& t){
            const float x=q[0],y=q[1],z=q[2],w=q[3];const float x2=x+x,y2=y+y,z2=z+z;
            const float xx=x*x2,xy=x*y2,xz=x*z2,yy=y*y2,yz=y*z2,zz=z*z2,wx=w*x2,wy=w*y2,wz=w*z2;
            return RetailRendererAffine{{1-(yy+zz),xy+wz,xz-wy},{xy-wz,1-(xx+zz),yz+wx},
                {xz+wy,yz-wx,1-(xx+yy)},{t[0],t[1],t[2]}};};
        std::vector<unsigned char> state(count,0);
        std::vector<std::size_t> pending;pending.reserve(count);
        for(std::size_t first=0;first<count;++first){
            pending.clear();auto current=first;
            while(state[current]!=2){
                r.need(state[current]!=1,RetailSsfAnimationError::hierarchy,"SSF bound source-node cycle",current);
                state[current]=1;pending.push_back(current);const auto& node=binding.nodes[current];
                const auto dependency=node.alias_row?node.alias_row:node.parent_row;
                if(!dependency)break;
                r.need(*dependency<count,RetailSsfAnimationError::hierarchy,"SSF bound source-node dependency out of range",current);
                current=*dependency;
            }
            for(auto it=pending.rbegin();it!=pending.rend();++it){const auto row=*it;const auto& node=binding.nodes[row];
            if(node.alias_row){
                r.need(*node.alias_row<count,RetailSsfAnimationError::hierarchy,"SSF structural alias row out of range",row);
                world[row]=world[*node.alias_row];world_q[row]=world_q[*node.alias_row];
            }else{
                auto q=local_q[row];auto t=local_t[row];
                if(node.parent_row){const auto& p=world_q[*node.parent_row];const auto& l=local_q[row];
                    q={((p[0]*l[3]+l[0]*p[3])+p[1]*l[2])-l[1]*p[2],
                       ((p[1]*l[3]+l[1]*p[3])+p[2]*l[0])-l[2]*p[0],
                       ((p[2]*l[3]+l[2]*p[3])+l[1]*p[0])-l[0]*p[1],
                       l[3]*p[3]-p[0]*l[0]-(p[1]*l[1]+p[2]*l[2])};
                    t=point(world[*node.parent_row],local_t[row]);}
                for(auto value:q)r.need(std::isfinite(value),RetailSsfAnimationError::hierarchy,"SSF finite world quaternion",row);
                for(auto value:t)r.need(std::isfinite(value),RetailSsfAnimationError::hierarchy,"SSF finite world translation",row);
                world_q[row]=q;world[row]=matrix(q,t); // 295A50 raw quaternion; no normalization.
                for(const auto& basis:{world[row].right,world[row].up,world[row].at})
                    r.need(std::isfinite(basis.x)&&std::isfinite(basis.y)&&std::isfinite(basis.z),RetailSsfAnimationError::hierarchy,"SSF finite world basis",row);
            }
            state[row]=2;
            }
        }
        return world;
    }catch(const Rejected&){return {};}
    catch(const std::bad_alloc&){failure={RetailSsfAnimationError::allocation,"SSF bound pose allocation",0};}
    catch(...){failure={RetailSsfAnimationError::native_exception,"SSF bound pose exception",0};}return {};
}

std::optional<std::vector<RetailRendererAffine>> compose_retail_ssf_skin_palette(
    const RetailSsfAnimationData& animation,const RetailSsfSkinBinding& binding,const RetailSsfSkinData& skin,
    float frame,RetailSsfAnimationFailure& failure) noexcept {
    auto world=evaluate_retail_ssf_bound_world(animation,binding,skin,frame,failure);if(!world)return {};
    try {
        // Selected 30F040 path multiplies SkinToBone[row] * HAnimWorld[row]
        // and advances both operands by one64-byte row; row.index is not used.
        for(std::size_t row=0;row<world->size();++row){const auto& left=skin.inv_bind_matrices[row];const auto right=(*world)[row];
            auto direction=[&](const RetailRendererPoint3& p){return RetailRendererPoint3{
                p.x*right.right.x+p.y*right.up.x+p.z*right.at.x,p.x*right.right.y+p.y*right.up.y+p.z*right.at.y,
                p.x*right.right.z+p.y*right.up.z+p.z*right.at.z};};
            const auto t=direction(left.translation);
            (*world)[row]={direction(left.right),direction(left.up),direction(left.at),
                {t.x+right.translation.x,t.y+right.translation.y,t.z+right.translation.z}};
            for(const auto& value:{(*world)[row].right,(*world)[row].up,(*world)[row].at,(*world)[row].translation})
                if(!std::isfinite(value.x)||!std::isfinite(value.y)||!std::isfinite(value.z)){
                    failure={RetailSsfAnimationError::hierarchy,"SSF finite composed palette",row};return {};}
        }
        return world;
    }catch(...){failure={RetailSsfAnimationError::native_exception,"SSF palette composition exception",0};return {};}
}
} // namespace mka::retail
