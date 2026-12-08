# Build and inspect MacInfo

The modern and Big Sur profiles use the shared SwiftUI Xcode project, Swift 5 language mode and arm64 plus x86_64. The project can be opened in Xcode. Its default deployment target is macOS 12.0. The profile scripts set the app target explicitly and leave the XCTest target at macOS 14.0 for the installed XCTest libraries.

| Profile | Full Xcode | Bundled SDK | App deployment target |
| --- | --- | --- | --- |
| `modern` | 27.x | macOS 27.x | 12.0 |
| `big-sur` | 26.5 or 26.6 on supported Tahoe 26.2–26.x | macOS 26.5 | 11.0 |
| `legacy-intel` | 16.4 | macOS 15.5 | 10.13 (x86_64) |
| `legacy-intel-local` | 27.x | macOS 27.x | 12.0 (x86_64, local smoke testing) |
| `legacy-lion` | 9.4.1 on Intel High Sierra 10.13.6 | macOS 10.13 | 10.7 (x86_64, candidate awaiting first build) |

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
shasum -a 256 -c MacInfo-0.3.1-modern-universal-SHA256.txt
ditto -x -k MacInfo-0.3.1-modern-universal.zip .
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
shasum -a 256 -c MacInfo-0.3.1-big-sur-universal-SHA256.txt
ditto -x -k MacInfo-0.3.1-big-sur-universal.zip .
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

The [Intel workflow](../.github/workflows/legacy-intel.yml) uses `macos-15-intel`, Xcode 16.4 (16F6), and SDK 15.5. The release archive is `MacInfo-0.3.1-legacy-intel-x86_64.zip` with `MacInfo.app` and `LICENSE` at its root. Locally, substitute `legacy-intel-local` to build and test with Xcode 27, using Rosetta on Apple Silicon. Artifacts from this local profile have a macOS 12.0 minimum.

The build uses Apple Clang and system frameworks directly. The verification script accepts both Mach-O minimum-version load command formats and rejects Swift runtime dependencies in Legacy Intel. [GitHub runner inventory](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md)

## Build the Lion candidate

Use an Intel Mac with macOS High Sierra 10.13.6. Download **Xcode 9.4.1 (9F2000)** from [Apple Developer Downloads](https://developer.apple.com/download/all/?q=Xcode%209.4.1) and complete its first launch and license steps on that host. Keep it alongside other Xcode installations and use its unmodified bundled SDK. Clone the public repository or transfer a source-only archive of the same Git commit. Extraction from GitHub without Git metadata is insufficient for the provenance script. Check out the exact candidate commit in the clone. For the Phase 3.1 source changes, use the commands below. If a later revision fixes a historical compiler error, substitute that commit and record it in the runtime log.

```sh
git clone https://github.com/Rarmash/MacInfo.git
cd MacInfo
git checkout --detach 8401c2626789ad83479b70b1261b371e2c850bc8
export DEVELOPER_DIR=/Applications/Xcode-9.4.1.app/Contents/Developer
xcodebuild -version
xcrun --sdk macosx10.13 --show-sdk-version
xcrun --sdk macosx10.13 clang --version
xcrun --sdk macosx10.13 --find ld
./scripts/build.sh legacy-lion Debug
./scripts/build.sh legacy-lion Release
./scripts/test.sh legacy-lion
./scripts/package.sh legacy-lion
```

Set `DEVELOPER_DIR` in a dedicated shell. The build uses a separate output tree and checks the linked minimum with `otool`, including weak Metal linkage, and reports undefined imports with `nm`. Transfer the ZIP, SHA-256 file and verification report from `build/legacy-lion/dist/` plus the build reports from `build/legacy-lion/reports/`. Check the hash before unpacking. Inspect the minimum and imports, open the exact archive on Intel Lion and later available systems, and record OS build, architecture, signature behavior and results independently. On each launch host exercise resizing, sidebar navigation, About, Command-R, Copy Value and both summary exports. Compare hardware and filesystem readings to native tools and record missing-data states. Older macOS can have different Gatekeeper and ad-hoc signature rules. See the [Phase 3.1 report](phases/phase-3.1.md).
