# MacInfo — Download guide

**Version 1.0.0 (build 27) · Project release**

MacInfo has native builds for Classic Macintosh, historical OS X and modern macOS in one release. Choose the one that matches your operating system version and processor architecture. You do not need Xcode, a compiler or an SDK to run the prebuilt application.

[Choose a build on the website](https://rarmash.github.io/MacInfo/downloads.html#choose) · [All 1.0 packages][release] · [Standalone Modern Universal][modern] · [Previous Public Preview][preview] · [Artifact manifest][manifest] · [Installation instructions][install] · [Checksums][checksums] · [Compatibility evidence][matrix]

- **Release Status:** Standalone Modern is **Stable**. Other OS X/macOS standalone profiles are **Preview**. All Classic profiles, Classic transfer disks and Historical Universal are **Experimental**. These packages share one release and version, not one maturity level.
- **Build Targets:** Use the tables to select a package by OS and CPU. A match is not a runtime guarantee.
- **Runtime Evidence and Verified Configurations:** The exact build 27 Standalone Modern ZIP passed a first-launch and manual smoke check on one physical M5 Pro Mac with native ARM64. See the [build-specific evidence](docs/compatibility/matrix.md#macinfo-100-release-evidence) before assuming a broader configuration was tested.
- **Known Limitations:** Monterey and native Intel remain targets for Modern, not verified configurations. Modern is ad-hoc signed and not notarized. Historical Universal is an unsigned wrapper and historical Finder dispatch is not verified for build 27. The separate Standalone Modern Universal ZIP does not contain this wrapper.

## 1. Find your Mac's operating system and processor

On OS X/macOS, open the Apple menu and choose **About This Mac**. Note the full OS version (for example, 10.5.8 or 12.7) and the processor or chip. On Classic Mac OS, use the Apple menu's **About This Macintosh**, **About This Computer**, or the model name to identify the system and processor. The wording varies by release.

| Processor or model family | Architecture |
| --- | --- |
| Original Macintosh, Macintosh Plus, SE and other Motorola 680x0 Macs | 68k |
| Power Macintosh, PowerBook G3/G4, iMac G3/G4 | PowerPC (PPC) |
| Power Mac G5, iMac G5 | PowerPC; PPC64 on Leopard where applicable |
| Intel Core Solo or Core Duo (not Core 2 Duo) | i386 (32-bit Intel) |
| Intel Core 2 Duo, Intel Core i-series, Intel Xeon Macs | x86_64 (64-bit Intel); some older systems also run i386 |
| Apple M-series chips | ARM64 (Apple Silicon) |

On OS X/macOS, `sw_vers -productVersion` in Terminal can report the OS version. `uname -m` can help identify the current execution environment, but a translated process or a 32-bit kernel may not reflect the full capabilities of the physical CPU. Prefer the actual Mac model and CPU when in doubt.

## 2. System 1–7 and Classic Mac OS 8–9

| Operating system / hardware | Architecture | Start with |
| --- | --- | --- |
| System 1.x–2.x, original Macintosh 128K or 512K (64 KiB ROM) | 68k | [Compact MFS disk][mfs] or [Compact ZIP][compact] |
| System 3–6, compatible later 68k Mac (128 KiB ROM generation or later) | 68k | [Classic Fat HFS disk][hfs] or [Classic 68k ZIP][68k]; [Compact MFS][mfs] is also an option on tested 512Ke and Plus configurations |
| System 7.0–7.6.1, compatible 68k Mac | 68k | [Classic 68k ZIP][68k] or [Classic Fat HFS disk][hfs] |
| System 7.1.2–7.6.1, compatible Power Macintosh | PPC | [Classic PPC ZIP][ppc] or [Classic Fat HFS disk][hfs] |
| Mac OS 8.0–8.1, eligible 68k Mac | 68k | [Classic 68k ZIP][68k] or [Classic Fat ZIP][fat] |
| Mac OS 8.x–9.x, eligible Power Macintosh | PPC | [Classic PPC ZIP][ppc] or [Classic Fat ZIP][fat] |

**Classic Fat** contains both the traditional 68k CODE resources and a native PPC PEF executable. It is not the same as the OS X/macOS Universal application. For an original Macintosh, use Compact instead. The 800 KiB Classic Fat transfer disk requires HFS support and a compatible drive or emulator; on PowerPC, the native app requires a compatible CFM environment.

Earlier emulator tests covered Compact on Macintosh 128K, 512K, 512Ke and Plus with selected System 1–6 releases, and Standard/Fat 68k on selected System 3, 6 and 7.0.1 configurations. System 4–5, native Classic PPC, Mac OS 8–9 and physical machines are not fully validated. These are historical results from earlier builds, not a fresh pass of every released asset. See [Classic testing][classic-tests].

## 3. Mac OS X and macOS

Find your OS in the first column. Follow the link in the architecture column that matches your Mac. A dash means no dedicated matching route for this combination; it does not necessarily mean the hardware cannot run another architecture's executable.

| OS version | PPC | PPC64 | i386 | x86_64 | ARM64 |
| --- | --- | --- | --- | --- | --- |
| 10.0.4 Cheetah | [Cheetah][cheetah] | — | — | — | — |
| 10.1.5 Puma | [Puma][puma] | — | — | — | — |
| 10.2.8 Jaguar | [Jaguar][jaguar] | — | — | — | — |
| 10.3.9 Panther | [Panther][panther] | — | — | — | — |
| 10.4.x Tiger | [Tiger][tiger] | — | [Tiger][tiger] (10.4.4+) | — | — |
| 10.5.x Leopard | [Leopard][leopard] | [Leopard][leopard] | [Leopard][leopard] | [Leopard][leopard] | — |
| 10.6.x Snow Leopard | — | — | [Snow Leopard][snow] | [Snow Leopard][snow] | — |
| 10.7–10.12 Lion through Sierra | — | — | — | [Lion][lion] | — |
| 10.13–10.14 High Sierra / Mojave | — | — | — | [Legacy Intel][intel] | — |
| 10.15 Catalina | — | — | — | [Legacy Intel][intel] | — |
| 11.x Big Sur | — | — | — | [Big Sur][big] | [Big Sur][big] |
| 12–15 Monterey through Sequoia | — | — | — | [Modern][modern] | [Modern][modern] |
| 26 Tahoe | — | — | — | [Modern][modern] (eligible Macs) | [Modern][modern] |
| 27 macOS 27 | — | — | — | — | [Modern][modern] |

**32-bit Intel fallback:** The dispatcher permits the older i386 Snow Leopard payload on 10.7–10.14 where a 32-bit Intel process can run. This is a candidate fallback, not a runtime guarantee or a recommendation to install those systems on 32-bit-only hardware. Prefer the x86_64 build on eligible Intel Macs. Likewise, a G5 on Tiger should use the 32-bit PPC Tiger build; an early 64-bit-capable Intel Mac on Tiger uses the i386 build. The table covers the app's build targets, not Apple's complete hardware eligibility list. Versions earlier than 10.0.4, 10.1.5, 10.2.8 and 10.3.9 within those respective OS families are not targeted.

Examples:
- Power Mac G4 running Mac OS X 10.4.11 → [Tiger][tiger].
- Power Mac G5 running Mac OS X 10.5.8 → [Leopard][leopard].
- Intel Mac running OS X 10.6.8 → [Snow Leopard][snow].
- Intel Mac running macOS 10.15.7 → [Legacy Intel][intel].
- Apple Silicon Mac running macOS 11 → [Big Sur][big]; running macOS 12 or later → [Modern][modern].

## 4. Experimental: Historical Universal for OS X/macOS

[Download the experimental Universal ZIP (1.90 MiB)][universal]. It contains five Mach-O dispatcher architectures and all 11 OS X/macOS profiles. The offline dispatcher selects an embedded app according to the executing CPU slice and OS version. It does **not** contain the Classic applications or run on System 1–9.

The full Universal package passed static architecture and packaging checks, but its historical Finder/loader compatibility remains unverified. It is unsigned. If it does not launch, try the matching standalone ZIP above and report both results. The separate Modern standalone has an ad-hoc signature; this is not Developer ID signing or notarization. No Gatekeeper approval is claimed.

## 5. Install and launch

**OS X/macOS:** Extract the downloaded ZIP with a compatible archive utility, preserving the `.app` bundle and executable permissions. Open MacInfo.app from Finder. If the OS blocks an unsigned or untrusted app, review the security message and the project's instructions before proceeding; do not disable system-wide security protections.

**Modern first launch:** Download the ZIP from the official release (or use the exact archive delivered privately for RC testing), compare its SHA-256 with the matching manifest, extract it using Finder, and open MacInfo.app from Finder. The ad-hoc signature is not Developer ID signing or notarization. If macOS only warns that the developer cannot be verified or that Apple cannot check the app, and you trust the source and verified the download, follow [Apple’s Open Anyway instructions](https://support.apple.com/en-us/102445) for this app. If macOS reports damage or malware, or your security policy provides no approval option, stop and report the exact message. Do not remove quarantine or disable Gatekeeper.

**Classic Mac OS:** A `.dsk` file is a transfer disk, not a boot disk. Boot your own compatible System/Finder disk, mount the MFS or HFS transfer image as a second disk, and open MacInfo in Finder. On System 1.0, insert the MFS transfer image after Finder appears. If using a ZIP instead, extract the MacBinary (`.bin`) file and decode it using a MacBinary-capable utility that preserves both forks and Finder metadata (`APPL/McIn`). Do not just change the `.bin` filename extension or transfer only the data fork. Physical floppy writing requires suitable hardware and software and has not been validated.

For long Clipboard exports on System 1.0/1.1, use a writable working copy of the startup disk; the application may remain on its separate transfer disk. Finder can otherwise lose the Clipboard after Quit and report a misleading disk-space error. See the [transfer notes][early].

To check a downloaded asset, compare its SHA-256 with [SHA256SUMS.txt][checksums]. On a modern Mac, run `shasum -a 256 filename.zip` in Terminal, replacing the filename with your download. Checksums are integrity checks, not publisher signatures. See [INSTALL.txt][install] for additional instructions.

## 6. Help us test MacInfo

The full historical runtime validation is planned for [Phase 8][qa]. If your Mac is not yet verified, you can still help by trying the appropriate build and [opening an issue][issues]. Include the Mac model, CPU, OS version/build, asset filename or SHA-256, emulator or physical hardware, whether Finder launch worked, and results for refresh, copying summaries and Quit. Redact serial numbers, private volume paths and other personal data.

MacInfo is distributed under the [MIT license][license] for its own code and resources. No Apple operating systems, ROMs or SDKs are included.

[release]: https://github.com/Rarmash/MacInfo/releases/tag/v1.0.0
[preview]: https://github.com/Rarmash/MacInfo/releases/tag/v0.7.2
[manifest]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/RELEASE-MANIFEST.json
[install]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/INSTALL.txt
[checksums]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/SHA256SUMS.txt
[license]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/LICENSE
[matrix]: https://github.com/Rarmash/MacInfo/blob/v0.7.2/docs/compatibility/matrix.md
[classic-tests]: https://github.com/Rarmash/MacInfo/blob/v0.7.2/docs/phases/phase-6.3.md#historical-runtime
[early]: https://github.com/Rarmash/MacInfo/blob/v0.7.2/docs/compatibility/early-mfs.md
[qa]: https://github.com/Rarmash/MacInfo/blob/v0.7.2/docs/compatibility/phase-8-qa.md
[issues]: https://github.com/Rarmash/MacInfo/issues/new
[mfs]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-classic-early-68k-400k.dsk
[compact]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-classic-early-68k.zip
[hfs]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-classic-fat-800k.dsk
[68k]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-classic-68k.zip
[ppc]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-classic-ppc.zip
[fat]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-classic-fat.zip
[cheetah]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-legacy-cheetah.zip
[puma]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-legacy-puma.zip
[jaguar]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-legacy-jaguar.zip
[panther]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-legacy-panther.zip
[tiger]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-legacy-tiger.zip
[leopard]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-legacy-leopard.zip
[snow]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-legacy-snow-leopard.zip
[lion]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-legacy-lion.zip
[intel]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-legacy-intel.zip
[big]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-big-sur.zip
[modern]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-modern-universal.zip
[universal]: https://github.com/Rarmash/MacInfo/releases/download/v1.0.0/MacInfo-1.0.0-build27-universal.zip
