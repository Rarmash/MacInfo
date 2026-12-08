# Phase 1 — Modern macOS

This documents the 0.1.0 baseline. See [Phase 1.1 validation](phase-1.1.md) and [current provider details](modern-providers.md) for 0.1.1.

## Toolchain and packaging

The development machine is an arm64 MacBook Pro with macOS 27.2.1 (26B131). Xcode 27.2 (27B52) selected macOS SDK 27.2. Its SDK settings list deployment targets 12.0 through 27.2.99 and architectures x86_64, x86_64h, arm64, arm64e and arm64e.x1. The MacInfo target selects 26.0 with arm64 and x86_64. The build script produces an ad hoc signed local app. Distribution signing and notarization are future work.

## Sources and field limits

- Foundation provides the computer name, OS version, uptime, physical memory and mounted local volume capacities. Darwin sysctl provides the hardware identifier, OS build, CPU details and available core counts per performance tier. The SDK's `sys/sysctl.h` describes the tier order. The app displays counts per tier without assigning marketing names to those tiers. Apple Silicon CPU clock and SDRAM type remain unavailable. The [model family catalog](../specification/model-families.md) has selective coverage.
- Mach `host_statistics64` supplies wired, compressor and free-page readings. Those counters describe distinct VM categories.
- Metal supplies visible devices, memory sharing and feature families. The recommended working set is an allocation estimate. Dedicated VRAM capacity is unavailable through the Metal properties used here. [Apple Metal device inspection](https://developer.apple.com/documentation/metal/device-inspection)
- Core Graphics provides online displays, mode and backing dimensions, built-in status and reported refresh. A mode can return zero when it supplies no fixed rate.
- Disk Arbitration and public IOKit storage properties identify whole physical block devices with a block driver parent and reported nonvirtual interface. Some devices can be omitted if the transport or relationship is unavailable. Foundation supplies local mount points. Disk Arbitration supplies volume filesystem information. APFS containers have no inventory in this version. Volume capacities can describe a shared allocation pool. [Apple Disk Arbitration APIs](https://developer.apple.com/documentation/diskarbitration/dadisk-h)
- IOPowerSources supplies internal battery presence, charge, power source, charging and health when published. The public legacy `IOPMCopyBatteryInfo` is used for cycle count when one battery can be attributed. It returned an error on the test Mac. Health was absent from the source dictionary. An inventory failure is shown in Power. A successful empty inventory hides Power.

## Validation

- Debug and Release build for both slices. `vtool -show-build` shows minimum OS 26.0 and SDK 27.2 on both slices.
- XCTest covers reading states, formatting, sysctl errors, catalog lookup, simulated portable and desktop machines, multiple devices, storage classification and the live provider.
- Native launch and Overview were checked on macOS 27.2.1. Independent checks with `sysctl`, `system_profiler` and `diskutil` agreed on Mac17,9, Apple M5 Pro, 15 CPU cores (5 and 10 per tier), 24 GB, Metal 4, two displays and a 1 TB internal SSD.
- Overview was inspected visually in light appearance at default and reduced window sizes. Runtime checks on macOS 26, Intel, Rosetta and a physical desktop Mac, a full dark appearance and VoiceOver walkthrough, and a visual stress test with long names are pending. Desktop battery absence and multiple GPUs are covered by fixtures.

Local Release output is `build/Build/Products/Release/MacInfo.app`.
