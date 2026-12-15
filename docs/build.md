# Build and inspect MacInfo

The modern and Big Sur profiles use the shared SwiftUI Xcode project, Swift 5 language mode and arm64 plus x86_64. The project can be opened in Xcode. Its default deployment target is macOS 12.0. The profile scripts set the app target explicitly and leave the XCTest target at macOS 14.0 for the installed XCTest libraries.

| Profile | Full Xcode | Bundled SDK | App deployment target |
| --- | --- | --- | --- |
| `modern` | 27.x | macOS 27.x | 12.0 |
| `big-sur` | 26.5 or 26.6 on supported Tahoe 26.2–26.x | macOS 26.5 | 11.0 |
| `legacy-intel` | 16.4 | macOS 15.5 | 10.13 (x86_64) |
| `legacy-intel-local` | 27.x | macOS 27.x | 12.0 (x86_64, local smoke testing) |
| `legacy-snow-leopard` | 9.4.1 via Rosetta or on Intel High Sierra | macOS 10.13 | 10.6 (i386 and x86_64) |
| `legacy-lion` | 9.4.1, original Intel tools via Rosetta or on Intel High Sierra | macOS 10.13 | 10.7 (x86_64) |

```sh
./scripts/build.sh modern Debug
./scripts/build.sh modern Release
./scripts/test.sh modern
./scripts/verify.sh modern Release
```

The optional `--xcode /path/to/Xcode.app` accepts an app bundle or its Developer directory. An equivalent invocation sets `DEVELOPER_DIR` for one command. With neither, the scripts read the active Xcode. Build and test reject an incompatible Xcode, SDK, deployment range or architecture. Neither changes the active Xcode. The selected installation supplies its own macOS SDK and compilers. `./scripts/build.sh Debug` still selects the modern profile.

Per profile, `build/<profile>/DerivedData/Build/Products/<configuration>/MacInfo.app` is the build artifact. Tests use `build/<profile>/TestDerivedData` so they cannot replace a verified Debug artifact. Reports under `build/<profile>/reports/` identify the source commit, dirty state, toolchain, SDK, Mach-O minimum and SDK per slice, architectures, dynamic dependencies, assets, signature and binary hashes. The Debug report also inspects its code dylib when Xcode emits one. Run `verify.sh` after building or alongside a copied artifact and its provenance in the expected directory layout. Verification uses the host's available Apple inspection tools and does not need the original compiler.

## Continue Big Sur validation

