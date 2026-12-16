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
profile_xcodebuild -project "$project" -scheme MacInfo -sdk macosx \
    -configuration Debug -destination "platform=macOS,arch=$(uname -m)" \
    -derivedDataPath "$root/build/$profile/TestDerivedData" MACINFO_DEPLOYMENT_TARGET="$deployment" \
    'ARCHS=arm64 x86_64' ONLY_ACTIVE_ARCH=NO test

# Reuse the existing free jobs: run the project-owned native dispatcher tests
# only on the hosted runners after both normal product builds.
if [ "${GITHUB_ACTIONS:-}" = true ]; then
    case "$profile" in
        big-sur)
            report="$root/build/big-sur/reports/universal-launcher.txt"
            mkdir -p "$(dirname "$report")"
            if ! "$root/scripts/test-universal-native.sh" "$(uname -m)" >"$report" 2>&1; then
                cat "$report"; exit 1
            fi
            cat "$report"
            ;;
        modern)
            report="$root/build/modern/reports/universal-launcher.txt"
            mkdir -p "$(dirname "$report")"
            if ! "$root/scripts/test-universal-product.sh" \
                "$root/build/modern/DerivedData/Build/Products/Release/MacInfo.app" \
                "$root/build/modern/dist/dispatcher-verification" >"$report" 2>&1; then
                cat "$report"; exit 1
            fi
            cat "$report"
            ;;
    esac
fi
