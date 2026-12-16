# Changelog

## 1.0.0 (build 27)

- Distribute all 15 standalone profiles, both Classic transfer disks and Historical Universal in one project release.
- Standalone Modern is Stable; the other OS X/macOS profiles are Preview; Classic and Historical Universal are Experimental.
- Preserve the exact checked Standalone Modern ZIP and document its build and first-launch evidence. Update version/build metadata across the package set without adding features.
- Keep runtime evidence versioned and distinguish technical targets from verified configurations. Publish asset checksums and provenance with the release.

## 0.7.0 (build 24; candidate)

- Add an offline native dispatcher prototype with explicit OS/CPU routing and a local deterministic package verifier.
- Keep all independent build profiles and record Classic HFS alias/Mach-O and original MFS Compact+PEF experiments separately from product claims.
- Add boundary, Mach-O, transport and native fixture tests while preserving the previous Classic evidence.

## 0.6.3 (build 23; candidate)

- Consolidate verification of the four Classic profiles without merging the compact and standard runtimes.
- Forward Copy to active desk accessories and clear stale headings when redrawing the standard Classic inspector.
- Reduce Compact snapshot storage, verify Classic version metadata and document the independent Release builds and historical runtime checks.
- Record Phase 7 packaging options and the Phase 8 verification gates without starting either phase.

## 0.6.2 (build 22; candidate)

- Added a compact traditional 68000 Classic profile for investigation on original 64 KiB ROM systems. Its historical launch and memory evidence are tracked separately.
- Added deterministic 400 KiB MFS transfer packaging and fork-by-fork host verification.

## 0.6.1 (build 21)

- Add provisional System 3.0–4.3 support on 128 KiB ROM-generation 68k Macs, with ROM/System fallback, guarded List Manager and separate HFS and basic volume reads.
- Correct the app-local Retro68 relocator sentinel and test pre-main BSS refusal. Historical launches remain pending.

## 0.6.0 (build 20)

- Add a provisional System 6.0 API target to the Classic 68k build with guarded Gestalt and WaitNextEvent, SysEnvirons capabilities and a Finder polling path.
- Add System 6 startup and trap probes, test both host event routes and document Plus memory limits. Historical Classic launch remains pending.

## 0.5.3 (build 19)

- Add Classic Fat packaging with native PowerPC PEF and traditional 68k CODE, shared Toolbox resources and APPL/McIn Finder metadata.
- Verify exact component forks, reject malformed or conflicting resources, and reproduce all three Classic ZIPs after independent Release builds.
- Document Classic memory use, guest validation and early Macintosh research.

## 0.5.2 (build 18)

- Added provisional System 7 baselines, original monochrome QuickDraw support, a compact layout and lower static memory usage for Classic. [Phase 5.2](docs/phases/phase-5.2.md)

## 0.5.1 (build 17)

- Added the Classic Motorola 68k CODE build, shared 68k hardware readings and fork-preserving packaging. Historical launch remains open. [Phase 5.1](docs/phases/phase-5.1.md)

## 0.5.0 (build 16)

- Added the Classic PowerPC CFM/PEF build, native Toolbox interface and verified fork-preserving MacBinary archive. Historical launch remains pending. [Phase 5.0](docs/phases/phase-5.0.md)

## 0.4.4 (build 15)

- Consolidated Mac OS X build and runtime evidence.
- Fixed duplicate startup symbols on Cheetah’s flat-namespace loader. Verified the startup and arithmetic probes on retail 4K78 in QEMU.
- Guarded historical filesystem allocation readings against negative counts and malformed filesystem names.

## 0.4.3 (build 14)

- Added the Puma 10.1.5 PowerPC build and early battery and display providers. Added the Cheetah 10.0.4 PowerPC profile with a reconstructed historical sysroot. [Phase 4.3](docs/phases/phase-4.3.md)

## 0.4.2 (build 13)

