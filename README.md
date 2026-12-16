# MacInfo

[![Latest release](https://img.shields.io/github/v/release/Rarmash/MacInfo?include_prereleases&label=Latest%20release&color=orange)](https://github.com/Rarmash/MacInfo/releases)
[![Architecture targets: 6](https://img.shields.io/badge/Architecture%20targets-6-blue)](docs/compatibility/matrix.md)
[![Build profiles: 15](https://img.shields.io/badge/Build%20profiles-15-blue)](DOWNLOAD-GUIDE.md)

[![Modern build](https://github.com/Rarmash/MacInfo/actions/workflows/modern.yml/badge.svg?branch=master)](https://github.com/Rarmash/MacInfo/actions/workflows/modern.yml)
[![Big Sur build](https://github.com/Rarmash/MacInfo/actions/workflows/big-sur.yml/badge.svg?branch=master)](https://github.com/Rarmash/MacInfo/actions/workflows/big-sur.yml)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

MacInfo is a native, read-only system information utility for Macintosh, from the original 1984 Macintosh to Apple Silicon. One release brings together 15 build profiles and six processor architectures.

## Download

- **[Download MacInfo](https://rarmash.github.io/MacInfo/downloads.html#choose)**: choose a native build for your Macintosh by operating system and processor.
- **[Standalone Modern Universal](https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-modern-universal.zip)**: the recommended Stable build for eligible modern Macs.
- **[All MacInfo 1.0 downloads](https://github.com/Rarmash/MacInfo/releases/tag/v1.0.0)**: the same release includes all 15 standalone profiles, both Classic transfer disks and Historical Universal.
- **[Previous Public Preview](https://github.com/Rarmash/MacInfo/releases/tag/v0.7.2)**: archived 0.7.2 (build 26) downloads.
- **[Download Guide](DOWNLOAD-GUIDE.md)**: choose the right file for your operating system and processor.
- **[Compatibility Matrix](docs/compatibility/matrix.md)**: see what was built, what ran, and what remains untested.
- **[Contributing](CONTRIBUTING.md)**: report a bug, improve the documentation, or share a hardware test.

**Release Status:** MacInfo 1.0.0 (build 27) is one project release: Standalone Modern is Stable; other OS X/macOS standalone profiles are Preview; Classic and Historical Universal are Experimental.

**Build Targets:** Standalone Modern targets ARM64 and x86_64 on macOS 12.0 and later where the OS supports that architecture. This is a technical target, not a verified OS range.

**Runtime Evidence and Verified Configurations:** The exact build 27 Modern ZIP passed a first-launch and manual smoke check on one physical Apple M5 Pro Mac, natively on ARM64. [See the evidence and its limits](docs/compatibility/matrix.md#macinfo-100-release-evidence).

**Known Limitations:** Modern is ad-hoc signed, without Developer ID or Apple notarization. See the [first-launch instructions](DOWNLOAD-GUIDE.md#5-install-and-launch). No new Monterey, native Intel or historical retail launch results are claimed for build 27.

MacInfo uses three native implementations: Classic Macintosh Toolbox, AppKit and SwiftUI. Classic Motorola 68k and PowerPC share C and Macintosh Toolbox code, with provisional floors of System 3.0 (128 KiB ROM generation) and 7.1.2 respectively. The Classic Fat profile packages both executable formats for Finder. The compact `classic-early-68k` candidate targets original 64 KiB ROM systems and uses a separate 400 KiB MFS transfer disk. [Classic build and runtime evidence](docs/phases/phase-6.3.md). SwiftUI serves the `modern` (macOS 12.0) and `big-sur` (macOS 11.0) profiles. The Objective-C AppKit implementation targets Intel macOS 10.13–10.15 through `legacy-intel`. The `legacy-lion` profile builds an Intel app with minimum OS X 10.7. The `legacy-snow-leopard` profile builds one Intel Universal bundle (i386 and x86_64) with a 10.6 minimum. Historical launch coverage varies by profile. See the [compatibility matrix](docs/compatibility/matrix.md) for verified configurations.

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

## Testing Matrix

This is a summary of recorded evidence, not a support guarantee. See the
[Compatibility Matrix](docs/compatibility/matrix.md) for exact configurations,
test scope, and remaining gaps.

<details>
<summary>Show testing evidence by OS version and architecture</summary>

**Legend:** 🟢 Native app on physical hardware · 🟠 App in an emulator ·
🟣 App under Rosetta 2 · 🔵 Hosted CI tests only · 🟡 Build or static evidence only,
launch unverified · ⚪ Documented candidate or fallback, launch unverified ·
— Unsupported or outside the current project targets.

Columns describe the **application architecture**, not necessarily the host CPU.
**23** is MacInfo **0.6.3 (build 23)**; **26** is **0.7.2 (build 26)**.
When a cell gives an OS patch followed by a build number, the evidence is only
for that patch, not for the entire row.

| Target OS | 68k | PPC | PPC64 | i386 | x86_64 | ARM64 |
| --- | --- | --- | --- | --- | --- | --- |
| System 1 | 🟠 1.0: 26; 1.0–1.1: 23 | — | — | — | — | — |
| System 2 | 🟠 2.0: 23 | — | — | — | — | — |
| System 3 | 🟠 3.0/3.2: 23 | — | — | — | — | — |
| System 4 | 🟡 26 | — | — | — | — | — |
| System Software 5 | 🟡 26 | — | — | — | — | — |
| System 6 | 🟠 6.0.8: 23, 26 | — | — | — | — | — |
| System 7 / Mac OS 7 | 🟠 7.0.1: 23, 26 | 🟡 26 (7.1.2+) | — | — | — | — |
| Mac OS 8 | 🟡 26 (8.0–8.1) | 🟡 26 | — | — | — | — |
| Mac OS 9 | ⚪ 68k emulation candidate | 🟡 26 | — | — | — | — |
| Mac OS X 10.0 Cheetah | — | 🟡 26 (10.0.4) | — | — | — | — |
| Mac OS X 10.1 Puma | — | 🟡 26 (10.1.5) | — | — | — | — |
| Mac OS X 10.2 Jaguar | — | 🟡 26 (10.2.8) | — | — | — | — |
| Mac OS X 10.3 Panther | — | 🟡 26 (10.3.9) | — | — | — | — |
| Mac OS X 10.4 Tiger | — | 🟡 26 | — | 🟡 26 (10.4.4+) | — | — |
| Mac OS X 10.5 Leopard | — | 🟡 26 | 🟡 26 | 🟡 26 | 🟡 26 | — |
| Mac OS X 10.6 Snow Leopard | — | — | — | 🟡 26 | 🟡 26 | — |
| Mac OS X 10.7 Lion | — | — | — | ⚪ Fallback | 🟡 26 | — |
| OS X 10.8 Mountain Lion | — | — | — | ⚪ Fallback | 🟡 26 | — |
| OS X 10.9 Mavericks | — | — | — | ⚪ Fallback | 🟡 26 | — |
| OS X 10.10 Yosemite | — | — | — | ⚪ Fallback | 🟡 26 | — |
| OS X 10.11 El Capitan | — | — | — | ⚪ Fallback | 🟡 26 | — |
| macOS 10.12 Sierra | — | — | — | ⚪ Fallback | 🟡 26 | — |
| macOS 10.13 High Sierra | — | — | — | ⚪ Fallback | 🟡 26 | — |
| macOS 10.14 Mojave | — | — | — | ⚪ Fallback | 🟡 26 | — |
| macOS 10.15 Catalina | — | — | — | — | 🟡 26 | — |
| macOS 11 Big Sur | — | — | — | — | 🟡 26 | 🟡 26 |
| macOS 12 Monterey | — | — | — | — | 🟡 26 | 🟡 26 |
| macOS 13 Ventura | — | — | — | — | 🟡 26 | 🟡 26 |
| macOS 14 Sonoma | — | — | — | — | 🟡 26 | 🟡 26 |
| macOS 15 Sequoia | — | — | — | — | 🔵 15.8.3: 26 | 🟡 26 |
| macOS 26 Tahoe | — | — | — | — | 🔵 26.7.3: 26 | 🔵 26.7.3: 26 |
| macOS 27 | — | — | — | — | 🟣 27.2.1: 26 | 🟢 27.2.1: 26; 🔵 27.0.1: 26 |

**Evidence boundaries**

- **Classic:** The [build 23 report](docs/phases/phase-6.3.md#historical-runtime)
  records the Mini vMac launches and the System 1.x Clipboard caveat. The build
  26 entries with 🟠 are the [captured sessions](#screenshots), not a repeat of
  the full build 23 suite. The System 7.0.1 run used UK Disk Tools, not a full
  System 7 installation. System Software 5 includes System 4.2/4.3.
  System 4/5, Mac OS 8/9 and native Classic PPC lack verified runtime
  configurations. The 68k Mac OS 9 candidate means 68k emulation on a PPC
  host, not a Mac OS 9 system running on 68k hardware.
- **Historical OS X:** [Build 26 static coverage](docs/phases/phase-7.2.md#completion-one-static-macinfoapp)
  does not verify launch on retail Mac OS X 10.0–10.5. Standalone Darwin and
  Cheetah startup probes do not count as Finder launches. On 10.7–10.14,
  i386 is a [Snow Leopard dispatcher fallback](DOWNLOAD-GUIDE.md#3-mac-os-x-and-macos)
  where a 32-bit process can run, not a dedicated target or a verified launch.
- **Hosted CI:** The build 26 [Legacy Intel tests](https://github.com/Rarmash/MacInfo/actions/runs/49604569090)
  on 15.8.3 exercised the provider, not the AppKit UI. The
  [Big Sur profile tests](https://github.com/Rarmash/MacInfo/actions/runs/49602174216)
  ran on 26.7.3, not Big Sur. The
  [Modern XCTest run](https://github.com/Rarmash/MacInfo/actions/runs/49604569100)
  was on 27.0.1 ARM64. These are host-test results, not launches on the
  profiles’ minimum OS releases.
- **Apple Silicon:** On 27.2.1 the [screenshots](#screenshots) show the standalone
  Modern profile running natively and Legacy AppKit running under Rosetta 2.
  That does not establish support for macOS 27 on Intel hardware or for Legacy
  AppKit on its historical OS releases.

</details>

## Help test MacInfo

Have a Macintosh you can test on? Reports from physical hardware are welcome, especially from older 68k, PowerPC, and Intel Macs. Use the [Download Guide](DOWNLOAD-GUIDE.md) to pick a build, then share what happened in a [Hardware Compatibility Report](https://github.com/Rarmash/MacInfo/issues/new?template=hardware-test.yml).

A failed launch is useful too. If MacInfo opens, check a few system values, refresh the data, and try exporting a report if those options are available. Screenshots are optional. Please leave serial numbers and other personal information out of public reports.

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
