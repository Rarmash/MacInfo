#!/bin/sh
# Run on a historical Mac or guest with a working Apple GCC driver.
set -eu
[ "$#" -eq 3 ] || { echo "Usage: $0 GCC SDK NEW_OUTPUT_DIRECTORY" >&2; exit 2; }
source_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
compiler=$1
sdk=$2
case "$compiler:$sdk" in /*:/*) ;; *) echo "Use absolute GCC and SDK paths." >&2; exit 2 ;; esac
"$compiler" --version
mkdir "$3"
cd "$3"
printf 'int main(void) { return 0; }\n' >Probe.c
for target in ppc ppc64; do
    "$compiler" -v -arch "$target" -isysroot "$sdk" -mmacosx-version-min=10.5 Probe.c -o "$target-c"
    bundle="Probe-$target.app"
    mkdir -p "$bundle/Contents/MacOS"
    binary="$bundle/Contents/MacOS/Probe"
    "$compiler" -v -arch "$target" -isysroot "$sdk" -mmacosx-version-min=10.5 \
        "$source_dir/Probe.m" -framework Cocoa -framework CoreFoundation -framework ApplicationServices \
        -framework IOKit -framework DiskArbitration -framework OpenGL -o "$binary"
    cat >"$bundle/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>org.macinfo.LeopardProbe</string>
<key>CFBundleExecutable</key><string>Probe</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>LSMinimumSystemVersion</key><string>10.5</string>
</dict></plist>
PLIST
    file "$binary"
    lipo -archs "$binary"
    otool -hv "$binary"
    otool -l "$binary"
    otool -L "$binary"
    nm -m -u "$binary"
done
