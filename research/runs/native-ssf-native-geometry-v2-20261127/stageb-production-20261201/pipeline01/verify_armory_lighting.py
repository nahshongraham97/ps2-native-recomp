#!/usr/bin/env python3
"""Mechanical verification & falsification suite for Armory BACKGROUND unskinned lighting.
Derived strictly from SLUS_214.10 EE (0x3182b0, 0x31aad0, 0x1cfd00, 0x1cfe10, 0x1d2670)
and VU1 microprogram 0x5818D0 (and UV-matrix variant 0x57A960).
"""

import hashlib
import json
import math
import struct
from pathlib import Path

import sys

_WIN_ELF = Path(r"C:\Users\nahsh\mk port\Armageddon-backup\armageddon-reimplementation\private-inputs\SLUS_214.10.Mortal_Kombat_Armageddon\SLUS_214.10")
_WSL_ELF = Path("/mnt/c/Users/nahsh/mk port/Armageddon-backup/armageddon-reimplementation/private-inputs/SLUS_214.10.Mortal_Kombat_Armageddon/SLUS_214.10")
ELF_PATH = _WIN_ELF if _WIN_ELF.exists() else _WSL_ELF

_WIN_JSON = Path(r"D:/Codex/work/mkar-stageb-next-20261201/lighting01/armory_lighting_proof.json")
_WSL_JSON = Path("D:/Codex/work/mkar-stageb-next-20261201/lighting01/armory_lighting_proof.json")
OUT_JSON = _WIN_JSON if _WIN_JSON.parent.exists() else _WSL_JSON

# Exact IEEE-754 32-bit float constants recovered from SLUS_214.10
SCALE_TEX_RGB_AND_ALPHA = struct.unpack("<f", struct.pack("<I", 0x3B011B50))[0]  # 0.001970011740922928
SCALE_UNTEX_RGB = struct.unpack("<f", struct.pack("<I", 0x3B808081))[0]          # 0.003921568859368563 (1/255)
SURF_SCALE_255 = struct.unpack("<f", struct.pack("<I", 0x437F0001))[0]           # 255.00001525878906
INV_255_VU1 = struct.unpack("<f", struct.pack("<I", 0x3B808081))[0]              # 0.003921568859368563
INV_128_VU1 = struct.unpack("<f", struct.pack("<I", 0x3C000000))[0]              # 0.0078125 (1/128)
F_255 = struct.unpack("<f", struct.pack("<I", 0x437F0000))[0]                    # 255.0
CLAMP_128_1 = struct.unpack("<f", struct.pack("<I", 0x4300199A))[0]              # 128.10000610351562

def f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]

def compute_ee_inv_ltm_and_scales(ltm_3x3):
    """Matches 0x318588..0x31860c (RwMatrixInvert + row-2 normal_scale)."""
    # Invert 3x3 (for diagonal/general 3x3)
    a, b, c = ltm_3x3[0]
    d, e, f = ltm_3x3[1]
    g, h, i = ltm_3x3[2]
    det = a*(e*i - f*h) - b*(d*i - f*g) + c*(d*h - e*g)
    inv_ltm = [
        [(e*i - f*h)/det, (c*h - b*i)/det, (b*f - c*e)/det],
        [(f*g - d*i)/det, (a*i - c*g)/det, (c*d - a*f)/det],
        [(d*h - e*g)/det, (b*g - a*h)/det, (a*e - b*d)/det],
    ]
    # 0x3185c8..0x31860c: normal_scale = sqrt(inv_m20^2 + inv_m21^2 + inv_m22^2)
    m20, m21, m22 = inv_ltm[2]
    normal_scale = math.sqrt(m20*m20 + m21*m21 + m22*m22)
    inv_scale = (1.0 / normal_scale) if normal_scale > 0.0 else 0.0
    return inv_ltm, normal_scale, inv_scale

