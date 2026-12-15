# Architecture

The monorepo keeps the language-independent specification and compatibility evidence in `docs/`. Each implementation lives in `platforms/` and can use its own era-appropriate SDK and toolchain. Phase 1 creates `modern-macos`; other platform folders can be added when their work begins.

The modern target contains a model for readings, grouped equipment and snapshots, plus formatting and summary export in `Snapshot.swift`. `SystemProvider` reads native APIs behind an asynchronous, replaceable `SnapshotProvider` protocol. `Peripherals.swift` handles disks, displays and batteries. The observable inspector collects a snapshot off the main actor and publishes it as a unit. The provider briefly switches to the main actor to read AppKit screen metadata. SwiftUI views display the snapshot and integrate with AppKit’s pasteboard and About panel. Normal and diagnostic exports are projections of the same snapshot. XCTest fixtures are in a separate target.

The app entry point selects a SwiftUI single-window scene from macOS 13 or a legacy window group. Both use the same commands, observable inspector and detail content. Native navigation and row wrappers vary by API availability. The provider reports a Metal family as unavailable when the OS lacks its query API. SwiftUI uses the linked SDK's native appearance.

Modern Release builds combine arm64 and x86_64 Mach-O slices. A future historical package would require independent experiments with launch selection, bundles and signatures. Keep older implementations free to ship their own executable or disk image.

The `modern` and `big-sur` build profiles share one Xcode project and checkout. Each keeps its own build, test and report directories. Toolchain selection is local to the command. See the [build guide](docs/build.md) and [historical environment notes](docs/compatibility/historical-environments.md).

`platforms/legacy-intel` is an independent Objective-C/AppKit app with an injectable snapshot provider, a Foundation reading model and formatters, programmatic Cocoa views and stand-alone Objective-C tests. It shares the product name, version and [data contract](docs/specification/system-information.md) with the SwiftUI app. The legacy build reads the product version from the shared modern project's build settings. It produces its own x86_64 bundle. The same source list serves `legacy-intel`, `legacy-intel-local` and the candidate `legacy-lion`. The latter uses a shell build with Apple Clang and its bundled SDK, independently of Xcode project format. AppKit uses a traditional split view before macOS 10.13. Metal is optional at build and launch, and the CGL renderer inventory remains independent. The profiles are packaged separately because both implementations have x86_64 slices. The Snow Leopard profile compiles shared AppKit sources twice with MRC and merges i386 and x86_64. Explicit ivars and synthesis support the fragile i386 runtime. The other AppKit profiles retain ARC. See the [Phase 3.2 report](docs/phases/phase-3.2.md).

The Snow Leopard bundle retains its independent Intel pipeline. Lion remains an ARC reference and Legacy Intel retains newer SDK readings and native Intel CI. See the [consolidation comparison](docs/phases/phase-3.3.md).

[Phase 4.0](docs/phases/phase-4.0.md) records the PowerPC toolchain preflight for future reuse of the historical MRC implementation.

The Leopard and Tiger profiles share the Objective-C/AppKit code and use MRC. Leopard combines the existing GCC PowerPC slices with Xcode 9.4.1 Intel slices. Tiger uses the same frontends and links both 32-bit slices with Darwin XTools against SDK 10.4u. [Phase 4.1](docs/phases/phase-4.1.md)

Panther and Jaguar extend the same MRC AppKit implementation. They use the matching SDK startup, a patched native-host linker and a 64-bit long double ABI. Their storage provider lists whole IOKit media and mounted volumes independently. [Phase 4.2](docs/phases/phase-4.2.md)

Puma uses the same MRC AppKit implementation as Jaguar. It selects the original SDK 10.1.5 headers and startup, with early display and battery APIs. [Phase 4.3](docs/phases/phase-4.3.md)

Cheetah uses the same AppKit and MRC layer as Puma with historical Objective-C string literals, flat namespace linkage and the original Cheetah OpenGL inputs.

The Classic Motorola 68k and PowerPC builds share a bounded C snapshot with independent Toolbox providers and List Manager views. It exports through the original Scrap Manager with an exact-sized temporary buffer. The same layout uses the QuickDraw screen bitmap and supports 512 × 342 geometry. Build and runtime evidence are recorded in [Phase 5.0](docs/phases/phase-5.0.md). See [Classic Mac OS architecture](docs/compatibility/classic-architecture.md).

The Classic Fat profile combines audited thin components with Retro68 Rez. Shared type/ID pairs must agree in payload, attributes and name. The data fork carries PEF and the resource fork carries traditional CODE, PPC cfrg and a single copy of the interface. Finder sees APPL/McIn. [Phase 5.3](docs/phases/phase-5.3.md)

The Classic 68k build checks the active ROM and System trap tables before optional calls. System 6 can supply capabilities through SysEnvirons and events through SystemTask/GetNextEvent. PPC retains its CFM InterfaceLib path. [Phase 6.0](docs/phases/phase-6.0.md)

For System 3–5 the 68k adapter can use documented ROM and System globals when both capability managers are absent. It validates the early List Manager package and selects the File Manager path before making volume calls. A build-local relocator checks BSS allocation and uses the Toolbox sentinel. [Phase 6.1](docs/phases/phase-6.1.md)

## Original Macintosh Classic profile

The early 68k build is part of the shared Classic C/Toolbox implementation,
not a fourth application. It shares the reading-state and section concepts
but substitutes one bounded on-demand section for the large snapshot and
uses a single native QuickDraw window without List Manager. It avoids
using a late-system capability test to infer original ROM functionality.
The separate 400 KiB MFS artifact preserves both forks and Finder identity
without changing HFS transport for the existing Classic profiles.


## Classic consolidation boundaries

The thin 68k and PPC applications share the native Toolbox inspector, row
model, report schema and resources. They keep separate start/loader
artifacts; Classic Fat combines their two executable formats and does not
introduce a third runtime. The compact profile shares state vocabulary and
the low-level data contract, not the resident table or List Manager UI.
It refreshes only the current section and collects reports one section
at a time. Importing the standard snapshot, later trap paths or List
Manager into the original-ROM product would regress its design and is
not required for consistent data. Profile-specific fields may differ:
unavailable means no reliable reading, not-applicable means the field
doesn't describe this configuration, and an API error is distinct from
both. A successfully reported absence is a real observation.

See [Phase 6.3](docs/phases/phase-6.3.md) for the measured limits,
[Phase 7 packaging options](docs/compatibility/phase-7-packaging.md)
for design only, and the [Phase 8 QA foundation](docs/compatibility/phase-8-qa.md)
for evidence boundaries.


## Offline universal dispatcher

`platforms/universal-macos` has a small native entry point, a portable
profile selector, a bounded Mach-O preflight, and a local assembler.
The executing slice selects an era-specific native app. The selector
runs without network, shell, or filesystem-supplied policy; a manifest
records exact package evidence but cannot override dispatch. `execv`
keeps one process and preserves the payload's framework and resource
layout. It does not merge application implementations. The outer
bundle's identity and nested apps' existing identities still require
Finder/Dock/event validation before promoting the prototype.

Keep Classic HFS and MFS transports separate from the modern bundle.
Historical runtime evidence, measured constraints and options are in
[Phase 7.0](docs/phases/phase-7.0.md).
