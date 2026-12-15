# Classic Mac OS architecture proposal

Keep the language-neutral reading states and report shape. Use C or a
restricted C++ dialect with explicit storage ownership and a thin Toolbox
UI. Provider modules query Gestalt, Toolbox, Volume Manager and applicable
device managers. Adapters guard selector availability per system and carry
unknown/failed states through to the report. The UI uses native Toolbox
windows, menus, controls and QuickDraw. No Cocoa, Mach, IOKit or Swift
runtime is required for this design.

Evaluate Retro68 on native ARM64 with CMake and the documented host
dependencies. Prove the compiler and resource tools in a local scratch
build before adopting them. Classic PPC uses CFM/PEF. Classic 68k uses
CODE resources composed with Rez. Prove 68000 and 68020 separately rather
than assuming the compiler default. Preserve Finder type/creator and both
forks using HFS disk images or a verified MacBinary/AppleDouble round trip.

Try Multiversal Interfaces first and inventory each needed declaration,
trap and import library for the chosen baseline. Using free headers alone
does not establish coverage for all SDKs or PPC import libraries. Apple
Universal Interfaces and MPW distributions retain their own terms. Record
compiler, runtime, header and PEF/Rez licenses separately from MacInfo's
MIT license. [Retro68](https://github.com/autc04/Retro68)

| Phase | Scope |
| --- | --- |
| 5.0 | Classic PowerPC, Mac OS 8–9, CFM/PEF and initial Toolbox UI |
| 5.1 | Motorola 68k on Mac OS 8.0–8.1, CODE resources and compatible instruction target |
| 5.2 | System 7 on 68k and applicable PPC releases, with separate API floors |
| 5.3 | Consolidation of Classic products, resources and runtime evidence |
| 6 | System Software 1–6, including a separate original 68000 baseline |

## Fat application

Apple’s Classic fat structure uses traditional 68k CODE and a native PPC PEF indexed by cfrg. Both components use the same Toolbox sources. The common SIZE partition remains 1 MiB. The [Phase 5.3 audit](../phases/phase-5.3.md) documents the measured static footprint, runtime protocol and early Macintosh memory scenarios.
