#!/bin/bash
# Build the modern dispatcher: one entry slice per architecture. Older slices
# require their original SDKs/CRT and are not fabricated by lipo.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
source_dir="$root/platforms/universal-macos"
output=${1:?Usage: scripts/build-universal-launcher.sh OUTPUT [GUI-BRIDGE-OUTPUT]}
bridge=${2:-}
[[ $# -le 2 && ( -z $bridge || $output != "$bridge" ) ]] || exit 2
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
for slice in arm64 x86_64; do
    case "$slice" in arm64) floor=11.0 ;; x86_64) floor=10.13 ;; esac
    if [[ -z $bridge ]]; then
        xcrun clang -target "${slice}-apple-macos${floor}" -Os -Wall -Wextra -Werror \
            -fobjc-arc -c "$source_dir/launch_services.m" -o "$stage/launch-services-$slice.o"
        set -- -DMI_WITH_LAUNCH_SERVICES=1 "$stage/launch-services-$slice.o" -framework AppKit
    else
        # The companion may require modern AppKit; the parent has no AppKit
        # dependency. Use this same companion with an external Leopard slice.
        case "$slice" in arm64) bridge_floor=11.0 ;; x86_64) bridge_floor=10.15 ;; esac
        xcrun clang -target "${slice}-apple-macos${bridge_floor}" -Os -Wall -Wextra -Werror \
            -fobjc-arc "$source_dir/launch_services.m" "$source_dir/gui_bridge_main.c" \
            -framework AppKit -o "$stage/bridge-$slice"
        set -- -DMI_WITH_MODERN_EXEC_BRIDGE=1
    fi
    xcrun clang -target "${slice}-apple-macos${floor}" -Os -Wall -Wextra -Werror \
        "$source_dir/launcher.c" "$source_dir/selector.c" "$source_dir/macho.c" \
        "$@" -o "$stage/launcher-$slice"
    xcrun vtool -show-build "$stage/launcher-$slice"
done
mkdir -p "$(dirname -- "$output")"
xcrun lipo -create -output "$output" "$stage/launcher-arm64" "$stage/launcher-x86_64"
arches=$(xcrun lipo -archs "$output")
case "$arches" in
    "arm64 x86_64"|"x86_64 arm64") ;;
    *) echo "Unexpected dispatcher slices: $arches" >&2; exit 1 ;;
esac

if [[ -n $bridge ]]; then
    mkdir -p "$(dirname -- "$bridge")"
    xcrun lipo -create -output "$bridge" "$stage/bridge-arm64" "$stage/bridge-x86_64"
fi
