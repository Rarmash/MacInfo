#!/bin/sh
set -eu
. "$(dirname -- "$0")/profile.sh"
build_arguments Release "$@"
select_toolchain
commit=$(git -C "$root" rev-parse HEAD)
worktree=clean
[ -z "$(git -C "$root" status --porcelain)" ] || worktree=dirty

if [ "$archive_arch" = x86_64 ]; then
    . "$root/scripts/legacy-intel.sh"
    build_legacy_app
else
    xcodebuild -project "$project" -scheme MacInfo -sdk macosx \
        -configuration "$configuration" -destination 'generic/platform=macOS' \
        -derivedDataPath "$derived" MACINFO_DEPLOYMENT_TARGET="$deployment" \
        'ARCHS=arm64 x86_64' ONLY_ACTIVE_ARCH=NO build
fi

mkdir -p "$reports"
metadata=$(mktemp "$reports/.build.XXXXXX")
trap 'rm -f -- "$metadata"' EXIT
hash=$(binary_hash "$app/Contents/MacOS/MacInfo")
debug_hash=
debug_binary="$app/Contents/MacOS/MacInfo.debug.dylib"
if [ -f "$debug_binary" ]; then debug_hash=$(binary_hash "$debug_binary"); fi
{
    printf 'profile=%s\nconfiguration=%s\ngit_commit=%s\nworktree=%s\n' "$profile" "$configuration" "$commit" "$worktree"
    printf 'xcode=%s\nxcode_build=%s\nsdk=%s\ndeployment=%s\nbinary_sha256=%s\n' \
        "$xcode_version" "$xcode_build" "$sdk_version" "$deployment" "$hash"
    printf 'debug_dylib_sha256=%s\n' "$debug_hash"
    printf 'swift=%s\nclang=%s\n' "$(printf '%s\n' "$swift_info" | sed -n '1p')" "$(printf '%s\n' "$clang_info" | sed -n '1p')"
} > "$metadata"
mv -f -- "$metadata" "$reports/$configuration-build.txt"
"$root/scripts/verify.sh" "$profile" "$configuration"
printf '%s\n' "$app"
