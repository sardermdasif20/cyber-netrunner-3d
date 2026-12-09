cmake_minimum_required(VERSION 3.14)
project(CyberNetrunner8Bit VERSION 3.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include_directories(include)
add_library(engine SHARED src/engine.cpp)

if(MINGW)
    set_target_properties(engine PROPERTIES PREFIX "")
    target_link_options(engine PRIVATE -static)
endif()

set_target_properties(engine PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_SOURCE_DIR}"
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_SOURCE_DIR}"
)
