# Phase 4.1 · Leopard and Tiger

MacInfo 0.4.1 (build 12) has two historical Universal archives. The profiles build the shared Objective-C implementation with manual reference counting and retain its seven sections, refresh, Copy Value, standard About panel, system summary and diagnostic summary.

| Profile and slice | Deployment flag | Compiler and assembler | Linker and startup | ABI |
| --- | --- | --- | --- | --- |
| Leopard i386 | 10.5 | Apple Clang 9.1 integrated assembler | Apple ld64 351.8, SDK 10.5 `crt1.10.5.o` | Fragile, little-endian |
| Leopard x86_64 | 10.5 | Apple Clang 9.1 integrated assembler | Apple ld64 351.8, SDK 10.5 `crt1.10.5.o` | Non-fragile, little-endian |
| Leopard ppc | 10.5 | GCC for Darwin 16.1 and Darwin XTools assembler | Darwin XTools 0.7.0, SDK 10.5 `crt1.o` | Fragile, big-endian |
| Leopard ppc64 | 10.5 | GCC for Darwin 16.1 and Darwin XTools assembler | Darwin XTools 0.7.0, SDK 10.5 `crt1.o` | Non-fragile, big-endian |
| Tiger i386 | 10.4.4 | Apple Clang 9.1 integrated assembler, Yonah target | Darwin XTools 0.7.0, SDK 10.4u `crt1.o` | Fragile, little-endian |
| Tiger ppc | 10.4 | GCC for Darwin 16.1, generic PowerPC with AltiVec disabled | Patched Darwin XTools 0.7.0, SDK 10.4u `crt1.o` | Fragile, big-endian |

The Intel tools are from Xcode 9.4.1 (9F2000) and run through Rosetta on the build host. SDKs 10.5 and 10.4u are from Xcode 3.1.4 (9M2809). The existing native ARM64 PPC tools and archives were reused. See [build commands](../build.md) and [Phase 4.0 runtime archive recovery](phase-4.0-product.md).

## Build and compatibility evidence

- Original Clang and ld64 built C and MRC AppKit probes for both Leopard Intel targets. The Intel product slices encode `LC_VERSION_MIN_MACOSX` 10.5. The linker command uses `libclang_rt.osx.a`, and the i386 executable additionally uses system `/usr/lib/libgcc_s.1.dylib` for arithmetic helpers. A separate 128-bit probe on x86_64 exposed unresolved 128-bit conversion and division helpers with this target. The product and the 64-bit arithmetic probe link.
- The four Leopard slices and both Tiger slices have `LC_UNIXTHREAD`. The Tiger slices and PPC Leopard slices have no minimum-version load command. Their deployment flags, SDK, startup object, bundle metadata and link results provide build evidence. Tiger's per-architecture minima are also recorded in the plist.
- Tiger Intel Clang compiles against 10.4u. Its original ld64 rejects an Accelerate Mach-O stub because its symbol table falls outside `__LINKEDIT`. The XTools linker accepts the SDK and the Intel startup object. Original Xcode 3.1.4 `ld` and `ld_classic` are i386/PPC executables that cannot run through Rosetta 2.
- Tiger PowerPC now links with the original SDK 10.4u startup and a separate patched XTools linker. See the [startup recovery notes and patch](../../experiments/tiger-startup/README.md).
- Tiger Intel uses only selected static arithmetic members from the SDK 10.4u i686 `libgcc_static.a`. Tiger PPC uses selected arithmetic members from the restored GCC archive and scalar register-save members from `libef_ppc.a`. The final links resolve strong imports against 10.4u, with no GCC dylib, ARC or Leopard property/fast-enumeration helpers. The link maps identify the exact archive members. The Tiger and Leopard generic PPC builds preserve the classic encoding of GCC’s `mtcrf` because the XTools assembler otherwise upgrades single-field masks to `mtocrf`, which is unsuitable for a G3. Verification checks the generic PPC subtype, byte order, and disassembly for that upgrade and AltiVec instructions.
- Tiger uses native cell-based AppKit controls, a label-only toolbar, manual ownership accessors where synthesized helpers would need a later Objective-C runtime, and enumerators where fast enumeration is unavailable. The legacy icon includes classic RGB and mask representations at 16, 32, 48 and 128 pixels. The standalone classic icon decoded on the build host.
- Hardware checks preserve the separation between process and hardware architecture, physical media and mounted volumes, CGL renderers and physical GPUs, and missing versus inapplicable readings. Tiger uses the Core Graphics display unit number because its SDK defines the display identifier as an opaque pointer. No historical hardware or display measurements were inferred from the cross-build.

## Runtime and next evidence

On macOS 27.2.1, Rosetta ran the Leopard x86_64 app from the unpacked release archive, standalone tests, 64-bit arithmetic probe, and AppKit/IOKit probe. The app opened its seven-section inspector. Refresh, Copy Value, Copy System Summary and Copy Diagnostic Summary worked. The Overview showed Apple M5 Pro, 24 GiB and ARM64, and Processor reported an x86-64 process. The historical profile computes elapsed wall time from `kern.boottime`, which can differ from the modern uptime counter.

