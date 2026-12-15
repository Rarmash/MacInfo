# Phase 7 packaging study (design only)

Phase 6.3 does not ship a new launcher or change any OS floor. Aim for
one product and download location, not one executable at any cost.

## Where the formats meet

- **Earliest Finder:** the compact application is a standalone
  `APPL/McIn` file with locked 68000 `CODE` and an A5 world in its
  resource fork. MFS represents files and forks but does not implement a
  modern launchable directory bundle. Keep the 400 KiB MFS carrier.
  A bundle or recognition shim must not displace the compact runtime
  on a 128K.
- **Classic Fat:** the 68k loader executes resource-fork `CODE`; the
  PowerPC Process Manager uses the `cfrg` descriptor to load PEF
  (in this product, from the data fork). Preserve both forks, file
  type/creator, and bundle/icon metadata on HFS or via MacBinary.
  This is different from a Mach-O universal binary. See
  [Apple, Introduction to PowerPC System Software](https://developer.apple.com/library/archive/documentation/mac/pdf/PPC_System_Software/Intro_to_PowerPC.pdf#page=32).
- **Mac OS X and macOS:** Finder and Launch Services use the bundle
  layout and `CFBundleExecutable` in `Contents/Info.plist` to locate
  a Mach-O executable in `Contents/MacOS`. Apple's historical
  [Bundle Anatomy](https://leopard-adc.pepas.com/documentation/CoreFoundation/Conceptual/CFBundles/Concepts/BundleAnatomy.html)
  describes an optional `Contents/MacOSClassic` and a top-level alias.
  It is an experiment for later Classic Finder and early X, not evidence
  of launch on MFS Finder or a modern signing workflow.
- **Signed modern distribution:** do not attach Classic FinderInfo or
  resource-fork xattrs to files in the signed modern bundle. Apple
  [QA1940](https://developer.apple.com/library/archive/qa/qa1940/_index.html)
  explicitly rejects them during signing. A separate disk image or
  MacBinary stores this data as bytes without adding those xattrs to
  the bundle. Sign modern nested code inside out
  ([TN2206](https://developer.apple.com/library/archive/technotes/tn2206/)).
  [Notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)
  needs a Developer ID signing workflow, hardened runtime, timestamp and
  ticket validation. Do not assume the same signing or loading machinery
  is accepted by historical systems.

The [Mach-O fat header](https://github.com/apple-oss-distributions/xnu/blob/main/EXTERNAL_HEADERS/mach-o/fat.h)
identifies a slice by CPU type and subtype, not OS version. The
[llvm-lipo implementation](https://codebrowser.dev/llvm/llvm/tools/llvm-lipo/llvm-lipo.cpp.html#525)
rejects duplicate architecture entries. A slice's
`LC_VERSION_MIN_MACOSX` or `LC_BUILD_VERSION` describes its own
deployment requirements; it does not rank interchangeable x86_64
implementations. Launch Services [architecture/minimum-version keys](https://developer.apple.com/library/archive/documentation/General/Reference/InfoPlistKeyReference/Articles/LaunchServicesKeys.html)
can gate a launch but do not select alternate executables by OS. There
must be one initial slice per architecture; do not fake CPU subtypes.

## Designs worth testing

| Design | How selection works | Fit and risk |
| --- | --- | --- |
| A. One downloadable suite, version-aware OS X/macOS launcher | Ship a distinct compact MFS image and fork-preserving Classic/Fat HFS/MacBinary. Include an X/macOS bundle with one minimal dispatch executable per CPU architecture where the oldest loader accepts that slice. Dispatch via an auditable OS-range and architecture manifest to separate native executables. | Most universal distribution. Pilot existing ranges for PPC/PPC64, i386/x86_64 and ARM64. Test load commands, old framework availability, error paths, bundle identity, Dock/Open events and nested signatures. Split historical X from signed modern macOS if their oldest loader/signature requirements are incompatible. |
| B. Independent era bundles with a versioned download manifest | Keep verified per-era images/apps; use a native ARM64+x86_64 universal bundle where the same implementation covers both. Use separate x86_64 Legacy Intel, Big Sur and Modern artifacts where the OS ranges or code differ. | Practical baseline and fallback. Predictable Finder launch, independent signing and no dispatcher. Retains older PPC/i386 packages rather than sacrificing coverage. |
| C. Classic/early-X dual-mode experiment | Put a fork-preserved Classic entry and a Finder alias beside the early X bundle entry, following period bundle conventions. | Research only. Requires real old Finder/alias and transport validation; do not mix it into modern signed output by assumption or make it a 1.0 gate. |

Before adopting A, test boundary pairs (at least 10.13, 11, 12 and the
unsupported neighboring versions) on the same x86_64 architecture,
native ARM64 versus Rosetta, and mismatched or unsupported payloads.
Check `Info.plist`, Mach-O load commands and true Finder launch from an
extracted artifact. Confirm both Classic forks and Finder metadata after
transfer. Where applicable, check designated requirement, strict signature
verification, Gatekeeper and the stapled ticket. Static packaging tests
and launcher experiments are not runtime support claims.
