#include "mka/retail_armory_smoke_definition.hpp"
#include <algorithm>
#include <new>
#include <stdexcept>
#include <utility>
#include <vector>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <bcrypt.h>
#endif

namespace mka::retail {
namespace {
using Error=RetailArmorySmokeDefinitionError;
using Failure=RetailArmorySmokeDefinitionFailure;
bool fail(Failure& f,Error kind,const char* operation) noexcept { f={kind,operation};return false; }
struct Row { std::array<std::uint32_t,5> words{};std::size_t links{}; };
struct Reader {
    std::span<const std::byte> bytes;
    Failure& failure;
    bool range(std::size_t at,std::size_t size) noexcept {
        return (at<=bytes.size()&&size<=bytes.size()-at)||fail(failure,Error::truncated,"Armory smoke MKO serialized range");
    }
    std::uint32_t word(std::size_t at) const noexcept {
        return std::to_integer<std::uint32_t>(bytes[at])|
            (std::to_integer<std::uint32_t>(bytes[at+1])<<8)|
            (std::to_integer<std::uint32_t>(bytes[at+2])<<16)|
            (std::to_integer<std::uint32_t>(bytes[at+3])<<24);
    }
    bool row(std::size_t& cursor,Row& out) noexcept {
        if(!range(cursor,20))return false;
        for(std::size_t i=0;i<5;++i)out.words[i]=word(cursor+4*i);
        cursor+=20;out.links=cursor;
        if(out.words[4]>(bytes.size()-cursor)/4)
            return fail(failure,Error::invalid_table_range,"Armory smoke MKO descriptor links exceed input");
        cursor+=std::size_t(out.words[4])*4;return true;
    }
    bool string(std::size_t base,std::size_t size,std::uint32_t offset,std::string_view& out) noexcept {
        if(offset>=size)return fail(failure,Error::invalid_name,"Armory smoke MKO string offset");
        const auto start=base+offset,end=base+size;auto at=start;
        while(at<end&&bytes[at]!=std::byte{0})++at;
        if(at==end)return fail(failure,Error::invalid_name,"Armory smoke MKO unterminated string");
        out={reinterpret_cast<const char*>(bytes.data()+start),at-start};return true;
    }
    bool name(const Row& row,std::string_view expected) noexcept {
        std::string_view got;
        return row.words[0]!=0&&string(4344,4444,row.words[0]-1,got)&&
            (got==expected||fail(failure,Error::unsupported_definition,"Armory smoke MKO selected declaration name"));
    }
    bool literal(std::size_t at,std::uint32_t expected) noexcept {
        return word(at)==expected||fail(failure,Error::unsupported_literal,"Armory smoke MKO fixed source literal");
    }
};
#ifdef _WIN32
struct HashProvider {
    BCRYPT_ALG_HANDLE algorithm{};
    BCRYPT_HASH_HANDLE hash{};
    std::vector<unsigned char> object;
    ~HashProvider(){if(hash)BCryptDestroyHash(hash);if(algorithm)BCryptCloseAlgorithmProvider(algorithm,0);}
    bool open(Failure& f) {
        ULONG size=0,used=0;
        if(BCryptOpenAlgorithmProvider(&algorithm,BCRYPT_SHA256_ALGORITHM,nullptr,0)<0||
           BCryptGetProperty(algorithm,BCRYPT_OBJECT_LENGTH,reinterpret_cast<PUCHAR>(&size),sizeof(size),&used,0)<0||
           used!=sizeof(size))return fail(f,Error::verification_unavailable,"Armory smoke SHA256 provider");
        object.resize(size);return true;
    }
    bool matches(std::span<const std::byte> bytes,const char* expected,Failure& f,Error mismatch,const char* operation) noexcept {
        if(hash){BCryptDestroyHash(hash);hash=nullptr;}
        std::array<unsigned char,32> digest{};
        // All hashed spans have already been bounded to this 25536-byte profile.
        if(BCryptCreateHash(algorithm,&hash,object.data(),static_cast<ULONG>(object.size()),nullptr,0,0)<0||
           BCryptHashData(hash,reinterpret_cast<PUCHAR>(const_cast<std::byte*>(bytes.data())),static_cast<ULONG>(bytes.size()),0)<0||
           BCryptFinishHash(hash,digest.data(),static_cast<ULONG>(digest.size()),0)<0)
            return fail(f,Error::verification_unavailable,"Armory smoke SHA256 digest");
        constexpr char hex[]="0123456789abcdef";
        for(std::size_t i=0;i<digest.size();++i)
            if(hex[digest[i]>>4]!=expected[2*i]||hex[digest[i]&15]!=expected[2*i+1])return fail(f,mismatch,operation);
        return true;
    }
};
#endif
} // namespace

std::optional<NativeRetailArmorySmokeDefinition> NativeRetailArmorySmokeDefinition::decode(
    std::span<const std::byte> bytes,Failure& failure) noexcept try {
    failure={};Reader r{bytes,failure};
    if(bytes.size()<25536){fail(failure,Error::truncated,"Armory smoke MKO complete fixed module");return {};}
    if(bytes.size()!=25536){fail(failure,Error::unsupported_module,"Armory smoke MKO fixed module extent");return {};}
    // Original2170E0 supplies this MKA layout; the header has no magic/version.
    constexpr std::array<std::uint32_t,8> header={57,12592,4444,1840,72,91,91,2228};
    for(std::size_t i=0;i<header.size();++i)if(r.word(4*i)!=header[i]){
        fail(failure,Error::unsupported_header,"Armory smoke MKO eight source header words");return {};
    }
    std::array<Row,57> functions{};std::array<Row,91> variables{};
    std::size_t cursor=32+4*functions.size();
    for(auto& row:functions)if(!r.row(cursor,row))return {};
    if(!r.range(cursor,4*variables.size()))return {};
    cursor+=4*variables.size();
    for(auto& row:variables)if(!r.row(cursor,row))return {};
    if(cursor!=4344){fail(failure,Error::invalid_table_range,"Armory smoke MKO source descriptor-table endpoint");return {};}
    for(const auto& row:functions){
        std::string_view name;
        if(row.words[0]==0||!r.string(4344,4444,row.words[0]-1,name)){
            if(failure.kind==Error::none)fail(failure,Error::invalid_name,"Armory smoke MKO function name");return {};
        }
        if(row.words[1]>12592/4||row.words[2]>12592-4*std::size_t(row.words[1])){
            fail(failure,Error::invalid_table_range,"Armory smoke MKO function code range");return {};
        }
    }
    for(const auto& row:variables){
        std::string_view name;
        if(row.words[0]==0||!r.string(4344,4444,row.words[0]-1,name)){
            if(failure.kind==Error::none)fail(failure,Error::invalid_name,"Armory smoke MKO variable name");return {};
        }
        if(row.words[1]>72||row.words[2]>2228/4){
            fail(failure,Error::invalid_table_range,"Armory smoke MKO variable type/data range");return {};
        }
    }
    const auto selected_variable=[&](std::size_t index,std::string_view name,std::uint32_t type_offset,
        std::uint32_t type_id,std::span<const unsigned char> fields,std::uint32_t payload_words,std::uint32_t links) {
        const auto& v=variables[index];
        if(!r.name(v,name))return false;
        if(v.words[1]!=type_offset||v.words[2]!=payload_words||v.words[3]!=1||v.words[4]!=links)
            return fail(failure,Error::unsupported_definition,"Armory smoke MKO selected variable descriptor");
        const auto schema=std::size_t(10628)+type_offset-1;
        if(!r.range(schema,5+fields.size())||r.word(schema)!=type_id||
           std::to_integer<unsigned char>(bytes[schema+4])!=fields.size())
            return fail(failure,Error::invalid_schema,"Armory smoke MKO selected source type schema");
        for(std::size_t i=0;i<fields.size();++i)if(std::to_integer<unsigned char>(bytes[schema+5+i])!=fields[i])
            return fail(failure,Error::invalid_schema,"Armory smoke MKO selected source field codes");
        const auto payload=std::size_t(10700)+4*std::size_t(payload_words);
        return r.range(payload,fields.size()*4)&&r.literal(payload-4,static_cast<std::uint32_t>(index+1));
    };
    constexpr std::array<unsigned char,4> emitter_fields={2,2,2,3},texture_fields={4,0,2,2};
    constexpr std::array<unsigned char,1> behavior_fields={3};
    constexpr std::array<unsigned char,10> effect_fields={4,0,0x85,0x85,0x85,2,2,2,0,2};
    if(!selected_variable(17,"rock_crush_smoke_emitter",1,1003,emitter_fields,97,0)||
       !selected_variable(18,"rock_crush_smoke_behaviors",13,1004,behavior_fields,102,0)||
       !selected_variable(19,"rock_crush_smoke_texture",21,1005,texture_fields,104,1)||
       !selected_variable(20,"rock_crush_smoke_effect",41,1007,effect_fields,109,4))return {};
    const auto selected_function=[&](std::size_t index,std::string_view name,std::uint32_t offset,std::uint32_t size,std::uint32_t links) {
        const auto& f=functions[index];
        return r.name(f,name)&&((f.words[1]==offset&&f.words[2]==size&&f.words[3]==0&&f.words[4]==links)||
            fail(failure,Error::unsupported_program,"Armory smoke MKO selected function descriptor"));
    };
    if(!selected_function(8,"rock_crush_smoke_emitter_code",288,176,0)||
       !selected_function(9,"rock_crush_smoke_behavior_0",332,136,0)||
       !selected_function(52,"armory_rock_crush_fx",2097,212,3))return {};
    const auto link=[&](std::size_t at,std::uint32_t expected){return r.word(at)==expected||fail(failure,Error::invalid_link,"Armory smoke MKO fixed local link");};
    if(!link(variables[19].links,1088)||!link(variables[20].links,1108)||
       !link(variables[20].links+4,0x80000014)||!link(variables[20].links+8,0x80000012)||
       !link(variables[20].links+12,0x80000013)||!link(functions[52].links,0x80000015)||
       !link(functions[52].links+4,112)||!link(functions[52].links+8,132))return {};
    for(const auto [offset,expected]:std::array<std::pair<std::uint32_t,std::string_view>,4>{{
        {1088,"ARMORY_SMOKEPUFF"},{1108,"rock_crush_smoke"},{112,"rock_crush_smoke"},{132,"rock_crush_smoke"}}}){
        std::string_view got;if(!r.string(8788,1840,offset,got))return {};
        if(got!=expected){fail(failure,Error::invalid_link,"Armory smoke MKO linked source string");return {};}
    }
    // These checks cover the original local variable/string-link encoding and
    // the selected source literals. They do not relocate or execute MKO code.
    constexpr std::array<std::pair<std::size_t,std::uint32_t>,49> literals={{
        {11088,0},{11092,0},{11096,0},{11100,9},{11108,10},
        {11116,1},{11120,6},{11124,0x3ea8f5c3},{11128,0x3f800000},
        {11136,1},{11140,0},{11144,0x80000001},{11148,0x80000002},{11152,0x80000003},
        {11156,0x3f800000},{11160,0},{11164,0x41400000},{11168,0},{11172,0},
        {14088,0x40000000},{14104,0},{14108,0},{14112,0},
        {14116,0x3d99999a},{14120,0x3d99999a},{14124,0x3d99999a},
        {14140,0},{14144,0x3d19999a},{14148,0x3d99999a},
        {14152,0x3d19999a},{14156,0x3c99999b},{14160,0x3d19999a},
        {14176,0x3f800000},{14180,0x3fa00000},
        {14196,110},{14200,76},{14204,61},{14208,255},
        {14224,0x40490fd9},{14228,0x40c90fda},{14244,0},{14248,0},
        {14296,0x3c75c290},{14316,0x40400000},{14320,6},{14324,0},
        {14344,0x41900000},{14348,0x40c00000},{14352,255}}};
    for(const auto [at,expected]:literals)if(!r.literal(at,expected))return {};
    if(!r.literal(14356,0)||!r.literal(14384,0x41c00000)||!r.literal(21428,6)||!r.literal(21520,52))return {};
#ifdef _WIN32
    HashProvider hash;if(!hash.open(failure))return {};
    if(!hash.matches(bytes.subspan(14080,176),"1ed9d05f4bc13688800593ed400ebc6398f9857cfbe32e3e9f0072b42a54a321",failure,Error::unsupported_program,"Armory smoke fixed emitter program")||
       !hash.matches(bytes.subspan(14256,136),"2ffa8d5e1e9c35da85457d56251c0956c18ec8e0632a31c51e922df50cc82967",failure,Error::unsupported_program,"Armory smoke fixed behavior program")||
       !hash.matches(bytes.subspan(21316,212),"a1fef3e2d9dbdf4aa056ca23108f7a3d066bad3eef939c6191922e6d41aebfc9",failure,Error::unsupported_program,"Armory smoke fixed factory program")||
       !hash.matches(bytes,"0f458f4c92f275c997c8343385619afafc6d7686ec6163477b49653400128163",failure,Error::unsupported_module,"Armory smoke authenticated armory_fx.mko profile"))return {};
#else
    fail(failure,Error::verification_unavailable,"Armory smoke SHA256 platform provider unavailable");return {};
#endif
    RetailArmorySmokeDefinitionValues v{};
    v.emitter_count=r.word(21428);v.particle_capacity=12;v.source_queue_key=static_cast<std::int32_t>(r.word(21520));
    for(std::size_t i=0;i<3;++i){
        v.emitter_origin_words[i]=r.word(11088+4*i);
        v.position_center_words[i]=r.word(14104+4*i);v.position_spread_words[i]=r.word(14116+4*i);
        v.velocity_center_words[i]=r.word(14140+4*i);v.velocity_spread_words[i]=r.word(14152+4*i);
    }
    v.duration_word=r.word(14088);v.rate_word=r.word(11156);
    v.size_center_word=r.word(14176);v.size_span_word=r.word(14180);
    v.angle_center_word=r.word(14224);v.angle_span_word=r.word(14228);
    for(std::size_t i=0;i<4;++i)v.rgba_words[i]=r.word(14196+4*i);
    v.initial_uv_words={r.word(14244),r.word(14248)};
    v.size_delta_word=r.word(14296);v.frame_period_word=r.word(14316);v.frame_count=r.word(14320);v.frame_mode=r.word(14324);
    v.fade_start_word=r.word(14344);v.fade_duration_word=r.word(14348);v.fade_from=r.word(14352);v.fade_to=r.word(14356);
    v.kill_age_word=r.word(14384);v.atlas_width_fraction_word=r.word(11124);v.atlas_scale_word=r.word(11128);
    return NativeRetailArmorySmokeDefinition{v};
} catch(const std::bad_alloc&){fail(failure,Error::allocation,"Armory smoke definition allocation");return {};}
  catch(const std::length_error&){fail(failure,Error::allocation,"Armory smoke definition host capacity");return {};}
  catch(...){fail(failure,Error::native_exception,"Armory smoke definition native exception");return {};}
} // namespace mka::retail
