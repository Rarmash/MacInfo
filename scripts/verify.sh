#!/bin/sh
set -eu
case "${1:-}" in classic-fat) exec "$(dirname -- "$0")/classic-fat.sh" verify "$@" ;; esac
case "${1:-}" in classic-ppc|classic-68k|classic-early-68k) exec "$(dirname -- "$0")/classic.sh" verify "$@" ;; esac
. "$(dirname -- "$0")/profile.sh"
[ "$#" -le 2 ] || fail "Usage: scripts/verify.sh [PROFILE] [Debug|Release]"
select_profile "${1:-modern}" "${2:-Release}"
case "$profile" in
    legacy-leopard|legacy-tiger|legacy-panther|legacy-jaguar|legacy-puma|legacy-cheetah) select_powerpc_tools ;;
    legacy-lion|legacy-snow-leopard)
        # Native Xcode shims cannot load Xcode 9.4.1's Intel-only libxcrun.
        unset DEVELOPER_DIR ;;
esac
plist="$app/Contents/Info.plist"
provenance="$reports/$configuration-build.txt"
[ -f "$plist" ] || fail "Missing $profile $configuration application bundle. Run scripts/build.sh $profile $configuration."
[ -f "$provenance" ] || fail "Missing build provenance. Run scripts/build.sh $profile $configuration."
plutil -lint "$plist" >/dev/null
plist_field() { /usr/libexec/PlistBuddy -c "Print :$1" "$plist"; }
record() { sed -n "s/^$1=//p" "$provenance"; }

bundle_id=$(plist_field CFBundleIdentifier)
version=$(plist_field CFBundleShortVersionString)
build=$(plist_field CFBundleVersion)
executable=$(plist_field CFBundleExecutable)
minimum=$(plist_field LSMinimumSystemVersion)
sdk=$(record sdk)
[ "$bundle_id" = org.macinfo.MacInfo ] && [ "$executable" = MacInfo ] &&
    [ "$(plist_field CFBundlePackageType)" = APPL ] || fail "Unexpected application identity."
printf '%s\n' "$version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || fail "Invalid CFBundleShortVersionString."
printf '%s\n' "$build" | grep -Eq '^[0-9]+$' || fail "Invalid CFBundleVersion."
[ "$(record profile)" = "$profile" ] && [ "$(record configuration)" = "$configuration" ] &&
    [ "$(record deployment)" = "$deployment" ] || fail "Build provenance does not match this profile."
same_version "$minimum" "$deployment" || fail "Unexpected Info.plist minimum: $minimum, expected $deployment."
[ "$(plist_field DTXcodeBuild)" = "$(record xcode_build)" ] || fail "Xcode build does not match provenance."
[ "$(plist_field DTSDKName)" = "macosx$sdk" ] || fail "SDK name does not match provenance."
for resource in $resources; do
    [ -s "$app/Contents/Resources/$resource" ] || fail "Missing resource $resource."
done
[ "$(plist_field CFBundleIconFile)" = AppIcon ] || fail "Unexpected icon identifier."
binary="$app/Contents/MacOS/$executable"
[ -x "$binary" ] || fail "Missing executable."
[ "$(binary_hash "$binary")" = "$(record binary_sha256)" ] ||
    fail "Executable differs from the recorded build. Rebuild this profile and configuration."
debug_binary="$app/Contents/MacOS/MacInfo.debug.dylib"
debug_hash=$(record debug_dylib_sha256)
if [ -f "$debug_binary" ]; then
    [ "$configuration" = Debug ] && [ "$(binary_hash "$debug_binary")" = "$debug_hash" ] ||
        fail "Debug dylib differs from the recorded build."
elif [ -n "$debug_hash" ]; then
    fail "Recorded Debug dylib is missing."
fi