- Added separate PowerPC AppKit profiles for Panther 10.3.9 and Jaguar 10.2.8.
- Added older Macintosh model identifiers and historical whole-media collection. [Phase 4.2](docs/phases/phase-4.2.md)

## 0.4.1 (build 12)

- Added i386 and x86_64 to the Leopard Universal bundle.
- Added the Tiger Universal profile with i386 and generic PowerPC slices, historical AppKit controls, and classic ICNS representations.
- Historical OS launches remain pending. [Phase 4.1](docs/phases/phase-4.1.md)

## 0.4.0

- Added the Leopard PowerPC Universal AppKit build for ppc and ppc64.
- Added native ARM64 toolchain instructions, a biarch GCC runtime wrapper and PowerPC artifact verification.
- Leopard runtime remains untested.

## 0.3.3

- Hardened allocation size calculations for the historical Intel profiles.
- Compared and retained the three Intel profiles and documented historical runtime validation and prospective PowerPC tools.

## 0.3.2

- Added the Snow Leopard Intel Universal build with a 10.6 minimum on i386 and x86_64.
- Added shared-source MRC ownership, cell-based AppKit tables for Snow Leopard, and compatibility checks for the fragile i386 ABI.
- Distinguished 32-bit process architecture from hardware capabilities and used filesystem flags for local volume detection.
- Verified the x86_64 launch on macOS 27 via Rosetta. Historic macOS and i386 launch checks remain pending.

## 0.3.1

- Added an x86-64 Lion profile using the existing Objective-C/AppKit sources.
- Added older AppKit, Foundation, Mach and graphics fallbacks and made Metal optional.
- Expanded the historical fixtures and model catalog. Verified the 10.7 deployment target with Xcode 9.4.1 and SDK 10.13. Historical launches remain unverified.

## 0.3.0

- Added the standalone Objective-C and AppKit implementation and Intel CI profile targeting macOS 10.13.
- Added native providers and separate model, hardware fixture and live-provider tests.
- Preserved the separate modern and Big Sur SwiftUI builds.

## 0.2.3

- Added Modern CI with pinned Xcode 27.2, native ARM64 tests, and verified Universal build artifacts.
- Enabled Modern CI for relevant changes on master and pull requests. Big Sur remains manual.

## 0.2.2

- Added manual Big Sur CI for standard Apple Silicon and Intel runners, pinned to Xcode 26.6.
- Added signed ZIP round-trip verification, archive checksums and per-runner evidence.
- Added targeted checks for weak SwiftUI imports and verified process architecture in the live test.

## 0.2.1

- Added isolated modern and Big Sur build profiles and per-slice artifact verification.
- Added native Big Sur fallbacks for SwiftUI presentation, formatting and the IOKit default port.
- Verified source compatibility at macOS 11 with SDK 26.5. The modern build retains its 12.0 minimum.

## 0.2.0

- Lowered the application deployment target to macOS 12.0 in a single Universal Binary.
- Kept the modern SwiftUI window and added a Monterey window, sidebar and detail layout backed by the same inspector and providers.
- Guarded Metal feature checks by OS availability and added missing-symbol fallbacks.
- Documented toolchain requirements, the Big Sur blocker and the manual validation plan.

## 0.1.1

- Redesigned Overview around model identity and startup storage, with an offline model catalog and APFS-aware capacity display.
- Added display names, scale and potential EDR, swap usage, clearer graphics memory and allocation labels, and available battery estimates.
- Added an app icon, standard About panel, and diagnostic summary. Inapplicable and optional unavailable fields are hidden in the inspector.
- Expanded validation to include Rosetta and tested display, storage, battery and report edge cases.

## 0.1.0

- Established the project charter, compatibility matrix and system data specification.
- Added the native SwiftUI inspector with manual refresh, per-field copy and summary export.
- Added native CPU, memory, graphics, storage, display and battery sources.
- Added an Xcode project, local build script and snapshot tests.
