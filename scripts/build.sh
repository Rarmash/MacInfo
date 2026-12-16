#!/bin/sh
set -eu
case "${1:-}" in classic-fat) exec "$(dirname -- "$0")/classic-fat.sh" build "$@" ;; esac
case "${1:-}" in classic-ppc|classic-68k|classic-early-68k) exec "$(dirname -- "$0")/classic.sh" build "$@" ;; esac
. "$(dirname -- "$0")/profile.sh"
build_arguments Release "$@"
select_toolchain
commit=$(git -C "$root" rev-parse HEAD)
worktree=clean
[ -z "$(git -C "$root" status --porcelain)" ] || worktree=dirty

if [ "$legacy_profile" = yes ]; then
    . "$root/scripts/legacy-intel.sh"
    build_legacy_app
else
    profile_xcodebuild -project "$project" -scheme MacInfo -sdk macosx \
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
    if [ "$powerpc_profile" = yes ]; then
        if [ "$pre_tiger" = yes ]; then
            if [ "$profile" = legacy-cheetah ]; then
                printf 'sdk_origin=reconstructed Cheetah 4Q12 system and March 2001 Developer Tools\n'
            else
                printf 'sdk_origin=Xcode %s (%s)\n' "$xcode_version" "$xcode_build"
            fi
        else
            printf 'sdk_origin=Xcode 3.1.4 (9M2809)\n'
        fi
        if [ "$sdk_startup" = yes ]; then
            printf 'tiger_ppc_linker_sha256=%s\n' "$(binary_hash "$MACINFO_TIGER_PPC_LD")"
            printf 'tiger_startup_sha256=%s\n' "$(binary_hash "$sdk_path/usr/lib/crt1.o")"
            for slice in $slices; do
                printf '\n%s linker inputs\n' "$slice"
                sed -n '/^# Object files:/,/^# Sections:/{ /^# Sections:/!p; }' "$slice_dir/MacInfo-$slice.map"
            done
        fi
        printf 'ppc_compiler=%s\n' "$("$MACINFO_PPC_GCC/xgcc" --version | sed -n '1p')"
        printf 'ppc_linker=%s\n' "$("$MACINFO_PPC_XTOOLS/ld" -v 2>&1 | sed -n '1p')"
        if [ "$pre_tiger" = no ]; then
            printf 'intel_linker=%s\n' "$("$toolchain/bin/ld" -v 2>&1 | sed -n '1p')"
        fi
    fi
} > "$metadata"
mv -f -- "$metadata" "$reports/$configuration-build.txt"
"$root/scripts/verify.sh" "$profile" "$configuration"
printf '%s\n' "$app"
