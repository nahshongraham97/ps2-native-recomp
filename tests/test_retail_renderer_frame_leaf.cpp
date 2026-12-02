// Reuse the existing real Session/Core0403 fixture and its refusing-only
// callbacks. This target links the normal production archive, with no friend
// seam, trace instrumentation, replacement Frame method, or success prefix.
#define main retained_frame_fixture_regression_main
#include "test_retail_renderer_frames.cpp"
#undef main

static_assert(std::is_nothrow_copy_constructible_v<NativeRetailRendererFrameHandle>);

int main(int argc,char** argv)try{
 check(argc==2,"CPU-only content root required");const std::filesystem::path root(argv[1]);unsigned groups{};
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;auto frame=create(owner);
  auto returned=owner->mark_dirty_with_identity(frame,f);
  check(returned&&returned->same_identity(frame),"normal production API returns selected identity");
  auto state=owner->observe(frame,f);check(state&&state->private_flags==15,"self-root ordered flag alias");queue(owner,{frame});
  check(owner->mark_dirty(frame,f),"normal bool convenience wrapper invokes typed production API");
  check(owner->destroy_leaf(frame,f),"normal production frame release");++groups;
  renderer_required::destroy_core_plugin_0403(*x.core());
 }
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;auto parent=create(owner),child=create(owner),neighbor=create(owner);
  check(owner->add_child(parent,child,f),"actual parent/root construction");
  auto returned=owner->mark_dirty_with_identity(child,f);check(returned&&returned->same_identity(child)&&!returned->same_identity(parent),"nonself-root API returns selected child, not root");
  auto p=owner->observe(parent,f),c=owner->observe(child,f);check(p&&c&&(p->private_flags&3)==3&&(c->private_flags&12)==12,"actual parent/root flags");
  check(owner->mark_dirty(neighbor,f),"actual dirty neighbor");queue(owner,{neighbor,parent});
  returned=owner->mark_dirty_with_identity(child,f);check(returned&&returned->same_identity(child),"already-dirty root preserves selected identity");queue(owner,{neighbor,parent});
  check(owner->destroy_root_hierarchy(parent,f)&&owner->destroy_leaf(neighbor,f),"actual hierarchy and neighbor release");++groups;
  renderer_required::destroy_core_plugin_0403(*x.core());
 }
 {
  Fixture x(root),y(root);auto a=x.module(),b=y.module();RetailRendererFrameFailure f;auto foreign=create(b);
  check(!a->mark_dirty_with_identity(foreign,f)&&f.kind==RetailRendererFrameError::foreign_owner,"foreign owner named refusal");
  check(b->observe(foreign,f)->private_flags==0,"foreign record untouched");queue(a,{});queue(b,{});
  check(b->destroy_leaf(foreign,f),"foreign frame cleanup");++groups;
  renderer_required::destroy_core_plugin_0403(*x.core());renderer_required::destroy_core_plugin_0403(*y.core());
 }
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;auto frame=create(owner);bool refused{};
  std::thread other([&]{RetailRendererFrameFailure q;auto returned=owner->mark_dirty_with_identity(frame,q);refused=!returned&&q.kind==RetailRendererFrameError::wrong_thread;});other.join();
  check(refused&&owner->observe(frame,f)->private_flags==0,"foreign thread refused before field effects");queue(owner,{});
  check(owner->destroy_leaf(frame,f),"thread case cleanup");++groups;renderer_required::destroy_core_plugin_0403(*x.core());
 }
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;auto frame=create(owner);check(owner->destroy_leaf(frame,f),"retire actual frame");
  check(!owner->mark_dirty_with_identity(frame,f)&&f.kind==RetailRendererFrameError::retired_frame,"retired frame named refusal");++groups;renderer_required::destroy_core_plugin_0403(*x.core());
 }
 {
  std::shared_ptr<NativeRetailRendererFrames> retained;NativeRetailRendererFrameHandle frame;std::weak_ptr<NativeRetailGameSession> session;
  {Fixture x(root);retained=x.module();frame=create(retained);session=x.startup.game_session;}
  RetailRendererFrameFailure f;check(session.expired()&&!retained->mark_dirty_with_identity(frame,f)&&f.kind==RetailRendererFrameError::retired,"expired Session revokes retained resource");++groups;
 }
 {
  Fixture x(root);auto owner=x.module();RetailRendererFrameFailure f;
  check(!owner->mark_dirty_with_identity({},f)&&f.kind==RetailRendererFrameError::invalid_handle,"empty handle named refusal");++groups;renderer_required::destroy_core_plugin_0403(*x.core());
 }
 std::printf("PASS_NATIVE_FRAME_LEAF_PRODUCTION groups=%u; actual archive/public typed API/bool wrapper,normal,nonself-root,neighbor,flagalias,foreignowner,thread,retiredframe,Session,empty; capture trace and native admission separate\n",groups);return 0;
}catch(const std::exception& error){fail_after=-1;std::fprintf(stderr,"FAIL_NATIVE_FRAME_LEAF_PRODUCTION %s\n",error.what());return 1;}
