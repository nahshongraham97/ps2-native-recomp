# The decoder/compiler below runs OFFLINE only. Generated native game objects
# link the real session owner and never link the compiler or guest runtime.
add_library(mka_native_typed_compiler STATIC EXCLUDE_FROM_ALL
    recomp/native_typed_ir.cpp recomp/native_typed_codegen.cpp
    recomp/native_closure_codegen.cpp recomp/r5900.cpp)
target_include_directories(mka_native_typed_compiler PUBLIC recomp)
target_compile_features(mka_native_typed_compiler PUBLIC cxx_std_20)
add_executable(native_typed_recomp EXCLUDE_FROM_ALL recomp/native_typed_main.cpp)
target_link_libraries(native_typed_recomp PRIVATE mka_native_typed_compiler)
add_executable(test_native_typed_codegen EXCLUDE_FROM_ALL tests/test_native_typed_codegen.cpp)
target_link_libraries(test_native_typed_codegen PRIVATE mka_native_typed_compiler)

set(MKA_NATIVE_TYPED_ELF "${CMAKE_CURRENT_SOURCE_DIR}/../../../research/inputs/SLUS_214.10"
    CACHE FILEPATH "Original ELF authenticated by the offline native typed compiler")
set(_typed_elf "${MKA_NATIVE_TYPED_ELF}")
set(_typed_inputs
    recomp/native_typed_ir.hpp recomp/native_typed_ir.cpp
    recomp/native_typed_codegen.hpp recomp/native_typed_codegen.cpp
    recomp/native_typed_main.cpp recomp/native_closure_codegen.hpp
    recomp/native_closure_codegen.cpp recomp/r5900.hpp recomp/r5900.cpp)
set(_typed_key_data "")
foreach(_typed_input IN LISTS _typed_inputs)
    file(SHA256 "${CMAKE_CURRENT_SOURCE_DIR}/${_typed_input}" _typed_hash)
    string(APPEND _typed_key_data "${_typed_input}:${_typed_hash}\n")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
        "${CMAKE_CURRENT_SOURCE_DIR}/${_typed_input}")
endforeach()
file(SHA256 "${_typed_elf}" _typed_elf_hash)
string(SHA256 _typed_key "${_typed_key_data}${_typed_elf_hash}")
set(_typed_dir "${CMAKE_CURRENT_BINARY_DIR}/native-typed-retail-${_typed_key}")
add_custom_target(mka_native_typed_authenticate
    BYPRODUCTS "${_typed_dir}/native_typed_retail.hpp" "${_typed_dir}/native_typed_retail.cpp"
    COMMAND $<TARGET_FILE:native_typed_recomp> "${_typed_elf}" "${_typed_dir}"
    DEPENDS native_typed_recomp "${_typed_elf}" ${_typed_inputs}
    VERBATIM COMMENT "AOT compile source-verified retail scalar functions to typed native C++")
set_source_files_properties("${_typed_dir}/native_typed_retail.cpp" PROPERTIES GENERATED TRUE)
add_library(mka_native_typed_retail STATIC EXCLUDE_FROM_ALL "${_typed_dir}/native_typed_retail.cpp")
add_dependencies(mka_native_typed_retail mka_native_typed_authenticate)
target_include_directories(mka_native_typed_retail PUBLIC "${_typed_dir}")
target_link_libraries(mka_native_typed_retail PUBLIC mka_native_retail_game_session)
if(TARGET mka_native_retail_startup)
    target_link_libraries(mka_native_retail_startup PUBLIC mka_native_typed_retail)
    add_dependencies(mka_native_retail_startup mka_native_typed_authenticate)
endif()
add_executable(test_native_typed_retail EXCLUDE_FROM_ALL tests/test_native_typed_retail.cpp)
target_link_libraries(test_native_typed_retail PRIVATE mka_native_typed_retail)

