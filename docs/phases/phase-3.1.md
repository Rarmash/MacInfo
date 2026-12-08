# Phase 3.1 · OS X Lion through macOS Sierra

MacInfo 0.3.1 (build 8) reuses the Objective-C/AppKit implementation. The candidate profile targets **x86_64 OS X 10.7**. The build and archive for that target remain pending. The verified Intel floor remains **macOS 10.13** with Xcode 16.4 and macOS SDK 15.5.

## Toolchain and host

| Option | Toolchain and SDK | Host and target evidence |
| --- | --- | --- |
| Xcode 9.4.1 (selected candidate) | Apple LLVM 9.1, bundled ld, macOS 10.13 SDK (10.13.4 SDK release) | Intel High Sierra 10.13.2 or newer per Apple. The profile pins 10.13.6. Candidate target 10.7 and 64-bit ARC. Historical link and import audit pending. |
| Xcode 10.3 | Apple LLVM 10.0.1, bundled ld, macOS 10.14 SDK | Intel Mojave 10.14.3 or newer per Apple. Alternative candidate for 10.7–10.12 x86_64; exact linker floor and runtime imports require verification. macOS 10.14 SDK excludes i386. |
| Xcode 8.3.3 | Apple LLVM 8.1 and bundled ld, macOS 10.12 SDK | Intel Sierra. Native compiler predates Clang’s Objective-C `@available` syntax. It would require alternate guards. Its actual link floor and runtime imports for this application are untested. |
| Xcode 16.4 and 27.2 | Bundled Apple Clang and ld, SDK 15.5 and 27.2 respectively | Existing verified profiles with minima 10.13 and 12.0. The newest SDK was used for syntax-only checks, without changing its link floor. |
| Upstream LLVM / osxcross | Would need a pinned Clang, ABI-compatible cctools/ld64 or Mach-O linker, and an authorized Apple SDK | Experimental on Linux, Intel or ARM hosts. Compiling x86_64 objects is insufficient. Verify linker support for the historical load command, Objective-C ARC/imports, weak frameworks, and the resulting binary. No public SDK cache or redistribution. |
| XcodeLegacy | Installs historical SDKs and tools into Xcode | Experimental and would modify Xcode. An SDK alone does not establish a compatible linker or runtime. No installation or patching performed. |

