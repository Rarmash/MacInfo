# Phase 4.4 · Mac OS X consolidation

MacInfo 0.4.4 (build 15) preserves the SwiftUI and AppKit families and all existing deployment profiles. The product and test artifacts below were built from `e577675`, except the corrected Cheetah archive, built from `ca43a1b`.

## Shared AppKit audit

- Reviewed manual ownership and autorelease boundaries in old SDK profiles, ARC on supported Intel paths, and CF, IOKit and Mach cleanup in the providers. Profile verifiers check fragile/non-fragile metadata, startup, byte order, generic PPC instructions, and strong and weak runtime imports separately.
- Traced provider sizes across 32-bit and 64-bit structures and count-to-byte conversions. Mounted-volume snapshots now reject negative historical counts and invalid block sizes. An undecodable filesystem name now becomes an unavailable value. Previously a nil string could terminate the Objective-C dictionary’s variadic initializer and drop subsequent fields. Added fixture coverage for these cases.
- Traced historical selector gates, provider availability and both exports through the shared snapshot. Absent hardware, unavailable readings and diagnostic detail retain their individual meanings. Tested fixtures and live providers on the modern host. Historical binaries and selectors require the target runtime checks described below.

## Build and regression results

| Profile | SDK baseline | Build target and architectures | Evidence |
| --- | --- | --- | --- |
| modern | macOS 27.2 locally | 12.0, arm64/x86_64 | Local and hosted verification, 16 local XCTest cases, Liquid Glass and summary smoke test on macOS 27.2.1 |
| big-sur | Xcode 26.6 / SDK 26.5 hosted | 11.0, arm64/x86_64 | Hosted tests on both runner architectures, Universal ZIP and signature verified |
| legacy-intel | Xcode 16.4 / SDK 15.5 hosted | 10.13, x86_64 | Hosted build, tests and packaging |
| legacy-intel-local | macOS 27.2 locally | 12.0, x86_64 | Local helper build, tests and packaging |
| legacy-lion | 10.13 historical | 10.7, x86_64 | Local build, x86_64 tests through Rosetta, archive verification |
| legacy-snow-leopard | 10.13 historical | 10.6, i386/x86_64 | Local build, x86_64 tests through Rosetta, i386 link verification |
| legacy-leopard | 10.5 | 10.5, ppc/ppc64/i386/x86_64 | Local build, x86_64 tests and app launch through Rosetta on macOS 27.2.1 |
| legacy-tiger | 10.4u | 10.4 ppc / 10.4.4 i386 | Local build, startup and arithmetic links, archive verification |
| legacy-panther | 10.3.9 | 10.3.9, ppc | Local build, startup and arithmetic links, archive verification |
| legacy-jaguar | 10.2.8 | 10.2.8, ppc | Local build, startup and arithmetic links, archive verification |
| legacy-puma | 10.1.5 | 10.1.5, ppc | Local build, startup and arithmetic links, archive verification |
| legacy-cheetah | Reconstructed 4Q12 | 10.0.4, ppc | Local build, startup and arithmetic links, archive verification |

Original Darwin XTools ld again failed the Tiger synthetic regression at `sectionForNum(3)`. The patched linker resolved the generated branch to the expected `_exit` stub. The historical PPC verification audited the generic instruction set. A fresh Cheetah sysroot reconstruction from the original media matched the production tree in a checksum-based dry comparison of regular files, link targets and directory structure. Direct byte comparisons also matched `crt1.o`, `libSystem.B.dylib` and `SystemVersion.plist`. For historical Mach-O files without a minimum version load command, target evidence comes from flags, startup objects, Mach-O format and link inputs. The table records build baselines. [Historical SDKs and tools](../compatibility/historical-toolchains.md)

The local Modern release showed native Liquid Glass in dark appearance, displayed the host model, Apple M5 Pro, 24 GB and macOS 27.2.1, and copied the 0.4.4 build 15 system summary after refresh.

### Hosted CI

