# Roadmap

| Phase | Scope |
| --- | --- |
| 0 | Charter, language-independent specification, architecture, development rules, compatibility evidence |
| 1 | macOS 26/27, SwiftUI with system Liquid Glass, ARM64 and Intel where the OS runs |
| 1.1 | Modern macOS polish, diagnostics, runtime and interface validation, Phase 2 compatibility review |
| 2 | macOS 12–15 back deployment in the shared app. Big Sur remains a toolchain and runtime validation follow-up. |
| 2.1 | Multi-toolchain build profiles, artifact verification and Big Sur source fallbacks. Big Sur build and runtime verification remain open. |
| 2.2 | Manual ARM64 and Intel CI, artifact packaging and evidence. Big Sur build verified in CI. Runtime checks on macOS 11 remain open. |
| 2.3 | Modern CI on macOS 27, with native ARM64 tests and verified Universal artifacts. |
| 3.0 | Separate Objective-C and AppKit implementation for Intel macOS 10.13–10.15 |
| 3.1 | OS X 10.7–macOS 10.12 adaptations and verified 10.7 build profile. Historical runtime evidence pending. |
| 3.2 | Snow Leopard Intel Universal build (i386 and x86_64). Historical runtime checks pending. |
| 3.3 | Intel profile consolidation and historical runtime protocol |
| 4.0 | Leopard ppc and ppc64 build verified. Historical runtime pending. |
| 4.1 | Four-architecture Leopard and dual-architecture Tiger builds. Historical runtime pending. |
| 4.2 | Generic PowerPC builds for Panther 10.3.9 and Jaguar 10.2.8. Historical execution pending. |
| 4.3 | Puma 10.1.5 and Cheetah 10.0.4 PowerPC builds verified. Historical execution pending. |
| 4.4 | Mac OS X consolidation, historical runtime validation and Classic architecture research. |
| 5.0 | Classic PowerPC CFM/PEF, native Toolbox interface and fork-preserving build. Historical launch remains open. |
| 5.1 | Classic Motorola 68k CODE build for the Mac OS 8.x API baseline. Historical launch remains open. |
| 5.2 | System 7 API floors, compact monochrome layout and smaller Classic snapshot. Historical launch remains open. |
| 5.3 | Classic Fat packaging, reproducibility, memory audit and System 1–6 research. Historical Classic launch remains open. |
| 4.x | Earlier Mac OS X research and validation. |
| 5 | System 7 and Mac OS 8–9, 68k and PowerPC, Toolbox, Gestalt and Appearance Manager |
| 6 | System Software 1–6 research, QuickDraw and era-specific tooling |
| 6.0 | Classic 68k candidate targeting System 6.0. Macintosh Plus startup, event and memory validation pending. |
| 6.1 | System Software 3–5 on the 128 KiB ROM generation. System 3.0 API candidate and startup guard verified at build time. |
| 6.2 | Compact candidate for System 1–2 and the original 64 KiB ROM. Separate MFS transfer and historical runtime evidence. |
| 6.3 | Consolidate Classic evidence and fixes, preserve all four profiles, and prepare Phase 7 design and Phase 8 QA foundation. |
| 7.0 | Universal packaging prototype, offline selection, Classic co-existence experiments and signature boundaries. [Evidence and decision](docs/phases/phase-7.0.md). |
| 8 | Full compatibility and release validation across every supported Macintosh generation and OS version before MacInfo 1.0. |

Phase 7 depends on testing historical launchers and OS-specific loader and signature rules. UTM, QEMU, Retro68 and original Apple toolchains are candidates for the later phases.

The [Phase 5.3 research](docs/phases/phase-5.3.md#early-macintosh-research) proposes 6.0 for System 6, 6.1 for System Software 3–5, 6.2 for System 1–2 and 6.3 for consolidation. Phase 6.2 is covered in its [phase record](docs/phases/phase-6.2.md). See [Phase 6.3](docs/phases/phase-6.3.md) for Classic consolidation and [Phase 7 packaging options](docs/compatibility/phase-7-packaging.md) for the preliminary design. The Phase 7.0 prototype and final distribution options are documented separately. Shipping, any release and Phase 8 remain separate decisions.

## Phase 8 · MacInfo 1.0 release validation

- Turn the compatibility matrix into a release checklist. Cover every supported Macintosh generation, architecture, OS version and application profile, from original 68k/System 1 targets and Classic PowerPC through early Mac OS X, Intel macOS and modern Apple Silicon.
- Separate repeatable build/packaging checks from launch and functionality checks. Use lawful ROMs and boot media. Record the machine, OS/Finder build, configuration, artifact checksum and whether the evidence came from hardware, emulation or CI. Use real hardware for behaviors emulation cannot establish, such as physical media and device-specific reporting.
- Check installation or transfer, Finder/loader, startup, native UI and input, readings and unavailable states, reports/clipboard, memory under repeated use and clean exit. Verify media forks, executable slices, signing and notarization where applicable.
- Gate 1.0 on test evidence for the compatibility claims. Fix release-blocking defects or explicitly narrow any claim that remains unverified. See the [QA foundation](docs/compatibility/phase-8-qa.md) for status definitions and the 1.0 gate. Phase 8 is planned, not started.
