#!/bin/sh
# Probe compiler output with explicit Leopard startup objects and target libraries.
set -eu
[ "$#" -eq 4 ] || { echo "Usage: $0 GCC_BUILD_GCC_DIR XTOOLS_BIN SDK NEW_OUTPUT_DIRECTORY" >&2; exit 2; }
source_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
gcc=$1
tools=$2
sdk=$3
for path in "$gcc" "$tools" "$sdk"; do
    case "$path" in /*) ;; *) echo "Use absolute paths." >&2; exit 2 ;; esac
done
mkdir "$4"
cd "$4"
printf 'int main(void) { return 0; }\n' >Probe.c
"$gcc/xgcc" -B"$gcc/" --version
file "$gcc/xgcc" "$gcc/cc1" "$gcc/cc1obj" "$tools/ld"
for slice in ppc ppc64; do
    case "$slice" in
        ppc) bits=32; cpu=powerpc ;;
        ppc64) bits=64; cpu=powerpc64 ;;
    esac
    "$gcc/xgcc" -B"$gcc/" -isysroot "$sdk" -mmacosx-version-min=10.5 \
        -m"$bits" -mcpu="$cpu" -S Probe.c -o "$slice-c.s"
    "$gcc/xgcc" -B"$gcc/" -isysroot "$sdk" -mmacosx-version-min=10.5 \
        -m"$bits" -mcpu="$cpu" -fnext-runtime -S "$source_dir/Probe.m" -o "$slice-objc.s"
    "$tools/$slice/as" -arch "$slice" -o "$slice-c.o" "$slice-c.s"
    "$tools/$slice/as" -arch "$slice" -o "$slice-objc.o" "$slice-objc.s"
    "$tools/ld" -arch "$slice" -macosx_version_min 10.5 -syslibroot "$sdk" \
        "$sdk/usr/lib/crt1.o" "$slice-c.o" -lSystem -o "$slice-c"
    "$tools/ld" -arch "$slice" -macosx_version_min 10.5 -syslibroot "$sdk" \
        "$sdk/usr/lib/crt1.o" "$slice-objc.o" -lSystem -lobjc \
        -framework Cocoa -framework CoreFoundation -framework ApplicationServices \
        -framework IOKit -framework DiskArbitration -framework OpenGL -o "$slice-objc"
    for binary in "$slice-c" "$slice-objc"; do
        file "$binary"
        "$tools/otool" -hv "$binary"
        "$tools/otool" -L "$binary"
        "$tools/otool" -l "$binary"
        "$tools/nm" -m -u "$binary"
    done
done

mkdir -p Probe.app/Contents/MacOS
"$tools/lipo" -create ppc-objc ppc64-objc -output Probe.app/Contents/MacOS/Probe
"$tools/lipo" -info Probe.app/Contents/MacOS/Probe
cat >Probe.app/Contents/Info.plist <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>org.macinfo.LeopardCrossProbe</string>
<key>CFBundleExecutable</key><string>Probe</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>LSMinimumSystemVersion</key><string>10.5</string>
</dict></plist>
PLIST
plutil -lint Probe.app/Contents/Info.plist
