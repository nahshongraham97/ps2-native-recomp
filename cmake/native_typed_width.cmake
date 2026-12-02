set(_typed_width_dir "${CMAKE_CURRENT_BINARY_DIR}/native-typed-v2-width")
add_custom_command(
 OUTPUT "${_typed_width_dir}/width.elf" "${_typed_width_dir}/width.sha256" "${_typed_width_dir}/functions.txt"
 COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/native_typed_v2/make_width_fixtures.py" "${_typed_width_dir}"
 DEPENDS tests/native_typed_v2/make_width_fixtures.py tests/native_typed_v2/width_cases.json VERBATIM)
add_executable(emit_native_typed_v2_width_cases EXCLUDE_FROM_ALL tests/native_typed_v2/emit_width_cases.cpp)
target_link_libraries(emit_native_typed_v2_width_cases PRIVATE mka_native_typed_v2_compiler)
add_custom_command(
 OUTPUT "${_typed_width_dir}/generated/native_typed_retail_v2.hpp" "${_typed_width_dir}/generated/native_typed_retail_v2.cpp"
 COMMAND $<TARGET_FILE:emit_native_typed_v2_width_cases> "${_typed_width_dir}/width.elf" "${_typed_width_dir}/width.sha256" "${_typed_width_dir}/functions.txt" "${_typed_width_dir}/generated"
 DEPENDS emit_native_typed_v2_width_cases "${_typed_width_dir}/width.elf" "${_typed_width_dir}/width.sha256" "${_typed_width_dir}/functions.txt" VERBATIM)
add_executable(test_native_typed_v2_width EXCLUDE_FROM_ALL tests/test_native_typed_v2_width.cpp "${_typed_width_dir}/generated/native_typed_retail_v2.cpp")
target_include_directories(test_native_typed_v2_width PRIVATE "${_typed_width_dir}/generated")
target_include_directories(test_native_typed_v2_width SYSTEM PRIVATE runtime/include)
target_compile_features(test_native_typed_v2_width PRIVATE cxx_std_20)
if(MSVC)
 target_compile_options(test_native_typed_v2_width PRIVATE /W4 /WX)
else()
 target_compile_options(test_native_typed_v2_width PRIVATE -Wall -Wextra -Werror)
endif()
add_custom_target(check_native_typed_v2_width COMMAND $<TARGET_FILE:test_native_typed_v2_width> DEPENDS test_native_typed_v2_width VERBATIM)
add_dependencies(check_native_typed_v2_regression check_native_typed_v2_width)
add_executable(test_native_typed_v2_definite_state EXCLUDE_FROM_ALL tests/test_native_typed_v2_definite_state.cpp)
target_link_libraries(test_native_typed_v2_definite_state PRIVATE mka_native_typed_v2_compiler)
add_custom_target(check_native_typed_v2_definite_state COMMAND $<TARGET_FILE:test_native_typed_v2_definite_state> DEPENDS test_native_typed_v2_definite_state VERBATIM)
add_dependencies(check_native_typed_v2_regression check_native_typed_v2_definite_state)
