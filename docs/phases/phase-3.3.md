# Phase 3.3 · Intel consolidation and historical validation

MacInfo 0.3.3 (build 10) keeps the existing profiles and adds no user features. Snow Leopard is the primary candidate when the widest Intel build coverage is needed. Keep Lion as the original-toolchain ARC comparison and Legacy Intel for its newer SDK and native Intel CI. Promotion to a verified historical runtime depends on the [guest protocol](../compatibility/intel-runtime.md).

| Intel profile | Slices and minimum | Toolchain and comparison |
| --- | --- | --- |
| Snow Leopard | i386 and x86_64, 10.6 | Xcode 9.4.1 and SDK 10.13, MRC. Local ZIP 87,605 bytes. i386 uses fragile Objective-C metadata without Metal. |
| Lion | x86_64, 10.7 | Xcode 9.4.1 and SDK 10.13, ARC with libarclite. Local ZIP 202,971 bytes. |
| Legacy Intel | x86_64, 10.13 | Xcode 16.4 and SDK 15.5 in CI. The corresponding local Xcode 27 profile targets 12.0 and produced a 136,967-byte ZIP. Both use ARC. |

The Rosetta checks on macOS 27.2.1 opened all seven inspector sections and used Refresh and both summary exports on the three local AppKit builds. The sampled Mac identifier, M5 Pro, 24 GB, Metal device count, physical disk and battery readings matched. The historical SDK showed the fallback display label while the local new SDK showed the localized Retina name. The classic table path is selected on Snow Leopard and still needs guest UI validation. The x86_64 historical outputs retain weak Metal linkage. Full dependencies, ARC/weak imports, signature, minimum and checksum are recorded per build. Archive sizes include the common icon and license.

## Audit

Repeated the original Clang static analyzer for i386 MRC at 10.6, x86_64 MRC at 10.6 and x86_64 ARC at 10.7. No diagnostics were reported. Reviewed explicit ivars and synthesis, retained AppKit state, transferred CF objects, IOKit handles and Mach port cleanup. Verified architecture-specific loader and fragile ABI metadata through the existing build verifier. Fixed filesystem arithmetic so invalid block size or overflowing allocation counters do not appear as wrapped capacity values. Replaced the battery provider's single-item array lookup with the older indexed selector.

Historical builds and standalone x86_64 suites passed, and the i386 suite was linked for future execution. Local Modern build and XCTest and the local Intel smoke profile passed. CI regressions are tracked in [Modern](https://github.com/Rarmash/MacInfo/actions/runs/48124130554), [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48124130720) and [Big Sur ARM64 and Intel](https://github.com/Rarmash/MacInfo/actions/runs/48124131478). Snow Leopard guest and i386 execution remain unverified.

## CI follow-up

Retain path-filtered native Modern and Intel pushes and PRs. When a shared build or provider path changes, include every affected profile. A future version-tag workflow can dispatch the whole hosted matrix, including Big Sur, and associate archive, checksum and per-job provenance with the tagged commit. Run historical builds and guest checks manually on authorized environments and preserve reports separately by architecture, host and commit. Publish project archives only to the approved channel. Keep Apple toolchains, OS media and guest disks private and outside hosted caches and artifacts.

The [PowerPC toolchain report](powerpc-toolchain-research.md) records the acquisition and first-probe plan for a separately approved phase.
