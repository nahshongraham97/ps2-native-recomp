// Fixed authentic BACKGROUND103/104 CPU attribute/topology component.
// Expected hashes come only from optimized-reference01 original source-identity
// projection. Mapping/count proof predates candidate; attribute extension was
// made after an authored UNBUILT candidate, whose source/outputs stayed unread.
// No original payload, VU execution, physical EE/raster or whole-game claim.
#include "native_test_sha256.hpp"
#include "mka/retail_archive.hpp"
#include "mka/retail_ssf_bundle.hpp"
#include "mka/retail_ssf_geometry.hpp"
#include <bit>
#include <cstdio>
#include <filesystem>
#include <limits>
#include <span>
#include <stdexcept>
#include <string_view>
#include <vector>
namespace {
using namespace mka::retail;
using Bytes=std::vector<unsigned char>;
std::size_t checks{},negative_cases{};
void require(bool yes,const char* message){++checks;if(!yes)throw std::runtime_error(message);}
struct Digest{std::string sha;std::uint64_t fnv;};
Digest digest(std::span<const unsigned char> bytes){NativeTestSha256 hash;hash.add(bytes.data(),bytes.size());
 std::uint64_t fnv=0xcbf29ce484222325ull;for(auto b:bytes)fnv=(fnv^b)*0x100000001b3ull;return {hash.finish(),fnv};}
Digest digest(std::span<const std::byte> bytes){return digest({reinterpret_cast<const unsigned char*>(bytes.data()),bytes.size()});}
void word(Bytes& out,std::uint32_t value){for(unsigned i=0;i<4;++i)out.push_back(static_cast<unsigned char>(value>>(8*i)));}
std::uint32_t read_word(std::span<const std::byte> bytes,std::size_t offset){require(offset<=bytes.size()&&bytes.size()-offset>=4,"bounded original input word");
 std::uint32_t value=0;for(unsigned i=0;i<4;++i)value|=std::uint32_t(std::to_integer<unsigned char>(bytes[offset+i]))<<(8*i);return value;}
Bytes attributes(std::span<const RetailSsfGeometryVertex> vertices){Bytes out;out.reserve(vertices.size()*27);
 for(const auto& v:vertices){for(float f:{v.position.x,v.position.y,v.position.z,v.uv[0],v.uv[1]})word(out,std::bit_cast<std::uint32_t>(f));
  for(auto c:v.stored_color)out.push_back(c);require(v.quantized_normal.has_value(),"every projected native output retains signed raw normal bytes");
  for(auto n:*v.quantized_normal)out.push_back(static_cast<unsigned char>(n));}
 return out;}
void triangle(Bytes& out,const RetailSsfGeometryTriangle& t){for(auto i:t.vertices){require(i<=std::numeric_limits<std::uint32_t>::max(),"portable native triangle index32");word(out,static_cast<std::uint32_t>(i));}
 require(t.material<=std::numeric_limits<std::uint32_t>::max(),"portable native material index32");word(out,static_cast<std::uint32_t>(t.material));}
struct Golden{unsigned geometry,declared_triangles,declared_vertices,slots,triangles;const char* attribute_sha;std::uint64_t attribute_fnv;const char* triangle_sha;std::uint64_t triangle_fnv;};
constexpr Golden goldens[]{
    {103,848,1638,1718,848,"6be50f02233e3894bb7b84ed7b6191ae42c8859d14e4477e5f19130196f13479",0x7ce8105c9f511c3full,"d94521bbe8c049454d618004653478c397f37bc9823ac3eb7d4272fd69ddebd6",0x7b7d8761874996cfull},
    {104,176,192,220,152,"ff41af266f9821fa46d8c04c83495643f9891bc9c2d1092be59c700df8303f44",0x9d6ffc17afc4a9daull,"83a6f81eaf7ea2c3d97a42654d6e865c97eb46e74939121cab3b5e356e838cb4",0xc909583257399321ull},
};
struct MeshGolden{unsigned geometry,mesh,material,begin,slots,triangles;const char* attribute_sha;std::uint64_t attribute_fnv;const char* triangle_sha;std::uint64_t triangle_fnv;};
constexpr MeshGolden mesh_goldens[]{
    {103,0,0,0,172,84,"937cf40696a48d5c8132c0d2bc6e5a7c0ea6c6000df8614ab7f0c5c15b747120",0x56687ad1eeaf4a9full,"a1008032b6f26875df1d6d1800d06d44be160f4545d21127a4d67cf609501617",0xede8e139a455db9dull},
    {103,1,1,172,1237,572,"adb3f662450669f0ff1807d6972205053f0644f24e8d8ab0a0dad4df15f06a30",0xad00607db3241d2dull,"cef21de3d74974efe200487a5ed89e79c927bfa883ccdf8402fadfdd019ab29d",0x3521d7ae99b6532bull},
    {103,2,2,1409,128,80,"1c5b0b5f914a16ffde50fe47aeaf81be6046b2ac4be83ea8f4fbd9f17463b586",0x9c54beafd4401f4dull,"5aca580208885a4854d027fc247a4ecd86b58571e6e48c0487921dc67a794189",0xf98fd38033bb7ba6ull},
    {103,3,3,1537,181,112,"608a36dbd468fa9e2666ef5d84af46ef350fc849600cbff0d04a5c1cc9c3f7be",0xe9dfb57d86fea09dull,"910998210aee69186b0181436f08c29035b3c2dd4f6ffbf956c975af3778718f",0x611f961970c86436ull},
    {104,0,0,0,220,152,"ff41af266f9821fa46d8c04c83495643f9891bc9c2d1092be59c700df8303f44",0x9d6ffc17afc4a9daull,"83a6f81eaf7ea2c3d97a42654d6e865c97eb46e74939121cab3b5e356e838cb4",0xc909583257399321ull},
};
constexpr auto profile=RetailSsfNativeTopologyProfile::armory_background_single_dual_copy;
const Golden& golden(unsigned geometry){for(const auto& g:goldens)if(g.geometry==geometry)return g;throw std::runtime_error("bounded geometry golden");}
void verify(const RetailSsfGeometryData& data,unsigned geometry){const auto& g=golden(geometry);
 require(data.atomic_index==geometry&&data.geometry_index==geometry&&data.morph_index==0&&data.morph_count==1,"actual selected atomic geometry and morph correspondence");
 require(data.is_native_ps2_vif&&data.native_topology==profile&&data.has_colors&&data.has_uv&&data.has_normals&&!data.skin,
  "explicit optimized unskinned attribute topology profile retained");
 require(data.native_declared_triangle_count==g.declared_triangles,"original native declared triangle metadata retained separately");
 require(data.vertices.size()==g.slots&&data.triangles.size()==g.triangles,"source complete output-slot and enabled triangle counts");
 const auto a=digest(attributes(data.vertices));require(a.sha==g.attribute_sha&&a.fnv==g.attribute_fnv,"independent complete attribute27 SHA256 and FNV64");
 Bytes all;all.reserve(data.triangles.size()*16);for(const auto& t:data.triangles){for(auto i:t.vertices)require(i<data.vertices.size(),"native triangle references actual projected output");triangle(all,t);}
 const auto t=digest(all);require(t.sha==g.triangle_sha&&t.fnv==g.triangle_fnv,"independent triangle16 index material SHA256 and FNV64");
 std::size_t mesh_count=0,total_slots=0,total_triangles=0;
 for(const auto& m:mesh_goldens)if(m.geometry==geometry){++mesh_count;require(m.begin==total_slots&&m.begin+m.slots<=data.vertices.size(),"original packet order complete mesh output interval");
  const auto bytes=attributes(std::span<const RetailSsfGeometryVertex>(data.vertices).subspan(m.begin,m.slots));const auto ma=digest(bytes);
  require(ma.sha==m.attribute_sha&&ma.fnv==m.attribute_fnv,"independent permesh complete attribute27 hash");
  Bytes tuples;std::size_t count=0;
  for(const auto& tri:data.triangles)if(tri.material==m.material){for(auto i:tri.vertices)require(i>=m.begin&&i<m.begin+m.slots,"mesh material triangle preserves its own packet output indices");triangle(tuples,tri);++count;}
  const auto mt=digest(tuples);require(count==m.triangles&&mt.sha==m.triangle_sha&&mt.fnv==m.triangle_fnv,"independent permesh triangle count order and material hash");
  total_slots+=m.slots;total_triangles+=count;
 }
 require(data.materials.size()==mesh_count&&total_slots==g.slots&&total_triangles==g.triangles,"all five original material packets retained across selected geometries");
 if(geometry==104)require(data.native_declared_triangle_count==176&&data.triangles.size()==152,"BG104 declaration176 is not rewritten to enabled152");
}
struct Patch{const char* name;std::size_t offset;unsigned width;std::uint32_t before,after;};
constexpr Patch patches[]{
    {"wrong_single_count",932640u,1u,0x00000029u,0x00000028u},
    {"wrong_dual_count",932641u,1u,0x0000000eu,0x0000000du},
    {"wrong_copy_rows_count",932642u,1u,0x00000000u,0x00000001u},
    {"wrong_output_count",932643u,1u,0x00000045u,0x00000044u},
    {"first_dual_second_destination_conflict",934362u,2u,0x000080fau,0x000000f4u},
    {"copy_source_undefined_previous_endpoint",938032u,2u,0x000001a5u,0x000001b1u},
    {"copy_source_misaligned",938032u,2u,0x000001a5u,0x000001a6u},
    {"copy_destination_duplicate_pair",938038u,2u,0x000002e5u,0x000002d9u},
    {"copy_source_nonprevious_bank",938032u,2u,0x000001a5u,0x000002d3u},
    {"fresh_destination_outside_output_interval",934362u,2u,0x000080fau,0x000081bdu},
    {"missing_normal_attribute_slot",933312u,4u,0x6a378012u,0x6a378015u},
    {"missing_uv_attribute_slot",933484u,4u,0x64378013u,0x64378015u},
};
void reject(std::span<const std::byte> bytes,RetailSsfGeometrySelection selection,const char* name){
 RetailSsfGeometryFailure failure;std::optional<RetailSsfGeometryData> result;bool threw=false;
 try{result=decode_retail_ssf_geometry(bytes,selection,failure);}catch(...){threw=true;}
 if(threw||result||failure.kind==RetailSsfGeometryError::none||failure.kind==RetailSsfGeometryError::native_exception||!failure.operation||!*failure.operation)
  std::fprintf(stderr,"negative %s: threw=%u accepted=%u kind=%u operation=%s\n",name,unsigned(threw),unsigned(bool(result)),unsigned(failure.kind),failure.operation?failure.operation:"");
 require(!threw&&!result&&failure.kind!=RetailSsfGeometryError::none&&failure.kind!=RetailSsfGeometryError::native_exception&&failure.operation&&*failure.operation,name);++negative_cases;
}
void run(const std::filesystem::path& root){
 mka::content::ContentVolumeFailure vf;auto volume=mka::content::NativeContentVolume::open(root,vf);require(bool(volume),"actual original content volume");
 auto file=volume->open_resource("mkda.pak",vf);require(bool(file),"actual original PAK resource");RetailArchiveFailure af;
 auto archive=NativeRetailArchive::open(std::move(*file),af);require(bool(archive),"actual original PAK directory");RetailSsfBundleFailure bf;
 auto bundle=NativeRetailSsfBundle::open(*archive,0,bf);require(bool(bundle),"actual PAK member0 Armory SSF");
 auto art=bundle->open_art_section(0,bf);require(bool(art),"actual Armory art section0");auto clump=art->clump("BACKGROUND",bf);require(bool(clump),"actual named BACKGROUND full clump view");
 require(clump->first_texture()==0&&clump->last_texture()==41&&clump->resource().record().payload_offset==3968,"original BACKGROUND directory and texture wrapper identity");
 const auto resource_hash=digest(clump->resource().bytes());require(resource_hash.sha=="3c0441d1c9d0dcb200f0825891b3e372a9b5d191f2003375052894c95bc6de00","authenticated original BACKGROUND resource extent");
 const auto source_offset=std::uint64_t(clump->resource().record().payload_offset)+8u;
 const auto source=clump->rw_bytes();require(source.size()==977716,"complete original bounded BACKGROUND RW clump");
 const std::vector<std::byte> original(source.begin(),source.end());const auto input_hash=digest(original).sha;
 std::puts("NATIVE_ARMORY_BACKGROUND_TOPOLOGY_READY");std::fflush(stdout);
 std::array<RetailSsfGeometryData,2> baseline;
 for(unsigned i=0;i<2;++i){const unsigned gi=103+i;RetailSsfGeometryFailure f;auto decoded=decode_retail_ssf_geometry(original,{gi,0,source_offset,profile},f);
  if(!decoded)std::fprintf(stderr,"geometry%u decode refused: %s offset%zu\n",gi,f.operation,f.offset);
  require(decoded&&f.kind==RetailSsfGeometryError::none,"authentic explicitly selected optimized BG geometry decoded");baseline[i]=std::move(*decoded);verify(baseline[i],gi);
 }
 for(unsigned gi:{103u,104u}){
  reject(original,{gi,0,source_offset,static_cast<RetailSsfNativeTopologyProfile>(0x7fffffff)},"unknown native topology profile must refuse");
  reject(original,{gi,0,source_offset},"missing explicit optimized topology profile remains refused");
 }
 constexpr std::size_t first_optimized_header=932640;
 reject(std::span<const std::byte>(original).first(first_optimized_header+2),{103,0,source_offset,profile},"truncated selected original batch header refuses without exception");
 for(const auto& patch:patches){
  require(patch.offset<=original.size()&&patch.width<=original.size()-patch.offset,"original mutation offset bounded");
  std::uint32_t old=0;for(unsigned i=0;i<patch.width;++i)old|=std::uint32_t(std::to_integer<unsigned char>(original[patch.offset+i]))<<(8*i);
  require(old==patch.before,"negative mutation prechecks pinned original input bytes");
  auto corrupt=original;for(unsigned i=0;i<patch.width;++i)corrupt[patch.offset+i]=std::byte((patch.after>>(8*i))&255u);
  reject(corrupt,{103,0,source_offset,profile},patch.name);
  require(digest(original).sha==input_hash,"corrupt decode cannot mutate original baseline input");
  verify(baseline[0],103);verify(baseline[1],104);
 }
 for(unsigned i=0;i<2;++i){RetailSsfGeometryFailure f;auto decoded=decode_retail_ssf_geometry(original,{103u+i,0,source_offset,profile},f);
  require(decoded&&f.kind==RetailSsfGeometryError::none,"baseline valid again after every corrupt input family");verify(*decoded,103u+i);}
 require(digest(original).sha==input_hash&&digest(source).sha==input_hash,"retained original full clump remains unchanged after all negative inputs");
 std::printf("PASS_NATIVE_ARMORY_BACKGROUND_TOPOLOGY checks=%zu geometries=2 packets=5 batches=36 output_slots=1718/220 triangles=848/152 declared_triangles=848/176 negative_cases=%zu policy=source_raw_attribute_projection_only\n",checks,negative_cases);
}
}
int main(int argc,char** argv){if(argc!=2){std::fprintf(stderr,"usage: test_native_retail_armory_background_topology ORIGINAL_CONTENT_VOLUME\n");return 2;}
 try{run(argv[1]);return 0;}catch(const std::exception& e){std::fprintf(stderr,"FAIL background topology: %s\n",e.what());return 1;}}