# Isolated typed CFG/provenance v2 compiler (strict Stage-B scalar stack lowering).
add_library(mka_native_typed_v2_compiler STATIC EXCLUDE_FROM_ALL
    recomp/native_typed_v2.cpp recomp/native_closure_codegen.cpp recomp/r5900.cpp
    recomp/snr2.cpp recomp/elf.cpp)
target_include_directories(mka_native_typed_v2_compiler PUBLIC recomp)
target_include_directories(mka_native_typed_v2_compiler PRIVATE runtime/include)
target_compile_features(mka_native_typed_v2_compiler PUBLIC cxx_std_20)
if(MSVC)
    target_compile_options(mka_native_typed_v2_compiler PRIVATE /W4 /WX)
else()
    target_compile_options(mka_native_typed_v2_compiler PRIVATE -Wall -Wextra -Werror)
endif()
add_executable(native_typed_v2_recomp EXCLUDE_FROM_ALL recomp/native_typed_v2_main.cpp)
target_link_libraries(native_typed_v2_recomp PRIVATE mka_native_typed_v2_compiler)
# Offline module-qualified analysis only; generated objects never link this compiler.
add_executable(native_typed_v2_overlay_recomp EXCLUDE_FROM_ALL
    recomp/native_typed_v2_overlay_main.cpp)
target_link_libraries(native_typed_v2_overlay_recomp PRIVATE mka_native_typed_v2_compiler)
add_executable(test_native_typed_v2 EXCLUDE_FROM_ALL tests/test_native_typed_v2.cpp)
target_link_libraries(test_native_typed_v2 PRIVATE mka_native_typed_v2_compiler)

set(_typed_v2_inputs
    recomp/native_typed_v2.hpp recomp/native_typed_v2.cpp
    recomp/native_typed_v2_main.cpp recomp/native_typed_v2_overlay_main.cpp
    recomp/native_source_boundary_contracts.hpp
    runtime/src/memory.cpp runtime/include/ps2/memory.hpp runtime/src/dmac.cpp
    recomp/snr2.hpp recomp/snr2.cpp recomp/elf.hpp recomp/elf.cpp
    runtime/include/ps2/os.hpp runtime/include/ps2/fpu.hpp runtime/include/ps2/mmi.hpp recomp/native_closure_codegen.hpp
    recomp/native_closure_codegen.cpp recomp/r5900.hpp recomp/r5900.cpp
    research/ledger/functions.csv)
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/native_typed_catalogue.cmake")
set(_typed_v2_key_data "")
foreach(_typed_v2_input IN LISTS _typed_v2_inputs)
    if(_typed_v2_input STREQUAL "research/ledger/functions.csv")
        mka_native_typed_catalogue_hash("${CMAKE_CURRENT_SOURCE_DIR}/${_typed_v2_input}" _typed_v2_hash)
    else()
        file(SHA256 "${CMAKE_CURRENT_SOURCE_DIR}/${_typed_v2_input}" _typed_v2_hash)
    endif()
    string(APPEND _typed_v2_key_data "${_typed_v2_input}:${_typed_v2_hash}\n")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
        "${CMAKE_CURRENT_SOURCE_DIR}/${_typed_v2_input}")
endforeach()
string(SHA256 _typed_v2_key "${_typed_v2_key_data}${_typed_elf_hash}")
set(_typed_v2_dir "${CMAKE_CURRENT_BINARY_DIR}/native-typed-v2-${_typed_v2_key}")
add_custom_command(
    OUTPUT "${_typed_v2_dir}/native_typed_retail_v2.hpp"
           "${_typed_v2_dir}/native_typed_retail_v2.cpp"
           "${_typed_v2_dir}/e2_dispatch.inc"
    COMMAND $<TARGET_FILE:native_typed_v2_recomp>
        "${_typed_elf}"
        "${CMAKE_CURRENT_SOURCE_DIR}/research/ledger/functions.csv"
        "${_typed_v2_dir}"
        "${_typed_elf_hash}"
        --strict-stage-b
        --with-session-gp
    DEPENDS native_typed_v2_recomp "${_typed_elf}" ${_typed_v2_inputs}
    VERBATIM COMMENT "AOT compile strict Stage-B scalar retail functions via native_typed_v2")
