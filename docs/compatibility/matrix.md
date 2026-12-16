# Compatibility matrix

## MacInfo 1.0.0 release evidence

- **Release Status:** One MacInfo 1.0.0 release (build 27); Standalone Modern is Stable; the other OS X/macOS standalone profiles are Preview; Classic and Historical Universal are Experimental.
- **Build Targets:** See the [Download Guide](../../DOWNLOAD-GUIDE.md) and release manifest for architecture and deployment floors. A deployment floor does not imply a verified configuration.
- **Runtime Evidence and Verified Configurations:** The [owner-reported build 27 smoke test](modern-1.0-rc.md#owner-reported-result--2026-12-16) passed on one physical Apple M5 Pro Mac (native ARM64), including first Finder launch after per-app Gatekeeper approval with quarantine intact before launch. The build 26 functional runs and historical runs below remain evidence only for their original versions and configurations. CI, emulation and translated execution do not establish native use on matching physical targets.
- **Known Limitations:** Developer ID and Apple notarization are absent. Monterey, native Intel desktop use, Rosetta on build 27, a full stability run and retail historical dispatch are not verified for this release. Historical packages retain their documented media and OS constraints.

Evidence includes the MacInfo 0.3.2 build 9 [Snow Leopard profile](../phases/phase-3.2.md) and prior profile checks. The modern profile uses Xcode 27.2 and SDK 27.2. The Big Sur profile uses Xcode 26.6 and SDK 26.5. Legacy Intel uses Xcode 16.4 and SDK 15.5 with a minimum macOS 10.13. The separate Lion profile uses Xcode 9.4.1 and SDK 10.13 with minimum 10.7. Phase 3.1 build findings are tracked in the [Phase 3.1 report](../phases/phase-3.1.md).

| OS and hardware | Architecture | Build | Runtime | Functionality | Interface |
| --- | --- | --- | --- | --- | --- |
| macOS 27.2.1 (26B131), M5 Pro | arm64 | Build verified | Runtime verified | Functional verified for live collection, refresh and both exports | UI verified for the 0.2.3 Modern CI archive. Both profiles received UI checks in 0.2.2. |
| macOS 27.2.1 (26B131), M5 Pro via Rosetta | x86_64 | Build verified | Runtime verified | Functional verified for live collection, summary and architecture detection | UI verified for Overview and Processor in the Modern CI archive. |
| macOS 27.0.1 on GitHub runner | arm64 | Build verified with both slices | Runtime verified in the hosted XCTest app | Functional verified for 16 XCTest cases | Not tested |
| macOS 27.2.1 on Apple Silicon via Rosetta, Legacy Intel | x86_64 | Build verified on Intel CI | Runtime verified | Functional verified for live collection, refresh and both summaries | UI verified for the native AppKit dark appearance, sidebar and resizing |
| macOS 15.7.9 Intel runner, Legacy Intel | x86_64 | Build verified | Runtime verified in the standalone provider tests | Functional verified for fixture and live-provider tests | Not tested |
| macOS 10.13–10.15, Legacy Intel | x86_64 | Build verified with minimum 10.13 | Not tested | Not tested | Not tested |
| macOS 27.2.1, Lion-profile bundle via Rosetta | x86_64 | Build verified with minimum 10.7 | Runtime verified on 27.2.1 | Standalone tests, refresh and summary export | Native AppKit smoke test |
| Mac OS X 10.6 Snow Leopard (Intel) | i386 and x86_64 | Both slices verified with minimum 10.6 and SDK 10.13 | Not tested | Not tested | Not tested |
| macOS 27.2.1, Snow Leopard-profile bundle via Rosetta | x86_64 | Build verified with minimum 10.6 | Runtime verified on 27.2.1 | Standalone tests, seven sections, refresh, Copy Value and both summaries | Native AppKit smoke test |
| macOS 10.12 Sierra | x86_64 | Build verified at minimum 10.7 with SDK 10.13 | Not tested | Not tested | Not tested |
| OS X 10.11 El Capitan | x86_64 | Build verified at minimum 10.7 with SDK 10.13 | Not tested | Not tested | Not tested |
| OS X 10.10 Yosemite | x86_64 | Build verified at minimum 10.7 with SDK 10.13 | Not tested | Not tested | Not tested |
| OS X 10.9 Mavericks | x86_64 | Build verified at minimum 10.7 with SDK 10.13 | Not tested | Not tested | Not tested |
| OS X 10.8 Mountain Lion | x86_64 | Build verified at minimum 10.7 with SDK 10.13 | Not tested | Not tested | Not tested |
| OS X 10.7 Lion | x86_64 | Build verified at minimum 10.7 with SDK 10.13 | Not tested | Not tested | Not tested |
| Mac OS X 10.5 Leopard | i386, x86_64, ppc, ppc64 | Four-slice build verified at target 10.5 | Not tested | Not tested | Not tested |
| macOS 27.2.1 with Leopard build via Rosetta | x86_64 | Leopard archive has four slices | App launched from the archive | Standalone tests, refresh, Copy Value and both summaries | Seven sections visible in the AppKit inspector |
| Mac OS X 10.4 Tiger | ppc | Build verified at target 10.4 with SDK 10.4u and original startup | Not tested | Not tested | Not tested |
| Mac OS X 10.4.4 Tiger | i386 | Build verified at target 10.4.4 with SDK 10.4u and original startup | Not tested | Not tested | Not tested |
| Mac OS X 10.3.9 Panther | ppc | Build verified with SDK and startup 10.3.9 | Not tested | Not tested | Not tested |
| Mac OS X 10.2.8 Jaguar | ppc | Build verified with SDK and startup 10.2.8 | Not tested | Not tested | Not tested |
| Mac OS X 10.1.5 Puma | ppc | Build verified with SDK and original startup 10.1.5 | Not tested | Not tested | Not tested |
| Mac OS X 10.0.4 Cheetah | ppc | Build verified with reconstructed 4Q12 link sysroot and original Cheetah startup | 4Q12 app not tested. Startup and arithmetic probes passed on 4K78 in QEMU G4 single-user mode. | Not tested | Not tested |
| Other macOS 27 releases, Apple Silicon | arm64 | Build verified | Not tested | Not tested | Not tested |
| macOS 27 on physical Intel | x86_64 | Unsupported | Unsupported | Unsupported | Unsupported |
| macOS 26.7.2 ARM / 26.6.1 Intel on GitHub runners | arm64 and x86_64 respectively | Build verified with both slices | Runtime verified in the hosted XCTest app | Functional verified for the 16 XCTest cases per runner | Not tested |
| macOS 26 Tahoe | arm64 and x86_64 on [eligible hardware](https://support.apple.com/en-la/122867) | Build verified | Not tested | Not tested | Not tested |
| macOS 15 Sequoia | arm64 and x86_64 | Build verified | Not tested | Not tested | Not tested |
| macOS 14 Sonoma | arm64 and x86_64 | Build verified | Not tested | Not tested | Not tested |
| macOS 13 Ventura | arm64 and x86_64 | Build verified | Not tested | Not tested | Not tested |
| macOS 12 Monterey | arm64 and x86_64 | Build verified at minimum 12.0 | Not tested | Not tested | Not tested on Monterey. Layout branch previously inspected on macOS 27 with 0.2.0. |
| macOS 11 Big Sur | arm64 and x86_64 | Source compatibility verified. Build verified at minimum 11.0 on both slices through CI. | Not tested | Not tested | Not tested |

**Source compatibility verified** means source-only type checking succeeded at the specified target. **Build verified** means both appropriate slices were compiled and linked with the required minimum or earlier. **Runtime verified** means a launch on the listed system. **Functional verified** and **UI verified** apply only to the workflows and appearance explicitly exercised there. **Partially supported** is reserved for a verified runtime with a major category or workflow missing on that configuration. **Planned** means future work. **Unsupported** applies to an excluded OS/hardware or to a bundle that cannot target it. **Not tested** means no matching evidence. Tests run on a newer host provide build and host evidence only.

macOS 27 is supported by Apple on [Apple Silicon models](https://support.apple.com/en-us/127255). Earlier historical targets remain planned as listed in the [roadmap](../../ROADMAP.md). Lisa remains out of scope. See [Phase 3.0 details](../phases/phase-3.0.md) and the [manual validation plan](manual-testing.md).

The 0.3.3 consolidation preserves the Snow Leopard build floor. Historical runtime evidence remains open. See the [Intel runtime protocol](intel-runtime.md) and [Phase 3.3](../phases/phase-3.3.md).

Legacy loader output may omit an encoded minimum. See the [Phase 4.1 report](../phases/phase-4.1.md) for the evidence available per slice.

For the consolidation profiles and emulator evidence, see [Phase 4.4](../phases/phase-4.4.md) and the [historical runtime plan](historical-runtime.md).

## Classic PowerPC

| Candidate OS | Build evidence | Runtime | Functional and UI |
| --- | --- | --- | --- |
| Mac OS 8.0–8.1 PPC | 32-bit PPC CFM/PEF, provisional System 7.1.2 API floor | Untested | Untested |
| Mac OS 8.5–8.6 PPC | Same CFM product | Untested | Untested |
| Mac OS 9.0–9.2.2 PPC | Same CFM product | Untested | Untested |

[Classic build, imports and validation protocol](../phases/phase-5.0.md)

## Classic Motorola 68k

| Candidate OS | Build evidence | Runtime | Functional and UI |
| --- | --- | --- | --- |
| Mac OS 8.0–8.1 on 68040/68LC040 | Traditional CODE 0/1, 68000 instruction audit, no FPU instructions | Untested | Untested |
| Mac OS 9 on PowerPC, using Apple 68k emulation | Same traditional 68k product | Untested | Untested |

[68k evidence and validation protocol](../phases/phase-5.1.md)

## System 7 candidates

| System and eligible architecture | Build evidence | Runtime |
| --- | --- | --- |
| System 7.0/7.0.1 and applicable System 7.1 variants, 68k | Traditional CODE 0/1, 68000 instruction and no-FPU audit | Macintosh Plus / 4 MiB / System 7.0.1 UK Disk Tools: 24-bit guest, standard 68k and Fat 68k slice exercised. Other System 7 configurations untested. |
| System 7.1.2, early Power Macintosh | CFM/PEF, InterfaceLib-only imports, generic PPC tuned for 601 | Untested |
| System 7.5–7.5.5 on eligible 68k/PPC machines | Same Classic builds | Untested |
| Mac OS 7.6/7.6.1 on eligible 32-bit-clean 68030+ and PPC machines | Same Classic builds | Untested |

[System 7 API and hardware evidence](../phases/phase-5.2.md)

## Classic Fat

| Profile | Build and format evidence | Historical runtime |
| --- | --- | --- |
| `classic-fat` | Debug and Release. Traditional 68000 CODE 0/1 and native PowerPC PEF, both exact against independent component audits. HFS round trip and reproducible ZIP. | Native 68k slice launched and exercised on 512Ke / 3.2 and Plus / 3.0, 6.0.8 and 7.0.1 UK Disk Tools in Mini vMac. Native PPC launch remains unverified. |

## System 6 candidates

| Target | Build evidence | Historical runtime |
| --- | --- | --- |
| System 6.0–6.0.3 on 68k | Traditional 68000 CODE, guarded SysEnvirons and polling fallback. Provisional API floor. | Pending |
| System 6.0.4–6.0.8 on 68k | Guarded Gestalt, ROM and trap-table checks, native WaitNextEvent when available. | 6.0.8: Plus / Mini vMac (all sections, reports and Quit); separate MultiFinder functional replay on Plus 4 MiB. Other releases pending |
| Classic Fat on System 6 | Exact 68k CODE and PPC PEF; verified transport forks. | Native 68k slice tested on listed Plus / Mini vMac target; PPC not exercised. |

[Phase 6.0 compatibility audit](../phases/phase-6.0.md)

## System Software 3–5 candidates

| Target | Build evidence | Historical runtime |
| --- | --- | --- |
| System 3.0–3.2 and 4.0 on matching 128 KiB-ROM models | Traditional 68000 CODE, ROM/System fallback, original List Manager and Finder polling | 3.0 on Plus and 3.2 on 512Ke / Mini vMac (all sections, reports and Quit); other releases pending |
| System 4.1, 4.2 (Software 5.0), 4.3 (Software 5.1) | Guarded SysEnvirons and optional WaitNextEvent; both event paths on 68k | Pending |
| Classic Fat on early Finder | Both components and fork-preserving package verified | Native 68k slice tested on Plus / 3.0 and 512Ke / 3.2 in Mini vMac. |

[Phase 6.1 compatibility audit](../phases/phase-6.1.md)

## Original 64 KiB ROM candidate

| Target configuration | Architecture | Historical runtime |
| --- | --- | --- |
| Macintosh 128K, System 1.0 / Finder 1.0 | Motorola 68000, 128 KiB RAM | Mini vMac: Finder launch and interactive checks; Clipboard handoff caveat |
| Macintosh 128K and 512K, System 1.1 / Finder 1.1g | Motorola 68000, original 64 KiB ROM | Mini vMac: Finder launch and interactive checks; Clipboard handoff caveat |
| Macintosh 128K and 512K, System 2.0 / Finder 4.1 on original MFS media | Motorola 68000, original 64 KiB ROM | Mini vMac: Finder launch and interactive checks |

The new profile is separate from the thin System 3.0 and Fat products.
See [Phase 6.2](../phases/phase-6.2.md) for the exact emulator matrix,
feature checks, transport evidence and limitations. Physical hardware
and floppy launch are not verified.


## Phase 6.3 evidence and Phase 8 status

See the [exact Phase 6.3 emulator rows](../phases/phase-6.3.md#historical-runtime)
for per-configuration evidence and the [QA foundation](phase-8-qa.md) for
separate Build, Static, Launch, Functional, Stability, Physical and
Blocked/Untested statuses. A successful Classic build or transport check
does not establish launch on a different Finder or CPU.


## Phase 7.0 dispatcher prototype

The [exact dispatch routes and evidence](../phases/phase-7.0.md) are
separate from this product-profile table. A selected profile or embedded
slice is not an OS launch result. All independent profiles and their
recorded runtime limits are unchanged. Historical Mach-O entry
diagnostics and the Classic HFS alias/MFS combined laboratory images
are format experiments, not additional 1.0 support claims.

## Recorded Macintosh configurations

These observations apply only to the listed model, OS, profile and app build. Build 23 historical checks and build 26 UI captures are separate evidence. A translated capture is not a native Intel launch; a screenshot is not a full functional or stability test. Existing phase reports remain the sources for the full procedures and results.

| Macintosh | Operating system | App architecture | Version (build) / profile | Evidence | Environment | Scope | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Macintosh 128K | System 1.0 | 68k | 0.6.3 (23) / `classic-early-68k` | Emulator | Mini vMac, with writable startup disk | Launch and functional checks passed; 120 reports and 60 refreshes recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh 128K | System 1.1 | 68k | 0.6.3 (23) / `classic-early-68k` | Emulator | Mini vMac, with writable startup disk | Launch and functional checks passed; 120 reports and 60 refreshes recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh 128K | System 2.0 | 68k | 0.6.3 (23) / `classic-early-68k` | Emulator | Mini vMac | Launch and functional checks passed; 120 reports and 60 refreshes recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh 512K | System 1.1 | 68k | 0.6.3 (23) / `classic-early-68k` | Emulator | Mini vMac, with writable startup disk | Launch and functional checks passed; short repeat only. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh 512K | System 2.0 | 68k | 0.6.3 (23) / `classic-early-68k` | Emulator | Mini vMac | Launch and functional checks passed; short repeat only. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh 512Ke | System 3.2 | 68k | 0.6.3 (23) / `classic-early-68k` | Emulator | Mini vMac | Launch and functional checks passed; short repeat only. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 3.0 | 68k | 0.6.3 (23) / `classic-early-68k` | Emulator | Mini vMac | Launch and functional checks passed; short repeat only. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 6.0.8 | 68k | 0.6.3 (23) / `classic-early-68k` | Emulator | Mini vMac | Launch and functional checks passed; short repeat only. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh 512Ke | System 3.2 | 68k | 0.6.3 (23) / `classic-68k` | Emulator | Mini vMac | Launch and functional checks passed. No prolonged stability run recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 3.0 | 68k | 0.6.3 (23) / `classic-68k` | Emulator | Mini vMac | Launch and functional checks passed. No prolonged stability run recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 6.0.8 | 68k | 0.6.3 (23) / `classic-68k` | Emulator | Mini vMac | Launch and functional checks passed. No prolonged stability run recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 6.0.8 | 68k | 0.6.3 (23) / `classic-68k` | Emulator | Mini vMac, 4 MiB, MultiFinder | Launch and functional checks passed. No prolonged stability run recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 7.0.1 | 68k | 0.6.3 (23) / `classic-68k` | Emulator | Mini vMac, 4 MiB, UK Disk Tools | Launch and functional checks passed. No prolonged stability run recorded. Partial System 7 environment, not a full installation. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh 512Ke | System 3.2 | 68k | 0.6.3 (23) / `classic-fat` | Emulator | Mini vMac | Launch and functional checks passed. No prolonged stability run recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 3.0 | 68k | 0.6.3 (23) / `classic-fat` | Emulator | Mini vMac | Launch and functional checks passed. No prolonged stability run recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 6.0.8 | 68k | 0.6.3 (23) / `classic-fat` | Emulator | Mini vMac | Launch and functional checks passed. No prolonged stability run recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 6.0.8 | 68k | 0.6.3 (23) / `classic-fat` | Emulator | Mini vMac, 4 MiB, MultiFinder | Launch and functional checks passed. No prolonged stability run recorded. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh Plus | System 7.0.1 | 68k | 0.6.3 (23) / `classic-fat` | Emulator | Mini vMac, 4 MiB, UK Disk Tools | Launch and functional checks passed. No prolonged stability run recorded. Partial System 7 environment, not a full installation. | [Record](https://github.com/Rarmash/MacInfo/blob/v0.6.3/docs/phases/phase-6.3.md#historical-runtime) |
| Macintosh 128K | System 1.0 | 68k | 0.7.2 (26) / `classic-early-68k` | Emulator | Mini vMac | Published UI capture; not a repeat of the full build 23 tests. | [Record](https://github.com/Rarmash/MacInfo#screenshots) |
| Macintosh Plus | System 6.0.8 | 68k | 0.7.2 (26) / `classic-68k` | Emulator | Mini vMac | Published UI capture; not a repeat of the full build 23 tests. | [Record](https://github.com/Rarmash/MacInfo#screenshots) |
| Macintosh Plus | System 7.0.1 | 68k | 0.7.2 (26) / `classic-fat` | Emulator | Mini vMac, UK Disk Tools | Published UI capture; not a repeat of the full build 23 tests. | [Record](https://github.com/Rarmash/MacInfo#screenshots) |
| MacBook Pro (14-inch, M5 Pro, Mac17,9) | macOS 27.2.1 (26B131) | ARM64 | 0.7.2 (26) / `modern` | Physical hardware | Mac17,9, M5 Pro, 24 GB, native execution | Published SwiftUI UI capture on real hardware; no other model identifiers or OS versions are implied. | [Record](https://github.com/Rarmash/MacInfo/blob/master/docs/screenshots/modern-overview.png) |
| MacBook Pro (14-inch, M5 Pro, Mac17,9) | macOS 27.2.1 (26B131) | x86_64 | 0.7.2 (26) / `legacy-intel` | Rosetta 2 | Mac17,9, M5 Pro, 24 GB, translated execution | Published AppKit UI capture under Rosetta 2; not historical Intel OS testing. | [Record](https://github.com/Rarmash/MacInfo/blob/master/docs/screenshots/legacy-overview.png) |
| Macintosh 128K | System 1.0 | 68k | 0.6.3 (23) / `classic-early-68k` | Known issue (emulator) | Mini vMac, write-protected startup disk | Finder can lose long Clipboard exports after Quit. Use a writable copy of the startup disk. The app can remain on a separate transfer disk. | [Record](https://github.com/Rarmash/MacInfo/blob/master/docs/compatibility/early-mfs.md) |
| Macintosh 512K | System 1.1 | 68k | 0.6.3 (23) / `classic-early-68k` | Known issue (emulator) | Mini vMac, write-protected startup disk | Finder can lose long Clipboard exports after Quit. Use a writable copy of the startup disk. The app can remain on a separate transfer disk. | [Record](https://github.com/Rarmash/MacInfo/blob/master/docs/compatibility/early-mfs.md) |

## MacInfo 0.7.2 Modern functional runs

Two operator-reported QA Toolkit runs used the same [standalone Modern archive](https://github.com/Rarmash/MacInfo/releases/download/v0.7.2/MacInfo-0.7.2-modern-universal.zip), MacInfo 0.7.2 (build 26), on a 14-inch MacBook Pro (Mac17,9, Apple M5 Pro, 24 GB RAM) running macOS 27.2.1 (26B131). These checks did not exercise the experimental all-in-one dispatcher.

| Execution | Build | Static | Launch | Functional | Stability | Physical |
| --- | --- | --- | --- | --- | --- | --- |
| Native ARM64 | Untested | Passed | Passed | Passed for the workflows listed below | Untested | Passed on this Apple Silicon Mac only |
| x86_64 via Rosetta 2 | Untested | Passed | Passed | Passed within the reported translated run | Untested | Not applicable to this translated execution |

In the native run, CPU and RAM readings were checked against `system_profiler` and `sysctl`. The operator also checked the interface, refresh, copying values, both summaries, and quitting. The Rosetta 2 result is for the Modern profile, not Legacy AppKit; it does not verify launch on Intel hardware or an older macOS release. Both runs are partially tested, not a full compatibility or stability pass. This section does not start Phase 8.

<!-- BEGIN ACCEPTED QA TOOLKIT RUNS -->

## Accepted QA Toolkit runs

Owner-approved operator reports. These observations apply only to the OS, artifact and execution environment recorded for each run. They do not change the support matrix above.

No Toolkit reports have been accepted into this ledger yet.

<!-- END ACCEPTED QA TOOLKIT RUNS -->
