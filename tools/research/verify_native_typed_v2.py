"""Fail-closed structural, object-symbol, and differential receipt generator for strict Stage-B native_typed_v2."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

FORBIDDEN_STAGE_B_TOKENS = (
    "MemSpan",
    "gp_scalar_word<",
    "audited_gp_scalar",
    "ConstMemSpan",
    "buf_ld",
    "buf_st",
    "buf_lwl",
    "buf_swl",
    "frame.data()",
    "alignas(16) std::array<std::uint8_t",
    "0x10000000",
    "std::memcpy",
    "g_ram",
    "g_spr",
    "c.r[",
    "ld32(",
    "st32(",
)

ALLOWED_SESSION_UNDEFS = frozenset({
    "mka::retail::NativeRetailGameSession::record_word_64deb8(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::record_word_64e500(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::record_word_64e0dc(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64deb8_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_record_word_64e500_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_record_word_64e0dc_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::auxiliary_first(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::auxiliary_second(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::record_word_64e180(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::record_word_64e1f0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::record_word_64e290(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::record_word_64e2a0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::record_word_64eac0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::record_word_64eac4(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::scalar_mode(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_auxiliary_first_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_auxiliary_second_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_record_word_64e180_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_record_word_64e1f0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_record_word_64e290_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_record_word_64e2a0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_record_word_64eac0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_record_word_64eac4_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::store_scalar_mode_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::validate_current_thread(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::record_word_64deb0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64deb0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64deb4(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64deb4_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64dfa8(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64dfa8_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64dfac(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64dfac_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64dfcc(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64dfcc_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64dfd0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64dfd0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64dfd4(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64dfd4_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e09c(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e09c_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e0ac(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e0ac_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e0b4(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e0b4_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e0bc(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e0bc_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e0c4(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e0c4_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e0e0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e0e0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e148(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e148_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e1cc(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e1cc_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e1d0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e1d0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e1e8(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e1e8_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e2a4(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e2a4_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e2a8(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e2a8_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e2ac(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e2ac_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e6ac(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e6ac_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e784(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e784_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e788(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e788_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e78c(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e78c_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e790(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e790_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e7a0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e7a0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e7fc(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e7fc_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e85c(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e85c_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e860(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e860_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e874(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e874_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e878(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e878_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e904(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e904_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e908(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e908_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64e9cc(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64e9cc_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ea04(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ea04_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ea80(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ea80_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64eae0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64eae0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64eb34(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64eb34_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64eb54(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64eb54_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64eb70(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64eb70_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64eb7c(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64eb7c_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64eb80(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64eb80_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64eb84(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64eb84_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64eb88(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64eb88_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ecfc(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ecfc_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ed04(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ed04_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ed8c(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ed8c_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ed98(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ed98_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64edf4(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64edf4_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64edfc(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64edfc_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64eee4(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64eee4_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ef04(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ef04_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ef08(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ef08_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ef10(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ef10_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ef20(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ef20_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ef44(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ef44_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ef60(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ef60_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ef6c(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ef6c_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ef70(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ef70_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64ef84(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64ef84_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f080(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f080_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f094(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f094_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f098(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f098_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f0a8(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f0a8_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f140(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f140_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f218(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f218_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f270(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f270_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f3ac(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f3ac_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f3b0(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f3b0_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f3fc(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f3fc_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f400(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f400_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::record_word_64f408(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_record_word_64f408_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::fx_random_state_word(mka::retail::RetailGameSessionFailure&) const",
    "mka::retail::NativeRetailGameSession::store_fx_random_state_word_from_source(int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::random_low16_range_185c30(unsigned int, mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::random_next_26d4a0(mka::retail::RetailGameSessionFailure&)",
    "mka::retail::NativeRetailGameSession::random_seed_26d8e0(unsigned int, mka::retail::RetailGameSessionFailure&)",
})

REQUIRED_SOURCE_FILES = (
    "tools/research/verify_native_typed_v2.py",
    "recomp/native_typed_v2.hpp",
    "recomp/native_typed_v2.cpp",
    "recomp/native_typed_v2_main.cpp",
    "cmake/native_typed.cmake",
    "tests/test_native_typed_v2.cpp",
    "tests/test_native_typed_v2_e2.cpp",
    "tests/test_native_typed_v2_retail.cpp",
    "runtime/include/mka/retail_game_session.hpp",
    "runtime/include/mka/retail_scalar_values.hpp",
    "runtime/include/mka/retail_auxiliary_texture.hpp",
    "runtime/src/native/retail_auxiliary_texture.cpp",
    "runtime/src/native/retail_game_session.cpp",
)


def sha256_file(path: Path) -> str:
    """Return lowercase SHA-256 hex digest of an existing file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_roots() -> tuple[Path, Path]:
    """Locate fork and parent repository roots from this script path."""
    here = Path(__file__).resolve()
    for p in (here, *here.parents):
        if p.name == "ps2-native-recomp" and len(p.parents) >= 3 and (p.parents[2] / "research/inputs/SLUS_214.10").is_file():
            return p, p.parents[2]
        if p.name == "armageddon-reimplementation" and (p / "external/forks/ps2-native-recomp").is_dir():
            return p / "external/forks/ps2-native-recomp", p
    raise RuntimeError(f"Unable to locate fork/parent roots from {here}")


