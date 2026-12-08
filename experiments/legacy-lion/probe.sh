#!/bin/sh
# A build and import probe. Use a new output directory for each toolchain.
set -eu

if [ "$#" -ne 4 ]; then
    echo "Usage: $0 CLANG LINKER SDK NEW_OUTPUT_DIRECTORY" >&2
    exit 2
fi
compiler=$1
linker=$2
sdk=$3
output=$4
for path in "$compiler" "$sdk"; do
    case "$path" in
        /*) ;;
        *) echo "Use absolute compiler, linker and SDK paths." >&2; exit 2 ;;
    esac
done
case "$linker" in
    -) linker_flag= ;;
    /*) linker_flag="--ld-path=$linker" ;;
    *) echo "Use an absolute linker path or - for the compiler default." >&2; exit 2 ;;
esac
mkdir "$output"
cd "$output"

cat > c.c <<'SOURCE'
int main(void) { return 0; }
SOURCE
cat > objc.m <<'SOURCE'
#import <objc/runtime.h>
int main(void) { return objc_getClass("NSObject") == Nil; }
SOURCE
cat > foundation.m <<'SOURCE'
#import <Foundation/Foundation.h>
int main(void) {
    @autoreleasepool {
        NSString *text = @"Foundation";
        return text.length != 10 || !NSClassFromString(@"NSString");
    }
}
SOURCE
cat > appkit-basic.m <<'SOURCE'
#import <AppKit/AppKit.h>
int main(void) { return [NSView class] == Nil; }
SOURCE
cat > arc.m <<'SOURCE'
#import <AppKit/AppKit.h>
#import <CoreFoundation/CoreFoundation.h>
#import <Metal/Metal.h>
int main(void) {
    @autoreleasepool {
        NSString *text = CFBridgingRelease(CFStringCreateCopy(kCFAllocatorDefault, CFSTR("AppKit")));
        if ([NSView class] == Nil || !NSClassFromString(@"NSString") || ![text isEqualToString:@"AppKit"]) return 1;
        if (@available(macOS 10.11, *)) {
            if (&MTLCopyAllDevices != NULL) (void)MTLCopyAllDevices();
        }
        if (@available(macOS 10.8, *)) {
            if (![NSByteCountFormatter stringFromByteCount:1024 countStyle:NSByteCountFormatterCountStyleMemory]) return 2;
        }
    }
    return 0;
}
SOURCE

build() {
    stage=$1
    shift
    if [ -n "$linker_flag" ]; then set -- "$linker_flag" "$@"; fi
    "$compiler" -target x86_64-apple-macos10.7 -isysroot "$sdk" \
        -Werror=unguarded-availability -Wl,-fatal_warnings "$@" -o "$stage"
    printf '\n%s\n' "$stage"
    lipo -archs "$stage"
    otool -l "$stage"
    otool -L "$stage"
    nm -m -u "$stage"
}
printf 'compiler=%s\nlinker=%s\nsdk=%s\ntarget=x86_64-apple-macos10.7\narc_object_link=%s\n' \
    "$compiler" "$linker" "$sdk" "${PROBE_ARC_OBJECT_LINK:-0}"
"$compiler" --version
build c c.c
build objc objc.m -lobjc
build foundation foundation.m -framework Foundation
build appkit-basic appkit-basic.m -framework AppKit
if [ "${PROBE_ARC_OBJECT_LINK:-0}" = 1 ]; then
    # Diagnostic only. Exercise the generated ARC imports without the driver's
    # automatic libarclite injection. Historical runtime evidence is separate.
    "$compiler" -target x86_64-apple-macos10.7 -isysroot "$sdk" \
        -Werror=unguarded-availability -fobjc-arc -c arc.m -o arc.o
    nm -m -u arc.o
    set -- arc.o -lobjc
else
    set -- arc.m -fobjc-arc
fi
build arc "$@" -framework AppKit -framework Foundation -framework CoreFoundation -weak_framework Metal

# An executable with LC_MAIN will not launch on Lion. Also reject newer
# required dyld commands and any strong dependency on Metal.
for stage in c objc foundation appkit-basic arc; do
    [ "$(lipo -archs "$stage")" = x86_64 ]
    otool -l "$stage" | awk '
        $1 == "cmd" { cmd = $2 }
        cmd == "LC_VERSION_MIN_MACOSX" && $1 == "version" && $2 == "10.7" { minimum = 1 }
        cmd == "LC_UNIXTHREAD" { entry = 1 }
        cmd ~ /^LC_(MAIN|BUILD_VERSION|DYLD_CHAINED_FIXUPS|DYLD_EXPORTS_TRIE)$/ { bad = 1 }
        $1 == "name" && $2 ~ /\/Metal.framework\// && cmd != "LC_LOAD_WEAK_DYLIB" { bad = 1 }
        END { exit !(minimum && entry && !bad) }
    ' || { echo "Rejected $stage load commands for Lion." >&2; exit 1; }
done

otool -l arc | awk '
    $1 == "cmd" { cmd = $2 }
    $1 == "name" && $2 ~ /\/Metal.framework\// && cmd == "LC_LOAD_WEAK_DYLIB" { found = 1 }
    END { exit !found }
'
nm -m -u arc | awk '/weak external _MTLCopyAllDevices / { found = 1 } END { exit !found }'

mkdir -p Probe.app/Contents/MacOS
cp arc Probe.app/Contents/MacOS/Probe
cat > Probe.app/Contents/Info.plist <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>org.macinfo.LionProbe</string>
<key>CFBundleExecutable</key><string>Probe</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>LSMinimumSystemVersion</key><string>10.7</string>
</dict></plist>
PLIST
plutil -lint Probe.app/Contents/Info.plist
codesign --force --sign - Probe.app
codesign --verify --strict Probe.app
