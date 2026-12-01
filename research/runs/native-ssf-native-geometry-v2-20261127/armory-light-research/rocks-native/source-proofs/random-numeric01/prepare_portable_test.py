"""Derive immutable expected data only from frozen pre-candidate source outputs."""
from pathlib import Path
import hashlib,json,struct
R=Path(__file__).resolve().parent;P=Path(r'C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation')
def pin(p):p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,x):(R/n).write_text(json.dumps(x,indent=2)+'\n')
def main():
 freeze=json.loads((R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json').read_bytes());ref=json.loads((R/'REFERENCE_HOST_RESULT.json').read_bytes())
 assert pin(freeze['vector']['path'])==freeze['vector'];raw=Path(freeze['vector']['path']).read_bytes();assert len(raw)==13*65536*4
 old=P/'research/runs/native-retail-startup-20261120/connected-retail-entry-01/native-retail-random-12/reference-01/reference-vectors.tsv'
 assert pin(old)['sha256']=='4077398fe5d5a4917c97c58c4204f31f4a8a1579a44d25aa4be8a26aed951f94'
 case=[l.split('\t')for l in old.read_text().splitlines()[2:]if l.startswith('1\t')];assert case[0][1:]==['SEED','1','0','0','0']
 draws=[int(x[3])for x in case[1:4]];assert len(set(draws))==3 and all(x[1]=='NEXT'for x in case[1:4])
 rows=[]
 for i,p in enumerate(ref['pairs']):
  block=raw[i*65536*4:(i+1)*65536*4];assert len(block)==262144
  rows.append(dict(adapter=p['adapter'],amplitude_bits=p['amplitude_bits'],sha256=hashlib.sha256(block).hexdigest(),wrapper_first_bits=f'{struct.unpack_from("<I",block,(draws[0]&65535)*4)[0]:08X}'))
 examples=[]
 for a in ['3F19999A','3F000000','3DCCCCCD']:
  e=next(x for x in ref['examples']if x['amplitude_bits']==a);i=next(i for i,x in enumerate(rows)if x['adapter']==e['adapter']and x['amplitude_bits']==a)
  assert struct.unpack_from('<I',raw,(i*65536+e['u16'])*4)[0]==int(e['reference_bits'],16)
  examples.append(e)
 lines=[]
 for r in rows:
  kind='offset'if r['adapter']=='185B70'else'nonnegative'
  lines.append(f'    {{Adapter::{kind}, 0x{r["amplitude_bits"]}u, "{r["sha256"]}", 0x{r["wrapper_first_bits"]}u}},')
 gold=[]
 for e in examples:
  kind='offset'if e['adapter']=='185B70'else'nonnegative'
  gold.append(f'    {{Adapter::{kind}, 0x{e["amplitude_bits"]}u, {e["u16"]}u, 0x{e["reference_bits"]}u, 0x{e["host_bits"]}u}},')
 template=r'''#include "native_test_sha256.hpp"
#include "mka/retail_armory_rocks_random.hpp"

#include <array>
#include <bit>
#include <cfenv>
#include <cstdint>
#include <iostream>
#include <limits>
#include <optional>
#include <stdexcept>
#include <thread>

#pragma STDC FENV_ACCESS ON

// Retained-AOT-policy component, not physical EE or whole-game equivalence.
// Each SHA below hashes exactly65536 LE32 output words, ascending low16 input.
// Expected bytes were frozen BEFORE candidate authoring; raw vector SHA256:
// @VECTOR_SHA@
// Portable test has no AOT, CPU, FPU, original payload or private-data includes.
namespace {
using namespace mka::retail;
using Adapter = RetailArmoryRocksRandomAdapter;
using Error = RetailArmoryRocksRandomError;
constexpr auto policy = RetailArmoryRocksRandomPolicy::pinned_aot_finite;
static_assert(sizeof(float) == sizeof(std::uint32_t) &&
              std::numeric_limits<float>::is_iec559 &&
              std::numeric_limits<float>::digits == 24 &&
              std::numeric_limits<float>::max_exponent == 128 &&
              std::numeric_limits<float>::min_exponent == -125);
std::size_t checks = 0;
void require(bool condition, const char* message) {
    ++checks;
    if (!condition) throw std::runtime_error(message);
}
float from_bits(std::uint32_t value) { return std::bit_cast<float>(value); }
std::uint32_t bits(float value) { return std::bit_cast<std::uint32_t>(value); }

struct Pair {
    Adapter adapter;
    std::uint32_t amplitude;
    const char* sha256;
    std::uint32_t first_sample;
};
constexpr std::array<Pair, 13> pairs{{
@PAIRS@
}};
struct NearestDifference {
    Adapter adapter;
    std::uint32_t amplitude, word, reference, ordinary_nearest;
};
constexpr std::array<NearestDifference, 3> nearest_differences{{
@GOLDENS@
}};

void check_digests(std::uint32_t high_bits) {
    for (const auto& pair : pairs) {
        NativeTestSha256 digest;
        std::array<unsigned char, 4096> block{};
        std::size_t used = 0;
        for (std::uint32_t low = 0; low < 65536u; ++low) {
            RetailArmoryRocksRandomFailure failure;
            const auto value = map_retail_armory_rocks_random_word(
                pair.adapter, from_bits(pair.amplitude), high_bits | low,
                policy, failure);
            require(value && failure.kind == Error::none,
                    "admitted source random pair refused");
            const auto word = bits(*value);
            for (unsigned byte = 0; byte < 4; ++byte)
                block[used++] = static_cast<unsigned char>(word >> (byte * 8));
            if (used == block.size()) {
                digest.add(block.data(), used);
                used = 0;
            }
        }
        if (used != 0) digest.add(block.data(), used);
        require(digest.finish() == pair.sha256,
                "frozen independent random output SHA256 mismatch");
    }
}

void check_nearest_differences_and_zero() {
    for (const auto& item : nearest_differences) {
        RetailArmoryRocksRandomFailure failure;
        const auto value = map_retail_armory_rocks_random_word(
            item.adapter, from_bits(item.amplitude), item.word, policy, failure);
        require(value && failure.kind == Error::none &&
                bits(*value) == item.reference &&
                item.reference != item.ordinary_nearest,
                "retained policy differs from ordinary nearest golden");
    }
    for (const auto adapter : {Adapter::offset, Adapter::nonnegative})
        for (const auto amplitude : {0u, 0x80000000u})
            for (const auto word : {0u, 65535u, 0xA5A50000u, 0xFFFFFFFFu}) {
                RetailArmoryRocksRandomFailure failure;
                const auto value = map_retail_armory_rocks_random_word(
                    adapter, from_bits(amplitude), word, policy, failure);
                require(value && failure.kind == Error::none && bits(*value) == 0,
                        "signed-zero random mapping bits");
            }
}

// Independent existing integer-RNG fixture case1: fresh owner, SEED1, then NEXT.
// Frozen historical TSV SHA2564077398f...951f94 supplies these three raw words.
constexpr std::uint32_t first_raw = @RAW1@u;
constexpr std::uint32_t second_raw = @RAW2@u;
constexpr std::uint32_t third_raw = @RAW3@u;
static_assert(first_raw != second_raw && second_raw != third_raw &&
              first_raw != third_raw);
void seed_one(NativeRetailRandom& random) {
    RetailRandomFailure failure;
    require(random.seed(1u, failure) && failure.kind == RetailRandomError::none,
            "random control seed");
}
void require_next(NativeRetailRandom& random, std::uint32_t expected,
                  const char* message) {
    RetailRandomFailure failure;
    const auto value = random.next(failure);
    require(value && failure.kind == RetailRandomError::none && *value == expected,
            message);
}
void check_shared_sampling() {
    for (const auto& pair : pairs) {
        NativeRetailRandom random;
        seed_one(random);
        RetailArmoryRocksRandomFailure failure;
        const auto value = sample_retail_armory_rocks_random(
            random, pair.adapter, from_bits(pair.amplitude), policy, failure);
        require(value && failure.kind == Error::none &&
                bits(*value) == pair.first_sample,
                "shared first draw maps frozen reference word");
        require_next(random, second_raw, "sample consumes exactly one shared draw");
    }
    for (const auto adapter : {Adapter::offset, Adapter::nonnegative})
        for (const auto amplitude : {0u, 0x80000000u}) {
            NativeRetailRandom random;
            seed_one(random);
            RetailArmoryRocksRandomFailure failure;
            const auto value = sample_retail_armory_rocks_random(
                random, adapter, from_bits(amplitude), policy, failure);
            require(value && failure.kind == Error::none && bits(*value) == 0,
                    "zero sample retains source output bits");
            require_next(random, second_raw,
                         "signed-zero amplitude still consumes exactly one draw");
        }
}

void check_refusals() {
    struct Refusal {
        Adapter adapter;
        std::uint32_t amplitude;
        RetailArmoryRocksRandomPolicy selected_policy;
        Error error;
    };
    const std::array<Refusal, 9> cases{{
        {Adapter::offset, 0x7F800000u, policy, Error::invalid_value},
        {Adapter::offset, 0xFF800000u, policy, Error::invalid_value},
        {Adapter::offset, 0x7FC00001u, policy, Error::invalid_value},
        {Adapter::offset, 1u, policy, Error::invalid_value},
        {Adapter::offset, 0xBF800000u, policy, Error::negative_amplitude},
        {Adapter::offset, 0x3F800000u, policy, Error::unadmitted_amplitude},
        {Adapter::nonnegative, 0x41700000u, policy, Error::unadmitted_amplitude},
        {static_cast<Adapter>(99), 0u, policy, Error::invalid_adapter},
        {Adapter::offset, 0u, static_cast<RetailArmoryRocksRandomPolicy>(99),
         Error::unbound_policy},
    }};
    // These are native boundary refusals outside the admitted source domain,
    // not a claim that the original source adapter refused these arguments.
    for (const auto& item : cases) {
        NativeRetailRandom random;
        seed_one(random);
        RetailArmoryRocksRandomFailure failure;
        const auto value = sample_retail_armory_rocks_random(
            random, item.adapter, from_bits(item.amplitude),
            item.selected_policy, failure);
        require(!value && failure.kind == item.error,
                "named random parameter refusal");
        require_next(random, first_raw, "refused parameter consumes no entropy");
    }
    NativeRetailRandom random;
    seed_one(random);
    RetailArmoryRocksRandomFailure failure;
    std::optional<float> value;
    std::thread other([&] {
        value = sample_retail_armory_rocks_random(
            random, Adapter::offset, from_bits(0x3F000000u), policy, failure);
    });
    other.join();
    require(!value && failure.kind == Error::random &&
            failure.random.kind == RetailRandomError::wrong_thread,
            "shared random wrong-thread refusal");
    require_next(random, first_raw, "wrong thread consumes no entropy");
}
struct RestoreRounding {
    int saved{std::fegetround()};
    ~RestoreRounding() { if (saved != -1) std::fesetround(saved); }
};
} // namespace

int main() {
    std::cout << "NATIVE_ARMORY_ROCKS_RANDOM_READY\n" << std::flush;
    try {
        RestoreRounding restore;
        require(restore.saved != -1, "read host rounding mode");
        require(std::fesetround(FE_TONEAREST) == 0, "set nearest rounding mode");
        check_digests(0u);
        check_nearest_differences_and_zero();
        check_shared_sampling();
        check_refusals();
        require(std::fesetround(FE_DOWNWARD) == 0, "set downward rounding mode");
        // Same frozen digests, now with different host rounding and high bits.
        check_digests(0xA5A50000u);
        std::cout << "PASS retained-AOT random policy: 13 pairs x65536, "
                     "nearest/downward, controls; checks=" << checks << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "ARMORY_ROCKS_RANDOM_ASSERTION: " << error.what() << '\n';
        return 1;
    }
}
'''
 text=template.replace('@VECTOR_SHA@',freeze['vector']['sha256']).replace('@PAIRS@','\n'.join(lines)).replace('@GOLDENS@','\n'.join(gold))
 for i,n in enumerate(draws,1):text=text.replace(f'@RAW{i}@',f'0x{n:08X}')
 assert '@'not in text
 test=R/'proposal/tests/test_retail_armory_rocks_random.cpp';test.parent.mkdir(parents=True,exist_ok=True);test.write_text(text)
 save('PORTABLE_TEST_EXPECTATIONS.json',dict(status='EXPECTED_DATA_DERIVED_ONLY_FROM_FROZEN_REFERENCES_NOT_CANDIDATE',raw_vector=freeze['vector'],freeze_receipt=pin(R/'REFERENCE_FREEZE_BEFORE_CANDIDATE.json'),pair_streams=rows,explicit_reference_vs_ordinary_nearest=examples,integer_random_fixture=pin(old),fresh_seed=1,first_three_raw=draws,output_protocol='SHA256 of65536 LE32 float-bit outputs per pair, ascending low16 input.',test=pin(test),controller=pin(__file__),test_built=False,test_run=False))
 print(json.dumps(dict(test=pin(test),expectations=pin(R/'PORTABLE_TEST_EXPECTATIONS.json'),pairs=rows,first_three_raw=draws),indent=2))
if __name__=='__main__':main()
