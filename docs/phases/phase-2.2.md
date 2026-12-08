# Phase 2.2 — CI and Big Sur build

MacInfo 0.2.2 (build 5) has a verified local modern build and a prepared, manual [Big Sur workflow](../../.github/workflows/big-sur.yml). The workflow awaits publication to the default branch and its first run.

## CI configuration

GitHub lists the standard `macos-26` ARM64 and `macos-26-intel` x86_64 runners. The published images both include Xcode 26.6 (17F113) at `/Applications/Xcode_26.6.app` with macOS SDK 26.5. The job checks those values and the actual host architecture before building. Both jobs build Universal Debug and Release, run the existing XCTest suite in a process matching the host, verify the signatures and Mach-O metadata, and upload separate runner reports. The hosted tests will exercise the provider on virtual hardware. The test target's deployment minimum is independent of the app's macOS 11 target. [Runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [ARM image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md) · [Intel image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-Readme.md)

The ARM job owns the canonical CI package because it is the continuity path for the primary development architecture and its artifact already includes both slices. The Intel job provides independent build and native test evidence without a duplicate download. The ARM job uses `ditto` to make the ZIP, extracts it, checks the extracted signature, byte content and executable permission, and writes the SHA-256 and verification report. Reports and packages expire after 10 days. Pinned official Actions use read-only repository access. This workflow publishes no GitHub Release. Signing is local ad hoc.

## Local verification and repository audit

- Xcode 27.2 and SDK 27.2 built the modern Debug and Release configurations. Both verified as arm64 plus x86_64, minimum macOS 12.0 per slice. The verifier records dependencies and checks that the known guarded SwiftUI imports remain weak. This is a targeted static check, not a general audit of all APIs available on older OS versions.
- All 16 XCTest cases passed natively on arm64. The live test asserts its executable architecture and diagnostic projection without logging raw hardware details. Both production slices again passed the SDK 26.5 macOS 11 source-only audit.
- On macOS 27.2.1 the modern Release launched natively and under Rosetta. The summary identified the process architecture correctly in both cases. Checked refresh, diagnostic export and the modern Overview with Liquid Glass. Packaged and verified the modern ZIP locally.
- Validated the workflow with actionlint and the scripts with shell syntax checks. The public repository and default branch `master` were confirmed with the authenticated GitHub CLI. The remote currently has no published workflow. The local tracked tree and history paths were checked for common sensitive files, build products, user Xcode state and private paths. A pattern-based scan found no matches for the tested credential formats. The owner selected MIT. The repository has no third-party package dependencies or vendored Apple SDKs. The app uses OS-provided SF Symbols, system frameworks and a project-owned icon. These Apple components retain their own terms. The archive includes the repository LICENSE.

## Pending evidence

Big Sur still has **Source compatibility verified** status. The Xcode 26.6 Debug/Release builds, minimum macOS 11.0 on both slices, runner-native ARM64 and Intel test results, and CI archive are pending the authorized first run. Launch on Big Sur and a side-by-side comparison of the Xcode 26 build with the modern build require the delivered archive and suitable runtime systems. See the [CI steps](../build.md#first-ci-run), [manual runtime plan](../compatibility/manual-testing.md) and [compatibility matrix](../compatibility/matrix.md).

Local output is under `build/modern/`, including the Release app, `dist/MacInfo-0.2.2-modern-universal.zip`, checksum and verification report. No GitHub Release is part of this phase.
