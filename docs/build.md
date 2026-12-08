# Build and inspect MacInfo

The standard build uses Xcode 27.2 and macOS SDK 27.2. Open the shared MacInfo scheme in `platforms/modern-macos/MacInfo.xcodeproj` or use the build script from the repository root.

```sh
./scripts/build.sh Debug
./scripts/build.sh Release
xcodebuild -project platforms/modern-macos/MacInfo.xcodeproj -scheme MacInfo \
  -destination 'platform=macOS,arch=arm64' -derivedDataPath build test
```

The build script uses the selected Xcode and builds both arm64 and x86_64. The app deployment target is macOS 12.0. The test target has a separate macOS 14.0 minimum because this Xcode links XCTest and its Swift support library built for macOS 14. It is not shipped with MacInfo.

```sh
app=build/Build/Products/Release/MacInfo.app
binary="$app/Contents/MacOS/MacInfo"
lipo -archs "$binary"
xcrun vtool -show-build "$binary"
otool -L "$binary"
xcrun dyld_info -imports "$binary"
plutil -p "$app/Contents/Info.plist"
codesign --verify --strict "$app"
```

Use a dedicated derived-data directory when auditing a different compatible SDK or deployment target. For example, add `-derivedDataPath build/audit-13 MACOSX_DEPLOYMENT_TARGET=13.0` to an `xcodebuild build` invocation with the MacInfo scheme and `-destination 'generic/platform=macOS' ONLY_ACTIVE_ARCH=NO`.

## Big Sur follow-up

Apple lists Big Sur deployment for Xcode 26 and Monterey as the floor for Xcode 27. Xcode 26.5 is an official candidate on a supported Tahoe build host. Apple's host range for Xcode 26.5 ends at Tahoe 26.x, so do not assume it runs on Golden Gate. A second Xcode can be selected per command with `DEVELOPER_DIR=/path/to/Xcode-26.5.app/Contents/Developer`. Check the selected SDK's deployment range before using it. See [Apple's Xcode system requirements](https://developer.apple.com/xcode/system-requirements/).

After a source audit against that SDK, a candidate Big Sur configuration can reuse the same project and select macOS 11 through build settings, with separate derived data and, if needed, an older XCTest toolchain. Check Foundation format styles, text selection, symbol rendering, task lifecycle modifiers and the IOKit default port constant for Big Sur fallback work. Verify Swift runtime back-deployment and both Mach-O slices. This recipe requires the full, matching Xcode installation on a supported host. The existing CLT SDK 26.5 was useful for a [source-only Big Sur audit](phases/phase-2.md). Its presence does not provide a matching Xcode 26 toolchain or validate the runtime.