On an available Mac or guest running supported **macOS Tahoe 26.2–26.x**, obtain the full **Xcode 26.6 (17F113)** from [Apple Developer Downloads](https://developer.apple.com/download/all/). Expand it on that host and complete Xcode's first-launch setup, keeping it alongside any existing Xcode. Apple's host matrix ends at Tahoe for this toolchain. The CLT SDK 26.5 on the Golden Gate development Mac is useful for source analysis. [Apple Xcode requirements](https://developer.apple.com/xcode/system-requirements/)

```sh
DEVELOPER_DIR=/Applications/Xcode_26.6.app/Contents/Developer ./scripts/build.sh big-sur
./scripts/test.sh big-sur --xcode /Applications/Xcode_26.6.app
./scripts/verify.sh big-sur Release
```

Copy the signed app as a bundle to an actual Big Sur installation. Test the arm64 and x86_64 slices on appropriate hardware, then compare the same artifact with the modern build on Tahoe and Golden Gate. Check launch, Swift runtime loading, clipboard actions, app icon, Liquid Glass on newer macOS, and the [manual validation plan](compatibility/manual-testing.md). Retain separate artifacts until this evidence can support a decision about a single release build.

## Modern CI

[Modern build](../.github/workflows/modern.yml) runs on the standard ARM64 `xcode-27` runner on macOS 27. It pins Xcode 27.2 (27B52) and SDK 27.2, builds and verifies Debug and Release, runs the native arm64 XCTest suite and packages the Universal Release. Pushes to master and pull requests targeting master run it when changes touch the project, workflow, build scripts or archive license. Documentation-only changes do not trigger it. [GitHub runner announcement](https://blog.github.com/changelog/2026-10-15-xcode-27-runner-image-generally-available/) · [Runner contents](https://github.com/actions/runner-images/blob/main/images/macos/xcode-27-arm64-Readme.md)

```sh
gh workflow run modern.yml --ref master
gh run list --workflow modern.yml --branch master --limit 5
gh run watch RUN_ID --exit-status
gh run download RUN_ID -n macinfo-modern-universal -D modern-ci
cd modern-ci
shasum -a 256 -c MacInfo-0.4.4-modern-universal-SHA256.txt
ditto -x -k MacInfo-0.4.4-modern-universal.zip .
codesign --verify --strict --all-architectures MacInfo.app
```

The separate `macinfo-modern-reports-arm64` artifact records the runner, toolchain, test results and both binaries' verification. GitHub stores CI artifacts for 10 days. Native Intel execution on macOS 27 is outside this CI configuration.

## Run CI and retrieve artifacts

The [Big Sur workflow](../.github/workflows/big-sur.yml) uses standard ARM64 `macos-26` and x86_64 `macos-26-intel` runners. It pins Xcode 26.6 (17F113) at `/Applications/Xcode_26.6.app`, SDK 26.5, and checks host architecture. Both jobs build and verify both slices and run XCTest natively. ARM64 supplies the canonical ZIP. Each host uploads its own evidence. [GitHub runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [ARM image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md) · [Intel image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-Readme.md)

The workflow is published on `master`. The [first run](https://github.com/Rarmash/MacInfo/actions/runs/48012882213) verified both jobs. To dispatch a new run and retrieve the artifact:

```sh
gh workflow run big-sur.yml --ref master
gh run list --workflow big-sur.yml --branch master --limit 5
gh run watch RUN_ID --exit-status
gh run download RUN_ID -n macinfo-big-sur-universal-arm64-runner -D big-sur-ci
cd big-sur-ci
shasum -a 256 -c MacInfo-0.4.4-big-sur-universal-SHA256.txt
ditto -x -k MacInfo-0.4.4-big-sur-universal.zip .
codesign --verify --strict --all-architectures MacInfo.app
```

Replace `RUN_ID` with the run number from `gh run list`. To inspect both runner results, download `macinfo-big-sur-reports-arm64` and `macinfo-big-sur-reports-x86_64` using distinct destination directories. Artifacts expire after 10 days. Use the same packaging path locally with `./scripts/package.sh modern` after a successful Release build. [GitHub manual dispatch](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

## Legacy Intel

```sh
./scripts/build.sh legacy-intel Debug --xcode /Applications/Xcode_16.4.app
./scripts/build.sh legacy-intel Release --xcode /Applications/Xcode_16.4.app
./scripts/test.sh legacy-intel --xcode /Applications/Xcode_16.4.app
./scripts/verify.sh legacy-intel Release
./scripts/package.sh legacy-intel
gh workflow run legacy-intel.yml --ref master
```

The [Intel workflow](../.github/workflows/legacy-intel.yml) uses `macos-15-intel`, Xcode 16.4 (16F6), and SDK 15.5. The release archive is `MacInfo-0.4.4-legacy-intel-x86_64.zip` with `MacInfo.app` and `LICENSE` at its root. Locally, substitute `legacy-intel-local` to build and test with Xcode 27, using Rosetta on Apple Silicon. Artifacts from this local profile have a macOS 12.0 minimum.

The build uses Apple Clang and system frameworks directly. The verification script accepts both Mach-O minimum-version load command formats and rejects Swift runtime dependencies in Legacy Intel. [GitHub runner inventory](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md)

## Build the Lion candidate

Download **Xcode 9.4.1 (9F2000)** from [Apple Developer Downloads](https://developer.apple.com/download/all/?q=Xcode%209.4.1). On a Mac with Rosetta, expand the XIP outside the repository. Pass the extracted app to the scripts. The profile calls the original Intel Clang directly, which selects the original ld64 and libarclite from the same bundle. It does not launch Xcode or change its global selection. Intel High Sierra 10.13.6 with the same Xcode remains an alternative.

```sh
cd ~/Downloads/MacInfo-toolchains/xcode-9.4.1-extracted
xip --expand ../Xcode_9.4.1.xip
xcode="$PWD/Xcode.app"
cd /path/to/MacInfo
./scripts/build.sh legacy-lion Debug --xcode "$xcode"
./scripts/build.sh legacy-lion Release --xcode "$xcode"
./scripts/test.sh legacy-lion --xcode "$xcode"
./scripts/package.sh legacy-lion
```

The build uses a separate output tree and checks the linked minimum with `otool`, including weak Metal linkage, and reports undefined imports with `nm`. Transfer the ZIP, SHA-256 file and verification report from `build/legacy-lion/dist/` plus the build reports from `build/legacy-lion/reports/`. Check the hash before unpacking. Inspect the minimum and imports, open the exact archive on Intel Lion and later available systems, and record OS build, architecture, signature behavior and results independently. On each launch host exercise resizing, sidebar navigation, About, Command-R, Copy Value and both summary exports. Compare hardware and filesystem readings to native tools and record missing-data states. Older macOS can have different Gatekeeper and ad-hoc signature rules. See the [Phase 3.1 report](phases/phase-3.1.md).

## Build the Snow Leopard profile

Use the same extracted Xcode 9.4.1 bundle as for Lion, with the original linker and SDK. Pass its path in a dedicated shell invocation.

```sh
toolchain="$HOME/Downloads/MacInfo-toolchains/xcode-9.4.1-extracted/Xcode.app"
./scripts/build.sh legacy-snow-leopard Debug --xcode "$toolchain"
./scripts/build.sh legacy-snow-leopard Release --xcode "$toolchain"
./scripts/test.sh legacy-snow-leopard --xcode "$toolchain"
./scripts/package.sh legacy-snow-leopard
```

The Universal ZIP contains i386 and x86_64, each with a 10.6 Mach-O minimum. The test command links both test executables and runs the x86_64 one. Transfer `build/legacy-snow-leopard/TestDerivedData/LegacyTests-i386` to an appropriate Intel macOS host for i386 execution. See [runtime coverage](phases/phase-3.2.md#runtime-and-regressions).

For installed bundles and per-slice guest checks, see the [historical Intel runtime protocol](compatibility/intel-runtime.md).

The [Leopard probe](phases/phase-4.0.md) requires a historical host capable of executing the extracted GCC and cctools.

## Build the Leopard and Tiger profiles

Use the pinned ARM64 cross toolchain and the rebuilt biarch runtime from [Phase 4.0](phases/phase-4.0-product.md).

```sh
export MACINFO_PPC_GCC=/path/to/gcc-build/gcc
export MACINFO_PPC_XTOOLS=/path/to/xtools-build/bin
export MACINFO_PPC_SDK=/path/to/MacOSX10.5.sdk
export DEVELOPER_DIR=/path/to/extracted/Xcode.app/Contents/Developer # 9.4.1
./scripts/build.sh legacy-leopard Debug
./scripts/build.sh legacy-leopard Release
./scripts/test.sh legacy-leopard
./scripts/package.sh legacy-leopard
```

The Leopard output contains i386, x86_64, ppc and ppc64. For Tiger use the same environment and the complementary SDK from Xcode 3.1.4.

```sh
export MACINFO_TIGER_SDK=/path/to/MacOSX10.4u.sdk
export MACINFO_TIGER_PPC_LD=/path/to/patched-xtools/bin/ld
./scripts/build.sh legacy-tiger Release
./scripts/test.sh legacy-tiger
./scripts/package.sh legacy-tiger
```

The Tiger output contains i386 (target 10.4.4) and generic ppc (target 10.4). Both profiles link and inspect standalone tests. On Apple Silicon with Rosetta, the Leopard x86_64 tests can also run via `arch -x86_64 build/legacy-leopard/TestDerivedData/LegacyTests-x86_64`. The bundles are unsigned. The archives, SHA-256 files and verification reports are saved beneath each profile's `dist` directory. Tiger link maps identify startup objects and the static compiler runtime members used. See [Phase 4.1](phases/phase-4.1.md) and the [Tiger linker patch instructions](../experiments/tiger-startup/README.md).


## Build the Panther and Jaguar profiles

Use the PowerPC GCC and XTools directories described for Tiger, including the
patched linker variable. Extract the two optional SDK packages from Xcode 2.5
in a local directory. Leave the symlinks inside each SDK intact.

```sh
export MACINFO_PANTHER_SDK=/path/to/MacOSX10.3.9.sdk
export MACINFO_JAGUAR_SDK=/path/to/MacOSX10.2.8.sdk
for profile in legacy-panther legacy-jaguar; do
    ./scripts/build.sh "$profile" Debug
    ./scripts/build.sh "$profile" Release
    ./scripts/test.sh "$profile"
    ./scripts/package.sh "$profile"
done
```

Each ZIP contains an unsigned, thin PPC executable and LICENSE. The test
commands cross-link the standalone tests and probes. See [Phase 4.2](phases/phase-4.2.md).


## Build the Puma profile

Extract `MacOSX10.1.pkg` from the official Xcode 1.5 disc into a local
directory. Use the same native PowerPC compiler, XTools and patched linker
variables as for Panther and Jaguar.

```sh
export MACINFO_PUMA_SDK=/path/to/MacOSX10.1.5.sdk
./scripts/build.sh legacy-puma Debug
./scripts/build.sh legacy-puma Release
./scripts/test.sh legacy-puma
./scripts/package.sh legacy-puma
```

The archive is unsigned and contains a thin PPC bundle plus LICENSE.
See [Phase 4.3](phases/phase-4.3.md) for SDK limitations.


## Build the Cheetah profile

Follow the [offline media reconstruction procedure](../experiments/cheetah/README.md)
and set `MACINFO_CHEETAH_SYSROOT` to the resulting 4Q12 directory. Use the same
PowerPC GCC, XTools and patched linker variables as for Puma.

```sh
./scripts/build.sh legacy-cheetah Debug
./scripts/build.sh legacy-cheetah Release
./scripts/test.sh legacy-cheetah
./scripts/package.sh legacy-cheetah
```

The archive is unsigned and contains a thin PPC bundle plus LICENSE.

See the [historical SDK inventory](compatibility/historical-toolchains.md) for media hashes, extraction and toolchain scopes.

## Classic PowerPC

Set `MACINFO_RETRO68_ROOT` to a local Retro68 toolchain installed with Multiversal
Interfaces. This profile needs CMake, a host C compiler for tests, and Python 3.
It does not use Xcode. See the [toolchain and license audit](phases/phase-5.0.md).

```sh
export MACINFO_RETRO68_ROOT=/path/to/retro68/toolchain
./scripts/build.sh classic-ppc Debug
./scripts/test.sh classic-ppc Debug
./scripts/build.sh classic-ppc Release
./scripts/verify.sh classic-ppc Release
./scripts/package.sh classic-ppc
```

The ZIP and SHA-256 appear in `build/classic-ppc/dist`. Transfer
`MacInfo.bin` with a MacBinary decoder or use the HFS image in
`build/classic-ppc/Release` for a historical test guest.

## Classic Motorola 68k

Set `MACINFO_RETRO68_68K_ROOT` to the separate 68k Retro68 install built
with Multiversal Interfaces. The shared Classic scripts use distinct
toolchain roots and output directories. [Phase 5.1](phases/phase-5.1.md)

```sh
export MACINFO_RETRO68_68K_ROOT=/path/to/retro68-68k/toolchain
export MACINFO_RETRO68_SOURCE=/path/to/pinned/Retro68
./scripts/build.sh classic-68k Debug
./scripts/test.sh classic-68k Debug
./scripts/build.sh classic-68k Release
./scripts/verify.sh classic-68k Release
./scripts/package.sh classic-68k
```

The Release ZIP is in `build/classic-68k/dist`. The fork-preserving HFS image,
intermediate ELF, link map, instruction report and provenance are in
`build/classic-68k/Release`. The ZIP ships the MacBinary application.

Both Classic profiles also verify linked instructions and Finder resources.
See [Phase 5.2](phases/phase-5.2.md) for the provisional System 7 floors and
runtime test media. Existing Retro68 installations suffice.

## Classic Fat

Set both Retro68 root variables from the preceding sections. The two
component outputs remain available under their existing profile directories.

```sh
./scripts/build.sh classic-fat Debug
./scripts/test.sh classic-fat Debug
./scripts/build.sh classic-fat Release
./scripts/verify.sh classic-fat Release
./scripts/package.sh classic-fat
```

Release outputs `MacInfo.bin`, `MacInfo.dsk` and provenance go under
`build/classic-fat/Release`. The distributable ZIP and its checksum are
under `build/classic-fat/dist`. See [Phase 5.3](phases/phase-5.3.md)
for independent-build and fork round-trip results and the guest protocol.

## System 6 test copies

Build and test `classic-68k`. Release probe images `Entry68000.dsk` and
`System6Probe.dsk` appear in `build/classic-68k/Release/probes`. The thin
Release HFS image is the initial System 6 launch candidate. Separate 256
and 512 KiB SIZE copies are guest experiments. See the [Phase 6.0 test
protocol](phases/phase-6.0.md#test-boundaries-and-next-historical-run).


## System 3–5 test copies

Set `MACINFO_RETRO68_SOURCE` to the existing pinned Retro68 source checkout
(`64893d42abe4d4b0ea0285786616a12d38d62843`) for 68k and Fat. A source
SHA-256 check precedes the app-local relocator generation. The original
checkout and installed toolchain stay intact. The Release probes include
`System6Probe.dsk` (System 3–6 capabilities) and
`StartupAllocationFailure.dsk`. See [Phase 6.1](phases/phase-6.1.md).

## Original Macintosh candidate

`classic-early-68k` uses the pinned 68k Retro68/Multiversal toolchain from
the preceding section and a separate build directory from the other
Classic profiles. On Linux, use the standard CMake/GNU cross toolchain;
Xcode and Apple SDKs are not required for this profile.

```sh
./scripts/build.sh classic-early-68k Release
./scripts/test.sh classic-early-68k Release
./scripts/verify.sh classic-early-68k Release
./scripts/package.sh classic-early-68k
```

The early ZIP, raw MacBinary, separate nonbootable 400 KiB MFS disk and
verification output go to `build/classic-early-68k/dist`. See [the MFS
transfer guide](compatibility/early-mfs.md) and [Phase 6.2](phases/phase-6.2.md).


## Independently reproduce the four Classic Release profiles on Linux

Use the x86-64 Linux toolchain described in [Phase 6.2](phases/phase-6.2.md#toolchain-and-environment)
and the [Phase 6.3 verification record](phases/phase-6.3.md#reproducibility).
Upstream Retro68 source is pinned to
`64893d42abe4d4b0ea0285786616a12d38d62843`; its Multiversal gitlink is
`c834df79f5c1174b52b9133f1d88a57bcd6ff299`. The startup relocator file
used on 68k has SHA-256
`4546ba8dd7ee6034455e7cbc9a2c43a58833c086d302db8b2d29034e780da449`.
Get the Linux toolchain from the documented upstream OCI distribution
and verify the pinned digest, or follow the pinned upstream source
build. Do not mix in Apple Universal Interfaces or SDKs. Set
`INTERFACES=multiversal` for the upstream container and do not supply
`INTERFACESFILE`. A toolchain extracted from an OCI image can need
host dynamic-library compatibility; working inside the matching image
is the portable alternative. Confirm CMake, Git, Make, Python 3, host
`cc`, `shasum` and the target tools are on PATH.

From a committed checkout (worktrees need writable build outputs):

```sh
export MACINFO_RETRO68_ROOT=/absolute/path/to/Retro68-build/toolchain
export MACINFO_RETRO68_68K_ROOT="$MACINFO_RETRO68_ROOT"
export MACINFO_RETRO68_SOURCE=/absolute/path/to/pinned/Retro68
export LC_ALL=C TZ=UTC
git -C "$MACINFO_RETRO68_SOURCE" ls-tree HEAD multiversal
shasum -a 256 "$MACINFO_RETRO68_SOURCE/libretro/relocate.c"
git worktree add --detach ../classic-clean-a HEAD
git worktree add --detach ../classic-clean-b HEAD
for checkout in ../classic-clean-a ../classic-clean-b; do
  (
    cd "$checkout" || exit
    ./scripts/build.sh classic-early-68k Release || exit
    ./scripts/build.sh classic-fat Release || exit # also builds standard 68k and PPC
    for p in classic-early-68k classic-68k classic-ppc classic-fat; do
      for op in test verify package; do ./scripts/"$op".sh "$p" Release || exit; done
    done
  ) || exit
done
for p in classic-early-68k classic-68k classic-ppc classic-fat; do
  for a in ../classic-clean-a/build/"$p"/dist/*.zip; do
    cmp "$a" "../classic-clean-b/build/$p/dist/${a##*/}" || exit
  done
done
for a in ../classic-clean-a/build/classic-early-68k/dist/*.bin          ../classic-clean-a/build/classic-early-68k/dist/*-400k.dsk; do
  cmp "$a" "../classic-clean-b/build/classic-early-68k/dist/${a##*/}" || exit
done
```

Record hashes of every final distribution artifact. Keep Python/zlib and the
target tools fixed when comparing compressed ZIP bytes. The raw Rez 800 KiB
HFS carrier writes current catalog/volume time; validate its volume geometry,
type/creator and exact data/resource forks instead of requiring a stable disk
hash. Mount a disposable copy with pinned hfsutils (`hmount`, `hls -l`,
`hcopy -m ':MacInfo' extracted.bin`, `humount`) and compare forks with
`read_macbinary` in `experiments/classic_resources.py`. Do not replace the
normalized MacBinary in distribution archives with the hfsutils export:
its header timestamps and flags can differ. None of these commands boots
a guest. ROMs and startup disks are never build inputs or CI artifacts.


## Build and assemble the offline dispatcher prototype

Use macOS/Xcode and build the desired native product profiles first.
The helper below builds **arm64 (11.0) and x86_64 (10.13)** entry slices.
It does not fabricate earlier Intel/PPC launchers; build historical
payloads separately as documented above. Compile and test the portable
selection logic on any POSIX host with a C99 compiler:

```sh
tmp=$(mktemp -d)
cc -std=c99 -Wall -Wextra -Werror -pedantic     platforms/universal-macos/test_selector.c platforms/universal-macos/selector.c     platforms/universal-macos/macho.c -o "$tmp/selector-test"
"$tmp/selector-test"
(cd platforms/universal-macos && python3 -m unittest -v)
```

With a full current Xcode on a permitted Mac or an existing native
GitHub Actions runner, build the wrapper and use matching-version
local Release payloads:

```sh
./scripts/build-universal-launcher.sh "$PWD/build/dispatcher/MacInfo"
python3 platforms/universal-macos/assemble.py assemble     --launcher "$PWD/build/dispatcher/MacInfo" --output "$PWD/build/dispatcher/MacInfo.app"     --license LICENSE --version 0.7.0 --build 24     --minimum arm64=11.0 --minimum x86_64=10.13     --payload "modern=$MODERN_APP" --payload "big-sur=$BIG_SUR_APP"     --payload "legacy-intel=$LEGACY_INTEL_APP"
python3 platforms/universal-macos/assemble.py verify build/dispatcher/MacInfo.app
python3 platforms/universal-macos/assemble.py archive     build/dispatcher/MacInfo.app build/dispatcher/MacInfo-0.7.0-prototype.zip
build/dispatcher/MacInfo.app/Contents/MacOS/MacInfo --macinfo-check
```

Legacy integration still requires genuine thin launchers matched to an
old SDK/CRT; do not combine duplicate CPU types or link
`_NSGetExecutablePath` into a Cheetah/Puma bootstrap. For those windows,
use the available independent X builds until actual launcher evidence
exists. The [assembler and signing notes](../platforms/universal-macos/README.md)
explain pre-sign inventory, signature verification and Xcode selection.
