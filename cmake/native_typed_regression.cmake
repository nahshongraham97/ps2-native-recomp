# Constructed regressions exercise the production offline lowering library.
# Runtime tests link emitted typed C++ only, with no compiler/reference engine.
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(_typed_regression_inputs
    tests/native_typed_v2/make_constructed_fixtures.py
    tests/native_typed_v2/emit_alias_cases.cpp
    tests/native_typed_v2/emit_branch_cases.cpp
    tests/test_native_typed_v2_alias.cpp tests/test_native_typed_v2_branch.cpp
    tests/test_native_typed_v2_field_lifetime.cpp
    tests/test_native_typed_v2_source_roles.cpp)
set(_typed_regression_key_data "${_typed_v2_key_data}")
foreach(_typed_regression_input IN LISTS _typed_regression_inputs)
    file(SHA256 "${CMAKE_CURRENT_SOURCE_DIR}/${_typed_regression_input}" _typed_regression_hash)
    string(APPEND _typed_regression_key_data "${_typed_regression_input}:${_typed_regression_hash}\n")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
        "${CMAKE_CURRENT_SOURCE_DIR}/${_typed_regression_input}")
endforeach()
string(SHA256 _typed_regression_key "${_typed_regression_key_data}")
set(_typed_regression_dir "${CMAKE_CURRENT_BINARY_DIR}/native-typed-v2-regression-${_typed_regression_key}")
set(_typed_fixture "${_typed_regression_dir}/constructed.elf")
set(_typed_fixture_hash "${_typed_regression_dir}/constructed.sha256")
set(_typed_fixture_entries "${_typed_regression_dir}/functions.txt")
add_custom_command(
    OUTPUT "${_typed_fixture}" "${_typed_fixture_hash}" "${_typed_fixture_entries}"
           "${_typed_regression_dir}/fixture_receipt.json"
    COMMAND "${Python3_EXECUTABLE}" -B
        "${CMAKE_CURRENT_SOURCE_DIR}/tests/native_typed_v2/make_constructed_fixtures.py"
        --out "${_typed_regression_dir}"
    DEPENDS tests/native_typed_v2/make_constructed_fixtures.py
    VERBATIM COMMENT "Constructing typed native lowering regression inputs")
foreach(_typed_family IN ITEMS alias branch)
    add_executable(emit_native_typed_v2_${_typed_family}_cases EXCLUDE_FROM_ALL
        tests/native_typed_v2/emit_${_typed_family}_cases.cpp)
    target_link_libraries(emit_native_typed_v2_${_typed_family}_cases PRIVATE mka_native_typed_v2_compiler)
    set(_typed_family_dir "${_typed_regression_dir}/${_typed_family}")
    add_custom_command(
        OUTPUT "${_typed_family_dir}/native_typed_retail_v2.hpp"
               "${_typed_family_dir}/native_typed_retail_v2.cpp"
        COMMAND $<TARGET_FILE:emit_native_typed_v2_${_typed_family}_cases>
            "${_typed_fixture}" "${_typed_fixture_hash}" "${_typed_fixture_entries}" "${_typed_family_dir}"
        DEPENDS emit_native_typed_v2_${_typed_family}_cases
            "${_typed_fixture}" "${_typed_fixture_hash}" "${_typed_fixture_entries}"
        VERBATIM COMMENT "Emitting ${_typed_family} cases with the production native compiler")
    add_executable(test_native_typed_v2_${_typed_family} EXCLUDE_FROM_ALL
        tests/test_native_typed_v2_${_typed_family}.cpp
        "${_typed_family_dir}/native_typed_retail_v2.cpp")
    target_include_directories(test_native_typed_v2_${_typed_family} PRIVATE "${_typed_family_dir}")
    target_include_directories(test_native_typed_v2_${_typed_family} SYSTEM PRIVATE runtime/include)
    target_compile_features(test_native_typed_v2_${_typed_family} PRIVATE cxx_std_20)
    if(MSVC)
        target_compile_options(test_native_typed_v2_${_typed_family} PRIVATE /W4 /WX)
    else()
        target_compile_options(test_native_typed_v2_${_typed_family} PRIVATE -Wall -Wextra -Werror)
    endif()
endforeach()
target_compile_definitions(test_native_typed_v2_alias PRIVATE NATIVE_VIEW_TESTS=1)
add_executable(test_native_typed_v2_field_lifetime EXCLUDE_FROM_ALL
    tests/test_native_typed_v2_field_lifetime.cpp
    "${_typed_regression_dir}/alias/native_typed_retail_v2.cpp")
target_include_directories(test_native_typed_v2_field_lifetime PRIVATE "${_typed_regression_dir}/alias")
target_include_directories(test_native_typed_v2_field_lifetime SYSTEM PRIVATE runtime/include)
target_compile_features(test_native_typed_v2_field_lifetime PRIVATE cxx_std_20)
if(MSVC)
    target_compile_options(test_native_typed_v2_field_lifetime PRIVATE /W4 /WX)
else()
    target_compile_options(test_native_typed_v2_field_lifetime PRIVATE -Wall -Wextra -Werror)
endif()
add_executable(test_native_typed_v2_source_roles EXCLUDE_FROM_ALL tests/test_native_typed_v2_source_roles.cpp)
target_link_libraries(test_native_typed_v2_source_roles PRIVATE mka_native_typed_v2_compiler)
if(MSVC)
    target_compile_options(test_native_typed_v2_source_roles PRIVATE /W4 /WX)
else()
    target_compile_options(test_native_typed_v2_source_roles PRIVATE -Wall -Wextra -Werror)
endif()
add_custom_target(check_native_typed_v2_regression
    COMMAND $<TARGET_FILE:test_native_typed_v2_alias>
    COMMAND $<TARGET_FILE:test_native_typed_v2_branch>
    COMMAND $<TARGET_FILE:test_native_typed_v2_field_lifetime>
    COMMAND $<TARGET_FILE:test_native_typed_v2_source_roles>
    DEPENDS test_native_typed_v2_alias test_native_typed_v2_branch test_native_typed_v2_field_lifetime test_native_typed_v2_source_roles
    VERBATIM COMMENT "Checking typed native field identity, errors and branch ABI")
include(cmake/native_typed_definite_assignment.cmake)
include(cmake/native_typed_width.cmake)
