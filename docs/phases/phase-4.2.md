# Phase 4.2 · Panther and Jaguar

MacInfo 0.4.2 (build 13) adds two standalone PowerPC profiles using the shared
MRC Objective-C/AppKit app.

| Profile | SDK and original startup | Product deployment flag | Runtime |
| --- | --- | --- | --- |
| `legacy-panther` | 10.3.9, `usr/lib/crt1.o` | 10.3.9 | Untested |
| `legacy-jaguar` | 10.2.8, `usr/lib/crt1.o` | 10.2.8 | Untested |

## Toolchain and evidence

Mounted the owner-supplied Xcode 2.5 (8M2558) disk image read-only. Listed the
package BOMs and unpacked the two SDK packages, GCC 3.3, GCC 4.0 and
DeveloperToolsCLI payloads into separate local directories, preserving symlinks.
Both startup objects are PowerPC. The extracted Apple compiler backends,
assembler and linker provide historical references. The CLI assembler and
linker use i386/PowerPC host slices. No installer ran.

The product uses the existing native ARM64 GCC for Darwin 16.1 and Darwin XTools
with the Phase 4.1 linker patch. GCC reports `powerpc-apple-darwin9`.
The profile uses older deployment flags, startup objects and SDKs with that
frontend, so there is no separate Darwin 6 or 7 GCC bootstrap. The application uses generic 32-bit big-endian
PPC, classic `mtcrf` encoding, no AltiVec, fragile Objective-C and MRC.
`-mlong-double-64` fixes the long double width to eight bytes for these profiles.
The existing static `libgcc` and register-save archives resolve arithmetic and ABI
helpers. The products have no GCC dylib, ARC helpers, `__cxa_atexit`, modern
long-double aliases, minimum-version load command or UUID. The loader entry is
`LC_UNIXTHREAD`. The 10.3.9 crt uses historical long-branch relocations.

Trivial C linked at the 10.3 and 10.2 flags. Those links establish only that the
tools accept the flags. The working SDK binaries establish the symbol baseline at
10.3.9 and 10.2.8. Earlier point releases lack independently verified library,
AppKit selector and dyld evidence, so the profiles use the corresponding SDK
point releases as conservative product targets.

The startup and arithmetic probes linked on both profiles. The startup probe
uses explicit `atexit` registration because the compiler-generated
`__cxa_atexit` reference is unavailable in both SDKs. A minimal AppKit bundle
linked on each profile with Objective-C dispatch and ownership, Foundation,
Core Foundation, Core Graphics, IOKit, IOPowerSources and CGL. Its code also
exercises variadic arguments and structure return. See the [AppKit probe commands](../../experiments/panther-jaguar/README.md). The values and runtime
behavior of these PowerPC probes await execution. The original Tiger synthetic
multiple-stub regression still linked and resolved the expected stub.

## App behavior

The seven sections and both exports share the existing AppKit implementation.
Jaguar uses the older single-row selection API and omits unavailable scroll-view
and table styling options. Both profiles use native split views and text-only
toolbars. The Storage section lists whole IOKit media separately from mounted
volumes and leaves physical-device classification unavailable. It reports HFS
family when the mount type cannot distinguish HFS from HFS+. Swap usage,
battery health and cycle count are unavailable through the selected historical
interfaces. CGL reports renderers, and the historical Core Graphics path uses
display units. The small Macintosh catalogue adds verified family identifiers
without guessing configurations. [Power Mac G4](https://everymac.com/systems/by-identifier/all-powermac-g4-model-identifiers.html) · [PowerBook G4](https://everymac.com/systems/by-identifier/all-powerbook-g4-model-identifiers.html) · [eMac](https://everymac.com/systems/by-identifier/all-emac-model-identifiers.html)

Both products and standalone tests were built and inspected. Each release archive
was extracted, checked against its SHA-256, and checked for LICENSE, executable
permissions and bundle contents. The archives are unsigned. The Jaguar binary
has not been tried on Panther or later systems. Test the two profiles on genuine
or separately approved PowerPC installations, including startup, refresh,
navigation, exports and live provider values.

## Local regression checks and archives

Modern Release and its 16 XCTest cases passed. Legacy Intel Local, Lion,
and Snow Leopard built and ran their x86_64 tests locally. Leopard and
Tiger produced their existing architecture sets. Leopard's x86_64
standalone tests and app ran through Rosetta on macOS 27.2.1. The
Panther and Jaguar Debug and Release builds and their standalone probes
passed static verification.

| Archive from `c7234a0` | SHA-256 |
| --- | --- |
| `MacInfo-0.4.2-legacy-panther-ppc.zip` | `cd9478e3b3a5455ed24b70027625157a87c9f797f345b9dc4b86e4cd76fe0ca7` |
| `MacInfo-0.4.2-legacy-jaguar-ppc.zip` | `f4cba1b69a25802d8d65d7c8b8c0b34cdef8e585d10f096141b9d397cb871062` |

## Puma and Cheetah

Apple documents the 10.1.5 SDK and GCC 2.95.2 in the Xcode Legacy Tools package.
The original March 2001 Mac OS X Developer Tools CD contains Project Builder 1.0.
The updated Developer Tools CD accompanied the 10.1 release. For these systems,
inventory startup, libSystem, fragile Objective-C, AppKit, Foundation and IOKit
from the actual distribution. Check early Mach-O formats and weak-link behavior
with the matching dyld and GCC before choosing a supported baseline. No Puma or
Cheetah archive was downloaded. [Apple cross-development guide](https://leopard-adc.pepas.com/documentation/DeveloperTools/Conceptual/cross_development/cross_development.pdf) · [Apple 10.1 announcement](https://www.apple.com/newsroom/2001/09/25First-Major-Upgrade-to-Mac-OS-X-Hits-Stores-This-Weekend/) · [WWDC Developer Tools history](https://nonstrict.eu/wwdcindex/wwdc2002/900/)

## Hosted regression

Modern ARM64, Big Sur ARM64 and Intel, and Legacy Intel passed.
The downloaded Modern and Big Sur regressions also passed checksum,
signature, architecture and deployment verification after extraction.
The historical products were built separately on the local cross-toolchain.
[Modern](https://github.com/Rarmash/MacInfo/actions/runs/48640646997) ·
[Big Sur](https://github.com/Rarmash/MacInfo/actions/runs/48640647710) ·
[Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/48640647013)
