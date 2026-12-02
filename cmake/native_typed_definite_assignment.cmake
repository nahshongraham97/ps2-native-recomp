# Prove that a reachable incoming-register dependency cannot become an invented
# field owner or an implicit zero. The offline production compiler is the client.
set(_typed_definite_fixture_dir "${CMAKE_CURRENT_BINARY_DIR}/native-typed-v2-definite-assignment")
add_custom_command(
    OUTPUT "${_typed_definite_fixture_dir}/joins.elf"
           "${_typed_definite_fixture_dir}/joins.sha256"
           "${_typed_definite_fixture_dir}/functions.txt"
           "${_typed_definite_fixture_dir}/FIXTURES.json"
    COMMAND "${Python3_EXECUTABLE}" -B
        "${CMAKE_CURRENT_SOURCE_DIR}/tests/native_typed_v2/make_definite_assignment_fixtures.py"
        "${_typed_definite_fixture_dir}"
    DEPENDS tests/native_typed_v2/make_definite_assignment_fixtures.py
    VERBATIM COMMENT "Constructing native definite-assignment ABI controls")
add_custom_target(mka_native_typed_v2_definite_assignment_inputs
    DEPENDS "${_typed_definite_fixture_dir}/joins.elf"
            "${_typed_definite_fixture_dir}/joins.sha256"
            "${_typed_definite_fixture_dir}/functions.txt")
add_executable(test_native_typed_v2_definite_assignment EXCLUDE_FROM_ALL
    tests/test_native_typed_v2_definite_assignment.cpp)
target_link_libraries(test_native_typed_v2_definite_assignment PRIVATE mka_native_typed_v2_compiler)
add_dependencies(test_native_typed_v2_definite_assignment mka_native_typed_v2_definite_assignment_inputs)
add_custom_target(check_native_typed_v2_definite_assignment
    COMMAND $<TARGET_FILE:test_native_typed_v2_definite_assignment>
        "${_typed_definite_fixture_dir}/joins.elf"
        "${_typed_definite_fixture_dir}/joins.sha256"
        "${_typed_definite_fixture_dir}/functions.txt"
    DEPENDS test_native_typed_v2_definite_assignment
    VERBATIM COMMENT "Checking incoming-register and stack-slot ABI dependencies")
add_dependencies(check_native_typed_v2_regression check_native_typed_v2_definite_assignment)

set(_typed_entry_dir "${_typed_definite_fixture_dir}/entry-runtime")
add_custom_command(
    OUTPUT "${_typed_entry_dir}/native_typed_retail_v2.hpp" "${_typed_entry_dir}/native_typed_retail_v2.cpp"
    COMMAND $<TARGET_FILE:test_native_typed_v2_definite_assignment>
        "${_typed_definite_fixture_dir}/joins.elf" "${_typed_definite_fixture_dir}/joins.sha256"
        "${_typed_definite_fixture_dir}/functions.txt" "${_typed_entry_dir}"
    DEPENDS test_native_typed_v2_definite_assignment
        "${_typed_definite_fixture_dir}/joins.elf" "${_typed_definite_fixture_dir}/joins.sha256"
        "${_typed_definite_fixture_dir}/functions.txt"
    VERBATIM COMMENT "Emitting typed native declared-entry controls")
add_executable(test_native_typed_v2_entry EXCLUDE_FROM_ALL tests/test_native_typed_v2_entry.cpp
    "${_typed_entry_dir}/native_typed_retail_v2.cpp")
target_include_directories(test_native_typed_v2_entry PRIVATE "${_typed_entry_dir}")
target_include_directories(test_native_typed_v2_entry SYSTEM PRIVATE runtime/include)
target_compile_features(test_native_typed_v2_entry PRIVATE cxx_std_20)
if(MSVC)
    target_compile_options(test_native_typed_v2_entry PRIVATE /W4 /WX)
else()
    target_compile_options(test_native_typed_v2_entry PRIVATE -Wall -Wextra -Werror)
endif()
add_custom_target(check_native_typed_v2_entry
    COMMAND $<TARGET_FILE:test_native_typed_v2_entry>
    DEPENDS test_native_typed_v2_entry VERBATIM)
add_dependencies(check_native_typed_v2_regression check_native_typed_v2_entry)
