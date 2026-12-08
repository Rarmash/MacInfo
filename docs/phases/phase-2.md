# Phase 2 — Backward compatibility

MacInfo 0.2.0 (build 3) is one arm64/x86_64 macOS app with a minimum deployment target of 12.0. Xcode 27.2 (27B52), SDK 27.2, Apple Swift 6.4.2 and Apple clang 21.0 built it on macOS 27.2.1 (26B131). The SDK's `macosx` metadata lists deployment from 12.0 through 27.2.99 and both required architectures. See the [build guide](../build.md) and [Apple requirements](https://developer.apple.com/xcode/system-requirements/).

## Implementation

- macOS 13 and later use the single-window SwiftUI scene, NavigationSplitView, grouped forms and the existing Overview. macOS 26–27 use system Liquid Glass. Monterey uses a window group, NavigationView, native inset lists and an aligned label/value row. The window group can open multiple inspector windows with one shared snapshot.
- Both scene entry paths share the same ObservableObject inspector, sections, toolbar, app commands, SF Symbol availability checks and pasteboard code. Model images fall back to a desktop symbol. A missing navigation symbol leaves the navigation label visible. AppKit still manages About.
- Foundation formatting and native Darwin, Mach, Disk Arbitration, IOKit, Core Graphics and AppKit providers compile at 12.0. The Objective-C Metal capabilities used for older GPUs and multiple devices are unchanged. Metal 3 queries are gated at macOS 13 and Metal 4 at macOS 26. An OS without the API produces an unavailable diagnostic reading. An available query returning false produces “No”. APFS shared allocation, device classification and battery limits retain their previous semantics. See [provider details](modern-providers.md).

## Verification

- Audited the final sources with sequential Universal Debug builds at minima 15.0, 14.0, 13.0 and 12.0, and checked both slices with `vtool`. The app's standard Debug and Release builds use 12.0. At each build step the available automated tests ran on macOS 27.2.1, with 15 passing cases in each run. These runs do not establish old-OS behavior. The normal XCTest target uses 14.0 because the installed toolchain's XCTest libraries require it.
- `otool -L` showed system frameworks and Swift runtime dependencies in Release. `dyld_info -imports` showed weak imports for the newer SwiftUI Window, NavigationSplitView, grouped form and LabeledContent APIs. The Release has no Observation or XCTest dependency. The bundle contains the app icon and declares version 0.2.0, build 3 and minimum OS 12.0. Its local code signature passes strict verification.
- Release launched on the M5 Pro as arm64 and as x86_64 through Rosetta. The regular summary reported ARM64 hardware in both cases and independently reported the correct process ISA and Rosetta status. The native diagnostic export included the raw APFS identifier and the battery cycle API status. Live collection retained detection of the 1 TB internal SSD, shared startup allocation around 994.61 GB, 24 GB of memory and the two named displays.
- Compared modern Overview, Storage and Displays with the previous layout, and exercised sidebar selection, Keyboard navigation, refresh and report export. A separate local build explicitly selected the Monterey scene and detail branches to review the window, sidebar, Overview, Storage and Displays on macOS 27. This verifies the layout branch on the host. It cannot verify Monterey SwiftUI behavior, dyld loading or native styling.
- UTM listed Linux guests and Parallels listed Windows. No usable macOS 11–15 or 26 guest or physical Intel Mac was available. See the [matrix](../compatibility/matrix.md) and [manual validation plan](../compatibility/manual-testing.md).

## Big Sur

A macOS 26.5 SDK is present in Command Line Tools alongside SDK 27.2. The installed CLT binaries are still the 27.2-generation compiler. An exploratory, source-only typecheck with SDK 26.5 and an arm64 macOS 11 target identified unavailable SwiftUI task, symbol rendering, foreground-style and text-selection modifiers, Foundation formatting APIs and the renamed IOKit port constant. No Big Sur executable was linked or distributed.

The next Big Sur build needs availability fallbacks for those APIs and a matched official Xcode 26 toolchain on a supported build host. A parallel installation selected per command through `DEVELOPER_DIR` can reuse the project with a separate build directory and deployment configuration. Apple does not list macOS 27 as an Xcode 26.5 build host. No Xcode, SDK or virtual machine was installed during this phase.

The Release output is `build/Build/Products/Release/MacInfo.app`. Local UI captures are under `build/phase2-validation/`.
