# MacInfo

[![Modern build](https://github.com/Rarmash/MacInfo/actions/workflows/modern.yml/badge.svg?branch=master)](https://github.com/Rarmash/MacInfo/actions/workflows/modern.yml)
[![Big Sur build](https://github.com/Rarmash/MacInfo/actions/workflows/big-sur.yml/badge.svg?branch=master)](https://github.com/Rarmash/MacInfo/actions/workflows/big-sur.yml)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

MacInfo is a native read-only hardware and operating system inspector for Macintosh computers. MacInfo 0.7.0 (build 24) has three native implementations. Classic Motorola 68k and PowerPC share C and Macintosh Toolbox code, with provisional floors of System 3.0 (128 KiB ROM generation) and 7.1.2 respectively. The Classic Fat profile packages both executable formats for Finder. The compact `classic-early-68k` candidate targets original 64 KiB ROM systems and uses a separate 400 KiB MFS transfer disk. [Classic build and runtime evidence](docs/phases/phase-6.3.md). SwiftUI serves the `modern` (macOS 12.0) and `big-sur` (macOS 11.0) profiles. The Objective-C AppKit implementation targets Intel macOS 10.13–10.15 through `legacy-intel`. The `legacy-lion` profile builds an Intel app with minimum OS X 10.7. The `legacy-snow-leopard` profile builds one Intel Universal bundle (i386 and x86_64) with a 10.6 minimum. Historical launch coverage varies by profile. See the [compatibility matrix](docs/compatibility/matrix.md) for verified configurations.

Open `platforms/modern-macos/MacInfo.xcodeproj` and select the shared scheme, or use the [build profiles](docs/build.md).

```sh
./scripts/build.sh modern
./scripts/test.sh modern
./scripts/verify.sh modern
open build/modern/DerivedData/Build/Products/Release/MacInfo.app
```

The Refresh button and ⌘R collect a new snapshot. Use the context menu to copy a reading, or ⇧⌘C to copy the system summary. Use **System Information → Copy Diagnostic Summary** for raw identifiers, hidden fields and error details. The Legacy Intel app places the same export commands under **Edit**. Reports can include mounted volume paths and other system details.

See the [charter](CHARTER.md), [architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), [data specification](docs/specification/system-information.md) and [Phase 3.3 results](docs/phases/phase-3.3.md).

## Universal packaging prototype

Phase 7 adds a native offline dispatcher that selects a separate,
unchanged MacInfo payload by executing CPU slice and macOS version.
The modern universal launcher is a prototype, not a replacement for
historical builds. The original 15 profiles and fork-aware Classic
transfers remain available. See the [experiment report](docs/phases/phase-7.0.md)
and [assembly guide](platforms/universal-macos/README.md).

## License

MacInfo code and project-owned resources are available under the [MIT License](LICENSE). Apple SDKs, system resources and tools retain their own terms. The [Tiger linker patch](experiments/tiger-startup/README.md) is under the Apple Public Source License 2.0.

The `legacy-leopard` profile builds one AppKit bundle for i386, x86_64, ppc and ppc64 targeting Mac OS X 10.5. The `legacy-tiger` profile builds i386 and generic ppc with targets 10.4.4 and 10.4. Leopard and Tiger runtime validation is pending. See [Phase 4.1](docs/phases/phase-4.1.md).

The `legacy-panther` and `legacy-jaguar` profiles build generic PowerPC apps with deployment targets 10.3.9 and 10.2.8. See the [Phase 4.2 report](docs/phases/phase-4.2.md).

Phase 4.3 adds generic PowerPC builds for Puma 10.1.5 and Cheetah 10.0.4. [Phase 4.3](docs/phases/phase-4.3.md)

See the [Mac OS X consolidation report](docs/phases/phase-4.4.md) for audited profiles and historical runtime evidence.
