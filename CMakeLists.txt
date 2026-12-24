cmake_minimum_required(VERSION 3.20)
project(NEST_National_Economic_Scenario_Simulation_Engine VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(nest-cpp main.cpp)
if(MSVC)
    target_compile_options(nest-cpp PRIVATE /W4 /permissive-)
else()
    target_compile_options(nest-cpp PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow)
endif()

enable_testing()
add_test(NAME nest_cpp_help COMMAND nest-cpp --help)
add_test(NAME nest_cpp_rejects_invalid_year COMMAND nest-cpp --years 21)
set_tests_properties(nest_cpp_rejects_invalid_year PROPERTIES WILL_FAIL TRUE)