read_architectures() {
    if [ "$powerpc_profile" = yes ]; then
        info=$(lipo -info "$1") || fail "Could not read PowerPC architectures."
        found=${info##* are: }
        found=${found##* is architecture: }
        found=${found% }
    else
        found=$(lipo -archs "$1") || fail "Could not read Mach-O architectures."
    fi
    sorted=$(printf '%s\n' $found | LC_ALL=C sort)
    expected=$(printf '%s\n' $slices | LC_ALL=C sort)
    [ "$sorted" = "$expected" ] || fail "Expected $slices. Found $found."
    printf '%s\n' "$found"
}
architectures=$(read_architectures "$binary")
signature=unsigned
if [ "$powerpc_profile" = no ]; then
    codesign --verify --strict --all-architectures "$app" || fail "Signature verification failed."
    signature=verified
fi

verify_macho() {
    artifact=$1
    printf '\n%s\n' "$(basename "$artifact")"
    for slice in $slices; do
        if [ "$powerpc_profile" = yes ]; then
            slice_min=$(slice_deployment "$slice")
            "$root/scripts/verify-leopard-slice.sh" "$artifact" "$slice" "$slice_min"
            case "$profile:$slice" in
                legacy-leopard:i386|legacy-leopard:x86_64) startup=SDK-10.5/crt1.10.5.o ;;
                legacy-tiger:*) startup=SDK-10.4u/crt1.o ;;
                legacy-panther:*|legacy-jaguar:*|legacy-puma:*|legacy-cheetah:*) startup="SDK-$sdk/crt1.o" ;;
                *) startup=SDK-10.5/crt1.o ;;
            esac
            if [ "$sdk_startup" = yes ]; then
                awk -v slice="$slice" '
                    / linker inputs$/ { active = ($1 == slice) }
                    active && /^\[[[:space:]]*1\].*\/usr\/lib\/crt1[.]o$/ { found = 1 }
                    END { exit !found }
                ' "$provenance" || fail "Missing $slice startup in the link map."
            fi
            if [ "$profile" = legacy-tiger ]; then
                [ "$(plist_field "LSMinimumSystemVersionByArchitecture:$slice")" = "$slice_min" ] ||
                    fail "$slice is missing its deployment target in Info.plist."
            fi
            printf 'deployment_flag=%s\nstartup=%s\nsdk=%s\n' "$slice_min" "$startup" "$sdk"
            continue
        fi
        if [ "$historical" = yes ]; then
            load=$(otool -arch "$slice" -l "$artifact" |
                awk '/^Load command/ {legacy=0} $2 == "LC_VERSION_MIN_MACOSX" {legacy=1} legacy')
        else
            load=$(xcrun vtool -arch "$slice" -show-build "$artifact")
        fi
        platform=$(printf '%s\n' "$load" | awk '$1 == "platform" {print $2}')
        minos=$(printf '%s\n' "$load" | awk '$1 == "minos" {print $2}')
        slice_sdk=$(printf '%s\n' "$load" | awk '$1 == "sdk" {print $2}')
        if printf '%s\n' "$load" | grep -q LC_VERSION_MIN_MACOSX; then
            platform=MACOS
            minos=$(printf '%s\n' "$load" | awk '$1 == "version" {print $2}')
        fi
        [ "$platform" = MACOS ] && [ -n "$minos" ] && same_version "$minos" "$deployment" ||
            fail "$slice has unexpected Mach-O platform or minimum: $platform $minos."
        [ -n "$slice_sdk" ] && same_version "$slice_sdk" "$sdk" ||
            fail "$slice has unexpected Mach-O SDK: $slice_sdk, expected $sdk."
        printf '\n%s: macOS minimum %s, SDK %s\n' "$slice" "$minos" "$slice_sdk"
        dependencies=$(otool -arch "$slice" -L "$artifact" | sed '1d')
        [ -n "$dependencies" ] || fail "Unable to read dynamic dependencies for $slice."
        if printf '%s\n' "$dependencies" | grep -Eq 'XCTest|^[[:space:]]*/(Applications|Library|Users)/'; then
            fail "Unexpected development dependency in $(basename "$artifact") ($slice)."
        fi
        if [ "$legacy_profile" = yes ] && printf '%s\n' "$dependencies" | grep -Eq 'libswift|SwiftUI'; then
            fail "Legacy Intel has an unexpected Swift dependency."
        fi
        printf '%s\n' "$dependencies"
        if [ "$legacy_profile" = yes ]; then
            commands=$(otool -arch "$slice" -l "$artifact")
            if [ "$historical" = yes ]; then
                printf '%s\n' "$commands" | awk '
                    $1 == "cmd" && $2 == "LC_UNIXTHREAD" { entry = 1 }
                    $1 == "cmd" && $2 ~ /^LC_(MAIN|BUILD_VERSION|DYLD_CHAINED_FIXUPS|DYLD_EXPORTS_TRIE)$/ { bad = 1 }
                    END { exit !(entry && !bad) }
                ' || fail "$slice has incompatible historical loader commands."
            fi
            strong_metal=$(printf '%s\n' "$commands" |
                awk '$1 == "cmd" {cmd=$2}
                    $1 == "name" && $2 ~ /\/Metal.framework\// && cmd != "LC_LOAD_WEAK_DYLIB" {print $2}')
            [ -z "$strong_metal" ] || fail "$slice must weak-link Metal."
            printf '\nUndefined imports (including Objective-C runtime and weak references):\n'
            undefined=$(nm -arch "$slice" -m -u "$artifact")
            printf '%s\n' "$undefined"
            otool -arch "$slice" -hv "$artifact"
            if [ "$profile" = legacy-snow-leopard ]; then
                if printf '%s\n' "$undefined" | grep -Eq '_objc_(retain|release|storeStrong|autoreleasePool(Push|Pop))([[:space:]]|$)'; then
                    fail "$slice unexpectedly imports ARC ownership helpers."
                fi
                if [ "$slice" = i386 ]; then
                    printf '%s\n' "$commands" | grep -q 'sectname __module_info' ||
                        fail "i386 is missing fragile Objective-C metadata."
                    if printf '%s\n' "$dependencies" | grep -q Metal.framework ||
                        printf '%s\n' "$undefined" | grep -Eq 'objc_class_name_(NSByteCountFormatter|NSDateComponentsFormatter|NSSplitViewController|NSSplitViewItem)'; then
                        fail "i386 imports a framework or class unavailable on Snow Leopard."
                    fi
                fi
            fi
            continue
        fi
        imports=$(xcrun dyld_info -arch "$slice" -imports "$artifact")
        guarded=$(printf '%s\n' "$imports" |
            awk '/SwiftUI(19NavigationSplitView|14LabeledContent|16GroupedFormStyle|6WindowV)/')
        if [ -n "$guarded" ]; then
            if printf '%s\n' "$guarded" | grep -qvF '[weak-import]'; then
                fail "$slice strongly imports a guarded post-Monterey SwiftUI API."
            fi
            printf '\nGuarded SwiftUI imports:\n%s\n' "$guarded"
        fi
    done
}
report=$(mktemp "$reports/.verify.XXXXXX")
trap 'rm -f -- "$report"' EXIT
{
    cat "$provenance"
    printf 'bundle_id=%s\nversion=%s\nbuild=%s\nexecutable=%s\nplist_minimum=%s\narchitectures=%s\n' \
        "$bundle_id" "$version" "$build" "$executable" "$minimum" "$architectures"
    printf 'resources=%s\nsignature=%s\n' "$resources" "$signature"
    verify_macho "$binary"
    if [ -f "$debug_binary" ]; then
        read_architectures "$debug_binary" >/dev/null
        verify_macho "$debug_binary"
    fi
} > "$report"
mv -f -- "$report" "$reports/$configuration-verify.txt"
printf '%s %s: MacInfo %s (%s), %s, macOS %s, SDK %s, signature %s\n' \
    "$profile" "$configuration" "$version" "$build" "$architectures" "$minimum" "$sdk" "$signature"
printf 'Report: %s\n' "$reports/$configuration-verify.txt"
