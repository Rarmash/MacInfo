# Phase 3.1 · Apple Silicon cross-compilation experiment

The experiment produced an x86_64 Objective-C probe bundle with a 10.7 Mach-O minimum and ran it through Rosetta. The probe used SDK 27.2 and diagnostically linked a separate ARC object. MacInfo's verified Intel build floor remains **macOS 10.13**. The project still needs its first build against the historical SDK and a separate launch on Lion.

## Measured results

Host: Apple Silicon, macOS 27.2.1 (26B131), Xcode 27.2, Apple Clang 21.0.0, Apple ld 27106.1, Homebrew LLVM/LLD 23.1.2. Only SDK 26.5 and 27.2 families were found locally. Rosetta was available. The [probe](../../experiments/legacy-lion/probe.sh) keeps each invocation in a fresh directory, records Mach-O load commands and imports, and creates a signed minimal bundle after the link checks pass.

| Step | Result |
| --- | --- |
| C, Objective-C runtime, Foundation and AppKit without ARC | Compiled and linked using SDK 27.2 and Apple ld. All four executables returned zero under Rosetta. |
| Standard ARC compile and link at 10.7 | Apple Clang 21 and Homebrew Clang 23 requested `libarclite_macosx.a`, absent from the current Xcode. Selecting a different linker did not change the compiler-driver requirement. |
| Separate ARC object, CF bridging and availability | ARC object compiled. Linking it with Apple ld in a non-ARC driver invocation resolved its imports and produced a probe bundle that returned zero under Rosetta. This diagnostic invocation did not inject libarclite. |
| Apple ld Mach-O and dependencies | x86_64, `LC_VERSION_MIN_MACOSX` 10.7 with SDK 27.2 and a legacy `LC_UNIXTHREAD` entry. Metal used `LC_LOAD_WEAK_DYLIB`. `MTLCopyAllDevices`, `NSByteCountFormatter` and the newer availability helper were weak imports. |
| LLD 23.1.2 | Linked the probe with a 10.7 minimum but emitted `LC_MAIN`. The probe rejects it. The linker treated `-no_new_main` as unimplemented. This is a loader incompatibility with Lion, independent of the minimum field. |

