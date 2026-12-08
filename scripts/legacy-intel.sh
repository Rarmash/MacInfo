# The Objective-C implementation uses Apple Clang directly. No project generator is required.
legacy_sources="$root/platforms/legacy-intel"

compile_legacy() {
    optimization=-O2
    if [ "$configuration" = Debug ]; then optimization=-O0; fi
    if [ -f "$sdk_path/System/Library/Frameworks/Metal.framework/Headers/Metal.h" ]; then
        set -- -weak_framework Metal "$@"
    else
        set -- -DMI_DISABLE_METAL=1 "$@"
    fi
    legacy_clang=${legacy_clang:-$(xcrun --sdk "$sdk_name" -f clang)}
    "$legacy_clang" -arch x86_64 -isysroot "$sdk_path" -mmacosx-version-min="$deployment" \
        -std=gnu11 -fobjc-arc -Wall -Wextra -Werror=unguarded-availability \
        "$optimization" -g -framework Cocoa -framework IOKit -framework CoreGraphics \
        -framework DiskArbitration -framework OpenGL \
        "$legacy_sources/Models/Snapshot.m" "$legacy_sources/Providers/SystemProvider.m" "$@"
}

build_legacy_app() {
    mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
    compile_legacy "$legacy_sources/Application/main.m" "$legacy_sources/Views/Inspector.m" \
        -o "$app/Contents/MacOS/MacInfo"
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
    codesign --force --sign - "$app"
}

build_legacy_tests() {
    output="$root/build/$profile/TestDerivedData"
    mkdir -p "$output"
    compile_legacy "$legacy_sources/Tests/Tests.m" -o "$output/LegacyTests"
    arch -x86_64 "$output/LegacyTests"
}
