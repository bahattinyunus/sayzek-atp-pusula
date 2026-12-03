cmake_minimum_required(VERSION 3.16)
project(sayzek_edge_rt LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

include_directories(include)

add_executable(edge_rt_demo edge_rt_demo.cpp)
target_compile_options(edge_rt_demo PRIVATE
    $<$<CXX_COMPILER_ID:GNU,Clang>:-O3 -Wall -Wextra -Wpedantic>
    $<$<CXX_COMPILER_ID:MSVC>:/O2 /W4>
)

add_executable(rt_test rt_test.cpp)
target_compile_options(rt_test PRIVATE
    $<$<CXX_COMPILER_ID:GNU,Clang>:-O3 -Wall -Wextra -Wpedantic>
    $<$<CXX_COMPILER_ID:MSVC>:/O2 /W4>
)

enable_testing()
add_test(NAME rt_test COMMAND rt_test)