def armory_lit_vertex_model(
    *,
    vertex_normal_s8,      # (nx, ny, nz) in [-128, 127]
    vertex_rgba_u8,        # (vr, vg, vb, va) in [0, 255]
    mat_rgba_u8,           # (mr, mg, mb, ma) in [0, 255]
    textured: bool,
    surf_ambient: float,
    surf_diffuse: float,
    ambient_rgb,           # (ar, ag, ab) in [0, 1]
    dir0_rgb,              # (dr, dg, db) in [0, 1]
    dir0_world,            # (lx, ly, lz)
    ltm_3x3,               # 3x3 object-to-world matrix
    clamp_max: float = CLAMP_128_1,
    # Defect injection flags (must all be False for reference model)
    defect_wrong_normal_scale: bool = False,
    defect_reverse_light_dir: bool = False,
    defect_drop_ambient: bool = False,
    defect_corrupt_modulation: bool = False,
):
    inv_ltm, normal_scale, inv_scale = compute_ee_inv_ltm_and_scales(ltm_3x3)

    # EE 0x1cfd00: material color upload to 0x3fb
    rgb_scale = SCALE_UNTEX_RGB if defect_corrupt_modulation else (SCALE_TEX_RGB_AND_ALPHA if textured else SCALE_UNTEX_RGB)
    mat_rgb_norm = [c * rgb_scale for c in mat_rgba_u8[:3]]
    mat_a_norm = mat_rgba_u8[3] * SCALE_TEX_RGB_AND_ALPHA

    # VU1 0x00a0 uses I=255.0 for vf16 (ambient/directional mat color weight).
    # VU1 0x0180 reloads material into vf20, and 0x01A0 (MULi.xyzw vf20, vf20, I | LOI 255.0)
    # executes with the PRIOR I=2.0f (from 0x0190) due to VU1 1-cycle LOI latency!
    vf16 = [c * F_255 for c in mat_rgb_norm]
    vf20_rgb = [c * 2.0 for c in mat_rgb_norm]
    vf20_w = mat_a_norm * 2.0

    # EE 0x1cfe10 -> VU1 0x0120, 0x0140: surfaceProps * 255.000015 * (1/255)
    k_amb = (surf_diffuse if defect_corrupt_modulation else surf_ambient) * SURF_SCALE_255 * INV_255_VU1
    k_diff = (surf_ambient if defect_corrupt_modulation else surf_diffuse) * SURF_SCALE_255 * INV_255_VU1

    # VU1 0x00c8, 0x0160: vf13.xyz = ambient_rgb * vf16 * k_amb; vf13.w = 0
    if defect_drop_ambient:
        vf13 = [0.0, 0.0, 0.0, 0.0]
    else:
        vf13 = [ambient_rgb[i] * vf16[i] * k_amb for i in range(3)] + [0.0]

    # VU1 0x00d8, 0x0170: vf6.xyz = dir0_rgb * vf16 * k_diff; vf6.w = 0
    vf6 = [dir0_rgb[i] * vf16[i] * k_diff for i in range(3)] + [0.0]

    # VU1 0x00b8..0x00d0: vf17 = dir0_world * inv_ltm_3x3
    lx, ly, lz = dir0_world
    vf17 = [
        lx * inv_ltm[0][0] + ly * inv_ltm[1][0] + lz * inv_ltm[2][0],
        lx * inv_ltm[0][1] + ly * inv_ltm[1][1] + lz * inv_ltm[2][1],
        lx * inv_ltm[0][2] + ly * inv_ltm[1][2] + lz * inv_ltm[2][2],
    ]

    # VU1 0x00f8: MULw.xyz vf17, vf17, vf13 (1/128)
    n_scale = (1.0 / 127.0) if defect_wrong_normal_scale else INV_128_VU1
    if defect_wrong_normal_scale:
        # Wrongly apply inv_scale to directional light 0
        vf17 = [v * n_scale * inv_scale for v in vf17]
    else:
        vf17 = [v * n_scale for v in vf17]

    # VU1 0x0158: SUB.xyz vf9, vf0, vf17 (negate direction for N dot -L)
    vf9 = vf17 if defect_reverse_light_dir else [-v for v in vf17]

    # Inner loop 0x0fe0..0x10f0:
    # ITOF0 normal & vertex_rgba
    nx, ny, nz = [float(int(v)) for v in vertex_normal_s8]
    vr, vg, vb, va = [float(int(v)) for v in vertex_rgba_u8]

    # Dot product vf3.z = max(vf9.x*nx + vf9.y*ny + vf9.z*nz, 0.0)
    ndotl = max(vf9[0]*nx + vf9[1]*ny + vf9[2]*nz, 0.0)

    # MULA vf27, vf20; MADDAw vf13, vf0; MADDz vf26, vf6, vf3
    # Note: vertex color modulation uses vf20 (2.0 * uploaded), NOT vf16 (255.0 * uploaded)!
    r = vr * vf20_rgb[0] + vf13[0] + vf6[0] * ndotl
    g = vg * vf20_rgb[1] + vf13[1] + vf6[1] * ndotl
    b = vb * vf20_rgb[2] + vf13[2] + vf6[2] * ndotl
    a = va * vf20_w

    # MINIw.xyzw vf26, vf26, vf8 (clamp upper bound) -> FTOI0 (truncate to int32)
    out = [int(min(v, clamp_max)) for v in (r, g, b, a)]
    return out, {"ndotl": ndotl, "inv_scale": inv_scale, "normal_scale": normal_scale}

