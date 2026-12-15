#!/bin/sh
set -eu
. "$(dirname -- "$0")/profile.sh"
operation=$1
shift 2
configuration=${1:-Release}
[ "$#" -le 1 ] || fail "Expected only Debug or Release for classic-fat."
case "$configuration" in Debug|Release) ;; *) fail "Expected Debug or Release." ;; esac
output="$root/build/classic-fat/$configuration"
m68k="$root/build/classic-68k/$configuration/MacInfo.bin"
ppc="$root/build/classic-ppc/$configuration/MacInfo.bin"
verifier="$root/experiments/classic-fat/verify.py"

provenance() {
    printf 'profile=classic-fat\nconfiguration=%s\ngit_commit=%s\n' "$configuration" "$(git -C "$root" rev-parse HEAD)"
    (cd "$root/platforms/classic-macos" && shasum -a 256 CMakeLists.txt MacInfo.r inspector.c snapshot.c snapshot.h compatibility.c compatibility.h native_compatibility.h retro68-startup.cmake)
    shasum -a 256 "$m68k" "$ppc" "$output/MacInfo.bin" "$output/MacInfo.dsk"
}

verify_components() {
    "$root/scripts/verify.sh" classic-68k "$configuration"
    "$root/scripts/verify.sh" classic-ppc "$configuration"
}

verify() {
    verify_components
    [ "$(provenance)" = "$(cat "$output/provenance.txt")" ] || fail "Classic Fat provenance mismatch. Rebuild classic-fat."
    python3 "$verifier" "$m68k" "$ppc" "$output/MacInfo.bin"
}

case "$operation" in
    build)
        rez="${MACINFO_RETRO68_ROOT:?Set MACINFO_RETRO68_ROOT}/bin/Rez"
        mkdir -p "$output"
        rm -f "$output/provenance.txt"
        (cd "$root/platforms/classic-macos" && shasum -a 256 CMakeLists.txt MacInfo.r inspector.c snapshot.c snapshot.h compatibility.c compatibility.h native_compatibility.h retro68-startup.cmake) >"$output/source.sha256"
        "$root/scripts/build.sh" classic-68k "$configuration"
        "$root/scripts/build.sh" classic-ppc "$configuration"
        (cd "$root/platforms/classic-macos" && shasum -a 256 -c "$output/source.sha256")
        python3 "$verifier" "$m68k" "$ppc"
        "$rez" --copy "$m68k" --copy "$ppc" --data "$ppc" -t APPL -c McIn \
            -o "$output/MacInfo.bin" --cc "$output/MacInfo.dsk"
        python3 "$verifier" "$m68k" "$ppc" "$output/MacInfo.bin"
        provenance >"$output/provenance.txt" ;;
    verify) verify ;;
    test)
        verify
        python3 "$root/experiments/classic-fat/test_verify.py" "$m68k" "$ppc" ;;
    package)
        [ "$configuration" = Release ] || fail "Package the Classic Release build."
        verify
        python3 "$root/platforms/classic-macos/package.py" "$root" "$output" classic-fat "$m68k" "$ppc" ;;
    *) fail "Unknown Classic operation." ;;
esac
