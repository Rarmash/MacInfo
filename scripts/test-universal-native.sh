#!/bin/bash
# Native selector + exec smoke. No project payload, GUI, Rosetta install or network.
set -euo pipefail

root=$(cd -- "$(dirname -- "$0")/.." && pwd)
expected=${1:?Usage: scripts/test-universal-native.sh arm64|x86_64}
case "$expected" in
    arm64) other=x86_64 ;;
    x86_64) other=arm64 ;;
    *) exit 2 ;;
esac
test "$(uname -m)" = "$expected"
version=$(sw_vers -productVersion)
case "$version" in 26.*|27.*) ;; *) echo "Unexpected test host macOS $version" >&2; exit 1 ;; esac
printf 'host_os=%s\nhost_arch=%s\n' "$version" "$expected"
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT

make_plist() {
    cat > "$1/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>MacInfo</string>
<key>CFBundleIdentifier</key><string>$2</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
</dict></plist>
PLIST
}

app="$stage/distribution with spaces/MacInfo.app"
helper="$app/Contents/Helpers/modern.app"
launcher="$app/Contents/MacOS/MacInfo"
payload="$helper/Contents/MacOS/MacInfo"
bridge="$app/Contents/MacOS/MacInfoGUIBridge"
mkdir -p "$(dirname "$launcher")" "$(dirname "$payload")"
make_plist "$app" ru.rarmash.macinfo.fixture
make_plist "$helper" ru.rarmash.macinfo.fixture.modern

cat > "$stage/marker.c" <<'C'
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv)
{
#if defined(__aarch64__)
    const char *architecture = "arm64";
#elif defined(__x86_64__)
    const char *architecture = "x86_64";
#else
#error Unexpected marker architecture
#endif
    if ((argc != 2 && argc != 3) || strcmp(argv[1], "fixture argument with spaces"))
        return 36;
    if (argc == 3) {
        FILE *marker = fopen(argv[2], "w");
        if (!marker) return 35;
        fprintf(marker, "fixture_exec=%s\n", architecture);
        if (fclose(marker) != 0) return 35;
    }
    printf("fixture_exec=%s\n", architecture);
    return 37;
}
C

"$root/scripts/build-universal-launcher.sh" "$launcher" "$bridge"
xcrun clang -arch "$expected" -Os -Wall -Wextra -Werror "$stage/marker.c" -o "$stage/native-slice"
xcrun clang -arch "$other" -Os -Wall -Wextra -Werror "$stage/marker.c" -o "$stage/wrong-slice"
xcrun lipo -create -output "$payload" "$stage/native-slice" "$stage/wrong-slice"

# Sign inside out. This is an ad hoc local verification, not Gatekeeper/notarization.
codesign --force --sign - --timestamp=none "$helper"
codesign --force --sign - --timestamp=none --identifier org.macinfo.dispatcher.gui "$bridge"
codesign --force --sign - --timestamp=none "$app"
codesign --verify --deep --strict --all-architectures "$app"
ditto -c -k --sequesterRsrc --keepParent "$app" "$stage/MacInfo.zip"
ditto -x -k "$stage/MacInfo.zip" "$stage/unpacked"
app="$stage/unpacked/MacInfo.app"
launcher="$app/Contents/MacOS/MacInfo"
payload="$app/Contents/Helpers/modern.app/Contents/MacOS/MacInfo"
codesign --verify --deep --strict --all-architectures "$app"
bridge="$app/Contents/MacOS/MacInfoGUIBridge"
status=0
"$bridge" relative/path >"$stage/bridge-invalid.txt" 2>&1 || status=$?
test "$status" -eq 70
grep -Fx 'MacInfo: invalid GUI bridge invocation.' "$stage/bridge-invalid.txt"
# Test the real no-argument branch without opening UI. The bridge must
# fail closed instead of silently choosing a second method when missing.
mv "$bridge" "$stage/staged-bridge"
status=0
"$launcher" >"$stage/bridge-missing.txt" 2>&1 || status=$?
mv "$stage/staged-bridge" "$bridge"
test "$status" -eq 70
grep -F 'MacInfo: missing or invalid GUI bridge' "$stage/bridge-missing.txt"
shasum -a 256 "$stage/MacInfo.zip"

"$launcher" --macinfo-check > "$stage/check.txt"
cat "$stage/check.txt"
grep -Fx 'profile=modern' "$stage/check.txt"
if grep -q '^fixture_exec=' "$stage/check.txt"; then
    echo 'Diagnostic unexpectedly executed the fixture' >&2
    exit 1
fi

status=0
"$launcher" 'fixture argument with spaces' > "$stage/exec.txt" || status=$?
test "$status" -eq 37
grep -Fx "fixture_exec=$expected" "$stage/exec.txt"
printf 'fixture_exit=%s\narchive_round_trip=verified\n' "$status"

if [[ "$expected" == arm64 ]] && /usr/sbin/pkgutil --pkg-info com.apple.pkg.RosettaUpdateAuto >/dev/null 2>&1; then
    /usr/bin/arch -x86_64 "$launcher" --macinfo-check | grep -Fx 'profile=modern'
    status=0
    /usr/bin/arch -x86_64 "$launcher" 'fixture argument with spaces' > "$stage/translated.txt" || status=$?
    test "$status" -eq 37
    grep -Fx 'fixture_exec=x86_64' "$stage/translated.txt"
else
    echo 'rosetta=not-tested'
fi


# Open through Launch Services when the hosted environment permits it.
# A returned open status is not evidence; the app must write the marker.
# No user GUI, Apple events, window or Dock behavior is inferred.
marker="$stage/launchservices.txt"
if /usr/bin/open -n -a "$app" --args 'fixture argument with spaces' "$marker"; then
    for attempt in 1 2 3 4 5; do
        [[ ! -s "$marker" ]] || break
        sleep 1
    done
fi
if [[ -s "$marker" ]] && grep -Fx "fixture_exec=$expected" "$marker"; then
    echo 'launchservices=verified-with-fixture'
else
    echo 'launchservices=not-verified'
fi

# Deliberately break the disposable unpacked fixture. Check selector refusal,
# not Gatekeeper or code-signature rejection.
reject() {
    local reason=$1
    if "$launcher" --macinfo-check > "$stage/reject.txt" 2>&1; then
        printf 'Unexpected success: %s\n' "$reason" >&2
        cat "$stage/reject.txt" >&2
        exit 1
    fi
    printf 'rejected=%s\n' "$reason"
    cat "$stage/reject.txt"
}

rm -- "$payload"
reject missing
cp "$stage/wrong-slice" "$payload"
reject wrong-architecture
printf 'This is not a Mach-O file.\n' > "$payload"
chmod +x "$payload"
reject corrupt

rm -- "$payload"
ln -s "$stage/native-slice" "$payload"
reject symlink
