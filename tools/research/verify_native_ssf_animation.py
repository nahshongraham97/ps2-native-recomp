"""Verify named native animation capabilities with immutable fixtures and source plants.

This driver never builds the canonical tree, searches a PAK for signatures, or
changes a fixture assertion. Supply an inspected focused-build receipt and an
explicit source-plant plan. Authentic retail skin binding remains a separate
claim whose absence cannot be repaired by passing constructed-data checks.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

SCHEMA = "mkar.native-ssf-animation.falsification.v2"
BUILD_SCHEMA = "mkar.native-ssf-animation.focused-build.v1"
PLAN_SCHEMA = "mkar.native-ssf-animation.source-plans.v1"
PAK_SHA256 = "ff51cdff04e6487460ef3c3a1db309a68ced43e4c4bfd084fa965cb41c8c227a"
REQUIRED = (
    "runtime/src/native/retail_ssf_animation.cpp",
    "runtime/include/mka/retail_ssf_animation.hpp",
    "tests/test_retail_ssf_animation.cpp",
)


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def pin(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": sha(path), "bytes": path.stat().st_size}


def save(path, value):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(value, indent=2) + "\n")


def d_path(path):
    path = Path(path).resolve()
    need(path.drive.upper() == "D:", "all task-controlled outputs must be on D: " + str(path))
    return path


def repo_file(root, relative):
    need(isinstance(relative, str), "repository path must be text")
    path = (root / relative).resolve()
    need(path.is_relative_to(root) and path.is_file(), "existing bounded repository source: " + relative)
    return path


def windows_argv(command):
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    shell.CommandLineToArgvW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
    shell.CommandLineToArgvW.restype = ctypes.POINTER(ctypes.c_wchar_p)
    count = ctypes.c_int()
    pointer = shell.CommandLineToArgvW(command, ctypes.byref(count))
    need(bool(pointer), "parse actual Windows recipe")
    try:
        return [pointer[index] for index in range(count.value)]
    finally:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.LocalFree.argtypes = [ctypes.c_void_p]
        kernel.LocalFree(pointer)


def dependency_paths(path, cwd):
    text = path.read_text().replace("\\\n", " ")
    need(": " in text, "actual make dependency target delimiter")
    words = re.findall(r"(?:\\.|[^\s])+", text.split(": ", 1)[1])
    return {(cwd / re.sub(r"\\([ #:$\\])", r"\1", word)).resolve() for word in words}


def checked_pin_map(value, name, root=None):
    need(isinstance(value, dict) and value, name + " must be a nonempty hash mapping")
    result = {}
    for name, digest in value.items():
        need(isinstance(name, str) and isinstance(digest, str) and
             re.fullmatch(r"[a-fA-F0-9]{64}", digest), "typed path/hash pin mapping")
        path = repo_file(root, name) if root else Path(name).resolve()
        need(path.is_file() and sha(path) == digest.lower(), "hash pin mismatch: " + str(path))
        need(str(path) not in result, "duplicate resolved pin path")
        result[str(path)] = digest.lower()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--build-receipt", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--original-volume", type=Path, required=True)
    parser.add_argument("--reference-vectors", type=Path,
                        help="Explicit already-pinned D: TSV for the scene-fog or particle-scalar target only")
    parser.add_argument("--plant-plan", type=Path, required=True)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    need(os.name == "nt", "actual Windows native recipes required")
    root = args.source_root.resolve()
    binary = d_path(args.build_dir)
    out = d_path(args.output)
    need(not out.exists() and not out.is_relative_to(binary), "fresh output separate from canonical D: build")
    receipt = json.loads(args.build_receipt.read_bytes())
    need(isinstance(receipt, dict) and receipt.get("schema") == BUILD_SCHEMA, "inspected focused-build receipt schema")
    need(receipt.get("exit_code") == 0 and receipt.get("source_changes") == [], "passing immutable focused build")
    need(Path(receipt["source_root"]).resolve() == root and Path(receipt["build_dir"]).resolve() == binary,
         "receipt source/build directory identity")
    source_pins = checked_pin_map(receipt.get("source_pins"), "source_pins", root)
    artifact_pins = checked_pin_map(receipt.get("artifact_pins"), "artifact_pins")
    locked = source_pins | artifact_pins
    reference_vectors = None
    if args.reference_vectors is not None:
        reference_vectors = d_path(args.reference_vectors)
        need(reference_vectors.is_file() and str(reference_vectors) in artifact_pins,
             "explicit reference TSV must exist on D: and join the locked artifact map")
    need(all(str(root / relative) in source_pins for relative in REQUIRED), "runtime/header/fixture source pins required")
    plan = json.loads(args.plant_plan.read_bytes())
    need(isinstance(plan, dict) and plan.get("schema") == PLAN_SCHEMA, "inspected explicit plant-plan schema")
    families = plan.get("families")
    plants = plan.get("plants")
    need(isinstance(families, dict) and families and isinstance(plants, list) and plants,
         "nonempty explicit fixture families and actual source plants")
    names = set()
    for name, family in families.items():
        need(isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9_]*", name), "safe family name")
        need(isinstance(family, dict), "typed fixture family")
        fixture = repo_file(root, family["fixture"])
        need(fixture.is_relative_to(root / "tests") and str(fixture) in source_pins,
             "fixture joins focused-build source pins")
        need(isinstance(family.get("argv"), list) and all(isinstance(x, str) for x in family["argv"]), "explicit fixture argv")
        need(all(isinstance(family.get(x), str) and family[x] for x in
                 ("target", "ready_marker", "positive_assertion")), "exact target and output markers")
        need(re.fullmatch(r"test_[A-Za-z0-9_]+", family["target"]), "bounded component target only")
        allowed = {
            "test_native_retail_auxiliary_texture": ("tests/test_retail_auxiliary_texture.cpp", [["{original_volume}", "{reference_vectors}"]]),
            "test_native_retail_particle_scene_scalar": ("tests/test_retail_particle_scene_scalar.cpp", [["{original_volume}", "{reference_vectors}"]]),
            "test_native_retail_scene_fog_reset": ("tests/test_retail_scene_fog_reset.cpp", [["{original_volume}", "{reference_vectors}"]]),
            "test_native_retail_first_scene_pipeline": ("tests/test_retail_first_scene_pipeline.cpp", [["{output}"]]),
            "test_native_retail_ssf_animation": ("tests/test_retail_ssf_animation.cpp", [["{original_volume}"], ["{original_volume}", "--unit-only"]]),
            "test_native_retail_ssf_native_geometry": ("tests/test_retail_ssf_native_geometry.cpp", [["{original_volume}", "{output}"], ["{original_volume}", "{output}", "--combined-only"], ["{original_volume}", "{output}", "--armory-lit-only"]]),
            "test_native_retail_mka_interpolation": ("tests/test_retail_mka_interpolation.cpp", [[]]),
            "test_native_retail_mka_binding": ("tests/test_retail_mka_binding.cpp", [[]]),
            "test_native_retail_mka_selectors": ("tests/test_retail_mka_selectors.cpp", [[]]),
            "test_native_retail_scene_lighting": ("tests/test_retail_scene_lighting.cpp", [["{original_volume}"]]),
            "test_native_retail_source_raster": ("tests/test_retail_source_raster.cpp", [[]]),
            "test_native_retail_light_producers_gpu": ("tests/test_retail_light_producers_gpu.cpp", [["{original_volume}", "{output}"]]),
            "test_native_retail_directional_light_frame": ("tests/test_retail_directional_light_frame.cpp", [[]]),
            "test_native_retail_renderer_world": ("tests/test_retail_renderer_world.cpp", [[]]),
            "test_native_retail_main_settings": ("tests/test_retail_main_settings.cpp", [[]]),
            "test_native_retail_task_registry": ("tests/test_retail_task_registry.cpp", [[]]),
            "test_native_retail_armory_rocks_random": ("tests/test_retail_armory_rocks_random.cpp", [[]]),
            'test_native_retail_armory_rocks_motion': ('tests/test_retail_armory_rocks_motion.cpp', [[]]),
            'test_native_retail_armory_rocks_transform': ('tests/test_retail_armory_rocks_transform.cpp', [[]]),
            'test_native_retail_armory_smoke_program': ('tests/test_retail_armory_smoke_program.cpp', [[]]),
            'test_native_retail_armory_smoke_rotation': ('tests/test_retail_armory_smoke_rotation.cpp', [[]]),
            'test_native_retail_armory_rocks_smoke': ('tests/test_retail_armory_rocks_smoke.cpp', [['{original_volume}']]),
            'test_native_retail_armory_rocks_gpu': ('tests/test_retail_armory_rocks_gpu.cpp', [['{original_volume}', '{output}']]),
            'test_native_retail_armory_rocks_emitter': ('tests/test_retail_armory_rocks_emitter.cpp', [['{original_volume}']]),
            'test_native_retail_armory_background_topology': ('tests/test_retail_armory_background_topology.cpp', [['{original_volume}']]),
        }
        need(family["target"] in allowed and family["fixture"] == allowed[family["target"]][0] and family["argv"] in allowed[family["target"]][1],
             "only inspected animation/GPU fixture argv; all generated fixture files receive D: output")
        if "--armory-lit-only" in family["argv"]:
            need((family["ready_marker"], family["positive_assertion"]) in {
                ("SSF_ARMORY_LIGHT_INPUT_READY", "SSF_ARMORY_LIT_GPU_PASS"),
                ("SSF_ARMORY_LIT_GPU_READY", "SSF_ARMORY_LIT_GPU_PASS"),
            }, "only inspected Armory lighting readiness/positive marker tuples")
        if family["target"] in {
                "test_native_retail_auxiliary_texture",
                "test_native_retail_particle_scene_scalar",
                "test_native_retail_scene_fog_reset",
                "test_native_retail_first_scene_pipeline",
                "test_native_retail_scene_lighting",
                "test_native_retail_source_raster",
                "test_native_retail_light_producers_gpu",
                "test_native_retail_directional_light_frame",
                "test_native_retail_renderer_world",
                "test_native_retail_main_settings",
                "test_native_retail_task_registry",
                "test_native_retail_armory_rocks_random",
                'test_native_retail_armory_rocks_motion',
                'test_native_retail_armory_rocks_transform',
                'test_native_retail_armory_smoke_program',
                'test_native_retail_armory_smoke_rotation',
                'test_native_retail_armory_rocks_smoke',
                'test_native_retail_armory_rocks_gpu',
                'test_native_retail_armory_rocks_emitter',
                'test_native_retail_armory_background_topology'}:
            expected_markers = {
                "test_native_retail_auxiliary_texture": ("NATIVE_AUXILIARY_TEXTURE_READY", "PASS_NATIVE_AUXILIARY_TEXTURE"),
                "test_native_retail_particle_scene_scalar": ("NATIVE_RETAIL_PARTICLE_SCALAR_READY", "PASS_NATIVE_RETAIL_PARTICLE_SCALAR"),
                "test_native_retail_scene_fog_reset": ("READY_SCENE_FOG_RESET", "PASS scene fog reset"),
                "test_native_retail_first_scene_pipeline": ("NATIVE_SCENE_FOG_GUARD_GPU_READY", "PASS: test_retail_first_scene_pipeline (headless, fail-closed, PS2 unswizzle, live GPU + teardown)"),
                "test_native_retail_scene_lighting": ("NATIVE_LIGHTING_ASSET_INPUT_READY", "PASS_NATIVE_SCENE_LIGHTING"),
                "test_native_retail_source_raster": ("SOURCE_RASTER_VECTOR_READY", "native_factory_vectors"),
                "test_native_retail_light_producers_gpu": ("SOURCE_LIGHT_PRODUCER_INPUT_READY", "PASS_NATIVE_RETAIL_LIGHT_PRODUCERS_GPU"),
                "test_native_retail_directional_light_frame": ("RETAIL_DIRECTIONAL_FRAME_READY", "RETAIL_DIRECTIONAL_FRAME_PASS"),
                "test_native_retail_renderer_world": ("SOURCE_SCENE_SUBMISSION_INPUT_READY", "PASS_NATIVE_SOURCE_SCENE_VALUES"),
                "test_native_retail_main_settings": ("SOURCE_SHARED_GAME_STEP_READY", "PASS_NATIVE_SHARED_SOURCE_STEP"),
                "test_native_retail_task_registry": ("SOURCE_ARMORY_TASK_BOUNDARY_READY", "PASS_NATIVE_ARMORY_TASK_BOUNDARY"),
                "test_native_retail_armory_rocks_random": ("NATIVE_ARMORY_ROCKS_RANDOM_READY", "PASS retained-AOT random policy"),
                'test_native_retail_armory_rocks_motion': ('NATIVE_ARMORY_ROCKS_MOTION_READY', 'PASS retained-AOT motion policy'),
                'test_native_retail_armory_rocks_transform': ('NATIVE_ARMORY_ROCKS_TRANSFORM_READY', 'PASS retained-AOT transform policy'),
                'test_native_retail_armory_smoke_program': ('NATIVE_ARMORY_SMOKE_PROGRAM_READY', 'PASS retained-AOT smoke program'),
                'test_native_retail_armory_smoke_rotation': ('NATIVE_ARMORY_SMOKE_ROTATION_READY', 'PASS retained-AOT smoke rotation'),
                'test_native_retail_armory_rocks_smoke': ('NATIVE_ARMORY_ROCK_SMOKE_OWNER_READY', 'PASS actual fixed Armory smoke resource'),
                'test_native_retail_armory_rocks_gpu': ('NATIVE_ARMORY_ROCK_EFFECTS_GPU_READY', 'PASS_NATIVE_ARMORY_ROCK_EFFECTS_GPU'),
                'test_native_retail_armory_rocks_emitter': ('NATIVE_ARMORY_ROCKS_EMITTER_READY', 'PASS actual Armory emitter component'),
                'test_native_retail_armory_background_topology': ('NATIVE_ARMORY_BACKGROUND_TOPOLOGY_READY', 'PASS_NATIVE_ARMORY_BACKGROUND_TOPOLOGY'),
            }
            need((family["ready_marker"], family["positive_assertion"]) == expected_markers[family["target"]],
                 "only inspected native light/raster marker tuples")
        fixture_text = fixture.read_text(encoding="utf-8")
        need(family["ready_marker"] in fixture_text and family["positive_assertion"] in fixture_text,
             "positive/readiness markers present in original immutable fixture")
    need((reference_vectors is not None) == any(
             family["target"] in {"test_native_retail_auxiliary_texture",
                                  "test_native_retail_scene_fog_reset",
                                  "test_native_retail_particle_scene_scalar"}
             for family in families.values()),
         "reference_vectors is required only by the exact inspected auxiliary-texture/scene-fog/particle-scalar target/argv tuples")
    for plant in plants:
        need(isinstance(plant, dict), "typed source plant")
        name = plant["name"]
        need(isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9_]*", name) and name not in names,
             "unique safe source-plant name")
        names.add(name)
        need(plant["family"] in families, "plant has explicit immutable fixture family")
        source = repo_file(root, plant["source"])
        need(source.is_relative_to(root / "runtime/src/native") and source.suffix == ".cpp" and str(source) in source_pins,
             "source plants must change pinned native runtime C++, never fixture code")
        need(isinstance(plant.get("before"), str) and plant["before"] and isinstance(plant.get("after"), str)
             and plant["before"] != plant["after"], "exact behavior-changing runtime edit")
        need(source.read_text(encoding="utf-8").count(plant["before"]) == 1, "unique original source plant site: " + name)
        need(plant.get("expected_exit") == 1 and isinstance(plant.get("expected_assertion"), str)
             and plant["expected_assertion"], "named fixture assertion and exact nonzero exit")
        fixture_text = repo_file(root, families[plant["family"]]["fixture"]).read_text(encoding="utf-8")
        need(plant["expected_assertion"] in fixture_text, "expected assertion exists in unmodified fixture")
    connected_targets = {"test_native_retail_armory_rocks_emitter",
                         "test_native_retail_armory_background_topology"}
    if "frozen_source_pins" in plan or any(
            family["target"] in connected_targets for family in families.values()):
        frozen = checked_pin_map(plan.get("frozen_source_pins"), "frozen_source_pins", root)
        expected = {str(repo_file(root, family["fixture"])) for family in families.values()}
        expected |= {str(repo_file(root, plant["source"])) for plant in plants}
        need(set(frozen) == expected, "connected plan pins exactly every fixture and planted runtime source")
        need(all(source_pins.get(path) == digest for path, digest in frozen.items()),
             "connected immutable plan pins join the passing focused build")
    original_volume = args.original_volume.resolve()
    pak = original_volume / "MKDA.PAK"
    need(pak.is_file() and sha(pak) == PAK_SHA256, "authenticated original PAK")
    if any(family["target"] in {"test_native_retail_scene_lighting", "test_native_retail_light_producers_gpu"}
           for family in families.values()):
        lighting_asset = original_volume / "armory.lit"
        need(lighting_asset.is_file() and
             sha(lighting_asset) == "c8365d1faed8cacd86ca0ee92f810e2bff348e65bc452af2ae958d259ae7cf0c",
             "authenticated unchanged native Armory lighting asset")
        need(str(lighting_asset) in artifact_pins, "native lighting asset joins immutable build/fixture pins")
    cache = (binary / "CMakeCache.txt").read_text()
    compiler = Path(re.search(r"^CMAKE_CXX_COMPILER:[^=]+=(.*)$", cache, re.M)[1]).resolve()
    ninja = Path(re.search(r"^CMAKE_MAKE_PROGRAM:[^=]+=(.*)$", cache, re.M)[1]).resolve()
    for required in (compiler, ninja, binary / "build.ninja", binary / "CMakeCache.txt"):
        need(str(required) in artifact_pins, "actual build tool/recipe receipt pin: " + str(required))
    out.mkdir(parents=True)
    for directory in ("temp", "cwd", "cache"):
        (out / directory).mkdir()
    env = {key: value for key, value in os.environ.items() if not key.startswith(("PS2_", "MKA_", "SDL_"))}
    env.update(TEMP=str(out / "temp"), TMP=str(out / "temp"), TMPDIR=str(out / "temp"),
               XDG_CACHE_HOME=str(out / "cache"), PYTHONDONTWRITEBYTECODE="1", SDL_AUDIODRIVER="dummy",
               CLANG_MODULE_CACHE_PATH=str(out / "cache"), MESA_SHADER_CACHE_DIR=str(out / "cache"),
               LLVM_PROFILE_FILE=str(out / "cache" / "profile_%p.profraw"),
               OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", GIT_OPTIONAL_LOCKS="0")
    env["PATH"] = str(out) + os.pathsep + str(binary) + os.pathsep + str(compiler.parent) + os.pathsep + env.get("PATH", "")
    dll = binary / "SDL2.dll"
    need(str(dll) in artifact_pins, "actual SDL runtime receipt pin")
    shutil.copyfile(dll, out / dll.name)
    shutil.copyfile(__file__, out / "DRIVER.py")
    commands = []

    def command(argv, log, cwd=binary):
        started = time.monotonic()
        try:
            process = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, capture_output=True,
                                     timeout=300, creationflags=subprocess.CREATE_NO_WINDOW)
            code, stdout, stderr, timed_out = process.returncode, process.stdout, process.stderr, False
        except subprocess.TimeoutExpired as error:
            code, stdout, stderr, timed_out = None, error.stdout or b"", error.stderr or b"", True
        log.write_bytes(stdout + stderr)
        row = {"argv": list(map(str, argv)), "cwd": str(cwd), "exit_code": code, "timed_out": timed_out,
               "seconds": time.monotonic() - started, "log": pin(log), "stdout": stdout.decode(errors="replace"),
               "stderr": stderr.decode(errors="replace")}
        commands.append(row)
        return row

    def passed(row):
        return row["exit_code"] == 0 and not row["timed_out"]

    result = command([ninja, "-C", binary, "-t", "compdb"], out / "compdb.log")
    need(passed(result), "read actual Ninja compdb")
    database = json.loads(result["stdout"])

    def recipe(source):
        found = [row for row in database if (binary / row["file"]).resolve() == source]
        need(len(found) == 1 and Path(found[0]["directory"]).resolve() == binary, "unique actual canonical recipe")
        row = found[0]
        argv = windows_argv(row["command"])
        need(Path(argv[0]).resolve() == compiler and "-c" in argv and not any(x.startswith("@") for x in argv),
             "actual compiler recipe without unpinned response files")
        canonical_object = (binary / row["output"]).resolve()
        need(str(canonical_object) in artifact_pins, "canonical object must join build receipt")
        dependencies = command([ninja, "-C", binary, "-t", "deps", row["output"]],
                               out / ("deps_" + str(len(commands)) + ".log"))
        need(passed(dependencies) and "(VALID)" in dependencies["stdout"].splitlines()[0], "canonical dependency closure valid")
        closure = [(binary / line.strip()).resolve() for line in dependencies["stdout"].splitlines()[1:]
                   if line.startswith("    ")]
        need(closure and all(str(path) in locked for path in closure), "entire canonical dependency closure joins build pins")
        return row, argv

    recipes = {}
    links = {}
    before = [pin(path) for path in sorted(locked)]
    need(all(locked[item["path"]] == item["sha256"] for item in before), "focused-build pins unchanged during recipe inspection")
    for name, family in families.items():
        fixture = repo_file(root, family["fixture"])
        recipes[str(fixture)] = recipe(fixture)
        target = family["target"] + ".exe"
        need(str(binary / target) in artifact_pins, "canonical target binary joins build receipt")
        result = command([ninja, "-C", binary, "-t", "commands", target], out / (name + "_link_recipe.log"))
        need(passed(result), "read actual target link recipe")
        matches = [line for line in result["stdout"].splitlines() if " -o " + target + " " in line]
        need(len(matches) == 1, "unique actual target link command")
        raw = matches[0]
        at = raw.replace("\\", "/").lower().index(str(compiler).replace("\\", "/").lower())
        begin = at - 1 if at and raw[at - 1] == '"' else at
        end = raw.find(" && ", at)
        need(end >= 0, "actual linker shell boundary")
        link = windows_argv(raw[begin:end])
        need(Path(link[0]).resolve() == compiler and not any("allow-multiple-definition" in x or x.startswith("@") for x in link),
             "actual link without duplicate-definition allowance or unpinned response files")
        for item in link[1:]:
            if not item.startswith("-") and Path(item).suffix.lower() in (".a", ".obj", ".o", ".dll"):
                need(str((binary / item).resolve()) in artifact_pins, "all actual link inputs join build receipt: " + item)
        links[name] = link
    for plant in plants:
        source = repo_file(root, plant["source"])
        if str(source) not in recipes:
            recipes[str(source)] = recipe(source)
    save(out / "PLAN.json", {"schema": SCHEMA, "build_receipt": pin(args.build_receipt), "plant_plan": pin(args.plant_plan),
         "source_pins": before, "families": families, "plants": plants, "oracle_runs": 0, "native_credit_added": 0,
         "authentic_retail_binding": plan.get("authentic_retail_binding", "OPEN"),
         "fixture_mutations": 0, "build_dir": str(binary), "source_root": str(root), "sequential_compilers": True,
         "reference_vectors": pin(reference_vectors) if reference_vectors is not None else None})
    if args.preflight_only:
        save(out / "RESULT.json", {"schema": SCHEMA, "status": "PREFLIGHT_ONLY_NO_COMPILE_OR_TEST", "commands": commands})
        print("PREFLIGHT_ONLY_NO_COMPILE_OR_TEST")
        return 0

    def compile_copy(original, clone, obj, log):
        _, actual = recipes[str(original)]
        argv = list(actual)
        for option, destination in (("-o", obj), ("-MF", obj.with_suffix(".d")), ("-MT", obj)):
            need(argv.count(option) == 1, "unique actual output/dependency option")
            argv[argv.index(option) + 1] = str(destination)
        argv[argv.index("-c") + 1] = str(clone)
        argv += ["-iquote", str(original.parent)]
        return command(argv, log)

    fixtures = {}
    for name, family in families.items():
        directory = out / ("fixture_" + name)
        directory.mkdir()
        original = repo_file(root, family["fixture"])
        clone, obj = directory / original.name, directory / "fixture.obj"
        shutil.copyfile(original, clone)
        need(sha(clone) == sha(original), "fixture clone byte-identical, assertions unchanged")
        built = compile_copy(original, clone, obj, directory / "compile.log")
        need(passed(built), "fixture must compile; compiler failure never counts as rejected source plant")
        fixtures[name] = (clone, obj, built)
    cases = [{"name": "positive_" + name, "family": name} for name in families] + plants
    rows = []
    for case in cases:
        # No mutation is compiled or executed until ALL byte-identical positive
        # fixture clones have passed their exact runtime/marker assertions.
        if "source" in case and (len(rows) < len(families) or any(
                row["status"] != "PASS_EXPECTED_ASSERTION" for row in rows[:len(families)])):
            changes = [path for path, digest in locked.items()
                       if not Path(path).is_file() or sha(path) != digest]
            save(out / "RESULT.json", {"schema": SCHEMA,
                 "status": "BLOCKED_POSITIVE_FIXTURE_FAILURE_NO_SOURCE_PLANTS",
                 "cases": rows, "positive_count": len(families),
                 "planned_source_plant_count": len(plants), "source_plant_count": 0,
                 "source_changes": changes, "commands": commands,
                 "fixture_mutations": 0, "oracle_runs": 0, "native_credit_added": 0})
            print("BLOCKED_POSITIVE_FIXTURE_FAILURE_NO_SOURCE_PLANTS", flush=True)
            return 1
        name, family_name = case["name"], case["family"]
        family = families[family_name]
        directory = out / name
        directory.mkdir()
        fixture_clone, fixture_obj, fixture_build = fixtures[family_name]
        builds = [fixture_build]
        paths = [fixture_clone, fixture_obj, fixture_obj.with_suffix(".d")]
        mutation = None
        plant_obj = None
        if "source" in case:
            source = repo_file(root, case["source"])
            clone = directory / source.name
            with clone.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(source.read_text(encoding="utf-8").replace(case["before"], case["after"], 1))
            plant_obj = directory / "plant.obj"
            builds.append(compile_copy(source, clone, plant_obj, directory / "compile.log"))
            mutation = {"source": pin(source), "clone": pin(clone), "before": case["before"], "after": case["after"]}
            if passed(builds[-1]):
                paths += [clone, plant_obj, plant_obj.with_suffix(".d")]
        artifacts_prelink = [pin(path) for path in paths]
        closure = set()
        for path in paths:
            if path.suffix == ".d":
                closure |= dependency_paths(path, binary)
        private_sources = {fixture_clone.resolve()} | ({clone.resolve()} if mutation else set())
        closure_pins = []
        for dependency in sorted(closure):
            actual = pin(dependency)
            need(dependency in private_sources or locked.get(str(dependency)) == actual["sha256"],
                 "actual compiled dependency joins original build/recorded source clone")
            closure_pins.append(actual)
        argv = list(links[family_name])
        original_obj = recipes[str(repo_file(root, family["fixture"]))][0]["output"]
        need(argv.count(original_obj) == 1, "canonical fixture object appears once in actual link")
        index = argv.index(original_obj)
        argv[index] = str(fixture_obj)
        if plant_obj is not None:
            argv.insert(index + 1, str(plant_obj))
        exe = directory / (name + ".exe")
        argv[argv.index("-o") + 1] = str(exe)
        for index, item in enumerate(argv):
            if item.startswith("-Wl,--out-implib,"):
                argv[index] = "-Wl,--out-implib," + str(directory / "isolated.dll.a")
        if all(map(passed, builds)):
            builds.append(command(argv, directory / "link.log"))
        built = len(builds) == (3 if mutation else 2) and all(map(passed, builds))
        binary_before = pin(exe) if built else None
        run = None
        if built:
            substitutions = {"original_volume": str(original_volume), "output": str(directory / "fixtures")}
            if reference_vectors is not None:
                need(sha(reference_vectors) == artifact_pins[str(reference_vectors)],
                     "locked original reference TSV unchanged before fixture execution")
                substitutions["reference_vectors"] = str(reference_vectors)
            run = command([exe, *[argument.format(**substitutions) for argument in family["argv"]]],
                          directory / "run.log", out / "cwd")
        artifacts_postrun = [pin(path) for path in paths]
        expected_exit = case.get("expected_exit", 0)
        assertion = case.get("expected_assertion", family["positive_assertion"])
        okay = bool(built and run and not run["timed_out"] and run["exit_code"] == expected_exit and
                    family["ready_marker"] in run["stdout"] and
                    assertion in (run["stderr"] if mutation else run["stdout"]) and
                    artifacts_prelink == artifacts_postrun and binary_before == pin(exe))
        row = {"schema": SCHEMA, "name": name, "status": "PASS_EXPECTED_ASSERTION" if okay else "FAIL_PRESERVED",
               "source_mutation": mutation, "build": builds, "run": run, "expected_exit": expected_exit,
               "required_assertion": assertion, "required_ready_marker": family["ready_marker"],
               "fixture_source": pin(fixture_clone), "fixture_object": pin(fixture_obj),
               "artifacts_before_link": artifacts_prelink, "artifacts_after_run": artifacts_postrun,
               "binary_before_run": binary_before, "binary_after_run": pin(exe) if exe.exists() else None,
               "actual_dependency_closure": closure_pins}
        rows.append(row)
        save(directory / "RESULT.json", row)
        print(name, row["status"], flush=True)
    changes = [path for path, digest in locked.items() if not Path(path).is_file() or sha(path) != digest]
    okay = all(row["status"] == "PASS_EXPECTED_ASSERTION" for row in rows) and not changes
    save(out / "RESULT.json", {"schema": SCHEMA, "status": "PASS_NAMED_NATIVE_CAPABILITIES_ONLY" if okay else "FAIL_PRESERVED",
         "cases": rows, "positive_count": len(families), "source_plant_count": len(plants), "source_changes": changes,
         "source_pins": before, "commands": commands, "fixture_mutations": 0, "oracle_runs": 0, "native_credit_added": 0,
         "authentic_retail_binding": plan.get("authentic_retail_binding", "OPEN"),
         "scope": "Named source capabilities only; constructed fixtures cannot establish retail clip-to-skin binding or whole-game acceptance."})
    return 0 if okay else 1


if __name__ == "__main__":
    raise SystemExit(main())
