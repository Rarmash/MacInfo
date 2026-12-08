# macOS release validation

Record OS version and build, hardware model, process architecture, MacInfo version, and separate results for launch, functionality and appearance. Use a Release copy without the XCTest bundle. Verify the app signature and both slice minimums before transporting it.

| Runtime | UI and capability checks |
| --- | --- |
| 11 Big Sur | When a candidate build exists, check the Swift runtime and launch first, then the native sidebar, fallback rows, copy action, formatting and startup storage. Use actual Big Sur on ARM and Intel where available. |
| 12 Monterey | Check the WindowGroup, NavigationView, inset sections and labeled rows. Confirm Metal 3/4 are unavailable in diagnostics and absent from the inspector. |
| 13 Ventura | Check the single window, NavigationSplitView, grouped form, synchronized selection and keyboard focus. Metal 3 should be queried and Metal 4 unavailable. |
| 14 Sonoma | Repeat Ventura checks and test menu state after refresh, including Power disappearing if applicability changes. |
| 15 Sequoia | Repeat Sonoma checks on Intel and Apple Silicon, including multiple Metal devices where available. |
| 26 Tahoe | Check Liquid Glass, native toolbar, hardware symbol and storage meter. Confirm Metal 4 reports the device capability. Test supported physical Intel separately. |
| 27 Golden Gate | Repeat Tahoe UI and data checks natively. If Rosetta is already available, launch the x86_64 slice separately and confirm the physical and process architectures in both reports. |

For every runtime, navigate all visible sections, resize and scroll, switch light/dark appearance, confirm shortcuts and per-field copy, and open About. Compare the report with About This Mac, System Information, `diskutil info /` and `pmset -g batt` as applicable. Include a battery-free desktop, virtual displays, external storage and multiple GPU devices where available. APFS volume capacity must remain distinct from physical capacity. For OS versions or hardware without actual results, record **Not tested** even if the build accepts that deployment target or a newer host can render the fallback layout.
