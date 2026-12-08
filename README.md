# MacInfo

[![Modern build](https://github.com/Rarmash/MacInfo/actions/workflows/modern.yml/badge.svg?branch=master)](https://github.com/Rarmash/MacInfo/actions/workflows/modern.yml)
[![Big Sur build](https://github.com/Rarmash/MacInfo/actions/workflows/big-sur.yml/badge.svg?branch=master)](https://github.com/Rarmash/MacInfo/actions/workflows/big-sur.yml)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

MacInfo is a native read-only hardware and operating system inspector for Macintosh computers. Version 0.2.3 has a verified `modern` build targeting macOS 12.0. The `big-sur` profile targets macOS 11.0 with a full Xcode 26 toolchain. See the [compatibility matrix](docs/compatibility/matrix.md) for verified configurations.

Open `platforms/modern-macos/MacInfo.xcodeproj` and select the shared scheme, or use the [build profiles](docs/build.md).

```sh
./scripts/build.sh modern
./scripts/test.sh modern
./scripts/verify.sh modern
open build/modern/DerivedData/Build/Products/Release/MacInfo.app
```

The Refresh button and ⌘R collect a new snapshot. Use the context menu to copy a reading, or ⇧⌘C to copy the system summary. Use **System Information → Copy Diagnostic Summary** for raw identifiers, hidden fields and error details. Reports include the computer name and mounted volume paths.

See the [charter](CHARTER.md), [architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), [data specification](docs/specification/system-information.md) and [Phase 2.2 results](docs/phases/phase-2.2.md).

## License

MacInfo code and project-owned resources are available under the [MIT License](LICENSE). Apple SDKs, system resources and tools retain their own terms.