Tiger and Leopard remain untested on their respective operating systems. Tiger build targets are 10.4 for PowerPC and 10.4.4 for Intel.

## Regression and archive evidence

- Local modern Release built and all 16 XCTest cases passed. Liquid Glass was inspected on macOS 27.2.1.
- Legacy Intel Local, Lion and Snow Leopard Release built and their x86_64 standalone tests ran. The Snow Leopard i386 tests were linked.
- Leopard and Tiger built in Debug and Release. Standalone tests were linked and inspected for each slice. Tiger also linked a compiler-runtime probe per slice. The Leopard x86_64 tests ran via Rosetta.
- Both unsigned Universal archives include the executable bundle, classic icon representations and MIT license. Their checksums and extracted contents were verified. The adjacent verification reports contain binary hashes, load commands, strong and weak imports, and build provenance.

## Hosted CI

- Modern ARM64 passed all 16 XCTest cases. [Run and artifacts](https://github.com/Rarmash/MacInfo/actions/runs/48591827791)
- Big Sur passed all 16 XCTest cases on each of the ARM64 and Intel runners. Its Universal archive has a macOS 11.0 minimum on both slices and was built with Xcode 26.6. [Run and artifacts](https://github.com/Rarmash/MacInfo/actions/runs/48591898408)
- Legacy Intel passed its standalone suite, including the G3 without AltiVec, FireWire, HFS+ and large-capacity report fixtures. [Run and artifacts](https://github.com/Rarmash/MacInfo/actions/runs/48592807935)
- Downloaded the Modern, Big Sur and Legacy Intel regression archives built from `c2ffc5b`. Checked SHA-256, license, architecture, minimum and signatures after extraction.

## Panther and Jaguar research

Apple documents SDKs 10.3.9 (Panther, Darwin 7) and 10.2.8 (Jaguar, Darwin 6), and its Xcode 2.5 release documentation describes development for both. The initial evaluation should use PowerPC 32-bit fragile Objective-C and MRC, check each AppKit selector against the corresponding SDK, and inspect GCC, assembler, linker and startup object availability. Jaguar in particular needs a check of GCC 3.3 and the oldest supported compiler-runtime and weak-linking behavior. Evaluate any modern GCC target configuration separately. [Apple cross-development guide (archived mirror)](https://leopard-adc.pepas.com/documentation/DeveloperTools/Conceptual/cross_development/cross_development.pdf) · [Apple Xcode 2.5 documentation (archived copy)](https://www.cns.nyu.edu/mac/developer/OLD/Xcode2.5/About%20Xcode%20Tools.pdf)


For a future Darwin 7 or Darwin 6 link, verify the historical startup and loader format independently. The multi-stub fix handles the reproduced Tiger object pattern, and GCC 3.3 and 4.0 can produce different stubs and runtime imports. The candidate Apple archive is Xcode 2.5 (8M2558), `xcode25_8m2558_developerdvd.dmg`, catalogued as 946,768,492 bytes. Its optional SDK support includes 10.2.8 and 10.3.9. [Apple download](https://download.developer.apple.com/Developer_Tools/xcode_2.5_developer_tools/xcode25_8m2558_developerdvd.dmg) · [Apple installation guide archive](https://leopard-adc.pepas.com/documentation/Xcode/Conceptual/XcodeCoexistence/Contents/Resources/en.lproj/XcodeInstallation.pdf) · [Archive size catalogue](https://theapplewiki.com/wiki/Xcode)

## Tiger startup recovery artifacts

The final historical archives were built from `871ed59`. Both Tiger
slices use `crt1.o` from SDK 10.4u. The PowerPC link uses the separately
patched linker. Debug and Release link successfully. The C startup,
arithmetic and Objective-C tests were cross-linked and inspected on both
architectures. The rebuilt four-slice Leopard package passes static
verification and its x86_64 app and standalone tests run through Rosetta
on macOS 27.2.1. The modern UI retains Liquid Glass in the local smoke
test. No Tiger launch has been performed.

| Archive | SHA-256 |
| --- | --- |
| `MacInfo-0.4.1-legacy-tiger-universal.zip` | `4b6b07834eda39eea8ab3f186af2b0aa8f165fa0e22b558656128ae917d06d27` |
| `MacInfo-0.4.1-legacy-leopard-universal.zip` | `a691fa0236444ace504e12c59e8d9584889e1d506e6cdb3d87c6387e013d0ffc` |

Recovery CI passed on [Modern ARM64](https://github.com/Rarmash/MacInfo/actions/runs/48637969414),
[Big Sur ARM64 and Intel](https://github.com/Rarmash/MacInfo/actions/runs/48637969352)
and [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48637969813).
The historical SDK builds and patched linker checks ran locally.