[Modern](https://github.com/Rarmash/MacInfo/actions/runs/48693457076) · [Big Sur](https://github.com/Rarmash/MacInfo/actions/runs/48693457489) · [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48693457067)

Modern and Legacy Intel ran on push. Big Sur ran by manual dispatch, with build, test and verifier reports for ARM64 and Intel and packaging on the ARM64 runner. The three downloaded archive SHA-256 files matched their ZIPs.

For future CI work, keep push and pull request checks for paths shared with the hosted profiles, including provider, model and build-script changes. Evaluate making Big Sur a matching shared-change check. At version tags, collect all three hosted results with the local historical regression before tagging. Use version/profile/architecture in archive names and archive the SHA-256, source commit, host OS, SDK and tool revisions alongside separate build/test and runtime reports. Keep historical toolchains and SDKs off hosted caches and artifacts.

### Archives

| Archive or profile | Bytes | SHA-256 |
| --- | ---: | --- |
| `MacInfo-0.4.4-legacy-cheetah-ppc.zip` (local) | 57593 | `1ad37984cad852ffbaff8b5443d1a53c5d8195e67108f74756bb3e32c5c50c8c` |
| `MacInfo-0.4.4-legacy-intel-local-x86_64.zip` (local) | 147096 | `cd2c7a4eae611faaa27db0936cbf475c0b25baa9429397da66ea744164166ded` |
| `MacInfo-0.4.4-legacy-jaguar-ppc.zip` (local) | 57179 | `084cb5a7c45f9fce4a6652bbdfd4d262dc97ac6a72d05955925a753eac99ae58` |
| `MacInfo-0.4.4-legacy-leopard-universal.zip` (local) | 127623 | `262c8eb31bd444a9e6d0a912905cb0d0ee191a48971712e0a15445cbd446ee36` |
| `MacInfo-0.4.4-legacy-lion-x86_64.zip` (local) | 212761 | `5149cd1eed5a2e1eefa4737cecb40fdf2f5181bec7da2ed6335a017cc85f61e3` |
| `MacInfo-0.4.4-legacy-panther-ppc.zip` (local) | 56720 | `1aeb35580b00867d55b7ea3d136fb69085c400c04b43dd5a15f732b21d585789` |
| `MacInfo-0.4.4-legacy-puma-ppc.zip` (local) | 55139 | `5107110150233e7762c018e3b1f6265f8a26ceaa7f362a4e9463fdf0333082a1` |
| `MacInfo-0.4.4-legacy-snow-leopard-universal.zip` (local) | 97064 | `ee30d8183e724be41f995026692e4bc4bff505d1291b3eedbb0dd6ae045aa33a` |
| `MacInfo-0.4.4-legacy-tiger-universal.zip` (local) | 79283 | `562553f1969c6561738c7e723b5e21c2c7351423565a7a488b64a4120e681565` |
| `MacInfo-0.4.4-modern-universal.zip` (local) | 467011 | `b4f394f94ba18bc528c0b95f400d3a1041ca9cbcf6811de2349f02e991b73c24` |
| `MacInfo-0.4.4-legacy-intel-x86_64.zip` (CI) | 139263 | `36fe98ec4e87d326b65841cbe654b2429f099329db37d87d9075966d188b0d33` |
| `MacInfo-0.4.4-modern-universal.zip` (CI) | 462568 | `9f8565f46ef0e09d15bb810d2c6a1cc764dfccec3275c4116dfce9f2e2c774e7` |
| `MacInfo-0.4.4-big-sur-universal.zip` (CI) | 796194 | `c104af0194896d31431be8127dc772aff5b15aedd364c52fb140cd385e2b16bf` |

## Distribution and Classic Mac OS research

The current profile set preserves API coverage and gives comparable artifacts for later runtime trials. Test Big Sur against Modern first, then compare the four-slice Leopard package and the smaller PPC archives on their target systems. Duplicate architecture slices with different minimum OS versions cannot select themselves by OS version. [Distribution research](../compatibility/distribution-research.md) · [Functional matrix](../compatibility/functionality.md)

Classic Mac OS research proposes a third implementation using C, Toolbox and QuickDraw with Retro68 as the first toolchain candidate, pinned before validation. Treat 68k CODE resources and PowerPC CFM/PEF as independent build products. Keep native installation and license evidence for interfaces, packaging tools and emulator media. [Architecture and proposed subphases](../compatibility/classic-architecture.md)

## Cheetah VM evidence

QEMU 11.1.1 booted the owner-provided retail 4K78 installer using
`mac99,via=cuda`, a G4 CPU, 384 MiB of RAM and no network device.
The installer accepted an Apple Partition Map/HFS+ volume on a sparse
6 GiB qcow2 disk. After installation, the VM booted from the disk,
finished setup with a local test account and reached Finder. The CUDA
diagnostics and the first-boot HFS check message did not prevent that
boot. The original Combo Update disk image mounted in Disk Copy and
its Apple installer reached the license screen. The exact product
archive and executable were hashed before preparing the read-only
transfer medium. These observations cover installation and startup of
the base OS. The installation session was interrupted before the updater wrote the
target disk. On cold boot, loginwindow rejected the test account and
reported “No entry for user 0”. A retry with an emulated NIC whose link
was down and which had no network backend behaved the same. Single-user
mode confirmed the installed build was still 4K78 and had no
`/usr/sbin/installer` for a command-line retry.

On 4K78, both original command-line probes exited 66 because dyld saw
two definitions of `_mach_init_routine`. The original startup object
declares common symbols and both the retail and 4Q12 libSystem supply
them. The Cheetah link now uses `-commons use_dylibs` with its existing
flat namespace. The verifier rejects executable definitions of the two
startup globals. Both rebuilt startup and arithmetic probes exited 0
on 4K78 in single-user mode. The shared AppKit runner reached the
display provider and reported “No display interlock” in that mode.
The Finder launch, application UI and provider checks on an installed
4Q12 system remain pending.
