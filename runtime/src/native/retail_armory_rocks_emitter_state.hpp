#pragma once
// Private ordinary native business state. Tests include this through their
// target's PRIVATE source include path; it is never a public state ingress.
#include "mka/retail_armory_rocks_motion.hpp"
#include "mka/retail_armory_rocks_render.hpp"
#include <array>
#include <vector>
namespace mka::retail {
struct RetailArmoryRocksInstanceState final {
 struct Batch {
  std::vector<RetailArmoryRockParticle> particles;
  std::vector<RetailArmoryRockRenderInstance> rendered;
  std::size_t active{};
 };
 std::array<Batch,6> primary;
 Batch secondary;
 std::array<RetailArmoryRockRenderBatch,6> publication;
 RetailArmoryRocksInstanceState(){
  for(auto& batch:primary){batch.particles.resize(7);batch.rendered.resize(7);}
  secondary.particles.resize(85);secondary.rendered.resize(85);
 }
};
} // namespace mka::retail
