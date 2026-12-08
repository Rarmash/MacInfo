# Phase 2 compatibility research

This documents the preliminary 0.1.1 source review. See the [Phase 2 implementation and evidence](phase-2.md) for MacInfo 0.2.0.

This is a source and SDK review. The 0.1.1 deployment target is macOS 26.0. No earlier macOS build or launch was attempted during this review.

| Area | Availability and potential reuse |
| --- | --- |
| Metal | The Metal 4 family requires macOS 26. Guard the capability query on earlier releases and report the field as unavailable there. Metal 3's family is available from macOS 13. Ray-tracing support queries are available from macOS 11. |
| SwiftUI shell | `NavigationSplitView`, grouped Form styling, `LabeledContent` and the single-window scene require macOS 13. Observation's `@Observable` and the two-argument `onChange` require macOS 14. For macOS 11–12, evaluate an AppKit split view or the earlier SwiftUI navigation APIs. For macOS 11–13, evaluate `ObservableObject` and older `onChange` or selection handling. |
| Buttons and materials | Audit the convenience Button initializers and contextual accessibility actions at the chosen target. Keep the system toolbar and sidebar. Native Liquid Glass styling comes from the current OS and linked SDK. Earlier releases use their native appearance. |
| Formatting | Foundation's `FormatStyle` and formatted byte counts need newer Foundation versions than macOS 11 in places. Check overload availability and use `ByteCountFormatter` and `NumberFormatter` where necessary. |
| Core providers | Darwin, Mach, Core Graphics, Disk Arbitration and IOPowerSources interfaces largely predate macOS 11. Validate IOKit port aliases, Metal feature gates and Swift overlay availability. Probe optional sysctl and IO properties at runtime. APFS layout, Apple Silicon tier keys and disk transports vary by OS and hardware. |
| Display and export | `NSScreen.localizedName` and potential EDR support are available since macOS 10.15. Some screens may have no AppKit match. AppKit's About panel and pasteboard are reusable. |
| Intel | The same snapshot, catalog, formatting and peripheral providers can be reused where API availability permits. Hardware ISA, process ISA and Rosetta status remain separate fields. Real Intel graphics, CPU and peripherals still need validation. |

A contemporary two-slice SwiftUI executable does not solve historical packaging. Its linked runtime, dynamic libraries, SDK availability, per-slice minimum-OS load commands, signing and historic bundle conventions all affect which machines can launch it. Reuse the data contract across ports and evaluate a separate era-appropriate executable when those constraints diverge.

References: [Metal device inspection](https://developer.apple.com/documentation/metal/device-inspection), [NavigationSplitView](https://developer.apple.com/documentation/swiftui/navigationsplitview), [Observation](https://developer.apple.com/documentation/observation), [EDR support](https://developer.apple.com/documentation/metal/determining-support-for-edr-values).
