# Architecture

The monorepo keeps the language-independent specification and compatibility evidence in `docs/`. Each implementation lives in `platforms/` and can use its own era-appropriate SDK and toolchain. Phase 1 creates `modern-macos`; other platform folders can be added when their work begins.

The modern target contains a model for readings, grouped equipment and snapshots, plus formatting and summary export in `Snapshot.swift`. `SystemProvider` reads native APIs behind an asynchronous, replaceable `SnapshotProvider` protocol. `Peripherals.swift` handles disks, displays and batteries. The observable inspector collects a snapshot off the main actor and publishes it as a unit. The provider briefly switches to the main actor to read AppKit screen metadata. SwiftUI views display the snapshot and integrate with AppKit’s pasteboard and About panel. Normal and diagnostic exports are projections of the same snapshot. XCTest fixtures are in a separate target.

The app entry point selects a SwiftUI single-window scene from macOS 13 or a legacy window group. Both use the same commands, observable inspector and detail content. Native navigation and row wrappers vary by API availability. The provider reports a Metal family as unavailable when the OS lacks its query API. SwiftUI uses the linked SDK's native appearance.

Modern Release builds combine arm64 and x86_64 Mach-O slices. A future historical package would require independent experiments with launch selection, bundles and signatures. Keep older implementations free to ship their own executable or disk image.

The `modern` and `big-sur` build profiles share one Xcode project and checkout. Each keeps its own build, test and report directories. Toolchain selection is local to the command. See the [build guide](docs/build.md) and [historical environment notes](docs/compatibility/historical-environments.md).

`platforms/legacy-intel` is an independent Objective-C/AppKit app with an injectable snapshot provider, a Foundation reading model and formatters, programmatic Cocoa views and stand-alone Objective-C tests. It shares the product name, version and [data contract](docs/specification/system-information.md) with the SwiftUI app. The legacy build reads the product version from the shared modern project's build settings. It produces its own x86_64 bundle. The profiles are packaged separately because both implementations have x86_64 slices.