def run_tests():
    results = []

    # 1. Opposite light directions
    ltm_id = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    front, f_meta = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=0.0, surf_diffuse=1.0,
        ambient_rgb=(0.0, 0.0, 0.0), dir0_rgb=(1.0, 1.0, 1.0),
        dir0_world=(0.0, 0.0, -1.0), ltm_3x3=ltm_id,
    )
    back, b_meta = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=0.0, surf_diffuse=1.0,
        ambient_rgb=(0.0, 0.0, 0.0), dir0_rgb=(1.0, 1.0, 1.0),
        dir0_world=(0.0, 0.0, 1.0), ltm_3x3=ltm_id,
    )
    assert front[:3] == [127, 127, 127] and front[3] == 128, f"front={front}"
    assert back == [0, 0, 0, 128], f"back={back}"
    results.append({"test": "opposite_light_directions", "front": front, "back": back, "passed": True})

    # 2. Zero lighting (black vertex color, zero ambient & dir0 -> RGB=0, Alpha=128)
    zero_lit, _ = armory_lit_vertex_model(
        vertex_normal_s8=(0, 127, 0), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=1.0, surf_diffuse=1.0,
        ambient_rgb=(0.0, 0.0, 0.0), dir0_rgb=(0.0, 0.0, 0.0),
        dir0_world=(0.0, -1.0, 0.0), ltm_3x3=ltm_id,
    )
    assert zero_lit == [0, 0, 0, 128], f"zero_lit={zero_lit}"
    results.append({"test": "zero_lighting", "out": zero_lit, "passed": True})

    # 3. Nonuniform frame scale (2, 3, 5)
    ltm_nonunif = [[2.0, 0.0, 0.0], [0.0, 3.0, 0.0], [0.0, 0.0, 5.0]]
    nu_out, nu_meta = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=0.0, surf_diffuse=1.0,
        ambient_rgb=(0.0, 0.0, 0.0), dir0_rgb=(1.0, 1.0, 1.0),
        dir0_world=(0.0, 0.0, -1.0), ltm_3x3=ltm_nonunif,
    )
    assert abs(nu_meta["normal_scale"] - 0.2) < 1e-6 and abs(nu_meta["inv_scale"] - 5.0) < 1e-6
    assert nu_out[:3] == [25, 25, 25], f"nu_out={nu_out}"  # 127/128 * (1/5) * 128.1 = 25.4 -> 25
    results.append({"test": "nonuniform_frame_scale", "out": nu_out, "meta": nu_meta, "passed": True})

    # 4. Signed normal boundaries (-128, 0, 127)
    n_neg, _ = armory_lit_vertex_model(
        vertex_normal_s8=(-128, 0, 0), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=0.0, surf_diffuse=1.0,
        ambient_rgb=(0.0, 0.0, 0.0), dir0_rgb=(1.0, 1.0, 1.0),
        dir0_world=(1.0, 0.0, 0.0), ltm_3x3=ltm_id,
    )
    assert n_neg[:3] == [128, 128, 128], f"n_neg={n_neg}"
    results.append({"test": "signed_normal_boundaries", "n_neg128": n_neg, "passed": True})

    # 5. Material-color boundaries (textured vs untextured, clamp 128.1)
    untex, _ = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 128, 0, 255), textured=False,
        surf_ambient=1.0, surf_diffuse=1.0,
        ambient_rgb=(0.5, 0.5, 0.5), dir0_rgb=(1.0, 1.0, 1.0),
        dir0_world=(0.0, 0.0, -1.0), ltm_3x3=ltm_id,
        clamp_max=F_255,
    )
    assert untex == [255, 191, 0, 255], f"untex={untex}"
    results.append({"test": "material_color_boundaries", "untex": untex, "passed": True})

    # 5b. Non-zero vertex RGBA & 0x01A0 prior I=2.0f LOI-latency test
    vcol_out, _ = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(32, 0, 0, 64),
        mat_rgba_u8=(255, 255, 255, 128), textured=True,
        surf_ambient=0.0, surf_diffuse=0.0,
        ambient_rgb=(0.0, 0.0, 0.0), dir0_rgb=(0.0, 0.0, 0.0),
        dir0_world=(0.0, 0.0, -1.0), ltm_3x3=ltm_id,
    )
    assert vcol_out == [32, 0, 0, 32], f"vcol_out={vcol_out} (expected LOI I=2.0f, not 255.0f)"
    results.append({"test": "vertex_color_loi_latency_2_0f", "vcol_out": vcol_out, "passed": True})

    # 6. Planted defect rejections
    defects = {}
    ref_nu = nu_out
    bad_ns, _ = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=0.0, surf_diffuse=1.0,
        ambient_rgb=(0.0, 0.0, 0.0), dir0_rgb=(1.0, 1.0, 1.0),
        dir0_world=(0.0, 0.0, -1.0), ltm_3x3=ltm_nonunif,
        defect_wrong_normal_scale=True,
    )
    assert bad_ns != ref_nu
    defects["wrong_normal_scale"] = {"expected": ref_nu, "planted": bad_ns, "rejected": True}

    bad_dir, _ = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=0.0, surf_diffuse=1.0,
        ambient_rgb=(0.0, 0.0, 0.0), dir0_rgb=(1.0, 1.0, 1.0),
        dir0_world=(0.0, 0.0, -1.0), ltm_3x3=ltm_id,
        defect_reverse_light_dir=True,
    )
    assert bad_dir != front
    defects["reversed_light_direction"] = {"expected": front, "planted": bad_dir, "rejected": True}

    ref_amb, _ = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=1.0, surf_diffuse=0.0,
        ambient_rgb=(0.5, 0.25, 0.0), dir0_rgb=(0.0, 0.0, 0.0),
        dir0_world=(0.0, 0.0, -1.0), ltm_3x3=ltm_id,
    )
    bad_amb, _ = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=1.0, surf_diffuse=0.0,
        ambient_rgb=(0.5, 0.25, 0.0), dir0_rgb=(0.0, 0.0, 0.0),
        dir0_world=(0.0, 0.0, -1.0), ltm_3x3=ltm_id,
        defect_drop_ambient=True,
    )
    assert bad_amb != ref_amb
    defects["dropped_ambient"] = {"expected": ref_amb, "planted": bad_amb, "rejected": True}

    bad_mod, _ = armory_lit_vertex_model(
        vertex_normal_s8=(0, 0, 127), vertex_rgba_u8=(0, 0, 0, 255),
        mat_rgba_u8=(255, 255, 255, 255), textured=True,
        surf_ambient=1.0, surf_diffuse=0.0,
        ambient_rgb=(0.5, 0.5, 0.5), dir0_rgb=(0.0, 0.0, 0.0),
        dir0_world=(0.0, 0.0, -1.0), ltm_3x3=ltm_id,
        defect_corrupt_modulation=True,
    )
    assert bad_mod != ref_amb
    defects["corrupted_modulation"] = {"expected": ref_amb, "planted": bad_mod, "rejected": True}

    elf_sha = hashlib.sha256(ELF_PATH.read_bytes()).hexdigest()
    receipt = {
        "elf_sha256": elf_sha,
        "tests": results,
        "defect_rejections": defects,
    }
    OUT_JSON.write_text(json.dumps(receipt, indent=2))
    print(f"ALL {len(results)} TESTS PASSED, ALL {len(defects)} PLANTED DEFECTS REJECTED")
    print(f"Receipt written to {OUT_JSON}")

if __name__ == "__main__":
    run_tests()