add_custom_target(mka_native_typed_v2_authenticate
    DEPENDS "${_typed_v2_dir}/native_typed_retail_v2.hpp"
            "${_typed_v2_dir}/native_typed_retail_v2.cpp"
            "${_typed_v2_dir}/e2_dispatch.inc")
set_source_files_properties("${_typed_v2_dir}/native_typed_retail_v2.cpp" PROPERTIES GENERATED TRUE)
add_library(mka_native_typed_v2_retail STATIC EXCLUDE_FROM_ALL "${_typed_v2_dir}/native_typed_retail_v2.cpp")
add_dependencies(mka_native_typed_v2_retail mka_native_typed_v2_authenticate)
target_include_directories(mka_native_typed_v2_retail PUBLIC "${_typed_v2_dir}")
target_include_directories(mka_native_typed_v2_retail SYSTEM PUBLIC runtime/include)
if(TARGET mka_native_retail_game_session)
    target_link_libraries(mka_native_typed_v2_retail PUBLIC mka_native_retail_game_session)
endif()
target_compile_features(mka_native_typed_v2_retail PUBLIC cxx_std_20)
if(TARGET mka_native_retail_startup)
    # Production startup/reset callers consume these proved typed functions.
    # The reference interpreter remains confined to the E2 test executable.
    target_link_libraries(mka_native_retail_startup PUBLIC mka_native_typed_v2_retail)
endif()
if(MSVC)
    target_compile_options(mka_native_typed_v2_retail PRIVATE /W4 /WX)
else()
    target_compile_options(mka_native_typed_v2_retail PRIVATE -Wall -Wextra -Werror)
endif()
add_executable(test_native_typed_v2_e2 EXCLUDE_FROM_ALL
    tests/test_native_typed_v2_e2.cpp recomp/r5900.cpp)
target_include_directories(test_native_typed_v2_e2 PRIVATE recomp runtime/include)
target_compile_definitions(test_native_typed_v2_e2 PRIVATE E2_NO_MEMSPAN=1)
target_link_libraries(test_native_typed_v2_e2 PRIVATE mka_native_typed_v2_retail)
if(TARGET mka_native_retail_game_session)
    add_executable(test_native_typed_v2_retail EXCLUDE_FROM_ALL
        tests/test_native_typed_v2_retail.cpp)
    target_link_libraries(test_native_typed_v2_retail PRIVATE mka_native_typed_v2_retail)
    if(TARGET mka_native_retail_startup)
        target_link_libraries(test_native_typed_v2_retail PRIVATE mka_native_retail_startup)
    endif()
endif()

add_executable(test_native_retail_task_registry EXCLUDE_FROM_ALL tests/test_retail_task_registry.cpp)
target_link_libraries(test_native_retail_task_registry PRIVATE mka_native_retail_task_registry)
add_executable(test_native_retail_task_execution EXCLUDE_FROM_ALL tests/test_retail_task_execution.cpp)
target_link_libraries(test_native_retail_task_execution PRIVATE mka_native_retail_task_registry)
if(TARGET mka_native_retail_startup)
    # The actual body and its Main publication now belong to the startup
    # archive. Retain this target name as a dependency interface for clients.
    add_library(mka_native_retail_initial_task INTERFACE)
    target_link_libraries(mka_native_retail_initial_task INTERFACE mka_native_retail_startup)
    add_executable(test_native_retail_initial_task EXCLUDE_FROM_ALL tests/test_retail_initial_task.cpp)
    target_link_libraries(test_native_retail_initial_task PRIVATE mka_native_retail_initial_task)
    # Deliberately has no fixture child definitions. It must remain unlinked
    # until every actual required native child effect exists.
    add_executable(test_native_retail_initial_task_missing_children EXCLUDE_FROM_ALL
        tests/test_retail_initial_task_missing_children.cpp)
    target_link_libraries(test_native_retail_initial_task_missing_children PRIVATE mka_native_retail_initial_task)
endif()
