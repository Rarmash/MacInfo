#!/bin/sh
# Inputs are already mounted read-only. This creates a link sysroot, not an installed OS.
set -eu
[ "$#" -eq 4 ] || { echo "Usage: $0 RETAIL_MOUNT DEVELOPER_MOUNT COMBO_MACBINARY NEW_WORK_DIR" >&2; exit 2; }
retail=$1
developer=$2
combo=$3
work=$4
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir "$work"
python3 "$script_dir/extract-combo.py" "$combo" "$work/update"

extract_package() {
    pkg=$1
    resources=$2
    mkdir "$work/$pkg"
    lsbom "$resources/$pkg.bom" >"$work/$pkg.bom"
    archive="$resources/$pkg.pax.gz"
    bsdtar -tf "$archive" >"$work/$pkg.files"
    awk '/^\.\/(usr\/(lib|include)\/|System\/Library\/(Frameworks|PrivateFrameworks)\/|System\/Library\/CoreServices\/SystemVersion[.]plist$)/' \
        "$work/$pkg.files" >"$work/$pkg.link-inputs"
    [ -s "$work/$pkg.link-inputs" ] || return 0
    bsdtar -xpf "$archive" --no-same-owner -C "$work/$pkg" -T "$work/$pkg.link-inputs"
}
for pkg in Essentials BSD; do
    extract_package "$pkg" "$retail/System/Installation/Packages/$pkg.pkg/Contents/Resources"
done
extract_package Developer "$developer/Developer.pkg/Contents/Resources"
extract_package 10.0.4UpdateCombined "$work/update"

root="$work/4Q12"
overlay() {
    source_tree=$1
    relative=$2
    if [ -d "$source_tree/$relative" ]; then
        mkdir -p "$root/$relative"
        rsync -rlt --chmod=Du+w "$source_tree/$relative/" "$root/$relative/"
    fi
}
for tree in "$retail" "$work/Essentials" "$work/BSD"; do
    for relative in usr/lib System/Library/Frameworks System/Library/PrivateFrameworks; do
        overlay "$tree" "$relative"
    done
done
for relative in usr/include System/Library/Frameworks System/Library/PrivateFrameworks; do
    overlay "$work/Developer" "$relative"
done
for relative in usr/lib System/Library/Frameworks System/Library/PrivateFrameworks; do
    overlay "$work/10.0.4UpdateCombined" "$relative"
done
mkdir -p "$root/System/Library/CoreServices"
cp "$work/10.0.4UpdateCombined/System/Library/CoreServices/SystemVersion.plist" "$root/System/Library/CoreServices/"
cmp "$work/10.0.4UpdateCombined/usr/lib/libSystem.B.dylib" "$root/usr/lib/libSystem.B.dylib"
test "$(/usr/libexec/PlistBuddy -c 'Print :ProductBuildVersion' "$root/System/Library/CoreServices/SystemVersion.plist")" = 4Q12
printf '%s\n' "$root"
