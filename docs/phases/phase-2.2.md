# Phase 2.2 — CI and Big Sur build

MacInfo 0.2.2 (build 5) has a verified local modern build and a successful [Big Sur workflow run 48012882213](https://github.com/Rarmash/MacInfo/actions/runs/48012882213) from source commit `d9cb5f9`. The resulting Universal Binary targets macOS 11.0.

## CI configuration

GitHub lists the standard `macos-26` ARM64 and `macos-26-intel` x86_64 runners. The published images both include Xcode 26.6 (17F113) at `/Applications/Xcode_26.6.app` with macOS SDK 26.5. The job checks those values and the actual host architecture before building. Both jobs build Universal Debug and Release, run the existing XCTest suite in a process matching the host, verify the signatures and Mach-O metadata, and upload separate runner reports. The hosted tests will exercise the provider on virtual hardware. The test target's deployment minimum is independent of the app's macOS 11 target. [Runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [ARM image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-arm64-Readme.md) · [Intel image](https://github.com/actions/runner-images/blob/main/images/macos/macos-26-Readme.md)

The ARM job owns the canonical CI package because it is the continuity path for the primary development architecture and its artifact already includes both slices. The Intel job provides independent build and native test evidence without a duplicate download. The ARM job uses `ditto` to make the ZIP, extracts it, checks the extracted signature, byte content and executable permission, and writes the SHA-256 and verification report. Reports and packages expire after 10 days. Pinned official Actions use read-only repository access. This workflow publishes no GitHub Release. Signing is local ad hoc.

## Local verification and repository audit

- Xcode 27.2 and SDK 27.2 built the modern Debug and Release configurations. Both verified as arm64 plus x86_64, minimum macOS 12.0 per slice. The verifier records dependencies and checks that the known guarded SwiftUI imports remain weak. This is a targeted static check, not a general audit of all APIs available on older OS versions.
- All 16 XCTest cases passed natively on arm64. The live test asserts its executable architecture and diagnostic projection without logging raw hardware details. Both production slices again passed the SDK 26.5 macOS 11 source-only audit.
- On macOS 27.2.1 the modern Release launched natively and under Rosetta. The summary identified the process architecture correctly in both cases. Checked refresh, diagnostic export and the modern Overview with Liquid Glass. Packaged and verified the modern ZIP locally.
- Validated the workflow with actionlint and the scripts with shell syntax checks. The public repository and default branch `master` were confirmed with the authenticated GitHub CLI. The local tracked tree and history paths were checked for common sensitive files, build products, user Xcode state and private paths. A pattern-based scan found no matches for the tested credential formats. The owner selected MIT. The repository has no third-party package dependencies or vendored Apple SDKs. The app uses OS-provided SF Symbols, system frameworks and a project-owned icon. These Apple components retain their own terms. The archive includes the repository LICENSE.

## Verified on CI and after download

| Environment | Result |
| --- | --- |
| [ARM64 runner](https://github.com/Rarmash/MacInfo/actions/runs/48012882213/job/147294852323), macOS 26.7.2 (25G332) | Debug and Release verified, 16 XCTest cases passed, canonical ZIP published |
| [Intel runner](https://github.com/Rarmash/MacInfo/actions/runs/48012882213/job/147294852807), macOS 26.6.1 (25G76) | Debug and Release verified, 16 XCTest cases passed, independent reports published |

Both jobs used Xcode 26.6 (17F113), SDK 26.5 and verified `arm64` and `x86_64` at Mach-O minimum macOS 11.0. The [canonical archive](https://github.com/Rarmash/MacInfo/actions/runs/48012882213/artifacts/16146417024) has SHA-256 `61ff9e1ffa9cdacd1cde2315d521ada92477c0b6c080c7610d1f4693e6e158b9`. After download, the checksum, nested ad-hoc signatures, both slice load commands and the bundled MIT license were verified. GitHub reports the license SPDX identifier as MIT. [ARM reports](https://github.com/Rarmash/MacInfo/actions/runs/48012882213/artifacts/16147115475) · [Intel reports](https://github.com/Rarmash/MacInfo/actions/runs/48012882213/artifacts/16145499130)

The downloaded Xcode 26 build launched on macOS 27.2.1 natively and under Rosetta. The inspected Overview retained Liquid Glass and matched the modern layout. The hardware model, chip, RAM and startup capacity agreed with the modern app and independent system queries. Storage, Displays, Graphics and Power populated. Logs showed a fresh snapshot after Refresh. Both clipboard exports worked, and Processor reported x86-64 and Rosetta for the translated process.

| Comparison | Big Sur CI Release | Local modern Release |
| --- | --- | --- |
| Minimum OS / SDK on both slices | 11.0 / 26.5 | 12.0 / 27.2 |
| Executable size | 1,411,168 bytes | 1,346,032 bytes |
| Bundle disk usage observed locally | 2,620 KiB | 1,460 KiB |
| Swift concurrency | Bundled library resolved via `@rpath` | System Swift runtime |

The library path comparison also showed a weak Core Audio Swift overlay import only in the modern build. No functional or visual regression was observed in the tested modern flows with the Xcode 26 archive. It is a candidate for a single distribution bundle. The actual macOS 11 launch, functionality and UI remain unverified. Use the [manual runtime plan](../compatibility/manual-testing.md) on Big Sur. The hosted runner tests cover Tahoe virtual hardware. No official GitHub Release was published.
