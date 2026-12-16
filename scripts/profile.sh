# Shared profile settings. Source from a script in this directory.
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
project="$root/platforms/modern-macos/MacInfo.xcodeproj"

fail() {
    printf '%s: %s\n' "$(basename "$0")" "$*" >&2
    exit 1
}

select_profile() {
    profile=$1
    configuration=$2
    slices="arm64 x86_64"
    archive_arch=universal
    legacy_profile=no
    historical=no
    powerpc_profile=no
    sdk_startup=no
    pre_tiger=no
    resources="AppIcon.icns Assets.car"
    case "$profile" in
        legacy-leopard)
            legacy_profile=yes; historical=yes; powerpc_profile=yes; deployment=10.5
            slices="i386 x86_64 ppc ppc64"; archive_arch=universal; resources=AppIcon.icns ;;
        legacy-tiger)
            legacy_profile=yes; historical=yes; powerpc_profile=yes; sdk_startup=yes; deployment=10.4
            slices="i386 ppc"; resources=AppIcon.icns ;;
        legacy-panther|legacy-jaguar|legacy-puma|legacy-cheetah)
            legacy_profile=yes; historical=yes; powerpc_profile=yes; sdk_startup=yes; pre_tiger=yes
            slices=ppc; archive_arch=ppc; resources=AppIcon.icns
            case "$profile" in
                legacy-panther) deployment=10.3.9 ;;
                legacy-jaguar) deployment=10.2.8 ;;
                legacy-puma) deployment=10.1.5 ;;
                legacy-cheetah) deployment=10.0.4 ;;
            esac ;;
        modern) xcode_major=27; deployment=12.0 ;;
        big-sur) xcode_major=26; deployment=11.0 ;;
        legacy-intel|legacy-intel-local|legacy-lion|legacy-snow-leopard)
            legacy_profile=yes
            slices=x86_64; archive_arch=x86_64; resources=AppIcon.icns
            if [ "$profile" = legacy-snow-leopard ]; then
                historical=yes; xcode_major=9; deployment=10.6
                slices="i386 x86_64"; archive_arch=universal
            elif [ "$profile" = legacy-lion ]; then historical=yes; xcode_major=9; deployment=10.7
            elif [ "$profile" = legacy-intel ]; then xcode_major=16; deployment=10.13
            else xcode_major=27; deployment=12.0
            fi ;;
        *) fail "Unknown profile '$profile'. Choose modern, big-sur, legacy-intel, legacy-intel-local, legacy-lion, legacy-snow-leopard, legacy-leopard, legacy-tiger, legacy-panther legacy-jaguar legacy-puma or legacy-cheetah." ;;
    esac
    case "$configuration" in
        Debug|Release) ;;
        *) fail "Unknown configuration '$configuration'. Choose Debug or Release." ;;
    esac
    derived="$root/build/$profile/DerivedData"
    reports="$root/build/$profile/reports"
    app="$derived/Build/Products/$configuration/MacInfo.app"
}

# The shared Xcode project defaults to Standalone Modern. Keep the
# experimental Big Sur package on its own published version line.
profile_xcodebuild() {
    if [ "$profile" = big-sur ]; then
        set -- "$@" MARKETING_VERSION=0.7.2 CURRENT_PROJECT_VERSION=26
    fi
    xcodebuild "$@"
}

build_arguments() {
    requested_profile=modern
    requested_configuration=$1
    shift
    case "${1:-}" in
        Debug|Release) requested_configuration=$1; shift ;;
        modern|big-sur|legacy-intel|legacy-intel-local|legacy-lion|legacy-snow-leopard|legacy-leopard|legacy-tiger|legacy-panther|legacy-jaguar|legacy-puma|legacy-cheetah)
            requested_profile=$1
            shift
            case "${1:-}" in
                Debug|Release) requested_configuration=$1; shift ;;
            esac ;;
        ''|--xcode) ;;
        *) fail "Usage: scripts/$(basename "$0") [PROFILE] [Debug|Release] [--xcode PATH]" ;;
    esac
    if [ "${1:-}" = --xcode ] && [ "$#" -eq 2 ] && [ -n "$2" ]; then
        DEVELOPER_DIR=$2
        shift 2
    fi
    [ "$#" -eq 0 ] || fail "Expected --xcode PATH after the profile and configuration."
    select_profile "$requested_profile" "$requested_configuration"
}

