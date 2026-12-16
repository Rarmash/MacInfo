# Standalone Modern 1.0 RC: final manual check

**Candidate:** 1.0.0 (build 27), Standalone Modern only. The About panel and report
headers read the bundle version/build. RC is the release status, not part of
the version embedded in the bundle. This permits testing the actual bytes
intended for stable release.

**Target for the first check:** MacBook Pro Mac17,9 (M5 Pro), native ARM64.
Record the actual macOS version and build. Allow roughly 5–10 minutes once
the archive is available. The [build 26 functional checks](matrix.md#macinfo-072-modern-functional-runs)
cover unchanged code separately; do not repeat every section and export
unless the relevant code changes or a regression appears.

- [ ] Download the exact candidate ZIP in a browser. Compare
  `shasum -a 256 <downloaded-zip>` with the checksum delivered for that
  specific build. Use a fresh extraction and an account or test environment
  that has not already approved the app. Quit any running copy before
  opening the tested copy to avoid reusing the wrong instance.
- [ ] Open from Finder, with quarantine intact. Record what macOS actually
  shows. For an eligible unidentified-developer or unnotarized warning, use
  Apple's [per-app Open Anyway path](https://support.apple.com/en-us/102445)
  only after verifying the trusted source and checksum. Do not remove
  quarantine or relax system-wide protections. Stop on damage, malware, or
  a policy block; record the exact message. Ad-hoc signing is not Developer
  ID signing or notarization.
- [ ] In About, verify 1.0.0 and build 27. In Activity Monitor verify that
  the MacInfo process is Apple, not Intel. In Overview, compare CPU and RAM
  with About This Mac or `system_profiler SPHardwareDataType` locally.
- [ ] Refresh (⌘R). Copy the system summary (⌘⇧C), paste as plain text and
  check that the header is 1.0.0 (27) and that the main readings are present
  and plausible. Stop on a wrong reading, empty report, crash or hang.
- [ ] Quit normally (⌘Q) and reopen the same app from Finder. Check that the
  window and Overview return. Record the results, not a full stability pass.

Keep the commit and Actions run link that produced the ZIP, the ZIP SHA-256,
version/build, Mac model, OS version/build, architecture and outcomes. Do
not share whole system reports, serial numbers or private paths. A download
that does not retain quarantine cannot establish the first-launch Gatekeeper
path. An RC smoke pass does not promote Monterey, native Intel, other Macs,
Rosetta or any historical package.

## Owner-reported result · 2026-12-16

- **Package:** Standalone Modern 1.0.0 (build 27),
  `MacInfo-1.0.0-modern-universal.zip`, SHA-256
  `22533d7431ee8dce70004c8427d2ae42b3bbbb2370b7a0dbdde1746a898cd12d`.
  [Build source](https://github.com/Rarmash/MacInfo/commit/c67c2b50d5ddb62eb46a562ee9c25b210b92a063)
  and [Actions run 49694546267](https://github.com/Rarmash/MacInfo/actions/runs/49694546267).
- **Environment:** Physical MacBook Pro (Apple M5 Pro), native ARM64.
  The RC report did not separately restate the macOS version/build.
- **First launch:** The owner downloaded the tested ZIP from Actions via
  Safari and confirmed `com.apple.quarantine` before launch. Gatekeeper
  displayed the expected warning about missing Apple verification.
  First launch succeeded after the per-app approval in System Settings,
  without disabling protection or manually removing quarantine.
- **Manual smoke:** All items in the shortened checklist passed, including
  About/version, main readings, Refresh, system summary copy, Quit and
  reopening. No regressions were reported.
- **Scope:** This confirms the manual smoke and the first-launch approval
  path on the reported Mac. It does not confirm notarization, a full
  stability run, Monterey, native Intel, Rosetta on build 27, or any
  historical package. Build 26 evidence remains separate.
