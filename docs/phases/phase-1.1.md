# Phase 1.1 — Polish and validation

MacInfo 0.1.1 (build 2) keeps the macOS 26.0 deployment target and the arm64/x86_64 Universal Binary. Overview now combines an offline model identity, essential hardware readings and a startup storage meter. The app has an original desktop-and-chip icon and uses the standard About panel. Normal exports match the user-facing availability policy. Diagnostic exports include raw identifiers, optional readings and failure reasons. See the [provider details](modern-providers.md) and [Phase 2 source review](phase-2-research.md).

## Build and runtime

- Xcode 27.2 (27B52) and macOS SDK 27.2 built Debug and Release. The Mach-O load commands for both slices report minimum macOS 26.0. The local Release bundle's ad hoc signature passes strict verification.
- All 13 XCTest cases passed on arm64. Coverage includes portable and desktop providers, Intel shared and dedicated GPU memory, multiple devices, a simulated virtual display and Retina mode, physical vs. virtual storage, shared APFS capacity policy, battery states and lookup failures, architecture and translation, hidden readings, and both report modes.
- Release launched natively and under Rosetta on Apple Silicon with macOS 27.2.1 (26B131). The translated UI and clipboard summary reported hardware ARM64, process x86-64 and Rosetta Yes. The native summary reported ARM64 for both and Rosetta No. Physical Intel and macOS 26 runtimes were unavailable.
- Compared against `sysctl`, `system_profiler`, `diskutil` and `pmset`. The app reported Mac17,9, Apple M5 Pro, 15 CPU cores in tiers of 5 and 10, 24 GB, Metal 4, two named displays, one physical 1 TB SSD, and the startup APFS allocation size around 994.61 GB. The battery charge and source agreed with `pmset` at sampling time. The time remaining is an estimate and varied between samples. Installed simulator volume images appeared as mounted volumes, separate from the physical device.
- A repeat Launch Services launch produced an on-screen window in approximately 331 ms. Recorded native Release snapshot passes took 5–18 ms in the final checks. The translated collection took 22 ms in the final check. These are local observations. AppKit screen metadata runs briefly on the UI actor. Other hardware queries run off it. Collection occurs on initial load and explicit refresh.

## Interface

- Inspected the light Release UI, standard About panel, default and compact window sizes, two displays, scrolling in Storage, switching categories with the arrow key, refresh with ⌘R, summary copy with ⇧⌘C, diagnostic export through the menu and the sidebar shortcut ⌃⌘S.
- Inspected the production SwiftUI views under Dark Aqua and high-contrast Dark Aqua in a separate visual harness. A compact fixture showed wrapping for a long model and display name and omitted Power. The app followed the current system accent. Alternate accents, global Reduce Transparency and a full spoken VoiceOver pass were not exercised. Accessibility inspection exposed sidebar rows, section headings and the storage progress indicator to AX.
- The multicolored Storage selection artifact was not reproduced during navigation and refresh on this system. The app uses the system selection material.
- Captures are local under `build/validation/`, including Overview in light and dark appearance, Storage, and the high-contrast compact display fixture.

The Release app is at `build/Build/Products/Release/MacInfo.app`. No additional SDK, VM or runtime was installed. See the [compatibility matrix](../compatibility/matrix.md) for what was built, run and visually checked.
