#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
configuration=${1:-Release}
case "$configuration" in
    Debug|Release) ;;
    *) printf '%s\n' 'Usage: scripts/build.sh [Debug|Release]' >&2; exit 2 ;;
esac
xcodebuild -project "$root/platforms/modern-macos/MacInfo.xcodeproj" \
    -scheme MacInfo -configuration "$configuration" -destination 'generic/platform=macOS' \
    -derivedDataPath "$root/build" ONLY_ACTIVE_ARCH=NO build
app="$root/build/Build/Products/$configuration/MacInfo.app"
lipo -archs "$app/Contents/MacOS/MacInfo"
printf '%s\n' "$app"
