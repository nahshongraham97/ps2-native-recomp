#include "mka/retail_ssf_animation.hpp"
#include "mka/retail_ssf_skin_binding.hpp"
#include <cstdio>
#include <limits>
#include <stdexcept>
using namespace mka::retail;
namespace {
unsigned checks{};
void check(bool b,const char* message){++checks;if(!b){std::fprintf(stderr,"MKA_BINDING_ASSERTION: %s\n",message);throw std::runtime_error(message);}}
RetailRendererAffine identity(){return {{1,0,0},{0,1,0},{0,0,1},{0,0,0}};}
RetailSsfGeometryData geometry(){
    RetailSsfGeometryData g;g.skin.emplace();g.skin->bone_count=3;
    g.hanim_hierarchy_flags=0;
    g.skin->inv_bind_matrices.assign(3,identity());g.skin->inv_bind_matrices[1].translation={-2,0,0};
    // Serialized order is authoritative; row.index deliberately differs.
    g.hanim_nodes={{0x1000,2,2},{0x1001,0,1},{0x99000,1,0}};return g;
}
RetailSsfAnimationData animation(){
    RetailSsfAnimationData a;a.duration_frames=1;
    RetailSsfAnimationTrack p;p.node_id=0;p.track_type=4;p.keyframes.push_back({0,{0,0,.5f,.5f},{0,0,0}});
    RetailSsfAnimationTrack c;c.node_id=1;c.track_type=4;c.keyframes.push_back({0,{.5f,0,0,.5f},{0,0,0}});
    RetailSsfAnimationTrack t;t.node_id=0;t.track_type=1;t.keyframes.push_back({0,{0,0,0,1},{3,4,5}});
    a.tracks={p,c,t};a.track_count=3;return a;
}
}
int main()try{
    std::puts("MKA_BINDING_INPUT_READY");std::fflush(stdout);
    auto g=geometry();RetailSsfSkinBindingFailure bf;RetailSsfModelSlotKeys keys;keys.keys={0x1000,0x1001};
    const auto policy=RetailSsfSkinBindingPolicy::diagnostic_unmirrored_no_remap;
    auto binding=bind_retail_ssf_skin_rows(g,keys,policy,bf);
    check(binding&&binding->nodes.size()==3&&binding->model_slot_rows[0]==0&&binding->model_slot_rows[1]==1&&binding->nodes[2].alias_row==0,"source keys bind normal and structural rows in serialized order");
    auto a=animation();RetailSsfAnimationFailure f;auto world=evaluate_retail_ssf_bound_world(a,*binding,*g.skin,0,f);
    check(world&&(*world)[1].translation==RetailRendererPoint3{4,5,5}&&(*world)[1].right==RetailRendererPoint3{.75f,.25f,0},"source parent quaternion and segment point literal result");
    check((*world)[2]==(*world)[0],"structural alias copies complete world matrix");
    auto palette=compose_retail_ssf_skin_palette(a,*binding,*g.skin,0,f);
    check(palette&&(*palette)[1].translation==RetailRendererPoint3{2.5f,4.5f,5},"SkinToBone times world literal palette result");
    auto invalid_keys=keys;invalid_keys.keys.push_back(0);check(!bind_retail_ssf_skin_rows(g,invalid_keys,policy,bf),"public interior zero key refused");
    invalid_keys=keys;invalid_keys.keys[1]=invalid_keys.keys[0];check(!bind_retail_ssf_skin_rows(g,invalid_keys,policy,bf),"ambiguous duplicate concrete key refused");
    check(!bind_retail_ssf_skin_rows(g,keys,RetailSsfSkinBindingPolicy::unbound_retail,bf),"unbound retail remap policy refused");
    auto bad_g=g;bad_g.hanim_nodes.pop_back();check(!bind_retail_ssf_skin_rows(bad_g,keys,policy,bf),"palette and source row count mismatch refused");
    bad_g=g;bad_g.hanim_hierarchy_flags=2;check(!bind_retail_ssf_skin_rows(bad_g,keys,policy,bf),"alternate source HAnim palette flag refused");
    bad_g=g;bad_g.hanim_hierarchy_flags.reset();check(!bind_retail_ssf_skin_rows(bad_g,keys,policy,bf),"missing source HAnim palette flags refused");
    auto bad_a=a;bad_a.tracks[0].target_model=1;check(!evaluate_retail_ssf_bound_world(bad_a,*binding,*g.skin,0,f),"unselected target model refused");
    bad_a=a;bad_a.tracks[0].node_id=999;check(!evaluate_retail_ssf_bound_world(bad_a,*binding,*g.skin,0,f),"unknown target slot refused");
    bad_a=a;bad_a.tracks.push_back(a.tracks.back());check(!evaluate_retail_ssf_bound_world(bad_a,*binding,*g.skin,0,f),"duplicate target channel refused");
    auto bad_binding=*binding;bad_binding.nodes[0].parent_row=1;check(!evaluate_retail_ssf_bound_world(a,bad_binding,*g.skin,0,f),"source parent cycle refused");
    bad_binding=*binding;bad_binding.nodes[2].alias_row=2;check(!evaluate_retail_ssf_bound_world(a,bad_binding,*g.skin,0,f),"source self alias cycle refused");
    bad_binding=*binding;bad_binding.nodes[2].alias_row=999;check(!evaluate_retail_ssf_bound_world(a,bad_binding,*g.skin,0,f),"source alias extent refused");
    bad_binding=*binding;bad_binding.nodes[1].parent_row=999;check(!evaluate_retail_ssf_bound_world(a,bad_binding,*g.skin,0,f),"source parent extent refused");
    bad_a=a;bad_a.tracks[0].keyframes[0].rotation[0]=1e30f;check(!evaluate_retail_ssf_bound_world(bad_a,*binding,*g.skin,0,f),"finite keys producing nonfinite basis refused");
    auto bad_skin=*g.skin;bad_skin.inv_bind_matrices[1].right.x=std::numeric_limits<float>::infinity();check(!compose_retail_ssf_skin_palette(a,*binding,bad_skin,0,f),"nonfinite composed palette refused");
    // Host stack usage must not depend on source hierarchy depth.
    RetailSsfSkinData deep_skin;deep_skin.bone_count=10000;deep_skin.inv_bind_matrices.assign(10000,identity());
    RetailSsfSkinBinding deep;deep.policy=policy;deep.nodes.resize(10000);
    for(std::size_t n=1;n<deep.nodes.size();++n)deep.nodes[n].parent_row=n-1;
    RetailSsfAnimationData rest;auto chain=evaluate_retail_ssf_bound_world(rest,deep,deep_skin,0,f);
    check(chain&&chain->size()==10000&&chain->back()==identity(),"deep source hierarchy uses bounded host work stack");
    std::printf("PASS retail MKA source binding %u checks\n",checks);return 0;
}catch(...){return 1;}
