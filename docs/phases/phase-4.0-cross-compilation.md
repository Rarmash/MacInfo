# Phase 4.0 · PowerPC cross-compilation recovery

The native ARM64 Darwin XTools build can assemble and link both PowerPC slices against the owner's SDK 10.5. The initial result uses hand-written assembly. It establishes both linker targets independently of the C and Objective-C frontend.

| Candidate | Evidence and scope |
| --- | --- |
| [Darwin XTools](https://github.com/iains/darwin-xtools/tree/darwin-xtools-0-7-0r1) | Built commit `7e5dec828d2197685950e4651643126e0cf13d36` on ARM64 macOS. cctools-855 and ld64-236.3 derivatives. The upstream default 2.2.4 branch is a different line. Apple Public Source License files are included in the underlying tool sources. |
| [GCC 13](https://github.com/iains/gcc-13-branch), [14](https://github.com/iains/gcc-14-branch), [15](https://github.com/iains/gcc-15-branch), [16](https://github.com/iains/gcc-16-branch) | Their target configuration includes PowerPC Darwin. GCC 16 was selected for the local frontend experiment. The Darwin 9 configuration of the 32-bit target is biarch. The toolchain must still prove compiler-generated assembly, Apple Objective-C metadata and both links. |
| [Darling](https://docs.darlinghq.org/build-instructions.html#powerpc-ppc-programs) | Documents vanilla GCC 16.2 targeting Darwin 8 from x86_64 Linux and its own linker. This is evidence for ppc, with AppKit and PPC64 outside the documented compatibility path. The downloadable compiler still needs provenance and runtime inventory before reuse. |
| [Tiger PPC Builds](https://github.com/danupsher/tiger-ppc-builds) | Public C/C++ pipeline uses Linux x86_64 GCC 15.2, cctools as and ld64-97.17. Its scripts post-process GCC assembly around exception metadata and old section/linker behavior. The release includes an Apple SDK and its advertised tests do not establish ppc64 or Apple Objective-C. Reuse source techniques only, with the owner's SDK. |
| [OSXCross](https://github.com/tpoechtrager/osxcross), [cctools-port](https://github.com/tpoechtrager/cctools-port), [xchain](https://tatsh.github.io/xchain/) | Fallbacks to evaluate if the native frontend or linker fails. The OSXCross ppc-test branch is separate from the current mainstream build. xchain lists PPC and PPC64 as possible targets. The native XTools link already supplies concrete evidence on both architectures. |

The local Docker daemon was unavailable. Existing Linux guests would need their own bootstrap and the prebuilt x86_64 Linux compiler needs an x86-compatible userspace. ARM64 Darwin remains the tested tool host. No Linux PowerPC ELF output is used as Darwin evidence.

## Reproduce the linker probe

Use the public Darwin XTools source at the revision above. A local CMake build with `-DCMAKE_OSX_ARCHITECTURES=arm64 -DBUILD_TESTING=OFF` suffices. Use the build directory's `bin` directly. This also avoids the branch's install-time ranlib symlink behavior.

```sh
cmake -S "$xtools_source" -B "$xtools_build" -DCMAKE_OSX_ARCHITECTURES=arm64 -DBUILD_TESTING=OFF
cmake --build "$xtools_build" -j 6
./experiments/legacy-leopard/probe-linker.sh "$xtools_build/bin" "$leopard_sdk" "$new_output"
```

Both results are big-endian executables with generic CPU subtype ALL and `LC_UNIXTHREAD`. The probe records `0x01234567` in the data section. It uses SDK 10.5 `crt1.o` and dynamically imports libSystem. The historical linker accepts `-macosx_version_min 10.5` and omits the later minimum-version load command for these PPC outputs. Record the deployment flag and actual load commands together. The assembly probe does not exercise compiler-generated calls, Objective-C layout, a compiler runtime, frameworks or stack alignment. No Leopard execution has been performed.

The extracted 10.4u SDK is eligible for a separately scoped Darwin 8 probe. Compiler runtime, minimum OS compatibility and startup files would need to be verified independently.

## GCC 16 C and Objective-C result

Built GCC 16.1.0 from `iains/gcc-16-branch`, commit `576cb8311ed9b90f4346c01fa0557eb62aa73f61`. The GCC driver, `cc1` and `cc1obj` are ARM64 Mach-O host executables. The Darwin 9 compiler emitted both 32-bit and 64-bit PowerPC assembly. Objective-C used `-fnext-runtime` and MRC. The XTools assembler and direct linker produced four executables and combined the two AppKit slices into a Universal probe app. The probe links Cocoa, Core Foundation, IOKit, ApplicationServices/Core Graphics, Disk Arbitration and OpenGL against the official SDK 10.5.

```sh
"$gcc_source/configure" --target=powerpc-apple-darwin9 --prefix="$local_prefix" \
    --with-sysroot="$leopard_sdk" --with-as="$xtools_build/bin/as" --with-ld="$xtools_build/bin/ld" \
    --with-gmp="$gmp_prefix" --with-mpfr="$math_prefix" --with-mpc="$math_prefix" \
    --enable-languages=c,objc --disable-bootstrap --disable-nls --disable-werror --disable-libssp
make -j 10 all-gcc
./experiments/legacy-leopard/probe-gcc-cross.sh "$gcc_build/gcc" "$xtools_build/bin" "$leopard_sdk" "$new_output"
```

Run configure from an empty GCC build directory and invoke the probe script from the MacInfo checkout. Build dependencies were Apple Clang and the host SDK, CMake and make, Homebrew GMP 6.3.0, GNU MPFR 4.2.2 and MPC 1.3.1 built under a local prefix. GCC is GPL-licensed and the GCC Runtime Library Exception is relevant to future distribution of products incorporating its runtime. No third-party tool binaries, SDKs or libraries are committed. [GCC licensing](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html) · [GCC Runtime Library Exception](https://www.gnu.org/licenses/gcc-exception-3.1.html)

Both Objective-C slices have generic subtype ALL and historical entry commands. The ppc slice contains fragile `__OBJC` metadata and uses `objc_msgSend`. The ppc64 slice has Objective-C 2 metadata and imports `objc_msgSend_fixup`. Both weak-import `CGLGetCurrentContext`. The probe function stack frames are 112 and 192 bytes respectively, both multiples of 16. The generic ppc assembly declares `.machine ppc` and its sampled probe assembly uses scalar instructions. The probe is small and does not establish the ABI of all C, Objective-C or SDK calls. The produced binaries were inspected locally. PPC execution, including the native integer byte-order check in the AppKit probe, remains pending.

## Production blockers

The direct probe link uses generic `crt1.o` and explicit system libraries. The regular GCC driver instead requests `-lef_ppc` even with `-nodefaultlibs`, and selects `crt1.10.5.o`, which yielded a ppc7400 subtype for the driver-linked C probe. XTools libtool produced the end-file archives from GCC's target objects. Supplying them with the original extracted GCC runtime statically let the regular driver link both minimal C probes, but did not solve the generic startup choice in 32-bit mode.

The full modern GCC runtime build remains incomplete. The XTools ar/ranlib path failed with `Bad address` writing archives. Using LLVM ar/ranlib advanced farther, but XTools ld rejected the PowerPC libgcc archive index with an out-of-range entry. The partial result is unsuitable as a product compiler runtime. Validate the archive producer and link runtime-dependent fixtures on both slices before relying on the GCC runtime, and pin the generic ppc startup path. The current MacInfo sources also fail the GCC/SDK 10.5 syntax check starting at `NS_ENUM`, followed by modern Objective-C syntax and API differences. A full MacInfo app and tag remain pending.

An Intel guest is a fallback for using the already extracted original tools, not a prerequisite for the verified cross-links. If choosing that path, follow the licensed-media and x86 emulation procedure in the [historical Intel runtime guide](../compatibility/intel-runtime.md), substituting a compatible Leopard 10.5.8 DVD/update or an eligible Snow Leopard 10.6.8 Intel host. For Leopard, select x86_64 emulation, Q35/ICH9 and a Core 2-class CPU, 2 GiB RAM and a 24 GiB sparse disk as initial experimental parameters. Supply the official host installer and permission to create the guest. Transfer the extracted Xcode 3.1.4 payload privately, preserving tool-relative paths and symlinks. Run the existing [historical compiler probe](../../experiments/legacy-leopard/probe.sh) with its GCC 4.2 and SDK 10.5. A guest used for Intel cross-compilation need not execute PPC64. Use a separate Leopard G5 runtime for that test.
