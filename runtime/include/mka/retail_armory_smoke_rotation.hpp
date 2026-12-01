#pragma once
#include "mka/retail_armory_smoke_program.hpp"
namespace mka::retail {
struct RetailArmorySmokeRotation {float sine,cosine;};
// Fixed smoke angle domain0..source40C90FD9, normal-or-zero. Direct source
// 26DD20 phase fold and polynomial under the retained scalar/ACC convention.
// No host trigonometry, degree conversion, cache sentinel or identity fallback.
std::optional<RetailArmorySmokeRotation> evaluate_retail_armory_smoke_rotation(
 float angle,RetailArmorySmokeNumericPolicy,RetailArmorySmokeProgramFailure&) noexcept;
}
