# Build an app-local relocator from the pinned LGPL/GCC-exception upstream
# source. Keep that source and the installed toolchain untouched.
function(add_macinfo_relocator target)
    set(upstream "${MACINFO_RETRO68_SOURCE}/libretro/relocate.c")
    if(NOT EXISTS "${upstream}")
        message(FATAL_ERROR "Set MACINFO_RETRO68_SOURCE to the pinned Retro68 source checkout")
    endif()
    file(SHA256 "${upstream}" digest)
    if(NOT digest STREQUAL "4546ba8dd7ee6034455e7cbc9a2c43a58833c086d302db8b2d29034e780da449")
        message(FATAL_ERROR "Unexpected Retro68 relocator source revision")
    endif()
    file(READ "${upstream}" source)
    string(REPLACE "GetOSTrapAddress(_Unimplemented)" "GetToolTrapAddress(_Unimplemented)" source "${source}")
    string(REPLACE
        "            if(!zone || base < (uint8_t*)zone)"
        "            #ifdef MACINFO_FORCE_BSS_FAILURE\n            rState->bssPtr = NULL;\n            #else\n            if(!zone || base < (uint8_t*)zone)"
        source "${source}")
    string(REPLACE
        "            bss_displacement = (uint8_t*)rState->bssPtr - orig_sbss;"
        "            #endif\n            if (!rState->bssPtr) {\n                __asm__ volatile(\".short 0xA9F4\" ::: \"memory\");\n                __builtin_unreachable();\n            }\n            bss_displacement = (uint8_t*)rState->bssPtr - orig_sbss;"
        source "${source}")
    set(generated "${CMAKE_CURRENT_BINARY_DIR}/${target}-relocate.c")
    file(GENERATE OUTPUT "${generated}" CONTENT "${source}")
    set_source_files_properties("${generated}" PROPERTIES GENERATED TRUE COMPILE_DEFINITIONS NDEBUG)
    target_sources(${target} PRIVATE "${generated}")
    target_include_directories(${target} PRIVATE "${MACINFO_RETRO68_SOURCE}/libretro")
endfunction()
