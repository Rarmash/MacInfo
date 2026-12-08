# Phase 4.0 · MacInfo for Leopard

MacInfo 0.4.0 (build 11) builds for generic ppc and ppc64 in a single unsigned AppKit bundle. Both slices target Leopard 10.5 with SDK 10.5. Physical and emulated PowerPC runtime tests remain pending.

## GCC runtime and startup

The working ARM64 host setup uses the commits in the [cross-compilation report](phase-4.0-cross-compilation.md), with GCC 16.1 and Darwin XTools's cctools and ld64. GMP, MPFR and MPC remain host build dependencies.

The full XTools archive failed on its incremental page flush with Bad address or a segmentation fault. Small reference archives succeeded. The existing `-noflush` switch bypasses that path and writes the completed archive buffer. It recovered the complete biarch GCC runtime build without patches to upstream code. This isolates the failure to incremental flushing on the tested host. It does not identify the exact corrupt pointer or page. The separate LLVM ar issue reproduced on three objects with `--format=darwin`. Its `__.SYMDEF` index was little-endian. The Apple reference and XTools noflush outputs use big-endian `__.SYMDEF SORTED`. Both use 32-bit symbol-string and member offsets. The generated index's member header offsets and string bounds were checked. [Darwin ranlib archive format](https://keith.github.io/xcode-man-pages/ranlib.5.html) · [LLVM ar formats](https://llvm.org/docs/CommandGuide/llvm-ar.html)

After the previously documented `all-gcc` build, use the local archive wrapper. The normal ranlib step is redundant because XTools libtool writes the index itself. Point the target-prefixed lipo name at the XTools binary for GCC's multilib merge.

```sh
export MACINFO_PPC_XTOOLS=/path/to/xtools-build/bin
repo=/path/to/MacInfo
mkdir -p "$target_bin"
ln -s "$MACINFO_PPC_XTOOLS/lipo" "$target_bin/powerpc-apple-darwin9-lipo"
cd "$gcc_build"
PATH="$target_bin:$PATH" make -j 10 all-target-libgcc \
    AR_FOR_TARGET="$repo/experiments/legacy-leopard/archive-runtime.sh" \
    RANLIB_FOR_TARGET=/usr/bin/true NM_FOR_TARGET="$MACINFO_PPC_XTOOLS/nm"
```

The product invokes GCC with `-nostartfiles` and explicitly passes SDK 10.5 `crt1.o` and the matching `libef_ppc.a` end-file archive. The default `crt1.10.5.o` raises the 32-bit subtype to 7400. The copies of `crt1.o` used here retain the generic startup routine and `LC_UNIXTHREAD`. The GCC driver's default libraries remain enabled, with `-static-libgcc`. The product has no new GCC dylib import and uses the rebuilt runtime, whose redistribution terms are separate from MIT. [GCC Runtime Library Exception](https://www.gnu.org/licenses/gcc-exception-3.1.html)

The runtime fixture exercises integer division, remainder, floating conversion, a struct call and register restoration. On ppc the linker traced `__udivdi3`, `__umoddi3`, `__fixunsdfdi` and `restGPRx` to the rebuilt archives. On ppc64 the corresponding 128-bit fixture selected `__udivti3`, `__umodti3`, `__fixunsdfti` and `restGPR`. The only dylib dependency of the numeric probes was libSystem. Both probes linked. Their arithmetic results still need Leopard execution. Generic ppc builds use `-mno-altivec`. A static scan of the linked text, including the selected runtime members, found no sampled AltiVec mnemonics. The compiler-generated Objective-C probes and disassembly are recorded in the recovery report.

## Product and verification

The shared historical Objective-C sources use traditional Foundation factories and conditional ARC/MRC ownership. Leopard uses cells, a frame-based split view, the historical pasteboard type and the standard About panel. PowerPC CPU readings use native sysctls and independent process/hardware architecture. Leopard uses count-checked Mach VM data, CGL renderer inventory, native mount flags with Disk Arbitration, older Core Graphics display mode queries, and IOPowerSources transport classification. The catalog identifies representative Power Mac G5, PowerBook G4 and Mac mini G4 models. [Power Mac identifiers](https://everymac.com/systems/by-identifier/all-powermac-g5-model-identifiers.html)

Build and package using the [Leopard profile instructions](../build.md#build-the-leopard-powerpc-profile). The verifier checks the big-endian Mach-O signature, generic CPU subtype, historical entry point, fragile or Objective-C 2 metadata, dynamic libraries and strong/weak imports. The build records the 10.5 deployment flag and SDK. The historical PPC linker does not emit a minimum-version load command for these files. The archive round-trip checks executable permissions, ICNS, bundle metadata, MIT License and SHA-256. The bundle is unsigned.

Standalone ppc and ppc64 suites linked and passed static binary checks. Device behavior, performance, native Aqua and numerical runtime fixture results require a Leopard host. Rosetta was used to test the Intel regressions only. The Tiger 10.4u SDK requires new API, startup and compiler runtime audits before it can establish a deployment target.

## Regressions

Hosted regressions for the source change are recorded in [Modern](https://github.com/Rarmash/MacInfo/actions/runs/48178666021), [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48178665986) and [Big Sur ARM64/Intel](https://github.com/Rarmash/MacInfo/actions/runs/48178668358). The local Lion, Snow Leopard and Legacy Intel tests ran through Rosetta. The Snow Leopard i386 executable was linked for future execution.
