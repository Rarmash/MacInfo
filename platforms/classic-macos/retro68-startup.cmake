# Build an app-local relocator from the pinned GPL/GCC-exception upstream
# source. Keep that source and the installed toolchain untouched.
set(macinfo_startup_dir "${CMAKE_CURRENT_LIST_DIR}")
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
    if("${ARGV1}" STREQUAL "EARLY")
        find_package(Python3 REQUIRED COMPONENTS Interpreter)
        set(resource_tool "${macinfo_startup_dir}/../../experiments/classic-early-68k/verify.py")
        set(resource_parser "${macinfo_startup_dir}/../../experiments/classic_resources.py")
        set_property(TARGET ${target} APPEND PROPERTY LINK_DEPENDS "${resource_tool}" "${resource_parser}")
        add_custom_command(TARGET ${target} POST_BUILD
            COMMAND "${Python3_EXECUTABLE}" "${resource_tool}" "$<TARGET_FILE:${target}>" --lock-main-segment
            VERBATIM)
        # Use the original allocation opcode with no later clear/system
        # modifiers on the 64 KiB path. Volatile stores prevent a compiler
        # from introducing a pre-relocation memset call.
        string(REPLACE "THz zone = ApplicationZone();" "THz zone = is128KROM ? ApplicationZone() : NULL;" source "${source}")
        string(REPLACE
            "            if(!zone || base < (uint8_t*)zone)"
            "            if (!is128KROM) {\n                rState->bssPtr = NewPtr(bss_size);\n                if (rState->bssPtr) {\n                    volatile uint8_t *clear = (volatile uint8_t*)rState->bssPtr;\n                    for (uint32_t i = 0; i < bss_size; ++i) clear[i] = 0;\n                }\n            } else if(!zone || base < (uint8_t*)zone)"
            source "${source}")
    endif()
    set(generated "${CMAKE_CURRENT_BINARY_DIR}/${target}-relocate.c")
    file(GENERATE OUTPUT "${generated}" CONTENT "${source}")
    set_source_files_properties("${generated}" PROPERTIES GENERATED TRUE COMPILE_DEFINITIONS NDEBUG)
    target_sources(${target} PRIVATE "${generated}")
    target_include_directories(${target} PRIVATE "${MACINFO_RETRO68_SOURCE}/libretro")
endfunction()
