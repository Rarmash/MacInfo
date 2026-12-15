#!/bin/bash
set -euo pipefail
app=${1:?Usage: test-universal-launch-services.sh /path/MacInfo.app [expected-relative-exec]}
expected=${2:-Contents/Helpers/modern.app/Contents/MacOS/MacInfo}
here=$(cd -- "$(dirname -- "$0")" && pwd)
app=$(cd -- "$app" && pwd -P)
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
# Unique path makes it possible to assert cold launch without affecting other copies.
ditto "$app" "$stage/MacInfo.app"
app="$stage/MacInfo.app"
codesign --verify --deep --strict --all-architectures "$app"
xcrun clang -fobjc-arc -Wall -Wextra -Wno-deprecated-declarations \
    -framework AppKit -framework CoreGraphics "$here/../platforms/universal-macos/observe-launch.m" -o "$stage/observe-launch"
sw_vers
uname -m
"$stage/observe-launch" "$app" "$app/$expected"
