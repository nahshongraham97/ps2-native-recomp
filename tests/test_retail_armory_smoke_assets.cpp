#include "mka/retail_ssf_bundle.hpp"
#include "mka/retail_ssf_texture.hpp"
#include "native_test_sha256.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <stdexcept>
using namespace mka::retail;
namespace {
bool fail_next{};
std::size_t checks{};
void check(bool good,const char* why){++checks;if(!good)throw std::runtime_error(why);}
std::string digest(std::span<const std::byte> bytes){NativeTestSha256 h;h.add(bytes.data(),bytes.size());return h.finish();}
std::uint32_t word(std::span<const std::byte> bytes,std::size_t offset){
 check(offset<=bytes.size()&&bytes.size()-offset>=4,"original script word range");
 return std::to_integer<std::uint32_t>(bytes[offset])|
   (std::to_integer<std::uint32_t>(bytes[offset+1])<<8)|
   (std::to_integer<std::uint32_t>(bytes[offset+2])<<16)|
   (std::to_integer<std::uint32_t>(bytes[offset+3])<<24);
}
}
void* operator new(std::size_t bytes){if(fail_next){fail_next=false;throw std::bad_alloc();}if(auto* p=std::malloc(bytes?bytes:1))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,std::size_t)noexcept{std::free(p);}
int main(int argc,char** argv)try{
 check(argc==2,"usage: test_native_retail_armory_smoke_assets ORIGINAL_NATIVE_VOLUME");
 mka::content::ContentVolumeFailure vf;auto volume=mka::content::NativeContentVolume::open(std::filesystem::path(argv[1]),vf);check(bool(volume),"actual native content volume");
 auto file=volume->open_resource("mkda.pak",vf);check(bool(file),"explicit host-file PAK");
 RetailArchiveFailure af;auto archive=NativeRetailArchive::open(std::move(*file),af);check(bool(archive),"actual bounded archive");
 RetailSsfBundleFailure f;auto bundle=NativeRetailSsfBundle::open(*archive,0,f);check(bool(bundle),"actual Armory member0");
 check(bundle->sections().size()>2&&bundle->sections()[2].raw_type==2&&bundle->sections()[2].offset==2279424&&bundle->sections()[2].size==25536,"original direct type2 script extent");
 check(!bundle->copy_script_section(bundle->sections().size(),f)&&f.kind==RetailSsfBundleError::invalid_section_index,"script invalid index fails closed");
 check(!bundle->copy_script_section(0,f)&&f.kind==RetailSsfBundleError::unsupported_section_type,"art SEC is not a script");
 fail_next=true;auto failed=bundle->copy_script_section(2,f);fail_next=false;
 check(!failed&&f.kind==RetailSsfBundleError::allocation,"script allocation failure publishes no partial bytes");
 auto script=bundle->copy_script_section(2,f);check(script&&script->size()==25536,"owned actual MKO bytes");
 check(digest(*script)=="0f458f4c92f275c997c8343385619afafc6d7686ec6163477b49653400128163","original authenticated module hash");
 constexpr std::array<std::uint32_t,8> header{57,12592,4444,1840,72,91,91,2228};
 for(std::size_t i=0;i<header.size();++i)check(word(*script,4*i)==header[i],"actual MKO header has no invented magic or version");
 check(word(*script,14088)==0x40000000u&&word(*script,14176)==0x3f800000u&&word(*script,14180)==0x3fa00000u&&word(*script,14224)==0x40490fd9u&&word(*script,14228)==0x40c90fdau,"actual fixed duration,size and rotation input words");
 auto art=bundle->open_art_section(0,f);check(bool(art),"actual Armory art SEC");
 auto resource=art->resource("ARMORY_SMOKEPUFF",f);
 check(resource&&resource->index()==9&&resource->record().raw_type==2&&resource->record().payload_offset==1069696,"actual directory identity remains separate from empty wrapper name");
 check(resource->bytes().size()==5888&&digest(resource->bytes())=="870f4def477826f5867b00747d20033248c270f43477a02fc57b690885460ecc","authenticated type2 texture payload");
 RetailSsfTextureFailure tf;auto texture=decode_retail_ssf_texture(resource->bytes(),resource->record().payload_offset,tf);
 check(texture&&texture->name.empty()&&texture->width==64&&texture->height==64&&texture->sampler_metadata==0x1102u,"source empty-name unaligned wrapper and sampler");
 check(texture->source_alpha_class==RetailSsfTextureAlphaClass::rgba&&texture->rgba_raw_alpha.size()==16384,"source alpha-capable64x64 image");
 check(digest(std::as_bytes(std::span(texture->indices)))=="1097e29711e3ec6324889fd704d926c1bcc9053246c9a15ed42302f8a56750c1","independently decoded original indices");
 check(digest(std::as_bytes(std::span(texture->rgba_raw_alpha)))=="1e5201d7236f04aac6ba0ffa32fb4ce4e2b9f4ef9636c84125fe4400161d7552","independently decoded original raw-alpha image");
 unsigned maximum_alpha=0;for(std::size_t i=3;i<texture->rgba_raw_alpha.size();i+=4)maximum_alpha=std::max(maximum_alpha,unsigned(texture->rgba_raw_alpha[i]));
 check(maximum_alpha==74,"raw alpha is preserved, not expanded to255");
 check(!decode_retail_ssf_texture(resource->bytes().first(12),resource->record().payload_offset,tf)&&tf.kind==RetailSsfTextureError::truncated,"empty wrapper still requires complete bounded dimensions/chunks");
 bundle.reset();archive.reset();art.reset();resource.reset();
 check(digest(*script)=="0f458f4c92f275c997c8343385619afafc6d7686ec6163477b49653400128163","script copy outlives actual bundle/archive owners");
 std::printf("PASS authentic Armory smoke script/texture assets %zu checks (no script execution or gameplay claim)\n",checks);return 0;
}catch(const std::exception& e){fail_next=false;std::fprintf(stderr,"FAIL smoke assets: %s\n",e.what());return 1;}
