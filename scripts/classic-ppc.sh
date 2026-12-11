#!/bin/sh
set -eu
. "$(dirname -- "$0")/profile.sh"
operation=$1
shift
configuration=${1:-Release}
[ "$#" -le 1 ] || fail "Expected only Debug or Release for classic-ppc."
case "$configuration" in Debug|Release) ;; *) fail "Expected Debug or Release." ;; esac
output="$root/build/classic-ppc/$configuration"
classic="$root/platforms/classic-macos"
probes="$root/experiments/classic-ppc"
verify() {
    python3 "$probes/verify.py" "$output/MacInfo.bin" "$output/MacInfo.pef" --product
}
configure() {
    : "${MACINFO_RETRO68_ROOT:?Set MACINFO_RETRO68_ROOT to an installed Retro68 toolchain.}"
    [ -f "$MACINFO_RETRO68_ROOT/multiversal/CIncludes/Multiverse.h" ] ||
        fail "Install Retro68 with Multiversal Interfaces."
    toolchain="$MACINFO_RETRO68_ROOT/powerpc-apple-macos/cmake/retroppc.toolchain.cmake"
    cmake -S "$1" -B "$2" -DCMAKE_BUILD_TYPE="$configuration" \
        -DRETRO68_ROOT="$MACINFO_RETRO68_ROOT" -DCMAKE_TOOLCHAIN_FILE="$toolchain" \
        -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY
    cmake --build "$2" --parallel 4
}
case "$operation" in
    build)
        configure "$classic" "$output"
        {
            printf 'profile=classic-ppc\nconfiguration=%s\ninterfaces=multiversal\n' "$configuration"
            printf 'git_commit=%s\n' "$(git -C "$root" rev-parse HEAD)"
            printf 'host=%s\n' "$(uname -smr)"
            "$MACINFO_RETRO68_ROOT/bin/powerpc-apple-macos-gcc" --version | head -1
            shasum -a 256 "$MACINFO_RETRO68_ROOT/bin/powerpc-apple-macos-gcc" \
                "$MACINFO_RETRO68_ROOT/bin/MakePEF" "$MACINFO_RETRO68_ROOT/bin/Rez"
        } >"$output/provenance.txt"
        verify ;;
    test)
        mkdir -p "$output"
        "${CC:-cc}" -std=c99 -Wall -Wextra -Werror "$classic/snapshot.c" "$classic/tests.c" \
            -o "$output/host-tests"
        "$output/host-tests"
        configure "$probes" "$output/probes"
        for probe in Entry Toolbox GestaltProbe WindowProbe MenuProbe ResourceProbe; do
            binary="$output/probes/$probe.bin"
            python3 "$probes/verify.py" "$binary" "${binary%.bin}.pef"
        done
        python3 "$probes/verify.py" "$output/probes/ResourceProbe.bin" "$output/probes/ResourceProbe.pef" --marker ;;
    verify) verify ;;
    package)
        [ "$configuration" = Release ] || fail "Package the Classic Release build."
        verify
        python3 "$classic/package.py" "$root" "$output" ;;
    *) fail "Unknown Classic operation." ;;
esac
