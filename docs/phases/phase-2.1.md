# Phase 2.1 — Multi-toolchain infrastructure and Big Sur

MacInfo 0.2.1 (build 4) ships a locally verified modern profile. The Big Sur profile is ready for its first full-toolchain build. See the [build guide](../build.md) for commands, outputs and the Xcode 26 setup.

## Audit

The development Mac is arm64 on macOS 27.2.1 (26B131), with working Rosetta. The active full Xcode is 27.2 (27B52), with SDK 27.2, Swift 6.4.2 and Apple clang 21.0.0. SDK metadata declares macOS 12.0–27.2.99 and both arm64 and x86_64. CLT 27.2 also contains SDK 26.5. Its `SDKSettings.json` is registered to Apple's `com.apple.pkg.CLTools_SDK_macOS_LMOS` receipt, version 27.2.0.0.1792721145. The SDK supplies framework modules and stubs suitable for the source audit. The installed CLT compiler is still Swift 6.4.2. No full Xcode 26 installation was found.

Apple lists Xcode 26.5/26.6 with macOS SDK 26.5, Big Sur deployment and Tahoe 26.2–26.x as the supported host range. The existing UTM catalog had Linux guests and Parallels had Windows. See the [historical environment comparison](../compatibility/historical-environments.md). No additional toolchain or SDK was installed and the active Xcode selection was unchanged. [Apple Xcode requirements](https://developer.apple.com/xcode/system-requirements/)

## Big Sur source adaptations

| API or component | Minimum involved | Big Sur path and validation |
| --- | --- | --- |
| SwiftUI `.task` at window appearance | 12 | Use `.onAppear` and the existing start-once inspector. The inspector still launches collection asynchronously. Verified live collection at window launch on the current system. |
| SwiftUI `textSelection`, hierarchical symbol rendering and secondary foreground styles | 12 | Use plain system symbols and secondary color on Big Sur. The explicit Copy Value context command and accessibility action remain available when drag selection is unavailable. The 12+ path preserves existing presentation. |
| SwiftUI recent window scene, split navigation, grouped forms and `LabeledContent` | 13 | Reuse the native legacy WindowGroup, NavigationView, inset list and aligned rows. Test sidebar, report commands and About on real Big Sur. |
| Foundation number, percent and byte-count format styles | 12 | Use NumberFormatter and ByteCountFormatter. Keep clock precision, percent units and memory versus storage count styles. XCTest exercises localized decimals, percentages and both byte-count styles. DateComponentsFormatter and URLResourceValues are shared. |
| Renamed IOKit default port | 12 | Guard `kIOMainPortDefault` and use the original `kIOMasterPortDefault` on Big Sur. Both call the same enumeration API. Verify physical devices and volumes on an older OS. |
| Metal feature queries, SF Symbols and bundle assets | Capability-dependent | Keep Metal family checks gated at the existing OS thresholds. Use the existing symbol/name fallback. The modern icon catalog verified successfully. Check the asset compiler and rendered icon with the full Xcode 26 build and on Big Sur. |

The full app source passed the following source-only audit with the installed Swift 6.4.2 compiler and CLT SDK 26.5 for each architecture.

```sh
for arch in arm64 x86_64; do
    xcrun swiftc -typecheck -whole-module-optimization -swift-version 5 \
        -sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk \
        -target "$arch-apple-macos11.0" platforms/modern-macos/App/*.swift || break
done
```

Source compatibility evidence does not establish Xcode 26.6 project/asset compilation, linking, Swift runtime loading, launch or UI behavior on Big Sur. The project keeps its existing object format 77, one project and shared scheme, with a profile-controlled app minimum and the same generated plist and asset catalog. Parsing and assets were exercised in Xcode 27.2. Confirm them in Xcode 26.6 before accepting the Big Sur artifact.

## Verified locally

- Both modern configurations built and passed artifact verification. Each has two Mach-O slices at minimum macOS 12.0, SDK 27.2, original icon resources and a verified local signature. The Release uses approximately 1.4 MiB on disk. A successful Xcode 26 build is needed for an artifact-size, linking, runtime and UI comparison.
- All 16 XCTest cases passed. Tests build under a separate profile directory so the Debug and Release checksums remain valid after testing.
- Shell checks covered absent Xcode, wrong Xcode generation, simulated SDK mismatch, invalid profile and absent Big Sur artifact. Those paths returned errors without writing a Big Sur bundle. The modern reports record the source commit and dirty state, toolchain, SDK, per-slice minimum, dependencies, hashes and bundle identity.
- On macOS 27.2.1 the Release launched natively and under Rosetta. The clipboard summary identified version 0.2.1 (4) and the correct hardware and process architecture. On the native run, Overview, Storage, Displays, refresh and diagnostic export worked, and the light UI retained the native Liquid Glass toolbar and sidebar. The translated Processor view reported Rosetta correctly.
- Build and runtime evidence for Big Sur remains pending. Produce the candidate on a supported Tahoe system, verify it, and then test actual Big Sur and current macOS with that same artifact. No universal launcher or historical profile was added.

Release output is `build/modern/DerivedData/Build/Products/Release/MacInfo.app`. Reports and captures are under `build/modern/reports/` and `build/modern/validation/`.
