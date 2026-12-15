#!/bin/sh
set -eu
. "$(dirname -- "$0")/profile.sh"
operation=$1
profile=$2
shift 2
configuration=${1:-Release}
[ "$#" -le 1 ] || fail "Expected only Debug or Release for $profile."
case "$configuration" in Debug|Release) ;; *) fail "Expected Debug or Release." ;; esac
output="$root/build/$profile/$configuration"
classic="$root/platforms/classic-macos"
probes="$root/experiments/$profile"
early=OFF
case "$profile" in
    classic-ppc)
        retro_root=${MACINFO_RETRO68_ROOT:-}
        target=powerpc-apple-macos
        toolchain_name=retroppc
        converter=MakePEF
        executable_extension=pef
        probe_names="Entry Toolbox GestaltProbe WindowProbe MenuProbe ResourceProbe CompactProbe"
        marker=ResourceProbe ;;
    classic-68k)
        retro_root=${MACINFO_RETRO68_68K_ROOT:-}
        target=m68k-apple-macos
        toolchain_name=retro68
        converter=Elf2Mac
        executable_extension=code.bin.gdb
        probe_names="Entry68000 Entry68020 Toolbox68k Gestalt68k Window68k Menu68k Resource68k Scrap68k Arithmetic68k Compact68k System6Probe StartupAllocationFailure"
        marker=Resource68k ;;
    classic-early-68k)
        early=ON
        retro_root=${MACINFO_RETRO68_68K_ROOT:-}
        target=m68k-apple-macos
        toolchain_name=retro68
        converter=Elf2Mac
        executable_extension=code.bin.gdb
        probe_names="OriginalEntry OriginalWindow OriginalAllocationFailure" ;;
    *) fail "Unknown Classic profile." ;;
esac
select_retro_tools() {
    [ -n "$retro_root" ] || fail "Set MACINFO_RETRO68_ROOT for PPC or MACINFO_RETRO68_68K_ROOT for 68k."
    [ -f "$retro_root/multiversal/CIncludes/Multiverse.h" ] ||
        fail "Install Retro68 with Multiversal Interfaces."
    toolchain="$retro_root/$target/cmake/$toolchain_name.toolchain.cmake"
    [ -f "$toolchain" ] || fail "Retro68 target toolchain missing: $toolchain"
}
audit_68k() {
    python3 "$probes/audit.py" "$retro_root/bin/$target" "$@"
}
verify() {
    python3 "$root/experiments/classic_version.py" "$output/MacInfo.bin"
    python3 "$probes/verify.py" "$output/MacInfo.bin" "$output/MacInfo.$executable_extension" --product
    select_retro_tools
    if [ "$profile" = classic-68k ]; then
        audit_68k "$output/MacInfo.$executable_extension" --startup normal --report "$output/instructions.txt"
    elif [ "$early" = ON ]; then
        audit_68k "$output/MacInfo.$executable_extension" --report "$output/instructions.txt"
    else
        python3 "$probes/audit.py" "$retro_root/bin/$target-objdump" "$output/MacInfo.xcoff" \
            >"$output/instructions.txt"
        cat "$output/instructions.txt"
    fi
}
configure() {
    select_retro_tools
    cmake -S "$1" -B "$2" -DCMAKE_BUILD_TYPE="$configuration" \
        -DMACINFO_RETRO68_SOURCE="${MACINFO_RETRO68_SOURCE:-}" -DRETRO68_ROOT="$retro_root" -DCMAKE_TOOLCHAIN_FILE="$toolchain" \
        -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY \
        -DMACINFO_CLASSIC_EARLY="$early"
    cmake --build "$2" --parallel 4
}
case "$operation" in
    build)
        configure "$classic" "$output"
        {
            printf 'profile=%s\nconfiguration=%s\ninterfaces=multiversal\n' "$profile" "$configuration"
            printf 'git_commit=%s\n' "$(git -C "$root" rev-parse HEAD)"
            printf 'host=%s\n' "$(uname -smr)"
            "$retro_root/bin/$target-gcc" --version | head -1
            shasum -a 256 "$retro_root/bin/$target-gcc" \
                "$retro_root/bin/$converter" "$retro_root/bin/Rez"
            if [ "$profile" = classic-68k ] || [ "$early" = ON ]; then
                shasum -a 256 "$MACINFO_RETRO68_SOURCE/libretro/relocate.c"
            fi
        } >"$output/provenance.txt"
        verify ;;
    test)
        mkdir -p "$output"
        "${CC:-cc}" -std=c99 -Wall -Wextra -Werror "$classic/snapshot.c" "$classic/compatibility.c" "$classic/tests.c" \
            -o "$output/host-tests"
        "$output/host-tests"
        if [ "$profile" = classic-68k ]; then
            "${CC:-cc}" -std=c99 -Wall -Wextra -Werror -Wno-multichar -I"$probes/host" -I"$classic" \
                "$probes/host/compatibility_test.c" "$classic/compatibility.c" "$classic/snapshot.c" \
                -o "$output/compatibility-tests"
            "$output/compatibility-tests"
        elif [ "$early" = ON ]; then
            "${CC:-cc}" -std=c99 -Wall -Wextra -Werror "$classic/early_model.c" "$classic/early_tests.c" \
                -o "$output/early-host-tests"
            "$output/early-host-tests"
            PYTHONDONTWRITEBYTECODE=1 python3 "$classic/test_mfs.py"
            PYTHONDONTWRITEBYTECODE=1 python3 "$root/experiments/test_classic_version.py"
        fi
        configure "$probes" "$output/probes"
        for probe in $probe_names; do
            binary="$output/probes/$probe.bin"
            python3 "$probes/verify.py" "$binary" "${binary%.bin}.$executable_extension"
        done
        if [ "$early" = ON ]; then
            audit_68k "$output/probes/OriginalEntry.$executable_extension"
            audit_68k "$output/probes/OriginalWindow.$executable_extension"
            audit_68k "$output/probes/OriginalAllocationFailure.$executable_extension" --failure
            python3 "$probes/test_verify.py" "$output/probes/OriginalEntry.bin" "$output/probes/OriginalEntry.$executable_extension"
            for probe in $probe_names; do
                python3 "$classic/mfs.py" build "$output/probes/$probe.bin" "$output/probes/$probe-400k.dsk" --probe
            done
        else
            python3 "$probes/verify.py" "$output/probes/$marker.bin" "$output/probes/$marker.$executable_extension" --marker
        fi
        if [ "$profile" = classic-68k ]; then
            audit_68k "$output/probes/Entry68000.$executable_extension"
            audit_68k "$output/probes/Entry68020.$executable_extension" --cpu 68020
            audit_68k "$output/probes/Arithmetic68k.$executable_extension"
            audit_68k "$output/probes/System6Probe.$executable_extension" --startup normal
            audit_68k "$output/probes/StartupAllocationFailure.$executable_extension" --startup failure
        fi ;;
    verify) verify ;;
    package)
        [ "$configuration" = Release ] || fail "Package the Classic Release build."
        verify
        python3 "$classic/package.py" "$root" "$output" "$profile" "$executable_extension" ;;
    *) fail "Unknown Classic operation." ;;
esac