def find_ninja_v2_subdir(build_dir: Path) -> str:
    """Resolve the active content-keyed native-typed-v2 output subdirectory from build.ninja."""
    ninja = (build_dir / "build.ninja").read_text(encoding="utf-8", errors="ignore")
    dirs = sorted(set(re.findall(r"(native-typed-v2-[0-9a-f]{64})/native_typed_retail_v2\.cpp\b", ninja)))
    if len(dirs) != 1:
        raise AssertionError(f"Expected exactly 1 active native-typed-v2 directory in build.ninja, found {dirs}")
    return dirs[0]


def find_compiler_bin(cache_text: str, name: str) -> Path:
    """Locate a companion LLVM binary next to CMAKE_CXX_COMPILER."""
    match = re.search(r"^CMAKE_CXX_COMPILER:[^=\r\n]+=(.+)$", cache_text, re.M)
    if not match:
        raise AssertionError("CMAKE_CXX_COMPILER missing in CMakeCache.txt")
    cxx = Path(match.group(1).strip())
    tool = cxx.parent / name
    if not tool.is_file():
        raise AssertionError(f"Required LLVM toolchain binary missing: {tool}")
    return tool


def parse_stage_b_outputs(hpp_path: Path, cpp_path: Path, inc_path: Path) -> tuple[list[str], list[str], list[str]]:
    """Verify strict Stage-B zero-emulation invariants on generated C++ outputs and return ordered address lists."""
    hpp = hpp_path.read_text(encoding="utf-8")
    cpp = cpp_path.read_text(encoding="utf-8")
    inc = inc_path.read_text(encoding="utf-8")
    for text, label in ((hpp, "header"), (cpp, "implementation")):
        for token in FORBIDDEN_STAGE_B_TOKENS:
            if token in text:
                raise AssertionError(f"Forbidden Stage-B token {token!r} found in generated {label}")

    decls = sorted(set(re.findall(r"\bfn_([0-9a-f]{8})\(", hpp)))
    defs = sorted(set(re.findall(r"^[^\s/][^\n]*\bfn_([0-9a-f]{8})\(", cpp, re.M)))
    e2_addrs = sorted(set(re.findall(r"\{0x([0-9a-f]{8})u,\s*\"fn_[0-9a-f]{8}\"", inc)))
    if not decls or decls != defs:
        raise AssertionError(f"Generated v2 declaration/definition mismatch: {len(decls)} decls vs {len(defs)} defs")
    if not set(e2_addrs) <= set(decls):
        raise AssertionError("E2 dispatch table contains functions not declared in header")
    session_addrs = sorted(set(decls) - set(e2_addrs))
    return decls, e2_addrs, session_addrs


