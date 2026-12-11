# Phase 5.0 · Classic PowerPC Foundation

MacInfo 0.5.0 (build 16) adds a native C/Toolbox executable for Classic PowerPC. The build is verified. Mac OS 8.0 is the provisional API baseline, and launch, Finder behavior and Toolbox functionality on Mac OS 8.x–9.x await historical testing.

## Toolchain and probes

Built Retro68 at `64893d42abe4d4b0ea0285786616a12d38d62843`, including Multiversal Interfaces at `c834df79f5c1174b52b9133f1d88a57bcd6ff299`, on ARM64. The host used Apple Clang, CMake 4.4.3, make, Ruby, flex, GMP 6.3.0, local MPFR 4.2.2 and MPC 1.3.1, Boost 1.92, Bison 3.8.2 and Texinfo 7.3. Run `build-toolchain.bash --no-68k --no-carbon --multiversal` from an isolated build directory. Make Bison and Texinfo available on the command-local PATH and supply the existing MPFR/MPC include and library directories with CPATH and LIBRARY_PATH. The build uses its bundled hfsutils. Neither the existing Darwin PowerPC cross-tools nor the global Xcode selection changed. [Pinned Retro68 source](https://github.com/autc04/Retro68/tree/64893d42abe4d4b0ea0285786616a12d38d62843)

Native GCC 16.1 targets `powerpc-apple-macos`. The actual Classic PPC pipeline is XCOFF to MakePEF to Rez. Retro68 also builds Elf2Mac, used by its 68k path. Rez and LaunchAPPL are native ARM64 executables. LaunchAPPL was built but no historical execution backend was used. The Rez unit suite passed. Six project probes cover C entry, Toolbox initialization, Gestalt, a window, menus and cooperative events, and a Rez marker. All six link and package with an APPL and a PowerPC cfrg. Probe metadata uses the placeholder creator; the product uses `McIn`. No match was found in the common creator-code list and public exact-code search. This is a local project identifier, with no registry claim. [Common creator-code list](https://livecode.byu.edu/helps/file-creatorcodes.php)

## Product and baseline

The C snapshot owns fixed-size records and feeds the List Manager views and both Scrap Manager summaries. Native Toolbox manages the window, grow box, scroll bar, menus and About dialog. Tab and arrow keys move between sections and readings. The event loop sleeps in WaitNextEvent. The archive contains monochrome and indexed-colour icons derived from MacInfo’s existing icon. Retro68 emits a 1 MiB minimum and preferred partition in SIZE, used as the current conservative setting pending heap measurements.

| Section | Verified build path | Boundaries |
| --- | --- | --- |
| Overview | Gestalt version, machine ID, selected Macintosh family IDs, hardware and process architecture | Shared NewWorld ID gives a family only |
| Processor | Native CPU Gestalt IDs, including 601, 603, 604, G3 and G4 families | Unknown IDs stay visible. Clock and upgrade-card details are unavailable |
| Memory | Physical and logical RAM, VM attributes and application FreeMem | System-wide free RAM and partition capacity are unavailable |
| Graphics | Capability visibility and Metal as inapplicable | No physical GPU identity, VRAM or accelerator inventory |
| Storage | PBHGetVInfoSync mounted volumes, checked 64-bit total and free arithmetic | Legacy allocation fields provide the OS-reported view. Exact extended HFS+ parameters and physical disks are unavailable |
| Displays | QuickDraw active screen devices, logical bounds and pixel depth | A GDevice describes a display device. No EDID or physical adapter correlation |
| Power | Reports Gestalt Power Manager attributes | No battery inventory, charge or AC state |

Multiversal supplies the baseline Toolbox managers, Gestalt and traditional Scrap calls. The PEF audit lists the resolved symbols and verifies the main transition vector. This build imports only InterfaceLib. It imports no DisplayLib, AppearanceLib, NavigationLib, PowerMgrLib or CarbonLib. Storage uses PBHGetVInfoSync because the extended volume call is absent from the selected Multiversal headers. Power Manager battery declarations are missing from the generated headers. No speculative imports were introduced. Some later SDK headers separately describe Carbon availability and cannot establish the exact exports of a retail Classic system, so the 8.0 floor remains provisional. Confirm the InterfaceLib imports on an actual 8.0 install. The clipboard uses legacy ZeroScrap/PutScrap and the TEXT flavor with the system’s native bytes. Test this path on 8.x and 9.x independently.

## Verification and archive

Debug and Release built. Host tests cover a zero reading, allocations larger than 4 GiB, overflow, UInt64 decimal formatting without printf, Pascal/MacRoman byte preservation, unavailable selectors, error states, and both summaries. The verifier checks the MacBinary CRC, exact PEF data fork, loader entry and imports, resource map, CFM locator, icons and Finder type/creator. The 800 KiB HFS output was mounted using hfsutils, exported to MacBinary again and passed the same verifier. The distributable ZIP normalizes the MacBinary timestamp and contains MacBinary, SHA-256, MIT License and installation instructions. The HFS image remains a separate local test artifact.

The linked Retro68 runtime code carries the GCC Runtime Library Exception 3.1. GCC and host tools carry their respective GPL terms, while Multiversal interface sources carry an MIT-style license. Upstream describes the included CFM import summaries as symbol-only archives derived from Universal Interfaces 3.4.1. They are local link inputs. The project archive contains only the generated application and project-owned files. [Retro68 licensing](https://github.com/autc04/Retro68/blob/64893d42abe4d4b0ea0285786616a12d38d62843/COPYING.RUNTIME) · [Import-library provenance](https://github.com/autc04/Retro68/blob/64893d42abe4d4b0ea0285786616a12d38d62843/ImportLibraries/README.txt)

## Historical execution

No authorised Mac OS 9 runtime or installer was available for this phase. QEMU/UTM G4 is the first choice for Mac OS 9.1/9.2 with a compatible owner-supplied installer and separate VM permission. SheepShaver is an alternative up to 9.0.4 with the matching owner-supplied ROM. An eligible PowerPC Mac can separately test the Classic environment and a native boot. Mac OS 8.0 still needs an appropriate PowerPC Macintosh or independently verified guest; UTM’s documented 8.1 Quadra profile is 68k. [UTM guest guide](https://docs.getutm.app/guides/classic-macos/) · [SheepShaver supported guests](https://github.com/cebix/macemu)

On the first Mac OS 9 boot, run the probes, then launch the fork-preserving product from Finder. Check the icon, seven sections, both exports, Copy Value, About, keyboard, resize, 640×480, refresh, heap stability, relaunch and quit. Compare selected readings with Apple System Profiler. Record virtual hardware separately. Repeat on 8.x before upgrading the baseline claim. The C snapshot and its tests can serve future 68k work. The 68k executable and CODE resources require their own toolchain and separate approval.

## Archive and regression records

The verified Release PEF is 28,213 bytes, the MacBinary is 30,592 bytes, and the HFS disk image is 819,200 bytes. Two independent Release build directories produced identical ZIP bytes. `MacInfo-0.5.0-classic-ppc.zip` is 14,539 bytes. SHA-256 is `e98d649ee0b9e3e3c37e71ee8ce03d9cfe7c81a11f95a486eaf2c384a9a1019f`.

All eight local historical product profiles rebuilt and linked their applicable tests. Lion and Snow Leopard ran their x86_64 tests locally. Legacy Intel Local ran the model, fixtures and live-provider tests. Modern ran 16 local tests. Modern, both Big Sur jobs and Legacy Intel passed their hosted build, test and verification jobs. [Modern](https://github.com/Rarmash/MacInfo/actions/runs/48874062841) · [Big Sur](https://github.com/Rarmash/MacInfo/actions/runs/48874063522) · [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48874062753)
