# Phase 4.0 · Leopard and PowerPC toolchain preflight

The later [product build report](phase-4.0-product.md) records the verified ppc and ppc64 MacInfo bundle.

**Initial preflight.** The [recovery experiment](phase-4.0-cross-compilation.md) subsequently linked C and AppKit for ppc and ppc64. The product port remains pending. In this initial preflight, the original toolchain was blocked before the first PowerPC link. Both targets are planned at 10.5. No MacInfo PowerPC executable, package, runtime result or version tag was produced. The verified product baseline remains 0.3.3, with deployment as low as 10.6 for Intel.

## Extraction and host tools

Mounted the owner-supplied Xcode 3.1.4 (9M2809) disk image read-only and extracted package payloads offline under `~/Downloads/MacInfo-toolchains/xcode-3.1.4-extracted/`. The installer was never run. The package BOMs and payloads identify both SDKs (10.5 and 10.4u), GCC 4.0.1 and 4.2.1, LLVM-GCC 4.2, C and Objective-C backends, architecture-specific assemblers, ld, ld_classic, and libgcc including the ppc64 variants. Extraction of CLI manual-page aliases reported errors. The inventoried compiler, SDK and startup files were present.

| Tool on disk | Host slices verified with file |
| --- | --- |
| GCC 4.0/4.2 drivers and PowerPC-target `cc1` / `cc1obj` | i386 and ppc7400 |
| LLVM-GCC 4.2 driver and backends | i386 and ppc7400 |
| `as`, PPC/PPC64 assembler helpers, `ld` and `ld_classic` | i386 and ppc7400 |

Modern lipo reported i386 and emitted diagnostics when inspecting the PowerPC Mach-O headers. The `file` inventory identifies the PowerPC slices independently. The i386 load commands show dependencies on libSystem and libgcc, with libiconv and the historical linker-relative libLTO in relevant tools. The inspected tools did not encode `LC_VERSION_MIN_MACOSX`. Neither available host slice runs on Apple Silicon via Rosetta 2.

## Probe results and next toolchain

- SDK 10.5 has generic ppc and ppc64 slices in `crt1.o`. Its `crt1.10.5.o` has a ppc7400 slice, so inspect the actual driver-selected startup object and final CPU subtype before claiming generic ppc. AppKit, Foundation, CoreFoundation, IOKit, ApplicationServices, Disk Arbitration and OpenGL all contain PPC and PPC64 stubs. Framework slices establish link inputs. Individual symbols and runtime availability need separate checks.
- Xcode 9.4.1 Clang rejected both targets during object generation. Its ld rejected both architecture names. Homebrew Clang 23.1.2 rejected both Darwin targets through the driver, and direct frontend object generation failed for both. Mach-O LLD also rejected both architecture names. None reached a full PowerPC link.
- The [C and MRC AppKit probe](../../experiments/legacy-leopard/probe.sh) is ready for an executable historical compiler. The Objective-C source passed a header/syntax check using Clang 9 in x86_64 mode with SDK 10.5. On a working host it links Foundation, AppKit, CF, IOKit, Core Graphics, Disk Arbitration and CGL, prints load commands and imports, and creates per-slice bundles. The big-endian fixture must run on PowerPC to validate actual target byte order.
- A port of the historical Apple GCC and cctools remains an experimental alternative. OSXCross lists an older ppc-test branch, while xchain lists its GCC 4.2.1 PowerPC targets as possible rather than tested. Neither provides a verified Apple Silicon pipeline for these two targets. XcodeLegacy is useful for inventory and extraction references. Its install mode would not solve host architecture constraints. [Apple OSS](https://github.com/apple-oss-distributions) · [OSXCross](https://github.com/tpoechtrager/osxcross) · [xchain](https://tatsh.github.io/xchain/) · [XcodeLegacy](https://github.com/devernay/xcodelegacy)

## Continue on a historical host

The shortest path is an existing Intel Leopard 10.5.8 host or licensed Intel Leopard guest that can execute the i386 tools already supplied. A compatible physical Power Mac G5 running Leopard is the preferred host for runtime validation of both slices. For a guest on Apple Silicon, get approval and supply an owned Leopard installer and applicable license. UTM/QEMU must emulate the required CPU. The installed QEMU lists PowerMac `mac99`, which is a candidate for 32-bit PPC. Its presence in the `qemu-system-ppc64` machine list does not verify a Leopard G5 boot, a ppc64 userspace or both slices. [QEMU PowerPC machines](https://www.qemu.org/docs/master/system/target-ppc.html)

With historical GCC and the mounted or extracted SDK, run the probe with explicit paths, for example:

```sh
./experiments/legacy-leopard/probe.sh /Developer/usr/bin/gcc-4.2 /Developer/SDKs/MacOSX10.5.sdk /tmp/macinfo-leopard-probe
```

Record compiler and linker command lines, entry point, architecture, endianness and per-slice imports. Launch each bundle on a capable target and record `sw_vers`, `uname -m`, exit status and physical or emulated hardware. For the future app, exercise the seven sections, About, resize, refresh, copying and both summaries against `system_profiler`, `sysctl`, `vm_stat` and `diskutil`. Record Aqua and Finder icon behavior separately for each architecture.

Xcode 3.2.6 (10M2518), `xcode_3.2.6_and_ios_sdk_4.3.dmg`, ~4.44 GB, is optional if pursuing another native-host toolchain. First inspect the actual driver, cc1/cc1obj, assembler and linker slices and dependencies before selecting it. Xcode 3.1.4 has the target SDK inputs already. An additional archive is unnecessary for the proposed historical-host experiment. [Apple Developer Downloads](https://developer.apple.com/download/all/) · [Archive catalog](https://theapplewiki.com/wiki/xcode)

## Source audit and scope

Reusing the shared AppKit MRC and cell-based paths remains the design. Old GCC requires replacing boxed/collection literals, modern availability and pool syntax, bridge casts, lightweight generics and Clang-specific attributes. The provider needs separate PPC CPU keys and compatibility paths for graphics, mount enumeration, display APIs and Mach counters. Current numeric sysctl reads copy native integers via `memcpy`; they need no unconditional byte swap. Validate size and alignment of native Mach and filesystem fields on both architecture widths. Decode any future raw PCI or EDID data by its documented byte order. No production provider or build profile was changed before a viable probe.

The extracted 10.4u SDK is available for future assessment. Tiger PPC GUI, Intel Leopard and Intel Tiger remain separate build and runtime investigations. Tiger's 64-bit address space does not provide the Leopard 64-bit Aqua application stack. [Apple 64-bit guide](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/Cocoa64BitGuide/MovingTo64Bit/MovingTo64Bit.html)

## Regression evidence

Lion and Snow Leopard were rebuilt with the original Xcode 9.4.1. Their available x86_64 suites ran through Rosetta. The Snow Leopard i386 test binary was linked only. Hosted checks on the unchanged product source are tracked in [Modern](https://github.com/Rarmash/MacInfo/actions/runs/48173455134), [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48173463156) and [Big Sur ARM64/Intel](https://github.com/Rarmash/MacInfo/actions/runs/48173471511).