# Accept 12.0 and 12.0.0 as the same version.
version_is_at_least() {
    awk -v actual="$1" -v minimum="$2" 'BEGIN {
        split(actual, a, "."); split(minimum, b, ".");
        for (i = 1; i <= 3; i++) {
            if (a[i]+0 > b[i]+0) exit 0;
            if (a[i]+0 < b[i]+0) exit 1;
        }
        exit 0
    }'
}

same_version() {
    version_is_at_least "$1" "$2" && version_is_at_least "$2" "$1"
}

select_lion_toolchain() {
    version_plist="$DEVELOPER_DIR/../version.plist"
    [ -f "$version_plist" ] || fail "Missing Xcode 9.4.1 Contents/version.plist."
    xcode_version=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$version_plist")
    xcode_build=$(/usr/libexec/PlistBuddy -c 'Print :ProductBuildVersion' "$version_plist")
    [ "$xcode_version" = 9.4.1 ] && [ "$xcode_build" = 9F2000 ] ||
        fail "$profile requires Xcode 9.4.1 (9F2000)."
    sdk_path="$DEVELOPER_DIR/Platforms/MacOSX.platform/Developer/SDKs/MacOSX10.13.sdk"
    [ -f "$sdk_path/SDKSettings.plist" ] && [ -d "$sdk_path/usr/include" ] ||
        fail "Missing complete MacOSX10.13.sdk; keep the MacOSX.sdk target of the versioned symlink."
    sdk_version=$(/usr/libexec/PlistBuddy -c 'Print :Version' "$sdk_path/SDKSettings.plist")
    [ "$sdk_version" = 10.13 ] || fail "$profile requires the bundled SDK 10.13."
    toolchain="$DEVELOPER_DIR/Toolchains/XcodeDefault.xctoolchain/usr"
    legacy_clang="$toolchain/bin/clang"
    [ -x "$legacy_clang" ] && [ -x "$toolchain/bin/ld" ] &&
        [ -f "$toolchain/lib/arc/libarclite_macosx.a" ] ||
        fail "The original Clang, ld and libarclite must remain in the extracted Xcode."
    [ -f "$toolchain/lib/libtapi.dylib" ] && [ -f "$toolchain/lib/libswiftDemangle.dylib" ] ||
        fail "Original Xcode ld requires libtapi.dylib and libswiftDemangle.dylib in its adjacent usr/lib."
    clang_info=$("$legacy_clang" --version) || fail "Cannot run the original Intel Clang. On Apple Silicon this requires Rosetta."
    swift_info=none
}

slice_deployment() {
    case "$profile:$1" in
        legacy-tiger:i386) printf '10.4.4\n' ;;
        *) printf '%s\n' "$deployment" ;;
    esac
}

select_powerpc_tools() {
    : "${MACINFO_PPC_XTOOLS:?Set MACINFO_PPC_XTOOLS to the XTools bin directory}"
    for utility in ld as lipo otool nm; do
        [ -x "$MACINFO_PPC_XTOOLS/$utility" ] || fail "Missing XTools $utility."
    done
    PATH="$MACINFO_PPC_XTOOLS:$PATH"
    export PATH
}