Xcode 9/10 have no supported native Apple Silicon host. Rosetta translates x86_64 user applications on supported modern macOS and does not provide the old host OS or make this combination supported. The free standard Intel GitHub runner uses macOS 15 with Xcode 16.4; there is no High Sierra or Mojave standard runner. Keep the existing workflows and use the [owner build procedure](../build.md#build-the-lion-candidate). Obtain Xcode and Apple SDKs through Apple and keep them local under their separate terms. The application and project-owned resources use MIT.

UTM and QEMU can emulate an x86_64 CPU on Apple Silicon. ARM virtualization does not run Intel High Sierra. No usable High Sierra guest was identified. The available Parallels Windows guest is unrelated. For an exploratory UTM/QEMU build host, plan roughly 40–60 GB for High Sierra 10.13.6, Xcode, the checkout and working space. Use only a legitimately obtained Apple installer on Apple hardware, subject to its terms. A separate Lion 10.7.5 runtime target can use compatible Intel hardware. Intel Apple hardware is the first choice for build and runtime evidence. Transfer a Git checkout or Git bundle in and the app archive and reports out. Do not copy SDKs or system libraries into the transfer or CI.

[Apple Xcode requirements](https://developer.apple.com/xcode/system-requirements/) · [Apple downloads](https://developer.apple.com/download/all/) · [Xcode 10 notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-10-release-notes) · [Historical toolchain records](https://xcodereleases.com/) · [XcodeLegacy](https://github.com/devernay/xcodelegacy) · [osxcross](https://github.com/tpoechtrager/osxcross) · [GitHub-hosted runners](https://docs.github.com/actions/using-github-hosted-runners/about-github-hosted-runners)

## Compatibility audit

| Target | Expected native behavior and fallback | Evidence |
| --- | --- | --- |
| 10.12 Sierra | Native split view, conditional Metal, CGL renderer list and Mach compressor counters | Source-only check |
| 10.11 El Capitan | Same paths as Sierra. Metal availability still depends on the system and GPU. | Source-only check |
| 10.10 Yosemite | Native split view, plain AppKit controls and CGL renderer inventory. Metal is inapplicable. | Source-only check |
| 10.9 Mavericks | Native plain split view and basic format for durations and OS version. Compressor readings require sufficient VM fields. | Source-only check |
| 10.8 Mountain Lion | Plain split view and native Aqua. Compressor and Metal are inapplicable. Backing pixel dimensions can be queried. | Source-only check |
| 10.7 Lion | Native Aqua and autoresizing, no Metal or compressor. Uses the logical display mode and old byte formatter. | Source-only check |

The shared inspector preserves the sidebar, Overview, native menus and toolbar, About, resizing, Command-R, per-value copy and both summary exports. Before macOS 10.13 it uses an ordinary `NSSplitView` with autoresizing masks and traditional label fields. The table style and modern initializers depend on runtime and SDK availability. There is no custom appearance renderer.

The source retains x86_64 ARC, synthesized properties, collection and boxed literals, autorelease pools and CF ownership transfers. Collection subscripting was replaced with older selectors because it depends on collection classes on the target OS. There are no explicit zeroing weak properties or GCD requirements in the legacy implementation. ARC runtime imports and any availability-support symbols must be checked on the actual historical linker output. Use `nm -m -u` and `otool -l`; confirm that the linker emits `LC_VERSION_MIN_MACOSX` with 10.7 and that a present Metal framework has only a weak load command. A newer-host signature check is independent of Lion launch behavior.

The model catalog adds verified 2011–2012 Mac mini and 2012 MacBook Air generations. Shared identifiers keep the common generation. [Mac mini identifiers](https://support.apple.com/en-us/102852) · [MacBook Air identifiers](https://support.apple.com/en-us/102869) · [2011 Mac mini Server identifier](https://everymac.com/systems/apple/mac_mini/mac-mini-aluminum-unibody-faq/differences-between-mid-2011-aluminum-unibody-mac-mini-models.html)

The provider uses count-checked Mach data and falls back to baseline VM counters, honors sysctl errors, keeps hardware and process architecture distinct, and enumerates CGL renderers with no persistent OpenGL context. Recognized renderer IDs can identify Intel, AMD/ATI, NVIDIA and software families. Unrecognized or virtual renderer IDs stay visible. Disk Arbitration, IOKit and `statfs` remain filesystem-independent; HFS+ and APFS are exercised by fixtures and no physical SATA, USB, FireWire or Thunderbolt coverage on historical hosts exists yet. Power preserves the documented IOPowerSources internal-battery filter and checks for optional readings. Audit IOPowerSources keys and deprecated IOKit display declarations with the actual Xcode 9 SDK. The icon is a standard ICNS bundle resource with a 128 px `ic07` PNG and additional `ic04`, `ic11` and `ic13` images. Finder and Dock rendering still require a historical runtime check.

Syntax-only checks used Apple clang 21 and SDK 27.2 with strict availability diagnostics for each target from 10.12 to 10.7. The conditional build without Metal headers was also checked at 10.7. These checks cover source availability in the available SDK. The Xcode 9 headers, linker and runtime still require verification.

## Snow Leopard research only

OS X 10.6 would require separate i386 and x86_64 checks, including load commands, symbol imports, bundle resources and signatures. Start from official Xcode 3.2.6/macOS 10.6 SDK for a historical AppKit and Mach-O baseline. Its compiler predates modern ARC and availability syntax. A later compatible Apple Clang plus a legitimate historical SDK and ld would need separate proof. The 10.6 runtime cannot be assumed to provide ARC zeroing weak support. Evaluate extracting CF/C collectors and isolated MRC-compatible model or AppKit components, and verify weak and ownership behavior per translation unit. No Snow Leopard port is included.

## Build, runtime and artifact evidence

Local Debug and Release builds passed for `modern` and `legacy-intel-local` with Xcode 27.2 and SDK 27.2, at a 12.0 minimum. The modern suite passed all 16 XCTest cases. Legacy Intel passed its standalone model, fixture and live-provider tests under Rosetta. A separate local x86_64 test executable compiled with `MI_DISABLE_METAL` passed that suite and had no Metal load command. Both local archives passed ZIP round-trip, SHA-256, license and signature checks. Local `legacy-lion` preflight rejected Xcode 27.2 as expected.

| Regression run | Observed result | Download |
| --- | --- | --- |
| [Modern](https://github.com/Rarmash/MacInfo/actions/runs/48074276473) | macOS 27.0.1 ARM64 runner, 16 XCTest cases, Universal ZIP with minimum 12.0 on both slices | [Modern archive](https://github.com/Rarmash/MacInfo/actions/runs/48074276473/artifacts/16174242392) |
| [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48074276339) | macOS 15.7.9 Intel runner, standalone model, fixture and live-provider suite, x86_64 ZIP with minimum 10.13 and weak Metal load | [Legacy Intel archive](https://github.com/Rarmash/MacInfo/actions/runs/48074276339/artifacts/16174191006) |
| [Big Sur](https://github.com/Rarmash/MacInfo/actions/runs/48074278377) | Xcode 26.6 and SDK 26.5, 16 XCTest cases per runner (macOS 26.7.2 ARM64 and 26.6.1 Intel), Universal ZIP with minimum 11.0 on both slices | [Big Sur archive](https://github.com/Rarmash/MacInfo/actions/runs/48074278377/artifacts/16172718221) · [Intel build reports](https://github.com/Rarmash/MacInfo/actions/runs/48074278377/artifacts/16174036904) |

The downloaded archives passed SHA-256, license and signature verification and their executable architectures, SDK versions and load-command minima matched the profiles.

On macOS 27.2.1 (26B131), the local ARM64 modern app showed the native Liquid Glass toolbar and sidebar in dark appearance, displayed the expected Mac17,9, Apple M5 Pro and 24 GB, and produced the diagnostic export. On the same host, the downloaded Legacy Intel bundle launched as x86_64 under Rosetta. The version and MIT notice appeared in About. Both summaries copied successfully and the snapshot uptime changed after Refresh. The diagnostic report identified the startup APFS volume and three mounted read-only HFS+, FAT32 and ExFAT disk images. The downloaded Big Sur Universal bundle also launched natively on macOS 27.2.1, showed Overview and the sidebar, and produced the diagnostic export. Historical physical devices and the plain split-view branch require separate runtime checks. Big Sur and 10.7–10.15 runtime remain unverified in this phase.

The missing component is the supported Intel High Sierra host with official Xcode 9.4.1 and SDK 10.13. Follow the [build and transfer instructions](../build.md#build-the-lion-candidate), verify the resulting x86_64 artifact, and test that exact artifact on Lion. The final version tag is gated on the historical build criteria.

The [Apple Silicon cross-compilation experiment](phase-3.1-cross-compilation.md) records the Rosetta probe and the SDK extraction path. Its results leave the historical MacInfo build status unchanged.
