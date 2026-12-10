# Phase 4.3 · Puma and Cheetah

MacInfo 0.4.3 (build 14) has an intermediate Puma product. The Cheetah
product and the final tag are pending.

## Puma toolchain

The owner-provided `xcode_tools_1.5_cd.dmg.bin` was found in Downloads.
The MacBinary data fork was decoded into an isolated folder and the disk
was mounted read-only. Package BOMs were saved and the SDK, Apple GCC
2.95.2 and DeveloperTools payloads were extracted locally. The SDK
is `MacOSX10.1.5.sdk` from Xcode 1.5 (7K571). Its original
`usr/lib/crt1.o` is PowerPC. The extracted GCC 2.95.2 Objective-C
backend is PowerPC and was inventoried without execution. The installer
was not run. The standalone Xcode Legacy Tools image was absent and
is redundant for these initial Puma probes.

The profile uses ARM64-hosted GCC for Darwin 16.1 and the Phase 4.1
patched Darwin XTools linker. The GCC driver selects the local compiler
backends through a separate prefix, avoiding fixincludes copied from
newer SDKs. The historical Core Foundation umbrella attempts to include
C99 library headers that the provided SDK lacks when `__STDC_VERSION__`
advertises C99. Puma hides that macro from the headers while retaining
the GNU C99 parser. It uses `-mlong-double-64`, static arithmetic and
register-save helpers and the original startup.

C, startup with arguments, arithmetic and AppKit/ABI probes linked
against 10.1.5. The AppKit probe covers MRC, Foundation, Core Foundation,
IOKit battery calls, Core Graphics, variadic arguments and structure
return. The original OpenGL stub exports CGL, but the SDK omits its
libGL and libGLU link inputs. Both ordinary linkage and a separate
`-no_implicit_dylibs` link failed at libGLU. The product reports the
renderer inventory as unavailable. No runtime substitutions were made.

The Debug and Release Mach-O outputs are thin 32-bit big-endian generic
PowerPC with fragile Objective-C metadata, MRC and `LC_UNIXTHREAD`.
The verifier rejects AltiVec, upgraded condition register instructions,
new loader commands, weak dylib loads and later runtime aliases. There
is no minimum-version load command. The target is recorded in the
compiler and linker flags, bundle metadata and link map. The tests
confirm static link properties, and execution on a Puma machine remains
pending. The unsigned ZIP round trip checks LICENSE, contents,
permissions and SHA-256.

## Shared AppKit and providers

The existing AppKit interface retains the seven sections, resize,
Refresh, Copy Value, About and both summaries. The Puma provider lists
active displays and uses the SDK's main-display ordering. It preserves
whole-media and mounted-volume separation. It reads release information
from SystemVersion.plist and uses the public IOKit master port and
`IOPMCopyBatteryInfo` for charge and charging. Missing or failed battery
inventory remains visible. Cube and PowerBook G3 identifiers supplement
the existing G3, G4 and iBook families. [Cube catalogue](https://everymac.com/ultimate-mac-lookup/?identify=PowerMac5%2C1) · [Apple PowerBook developer note](https://leopard-adc.pepas.com/documentation/Hardware/Developer_Notes/Macintosh_CPUs-G3/PowerBook/PowerBook.pdf#page=99)

## Cheetah inputs needed

No 10.0.x SDK or original system was available locally. For the proposed
10.0.4 baseline, provide a read-only image of the March 2001 **Mac OS X
Developer Tools CD** (catalogued as 691-2963-A) or the **May 2001
Developer Tools CD** (Developer Tools 10.0.1), plus a legally obtained
Mac OS X **10.0.4** system tree or original 10.0 installation media and
Apple's 10.0.4 update to obtain that tree. If available, provide the
10.0.4 build number from SystemVersion.plist. Historical catalogues
identify 4Q12. The system tree is needed for the original libSystem,
dyld and frameworks. The tools supply matching headers, startup and
historical compiler inputs. A local reconstruction from those inputs
would be documented as such. [Apple launch announcement](https://www.apple.com/newsroom/2001/03/21Mac-OS-X-Hits-Stores-This-Weekend/) · [March disc inventory](https://www.applepc.org/part-number-reference/macintosh-system-software/) · [May Developer Tools description](https://preserve.mactech.com/articles/mactech/Vol.17/17.08/Aug01ADCDirect/index.html) · [Version catalogue](https://magnusviri.com/macos-info)

## Classic Mac OS research

Retro68 can provide a GCC cross-toolchain for classic 68K and PowerPC.
A future proof would validate 68000 separately from 68020 and later
instruction targets, and PowerPC CFM/PEF separately from 68K CODE
resources. UI and collection would require classic Toolbox windows,
QuickDraw and Gestalt Manager. Build and packaging would need Rez and
a fork-preserving format for resource forks and Finder metadata. MPW
and Universal Interfaces have their own licensing. Reuse shared reading
states and summary semantics without depending on Cocoa objects, Mach
or IOKit in a classic implementation. [Retro68](https://github.com/autc04/Retro68)

For offline inspection, place the owner-provided media in
`~/Downloads/MacInfo-toolchains/` and identify which image is the developer
disc and which contains the system. The combo update is catalogued as
`Mac_OS_X_10.0.4_UpdateCom.dmg.bin` (20,295,936 bytes). An update package
requires the original system as its base. The original Apple download
could not be verified as reachable. Open Darwin source can support the
loader audit, with the original 10.0.x framework binaries needed for the
Cocoa import and ABI audit. [10.0.x update catalogue](https://theapplewiki.com/wiki/Firmware/Mac/10.0.x) · [Apple dyld source](https://github.com/apple-oss-distributions/dyld)

## Archive and local regressions

The Puma archive was built from clean commit `bec5fa0`.
`MacInfo-0.4.3-legacy-puma-ppc.zip` SHA-256 is
`e75cafc3549dbd635c135f7ec5aaaa90c559c3d158ce74b9b176b013f7f46269`.
The link map records the scalar PPC register-save objects and static
`_fixunsdfdi`, `_floatundidf` and `_udivdi3` archive members. Their
imports were resolved against the original SDK; the app has no GCC
dylib dependency.

Modern built and passed 16 local XCTest cases. Legacy Intel Local,
Lion, and Snow Leopard built and ran x86_64 tests locally. Leopard
rebuilds with all four slices and its x86_64 app and tests ran through
Rosetta on macOS 27.2.1. Tiger, Panther and Jaguar rebuilt and their
PowerPC test executables passed static verification. The Tiger
multiple-stub probe again resolved the expected `_exit` stub.

Hosted regressions passed on Modern ARM64, Big Sur ARM64 and Intel,
and Legacy Intel. The Modern and Big Sur archives passed SHA-256 and
signature verification after download. The historical builds ran
locally. [Modern](https://github.com/Rarmash/MacInfo/actions/runs/48668925587) ·
[Big Sur](https://github.com/Rarmash/MacInfo/actions/runs/48668924880) ·
[Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48669296225)
