#include "mka/retail_renderer_textures.hpp"
#include "retail_main_control.hpp"
#include <algorithm>
#include <limits>
#include <new>

namespace mka::retail {
namespace {
// Bounded native stream representation. No source-address/guest stream object.
struct Header {std::uint32_t kind{},size{},version{};};
struct TextureReader {
    std::span<const std::byte> bytes;
    std::size_t& cursor;
    RetailRendererTextureFailure& failure;
    bool fail(const char* operation) {
        failure.kind=RetailRendererTextureError::malformed_stream;
        failure.operation=operation;return false;
    }
    bool read(std::size_t count,std::span<const std::byte>& output) {
        if(cursor>bytes.size())return fail("Texture stream cursor outside input");
        if(count>bytes.size()-cursor){cursor=bytes.size();return fail("truncated Texture stream body");}
        output=bytes.subspan(cursor,count);cursor+=count;return true;
    }
    static std::uint32_t word(std::span<const std::byte> p) {
        return std::to_integer<std::uint32_t>(p[0])|
            std::to_integer<std::uint32_t>(p[1])<<8|
            std::to_integer<std::uint32_t>(p[2])<<16|
            std::to_integer<std::uint32_t>(p[3])<<24;
    }
    bool header(Header& h) {
        std::span<const std::byte> p;if(!read(12,p))return false;
        h.kind=word(p);h.size=word(p.subspan(4));const auto stamp=word(p.subspan(8));
        h.version=(stamp&0xffff0000u)?(((stamp>>14&0x3ff00u)+0x30000u)|(stamp>>16&0x3fu)):stamp<<8;
        return true;
    }
    bool version(const Header& h) {
        if(h.version>=0x34000u&&h.version<=0x36003u)return true;
        failure.kind=RetailRendererTextureError::unsupported_stream;
        failure.operation="Texture chunk version outside source34000..36003";return false;
    }
    bool find(std::uint32_t kind,Header& h) {
        while(header(h)) {
            if(h.kind==kind)return version(h);
            std::span<const std::byte> skipped;if(!read(h.size,skipped))return false;
        }
        return false;
    }
    bool string(std::string& output) {
        Header h;
        while(header(h)) {
            // Unlike FindChunk, original1A4580 checks every visited header.
            if(!version(h))return false;
            std::span<const std::byte> p;if(!read(h.size,p))return false;
            if(h.kind!=2&&h.kind!=0x13)continue;
            output.clear();
            if(h.kind==2) {
                const auto end=std::find(p.begin(),p.end(),std::byte{});
                if(end==p.end())return fail("unterminated native Texture name/mask");
                output.reserve(static_cast<std::size_t>(end-p.begin()));
                for(auto it=p.begin();it!=end;++it)output.push_back(static_cast<char>(std::to_integer<unsigned char>(*it)));
            } else {
                // Source1A43C0 keeps LOW8 of each LE16 code unit. Odd final
                // input byte is consumed, not interpreted as a character.
                bool terminated=false;
                for(std::size_t i=0;i+1<p.size();i+=2) {
                    const auto c=std::to_integer<unsigned char>(p[i]);
                    if(c==0){terminated=true;break;}
                    output.push_back(static_cast<char>(c));
                }
                if(!terminated)return fail("unterminated source low8 wide Texture name/mask");
            }
            return true;
        }
        return false;
    }
    bool skip_extensions() {
        Header extension;if(!find(3,extension))return false;
        if(cursor>bytes.size()||extension.size>bytes.size()-cursor)return fail("truncated Texture extension");
        const auto end=cursor+extension.size;
        while(cursor<end) {
            if(end-cursor<12)return fail("truncated Texture extension child header");
            Header child;if(!header(child))return false;
            if(child.size>end-cursor)return fail("Texture extension child crosses parent");
            std::span<const std::byte> ignored;if(!read(child.size,ignored))return false;
        }
        return true;
    }
};
} // namespace

std::optional<NativeRetailTextureHandle> NativeRetailRendererTextures::read_texture_stream(
    std::span<const std::byte> input,std::size_t& cursor,RetailRendererTextureFailure& f) {
    if(!access(f))return {};
    const auto self=shared_from_this();const auto session=session_.lock();
    if(!source_constructed_||source_closing_){f.kind=RetailRendererTextureError::context_required;f.operation="TextureRead requires actual0408 default callbacks";return {};}
    TextureReader reader{input,cursor,f};Header structure;
    if(!reader.find(1,structure))return {};
    // Source uses a four-byte stack destination with the declared body length.
    // Refusing malformed larger/smaller payloads is explicit native safety.
    if(structure.size!=4){reader.fail("Texture STRUCT must contain exactly one sampler word");return {};}
    std::span<const std::byte> sampler_bytes;if(!reader.read(4,sampler_bytes))return {};
    auto sampler=TextureReader::word(sampler_bytes);
    if((sampler>>12&15u)==0)sampler|=(sampler>>8&15u)<<12;
    const auto previous=mipmap_requests_;
    const auto filter=sampler&255u;
    mipmap_requests_=filter>=3&&filter<=6?MipmapRequests{1u,(sampler>>16&1u)?0u:1u}:MipmapRequests{};
    struct Restore {MipmapRequests& current;MipmapRequests previous;bool active{true};
        void now(){if(active){current=previous;active=false;}}~Restore(){now();}} restore{mipmap_requests_,previous};
    try {
        std::string name,mask;
        if(!reader.string(name)||!reader.string(mask))return {};
        if(!access(f))return {};
        auto result=resolve_texture(name,mask,f);
        if(!result) {
            // Original ignores SkipExtension's result on a read miss, while
            // retaining its consumed stream position. Keep the primary miss.
            const auto primary=f;
            (void)reader.skip_extensions();restore.now();f=primary;return {};
        }
        restore.now();
        // The only source-installed read callback is literalNULL. Every hit
        // increments a previously-live ref, so the new-Texture rc1 extension
        // read/sampler overwrite branch is unreachable in this closed profile.
        if(!reader.skip_extensions())return {};
        if(!access(f))return {};
        return result;
    } catch(const detail::NativeMainReentry&){throw;}
      catch(const std::bad_alloc&){f.kind=RetailRendererTextureError::allocation;f.operation="TextureRead native bounded names";return {};}
      catch(...){f.kind=RetailRendererTextureError::native_exception;f.operation="TextureRead native bounded decoder";return {};}
}

} // namespace mka::retail
