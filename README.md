# MacInfo

MacInfo is a native read-only hardware and operating system inspector for Macintosh computers. Version 0.2.0 builds for macOS 12 and later as a single arm64/x86_64 app. See the [compatibility matrix](docs/compatibility/matrix.md) for verified configurations.

Open `platforms/modern-macos/MacInfo.xcodeproj` and select the shared MacInfo scheme, or build locally with the selected Xcode. See the [build guide](docs/build.md) for toolchain requirements and binary inspection.

```sh
./scripts/build.sh Release
open build/Build/Products/Release/MacInfo.app
xcodebuild -project platforms/modern-macos/MacInfo.xcodeproj -scheme MacInfo \
  -destination 'platform=macOS' -derivedDataPath build test
```

The Refresh button and ⌘R collect a new snapshot. Use the context menu to copy a reading, or ⇧⌘C to copy the system summary. Use **System Information → Copy Diagnostic Summary** for raw identifiers, hidden fields and error details. Reports include the computer name and mounted volume paths.

See the [charter](CHARTER.md), [architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), [data specification](docs/specification/system-information.md) and [Phase 2 results](docs/phases/phase-2.md).