The probe's strong ARC imports include `objc_autoreleasePoolPush/Pop`, `objc_autoreleaseReturnValue`, `objc_retainAutoreleasedReturnValue`, `objc_storeStrong`, `objc_release` and `objc_msgSend`. The ARC helpers have implementations in Apple's historical objc4 sources. For a build candidate compare all strong imports, reexports, library install names, load commands and Objective-C selectors against the target runtime. The modern probe cannot establish that the full MacInfo app has the same import set or that the older loader accepts its signature and binary. [Apple objc4](https://github.com/apple-oss-distributions/objc4/tree/objc4-493.9) · [Lion-era dyld loader](https://github.com/apple-oss-distributions/dyld/blob/dyld-195.5/src/ImageLoaderMachO.cpp)

## Candidate paths

1. **Native Clang and Apple ld on Apple Silicon.** First try the official macOS 10.13 SDK with the already available native pair. Preserve the full SDK directory, symlinks, Xcode metadata, public headers, framework and libSystem stubs, and x86_64 startup objects. The driver also needs availability support from compiler-rt and, for the standard ARC invocation at 10.7, an appropriate libarclite. The SDK alone does not provide libarclite. Once extracted, inspect the original toolchain's copy and use the standard unmodified historical driver as a comparison. The separate-object link is an available diagnostic to determine whether that exact source and runtime need the driver's compatibility library. Keep the alternative out of the product profile until the historical probe passes.
2. **Xcode 9.4.1 command-line tools through Rosetta.** Extract the official bundle and test the original compiler and linker with `file` and `arch -x86_64 ... --version` or `-v` before invoking them. Rosetta is present. The original executables and their dependent host libraries have not been tested on this macOS. SDK extraction needs neither first launch of Xcode nor a global Xcode selection.
3. **OSXCross.** The inspected upstream revision `e713090b7f4d012a332217a4e8298aec03eacfe2` sets SDK 10.13 to darwin17, enables TAPI and defaults to deployment 10.6. Test with `DEFAULT_DEPLOYMENT_TARGET=10.7` and the stable cctools 986 / ld64 711 flavor, using a local official SDK and a pinned Clang with a known ARC runtime path. The default establishes wrapper configuration only. Inspect the emitted executable, particularly its entry point and imports. The native Apple linker proved more than the tested LLD backend. XcodeLegacy modifies installed Xcodes and provides no advantage for this extraction-first approach. [OSXCross build script](https://github.com/tpoechtrager/osxcross/blob/e713090b7f4d012a332217a4e8298aec03eacfe2/build.sh) · [XcodeLegacy](https://github.com/devernay/xcodelegacy)
4. **Linux container or existing Linux VM.** ARM64 Linux can host a cross-compiler targeting Darwin x86_64. An x86_64 Linux container would need an x86 host or emulation on this Mac. The local Docker engine was offline. Existing UTM machines are Linux guests. Starting those environments would still leave the SDK missing and would not provide a Darwin runtime. Avoid copying SDKs into images and CI caches.
5. **Intel High Sierra under UTM/QEMU, or physical Intel.** Use an existing or separately approved Intel High Sierra 10.13.6 environment if the extracted tools require their historical host or both native and OSXCross probes fail. UTM/QEMU must emulate Intel on Apple Silicon. A physical Intel Mac can run the original toolchain natively. Neither is required merely to extract the SDK or run the first native probe. [UTM](https://getutm.app/) · [Xcode requirements](https://developer.apple.com/xcode/system-requirements/)

## Resume with the official archive

Apple's download endpoint redirected an unauthenticated request to its authorization page. The missing input is the official **Xcode 9.4.1 (9F2000)** archive, **`Xcode_9.4.1.xip`**, approximately **5.27 GB**. Download it after signing in and save it under `~/Downloads/MacInfo-toolchains/`, outside the checkout. Use the same directory for local extraction and reserve 20 GB for the archive, expanded app and temporary files. [Apple Developer Downloads](https://developer.apple.com/download/all/?q=Xcode%209.4.1) · [Archive size reference](https://theapplewiki.com/wiki/xcode)

```sh
cd ~/Downloads/MacInfo-toolchains
xip --expand Xcode_9.4.1.xip
sdk="$PWD/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX10.13.sdk"
old_tools="$PWD/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr"
test -d "$sdk"
find "$old_tools/lib" -name libarclite_macosx.a
file "$old_tools/bin/clang" "$old_tools/bin/ld"
cd /path/to/MacInfo
mkdir -p build/lion-cross
./experiments/legacy-lion/probe.sh "$(xcrun -f clang)" "$(xcrun -f ld)" "$sdk" \
    "$PWD/build/lion-cross/sdk-10.13" >build/lion-cross/sdk-10.13.log 2>&1
```

If only the ARC driver step fails for missing libarclite, repeat with `PROBE_ARC_OBJECT_LINK=1` and a new output directory to inspect the actual imports. On a working official host use the extracted Xcode 9.4.1 environment, complete first launch there and run the [official profile](../build.md#build-the-lion-candidate). After a successful historical probe, build MacInfo Debug and Release, run the standalone tests, verify and package the app and MIT license, compare the two Legacy apps under Rosetta, and launch the archived build on OS X 10.7. The diagnostic bundle and logs live under ignored `build/lion-cross/`.

## Future reuse

The probe and Mach-O/import audit apply to Snow Leopard x86_64. i386 needs the 32-bit SDK libraries and startup objects, an i386-capable assembler/linker and its own runtime/ownership checks. It cannot inherit the x86_64 ARC result. PowerPC 10.4–10.5 needs PowerPC code generation, compatible Apple GCC or historical compiler and cctools/ld, and the corresponding SDK and startup objects. OSXCross lists legacy SDK and PowerPC branches, but neither was built here. Earlier OS X adds separate compiler, loader and AppKit constraints. Automated builds could use a private authorized Apple host and a locally provisioned SDK after checking applicable terms. Public runners, caches and images should contain no proprietary Apple tooling. No platform beyond Phase 3.1 was implemented.
