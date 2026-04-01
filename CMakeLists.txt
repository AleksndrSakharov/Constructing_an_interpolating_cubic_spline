cmake_minimum_required(VERSION 3.16)
project(constructing_interpolating_cubic_spline LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(spline_solver
    src/main.cpp
    src/solver.cpp
)

target_include_directories(spline_solver PRIVATE include)
