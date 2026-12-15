#!/bin/bash
# Validate routing to an actual Modern build on a native host. This is not a GUI test.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
tool="$root/platforms/universal-macos/assemble.py"
input=${1:?Usage: scripts/test-universal-product.sh MODERN.app OUTPUT-DIRECTORY}
out=${2:?Usage: scripts/test-universal-product.sh MODERN.app OUTPUT-DIRECTORY}
input=$(cd -- "$input" && pwd -P)
mkdir -p "$out"
out=$(cd -- "$out" && pwd -P)
stage=$(mktemp -d)
stage=$(cd -- "$stage" && pwd -P)
trap 'rm -rf -- "$stage"' EXIT

project="$root/platforms/modern-macos/MacInfo.xcodeproj/project.pbxproj"
version=$(sed -n 's/.*MARKETING_VERSION = "\([^"]*\)";/\1/p' "$project" | sort -u)
build=$(sed -n 's/.*CURRENT_PROJECT_VERSION = \([0-9]*\);/\1/p' "$project" | sort -u)
launcher="$out/MacInfo-dispatcher"
app="$stage/MacInfo.app"
"$root/scripts/build-universal-launcher.sh" "$launcher"
python3 "$tool" assemble --launcher "$launcher" --output "$app" --license "$root/LICENSE" \
    --version "$version" --build "$build" --minimum arm64=11.0 --minimum x86_64=10.13 \
    --payload "modern=$input" --verify-signed-inputs
python3 "$tool" verify "$app"
"$app/Contents/MacOS/MacInfo" --macinfo-check | grep -Fx profile=modern

# Preserve the tested launcher plus evidence for assembling locally with
# other already built, matching-version profiles. No Apple media is included.
cp "$app/Contents/Resources/PrototypeManifest.json" "$out/"
(
    cd -- "$out"
    shasum -a 256 MacInfo-dispatcher > SHA256.txt
    cat SHA256.txt
)