def audit_static_archive(llvm_nm: Path, archive_path: Path, expected_addrs: list[str]) -> dict:
    """Verify every credited fn_<addr> symbol is defined in libmka_native_typed_v2_retail.a with no unallowed undefs."""
    defined_out = subprocess.check_output(
        [str(llvm_nm), "--defined-only", "--demangle", str(archive_path)],
        text=True, encoding="utf-8", timeout=30,
    )
    defined_addrs = sorted(set(re.findall(r"\bfn_([0-9a-f]{8})\(", defined_out)))
    if defined_addrs != sorted(expected_addrs):
        missing = sorted(set(expected_addrs) - set(defined_addrs))
        extra = sorted(set(defined_addrs) - set(expected_addrs))
        raise AssertionError(f"Archive defined symbol mismatch: missing={missing[:5]}, extra={extra[:5]}")

    undef_out = subprocess.check_output(
        [str(llvm_nm), "--undefined-only", "--demangle", str(archive_path)],
        text=True, encoding="utf-8", timeout=30,
    )
    undefs = sorted({
        line.strip()[2:].strip()
        for line in undef_out.splitlines()
        if line.strip().startswith("U ")
    })
    disallowed = [sym for sym in undefs if sym not in ALLOWED_SESSION_UNDEFS]
    if disallowed:
        raise AssertionError(f"Disallowed undefined symbols in Stage-B archive: {disallowed}")
    return {
        "status": "PASS",
        "archive_sha256": sha256_file(archive_path),
        "defined_function_count": len(defined_addrs),
        "undefined_symbols": undefs,
        "disallowed_undefined_symbols": [],
    }


def run_check_exe(cmd: list[str], name: str) -> dict:
    """Run a compiled verification binary and capture exit status and tail."""
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    combined = (proc.stdout + proc.stderr).strip()
    lines = combined.splitlines()
    if proc.returncode != 0:
        raise AssertionError(f"{name} failed (exit {proc.returncode}): {combined[-1000:]}")
    return {
        "name": name,
        "status": "PASS",
        "exit_code": proc.returncode,
        "binary_sha256": sha256_file(Path(cmd[0])),
        "tail": lines[-5:],
    }


def audit_native_scalar_storage(fork_root: Path) -> dict:
    """Admit individual native fields; a whitelisted ABI must not hide indexed RAM."""
    header = (fork_root / "runtime/include/mka/retail_game_session.hpp").read_text()
    source = (fork_root / "runtime/src/native/retail_game_session.cpp").read_text()
    values = (fork_root / "runtime/include/mka/retail_scalar_values.hpp").read_text()
    for token in ("audited_gp_scalar", "gp_scalar_word<", "SourceAddress", "kAuditedGpScalarAddresses"):
        if token in header + source + values:
            raise AssertionError(f"Forbidden runtime scalar address/slot API: {token}")
    body = re.search(r"struct RetailScalarValues final \{(.*?)^\};", values, re.S | re.M)
    if not body:
        raise AssertionError("Missing typed scalar owner")
    fields = re.findall(r"std::int32_t (word_[0-9a-f]{6})\{\};", body.group(1))
    remainder = re.sub(r"std::int32_t word_[0-9a-f]{6}\{\};", "", body.group(1))
    if len(fields) != 71 or len(set(fields)) != len(fields) or remainder.strip():
        raise AssertionError("Scalar owner must contain71 independent signed32 fields, no indexed storage")
    compact = re.sub(r"\s+", "", source)
    for field in fields:
        suffix = field.removeprefix("word_")
        getter = f"NativeRetailGameSession::record_word_{suffix}(RetailGameSessionFailure&failure)constnoexcept{{if(!validate_current_thread(failure))return{{}};returnscalar_values_.{field};}}"
        setter = f"NativeRetailGameSession::store_record_word_{suffix}_from_source(std::int32_tvalue,RetailGameSessionFailure&failure)noexcept{{if(!validate_current_thread(failure))returnfalse;scalar_values_.{field}=value;returntrue;}}"
        if getter not in compact or setter not in compact:
            raise AssertionError(f"Native scalar must access its named field with thread admission: {field}")
    alias_getter = "NativeRetailGameSession::record_word_64e860(RetailGameSessionFailure&failure)constnoexcept{if(!validate_current_thread(failure))return{};returnstd::bit_cast<std::int32_t>(auxiliary_texture_.gate_word_);}"
    alias_setter = "NativeRetailGameSession::store_record_word_64e860_from_source(std::int32_tvalue,RetailGameSessionFailure&failure)noexcept{if(!validate_current_thread(failure))returnfalse;auxiliary_texture_.gate_word_=std::bit_cast<std::uint32_t>(value);returntrue;}"
    if alias_getter not in compact or alias_setter not in compact or "word_64e860" in values:
        raise AssertionError("Source64E860 must share the actual auxiliary-texture owner, no duplicate storage")
    return {"status": "PASS", "independent_fields": len(fields), "shared_existing_owners": 1, "runtime_slot_apis": 0}


