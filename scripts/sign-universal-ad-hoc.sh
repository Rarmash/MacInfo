#!/bin/bash
# Native, local verification of an already assembled app. No network, notarization or release.
set -euo pipefail
export LC_ALL=C

die() { printf '%s\n' "sign-universal: $*" >&2; exit 1; }
[[ $# = 2 ]] || die 'usage: scripts/sign-universal-ad-hoc.sh INPUT.app NEW-OUTPUT-DIRECTORY'
[[ $(uname -s) = Darwin ]] || die 'requires a native macOS host'
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
tool="$root/platforms/universal-macos/assemble.py"
[[ -f $tool ]] || die 'portable assembler/verifier is missing'
input=$1
[[ ! -L $input && -d $input ]] || die 'input must be a non-symlink app directory'
input=$(cd -- "$input" && pwd -P)
[[ $input = *.app ]] || die 'input must end in .app'
name=${input##*/}
[[ $name != *$'\n'* && $name != *$'\t'* ]] || die 'invalid app name'
destination=$2
[[ ! -e $destination && ! -L $destination ]] || die 'output directory must be new'
parent=$(cd -- "$(dirname -- "$destination")" && pwd -P)
outname=$(basename -- "$destination")
[[ $outname != . && $outname != .. && $outname != / ]] || die 'invalid output name'
destination="$parent/$outname"
case "$destination/" in "$input/"*) die 'output cannot be inside the input app' ;; esac
stage=$(mktemp -d "$parent/.macinfo-sign.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT

signed_stage="$stage/output"
app="$signed_stage/$name"
restore="$stage/restore"
zip="$signed_stage/${name%.app}-ad-hoc.zip"
evidence="$signed_stage/SigningEvidence.txt"
mkdir "$signed_stage" "$restore"

# Validate children and take a full-byte witness of their files; a signed
# executable includes the entitlement blob(s), and the inventory also
# covers CodeResources, Info.plist and every other nested bundle byte.
nested_inventory() {
    python3 - "$tool" "$1" <<'PY'
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("macinfo_assemble", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print(json.dumps(mod.files(Path(sys.argv[2]) / mod.HELPERS), sort_keys=True))
PY
}

digest() { /usr/bin/shasum -a 256 | /usr/bin/awk '{ print $1 }'; }

# Identity is checked for each executable slice, not just the host slice.
# The plist is hashed without outputting its contents into the evidence.
signatures() {
    local basedir=$1 children=$2 item identifier arch archs desc cd ent
    shift 2
    for item in "$@"; do
        [[ -d $item ]] || die 'expected at least one signed native child app'
        identifier=${item##*/}
        /usr/bin/codesign --verify --deep --strict --all-architectures "$item"
        # Deliberately split lipo's architecture tokens; the remaining
        # bundle paths stay individually quoted.
        archs=$(/usr/bin/lipo -archs "$item/Contents/MacOS/MacInfo")
        [[ -n $archs ]] || die "no architecture was reported for $identifier"
        for arch in $archs; do
            desc=$(/usr/bin/codesign --display --verbose=4 --arch "$arch" "$item" 2>&1)
            cd=$(printf '%s\n' "$desc" | /usr/bin/awk -F= '$1 == "CDHash" { print $2 }')
            [[ $cd =~ ^[0-9a-fA-F]+$ ]] || die "no CodeDirectory hash for $identifier on $arch"
            ent=$(/usr/bin/codesign --display --arch "$arch" --entitlements - "$item" 2>"$stage/entitlements.stderr" | digest)
            printf '%s\t%s\t%s\t%s\t%s\n' "$children" "${item#"$basedir"/}" "$arch" "$cd" "$ent"
        done
    done | sort
}

python3 "$tool" verify "$input"
nested_inventory "$input" > "$stage/children-before.json"
signatures "$input" child "$input"/Contents/Helpers/*.app > "$stage/native-before.tsv"

/usr/bin/ditto "$input" "$app"
python3 "$tool" verify "$app"
nested_inventory "$app" | cmp "$stage/children-before.json" -

# Sign an optional project-owned bridge before sealing the outer bundle.
# Never re-sign the actual payload apps or force recursive signing.
bridge="Contents/MacOS/MacInfoGUIBridge"
if [[ -f $app/$bridge ]]; then
    /usr/bin/codesign --force --sign - --timestamp=none \
        --identifier org.macinfo.dispatcher.gui "$app/$bridge"
    /usr/bin/codesign --verify --strict --all-architectures "$app/$bridge"
fi
# No entitlements are granted and no trusted distribution is asserted.
# --timestamp=none is explicit: ad-hoc signing does not contact a timestamp server.
/usr/bin/codesign --force --sign - --timestamp=none "$app"
signatures "$app" child "$app"/Contents/Helpers/*.app > "$stage/native-signed.tsv"
cmp "$stage/native-before.tsv" "$stage/native-signed.tsv"
nested_inventory "$app" | cmp "$stage/children-before.json" -
signatures "$signed_stage" outer "$app" > "$stage/outer-signed.tsv"

/usr/bin/ditto -c -k --sequesterRsrc --keepParent "$app" "$zip"
/usr/bin/ditto -x -k "$zip" "$restore"
restored="$restore/$name"
if [[ -f $app/$bridge ]]; then
    /usr/bin/codesign --verify --strict --all-architectures "$restored/$bridge"
    cmp "$app/$bridge" "$restored/$bridge"
fi
signatures "$restored" child "$restored"/Contents/Helpers/*.app > "$stage/native-restored.tsv"
signatures "$restore" outer "$restored" > "$stage/outer-restored.tsv"
cmp "$stage/native-before.tsv" "$stage/native-restored.tsv"
cmp "$stage/outer-signed.tsv" "$stage/outer-restored.tsv"
nested_inventory "$restored" | cmp "$stage/children-before.json" -

# Negative verification on the disposable restore only.
printf '\nmodified after signing\n' >> "$restored/Contents/Resources/PrototypeManifest.json"
if /usr/bin/codesign --verify --deep --strict --all-architectures "$restored" >"$stage/tamper.log" 2>&1; then
    die 'codesign accepted a changed sealed resource'
fi

{
    printf '%s\n' 'Phase 7 native ad-hoc signature and transport evidence'
    printf 'Host macOS: %s (%s)\n' "$(sw_vers -productVersion)" "$(uname -m)"
    printf 'SHA-256 archive: %s\n' "$(digest < "$zip")"
    printf 'SHA-256 unchanged nested byte inventory: %s\n' "$(digest < "$stage/children-before.json")"
    printf '%s\n' 'Deep, strict all-architecture verification: signed source and restored ZIP passed.'
    printf '%s\n' 'Negative sealed-resource modification: rejected.'
    printf '%s\n' 'No Developer ID, Gatekeeper acceptance or notarization is asserted.'
    printf 'Role\tPath\tArchitecture\tCDHash\tSHA256(entitlements stdout)\n'
    cat "$stage/outer-restored.tsv" "$stage/native-restored.tsv"
} > "$evidence"

[[ ! -e $destination && ! -L $destination ]] || die 'output directory appeared during staging'
mv -- "$signed_stage" "$destination"
cat "$destination/SigningEvidence.txt"
