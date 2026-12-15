#!/bin/bash
# Validate, sign and exercise the real Modern bundle on a permitted native host.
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
bridge="$out/MacInfoGUIBridge"
app="$stage/MacInfo.app"
"$root/scripts/build-universal-launcher.sh" "$launcher" "$bridge"
python3 "$tool" assemble --launcher "$launcher" --gui-bridge "$bridge" --output "$app" --license "$root/LICENSE" \
    --version "$version" --build "$build" --minimum arm64=11.0 --minimum x86_64=10.13 \
    --payload "modern=$input" --verify-signed-inputs
python3 "$tool" verify "$app"
"$root/scripts/sign-universal-ad-hoc.sh" "$app" "$stage/AdHoc"
mkdir "$stage/RuntimeRestore"
ditto -x -k "$stage/AdHoc/MacInfo-ad-hoc.zip" "$stage/RuntimeRestore"
signed="$stage/RuntimeRestore/MacInfo.app"
codesign --verify --deep --strict --all-architectures "$signed"
"$signed/Contents/MacOS/MacInfo" --macinfo-check | grep -Fx profile=modern
cp "$stage/AdHoc/MacInfo-ad-hoc.zip" "$out/MacInfo-${version}-ad-hoc-modern-validation.zip"
cp "$stage/AdHoc/SigningEvidence.txt" "$out/"
# An observed GUI run is additional evidence, not a way to redefine a headless
# runner or assume Finder, Accessibility, Dock rendering, or notarization.
if "$root/scripts/test-universal-launch-services.sh" "$signed" >"$out/LaunchServicesEvidence.txt" 2>&1; then
    echo 'real_gui_observer=verified'
else
    echo 'real_gui_observer=not-fully-verified'
fi
cat "$out/LaunchServicesEvidence.txt"
"$root/scripts/probe-universal-leopard.sh" "$out/LeopardProbe"


# Preserve the tested launcher plus evidence for assembling locally with
# other already built, matching-version profiles. No Apple media is included.
cp "$app/Contents/Resources/PrototypeManifest.json" "$out/"
(
    cd -- "$out"
    shasum -a 256 MacInfo-dispatcher MacInfoGUIBridge > SHA256.txt
    cat SHA256.txt
)
