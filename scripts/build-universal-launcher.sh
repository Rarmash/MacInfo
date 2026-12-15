#!/bin/bash
# Build the modern dispatcher: one entry slice per architecture. Older slices
# require their original SDKs/CRT and are not fabricated by lipo.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
source_dir="$root/platforms/universal-macos"
output=${1:?Usage: scripts/build-universal-launcher.sh OUTPUT}
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
for slice in arm64 x86_64; do
    case "$slice" in arm64) floor=11.0 ;; x86_64) floor=10.13 ;; esac
    xcrun clang -target "${slice}-apple-macos${floor}" -Os -Wall -Wextra -Werror \
        -fobjc-arc -c "$source_dir/launch_services.m" -o "$stage/launch-services-$slice.o"
    xcrun clang -target "${slice}-apple-macos${floor}" -Os -Wall -Wextra -Werror \
        -DMI_WITH_LAUNCH_SERVICES=1 \
        "$source_dir/launcher.c" "$source_dir/selector.c" "$source_dir/macho.c" \
        "$stage/launch-services-$slice.o" -framework AppKit -o "$stage/launcher-$slice"
    xcrun vtool -show-build "$stage/launcher-$slice"
done
mkdir -p "$(dirname -- "$output")"
xcrun lipo -create -output "$output" "$stage/launcher-arm64" "$stage/launcher-x86_64"
arches=$(xcrun lipo -archs "$output")
case "$arches" in
    "arm64 x86_64"|"x86_64 arm64") ;;
    *) echo "Unexpected dispatcher slices: $arches" >&2; exit 1 ;;
esac
