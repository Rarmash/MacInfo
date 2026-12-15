# MacInfo

[![Latest release](https://img.shields.io/github/v/release/Rarmash/MacInfo?include_prereleases&label=Latest%20release&color=orange)](https://github.com/Rarmash/MacInfo/releases)
[![Architecture targets: 6](https://img.shields.io/badge/Architecture%20targets-6-blue)](docs/compatibility/matrix.md)
[![Build profiles: 15](https://img.shields.io/badge/Build%20profiles-15-blue)](DOWNLOAD-GUIDE.md)

[![Modern build](https://github.com/Rarmash/MacInfo/actions/workflows/modern.yml/badge.svg?branch=master)](https://github.com/Rarmash/MacInfo/actions/workflows/modern.yml)
[![Big Sur build](https://github.com/Rarmash/MacInfo/actions/workflows/big-sur.yml/badge.svg?branch=master)](https://github.com/Rarmash/MacInfo/actions/workflows/big-sur.yml)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Download

- **[Latest Public Preview](https://github.com/Rarmash/MacInfo/releases/tag/v0.7.2)**: MacInfo 0.7.2 (build 26), an experimental pre-release.
- **[Download Guide](DOWNLOAD-GUIDE.md)**: choose the right file for your operating system and processor.
- **[Compatibility Matrix](docs/compatibility/matrix.md)**: see what was built, what ran, and what remains untested.

MacInfo is a native read-only hardware and operating system inspector for Macintosh computers. MacInfo 0.7.2 (build 26) has three native implementations. Classic Motorola 68k and PowerPC share C and Macintosh Toolbox code, with provisional floors of System 3.0 (128 KiB ROM generation) and 7.1.2 respectively. The Classic Fat profile packages both executable formats for Finder. The compact `classic-early-68k` candidate targets original 64 KiB ROM systems and uses a separate 400 KiB MFS transfer disk. [Classic build and runtime evidence](docs/phases/phase-6.3.md). SwiftUI serves the `modern` (macOS 12.0) and `big-sur` (macOS 11.0) profiles. The Objective-C AppKit implementation targets Intel macOS 10.13–10.15 through `legacy-intel`. The `legacy-lion` profile builds an Intel app with minimum OS X 10.7. The `legacy-snow-leopard` profile builds one Intel Universal bundle (i386 and x86_64) with a 10.6 minimum. Historical launch coverage varies by profile. See the [compatibility matrix](docs/compatibility/matrix.md) for verified configurations.

## Screenshots

MacInfo 0.7.2 (build 26), from the original Macintosh to Apple Silicon.
The Classic and Compact sessions ran in Mini vMac, not on physical
Macintosh hardware. Each configuration shows Overview first.

### Classic Mac OS

**Macintosh 128K · System 1.0 · Motorola 68000 (68k) · Compact · Mini vMac**

Overview on the earliest target. The boot disk identifies System 1.0; MacInfo
reports the system version as `Unavailable` in this environment.

![MacInfo Compact Overview on an emulated Macintosh 128K with System 1.0](docs/screenshots/macintosh-128k-system-1-0-compact-overview.png)

**Macintosh Plus · System 6.0.8 · Motorola 68000 (68k) · Classic 68k · Mini vMac**

Overview identifies the Macintosh Plus and native 68k execution.

![MacInfo Classic 68k Overview on an emulated Macintosh Plus with System 6.0.8](docs/screenshots/macintosh-plus-system-6-0-8-classic-overview.png)

**Macintosh Plus · System 7.0.1 (Disk Tools) · Motorola 68000 (68k) · Classic Fat (68k slice) · Mini vMac**

Overview from the 68k slice of Classic Fat. This is not a PowerPC run.

![MacInfo Classic Fat Overview on an emulated Macintosh Plus with System 7.0.1](docs/screenshots/macintosh-plus-system-7-0-1-fat-overview.png)

<details>
<summary>Classic Fat: Memory</summary>

Macintosh Plus · System 7.0.1 (Disk Tools) · Motorola 68000 (68k) · Classic Fat (68k slice) · Mini vMac. The Memory section shows 4 MiB of RAM and 24-bit addressing.

![MacInfo Classic Fat Memory section showing 4 MiB and 24-bit addressing](docs/screenshots/macintosh-plus-system-7-0-1-fat-memory.png)

</details>

### Legacy AppKit

**MacBook Pro (14-inch, Apple M5 Pro) · macOS 27.2.1 · Legacy Intel (x86-64) via Rosetta 2 on ARM64**

This is the Intel AppKit build running on Apple Silicon, not a capture on historical Intel hardware or an older macOS release.

![MacInfo Legacy AppKit Overview on macOS 27.2.1](docs/screenshots/legacy-overview.png)

<details>
<summary>Legacy AppKit: Processor and Memory</summary>

**Processor:** The app reports an ARM64 host, an x86-64 process, and Rosetta.

![MacInfo Legacy AppKit Processor section showing Rosetta translation](docs/screenshots/legacy-processor.png)

**Memory:** Physical RAM and current usage.

![MacInfo Legacy AppKit Memory section](docs/screenshots/legacy-memory.png)

</details>

### Modern SwiftUI

**MacBook Pro (14-inch, Apple M5 Pro) · macOS 27.2.1 · Modern SwiftUI (native ARM64)**

![MacInfo Modern SwiftUI Overview on an Apple Silicon MacBook Pro](docs/screenshots/modern-overview.png)

<details>
<summary>Modern SwiftUI: Processor and Memory</summary>

**Processor:** Native ARM64 execution and CPU core tiers.

![MacInfo Modern SwiftUI Processor section showing native ARM64 execution](docs/screenshots/modern-processor.png)

**Memory:** Unified memory and current usage.

![MacInfo Modern SwiftUI Memory section showing unified memory](docs/screenshots/modern-memory.png)

</details>

## Build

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

The Public Preview includes an experimental Universal app with five Mach-O
launcher architectures and all 11 OS X/macOS profiles. The offline dispatcher
chooses a payload by the executing CPU slice and operating system version.
All 15 standalone profiles remain available, including four Classic profiles
with fork-aware transfer options. Static verification does not establish
historical runtime compatibility. See the [Phase 7.2 report](docs/phases/phase-7.2.md)
and [assembly guide](platforms/universal-macos/README.md).

## License

MacInfo code and project-owned resources are available under the [MIT License](LICENSE). Apple SDKs, system resources and tools retain their own terms. The [Tiger linker patch](experiments/tiger-startup/README.md) is under the Apple Public Source License 2.0.

The `legacy-leopard` profile builds one AppKit bundle for i386, x86_64, ppc and ppc64 targeting Mac OS X 10.5. The `legacy-tiger` profile builds i386 and generic ppc with targets 10.4.4 and 10.4. Leopard and Tiger runtime validation is pending. See [Phase 4.1](docs/phases/phase-4.1.md).

The `legacy-panther` and `legacy-jaguar` profiles build generic PowerPC apps with deployment targets 10.3.9 and 10.2.8. See the [Phase 4.2 report](docs/phases/phase-4.2.md).

Phase 4.3 adds generic PowerPC builds for Puma 10.1.5 and Cheetah 10.0.4. [Phase 4.3](docs/phases/phase-4.3.md)

See the [Mac OS X consolidation report](docs/phases/phase-4.4.md) for audited profiles and historical runtime evidence.
