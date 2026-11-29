#include "mka/retail_ssf_skin_binding.hpp"
#include <algorithm>
#include <bit>
#include <limits>
#include <new>
#include <stdexcept>

namespace mka::retail {
namespace {
struct Rejected {};
struct Reader {
    std::span<const std::byte> bytes; RetailSsfSkinBindingFailure& failure;
    void need(bool valid,const char* operation,std::size_t at=0) {
        if(!valid){failure={operation,at};throw Rejected{};}
    }
    void extent(std::size_t at,std::size_t size){need(at<=bytes.size()&&size<=bytes.size()-at,"MKO bounded extent",at);}
    std::uint32_t word(std::size_t at){extent(at,4);return std::to_integer<std::uint32_t>(bytes[at])|
        (std::to_integer<std::uint32_t>(bytes[at+1])<<8)|(std::to_integer<std::uint32_t>(bytes[at+2])<<16)|
        (std::to_integer<std::uint32_t>(bytes[at+3])<<24);}
};
struct Variable {std::uint32_t name{},offset{},elements{};std::vector<std::uint32_t> links;};
}
std::optional<std::vector<std::size_t>> retail_ssf_parent_first_frame_order(
    std::span<const RetailSsfGeometryFrame> frames,RetailSsfSkinBindingFailure& failure) noexcept {
    failure={};try {
        Reader r{{},failure};std::vector<std::size_t> order,pending;std::vector<unsigned char> state(frames.size(),0);
        order.reserve(frames.size());pending.reserve(frames.size());
        for(std::size_t first=0;first<frames.size();++first){
            pending.clear();auto current=first;
            while(state[current]!=2){
                r.need(state[current]!=1,"SSF frame creation-order cycle",current);state[current]=1;pending.push_back(current);
                const auto parent=frames[current].parent;
                r.need(parent>=-1&&(parent<0||std::size_t(parent)<frames.size()),"SSF frame creation-order parent out of range",current);
                if(parent<0)break;current=std::size_t(parent);
            }
            for(auto it=pending.rbegin();it!=pending.rend();++it){order.push_back(*it);state[*it]=2;}
        }
        return order;
    }catch(const Rejected&){return {};}
    catch(...){failure={"SSF frame creation-order allocation",0};return {};}
}
std::optional<RetailSsfModelSlotKeys> recover_retail_ssf_model_slot_keys(
    std::span<const std::byte> bytes,const RetailSsfSkinBindingSelection& selection,RetailSsfSkinBindingFailure& failure) noexcept {
    failure={};try {
        Reader r{bytes,failure};r.extent(0,32);
        r.need(selection.policy==RetailSsfSkinBindingPolicy::diagnostic_unmirrored_no_remap,
            "MKO live playback/model remap policy unbound");
        r.need(!selection.class_variable_name.empty()&&(selection.class_field_offset==0x10||selection.class_field_offset==0x34),
            "MKO explicit class variable and source bone-list field required");
        const auto functions=r.word(0),variables=r.word(24);
        // Each serialized function/variable needs one4-byte auxiliary word
        // plus its20-byte descriptor, before any links or name/data storage.
        const auto descriptor_bytes=bytes.size()-32;
        r.need(functions<=descriptor_bytes/24,"MKO function descriptors exceed input bytes");
        r.need(variables<=(descriptor_bytes-std::size_t(functions)*24)/24,"MKO variable descriptors exceed input bytes");
        std::size_t cursor=32;r.extent(cursor,std::size_t(functions)*4);cursor+=std::size_t(functions)*4;
        for(std::size_t i=0;i<functions;++i){r.extent(cursor,20);const auto links=r.word(cursor+16);cursor+=20;
            r.need(links<=(bytes.size()-cursor)/4,"MKO function links exceed remaining bytes",cursor);
            r.extent(cursor,std::size_t(links)*4);cursor+=std::size_t(links)*4;}
        r.extent(cursor,std::size_t(variables)*4);cursor+=std::size_t(variables)*4;
        std::vector<Variable> table;table.reserve(variables);
        for(std::size_t i=0;i<variables;++i){r.extent(cursor,20);Variable v{r.word(cursor),r.word(cursor+8),r.word(cursor+12),{}};
            const auto count=r.word(cursor+16);cursor+=20;
            r.need(count<=(bytes.size()-cursor)/4,"MKO variable links exceed remaining bytes",cursor);
            r.extent(cursor,std::size_t(count)*4);v.links.reserve(count);
            for(std::size_t n=0;n<count;++n)v.links.push_back(r.word(cursor+n*4));
            cursor+=std::size_t(count)*4;table.push_back(std::move(v));}
        const std::size_t names_begin=cursor,names_size=r.word(8);r.extent(cursor,names_size);cursor+=names_size;
        for(auto header:{12u,16u}){const auto size=r.word(header);r.extent(cursor,size);cursor+=size;}
        const auto data_begin=cursor;
        const auto last_variable=r.word(28);
        r.extent(data_begin,last_variable);
        auto name=[&](std::uint32_t offset){r.need(offset>0&&offset<=names_size,"MKO variable name offset");
            const auto begin=names_begin+offset-1,end=names_begin+names_size;std::string value;
            std::size_t at=begin;for(;at<end&&bytes[at]!=std::byte{0};++at)value.push_back(static_cast<char>(std::to_integer<unsigned char>(bytes[at])));
            r.need(at<end,"MKO variable name unterminated",begin);return value;};
        std::optional<std::size_t> selected;
        for(std::size_t i=0;i<table.size();++i)if(name(table[i].name)==selection.class_variable_name){
            r.need(!selected,"MKO class variable ambiguous");selected=i;}
        r.need(bool(selected),"MKO class variable not found");const auto& player=table[*selected];
        r.need(player.offset>=1&&std::size_t(player.offset)*4<=last_variable,"MKO class payload offset");
        const std::size_t player_begin=data_begin+std::size_t(player.offset)*4;
        std::size_t player_end=data_begin+last_variable;
        for(const auto& variable:table)if(variable.offset>player.offset)
            player_end=std::min(player_end,data_begin+std::size_t(variable.offset)*4-4);
        r.need(player_begin<=player_end&&selection.class_field_offset+4u<=player_end-player_begin,"MKO class field bounded",player_begin);
        const auto script_id=r.word(player_begin-4);
        r.need(script_id==selection.expected_class_script_id&&script_id==*selected+1,"MKO selected class ScriptID identity",player_begin-4);
        const auto token=r.word(player_begin+selection.class_field_offset);
        r.need((token&0x80000000u)!=0&&(token&0x7fffffffu)<player.links.size(),"MKO class field variable-link ordinal",player_begin+selection.class_field_offset);
        const auto link=player.links[token&0x7fffffffu],target=link&0xffffu;
        r.need((link&0xffff0000u)==0x80000000u&&target>0&&target<=table.size(),"MKO class field variable-link target");
        const auto& key_variable=table[target-1];const std::size_t key_begin=data_begin+std::size_t(key_variable.offset)*4;
        r.need(key_variable.elements>0&&key_variable.offset>=1&&std::size_t(key_variable.offset)*4<=last_variable&&
            key_variable.elements<=(last_variable-std::size_t(key_variable.offset)*4)/4,"MKO key variable bounded");
        std::size_t key_end=data_begin+last_variable;
        for(const auto& variable:table)if(variable.offset>key_variable.offset)
            key_end=std::min(key_end,data_begin+std::size_t(variable.offset)*4-4);
        r.need(key_begin<=key_end&&key_variable.elements<=(key_end-key_begin)/4,"MKO key array cannot overlap another variable");
        r.need(r.word(key_begin-4)==target,"MKO key variable ScriptID identity",key_begin-4);
        RetailSsfModelSlotKeys out;out.class_variable_name=selection.class_variable_name;out.key_variable_name=name(key_variable.name);
        out.class_script_id=script_id;out.class_field_offset=selection.class_field_offset;
        out.class_payload_offset=player_begin;out.key_payload_offset=key_begin;
        bool terminal=false;
        for(std::size_t i=0;i<key_variable.elements;++i){const auto value=r.word(key_begin+i*4);
            if(value==0){terminal=true;break;}out.keys.push_back(value);}
        r.need(terminal&&!out.keys.empty(),"MKO bone keys need nonempty zero-terminated array",key_begin);
        return out;
    }catch(const Rejected&){return {};}
    catch(const std::bad_alloc&){failure={"MKO binding allocation",0};}
    catch(...){failure={"MKO binding native exception",0};}return {};
}

std::optional<RetailSsfSkinBinding> bind_retail_ssf_skin_rows(
    const RetailSsfGeometryData& geometry,RetailSsfModelSlotKeys keys,RetailSsfSkinBindingPolicy policy,RetailSsfSkinBindingFailure& failure) noexcept {
    failure={};try {
        Reader r{{},failure};r.need(policy==RetailSsfSkinBindingPolicy::diagnostic_unmirrored_no_remap,"SSF live bone-remap state unbound");
        const auto& rows=geometry.hanim_nodes;
        r.need(geometry.hanim_hierarchy_flags&&(*geometry.hanim_hierarchy_flags&2u)==0,
            "SSF HAnim alternate palette flag2 or missing source flags unbound");
        r.need(geometry.skin&&rows.size()==geometry.skin->bone_count&&rows.size()==geometry.skin->inv_bind_matrices.size()&&!rows.empty(),
            "SSF HAnim row / RpSkin matrix count mismatch");
        r.need(!keys.keys.empty()&&keys.keys.size()<=rows.size(),"SSF source model keys bounded");
        for(const auto key:keys.keys)r.need(key!=0&&(key==0xffffffffu||std::count(keys.keys.begin(),keys.keys.end(),key)==1),
            "SSF source keys cannot contain terminators or duplicate concrete keys");
        const auto holes=std::count(keys.keys.begin(),keys.keys.end(),0xffffffffu);
        RetailSsfSkinBinding out;out.policy=policy;out.source_keys=std::move(keys);out.nodes.resize(rows.size());
        out.model_slot_rows.resize(rows.size()+std::size_t(holes));
        std::vector<std::optional<std::size_t>> direct(rows.size()),aliases(rows.size());
        for(std::size_t row=0;row<rows.size();++row){
            const auto id=rows[row].id;
            for(std::size_t slot=0;slot<out.source_keys.keys.size();++slot){
                const auto key=out.source_keys.keys[slot];if(key==0xffffffffu||(id&0xfff07fffu)!=key)continue;
                if((id&0x8000u)==0){
                    if(!out.model_slot_rows[slot]){out.model_slot_rows[slot]=row;direct[row]=slot;}
                }else{r.need(!aliases[row],"SSF ambiguous structural source key",row);aliases[row]=slot;}
            }
        }
        std::size_t fallback=0;std::optional<std::size_t> parent;std::vector<std::optional<std::size_t>> stack;
        for(std::size_t row=0;row<rows.size();++row){
            auto& node=out.nodes[row];node.parent_row=parent;
            if(direct[row])node.model_slot=*direct[row];
            else{
                while(fallback<out.model_slot_rows.size()&&(out.model_slot_rows[fallback]||
                    (fallback<out.source_keys.keys.size()&&out.source_keys.keys[fallback]==0xffffffffu)))++fallback;
                r.need(fallback<out.model_slot_rows.size(),"SSF source fallback node slot exhausted",row);
                node.model_slot=fallback;out.model_slot_rows[fallback]=row;
                if(aliases[row]){r.need(bool(out.model_slot_rows[*aliases[row]]),"SSF structural alias lacks normal source node",row);
                    node.alias_row=out.model_slot_rows[*aliases[row]];r.need(*node.alias_row!=row,"SSF self structural alias",row);}
            }
            // 15F890..F8B8 pushes the OLD parent, then optionally pops it.
            if(rows[row].flags&2u)stack.push_back(parent);
            parent=row;
            if(rows[row].flags&1u){r.need(!stack.empty(),"SSF source parent-stack underflow",row);parent=stack.back();stack.pop_back();}
        }
        r.need(stack.empty(),"SSF source parent-stack unbalanced");
        return out;
    }catch(const Rejected&){return {};}
    catch(const std::bad_alloc&){failure={"SSF skin binding allocation",0};}
    catch(...){failure={"SSF skin binding native exception",0};}return {};
}
} // namespace mka::retail