select_toolchain() {
    if [ "$powerpc_profile" = yes ]; then
        select_powerpc_tools
        : "${MACINFO_PPC_GCC:?Set MACINFO_PPC_GCC to the built GCC directory containing xgcc}"
        set -- ""
        if [ "$profile" = legacy-leopard ]; then
            : "${MACINFO_PPC_SDK:?Set MACINFO_PPC_SDK to MacOSX10.5.sdk}"
            leopard_sdk=$MACINFO_PPC_SDK
            test -f "$leopard_sdk/usr/lib/crt1.o" || fail "Missing SDK startup object."
            sdk_version=$(/usr/libexec/PlistBuddy -c 'Print :Version' "$leopard_sdk/SDKSettings.plist")
            same_version "$sdk_version" 10.5 || fail "legacy-leopard requires SDK 10.5."
            set -- "" ppc64/
        fi
        for multilib do
            [ -f "$MACINFO_PPC_GCC/${multilib}libgcc.a" ] &&
                [ -f "$MACINFO_PPC_GCC/${multilib}libef_ppc.a" ] || fail "Missing target runtime archives."
        done
    fi
    if [ "$pre_tiger" = yes ]; then
        case "$profile" in
            legacy-panther) sdk_path=${MACINFO_PANTHER_SDK:?Set MACINFO_PANTHER_SDK to MacOSX10.3.9.sdk} ;;
            legacy-cheetah) sdk_path=${MACINFO_CHEETAH_SYSROOT:?Set MACINFO_CHEETAH_SYSROOT to reconstructed 4Q12 tree} ;;
            legacy-puma) sdk_path=${MACINFO_PUMA_SDK:?Set MACINFO_PUMA_SDK to MacOSX10.1.5.sdk} ;;
            legacy-jaguar) sdk_path=${MACINFO_JAGUAR_SDK:?Set MACINFO_JAGUAR_SDK to MacOSX10.2.8.sdk} ;;
        esac
        : "${MACINFO_TIGER_PPC_LD:?Set MACINFO_TIGER_PPC_LD to the patched PowerPC linker}"
        [ -x "$MACINFO_TIGER_PPC_LD" ] && [ -f "$sdk_path/usr/lib/crt1.o" ] &&
            [ -d "$sdk_path/usr/include" ] || fail "Missing patched linker or historical headers."
        if [ "$profile" = legacy-cheetah ]; then
            system_plist="$sdk_path/System/Library/CoreServices/SystemVersion.plist"
            [ "$(/usr/libexec/PlistBuddy -c 'Print :ProductBuildVersion' "$system_plist")" = 4Q12 ] ||
                fail "Cheetah requires the reconstructed 4Q12 system."
        else
            [ "$(basename "$sdk_path")" = "MacOSX$deployment.sdk" ] || fail "Unexpected SDK."
        fi
        sdk_version=$deployment
        xcode_version=2.5
        xcode_build=8M2558
        if [ "$profile" = legacy-puma ]; then xcode_version=1.5; xcode_build=7K571; fi
        if [ "$profile" = legacy-cheetah ]; then xcode_version=none; xcode_build=4Q12; fi
        clang_info=none
        swift_info=none
        return
    fi
    selected=${DEVELOPER_DIR:-$(xcode-select -p)}
    case "$selected" in
        *.app|*.app/) selected="${selected%/}/Contents/Developer" ;;
    esac
    [ -d "$selected" ] ||
        fail "Profile '$profile' needs an Xcode Developer directory. Set DEVELOPER_DIR or pass --xcode PATH."
    DEVELOPER_DIR=$(CDPATH= cd -- "$selected" && pwd -P)
    if [ "$historical" = yes ]; then
        leopard_sdk=${leopard_sdk:-}
        select_lion_toolchain
        if [ "$profile" = legacy-leopard ]; then
            sdk_path=$leopard_sdk
            sdk_version=10.5
        elif [ "$profile" = legacy-tiger ]; then
            : "${MACINFO_TIGER_SDK:?Set MACINFO_TIGER_SDK to MacOSX10.4u.sdk}"
            : "${MACINFO_TIGER_PPC_LD:?Set MACINFO_TIGER_PPC_LD to the patched Tiger linker}"
            [ -x "$MACINFO_TIGER_PPC_LD" ] || fail "Missing patched Tiger PowerPC linker."
            sdk_path=$MACINFO_TIGER_SDK
            sdk_version=$(/usr/libexec/PlistBuddy -c 'Print :Version' "$sdk_path/SDKSettings.plist")
            same_version "$sdk_version" 10.4 || fail "legacy-tiger requires SDK 10.4u."
        fi
        return
    fi
    [ -x "$DEVELOPER_DIR/usr/bin/xcodebuild" ] ||
        fail "Profile '$profile' needs a full Xcode installation. Set DEVELOPER_DIR or pass --xcode PATH."
    export DEVELOPER_DIR
    xcode_info=$(xcodebuild -version) || fail "Unable to run the selected Xcode."
    xcode_version=$(printf '%s\n' "$xcode_info" | awk '/^Xcode / {print $2}')
    case "$xcode_version" in
        "$xcode_major".*) ;;
        *) fail "Profile '$profile' requires Xcode $xcode_major. Selected Xcode is $xcode_version. Set DEVELOPER_DIR or pass --xcode PATH." ;;
    esac

    host=$(sw_vers -productVersion)
    sdk_name=macosx
    if [ "$profile" = big-sur ]; then
        case "$xcode_version" in
            26.5|26.5.*|26.6|26.6.*) ;;
            *) fail "The big-sur profile is configured for Xcode 26.5 or 26.6 with SDK 26.5." ;;
        esac
        case "$host" in
            26.*) version_is_at_least "$host" 26.2 || fail "Use a macOS Tahoe host at version 26.2 or newer for Xcode $xcode_version." ;;
            *) fail "Xcode $xcode_version requires a supported Tahoe 26.2–26.x host for this profile. Detected macOS $host." ;;
        esac
    fi

    sdk_path=$(xcrun --sdk "$sdk_name" --show-sdk-path) || fail "macOS SDK unavailable in the selected Xcode."
    sdk_version=$(xcrun --sdk "$sdk_name" --show-sdk-version) || fail "Unable to read the selected macOS SDK version."
    case "$sdk_path" in
        "$DEVELOPER_DIR"/Platforms/MacOSX.platform/Developer/SDKs/*) ;;
        *) fail "The SDK must come from the selected full Xcode installation." ;;
    esac
    if [ "$profile" = modern ] || [ "$profile" = legacy-intel-local ]; then
        case "$sdk_version" in
            27.*) ;;
            *) fail "Profile modern requires a bundled macOS 27 SDK. Detected $sdk_version." ;;
        esac
    elif [ "$profile" = legacy-intel ]; then
        same_version "$xcode_version" 16.4 && same_version "$sdk_version" 15.5 ||
            fail "legacy-intel requires Xcode 16.4 with SDK 15.5."
    else
        same_version "$sdk_version" 26.5 || fail "Profile big-sur requires the bundled macOS 26.5 SDK. Detected $sdk_version."
    fi

    sdk_settings="$sdk_path/SDKSettings.json"
    sdk_field() { plutil -extract "SupportedTargets.macosx.$1" raw -o - "$sdk_settings"; }
    sdk_min=$(sdk_field MinimumDeploymentTarget) || fail "Unable to read SDK deployment metadata."
    sdk_max=$(sdk_field MaximumDeploymentTarget) || fail "Unable to read SDK deployment metadata."
    if ! version_is_at_least "$deployment" "$sdk_min" || ! version_is_at_least "$sdk_max" "$deployment"; then
        fail "macOS SDK $sdk_version declares $sdk_min–$sdk_max. Profile '$profile' needs $deployment."
    fi
    sdk_archs=$(plutil -extract SupportedTargets.macosx.Archs json -o - "$sdk_settings") ||
        fail "Unable to read architectures from SDK metadata."
    for slice in $slices; do
        case "$sdk_archs" in
            *\""$slice"\"*) ;;
            *) fail "The selected SDK lacks $slice." ;;
        esac
    done
    swift_info=none
    if [ "$archive_arch" = universal ]; then
        swift_info=$(xcrun --sdk "$sdk_name" swiftc --version) || fail "Swift compiler unavailable."
    fi
    clang_info=$(xcrun --sdk "$sdk_name" clang --version) || fail "Clang compiler unavailable."
    xcode_build=$(printf '%s\n' "$xcode_info" | awk '/^Build version / {print $3}')
}

binary_hash() {
    shasum -a 256 < "$1" | awk '{ print $1 }'
}
