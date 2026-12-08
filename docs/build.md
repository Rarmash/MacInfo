# Build and inspect MacInfo

Both profiles use the shared MacInfo Xcode project, Swift 5 language mode and arm64 plus x86_64. The project can be opened in Xcode. Its default deployment target is macOS 12.0. The profile scripts set the app target explicitly and leave the XCTest target at macOS 14.0 for the installed XCTest libraries.

| Profile | Full Xcode | Bundled SDK | App deployment target |
| --- | --- | --- | --- |
| `modern` | 27.x | macOS 27.x | 12.0 |
| `big-sur` | 26.5 or 26.6 on supported Tahoe 26.2–26.x | macOS 26.5 | 11.0 |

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

## CI jobs

The local commands form the job interface. As of the Phase 2.1 audit, GitHub publishes `xcode-27` with Xcode 27.2 at `/Applications/Xcode_27.2.app` for the modern ARM job and `macos-26` for an ARM build with Xcode 26.6 at `/Applications/Xcode_26.6.app`. Confirm the image's pinned Xcode path again when implementing a workflow. A runner build validates compilation and the runner's OS only. A Big Sur runtime job needs separate provisioned hardware. [Runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [Xcode 27 image](https://github.com/actions/runner-images/blob/main/images/macos/xcode-27-arm64-Readme.md) · [Tahoe image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md)
