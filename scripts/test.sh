#!/bin/sh
set -eu
case "${1:-}" in classic-fat) exec "$(dirname -- "$0")/classic-fat.sh" test "$@" ;; esac
case "${1:-}" in classic-ppc|classic-68k|classic-early-68k) exec "$(dirname -- "$0")/classic.sh" test "$@" ;; esac
. "$(dirname -- "$0")/profile.sh"
build_arguments Debug "$@"
[ "$configuration" = Debug ] || fail "The shared XCTest scheme uses Debug."
select_toolchain
if [ "$legacy_profile" = yes ]; then
    . "$root/scripts/legacy-intel.sh"
    build_legacy_tests
    exit
fi
xcodebuild -project "$project" -scheme MacInfo -sdk macosx \
    -configuration Debug -destination "platform=macOS,arch=$(uname -m)" \
    -derivedDataPath "$root/build/$profile/TestDerivedData" MACINFO_DEPLOYMENT_TARGET="$deployment" \
    'ARCHS=arm64 x86_64' ONLY_ACTIVE_ARCH=NO test
