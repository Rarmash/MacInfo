#!/bin/sh
set -eu
case "${1:-}" in classic-fat) exec "$(dirname -- "$0")/classic-fat.sh" package "$@" ;; esac
case "${1:-}" in classic-ppc|classic-68k|classic-early-68k) exec "$(dirname -- "$0")/classic.sh" package "$@" ;; esac
. "$(dirname -- "$0")/profile.sh"
[ "$#" -le 1 ] || fail "Usage: scripts/package.sh [PROFILE]"
select_profile "${1:-modern}" Release
"$root/scripts/verify.sh" "$profile" Release
version=$(/usr/libexec/PlistBuddy -c "Print :CFBundleShortVersionString" "$app/Contents/Info.plist")
stem="MacInfo-$version-$profile-$archive_arch"
destination="$root/build/$profile/dist"
mkdir -p "$destination"
stage=$(mktemp -d "$destination/.package.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT

mkdir "$stage/payload"
ditto "$app" "$stage/payload/MacInfo.app"
cp "$root/LICENSE" "$stage/payload/LICENSE"
ditto -c -k --sequesterRsrc "$stage/payload" "$stage/$stem.zip"
ditto -x -k "$stage/$stem.zip" "$stage/extracted"
extracted="$stage/extracted/MacInfo.app"
if [ "$powerpc_profile" = no ]; then codesign --verify --strict --all-architectures "$extracted"; fi
test -x "$extracted/Contents/MacOS/MacInfo" || fail "Extracted executable lost its execute permission."
cmp "$root/LICENSE" "$stage/extracted/LICENSE" || fail "Extracted archive license differs from the repository license."
diff -qr "$app" "$extracted" || fail "Extracted application differs from the verified bundle."

(
    cd "$stage"
    shasum -a 256 "$stem.zip" > "$stem-SHA256.txt"
    shasum -a 256 -c "$stem-SHA256.txt"
)
{
    cat "$reports/Release-verify.txt"
    printf '\narchive_round_trip=verified\n'
    cat "$stage/$stem-SHA256.txt"
} > "$stage/$stem-verification.txt"
for suffix in .zip -SHA256.txt -verification.txt; do
    mv -f -- "$stage/$stem$suffix" "$destination/$stem$suffix"
done
printf 'Packaged: %s\n' "$destination/$stem.zip"
