from pathlib import Path
import json,struct,hashlib
O=Path(__file__).resolve().parent;R=O.parent;F=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\external\forks\ps2-native-recomp')
expected=json.loads((O/'PORTABLE_EXPECTED_ATTRIBUTES01.json').read_bytes());mut=json.loads((O/'MUTATION_OFFSETS01.json').read_bytes());meta=json.loads((R/'emitter01/vif10301/VIF_COMMAND_METADATA.private.json').read_bytes())
def pin(p):return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(n,v):(O/n).write_bytes((json.dumps(v,indent=2)+'\n').encode())
goldens=[]
for g in expected['geometries']:
 goldens.append('    {%d,%d,%d,%d,%d,"%s",0x%sull,"%s",0x%sull},'%(g['geometry'],g['declared_triangles'],g['declared_vertices'],g['output_slots'],g['triangle_count'],g['attributes27']['sha256'],g['attributes27']['fnv1a64'],g['triangles_geometry_global_indices']['sha256'],g['triangles_geometry_global_indices']['fnv1a64']))
meshes=[]
for g in expected['meshes']:
 meshes.append('    {%d,%d,%d,%d,%d,%d,"%s",0x%sull,"%s",0x%sull},'%(g['geometry'],g['mesh'],g['material'],g['geometry_global_vertex_start'],g['output_slots'],g['triangle_count'],g['attributes27']['sha256'],g['attributes27']['fnv1a64'],g['triangles_geometry_global_indices']['sha256'],g['triangles_geometry_global_indices']['fnv1a64']))
# Additional tests use exact original command metadata, not candidate internals.
packet=next(p for p in meta['packets']if p['geometry']==103 and p['mesh']==2)
header=next(c for c in packet['commands']if 'batch_header_bytes'in c)
normal=next(c for c in packet['commands']if(c.get('fmt'),c.get('addr'))==('6a','012'))
uv=next(c for c in packet['commands']if(c.get('fmt'),c.get('addr'))==('64','013'))
base=[]
for i,label in enumerate(['single','dual','copy_rows','output']):
 value=header['batch_header_bytes'][i];new=value-1 if value else 1
 base.append({'name':'wrong_'+label+'_count','offset_in_rw':header['offset']+4+i,'before_hex':bytes([value]).hex(),'after_hex':bytes([new]).hex()})
base.extend({k:v for k,v in row.items()if k in ['name','offset_in_rw','before_hex','after_hex']}for row in mut['mutations']if row['name']!='header_output_count_mismatch')
copy=next(x for x in mut['mutations']if x['name']=='copy_source_undefined_previous_endpoint')
base.append({'name':'copy_source_nonprevious_bank','offset_in_rw':copy['offset_in_rw'],'before_hex':copy['before_hex'],'after_hex':struct.pack('<H',723).hex(),'limit':'Actual source copy sites exist only in batch1. This rejects the other bank; it is not represented as an authentic populated two-batches-old source in the same packet.'})
dual=next(x for x in mut['mutations']if x['name']=='first_dual_second_destination_conflict')
base.append({'name':'fresh_destination_outside_output_interval','offset_in_rw':dual['offset_in_rw'],'before_hex':dual['before_hex'],'after_hex':struct.pack('<H',0x8000|445).hex()})
for name,c in [('missing_normal_attribute_slot',normal),('missing_uv_attribute_slot',uv)]:
 word=int(c['word'],16);replacement=(word&~0x3ff)|0x015
 base.append({'name':name,'offset_in_rw':c['offset'],'before_hex':struct.pack('<I',word).hex(),'after_hex':struct.pack('<I',replacement).hex(),'meaning':'UNPACK retains payload/type/count but targets unsupported fieldslot015, so required original input attribute is absent.'})
assert len(base)==12
patches=[]
for m in base:
 a,b=bytes.fromhex(m['before_hex']),bytes.fromhex(m['after_hex']);assert len(a)==len(b)<=4 and a!=b
 patches.append('    {"%s",%du,%du,0x%08xu,0x%08xu},'%(m['name'],m['offset_in_rw'],len(a),int.from_bytes(a,'little'),int.from_bytes(b,'little')))
text=r'''// Fixed authentic BACKGROUND103/104 CPU attribute/topology component.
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
@GEOMETRIES@
};
struct MeshGolden{unsigned geometry,mesh,material,begin,slots,triangles;const char* attribute_sha;std::uint64_t attribute_fnv;const char* triangle_sha;std::uint64_t triangle_fnv;};
constexpr MeshGolden mesh_goldens[]{
@MESHES@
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
@PATCHES@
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
'''
text=text.replace('@GEOMETRIES@','\n'.join(goldens)).replace('@MESHES@','\n'.join(meshes)).replace('@PATCHES@','\n'.join(patches))
assert '@GEOMETRIES@'not in text and '@MESHES@'not in text and '@PATCHES@'not in text
p=O/'proposal/tests/test_retail_armory_background_topology.cpp';p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();p.write_bytes(text.encode())
save('ADDITIONAL_MUTATIONS03.json',{'status':'ORIGINAL_METADATA_ONLY_OFFSETS_PRECHECKS_NOT_RUNTIME_TEST_RESULTS','patches':base,'truncation_extent':header['offset']+4+2,'older_bank_limit':'Actual copy rows occur only at batch1. Nonprevious-bank source test rejects alternate bank723; no authentic populated two-batches-old source is fabricated.'})
save('CPU_FIXTURE_PROPOSAL03.json',{'status':'D_ONLY_PUBLIC_API_FIXTURE_AUTHORED_NOT_BUILT','fixture':pin(p),'controller':pin(Path(__file__)),'expected':pin(O/'PORTABLE_EXPECTED_ATTRIBUTES01.json'),'original_reference':pin(O/'REFERENCE_RECEIPT01.json'),'identity_recheck':pin(O/'SOURCE_IDENTITY_RECHECK02.json'),'mutations':pin(O/'ADDITIONAL_MUTATIONS03.json'),'public_headers':[pin(F/n)for n in ['runtime/include/mka/retail_ssf_geometry.hpp','runtime/include/mka/retail_ssf_bundle.hpp','runtime/include/mka/retail_archive.hpp','runtime/include/mka/art_section_data.hpp','tests/native_test_sha256.hpp']],'target':'test_native_retail_armory_background_topology','argv':['{original_volume}'],'ready_marker':'NATIVE_ARMORY_BACKGROUND_TOPOLOGY_READY','positive_marker':'PASS_NATIVE_ARMORY_BACKGROUND_TOPOLOGY','negative_case_count':17,'count_explanation':'Unknown/missing profile for both geometries4 +truncated batch header1 +12 exact original-byte patches.','compile_requirements':'Public native content/archive/SSF/geometry runtime libraries plus existing bcrypt-linked NativeTestSha256 helper. Parent owns actual CMake and builds.','candidate_source_or_outputs_read':0,'canonical_edits':0,'builds':0,'tests_executed':0,'oracle_runs':0,'limitations':['Expected raw attribute/triangle projection is separate from execution of original VU transform/light/cull/GS raster.','Attribute extension chronology is after parent-authored UNBUILT candidate; candidate algorithm and outputs stayed unread.','Actual malformed-case rejection and hash agreement are unexecuted fixture expectations, not reported results.','No original payload or raw attribute array is embedded in the authored fixture.']})
print(json.dumps(pin(O/'CPU_FIXTURE_PROPOSAL03.json'),indent=2))