def build_and_verify(build_dir: Path, write_receipts: bool) -> tuple[dict, dict]:
    """Verify compiled strict Stage-B outputs, run all three v2 executables, and build proof/receipt dicts."""
    fork_root, parent_root = resolve_roots()
    scalar_storage = audit_native_scalar_storage(fork_root)
    elf_path = parent_root / "research/inputs/SLUS_214.10"
    manifest_path = parent_root / "launchers/oracle_original_manifest.json"
    originals = json.loads(manifest_path.read_text(encoding="utf-8"))
    elf_sha = sha256_file(elf_path)
    expected_elf_sha = originals["games/mkarmageddon/disc/SLUS_214.10"]["sha256"]
    if elf_sha != expected_elf_sha:
        raise AssertionError(f"SLUS_214.10 SHA-256 mismatch: {elf_sha} != {expected_elf_sha}")

    v2_subdir = find_ninja_v2_subdir(build_dir)
    v2_dir = build_dir / v2_subdir
    hpp_path = v2_dir / "native_typed_retail_v2.hpp"
    cpp_path = v2_dir / "native_typed_retail_v2.cpp"
    inc_path = v2_dir / "e2_dispatch.inc"
    archive_path = build_dir / "libmka_native_typed_v2_retail.a"

    all_addrs, e2_addrs, session_addrs = parse_stage_b_outputs(hpp_path, cpp_path, inc_path)
    cache_text = (build_dir / "CMakeCache.txt").read_text(encoding="utf-8")
    llvm_nm = find_compiler_bin(cache_text, "llvm-nm.exe")
    archive_info = audit_static_archive(llvm_nm, archive_path, all_addrs)

    # Confirm all emitted addresses belong to the SLUS_214.10 retail ledger catalogue.
    with (fork_root / "research/ledger/functions.csv").open(encoding="utf-8", newline="") as f:
        catalogue = {r["address"].lower(): r for r in csv.DictReader(f) if r["module"] == "SLUS_214.10"}
    uncatalogued = [a for a in all_addrs if a not in catalogue]
    stubbed = [a for a in all_addrs if catalogue[a]["status"] == "out-of-scope-stubbed"]
    if uncatalogued or stubbed:
        raise AssertionError(f"Invalid Stage-B catalogue membership: uncatalogued={uncatalogued}, stubbed={stubbed}")

    unit_chk = run_check_exe([str(build_dir / "test_native_typed_v2.exe"), str(elf_path), elf_sha], "v2-unit")
    e2_chk = run_check_exe([str(build_dir / "test_native_typed_v2_e2.exe"), str(elf_path)], "v2-e2")
    retail_chk = run_check_exe([str(build_dir / "test_native_typed_v2_retail.exe")], "v2-retail")

    e2_summary = "\n".join(e2_chk["tail"])
    m = re.search(r"E2 Differential Summary:\s*total=(\d+)\s+passed=(\d+)\s+mismatches=(\d+)\s+timeouts=(\d+)\s+planted_defects=(\w+)", e2_summary)
    if not m:
        raise AssertionError(f"Missing E2 Differential Summary in output: {e2_summary}")
    total_e2, passed_e2, mismatches, timeouts = (int(m.group(i)) for i in (1, 2, 3, 4))
    if total_e2 != len(e2_addrs) or passed_e2 != total_e2 or mismatches != 0 or timeouts != 0 or m.group(5) != "REJECTED":
        raise AssertionError(f"E2 differential count/pass mismatch: {m.group(0)} vs {len(e2_addrs)} emitted")
    e2_chk.update(total=total_e2, passed=passed_e2, mismatches=mismatches, timeouts=timeouts, planted_defects=m.group(5))

    print(f"native scalar storage: {scalar_storage}")
    source_sha = {rel: sha256_file(fork_root / rel) for rel in REQUIRED_SOURCE_FILES}
    for name in ("native_typed_retail_v2.hpp", "native_typed_retail_v2.cpp", "e2_dispatch.inc"):
        source_sha[f"b/{v2_subdir}/{name}"] = sha256_file(v2_dir / name)

    functions = [
        {"module": "SLUS_214.10", "address": addr, "native_name": f"fn_{addr}"}
        for addr in all_addrs
    ]
    proof = {
        "schema": "native_typed_v2_stage_b_proof_v1",
        "status": "PASS",
        "elf_path": "research/inputs/SLUS_214.10",
        "elf_sha256": elf_sha,
        "v2_output_dir": f"b/{v2_subdir}",
        "outputs": {
            "native_typed_retail_v2.hpp": source_sha[f"b/{v2_subdir}/native_typed_retail_v2.hpp"],
            "native_typed_retail_v2.cpp": source_sha[f"b/{v2_subdir}/native_typed_retail_v2.cpp"],
            "e2_dispatch.inc": source_sha[f"b/{v2_subdir}/e2_dispatch.inc"],
        },
        "e2_functions": [f"fn_{a}" for a in e2_addrs],
        "session_functions": [f"fn_{a}" for a in session_addrs],
        "forbidden_tokens_checked": list(FORBIDDEN_STAGE_B_TOKENS),
        "functions": functions,
    }
    proof_bytes = (json.dumps(proof, indent=2) + "\n").encode("utf-8")
    proof_sha = hashlib.sha256(proof_bytes).hexdigest()

    receipt = {
        "schema": "native_typed_v2_stage_b_receipt_v1",
        "status": "PASS",
        "proof_sha256": proof_sha,
        "input_manifest_sha256": sha256_file(manifest_path),
        "elf_sha256": elf_sha,
        "functions": functions,
        "source_sha256": source_sha,
        "checks": [
            unit_chk,
            e2_chk,
            retail_chk,
            {"name": "native-object", **archive_info},
            {"name": "native-scalar-storage", **scalar_storage},
        ],
    }

    if write_receipts:
        out_dir = build_dir.parent / "verification"
        out_dir.mkdir(parents=True, exist_ok=True)
        proof_path = out_dir / "V2_STAGE_B_PROOF.json"
        receipt_path = out_dir / "V2_STAGE_B_RECEIPT.json"
        proof_path.write_bytes(proof_bytes)
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"Wrote {proof_path} (sha256={proof_sha})")
        print(f"Wrote {receipt_path} (sha256={sha256_file(receipt_path)})")
        print(f"Verified strict Stage-B native_typed_v2: {len(functions)} functions ({len(e2_addrs)} E2 + {len(session_addrs)} session)")
    return proof, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path, default=Path(r"D:\Codex\work\mkar-pivot-20261201\build"))
    parser.add_argument("--write-receipts", action="store_true")
    args = parser.parse_args()
    build_and_verify(args.build_dir.resolve(), args.write_receipts)


if __name__ == "__main__":
    main()
