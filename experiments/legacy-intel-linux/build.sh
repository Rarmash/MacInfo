#!/bin/bash
# Static-research lane. Use original private SDK/CRT inputs, but execute
# only the caller's portable Linux clang and patched host ld64. No downloads.
set -euo pipefail
[[ $# = 5 ]] || {
    echo 'Usage: build.sh PORTABLE-CLANG PORTABLE-LD64 XCODE-DEVELOPER CLANG-RESOURCE-DIR NEW-OUTPUT'; exit 2;
}
cc=$1
ld=$2
dev=$3
resource=$4
out=$5
x="$dev/Toolchains/XcodeDefault.xctoolchain/usr"
sdk="$dev/Platforms/MacOSX.platform/Developer/SDKs/MacOSX10.13.sdk"
crt="$sdk/usr/lib/crt1.10.6.o"
compiler_rt="$x/lib/clang/9.1.0/lib/darwin/libclang_rt.osx.a"
arc="$x/lib/arc/libarclite_macosx.a"
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
src="$here/../../platforms/legacy-intel"
for file in "$cc" "$ld" "$crt" "$compiler_rt" "$arc"; do
    [[ -f $file ]] || { echo "Missing required input: $file" >&2; exit 2; }
done
mkdir -- "$out"
export LC_ALL=C
"$cc" --version | head -1 > "$out/toolchain.txt"
sha256sum "$ld" "$crt" "$compiler_rt" "$arc" >> "$out/toolchain.txt"
for lane in snow-i386 snow-x86_64 lion-x86_64; do
    dest="$out/$lane"
    mkdir -- "$dest"
    arch=${lane#*-}
    case "$lane" in
        snow-*) os=10.6; objc=-fno-objc-arc ;;
        lion-*) os=10.7; objc=-fobjc-arc ;;
    esac
    set --
    if [[ $arch = i386 ]]; then set -- -DMI_DISABLE_METAL=1; fi
    for name in Models/Snapshot Providers/SystemProvider Application/main Views/Inspector; do
        "$cc" -target "$arch-apple-macos$os" -resource-dir "$resource" \
            -isysroot "$sdk" -std=gnu11 "$objc" "$@" -O2 -Wall -Wextra \
            -Werror=unguarded-availability -c "$src/$name.m" -o "$dest/${name##*/}.o"
    done
    "$cc" -target "$arch-apple-macos$os" -resource-dir "$resource" -isysroot "$sdk" \
        -std=c99 -O2 -Wall -Wextra -Werror -fvisibility=hidden \
        -c "$here/availability-compat.c" -o "$dest/availability-compat.o"
    set --
    if [[ $arch = x86_64 ]]; then set -- -weak_framework Metal; fi
    if [[ $lane = lion-x86_64 ]]; then set -- "$@" -force_load "$arc" -S; fi
    "$ld" -arch "$arch" -macosx_version_min "$os" -sdk_version 10.13 -syslibroot "$sdk" \
        -no_uuid -no_compact_unwind -no_function_starts -no_data_in_code_info -no_new_main -no_pie \
        "$crt" "$dest/"{main,Snapshot,SystemProvider,Inspector,availability-compat}.o "$compiler_rt" \
        -framework Cocoa -framework IOKit -framework CoreGraphics -framework DiskArbitration \
        -framework OpenGL -lSystem -lobjc "$@" -map "$dest/link.map" -o "$dest/MacInfo"
    sha256sum "$dest/MacInfo"
done
