# Phase 4.3 · Puma and Cheetah

MacInfo 0.4.3 (build 14) builds for Puma 10.1.5 and Cheetah 10.0.4. Both are PowerPC releases with historical runtime validation pending.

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

## Cheetah reconstruction and loader audit

The local system is constructed from the original 10.0 retail disc (4K78),
March 2001 Developer Tools and the 10.0.4 Combo Update. Original link
inputs, symlinks, PowerPC slices and framework structures are preserved.
The original Cheetah `crt1.o` and dyld are inherited from 4K78. The update
contains `libSystem.B.dylib` with a different payload and the same
50.0.0 current version. Its SystemVersion.plist identifies 10.0.4
(4Q12). The supplied archive is a reconstructed link sysroot.

The MacBinary data fork contained an ADC-compressed DMG with a big-endian
UFS1 partition. The original Combo package's BOM, payload and scripts
were recovered without mounting UFS. Preflight invokes process shutdown
and telnet configuration. Postflight handles Classic/printer metadata
and receipts. Only link inputs and the system version were overlaid.
The history and hashes are in the [reconstruction procedure](../../experiments/cheetah/README.md).

The build uses GCC for Darwin 16.1 and the existing patched XTools,
PowerPC 32-bit big-endian, generic subtype, 64-bit long double and
fragile Objective-C MRC. The Cheetah SDK headers lack C99 stdint.h.
The profile supplies only the integer types it needs from GCC's
target macros. GCC selects historical NSString literals because 4Q12
does not export `__CFConstantStringClassReference`. The modern CF
constant-object layout is therefore excluded.

The shipped dyld and the product were inspected. The product uses
flat namespace, `LC_UNIXTHREAD`, legacy stub and pointer sections,
and strong imports only. Apple documents partial two-level support in
10.0.4 and compatibility problems with two-level hints on 10.0.
Flat namespace is the conservative selection. There is no prebinding
requirement in this build and no modern loader commands.
[Apple prebinding guidance](https://developer.apple.com/library/archive/documentation/Performance/Conceptual/LaunchTime/Articles/Prebinding.html) ·
[Apple compiler tools notes](https://web.mit.edu/darwin/src/modules/cctools/RelNotes/CompilerTools.html)

Minimal C linked with 4K78 at the 10.0 flag. That experiment does not
establish an application baseline for 10.0.0. Startup, arithmetic,
AppKit and ABI probes and the product linked for 4Q12. The Cheetah
product independently links original OpenGL, libGL and libGLU. The
provider uses the SDK's long-width CGL properties and early ATI and
3dfx IDs. The other six sections reuse Puma's paths. Debug and
Release and standalone tests were verified statically. Neither the
probes nor the application were run on Cheetah.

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

## Cheetah completion evidence

A fresh run of the reconstruction script produced a second 4Q12 link
tree. Debug and Release, the startup and arithmetic probes, the AppKit
probe and the archived app passed static checks. The final Cheetah
archive was produced from that reconstructed tree.

| Mach-O link input | Current version |
| --- | --- |
| AppKit | 577.0.0 |
| Foundation | 397.4.0 |
| CoreFoundation | 196.4.0 |
| IOKit | 52.1.0 |
| ApplicationServices | 16.0.0 |
| OpenGL | 1.0.0 |
| libobjc.A | 208.0.0 |
| libSystem.B | 50.0.0 |

| Local unsigned archive | SHA-256 |
| --- | --- |
| `MacInfo-0.4.3-legacy-cheetah-ppc.zip` | `9b2465a8c399ae12da284ebeb4098660c0d1da95b199242682fc7a1601dc3c3b` |
| `MacInfo-0.4.3-legacy-puma-ppc.zip` | `bccdf6876195669eadb61e4b46d8cbc89477203477443413cb05b1a7c03ca610` |

The previous Puma hash above refers to the intermediate build; the table
records the packages rebuilt with the Cheetah changes. Both archive
checks verified LICENSE, executable permissions and byte content after
extraction. Local regressions include the original suite on Modern,
standalone Intel tests on Legacy Intel Local, Lion, Snow Leopard and
Leopard via Rosetta, and static build and test verification for Tiger,
Panther, Jaguar and Puma. The Tiger synthetic stub test also passed.

The rebuilt Leopard x86_64 app showed ARM64 hardware and an x86-64
process through Rosetta. Refresh and the 0.4.3 system summary were
checked in the app. Liquid Glass was inspected in the rebuilt Modern
app on macOS 27.2.1.

Hosted regression passed on [Modern ARM64](https://github.com/Rarmash/MacInfo/actions/runs/48689952428),
[Big Sur ARM64 and Intel](https://github.com/Rarmash/MacInfo/actions/runs/48689953343)
and [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48690366435).
The Modern and Big Sur archives passed SHA-256 and signature checks
after download.
