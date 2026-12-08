# The Objective-C implementation uses Apple Clang directly. No project generator is required.
legacy_sources="$root/platforms/legacy-intel"

compile_legacy() {
    compile_arch=$1
    shift
    if [ "$profile" = legacy-leopard ]; then
        compile_leopard "$compile_arch" "$@"
        return
    fi
    optimization=-O2
    if [ "$configuration" = Debug ]; then optimization=-O0; fi
    if [ "$compile_arch" != i386 ] && [ -f "$sdk_path/System/Library/Frameworks/Metal.framework/Headers/Metal.h" ]; then
        set -- -weak_framework Metal "$@"
    else
        set -- -DMI_DISABLE_METAL=1 "$@"
    fi
    legacy_clang=${legacy_clang:-$(xcrun --sdk "$sdk_name" -f clang)}
    if [ "$profile" = legacy-snow-leopard ]; then
        set -- -fno-objc-arc "$@"
    else
        set -- -fobjc-arc "$@"
    fi
    "$legacy_clang" -arch "$compile_arch" -isysroot "$sdk_path" -mmacosx-version-min="$deployment" \
        -std=gnu11 -Wall -Wextra -Werror=unguarded-availability \
        "$optimization" -g -framework Cocoa -framework IOKit -framework CoreGraphics \
        -framework DiskArbitration -framework OpenGL \
        "$legacy_sources/Models/Snapshot.m" "$legacy_sources/Providers/SystemProvider.m" "$@"
}

compile_leopard() {
    case "$1" in
        ppc) bits=32; cpu=powerpc; runtime=$MACINFO_PPC_GCC ;;
        ppc64) bits=64; cpu=powerpc64; runtime="$MACINFO_PPC_GCC/ppc64" ;;
    esac
    shift
    optimization=-O2
    if [ "$configuration" = Debug ]; then optimization=-O0; fi
    # Keep CRT initialization and GCC end-file helpers with the generic startup object.
    "$MACINFO_PPC_GCC/xgcc" -B"$MACINFO_PPC_GCC/" -B"$MACINFO_PPC_XTOOLS/" \
        -m"$bits" -mcpu="$cpu" -mno-altivec -isysroot "$sdk_path" -mmacosx-version-min="$deployment" \
        -std=gnu99 -fnext-runtime -DMI_LEOPARD=1 "$optimization" -static-libgcc -nostartfiles -nodefaultrpaths \
        "$sdk_path/usr/lib/crt1.o" "$legacy_sources/Models/Snapshot.m" "$legacy_sources/Providers/SystemProvider.m" \
        "$@" -framework Cocoa -framework IOKit -framework ApplicationServices -framework DiskArbitration -framework OpenGL \
        "$runtime/libef_ppc.a"
}

build_legacy_app() {
    mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
    if [ "$archive_arch" != x86_64 ]; then
        slice_dir="$derived/Slices/$configuration"
        mkdir -p "$slice_dir"
        for slice in $slices; do
            compile_legacy "$slice" "$legacy_sources/Application/main.m" "$legacy_sources/Views/Inspector.m" \
                -o "$slice_dir/MacInfo-$slice"
        done
        set --
        for slice in $slices; do set -- "$@" "$slice_dir/MacInfo-$slice"; done
        lipo -create "$@" -output "$app/Contents/MacOS/MacInfo"
    else
        compile_legacy x86_64 "$legacy_sources/Application/main.m" "$legacy_sources/Views/Inspector.m" \
            -o "$app/Contents/MacOS/MacInfo"
    fi
    cp "$legacy_sources/Resources/AppIcon.icns" "$app/Contents/Resources/"
    version=$(sed -n 's/.*MARKETING_VERSION = "\([^"]*\)";/\1/p' "$project/project.pbxproj" | head -1)
    build=$(sed -n 's/.*CURRENT_PROJECT_VERSION = \([0-9]*\);/\1/p' "$project/project.pbxproj" | head -1)
    [ -n "$version" ] && [ -n "$build" ] || fail "Product version unavailable."
    cat > "$app/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>MacInfo</string>
<key>CFBundleExecutable</key><string>MacInfo</string>
<key>CFBundleIdentifier</key><string>org.macinfo.MacInfo</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$version</string>
<key>CFBundleVersion</key><string>$build</string>
<key>CFBundleIconFile</key><string>AppIcon</string>
<key>LSMinimumSystemVersion</key><string>$deployment</string>
<key>NSHighResolutionCapable</key><true/>
<key>DTXcodeBuild</key><string>$xcode_build</string>
<key>DTSDKName</key><string>macosx$sdk_version</string>
<key>MacInfoBuildProfile</key><string>$profile</string>
</dict></plist>
PLIST
    if [ "$profile" != legacy-leopard ]; then codesign --force --sign - "$app"; fi
}

build_legacy_tests() {
    output="$root/build/$profile/TestDerivedData"
    mkdir -p "$output"
    if [ "$profile" = legacy-leopard ]; then
        for slice in $slices; do
            compile_legacy "$slice" "$legacy_sources/Tests/Tests.m" -o "$output/LegacyTests-$slice"
            "$root/scripts/verify-leopard-slice.sh" "$output/LegacyTests-$slice" "$slice" >"$output/$slice-verification.txt"
        done
        printf 'Linked ppc and ppc64 tests for execution on Leopard.\n'
        return
    fi
    if [ "$profile" = legacy-snow-leopard ]; then
        compile_legacy i386 "$legacy_sources/Tests/Tests.m" -o "$output/LegacyTests-i386"
        printf 'Built i386 test executable. Run it on a macOS host with 32-bit support.\n'
    fi
    compile_legacy x86_64 "$legacy_sources/Tests/Tests.m" -o "$output/LegacyTests"
    arch -x86_64 "$output/LegacyTests"
}
