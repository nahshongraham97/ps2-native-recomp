#include "mka/retail_scene_archive.hpp"
#include "mka/retail_armory_lighting.hpp"
#include "mka/retail_main.hpp"
#include "mka/retail_ssf_animation.hpp"
#include "mka/retail_game_session.hpp"
#include "mka/retail_scene_owners.hpp"
#include "mka/retail_scene_bootstrap_required.hpp"
#include "mka/retail_display_service.hpp"
#include "mka/retail_renderer_allocator.hpp"
#include "mka/retail_renderer_cameras.hpp"
#include "native_retail_startup.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <new>
#include <stdexcept>
#include <string_view>
#include <type_traits>
#include <vector>
#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#undef near
#undef far
#include <GL/gl.h>
#endif

using namespace mka::retail;

namespace {
thread_local int fail_after = -1;
std::size_t g_checks = 0;
std::size_t g_original_materials = 0, g_original_vectors = 0,
            g_original_index_arrays = 0, g_original_max_indices = 0;

void check(bool ok, const char* why) {
    ++g_checks;
    if (!ok) {
        std::fprintf(stderr, "FAIL ssf_native_geometry: %s\n", why);
        throw std::runtime_error(why);
    }
}
} // namespace

void* operator new(std::size_t n) {
    if (fail_after == 0) throw std::bad_alloc();
    if (fail_after > 0) --fail_after;
    if (auto p = std::malloc(n ? n : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }

namespace {

void push_u32(std::vector<std::byte>& out, std::uint32_t v) {
    out.push_back(std::byte(v & 0xffu));
    out.push_back(std::byte((v >> 8) & 0xffu));
    out.push_back(std::byte((v >> 16) & 0xffu));
    out.push_back(std::byte((v >> 24) & 0xffu));
}
void push_u16(std::vector<std::byte>& out, std::uint16_t v) {
    out.push_back(std::byte(v & 0xffu));
    out.push_back(std::byte((v >> 8) & 0xffu));
}
void push_f32(std::vector<std::byte>& out, float v) {
    push_u32(out, std::bit_cast<std::uint32_t>(v));
}

// An independent authentic-input check: walk named RW containers, then locate
// the fixed suffix from its bounded end rather than reuse the decoder's forward
// cursor.2136D0 proves the count/array precedes that suffix and the final word.
void check_original_material_fields(std::span<const std::byte> bytes,
                                    const RetailSsfGeometryData& decoded) {
    auto u32=[&](std::size_t at) {
        check(at<=bytes.size()&&bytes.size()-at>=4,"authentic material audit word extent");
        return std::uint32_t(std::to_integer<unsigned>(bytes[at]))|
            (std::uint32_t(std::to_integer<unsigned>(bytes[at+1]))<<8)|
            (std::uint32_t(std::to_integer<unsigned>(bytes[at+2]))<<16)|
            (std::uint32_t(std::to_integer<unsigned>(bytes[at+3]))<<24);
    };
    auto next=[&](std::size_t at,std::size_t end) {
        check(at<=end&&end-at>=12,"authentic material audit child header extent");
        const auto count=std::size_t(u32(at+4));
        check(count<=end-at-12,"authentic material audit child body extent");
        return at+12+count;
    };
    check(u32(0)==16&&next(0,bytes.size())==bytes.size(),"authentic material audit complete clump");
    std::size_t list=12;
    list=next(list,bytes.size()); // clump structure
    list=next(list,bytes.size()); // frame list
    check(u32(list)==26,"authentic material audit geometry list");
    const auto list_end=next(list,bytes.size());
    std::size_t geometry=next(list+12,list_end);
    for(std::size_t i=0;i<decoded.geometry_index;++i)geometry=next(geometry,list_end);
    check(u32(geometry)==15,"authentic material audit selected geometry");
    const auto geometry_end=next(geometry,list_end);
    std::size_t materials=next(geometry+12,geometry_end);
    if(u32(geometry+24)&0x01000000u) {
        const auto morph_count=std::size_t(u32(geometry+36));
        check(geometry_end>=geometry+40&&morph_count<=(geometry_end-geometry-40)/24,
              "authentic native material audit serialized morph extent");
        materials=geometry+40+morph_count*24;
    }
    check(u32(materials)==8,"authentic material audit material list");
    const auto materials_end=next(materials,geometry_end);
    std::size_t material=next(materials+12,materials_end);
    for(const auto& m:decoded.materials) {
        ++g_original_materials;
        check(u32(material)==7,"authentic material audit material ordinal");
        const auto material_end=next(material,materials_end);
        std::size_t extension=next(material+12,material_end);
        if(u32(extension)==6)extension=next(extension,material_end);
        check(u32(extension)==3&&next(extension,material_end)==material_end&&
            u32(extension+12)==0x895303&&next(extension+12,material_end)==material_end,
            "authentic material audit exact895303 extension");
        const std::size_t begin=extension+24,end=material_end;
        const auto header=u32(begin);const auto flags=header>>16;
        const auto vector_bytes=(flags&0x8000u)?16u:0u;
        check(end-begin>=28+vector_bytes,"authentic material audit fixed suffix extent");
        const auto color=end-16-vector_bytes;
        const auto& x=m.source_extension;
        g_original_vectors+=x.vector_14.has_value();
        g_original_index_arrays+=bool(flags&0x4000u);
        g_original_max_indices=std::max(g_original_max_indices,x.indices.size());
        check(x.version==(header&0xffffu)&&x.storage_flags==flags&&x.control_bits==u32(begin+4)&&
            std::bit_cast<std::uint32_t>(x.scalar_04)==u32(begin+8)&&x.color_word==u32(color)&&
            std::bit_cast<std::uint32_t>(x.scalar_0c)==u32(color+4)&&
            std::bit_cast<std::uint32_t>(x.scalar_10)==u32(color+8)&&x.tail_word==u32(end-4),
            "authentic material decoded fixed fields match original suffix words");
        check(x.vector_14.has_value()==bool(vector_bytes),"authentic material optional vector presence");
        if(vector_bytes)for(unsigned lane=0;lane<4;++lane)
            check(std::bit_cast<std::uint32_t>((*x.vector_14)[lane])==u32(end-20+lane*4),
                "authentic material vector lanes match original end-relative words");
        if(flags&0x4000u) {
            check(color>=begin+16&&u32(begin+12)==x.indices.size()&&
                color-begin-16==x.indices.size()*4&&x.indexed_mode==bool(flags&0x2000u),
                "authentic material index array exactly occupies original prefix");
            for(std::size_t i=0;i<x.indices.size();++i)
                check(x.indices[i]==u32(begin+16+i*4),"authentic material ordered index word preserved");
        }else check(color==begin+12&&x.indices.empty()&&!x.indexed_mode,
                   "authentic material uncounted prefix has no invented index array");
        material=material_end;
    }
    check(material==materials_end,"authentic material audit complete material partition");
}

RetailRendererAffine quaternion_to_affine(const std::array<float,4>& q,
                                           const std::array<float,3>& t) {
    const float x=q[0], y=q[1], z=q[2], w=q[3];
    const float x2=x+x, y2=y+y, z2=z+z;
    const float xx=x*x2, xy=x*y2, xz=x*z2;
    const float yy=y*y2, yz=y*z2, zz=z*z2;
    const float wx=w*x2, wy=w*y2, wz=w*z2;
    return {{1.0f-(yy+zz), xy+wz, xz-wy},
            {xy-wz, 1.0f-(xx+zz), yz+wx},
            {xz+wy, yz-wx, 1.0f-(xx+yy)},
            {t[0],t[1],t[2]}};
}

std::vector<std::byte> rw_chunk(std::uint32_t id, const std::vector<std::byte>& body) {
    std::vector<std::byte> out;
    out.reserve(12 + body.size());
    push_u32(out, id);
    push_u32(out, static_cast<std::uint32_t>(body.size()));
    push_u32(out, 0x1803ffffu);
    out.insert(out.end(), body.begin(), body.end());
    return out;
}

std::vector<std::byte> make_synthetic_native_clump(
    const std::vector<std::byte>& dma_vif_payload,
    std::uint32_t declared_pkt_size_override = 0,
    std::uint32_t num_verts = 8,
    std::uint32_t num_tris = 4,
    std::span<const std::byte> material_extension = {}) {
    // Clump struct
    std::vector<std::byte> cs;
    push_u32(cs, 1); push_u32(cs, 0); push_u32(cs, 0);
    // Frame list: 1 identity frame
    std::vector<std::byte> fls;
    push_u32(fls, 1);
    for (int i = 0; i < 12; ++i) push_f32(fls, (i == 0 || i == 4 || i == 8) ? 1.0f : 0.0f);
    push_u32(fls, 0xffffffffu); push_u32(fls, 0);
    std::vector<std::byte> fl = rw_chunk(1, fls);
    auto fext = rw_chunk(3, {});
    fl.insert(fl.end(), fext.begin(), fext.end());
    auto flist = rw_chunk(14, fl);

    // Geometry: rpGEOMETRYNATIVE (0x0101003f)
    std::vector<std::byte> gbody;
    std::vector<std::byte> gs_hdr;
    push_u32(gs_hdr, 0x0101003fu);
    push_u32(gs_hdr, num_tris);
    push_u32(gs_hdr, num_verts);
    push_u32(gs_hdr, 1); // morph_count
    push_f32(gs_hdr, 0.0f); push_f32(gs_hdr, 0.0f); push_f32(gs_hdr, 0.0f); push_f32(gs_hdr, 5.0f);
    push_u32(gs_hdr, 0); push_u32(gs_hdr, 0);
    // STRUCT chunk header (synthetic length 16 + 24)
    push_u32(gbody, 1); push_u32(gbody, 40); push_u32(gbody, 0x1803ffffu);
    gbody.insert(gbody.end(), gs_hdr.begin(), gs_hdr.end());

    // Material list: 1 untextured material
    std::vector<std::byte> mls;
    push_u32(mls, 1); push_u32(mls, 0xffffffffu);
    std::vector<std::byte> ms;
    push_u32(ms, 0); push_u32(ms, 0xffffffffu); push_u32(ms, 0); push_u32(ms, 0);
    push_f32(ms, 1.0f); push_f32(ms, 0.0f); push_f32(ms, 1.0f);
    std::vector<std::byte> mp = rw_chunk(1, ms);
    std::vector<std::byte> mext_data;
    push_u32(mext_data, 5);
    for (int i = 0; i < 6; ++i) push_u32(mext_data, i == 2 ? 0xffffffffu : 0u);
    if(!material_extension.empty())mext_data.assign(material_extension.begin(),material_extension.end());
    auto mext = rw_chunk(3, rw_chunk(0x895303u, mext_data));
    mp.insert(mp.end(), mext.begin(), mext.end());
    auto mat = rw_chunk(7, mp);
    auto mlist_body = rw_chunk(1, mls);
    mlist_body.insert(mlist_body.end(), mat.begin(), mat.end());
    auto mlist = rw_chunk(8, mlist_body);
    gbody.insert(gbody.end(), mlist.begin(), mlist.end());

    // Extension -> 0x50e binmesh (1 mesh, material 0)
    std::vector<std::byte> bm;
    push_u32(bm, 1); push_u32(bm, 1); push_u32(bm, num_verts);
    push_u32(bm, num_verts); push_u32(bm, 0);
    auto gext = rw_chunk(3, rw_chunk(0x50eu, bm));
    gbody.insert(gbody.end(), gext.begin(), gext.end());

    // Native mesh packet
    const std::uint32_t pkt_sz = declared_pkt_size_override ? declared_pkt_size_override
        : static_cast<std::uint32_t>(dma_vif_payload.size());
    push_u32(gbody, pkt_sz);
    push_u32(gbody, 1);
    gbody.insert(gbody.end(), dma_vif_payload.begin(), dma_vif_payload.end());

    auto geom = rw_chunk(15, gbody);
    std::vector<std::byte> gl_hdr;
    push_u32(gl_hdr, 1);
    auto gl_body = rw_chunk(1, gl_hdr);
    gl_body.insert(gl_body.end(), geom.begin(), geom.end());
    auto glist = rw_chunk(26, gl_body);

    // Atomic 0
    std::vector<std::byte> as;
    push_u32(as, 0); push_u32(as, 0); push_u32(as, 5); push_u32(as, 0);
    std::vector<std::byte> ae;
    push_u32(ae, 3); push_u32(ae, 0); push_u32(ae, 0); push_u32(ae, 0);
    auto abody = rw_chunk(1, as);
    auto aext = rw_chunk(3, rw_chunk(0x895302u, ae));
    abody.insert(abody.end(), aext.begin(), aext.end());
    auto atomic = rw_chunk(20, abody);

    std::vector<std::byte> clump_body = rw_chunk(1, cs);
    clump_body.insert(clump_body.end(), flist.begin(), flist.end());
    clump_body.insert(clump_body.end(), glist.begin(), glist.end());
    clump_body.insert(clump_body.end(), atomic.begin(), atomic.end());
    auto cext = rw_chunk(3, {});
    clump_body.insert(clump_body.end(), cext.begin(), cext.end());
    return rw_chunk(16, clump_body);
}

std::vector<std::byte> build_synthetic_vif_packet(
    std::uint32_t dma_id,
    std::uint32_t qwc_override,
    std::uint32_t extra_vif_opcode,
    bool use_unsupported_unpack,
    bool truncate_unpack, bool include_normals = false) {
    std::vector<std::byte> vif;
    push_u32(vif, 0x05000000u); // STMOD
    push_u32(vif, 0x01000101u); // STCYCL 1,1
    push_u32(vif, 0x6e81c001u | 0x00010000u); // UNPACK V4_8 usn=1 num=1 addr=0x001 (fix below)
    vif.resize(8);
    // Batch header: UNPACK V4_8 usn=1 num=1 addr=0x001 -> cmd=0x6e, flg=1, usn=1 -> 0x6ec001 + (1<<16) = 0x6e01c001
    push_u32(vif, 0x6e01c001u);
    push_u32(vif, 8u); // 8 vertices
    push_u32(vif, 0x01000104u); // STCYCL cl=4 wl=1
    if (use_unsupported_unpack) {
        // V4_16 usn=1 num=1 addr=0x011
        push_u32(vif, 0x6d01c011u);
        push_u32(vif, 0); push_u32(vif, 0);
    } else {
        // Positions: V3_32 num=8 addr=0x011
        push_u32(vif, 0x68088011u);
        for (int i = 0; i < 8; ++i) {
            push_f32(vif, float(i)); push_f32(vif, float(i & 1)); push_f32(vif, 0.0f);
        }
        // ADC S_16 num=8 addr=0x011 -> vertices 4 and 5 have 0x8000 (strip break!)
        push_u32(vif, 0x61088011u);
        for (int i = 0; i < 8; ++i) {
            push_u16(vif, (i == 4 || i == 5) ? 0x8000u : 0x0000u);
        }
    }
    if (include_normals) {
        // Signed V3_8 normals; retain all signed-byte boundaries through decoding.
        push_u32(vif,0x6a088012u);
        for (unsigned i=0;i<8;++i) {
            vif.push_back(std::byte(i?0xffu:0x80u));
            vif.push_back(std::byte(i?0x01u:0x00u));
            vif.push_back(std::byte(i?0x81u:0x7fu));
        }
    }
    if (extra_vif_opcode != 0) {
        push_u32(vif, extra_vif_opcode);
    }
    push_u32(vif, 0x14000000u); // MSCAL 0
    while (vif.size() % 16 != 8) push_u32(vif, 0);
    if (truncate_unpack && vif.size() > 16) {
        vif.resize(vif.size() - 12);
    }
    const std::uint32_t qwc = qwc_override ? qwc_override : static_cast<std::uint32_t>((vif.size() - 8) / 16);
    std::vector<std::byte> pkt;
    push_u32(pkt, (dma_id << 28) | (qwc & 0xffffu));
    push_u32(pkt, 0);
    pkt.insert(pkt.end(), vif.begin(), vif.end());
    return pkt;
}

void run_armory_lighting_vectors() {
    std::puts("SSF_ARMORY_LIGHT_INPUT_READY");std::fflush(stdout);
    const RetailRendererAffine identity{{1,0,0},{0,1,0},{0,0,1},{0,0,0}};
    RetailArmoryLightingMaterial material{{255,255,255,255},1,1,true};
    RetailArmoryLightingEnvironment light{identity,{0,0,0},{1,1,1},{-1,0,0}};
    auto expect=[&](RetailArmoryLightingVertex vertex,const RetailArmoryLightingMaterial& m,
                    const RetailArmoryLightingEnvironment& environment,std::array<std::uint8_t,4> bytes,const char* message){
        RetailArmoryLightingFailure failure;
        const auto result=shade_retail_armory_unskinned(vertex,m,environment,failure);
        if(!result)std::fprintf(stderr,"Armory vector refusal: %s\n",failure.operation);
        check(result==std::optional{bytes},message);
    };
    expect({{127,0,0},{0,0,0,128}},material,light,{127,127,127,128},"Armory source negative directional dot");
    light.directional_at={1,0,0};
    expect({{127,0,0},{0,0,0,128}},material,light,{0,0,0,128},"Armory opposite direction rejects positive-dot substitution");
    expect({{-128,0,0},{0,0,0,128}},material,light,{128,128,128,128},"Armory signed negative128 and source upper clamp");
    light.inverse_object_frame={{.5f,0,0},{0,1.0f/3.0f,0},{0,0,.2f},{0,0,0}};
    light.directional_at={0,0,1};
    expect({{0,0,-128},{0,0,0,128}},material,light,{25,25,25,128},"Armory inverse frame direction is not renormalized or inverse-scale multiplied");
    light={identity,{0,0,0},{0,0,0},{0,0,0}};
    expect({{0,0,0},{0,0,0,128}},material,light,{0,0,0,128},"Armory no prelit or light contributes zeroRGB");
    material.color={128,128,128,128};
    // 2*uploadedRGBA, not255*uploadedRGBA: partial prelit and alpha
    // distinguish the erroneous external Python equation at identical inputs.
    expect({{0,0,0},{64,32,16,128}},material,light,{32,16,8,64},"Armory nonzero prelit and partial alpha use source double material");
    material.color={255,255,255,128};light.ambient={.5f,.25f,0};
    expect({{0,0,0},{0,0,0,128}},material,light,{64,32,0,64},"Armory ambient coefficient and unlit partial alpha");
    material.color={255,255,255,255};light.ambient={0,0,0};
    expect({{0,0,0},{255,255,255,255}},material,light,{128,128,128,128},
        "Armory common first-entry clamp applies to saturated prelit and alpha");
    material.color={255,128,0,128};material.textured=false;light.ambient={0,0,0};
    expect({{0,0,0},{32,32,32,64}},material,light,{64,32,0,32},"Armory untextured coefficient without invented255 clamp");
    RetailSsfGeometryData geometry;geometry.is_native_ps2_vif=true;geometry.atomic_flags=5;
    geometry.atomic_plugin_words={3,0,0,135};geometry.has_normals=geometry.has_colors=true;
    geometry.vertices.resize(1);geometry.vertices[0].quantized_normal=std::array<std::int8_t,3>{0,0,127};
    geometry.materials.resize(1);geometry.materials[0].source_extension.version=5;
    geometry.materials[0].source_extension.tail_word=137;geometry.materials[0].textured=true;
    RetailArmoryLightingFailure admission;
    check(admit_retail_armory_geometry(geometry,admission),"Armory base geometry source admission");
    geometry.materials[0].source_extension.tail_word=138;
    check(!admit_retail_armory_geometry(geometry,admission)&&std::strstr(admission.operation,"unknown material ID"),
        "Armory lit unknown material ID fails by name");
    geometry.materials[0].source_extension.tail_word=137;geometry.materials[0].source_extension.control_bits=0x80000000u;
    check(!admit_retail_armory_geometry(geometry,admission)&&std::strstr(admission.operation,"unknown material flags"),
        "Armory lit unknown material flags fail by name");
    geometry.materials[0].source_extension.control_bits=0;geometry.materials[0].source_extension.tail_word=141;
    check(!admit_retail_armory_geometry(geometry,admission)&&std::strstr(admission.operation,"UV-matrix"),
        "Armory lit unbound UV selection fails by name");
    geometry.materials[0].source_extension.tail_word=137;geometry.skin=RetailSsfSkinData{};
    check(!admit_retail_armory_geometry(geometry,admission)&&std::strstr(admission.operation,"skinned"),
        "Armory lit skinned geometry fails by name");
    RetailArmoryLightingFailure failure;light.directional_at.x=INFINITY;
    check(!shade_retail_armory_unskinned({{0,0,0},{0,0,0,0}},material,light,failure)&&failure.operation[0],
        "Armory nonfinite direction fails by name");
}

void run_unit_tests() {
    run_armory_lighting_vectors();
    if constexpr (sizeof(std::size_t) > 4) {
        const auto wide_end = ssf_geometry_detail::bounded_chunk_end(0x20, 0xfffffff8u, std::size_t(0x100000100ull));
        check(wide_end && *wide_end == std::size_t(0x100000024ull), "64-bit bounded_chunk_end avoids u32 wrap");
        check(!ssf_geometry_detail::bounded_chunk_end(0x20, 0xfffffff8u, std::size_t(0x100000023ull)),
              "64-bit bounded_chunk_end rejects 1-byte overflow");
    }
    RetailSsfGeometryFailure f;
    {
        const auto packet=build_synthetic_vif_packet(6u,0u,0u,false,false,true);
        const auto clump=make_synthetic_native_clump(packet);
        const auto decoded=decode_retail_ssf_geometry(clump,{0,0,0},f);
        check(decoded&&decoded->vertices.size()==8,"signed normal input decoded");
        for(std::size_t i=0;i<decoded->vertices.size();++i) {
            const std::array<std::int8_t,3> expected=i?std::array<std::int8_t,3>{-1,1,-127}:
                std::array<std::int8_t,3>{-128,0,127};
            const auto& vertex=decoded->vertices[i];
            check(vertex.quantized_normal==std::optional{expected},"signed normal components retain exact source bits");
            if(i==0)check(vertex.normal.x==-128.0f/127.0f&&vertex.normal.y==0.0f&&vertex.normal.z==1.0f,
                "diagnostic float normal remains unchanged");
        }
        const auto absent=decode_retail_ssf_geometry(make_synthetic_native_clump(
            build_synthetic_vif_packet(6u,0u,0u,false,false)),{0,0,0},f);
        check(absent&&std::all_of(absent->vertices.begin(),absent->vertices.end(),[](const auto& v){return !v.quantized_normal;}),
            "missing signed normal attribute stays explicitly absent");
    }
    // 1. Valid synthetic 8-vertex strip with ADC break at indices 4 and 5 -> 2 + 2 = 4 triangles.
    {
        auto pkt = build_synthetic_vif_packet(6u, 0u, 0u, false, false);
        auto clump = make_synthetic_native_clump(pkt);
        auto dec = decode_retail_ssf_geometry(clump, {0, 0, 0}, f);
        check(dec.has_value() && dec->is_native_ps2_vif, "synthetic native VIF clump decoded");
        check(dec->vertices.size() == 8 && dec->adc_strip_breaks == 2 && dec->triangles.size() == 4,
              "synthetic ADC strip break produced 4 triangles without bridging");
        // Independent byte order: the original2136D0 read-call sequence,
        // including its integer array BEFORE color/scalars and final integer
        // AFTER vector14. No decoder-produced payload is used as expectation.
        std::puts("SSF_MATERIAL_SOURCE_INPUT_READY");std::fflush(stdout);
        for(const std::uint32_t flags:{0u,0x8000u,0x4000u,0x6000u,0xc000u,0xe000u}){
            const std::uint32_t count=(flags&0x4000u)?3:0;
            std::vector<std::byte> ext;
            push_u32(ext,5u|(flags<<16));push_u32(ext,0x2800000au);push_f32(ext,25.0f);
            if(flags&0x4000u){push_u32(ext,count);for(unsigned i=0;i<count;++i)push_u32(ext,3u*i);}
            push_u32(ext,0xff807f00u);push_f32(ext,5.0f);push_f32(ext,.5f);
            if(flags&0x8000u)for(float x:{.25f,-.5f,.75f,1.0f})push_f32(ext,x);
            push_u32(ext,0x89u);
            const auto decode=[&](const std::vector<std::byte>& x){
                return decode_retail_ssf_geometry(make_synthetic_native_clump(pkt,0,8,4,x),{0,0,0},f);};
            auto result=decode(ext);
            check(result&&result->materials.size()==1,"source material extension storage forms decode");
            const auto& m=result->materials[0];const auto& source=m.source_extension;
            check(source.version==5&&source.storage_flags==flags&&source.control_bits==0x2800000au&&
                source.scalar_04==25.0f&&source.color_word==0xff807f00u&&source.scalar_0c==5.0f&&
                source.scalar_10==.5f&&source.tail_word==0x89u,
                "source material fixed fields and integer color/tail order");
            check(source.indices==(count?std::vector<std::uint32_t>{0,3,6}:std::vector<std::uint32_t>{})&&
                source.indexed_mode==bool(flags&0x2000u),"source material counted indices and mode preserved");
            check(source.vector_14.has_value()==bool(flags&0x8000u)&&m.has_material_ext_vec4==bool(flags&0x8000u),
                "source material optional vector admission follows storage flag");
            if(source.vector_14)check(*source.vector_14==std::array{.25f,-.5f,.75f,1.0f}&&
                m.material_ext_vec4==*source.vector_14,"source material vector precedes trailing integer");
            auto bad=ext;bad.pop_back();check(!decode(bad),"source material truncated extent refused");
            bad=ext;push_u32(bad,0);check(!decode(bad),"source material trailing field refused");
            bad=ext;bad[3]|=std::byte{0x10};check(!decode(bad)&&f.kind==RetailSsfGeometryError::unsupported_plugin,
                "source material unproved storage flag refused");
            bad=ext;for(unsigned i=0;i<4;++i)bad[8+i]=std::byte(0x7fc00000u>>(8*i));
            check(!decode(bad),"source material nonfinite scalar refused");
            if(flags&0x4000u){bad=ext;for(unsigned i=0;i<4;++i)bad[12+i]=std::byte{0xff};
                check(!decode(bad),"source material count exceeds authenticated extent refused before allocation");}
        }
        std::vector<std::byte> many;
        push_u32(many,0x40000005u);push_u32(many,0);push_f32(many,0);push_u32(many,4097);
        for(unsigned i=0;i<4097;++i)push_u32(many,i);
        push_u32(many,0xffffffffu);push_f32(many,0);push_f32(many,0);push_u32(many,0);
        auto large=decode_retail_ssf_geometry(make_synthetic_native_clump(pkt,0,8,4,many),{0,0,0},f);
        check(large&&large->materials[0].source_extension.indices.size()==4097,
            "extent-derived source indices have no invented4096 platform cap");
    }
    // 2. Truncated / OOB packet size rejected fail-closed.
    {
        auto pkt = build_synthetic_vif_packet(6u, 0u, 0u, false, false);
        auto clump = make_synthetic_native_clump(pkt, 99999u);
        check(!decode_retail_ssf_geometry(clump, {0, 0, 0}, f) && f.kind == RetailSsfGeometryError::vif_bounds,
              "OOB VIF packet size rejected fail-closed");
    }
    // 3. DMA QWC OOB rejected fail-closed.
    {
        auto pkt = build_synthetic_vif_packet(6u, 500u, 0u, false, false);
        auto clump = make_synthetic_native_clump(pkt);
        check(!decode_retail_ssf_geometry(clump, {0, 0, 0}, f) && f.kind == RetailSsfGeometryError::dma_chain,
              "OOB DMA QWC rejected fail-closed");
    }
    // 4. Unsupported DMA tag ID (ref=3) rejected fail-closed.
    {
        auto pkt = build_synthetic_vif_packet(3u, 0u, 0u, false, false);
        auto clump = make_synthetic_native_clump(pkt);
        check(!decode_retail_ssf_geometry(clump, {0, 0, 0}, f) && f.kind == RetailSsfGeometryError::dma_chain,
              "unsupported DMA tag ID rejected fail-closed");
    }
    // 5. Unsupported VIF opcode (0x25) rejected fail-closed.
    {
        auto pkt = build_synthetic_vif_packet(6u, 0u, 0x25000000u, false, false);
        auto clump = make_synthetic_native_clump(pkt);
        check(!decode_retail_ssf_geometry(clump, {0, 0, 0}, f) && f.kind == RetailSsfGeometryError::unsupported_vif_opcode,
              "unsupported VIF opcode rejected fail-closed");
    }
    // 6. Unsupported UNPACK format (0x6d) rejected fail-closed.
    {
        auto pkt = build_synthetic_vif_packet(6u, 0u, 0u, true, false);
        auto clump = make_synthetic_native_clump(pkt);
        check(!decode_retail_ssf_geometry(clump, {0, 0, 0}, f) && f.kind == RetailSsfGeometryError::unsupported_unpack_format,
              "unsupported UNPACK format rejected fail-closed");
    }
    // 7. Truncated UNPACK payload rejected fail-closed.
    {
        auto pkt = build_synthetic_vif_packet(6u, 0u, 0u, false, true);
        auto clump = make_synthetic_native_clump(pkt);
        check(!decode_retail_ssf_geometry(clump, {0, 0, 0}, f) && f.kind == RetailSsfGeometryError::vif_bounds,
              "truncated UNPACK payload rejected fail-closed");
    }
    // 8. 0x6d V4_16 (usn=1, addr=0x002, cl=1) strip-kick descriptor UNPACK + 0x80000005 mat ext + 0x11e HAnim frame ext.
    {
        std::vector<std::byte> vif;
        push_u32(vif, 0x05000000u); // STMOD
        push_u32(vif, 0x01000101u); // STCYCL 1,1
        push_u32(vif, 0x6d01c002u); // V4_16 usn=1 num=1 addr=0x002
        push_u32(vif, 0u); push_u32(vif, 0u);
        push_u32(vif, 0x6e01c001u); // batch count=3
        push_u32(vif, 3u);
        push_u32(vif, 0x01000104u); // STCYCL 4,1
        push_u32(vif, 0x68038011u); // V3_32 num=3 addr=0x011
        for (int i = 0; i < 3; ++i) { push_f32(vif, float(i)); push_f32(vif, float(i & 1)); push_f32(vif, 0.0f); }
        push_u32(vif, 0x14000000u); // MSCAL 0
        while (vif.size() % 16 != 8) push_u32(vif, 0);
        std::vector<std::byte> pkt;
        const std::uint32_t qwc = static_cast<std::uint32_t>((vif.size() + 8) / 16 - 1);
        push_u32(pkt, (6u << 28) | qwc); push_u32(pkt, 0); push_u32(pkt, 0); push_u32(pkt, 0);
        pkt.insert(pkt.end(), vif.begin(), vif.end());
        auto clump = make_synthetic_native_clump(pkt, 0, 3, 1);
        auto dec = decode_retail_ssf_geometry(clump, {0, 0, 0}, f);
        check(dec && dec->is_native_ps2_vif && dec->triangles.size() == 1,
              "0x6d V4_16 cl=1 addr=0x002 decoded cleanly");
    }
    // 9. Material 0x895303 with 0x80000005 (44-byte) and Frame 0x11e HAnim extension.
    {
        std::vector<std::byte> vif;
        push_u32(vif, 0x01000101u);
        push_u32(vif, 0x6e01c001u); push_u32(vif, 3u);
        push_u32(vif, 0x01000104u);
        push_u32(vif, 0x68038011u);
        for (int i = 0; i < 3; ++i) { push_f32(vif, float(i)); push_f32(vif, float(i & 1)); push_f32(vif, 0.0f); }
        push_u32(vif, 0x14000000u);
        while (vif.size() % 16 != 8) push_u32(vif, 0);
        std::vector<std::byte> pkt;
        const std::uint32_t qwc = static_cast<std::uint32_t>((vif.size() + 8) / 16 - 1);
        push_u32(pkt, (6u << 28) | qwc); push_u32(pkt, 0); push_u32(pkt, 0); push_u32(pkt, 0);
        pkt.insert(pkt.end(), vif.begin(), vif.end());

        // Build custom clump with 0x11e frame ext + 0x80000005 44-byte material ext
        auto clump = make_synthetic_native_clump(pkt, 0, 3, 1);
        // Quick direct test on patched clump isn't trivial, so build minimal clump:
        std::vector<std::byte> cs; push_u32(cs, 1); push_u32(cs, 0); push_u32(cs, 0);
        std::vector<std::byte> fs; push_u32(fs, 1);
        for (int i = 0; i < 12; ++i) push_f32(fs, (i == 0 || i == 4 || i == 8) ? 1.0f : 0.0f);
        push_u32(fs, 0xffffffffu); push_u32(fs, 0);
        std::vector<std::byte> hanim;
        push_u32(hanim, 0x100u); push_u32(hanim, 42u); push_u32(hanim, 0u); push_u32(hanim, 0x7u);
        auto fl_body = rw_chunk(1, fs);
        auto fext = rw_chunk(3, rw_chunk(0x11eu, hanim));
        fl_body.insert(fl_body.end(), fext.begin(), fext.end());
        auto flist = rw_chunk(14, fl_body);

        std::vector<std::byte> gs;
        push_u32(gs, 0x01000009u); push_u32(gs, 1); push_u32(gs, 3); push_u32(gs, 1);
        push_f32(gs, 0); push_f32(gs, 0); push_f32(gs, 0); push_f32(gs, 10.0f);
        push_u32(gs, 0); push_u32(gs, 0);
        std::vector<std::byte> gbody = rw_chunk(1, gs);
        std::vector<std::byte> mls; push_u32(mls, 1); push_u32(mls, 0xffffffffu);
        std::vector<std::byte> ms; push_u32(ms, 0); push_u32(ms, 0xffffffffu); push_u32(ms, 0); push_u32(ms, 0);
        push_f32(ms, 1.0f); push_f32(ms, 0.0f); push_f32(ms, 1.0f);
        std::vector<std::byte> mp = rw_chunk(1, ms);
        std::vector<std::byte> mext_data;
        push_u32(mext_data, 0x80000005u);
        //2136D0: five fixed words precede vector14, then the final word24.
        // The former six-word prefix shifted the vector and hid a decoder bug.
        for (int i = 0; i < 5; ++i) push_u32(mext_data, i == 2 ? 0xffffffffu : 0u);
        push_f32(mext_data, 0.25f); push_f32(mext_data, 0.5f); push_f32(mext_data, 0.75f); push_f32(mext_data, 1.0f);
        push_u32(mext_data,0x89u);
        auto mext = rw_chunk(3, rw_chunk(0x895303u, mext_data));
        mp.insert(mp.end(), mext.begin(), mext.end());
        auto mlist_body = rw_chunk(1, mls);
        auto mat = rw_chunk(7, mp);
        mlist_body.insert(mlist_body.end(), mat.begin(), mat.end());
        auto mlist = rw_chunk(8, mlist_body);
        gbody.insert(gbody.end(), mlist.begin(), mlist.end());
        std::vector<std::byte> bm; push_u32(bm, 1); push_u32(bm, 1); push_u32(bm, 3); push_u32(bm, 3); push_u32(bm, 0);
        auto gext = rw_chunk(3, rw_chunk(0x50eu, bm));
        gbody.insert(gbody.end(), gext.begin(), gext.end());
        push_u32(gbody, static_cast<std::uint32_t>(pkt.size())); push_u32(gbody, 1);
        gbody.insert(gbody.end(), pkt.begin(), pkt.end());
        auto geom = rw_chunk(15, gbody);
        std::vector<std::byte> gl_hdr; push_u32(gl_hdr, 1);
        auto gl_body = rw_chunk(1, gl_hdr); gl_body.insert(gl_body.end(), geom.begin(), geom.end());
        auto glist = rw_chunk(26, gl_body);
        std::vector<std::byte> as; push_u32(as, 0); push_u32(as, 0); push_u32(as, 5); push_u32(as, 0);
        std::vector<std::byte> ae; push_u32(ae, 3); push_u32(ae, 0); push_u32(ae, 0); push_u32(ae, 0);
        auto abody = rw_chunk(1, as); auto aext = rw_chunk(3, rw_chunk(0x895302u, ae));
        abody.insert(abody.end(), aext.begin(), aext.end());
        auto atomic = rw_chunk(20, abody);
        std::vector<std::byte> cb = rw_chunk(1, cs);
        cb.insert(cb.end(), flist.begin(), flist.end());
        cb.insert(cb.end(), glist.begin(), glist.end());
        cb.insert(cb.end(), atomic.begin(), atomic.end());
        auto cext = rw_chunk(3, {}); cb.insert(cb.end(), cext.begin(), cext.end());
        auto c2 = rw_chunk(16, cb);
        auto dec2 = decode_retail_ssf_geometry(c2, {0, 0, 0}, f);
        check(dec2 && dec2->frames.size() == 1 && dec2->frames[0].hanim_node_id == 42u &&
              dec2->frames[0].hanim_flags == 0x7u &&
              dec2->materials.size() == 1 && dec2->materials[0].has_material_ext_vec4 &&
              dec2->materials[0].material_ext_vec4[0] == 0.25f && dec2->materials[0].material_ext_vec4[3] == 1.0f &&
              dec2->materials[0].source_extension.vector_14==std::optional{std::array{0.25f,0.5f,0.75f,1.0f}}&&
              dec2->materials[0].source_extension.tail_word==0x89u,
              "0x80000005 44-byte material ext + 0x11e HAnim frame ext decoded cleanly");
    }
}

struct Fixture {
    NativeRetailStartupState startup;
    mka::input::ControllerInput input;
    std::unique_ptr<NativeRetailMainState> main_state;
    std::shared_ptr<NativeRetailRendererCore> renderer;
    RetailRendererCoreFailure f;
    explicit Fixture(const std::filesystem::path& root) : startup([&] {
        mka::content::ContentVolumeFailure vf;
        auto v = mka::content::NativeContentVolume::open(root, vf);
        check(bool(v), "open original content volume");
        return std::move(*v);
    }(), {}) {
        StartupFailure sf;
        check(initialize_native_retail_game_session(startup, sf) && initialize_retail_memory_owners(startup, sf),
              "initialize Session and memory owners");
        main_state = std::make_unique<NativeRetailMainState>(startup, input);
        RetailRendererAllocatorFailure af;
        auto allocator = NativeRetailRendererAllocatorService::create(*startup.memory_owners, af);
        check(bool(allocator), "create renderer allocator");
        renderer = NativeRetailRendererCore::for_session(startup.game_session, allocator, startup.content, f);
        check(bool(renderer), "create renderer core");
        auto initialized = renderer->initialize_core(f);
        check(initialized && *initialized, "initialize renderer core");
        auto* cameras = startup.game_session->render_cameras(sf.game);
        RetailCameraWorldFailure cf;
        check(cameras && cameras->store_initial_count_from_127260(cf), "admit 127260 camera count");
    }
};

void run_mkda_pak_census(const std::filesystem::path& root) {
    mka::content::ContentVolumeFailure vf;
    auto vol = mka::content::NativeContentVolume::open(root, vf);
    check(bool(vol), "open volume for census");
    auto pak_file = vol->open_resource("mkda.pak", vf);
    check(bool(pak_file), "open mkda.pak for census");
    RetailArchiveFailure af;
    auto archive = NativeRetailArchive::open(std::move(*pak_file), af);
    check(bool(archive), "open NativeRetailArchive");

    std::size_t total_clumps = 0, native_clumps = 0, non_native_clumps = 0;
    std::size_t decoded_ok = 0, decoded_skinned_ok = 0, refused_skinned = 0, refused_unpack = 0, refused_vif = 0, refused_other = 0;

    for (std::size_t mi = 0; mi < archive->member_count(); ++mi) {
        RetailSsfBundleFailure bf;
        auto bundle = NativeRetailSsfBundle::open(*archive, mi, bf);
        if (!bundle) continue;
        for (std::size_t si = 0; si < bundle->sections().size(); ++si) {
            if (bundle->sections()[si].raw_type != 1) continue;
            auto sec = bundle->open_art_section(si, bf);
            if (!sec) continue;
            for (std::size_t ri = 0; ri < sec->records().size(); ++ri) {
                if ((sec->records()[ri].raw_type & 0x3fffffffu) != 4u) continue;
                auto clump = sec->clump(ri, bf);
                if (!clump) continue;
                ++total_clumps;
                RetailSsfGeometryFailure gf;
                auto dec = decode_retail_ssf_geometry(
                    clump->rw_bytes(),
                    {0, 0, std::uint64_t(clump->resource().record().payload_offset) + 8},
                    gf);
                if (dec) {
                    check_original_material_fields(clump->rw_bytes(),*dec);
                    if (dec->is_native_ps2_vif) {
                        ++native_clumps;
                        ++decoded_ok;
                        if (dec->skin.has_value()) {
                            ++decoded_skinned_ok;
                        }
                    } else {
                        ++non_native_clumps;
                    }
                } else {
                    if (gf.kind == RetailSsfGeometryError::skinned_native_pipe_unsupported) {
                        ++native_clumps;
                        ++refused_skinned;
                    } else if (gf.kind == RetailSsfGeometryError::unsupported_unpack_format) {
                        ++native_clumps;
                        ++refused_unpack;
                    } else if (gf.kind == RetailSsfGeometryError::unsupported_vif_opcode) {
                        ++native_clumps;
                        ++refused_vif;
                    } else {
                        ++refused_other;
                    }
                }
            }
        }
    }
    std::printf("SSF_NATIVE_CENSUS total_clumps=%zu non_native_clumps=%zu native_clumps=%zu "
                "decoded_ok=%zu decoded_skinned_ok=%zu refused_skinned=%zu refused_unpack=%zu refused_vif=%zu refused_other=%zu\n",
                total_clumps, non_native_clumps, native_clumps,
                decoded_ok, decoded_skinned_ok, refused_skinned, refused_unpack, refused_vif, refused_other);
    check(total_clumps == 3774, "census reached all 3774 bounded clumps");
    check(decoded_ok >= 2000 && decoded_skinned_ok >= 1800, "census decoded >= 2000 native clumps and >= 1800 skinned clumps");
    std::printf("SSF_ORIGINAL_MATERIAL_AUDIT materials=%zu optional_vectors=%zu index_arrays=%zu max_indices=%zu scope=decoded_atomic0_materials\n",
                g_original_materials,g_original_vectors,g_original_index_arrays,g_original_max_indices);
}

#ifdef _WIN32
void run_armory_lit_gpu(const std::filesystem::path& original,const std::shared_ptr<NativeOffscreenDisplayService>& display) {
    Fixture x(original);
    check(x.renderer->construct_registered(x.f),"Armory lit persistent native Core owners constructed");
    auto owner_frames=x.renderer->frames(x.f);auto owner_cameras=x.renderer->camera_module(x.f);
    auto owner_rasters=x.renderer->rasters(x.f);auto owner_textures=x.renderer->textures(x.f);
    auto owner_materials=x.renderer->materials(x.f);auto owner_worlds=x.renderer->world_module(x.f);
    check(owner_frames&&owner_cameras&&owner_rasters&&owner_textures&&owner_materials&&owner_worlds,"Armory lit native owners available");
    auto owner_counts=[&](){
        RetailRendererFrameFailure ff;RetailRendererCameraFailure cf;RetailRendererRasterFailure rf;
        const auto frame=owner_frames->observe_module(ff);const auto camera=owner_cameras->live_base_cameras(cf);
        const auto raster=owner_rasters->live_rasters(rf);check(frame&&camera&&raster,"Armory lit actual CPU owners observable");
        return std::array<std::size_t,7>{frame->live_base_frames,frame->dirty_roots,*camera,*raster,
            owner_textures->active_count(),owner_materials->active_count(),owner_worlds->active_count()};
    };
    const auto baseline_owners=owner_counts();
    x.main_state->scene=std::make_shared<NativeRetailSceneOwners>();
    auto& config=x.main_state->scene->config;
    config.viewport_width=64;config.viewport_height=48;config.near_clip=.01f;
    config.far_clip=2000;config.display=display;config.call_show_raster=false;
    config.clear_color={.1f,.2f,.3f,1};
    RetailSsfSceneSelection selected;
    selected.archive_resource_key="mkda.pak";selected.member.index=0;selected.section_index=0;
    selected.clump_resource.name="BACKGROUND";selected.atomic_index=69;
    selected.texture_resource_indices={41,49};selected.render_policy=RetailSsfSceneRenderPolicy::retail_armory_unskinned;
    selected.armory_raster=RetailArmoryRasterState{true,RetailArmoryBlend::opaque,true};
    config.ssf_scene=selected;
    {
        RetailRendererWorldFailure wf;const auto handle=owner_worlds->create_world(wf);
        auto world=handle?owner_worlds->resolve_world(*handle,wf):nullptr;check(bool(world),"Armory lit rollback native World");
        check(!world->add_light({1,static_cast<RetailWorldLightType>(3),{1,1,1},{0,0,-1},true},wf)&&
            std::strstr(wf.operation,"point or unknown light"),"Armory lit point light input is refused by name");
        {
            RetailSceneResources resources(owner_rasters,owner_textures,owner_materials,owner_frames,world);
            RetailSceneArchiveFailure failure;
            fail_after=15;
            const auto loaded=load_retail_ssf_scene_from_archive(x.startup.content,selected,1,
                *owner_rasters,*owner_textures,*owner_materials,*owner_frames,*world,{},failure,resources);
            fail_after=-1;
            check(!loaded&&resources.empty()&&world->scene_objects().empty()&&!world->gpu_lit_program(wf),
                "Armory lit allocation failure rolls back actual scene and GPU ownership");
        }
        check(owner_worlds->destroy_world(*handle,wf),"Armory lit rollback World retired");
    }
    check(owner_counts()==baseline_owners,"Armory lit failed load restores actual owner counts");
    StartupFailure sf;
    check(scene_bootstrap_required::continue_first_scene_at_225d40(*x.main_state,x.renderer,sf)==RetailStartupGate::ready,
        "Armory lit225D40 loads authentic BACKGROUND base material groups");
    auto& scene=*x.main_state->scene;const auto& geometry=scene.ssf_data->geometry;
    check(geometry.atomic_plugin_words[3]==135&&scene.world->scene_objects().size()==2,
        "Armory lit actual atomic135 and both material137 groups retained");
    for(const auto& m:geometry.materials)check(m.source_extension.tail_word==137,"Armory lit selected source material137");
    auto originals=scene.world->scene_objects();const auto frame=originals.front().frame;
    const float scale=1.4f/geometry.bound_radius;const auto c=geometry.bound_center;
    const RetailRendererMatrixValue placement{{{scale,0,0},{0,scale,0},{0,0,scale},{-c.x*scale,-.65f-c.y*scale,-c.z*scale}},0};
    RetailRendererFrameFailure ff;
    const auto observed=scene.frames->observe(frame,ff);check(bool(observed),"Armory lit source frame observed");
    if(!observed->parent.empty())check(scene.frames->detach(frame,ff),"Armory lit native placement detached");
    check(scene.frames->set_modelling(frame,placement,ff),"Armory lit fixed native test placement");
    check(scene.frames->set_modelling(scene.camera_init->primary.frame,
        {{{1,0,0},{0,1,0},{0,0,1},{0,0,-3}},0},ff),"Armory explicit native test camera placement");
    const auto n=geometry.vertices.front().normal;
    const RetailRendererPoint3 test_direction{-n.x*scale,-n.y*scale,-n.z*scale};
    RetailRendererWorldFailure wf;
    auto lights=[&](float intensity,bool reverse){
        scene.world->clear_lights();const float sign=reverse?-1.0f:1.0f;
        check(scene.world->add_light({100,RetailWorldLightType::directional,{intensity,intensity,intensity},
            {test_direction.x*sign,test_direction.y*sign,test_direction.z*sign},true},wf),"Armory explicit TEST LIGHT binding");
    };
    struct Pixels {std::vector<std::uint8_t> rgba;std::vector<float> depth;};
    std::puts("SSF_ARMORY_LIT_GPU_READY");std::fflush(stdout);
    glAlphaFunc(GL_NEVER,.375f);glCullFace(GL_FRONT);glFrontFace(GL_CW);
    glEnable(GL_ALPHA_TEST);glEnable(GL_CULL_FACE);
    auto capture=[&](){
        const bool rendered=main_binding::render_retail_frame(*x.main_state,sf);
        if(!rendered)std::fprintf(stderr,"Armory render refusal: %s\n",sf.operation);
        check(rendered,"Armory lit Main frame render");
        GLint alpha_func{},cull_face{},front_face{};GLfloat alpha_reference{};
        glGetIntegerv(GL_ALPHA_TEST_FUNC,&alpha_func);glGetFloatv(GL_ALPHA_TEST_REF,&alpha_reference);
        glGetIntegerv(GL_CULL_FACE_MODE,&cull_face);glGetIntegerv(GL_FRONT_FACE,&front_face);
        check(glIsEnabled(GL_ALPHA_TEST)&&glIsEnabled(GL_CULL_FACE)&&alpha_func==GL_NEVER&&alpha_reference==.375f&&
            cull_face==GL_FRONT&&front_face==GL_CW,"Armory lit restores caller alpha and cull state");
        RetailRendererCameraFailure cf;
        check(scene.cameras->begin_update(scene.camera_init->primary.camera,cf),"Armory lit readback target");
        Pixels pixels;pixels.rgba.resize(64*48*4);pixels.depth.resize(64*48);
        glReadPixels(0,0,64,48,GL_RGBA,GL_UNSIGNED_BYTE,pixels.rgba.data());
        glReadPixels(0,0,64,48,GL_DEPTH_COMPONENT,GL_FLOAT,pixels.depth.data());display->record_diagnostic_readback(2);
        check(scene.cameras->end_update(scene.camera_init->primary.camera,cf),"Armory lit readback end");
        check(glGetError()==GL_NO_ERROR,"Armory lit no GL errors");return pixels;
    };
    auto different=[](const Pixels& a,const Pixels& b){std::size_t count=0;
        for(std::size_t i=0;i<a.depth.size();++i)if(a.depth[i]<.9999f&&
            !std::equal(a.rgba.begin()+i*4,a.rgba.begin()+i*4+3,b.rgba.begin()+i*4))++count;return count;};
    lights(.4f,false);const auto front=capture();
    check(scene.world->add_light({101,RetailWorldLightType::directional,{1,1,1},test_direction,true},wf),
        "Armory extra directional test input installed");
    check(!main_binding::render_retail_frame(*x.main_state,sf)&&std::strstr(sf.operation,"multiple directional"),
        "Armory lit unbound directional selection fails by name");
    check(scene.world->remove_light(101,wf),"Armory extra directional test input removed");
    const auto drawn=std::count_if(front.depth.begin(),front.depth.end(),[](float d){return d<.9999f;});
    if(drawn<10){
        auto low=geometry.vertices.front().position,high=low;
        for(const auto& v:geometry.vertices){low.x=std::min(low.x,v.position.x);low.y=std::min(low.y,v.position.y);low.z=std::min(low.z,v.position.z);
            high.x=std::max(high.x,v.position.x);high.y=std::max(high.y,v.position.y);high.z=std::max(high.z,v.position.z);}
        const auto mm=std::minmax_element(front.depth.begin(),front.depth.end());
        std::fprintf(stderr,"ARMORY_LIT_BOUNDS low=%g,%g,%g high=%g,%g,%g depth=%g/%g normal=%g,%g,%g\n",
            low.x,low.y,low.z,high.x,high.y,high.z,*mm.first,*mm.second,n.x,n.y,n.z);
        const auto debug_program=scene.world->gpu_lit_program(wf);
        const auto debug_frame=scene.frames->observe(frame,ff);
        std::fprintf(stderr,"ARMORY_LIT_DEBUG depth_pixels=%lld frames=%llu program=%u textures=%zu center=%g,%g,%g radius=%g scale=%g world_translation=%g,%g,%g\n",
            static_cast<long long>(drawn),static_cast<unsigned long long>(scene.frames_rendered),debug_program?debug_program->program_id():0,
            scene.world->gpu_texture_cache().size(),c.x,c.y,c.z,geometry.bound_radius,scale,
            debug_frame?debug_frame->world.affine.translation.x:0,debug_frame?debug_frame->world.affine.translation.y:0,
            debug_frame?debug_frame->world.affine.translation.z:0);
        for(const auto& texture:scene.world->gpu_texture_cache()){
            GLint previous{};glGetIntegerv(GL_TEXTURE_BINDING_2D,&previous);glBindTexture(GL_TEXTURE_2D,texture.gl_texture_id);
            std::vector<unsigned char> bytes(std::size_t(texture.width)*texture.height*4);
            glGetTexImage(GL_TEXTURE_2D,0,GL_RGBA,GL_UNSIGNED_BYTE,bytes.data());glBindTexture(GL_TEXTURE_2D,previous);
            unsigned low=255,high=0;for(std::size_t i=3;i<bytes.size();i+=4){low=std::min(low,unsigned(bytes[i]));high=std::max(high,unsigned(bytes[i]));}
            std::fprintf(stderr,"ARMORY_LIT_TEXTURE alpha=%u/%u size=%d/%d\n",low,high,texture.width,texture.height);
        }
        const auto& vertex=geometry.vertices.front();const auto& source=geometry.materials.front();RetailArmoryLightingFailure lf;
        const auto debug_color=shade_retail_armory_unskinned({*vertex.quantized_normal,vertex.stored_color},
            {source.stored_color,source.surface[0],source.surface[2],true},
            {{{1/scale,0,0},{0,1/scale,0},{0,0,1/scale},{0,0,0}},{0,0,0},{.4f,.4f,.4f},test_direction},lf);
        if(debug_color)std::fprintf(stderr,"ARMORY_LIT_CPU rgba=%u/%u/%u/%u source_alpha=%u\n",(*debug_color)[0],(*debug_color)[1],(*debug_color)[2],(*debug_color)[3],vertex.stored_color[3]);
    }
    check(drawn>=10,"Armory lit authentic pixels write depth");
    lights(.4f,true);const auto back=capture();
    check(different(front,back)>=3,"Armory lit actual pixels respond to directional light");
    lights(.1f,false);const auto dim=capture();
    check(different(front,dim)>=3,"Armory lit actual pixels respond to light intensity");
    for(const auto& object:originals){RetailRendererMaterialFailure mf;
        check(scene.materials->set_color(object.material,{128,64,255,255},mf),"Armory live native material modulation");}
    const auto modulated=capture();
    check(different(dim,modulated)>=3,"Armory lit actual pixels respond to material modulation");
    for(const auto& object:originals){RetailRendererMaterialFailure mf;
        check(scene.materials->set_color(object.material,{255,255,255,255},mf),"Armory restore native test material");}
    const auto base=capture();
    std::vector<RetailWorldSceneObject> overlays;
    overlays.reserve(originals.size());
    scene.stream_resources->scene_objects.reserve(scene.stream_resources->scene_objects.size()+originals.size());
    scene.stream_resources->frames.reserve(scene.stream_resources->frames.size()+originals.size());
    scene.stream_resources->materials.reserve(scene.stream_resources->materials.size()+originals.size());
    for(std::size_t i=0;i<originals.size();++i){
        auto overlay=originals[i];overlay.id=1000+i;
        auto overlay_frame=scene.frames->create_base_frame(ff);check(bool(overlay_frame),"Armory overlay frame owner");
        scene.stream_resources->frames.push_back(*overlay_frame);auto transform=placement;
        // A camera-relative0.9 scale preserves projected XY coverage while
        // bringing the authentic overlay nearer to the test camera(0,0,-3).
        transform.affine.right.x*=.9f;transform.affine.up.y*=.9f;transform.affine.at.z*=.9f;
        transform.affine.translation.x*=.9f;transform.affine.translation.y*=.9f;
        transform.affine.translation.z=-3.0f+.9f*(transform.affine.translation.z+3.0f);
        check(scene.frames->set_modelling(*overlay_frame,transform,ff),"Armory overlay front placement");overlay.frame=*overlay_frame;
        RetailRendererMaterialFailure mf;auto material=scene.materials->create_material(mf);check(bool(material),"Armory overlay native material owner");
        scene.stream_resources->materials.push_back(*material);auto texture=scene.materials->get_texture(overlay.material,mf);
        check(texture&&scene.materials->set_texture(*material,*texture,mf)&&scene.materials->set_color(*material,{0,255,0,64},mf),
            "Armory overlay source partial alpha binding");
        overlay.material=*material;overlay.armory_lit->raster={false,RetailArmoryBlend::opaque,false};
        check(scene.world->add_scene_object(overlay,wf),"Armory overlay authentic geometry added");
        scene.stream_resources->scene_objects.emplace_back(overlay.id,scene.world->scene_objects().back().identity);overlays.push_back(std::move(overlay));
    }
    const auto opaque_overlay=capture();
    for(auto overlay:overlays){check(scene.world->remove_scene_object(overlay.id,wf),"Armory replace test raster binding");
        overlay.armory_lit->raster.blend=RetailArmoryBlend::source_over;
        check(scene.world->add_scene_object(std::move(overlay),wf),"Armory source-over binding added");}
    const auto blended=capture();
    check(base.depth==opaque_overlay.depth&&base.depth==blended.depth,"Armory blended layer preserves opaque depth");
    std::size_t blended_pixels=0;
    for(std::size_t i=0;i<base.depth.size();++i)if(base.depth[i]<.9999f){
        bool changed=false;for(unsigned channel=0;channel<3;++channel)changed|=base.rgba[4*i+channel]!=opaque_overlay.rgba[4*i+channel];
        if(!changed)continue;
        for(unsigned channel=0;channel<3;++channel){const int expected=(int(base.rgba[4*i+channel])+int(opaque_overlay.rgba[4*i+channel])+1)/2;
            check(std::abs(int(blended.rgba[4*i+channel])-expected)<=1,"Armory lit half-alpha source-over matches source alpha128 curve");}
        ++blended_pixels;
    }
    check(blended_pixels>=3,"Armory lit measurable blended authentic pixels");
    auto program=scene.world->gpu_lit_program(wf);check(program&&program->program_id(),"Armory actual cached native shader owner");
    const GLuint program_id=program->program_id();using IsProgram=GLboolean(APIENTRY*)(GLuint);
    const auto is_program=reinterpret_cast<IsProgram>(wglGetProcAddress("glIsProgram"));
    check(is_program&&is_program(program_id),"Armory real GL program live");
    std::vector<GLuint> textures;for(const auto& t:scene.world->gpu_texture_cache())textures.push_back(t.gl_texture_id);
    const std::weak_ptr<NativeRetailWorld> retired=scene.world;
    std::printf("SSF_ARMORY_LIT_GPU pixels=%lld direction=%zu intensity=%zu material=%zu blended=%zu\n",
        static_cast<long long>(drawn),different(front,back),different(front,dim),different(dim,modulated),blended_pixels);
    check(scene_bootstrap_required::continue_scene_reset_at_125d60(*x.main_state,sf),"Armory lit125D60 reset");
    check(!is_program(program_id),"Armory lit reset deletes actual GL program");
    for(auto texture:textures)check(glIsTexture(texture)==GL_FALSE,"Armory lit reset deletes actual GL textures");
    check(retired.expired()&&program->program_id()==0&&glGetError()==GL_NO_ERROR,"Armory lit reset releases world and GL owners");
    const auto after_owners=owner_counts();
    check(after_owners==baseline_owners,"Armory lit reset restores actual CPU owner baseline");
    std::printf("SSF_ARMORY_LIT_OWNERS before=%zu,%zu,%zu,%zu,%zu,%zu,%zu after=%zu,%zu,%zu,%zu,%zu,%zu,%zu\n",
        baseline_owners[0],baseline_owners[1],baseline_owners[2],baseline_owners[3],baseline_owners[4],baseline_owners[5],baseline_owners[6],
        after_owners[0],after_owners[1],after_owners[2],after_owners[3],after_owners[4],after_owners[5],after_owners[6]);
    glDisable(GL_ALPHA_TEST);glDisable(GL_CULL_FACE);
    std::puts("SSF_ARMORY_LIT_GPU_PASS");
}
#endif

} // namespace

int main(int argc, char** argv) try {
    check(argc==3||(argc==4&&(std::string_view(argv[3])=="--combined-only"||std::string_view(argv[3])=="--armory-lit-only")),
          "usage: <original_pak_root> <fresh_private_output> [--combined-only|--armory-lit-only]");
    const bool armory_only=argc==4&&std::string_view(argv[3])=="--armory-lit-only";
    const bool combined_only=argc==4&&!armory_only;
    const std::filesystem::path original(argv[1]), output(argv[2]);
    std::filesystem::create_directories(output);

    if(!combined_only&&!armory_only){run_unit_tests();run_mkda_pak_census(original);}
    if(armory_only)run_armory_lighting_vectors();

#ifdef _WIN32
    // Authentic Armory rpGEOMETRYNATIVE GPU test through 225D40 -> Main -> 125D60 reset.
    DisplayServiceFailure df;
    auto display = NativeOffscreenDisplayService::create(64, 48, df);
    check(display != nullptr && display->acquire_context(df), "acquire hidden GL context");

    if(!combined_only&&!armory_only) {
    // 1. Allocation-failure rollback test via load_retail_ssf_scene_from_archive
    {
        Fixture x(original);
        auto& core = *x.renderer;
        check(core.construct_registered(x.f),
              "construct core plugins for rollback check");
        auto frames = core.frames(x.f);
        auto materials = core.materials(x.f);
        auto textures = core.textures(x.f);
        auto rasters = core.rasters(x.f);
        auto worlds = core.world_module(x.f);
        RetailRendererWorldFailure wf;
        auto wh = worlds->create_world(wf);
        auto world = wh ? worlds->resolve_world(*wh, wf) : nullptr;
        check(bool(world), "create world for rollback check");
        RetailSceneResources res(rasters, textures, materials, frames, world);

        RetailSsfSceneSelection sel;
        sel.archive_resource_key = "mkda.pak";
        sel.member.index = 0; // armory.ssf
        sel.section_index = 0;
        sel.clump_resource.name = "ARMORY_ROCKS";
        sel.atomic_index = 0;
        sel.morph_index = 0;
        sel.texture_resource_indices = {73}; // A_rocks in ARMORY_ROCKS range
        sel.render_policy = RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;

        RetailSceneArchiveFailure saf;
        fail_after = 15;
        auto oom = load_retail_ssf_scene_from_archive(
            x.startup.content, sel, 1, *rasters, *textures, *materials, *frames, *world, {}, saf, res);
        fail_after = -1;
        if (oom || !res.empty() || !world->scene_objects().empty()) {
            std::fprintf(stderr, "debug oom=%d kind=%u op=%s empty=%d\n",
                         int(bool(oom)), unsigned(saf.kind), saf.operation, int(res.empty()));
        }
        check(!oom && res.empty() && world->scene_objects().empty(),
              "allocation failure rolled back Armory scene with empty ownership journal");
    }

    // 2. Full 225D40 -> Main -> 125D60 GPU path on Armory ARMORY_ROCKS
    {
        Fixture x(original);
        x.main_state->scene = std::make_shared<NativeRetailSceneOwners>();
        x.main_state->scene->config.viewport_width = 64;
        x.main_state->scene->config.viewport_height = 48;
        x.main_state->scene->config.near_clip = 0.01f;
        x.main_state->scene->config.far_clip = 2000.0f;
        x.main_state->scene->config.display = display;
        x.main_state->scene->config.call_show_raster = false;

        RetailSsfSceneSelection sel;
        sel.archive_resource_key = "mkda.pak";
        sel.member.index = 0;
        sel.section_index = 0;
        sel.clump_resource.name = "ARMORY_ROCKS";
        sel.atomic_index = 0;
        sel.morph_index = 0;
        sel.texture_resource_indices = {73};
        sel.render_policy = RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;
        x.main_state->scene->config.ssf_scene = sel;

        StartupFailure sf;
        auto gate = scene_bootstrap_required::continue_first_scene_at_225d40(*x.main_state, x.renderer, sf);
        if (gate != RetailStartupGate::ready) {
            std::fprintf(stderr, "Armory 225D40 failed: %s\n", sf.operation ? sf.operation : "(null)");
        }
        check(gate == RetailStartupGate::ready && x.main_state->scene->scene_loaded &&
              x.main_state->scene->ssf_data.has_value() && x.main_state->scene->ssf_data->geometry.is_native_ps2_vif,
              "225D40 loaded authentic Armory rpGEOMETRYNATIVE clump");

        const auto& g = x.main_state->scene->ssf_data->geometry;
        check(!g.vertices.empty() && !g.triangles.empty(), "Armory geometry has non-zero VIF vertices and triangles");
        // Transform bound_center through the atomic's frame ancestry so camera looks directly at the rendered object.
        RetailRendererPoint3 world_center = g.bound_center;
        for (std::int32_t fi = static_cast<std::int32_t>(g.frame_index);
             fi >= 0 && static_cast<std::size_t>(fi) < g.frames.size();
             fi = g.frames[static_cast<std::size_t>(fi)].parent) {
            const auto& m = g.frames[static_cast<std::size_t>(fi)].modelling;
            world_center = {
                m.right.x * world_center.x + m.up.x * world_center.y + m.at.x * world_center.z + m.translation.x,
                m.right.y * world_center.x + m.up.y * world_center.y + m.at.y * world_center.z + m.translation.y,
                m.right.z * world_center.x + m.up.z * world_center.y + m.at.z * world_center.z + m.translation.z
            };
        }
        const float dist = std::max(0.08f, g.bound_radius * 2.0f);
        std::printf("ARMORY_CAMERA world_center=(%.2f, %.2f, %.2f) radius=%.2f dist=%.2f v0=(%.2f, %.2f, %.2f)\n",
                    world_center.x, world_center.y, world_center.z, g.bound_radius, dist,
                    g.vertices[0].position.x, g.vertices[0].position.y, g.vertices[0].position.z);
        RetailRendererFrameFailure ff;
        RetailRendererMatrixValue cam_mod{
            {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}, {world_center.x, world_center.y, world_center.z - dist}},
            0x20000u};
        check(x.main_state->scene->frames->set_modelling(x.main_state->scene->camera_init->primary.frame, cam_mod, ff),
              "position camera facing Armory bound_center");

        auto re = main_binding::retail_render_enabled(*x.main_state, sf);
        check(re && *re, "retail_render_enabled true for Armory");
        check(main_binding::render_retail_frame(*x.main_state, sf) && x.main_state->scene->frames_rendered == 1,
              "render_retail_frame dispatched render_world_scene_frame for Armory");

        const auto& cache = x.main_state->scene->world->gpu_texture_cache();
        check(cache.size() == 1 && cache[0].ready, "Armory A_rocks texture uploaded to GPU");
        const GLuint tex_id = static_cast<GLuint>(cache[0].gl_texture_id);
        check(glIsTexture(tex_id) == GL_TRUE, "Armory GL texture live");

        RetailRendererCameraFailure rcf;
        check(x.main_state->scene->cameras->begin_update(x.main_state->scene->camera_init->primary.camera, rcf),
              "rebind Armory FBO for readback");
        std::vector<std::uint8_t> rgba(64 * 48 * 4);
        std::vector<float> depths(64 * 48);
        glReadPixels(0, 0, 64, 48, GL_RGBA, GL_UNSIGNED_BYTE, rgba.data());
        glReadPixels(0, 0, 64, 48, GL_DEPTH_COMPONENT, GL_FLOAT, depths.data());
        display->record_diagnostic_readback(2);
        check(x.main_state->scene->cameras->end_update(x.main_state->scene->camera_init->primary.camera, rcf),
              "end Armory readback");

        std::size_t drawn = 0;
        for (std::size_t i = 0; i < depths.size(); ++i) {
            if (depths[i] < 0.9999f && (rgba[i * 4 + 0] != 13 || rgba[i * 4 + 1] != 20 || rgba[i * 4 + 2] != 36)) {
                ++drawn;
            }
        }
        std::printf("ARMORY_GPU_PIXELS drawn=%zu verts=%zu tris=%zu adc_breaks=%zu\n",
                    drawn, g.vertices.size(), g.triangles.size(), g.adc_strip_breaks);
        check(drawn >= 20, "Armory rpGEOMETRYNATIVE rendered measurable non-background depth-written pixels");

        check(scene_bootstrap_required::continue_scene_reset_at_125d60(*x.main_state, sf),
              "125D60 reset succeeded");
        check(glIsTexture(tex_id) == GL_FALSE && glGetError() == GL_NO_ERROR,
              "125D60 reset deleted GL texture with zero leaks/errors");
        auto re_after = main_binding::retail_render_enabled(*x.main_state, sf);
        check(re_after && !*re_after, "retail_render_enabled false after 125D60 reset");
    }

    // 3. Multi-atomic Armory BACKGROUND GPU path (atomics 18, 69, 0 + 4 textures 32, 41, 49, 31) through 225D40 -> Main -> 125D60
    {
        Fixture x(original);
        x.main_state->scene = std::make_shared<NativeRetailSceneOwners>();
        x.main_state->scene->config.viewport_width = 64;
        x.main_state->scene->config.viewport_height = 48;
        x.main_state->scene->config.near_clip = 0.01f;
        x.main_state->scene->config.far_clip = 2000.0f;
        x.main_state->scene->config.display = display;
        x.main_state->scene->config.call_show_raster = false;

        RetailSsfSceneSelection sel;
        sel.archive_resource_key = "mkda.pak";
        sel.member.index = 0;
        sel.section_index = 0;
        sel.clump_resource.name = "BACKGROUND";
        sel.atomic_index = 18;
        sel.extra_atomic_indices = {69, 72};
        sel.morph_index = 0;
        sel.texture_resource_indices = {32, 41, 49};
        sel.render_policy = RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;
        x.main_state->scene->config.ssf_scene = sel;

        StartupFailure sf;
        auto gate = scene_bootstrap_required::continue_first_scene_at_225d40(*x.main_state, x.renderer, sf);
        if (gate != RetailStartupGate::ready) {
            std::fprintf(stderr, "Armory multi-atomic 225D40 failed: %s\n", sf.operation ? sf.operation : "(null)");
        }
        check(gate == RetailStartupGate::ready && x.main_state->scene->scene_loaded &&
              x.main_state->scene->ssf_data.has_value() &&
              x.main_state->scene->ssf_data->extra_geometries.size() == 2 &&
              x.main_state->scene->ssf_data->textures.size() == 3,
              "225D40 loaded multi-atomic Armory BACKGROUND with 3 atomics and 3 textures");

        const auto& g = x.main_state->scene->ssf_data->geometry;
        RetailRendererPoint3 world_center = g.bound_center;
        for (std::int32_t fi = static_cast<std::int32_t>(g.frame_index);
             fi >= 0 && static_cast<std::size_t>(fi) < g.frames.size();
             fi = g.frames[static_cast<std::size_t>(fi)].parent) {
            const auto& m = g.frames[static_cast<std::size_t>(fi)].modelling;
            world_center = {
                m.right.x * world_center.x + m.up.x * world_center.y + m.at.x * world_center.z + m.translation.x,
                m.right.y * world_center.x + m.up.y * world_center.y + m.at.y * world_center.z + m.translation.y,
                m.right.z * world_center.x + m.up.z * world_center.y + m.at.z * world_center.z + m.translation.z
            };
        }
        const float dist = std::max(0.5f, g.bound_radius * 1.5f);
        RetailRendererFrameFailure ff;
        RetailRendererMatrixValue cam_mod{
            {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}, {world_center.x, world_center.y, world_center.z - dist}},
            0x20000u};
        check(x.main_state->scene->frames->set_modelling(x.main_state->scene->camera_init->primary.frame, cam_mod, ff),
              "position camera facing Armory BACKGROUND multi-atomic");

        auto re = main_binding::retail_render_enabled(*x.main_state, sf);
        check(re && *re && main_binding::render_retail_frame(*x.main_state, sf),
              "render_retail_frame dispatched multi-atomic Armory BACKGROUND");

        const auto& cache = x.main_state->scene->world->gpu_texture_cache();
        check(cache.size() == 3, "multi-atomic Armory uploaded 3 distinct textures to GPU");
        std::vector<GLuint> tex_ids;
        for (const auto& entry : cache) {
            check(entry.ready && glIsTexture(static_cast<GLuint>(entry.gl_texture_id)) == GL_TRUE,
                  "multi-atomic Armory GPU texture ready and live");
            tex_ids.push_back(static_cast<GLuint>(entry.gl_texture_id));
        }

        RetailRendererCameraFailure rcf;
        check(x.main_state->scene->cameras->begin_update(x.main_state->scene->camera_init->primary.camera, rcf),
              "rebind multi-atomic Armory FBO for readback");
        std::vector<std::uint8_t> rgba(64 * 48 * 4);
        std::vector<float> depths(64 * 48);
        glReadPixels(0, 0, 64, 48, GL_RGBA, GL_UNSIGNED_BYTE, rgba.data());
        glReadPixels(0, 0, 64, 48, GL_DEPTH_COMPONENT, GL_FLOAT, depths.data());
        display->record_diagnostic_readback(3);
        check(x.main_state->scene->cameras->end_update(x.main_state->scene->camera_init->primary.camera, rcf),
              "end multi-atomic Armory FBO readback");

        std::size_t drawn_pixels = 0;
        for (std::size_t i = 0; i < 64 * 48; ++i) {
            if (depths[i] < 0.9999f && (rgba[i * 4 + 0] != 13 || rgba[i * 4 + 1] != 20 || rgba[i * 4 + 2] != 36)) {
                ++drawn_pixels;
            }
        }
        std::printf("ARMORY_MULTI_GPU_PIXELS drawn=%zu textures=%zu scene_objects=%zu\n",
                    drawn_pixels, cache.size(), x.main_state->scene->world->scene_objects().size());
        check(drawn_pixels > 0, "multi-atomic Armory rendered non-background depth-written pixels");

        check(scene_bootstrap_required::continue_scene_reset_at_125d60(*x.main_state, sf),
              "125D60 reset succeeded for multi-atomic Armory");
        check((!x.main_state->scene || (!x.main_state->scene->scene_loaded && !x.main_state->scene->world)) &&
              glGetError() == GL_NO_ERROR,
              "125D60 tore down multi-atomic Armory scene and GPU cache with zero errors");
        for (GLuint tid : tex_ids) {
            check(glIsTexture(tid) == GL_FALSE, "125D60 deleted every multi-atomic Armory GL texture");
        }
        auto re_after = main_binding::retail_render_enabled(*x.main_state, sf);
        check(re_after && !*re_after, "retail_render_enabled false after multi-atomic 125D60 reset");
    }

    // 4. Authentic skinned character GPU path (ashrah.ssf member 3, sec 0, rec 1) in rest vs posed bone frame + rollback
    {
        Fixture x(original);
        auto& core = *x.renderer;
        check(core.construct_registered(x.f), "construct core plugins for Ashrah rollback check");
        auto frames = core.frames(x.f);
        auto materials = core.materials(x.f);
        auto textures = core.textures(x.f);
        auto rasters = core.rasters(x.f);
        auto worlds = core.world_module(x.f);
        RetailRendererWorldFailure wf;
        auto wh = worlds->create_world(wf);
        auto world = wh ? worlds->resolve_world(*wh, wf) : nullptr;
        check(bool(world), "create world for Ashrah rollback check");
        RetailSceneResources res(rasters, textures, materials, frames, world);

        RetailSsfSceneSelection sel_rb;
        sel_rb.archive_resource_key = "mkda.pak";
        sel_rb.member.index = 3;
        sel_rb.section_index = 0;
        sel_rb.clump_resource.index = 1;
        sel_rb.atomic_index = 0;
        sel_rb.morph_index = 0;
        sel_rb.texture_resource_indices = {3, 4, 5, 6};
        sel_rb.render_policy = RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;
        sel_rb.skin_binding=RetailSsfSkinBindingSelection{2,"ashrah_player_data",22,0x10,
            RetailSsfSkinBindingPolicy::diagnostic_unmirrored_no_remap};

        RetailSceneArchiveFailure saf;
        RetailRendererRasterFailure rf;
        RetailRendererFrameFailure initial_frame_failure;
        const auto initial_rasters=rasters->live_rasters(rf);
        const auto initial_frames=frames->observe_module(initial_frame_failure);
        check(initial_rasters&&initial_frames,"Ashrah allocation sweep initial owners observed");
        const auto initial_textures=textures->active_count(),initial_materials=materials->active_count();
        {
            std::array<RetailSsfGeometryFrame,2> reversed;reversed[0].parent=1;reversed[1].parent=-1;
            RetailSsfSkinBindingFailure order_failure;auto order=retail_ssf_parent_first_frame_order(reversed,order_failure);
            check(order&&*order==std::vector<std::size_t>{1,0},"reversed FrameList serial order creates parent before child");
            RetailSceneResources reversed_owner(rasters,textures,materials,frames,world);
            std::array<NativeRetailRendererFrameHandle,2> handles;
            for(const auto index:*order){auto handle=frames->create_base_frame(initial_frame_failure);
                check(bool(handle),"reversed FrameList actual native frame created");handles[index]=*handle;reversed_owner.frames.push_back(*handle);}
            check(frames->add_child(handles[1],handles[0],initial_frame_failure),"reversed FrameList actual hierarchy attached");
            check(reversed_owner.cleanup(wf)&&reversed_owner.empty(),"reversed FrameList journal deletes children before parents");
            auto after=frames->observe_module(initial_frame_failure);
            check(after&&after->live_base_frames==initial_frames->live_base_frames,"reversed FrameList cleanup restores live owner count");
        }
        bool reached_success=false;std::size_t allocation_cuts=0;
        for(int cut=0;cut<8192;++cut){
            fail_after=cut;
            auto loaded=load_retail_ssf_scene_from_archive(x.startup.content,sel_rb,1,*rasters,*textures,*materials,*frames,*world,{},saf,res);
            fail_after=-1;
            if(loaded){check(res.cleanup(wf),"Ashrah allocation sweep success cleanup");reached_success=true;}
            else ++allocation_cuts;
            RetailRendererFrameFailure frame_failure;const auto after_frames=frames->observe_module(frame_failure);
            const auto after_rasters=rasters->live_rasters(rf);
            check(res.empty()&&world->scene_objects().empty()&&after_frames&&after_rasters&&
                after_frames->live_base_frames==initial_frames->live_base_frames&&*after_rasters==*initial_rasters&&
                textures->active_count()==initial_textures&&materials->active_count()==initial_materials&&
                world->gpu_texture_cache().empty()&&glGetError()==GL_NO_ERROR,
                "Ashrah allocation prefix restores real frame/raster/material/texture/world/GL owners");
            if(reached_success)break;
        }
        check(reached_success&&allocation_cuts>20,"Ashrah allocation sweep reaches successful proved-binding admission");
        std::printf("ASHRAH_BINDING_ALLOCATION_CUTS cuts=%zu success=1\n",allocation_cuts);
    }
    } // Separate legacy/ownership cases remain in the complete fixture.
    if(!armory_only){
        Fixture x(original);
        check(x.renderer->construct_registered(x.f),"combined pre225D40 actual Core modules constructed");
        auto owner_frames=x.renderer->frames(x.f);auto owner_cameras=x.renderer->camera_module(x.f);
        auto owner_rasters=x.renderer->rasters(x.f);auto owner_textures=x.renderer->textures(x.f);
        auto owner_materials=x.renderer->materials(x.f);auto owner_worlds=x.renderer->world_module(x.f);
        check(owner_frames&&owner_cameras&&owner_rasters&&owner_textures&&owner_materials&&owner_worlds,
              "combined pre225D40 actual module owners retained");
        auto owner_counts=[&](){
            RetailRendererFrameFailure ff;RetailRendererCameraFailure cf;RetailRendererRasterFailure rf;
            const auto frame=owner_frames->observe_module(ff);
            const auto camera=owner_cameras->live_base_cameras(cf);
            const auto raster=owner_rasters->live_rasters(rf);
            check(frame&&camera&&raster,"combined actual CPU owner counts observable");
            return std::array<std::size_t,7>{frame->live_base_frames,frame->dirty_roots,*camera,*raster,
                owner_textures->active_count(),owner_materials->active_count(),owner_worlds->active_count()};
        };
        auto core_counts=[&](){
            const std::array<std::optional<std::uint32_t>,6> values{x.renderer->module_0403_count(x.f),
                x.renderer->module_0405_count(x.f),x.renderer->module_0407_count(x.f),x.renderer->module_0408_count(x.f),
                x.renderer->module_040a_count(x.f),x.renderer->module_0412_count(x.f)};
            std::array<std::size_t,6> counts{};
            for(std::size_t i=0;i<values.size();++i){check(bool(values[i]),"combined Core module count observable");counts[i]=*values[i];}
            return counts;
        };
        const auto baseline_owners=owner_counts();
        const auto baseline_core=core_counts();
        auto print_owners=[](const char* phase,const auto& counts){
            std::printf("SSF_COMBINED_CPU_OWNERS phase=%s frames=%zu dirty_roots=%zu cameras=%zu rasters=%zu textures=%zu materials=%zu worlds=%zu\n",
                phase,counts[0],counts[1],counts[2],counts[3],counts[4],counts[5],counts[6]);std::fflush(stdout);
        };
        print_owners("before225D40",baseline_owners);
        RetailGameSessionFailure session_failure;auto* session_cameras=x.startup.game_session->render_cameras(session_failure);
        RetailCameraWorldFailure session_camera_failure;
        const auto baseline_session=session_cameras?session_cameras->observe(session_camera_failure):std::nullopt;
        check(baseline_session&&baseline_session->count==1&&baseline_session->count_producer_admitted&&
            baseline_session->retained_records==1&&!baseline_session->has_world,
            "combined persistent Session camera count and record established before scene load");
        x.main_state->scene=std::make_shared<NativeRetailSceneOwners>();
        auto& config=x.main_state->scene->config;
        config.viewport_width=64;config.viewport_height=48;config.near_clip=0.01f;
        config.far_clip=2000.0f;config.display=display;config.call_show_raster=false;
        RetailSsfSceneSelection armory;
        armory.archive_resource_key="mkda.pak";armory.member.index=0;armory.section_index=0;
        armory.clump_resource.name="BACKGROUND";armory.atomic_index=18;armory.extra_atomic_indices={69,72};
        armory.texture_resource_indices={32,41,49};
        armory.render_policy=RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;
        config.ssf_scene=armory;
        StartupFailure sf;
        check(scene_bootstrap_required::continue_first_scene_at_225d40(*x.main_state,x.renderer,sf)==RetailStartupGate::ready,
              "combined225D40 loaded Armory into Main scene");
        auto& scene=*x.main_state->scene;
        check(scene.scene_loaded&&scene.ssf_data&&scene.world,"combined Main owns actual Armory world");
        const auto armory_objects=scene.world->scene_objects().size();
        check(scene.ssf_data->extra_geometries.size()==2,
              "combined Armory contains three independently selected atomics");
        const std::array<const RetailSsfGeometryData*,3> stage_geometries{&scene.ssf_data->geometry,
            &scene.ssf_data->extra_geometries[0],&scene.ssf_data->extra_geometries[1]};
        std::array<std::size_t,3> stage_group_counts{};
        std::size_t expected_armory_objects=0;
        for(std::size_t i=0;i<stage_geometries.size();++i){
            std::vector<std::size_t> used_materials;
            for(const auto& triangle:stage_geometries[i]->triangles)
                if(std::find(used_materials.begin(),used_materials.end(),triangle.material)==used_materials.end())
                    used_materials.push_back(triangle.material);
            stage_group_counts[i]=used_materials.size();expected_armory_objects+=used_materials.size();
        }
        std::printf("SSF_COMBINED_ARMORY_OBJECTS actual=%zu expected=%zu atomic_material_groups=%zu,%zu,%zu\n",
            armory_objects,expected_armory_objects,stage_group_counts[0],stage_group_counts[1],stage_group_counts[2]);
        std::fflush(stdout);
        check(armory_objects==expected_armory_objects&&std::all_of(stage_group_counts.begin(),stage_group_counts.end(),[](auto n){return n>0;}),
              "combined multi-atomic Armory BACKGROUND retained before Ashrah admission");
        std::array<NativeRetailRendererFrameHandle,3> stage_frames;
        for(std::size_t atomic=0,first=0;atomic<3;++atomic){
            const auto& actual=scene.world->scene_objects();stage_frames[atomic]=actual[first].frame;
            for(std::size_t group=0;group<stage_group_counts[atomic];++group)
                check(actual[first+group].frame.same_identity(stage_frames[atomic]),
                    "combined material groups share their selected atomic frame");
            for(std::size_t previous=0;previous<atomic;++previous)
                check(!stage_frames[atomic].same_identity(stage_frames[previous]),
                    "combined selected Armory atomics have three distinct frames");
            first+=stage_group_counts[atomic];
        }
        std::puts("SSF_ANIMATION_BINDING_INPUT_READY");std::fflush(stdout);
        RetailSsfSceneSelection ashrah;
        ashrah.archive_resource_key="mkda.pak";ashrah.member.index=3;ashrah.section_index=0;
        ashrah.clump_resource.name="COSTUME";ashrah.texture_resource_indices={3,4,5,6};
        ashrah.render_policy=RetailSsfSceneRenderPolicy::diagnostic_native_vif_unlit_raw_rgba8;
        ashrah.skin_binding=RetailSsfSkinBindingSelection{2,"ashrah_player_data",22,0x10,
            RetailSsfSkinBindingPolicy::diagnostic_unmirrored_no_remap};
        std::optional<RetailDecodedSsfScene> character;
        {
        RetailSceneResources extra(scene.rasters,scene.textures,scene.materials,scene.frames,scene.world);
        RetailSceneArchiveFailure af;
        character=load_retail_ssf_scene_from_archive(x.startup.content,ashrah,1000,*scene.rasters,*scene.textures,
            *scene.materials,*scene.frames,*scene.world,{},af,extra);
        if(!character)std::fprintf(stderr,"combined Ashrah load: %s\n",af.operation);
        check(character&&character->skin_binding&&character->geometry.skin,"combined Ashrah actual MKO-to-HAnim binding");
        // Transfer successfully admitted journals into the Main scene owner so
        // the one125D60 reset must retire both assets and every GPU texture.
        auto adopt=[](auto& destination,auto& source){
            static_assert(std::is_nothrow_copy_constructible_v<typename std::remove_reference_t<decltype(source)>::value_type>);
            destination.insert(destination.end(),source.begin(),source.end());source.clear();};
        auto& owner=*scene.stream_resources;
        owner.rasters.reserve(owner.rasters.size()+extra.rasters.size());
        owner.textures.reserve(owner.textures.size()+extra.textures.size());
        owner.materials.reserve(owner.materials.size()+extra.materials.size());
        owner.frames.reserve(owner.frames.size()+extra.frames.size());
        owner.scene_objects.reserve(owner.scene_objects.size()+extra.scene_objects.size());
        adopt(owner.rasters,extra.rasters);adopt(owner.textures,extra.textures);adopt(owner.materials,extra.materials);
        adopt(owner.frames,extra.frames);adopt(owner.scene_objects,extra.scene_objects);
        check(extra.empty()&&scene.world->scene_objects().size()>armory_objects,"combined ownership journal contains both assets");
        } // Release the emptied temporary journal's strong World/module leases.
        const auto& g=character->geometry;const auto& binding=*character->skin_binding;
        check(g.hanim_nodes.size()==125&&binding.nodes.size()==125&&g.skin->bone_count==125,
              "all125 serialized HAnim rows bind all125 RpSkin matrices");
        std::size_t aliases=0;for(const auto& node:binding.nodes)if(node.alias_row)++aliases;
        check(aliases==33&&binding.source_keys.keys.size()==59&&binding.source_keys.key_variable_name=="ashrah_bone_list",
              "Ashrah class field recovers59 slots and33 structural aliases");
        // Literal expectations come from the pinned original MKO/HAnim bytes,
        // independently of the native binding/composer algorithm.
        check(binding.source_keys.class_script_id==22&&binding.source_keys.class_payload_offset==16064&&
            binding.source_keys.key_payload_offset==14352&&binding.source_keys.keys[4]==0x1004u&&
            binding.model_slot_rows[4]==31u&&binding.model_slot_rows[5]==22u,
              "Ashrah original MKO slots4and5 map to serialized rows31and22");
        check(g.hanim_nodes[20].id==0x99000u&&g.hanim_nodes[20].index==115u&&
            binding.nodes[20].alias_row==0u&&binding.nodes[24].alias_row==22u&&
            binding.nodes[31].model_slot==4u&&binding.nodes[22].model_slot==5u,
              "Ashrah original structural rows20and24 alias rows0and22 independent of node-index permutation");

        mka::content::ContentVolumeFailure cvf;auto file=x.startup.content.open_resource("mkda.pak",cvf);
        check(bool(file),"combined exact animation archive open");
        RetailArchiveFailure ar;auto archive=NativeRetailArchive::open(std::move(*file),ar);
        check(bool(archive),"combined exact animation archive admitted");
        RetailSsfBundleFailure bf;auto bundle=NativeRetailSsfBundle::open(*archive,3,bf);
        check(bool(bundle),"combined exact Ashrah bundle admitted");
        auto animation_section=bundle->open_animation_section(9,bf);
        check(bool(animation_section),"combined class3 animation section9 admitted");
        auto resource=animation_section->resource("CHAR_ANI_1__PT_ASHRAH_1",bf);
        check(resource&&resource->record().raw_type==5&&resource->bytes().size()==5320,
              "combined exact named type5 clip5320 bytes selected without scanning");
        std::uint64_t clip_fnv=14695981039346656037ull;
        for(const auto byte:resource->bytes())clip_fnv=(clip_fnv^std::to_integer<std::uint8_t>(byte))*1099511628211ull;
        check(clip_fnv==0x25b0d4aec5b0520dull,"combined original PT_ashrah_1 clip byte identity");
        RetailSsfAnimationFailure animation_failure;auto animation=decode_retail_ssf_animation(resource->bytes(),animation_failure);
        check(animation&&animation->track_count==26,"combined real Ashrah MKA26 tracks decoded");
        const std::array<float,2> times{0.0f,static_cast<float>(animation->duration_frames)*0.5f};
        std::array<std::vector<RetailRendererAffine>,2> worlds,palettes;
        for(std::size_t i=0;i<2;++i){
            auto world=evaluate_retail_ssf_bound_world(*animation,binding,*g.skin,times[i],animation_failure);
            auto palette=compose_retail_ssf_skin_palette(*animation,binding,*g.skin,times[i],animation_failure);
            check(world&&palette&&world->size()==125&&palette->size()==125,"combined authentic source-node t0/t1 palettes composed");
            worlds[i]=std::move(*world);palettes[i]=std::move(*palette);
            check(worlds[i][20]==worlds[i][0]&&worlds[i][24]==worlds[i][22],
                  "combined original structural aliases copy complete normal-row world matrices");
        }
        const auto& root_t0=worlds[0][0];
        check(root_t0.translation.x==65.0f/1024.0f&&root_t0.translation.y==1062.0f/1024.0f&&
            root_t0.translation.z==-63.0f/1024.0f,"combined original type1 root translation remains unscaled by header offsets");
        check(std::abs(root_t0.right.x-0.8395686149597168f)<1e-7f&&
            std::abs(root_t0.right.y-(-0.0629415512084961f))<1e-7f&&
            std::abs(root_t0.right.z-0.5397281646728516f)<1e-7f,
            "combined original raw root quaternion yields295A50 basis without conjugation or normalization");
        {
            RetailSsfSkinBinding known;known.policy=RetailSsfSkinBindingPolicy::diagnostic_unmirrored_no_remap;
            known.nodes.resize(2);known.nodes[0].model_slot=0;known.nodes[1].model_slot=1;known.nodes[1].parent_row=0;
            known.model_slot_rows={0u,1u};
            RetailSsfSkinData skin;skin.bone_count=2;
            skin.inv_bind_matrices={{{1,0,0},{0,1,0},{0,0,1},{0,0,0}},{{1,0,0},{0,1,0},{0,0,1},{-2,0,0}}};
            RetailSsfAnimationData clip;clip.duration_frames=1;clip.track_count=3;
            RetailSsfAnimationTrack translation;translation.node_id=0;translation.track_type=1;
            translation.keyframes={{0,{0,0,0,1},{3,4,5}}};
            RetailSsfAnimationTrack parent_rotation;parent_rotation.node_id=0;parent_rotation.track_type=4;
            parent_rotation.keyframes={{0,{0,0,0.5f,0.5f},{0,0,0}}};
            RetailSsfAnimationTrack child_rotation;child_rotation.node_id=1;child_rotation.track_type=4;
            child_rotation.keyframes={{0,{0.5f,0,0,0.5f},{0,0,0}}};
            clip.tracks={translation,parent_rotation,child_rotation};
            auto world=evaluate_retail_ssf_bound_world(clip,known,skin,0,animation_failure);
            check(world&&(*world)[1].translation==RetailRendererPoint3{4,5,5}&&
                (*world)[1].right==RetailRendererPoint3{0.75f,0.25f,0}&&
                (*world)[1].up==RetailRendererPoint3{0,0.75f,0.25f},
                "constructed source parent quaternion product and segment point yield literal child world");
            auto palette=compose_retail_ssf_skin_palette(clip,known,skin,0,animation_failure);
            check(palette&&(*palette)[1].translation==RetailRendererPoint3{2.5f,4.5f,5},
                "constructed serialized-row SkinToBone times world yields literal palette translation");
        }
        // Display placement is fixed across both frames. Bounds are derived
        // from both real clip samples; only source animation changes the pose.
        RetailRendererPoint3 low{INFINITY,INFINITY,INFINITY},high{-INFINITY,-INFINITY,-INFINITY};
        for(const auto& palette:palettes)for(const auto& vertex:g.vertices){
            RetailRendererPoint3 point{};float sum=0;
            for(unsigned k=0;k<4;++k)if(vertex.bone_weights[k]>0){
                check(vertex.bone_indices[k]<palette.size(),"combined CPU weighted palette index bounded");
                const auto& m=palette[vertex.bone_indices[k]];const auto& v=vertex.position;const float w=vertex.bone_weights[k];sum+=w;
                point.x+=w*(m.right.x*v.x+m.up.x*v.y+m.at.x*v.z+m.translation.x);
                point.y+=w*(m.right.y*v.x+m.up.y*v.y+m.at.y*v.z+m.translation.y);
                point.z+=w*(m.right.z*v.x+m.up.z*v.y+m.at.z*v.z+m.translation.z);
            }
            check(sum>0,"combined CPU source vertex has positive skin weight");point.x/=sum;point.y/=sum;point.z/=sum;
            low.x=std::min(low.x,point.x);low.y=std::min(low.y,point.y);low.z=std::min(low.z,point.z);
            high.x=std::max(high.x,point.x);high.y=std::max(high.y,point.y);high.z=std::max(high.z,point.z);
        }
        const float extent=std::max({high.x-low.x,high.y-low.y,high.z-low.z});
        check(std::isfinite(extent)&&extent>0,"combined finite animated bounds");
        const RetailRendererPoint3 center{(low.x+high.x)*0.5f,(low.y+high.y)*0.5f,(low.z+high.z)*0.5f};
        const auto& objects=scene.world->scene_objects();
        // Check each material group's retained source components, including
        // the skinned character, before any GPU submission or frame placement.
        std::size_t normal_object=0,retained_normal_vertices=0;
        auto check_normal_groups=[&](const RetailSsfGeometryData& geometry){
            for(std::size_t material=0;material<geometry.materials.size();++material){
                std::vector<const RetailSsfGeometryVertex*> expected;
                for(const auto& triangle:geometry.triangles)if(triangle.material==material)
                    for(auto index:triangle.vertices)expected.push_back(&geometry.vertices[index]);
                if(expected.empty())continue;
                check(normal_object<objects.size(),"normal propagation object bounds");
                const auto& actual=objects[normal_object++].triangles;
                check(actual.size()==expected.size(),"normal propagation triangle order");
                for(std::size_t i=0;i<actual.size();++i){
                    check(expected[i]->quantized_normal&&actual[i].quantized_normal==expected[i]->quantized_normal,
                        "connected scene retains exact signed asset normal");
                    check(actual[i].normal==expected[i]->normal,"connected scene retains diagnostic float normal");
                    ++retained_normal_vertices;
                }
            }
        };
        for(const auto* geometry:stage_geometries)check_normal_groups(*geometry);
        check_normal_groups(g);
        check(normal_object==objects.size()&&retained_normal_vertices>0,"signed normals retained for every combined asset group");
        std::printf("SSF_SIGNED_NORMAL_PROPAGATION vertices=%zu objects=%zu\n",retained_normal_vertices,normal_object);
        RetailRendererFrameFailure ff;
        auto place=[&](const NativeRetailRendererFrameHandle& frame,const RetailRendererPoint3& c,float scale,float x,float y){
            const auto observed=scene.frames->observe(frame,ff);check(bool(observed),"combined placement frame observed");
            if(!observed->parent.empty())check(scene.frames->detach(frame,ff),"combined diagnostic placement detached");
            check(scene.frames->set_modelling(frame,{{{scale,0,0},{0,scale,0},{0,0,scale},
                {x-c.x*scale,y-c.y*scale,-c.z*scale}},0u},ff),"combined fixed diagnostic object placement");
        };
        for(std::size_t i=0;i<3;++i)place(stage_frames[i],stage_geometries[i]->bound_center,
            0.45f/stage_geometries[i]->bound_radius,-1.0f,(static_cast<float>(i)-1.0f)*0.65f);
        place(objects[armory_objects].frame,center,1.3f/extent,1.0f,0.0f);
        check(scene.frames->set_modelling(scene.camera_init->primary.frame,
            {{{1,0,0},{0,1,0},{0,0,1},{0,0,-3.0f}},0u},ff),"combined diagnostic camera sees both assets");
        std::array<std::vector<std::uint8_t>,2> rgba;std::array<std::vector<float>,2> depth;
        std::array<std::size_t,2> armory_pixels{},ashrah_pixels{};
        std::puts("SSF_ANIMATION_COMBINED_GPU_READY");std::fflush(stdout);
        for(std::size_t i=0;i<2;++i){
            const auto& bones=objects[armory_objects].bone_frames;
            check(bones.size()==125,"combined scene exposes125 source palette frames");
            for(std::size_t row=0;row<125;++row)check(scene.frames->set_modelling(bones[row],{worlds[i][row],0u},ff),
                "combined source-node world matrix applied in serialized palette order");
            check(main_binding::render_retail_frame(*x.main_state,sf),"combined Main rendered real clip sample");
            RetailRendererCameraFailure cf;check(scene.cameras->begin_update(scene.camera_init->primary.camera,cf),"combined bind FBO readback");
            rgba[i].resize(64*48*4);depth[i].resize(64*48);
            glReadPixels(0,0,64,48,GL_RGBA,GL_UNSIGNED_BYTE,rgba[i].data());
            glReadPixels(0,0,64,48,GL_DEPTH_COMPONENT,GL_FLOAT,depth[i].data());display->record_diagnostic_readback(6+i);
            check(scene.cameras->end_update(scene.camera_init->primary.camera,cf),"combined finish FBO readback");
            for(std::size_t pixel=0;pixel<depth[i].size();++pixel)if(depth[i][pixel]<0.9999f){
                if(pixel%64<32)++armory_pixels[i];else ++ashrah_pixels[i];}
        }
        std::size_t left_changes=0,right_changes=0;
        for(std::size_t pixel=0;pixel<64*48;++pixel){bool changed=std::abs(depth[0][pixel]-depth[1][pixel])>1e-5f;
            for(unsigned c=0;c<4;++c)changed=changed||rgba[0][pixel*4+c]!=rgba[1][pixel*4+c];
            if(changed){if(pixel%64<32)++left_changes;else ++right_changes;}}
        std::printf("ASHRAH_SKIN_GPU mka=%s t0=%.3f t1=%.3f rest_drawn=%zu posed_drawn=%zu diff_pixels=%zu bones=125\n",
            animation->name.c_str(),times[0],times[1],ashrah_pixels[0],ashrah_pixels[1],right_changes);
        std::printf("SSF_ANIMATION_COMBINED_GPU armory0=%zu armory1=%zu ashrah0=%zu ashrah1=%zu stage_diff=%zu clip_diff=%zu aliases=%zu\n",
            armory_pixels[0],armory_pixels[1],ashrah_pixels[0],ashrah_pixels[1],left_changes,right_changes,aliases);
        check(armory_pixels[0]>=10&&armory_pixels[1]>=10&&ashrah_pixels[0]>=10&&ashrah_pixels[1]>=10&&
            left_changes==0&&right_changes>=3,"combined real clip changes Ashrah pixels while Armory pixels remain fixed");
        std::vector<GLuint> textures;for(const auto& entry:scene.world->gpu_texture_cache())textures.push_back(GLuint(entry.gl_texture_id));
        check(textures.size()>=3,"combined GPU retains Armory and Ashrah textures together");
        const auto retained_frames=scene.stream_resources->frames;
        const auto retained_textures=scene.stream_resources->textures;
        const auto retained_materials=scene.stream_resources->materials;
        auto retained_rasters=scene.stream_resources->rasters;
        const auto retained_camera=scene.camera_init->primary.camera;
        const auto retained_camera_frame=scene.camera_init->primary.frame;
        retained_rasters.push_back(scene.camera_init->primary.color_raster);
        retained_rasters.push_back(scene.camera_init->primary.depth_raster);
        const auto retained_world_handle=scene.world_handle;
        const std::weak_ptr<NativeRetailWorld> retired_world=scene.world;
        const std::weak_ptr<NativeRetailCameraWorldLink> retired_camera_link=scene.camera_init->primary.world_link;
        const auto retirement=scene.gpu_retirement;
        print_owners("loadedBothAssets",owner_counts());
        check(scene_bootstrap_required::continue_scene_reset_at_125d60(*x.main_state,sf),"combined125D60 retires both assets");
        for(auto texture:textures)check(glIsTexture(texture)==GL_FALSE,"combined125D60 deleted both asset GPU textures");
        check(glGetError()==GL_NO_ERROR&&(!x.main_state->scene||!x.main_state->scene->scene_loaded),"combined reset ownership and GL errors clear");
        const auto after_owners=owner_counts();
        const auto after_core=core_counts();
        print_owners("after125D60",after_owners);
        std::printf("SSF_COMBINED_CORE_MODULES before=%zu,%zu,%zu,%zu,%zu,%zu after=%zu,%zu,%zu,%zu,%zu,%zu\n",
            baseline_core[0],baseline_core[1],baseline_core[2],baseline_core[3],baseline_core[4],baseline_core[5],
            after_core[0],after_core[1],after_core[2],after_core[3],after_core[4],after_core[5]);
        check(after_owners==baseline_owners&&after_core==baseline_core&&x.renderer->native_plugins_constructed(),
            "combined125D60 restores actual CPU resource baselines while persistent Core modules remain alive");
        for(const auto& handle:retained_frames){RetailRendererFrameFailure f;
            check(!owner_frames->observe(handle,f)&&f.kind==RetailRendererFrameError::retired_frame,
                "combined125D60 invalidates every retained asset and palette frame handle");}
        {RetailRendererFrameFailure f;check(!owner_frames->observe(retained_camera_frame,f)&&f.kind==RetailRendererFrameError::retired_frame,
            "combined125D60 invalidates retained camera frame handle");}
        {RetailRendererCameraFailure f;check(!owner_cameras->observe(retained_camera,f)&&f.kind==RetailRendererCameraError::retired_camera,
            "combined125D60 invalidates retained camera handle");}
        for(const auto& handle:retained_rasters){RetailRendererRasterFailure f;
            check(!owner_rasters->observe(handle,f)&&f.kind==RetailRendererRasterError::retired_raster,
                "combined125D60 invalidates every retained asset color and depth raster handle");}
        for(const auto& handle:retained_textures){RetailRendererTextureFailure f;
            check(!owner_textures->observe(handle,f)&&f.kind==RetailRendererTextureError::retired_texture,
                "combined125D60 invalidates every retained asset texture handle");}
        for(const auto& handle:retained_materials){RetailRendererMaterialFailure f;
            check(!owner_materials->observe(handle,f)&&f.kind==RetailRendererMaterialError::retired_material,
                "combined125D60 invalidates every retained asset material handle");}
        {RetailRendererWorldFailure f;check(!owner_worlds->resolve_world(retained_world_handle,f)&&f.kind==RetailRendererWorldError::retired_world,
            "combined125D60 invalidates retained world handle");}
        check(retired_world.expired()&&retired_camera_link.expired()&&retirement&&retirement->empty(),
            "combined125D60 releases actual World camera-link and GPU retirement owners");
        const auto after_session=session_cameras->observe(session_camera_failure);
        check(after_session&&after_session->count==baseline_session->count&&
            after_session->count_producer_admitted==baseline_session->count_producer_admitted&&
            after_session->retained_records==baseline_session->retained_records&&after_session->render_suspended&&!after_session->has_world,
            "combined125D60 preserves intentional Session camera records with rendering suspended and World detached");
        std::printf("SSF_COMBINED_SESSION_CAMERAS before_count=%d after_count=%d before_records=%zu after_records=%zu after_suspended=%d after_world=%d\n",
            baseline_session->count,after_session->count,baseline_session->retained_records,after_session->retained_records,
            int(after_session->render_suspended),int(after_session->has_world));
        std::puts("SSF_ANIMATION_COMBINED_GPU_PASS");
    }
    if(!combined_only)run_armory_lit_gpu(original,display);
    (void)display->release_context(df);
#endif

    std::printf("PASS: test_retail_ssf_native_geometry checks=%zu\n", g_checks);
    return 0;
} catch (const std::exception& e) {
    std::fprintf(stderr, "EXCEPTION: %s\n", e.what());
    return 1;
}
