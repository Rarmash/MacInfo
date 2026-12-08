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
    case "$profile" in
        modern) xcode_major=27; deployment=12.0 ;;
        big-sur) xcode_major=26; deployment=11.0 ;;
        *) fail "Unknown profile '$profile'. Choose modern or big-sur." ;;
    esac
    case "$configuration" in
        Debug|Release) ;;
        *) fail "Unknown configuration '$configuration'. Choose Debug or Release." ;;
    esac
    derived="$root/build/$profile/DerivedData"
    reports="$root/build/$profile/reports"
    app="$derived/Build/Products/$configuration/MacInfo.app"
}

build_arguments() {
    requested_profile=modern
    requested_configuration=$1
    shift
    case "${1:-}" in
        Debug|Release) requested_configuration=$1; shift ;;
        modern|big-sur)
            requested_profile=$1
            shift
            case "${1:-}" in
                Debug|Release) requested_configuration=$1; shift ;;
            esac ;;
        ''|--xcode) ;;
        *) fail "Usage: scripts/$(basename "$0") [modern|big-sur] [Debug|Release] [--xcode PATH]" ;;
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

select_toolchain() {
    selected=${DEVELOPER_DIR:-$(xcode-select -p)}
    case "$selected" in
        *.app|*.app/) selected="${selected%/}/Contents/Developer" ;;
    esac
    [ -x "$selected/usr/bin/xcodebuild" ] ||
        fail "Profile '$profile' needs a full Xcode installation. Set DEVELOPER_DIR or pass --xcode PATH."
    DEVELOPER_DIR=$(CDPATH= cd -- "$selected" && pwd -P)
    export DEVELOPER_DIR
    xcode_info=$(xcodebuild -version) || fail "Unable to run the selected Xcode."
    xcode_version=$(printf '%s\n' "$xcode_info" | awk '/^Xcode / {print $2}')
    case "$xcode_version" in
        "$xcode_major".*) ;;
        *) fail "Profile '$profile' requires Xcode $xcode_major. Selected Xcode is $xcode_version. Set DEVELOPER_DIR or pass --xcode PATH." ;;
    esac

    host=$(sw_vers -productVersion)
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

    sdk_path=$(xcrun --sdk macosx --show-sdk-path) || fail "macOS SDK unavailable in the selected Xcode."
    sdk_version=$(xcrun --sdk macosx --show-sdk-version) || fail "Unable to read the selected macOS SDK version."
    case "$sdk_path" in
        "$DEVELOPER_DIR"/Platforms/MacOSX.platform/Developer/SDKs/*) ;;
        *) fail "The SDK must come from the selected full Xcode installation." ;;
    esac
    if [ "$profile" = modern ]; then
        case "$sdk_version" in
            27.*) ;;
            *) fail "Profile modern requires a bundled macOS 27 SDK. Detected $sdk_version." ;;
        esac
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
    for slice in arm64 x86_64; do
        case "$sdk_archs" in
            *\""$slice"\"*) ;;
            *) fail "The selected SDK lacks $slice." ;;
        esac
    done
    swift_info=$(xcrun --sdk macosx swiftc --version) || fail "Swift compiler unavailable."
    clang_info=$(xcrun --sdk macosx clang --version) || fail "Clang compiler unavailable."
    xcode_build=$(printf '%s\n' "$xcode_info" | awk '/^Build version / {print $3}')
}

binary_hash() {
    shasum -a 256 < "$1" | awk '{ print $1 }'
}
