#!/bin/sh
set -eu
[ "$#" -eq 2 ] || { echo "Usage: $0 EXTRACTED_XCODE_APP NEW_OUTPUT_DIRECTORY" >&2; exit 2; }
source_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
developer=$(CDPATH= cd -- "$1/Contents/Developer" && pwd)
clang="$developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang"
sdk="$developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX10.13.sdk"
mkdir "$2"
cd "$2"
printf 'int main(void) { return 0; }\n' >probe.c
for arch in i386 x86_64; do
    for mode in C MRC ARC; do
        binary="$arch-$mode"
        case "$mode" in
            C) set -- probe.c ;;
            MRC) set -- "$source_dir/Probe.m" -framework Cocoa -framework CoreFoundation -fno-objc-arc ;;
            ARC) set -- "$source_dir/Probe.m" -framework Cocoa -framework CoreFoundation -fobjc-arc ;;
        esac
        if [ "$arch-$mode" = i386-ARC ]; then
            if "$clang" -arch "$arch" -isysroot "$sdk" -mmacosx-version-min=10.6 "$@" -o "$binary" 2>"$binary.log"; then
                echo "Unexpected i386 ARC success" >&2
                exit 1
            fi
            grep 'legacy runtime' "$binary.log"
            continue
        fi
        "$clang" -arch "$arch" -isysroot "$sdk" -mmacosx-version-min=10.6 -Werror=unguarded-availability -v "$@" -o "$binary" 2>"$binary.log"
        lipo -archs "$binary"
        otool -l "$binary"
        otool -L "$binary"
        nm -m -u "$binary"
    done
done
