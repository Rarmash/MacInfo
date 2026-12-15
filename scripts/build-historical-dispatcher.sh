#!/bin/bash
# Compile the real C dispatcher using a caller-supplied historical Apple GCC
# installation on an authorized compatible host. Portable cross-links and
# original-tool runs are independent lanes; no download or tool discovery.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
src="$root/platforms/universal-macos"
[[ $# = 5 ]] || {
    echo 'Usage: build-historical-dispatcher.sh ppc|ppc64|i386|x86_64 MINIMUM GCC SDK NEW-OUTPUT'; exit 2;
}
arch=$1
floor=$2
gcc=$3
sdk=$4
out=$5
[[ -x $gcc && -d $sdk && -f $sdk/usr/lib/crt1.o && ! -e $out && ! -L $out ]] || {
    echo 'Need an original GCC path, SDK with CRT and a new output file' >&2; exit 2;
}
case "$arch:$floor" in
    ppc:10.0.4|ppc:10.1.5|ppc:10.2.8|ppc:10.3.9)
        set -- -DMI_LEGACY_APPLE_VECTOR=1 ;;
    ppc:10.4|ppc:10.5|ppc64:10.5|i386:10.4.4|i386:10.5)
        set -- ;;
    x86_64:10.5)
        set -- -DMI_WITH_MODERN_EXEC_BRIDGE=1 ;;
    *)
        echo "Unsupported historical target $arch:$floor" >&2; exit 2 ;;
esac
case "$arch" in ppc) set -- "$@" -mcpu=powerpc -mno-altivec ;; esac
version=$("$gcc" --version)
case "$version" in
    *gcc*Apple*|*GCC*Apple*) printf '%s\n' "$version" ;;
    *) echo 'Expected original Apple GCC; other toolchains are separate evidence' >&2; exit 2 ;;
esac
# Let the original driver select its own assembler/linker and CRT. Preserve
# the SDK layout, including symlinks. No modern Mach-O flags or post-link edits.
# The oldest PPC profiles still need their own validated compiler/sysroot.
"$gcc" -arch "$arch" "-mmacosx-version-min=$floor" -isysroot "$sdk" \
    -std=gnu99 -Os -Wall -Wextra "$@" \
    "$src/launcher.c" "$src/selector.c" "$src/macho.c" -o "$out"
