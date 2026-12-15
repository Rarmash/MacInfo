# Phase 5.3 · Classic Consolidation & Fat Application

MacInfo 0.5.3 (build 19) keeps the shared C/Toolbox implementation, seven sections, and both summaries. The separate `classic-68k` and `classic-ppc` profiles remain available.

## Build and verification

`classic-fat` builds both normal profiles in the selected configuration from one checkout and checks the Classic input hashes before and after the component builds. It records the Git revision, source and artifact hashes. Each component keeps its compiler, converter and Rez provenance. The packaging preflight requires equal version resources and identical payloads, attributes and names for every shared type/ID.

| Location | Origin and verification |
| --- | --- |
| Data fork | Exact PowerPC PEF from Retro68 MakePEF. The PEF loader points to section 1, offset 396 in Release. The verifier checks the transition vector and dumps the imports, all from InterfaceLib. The XCOFF instructions passed the generic PowerPC/601 audit with AltiVec disabled. |
| `CODE` 0/1 | Exact Elf2Mac resources from the 68k intermediate. The standalone verifier checks LoadSeg, the A5 jump table and entry trampoline. The instruction audit inspects linked relocator and arithmetic code and compares 68000 and 68040 decode to detect later instructions and FPU use. |
| `cfrg` 0 | Rez metadata from the PPC component. One `pwpc` application member names MacInfo and selects the complete data fork from offset zero. The PEF loader supplies the entry. |
| Shared resources | The same Toolbox source supplies the window, menus, About dialog, BNDL/FREF, monochrome and color icons and version. The Retro68 SIZE resource is shared and declares 1 MiB minimum and preferred. |
| Finder and transport | APPL/McIn in the MacBinary and HFS catalog. The ZIP MacBinary sets the bundle flag; its header CRC is recalculated. |

Retro68 Rez reads both component resource maps and serializes the union. The verifier parses the result and compares every named or unnamed resource and the full PEF against the component inputs. It checks bounds, length prefixes, type and reference lists, attributes, duplicates and overlapping records. Resource offsets come from the map, including packed payloads at odd byte offsets. The PEF member has the required four-byte alignment. Six negative cases passed for missing CODE, damaged cfrg, bad offset, conflicting resource, version mismatch and corrupt MacBinary CRC.

Apple documents native PPC preference and native 68k CODE for this layout. Traditional CODE requires no CFM-68K. The PPC path requires PowerPC CFM and a suitable InterfaceLib. The merge introduces zero extra imported functions. Intended test targets cover System 7.0/7.0.1, PPC System 7.1.2 and Mac OS 8–9. These are format and API findings. [Apple, Fat Applications](https://dev.os9.ca/techpubs/mac/runtimehtml/RTArch-87.html)

## Release artifacts

All quantities below are bytes. HFS round trips through hfsutils reproduced both forks and APPL/McIn for all profiles. Independent Release build directories produced byte-identical ZIPs with the same host toolchains and ZIP tooling. Raw Rez MacBinary headers and HFS images have creation timestamps. Packaging normalizes the ZIP MacBinary header and ZIP entries. Each ZIP contains MacBinary, SHA-256, MIT License and transfer instructions. HFS images are separate test artifacts.

| Profile | CODE 0 / 1 | PEF and data fork | Resource fork | Raw MacBinary | HFS | ZIP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| classic-68k | 24 / 17,138 | 0 | 19,233 | 19,456 | 819,200 | 11,725 |
| classic-ppc | — | 32,190 | 2,139 | 34,560 | 819,200 | 16,768 |
| classic-fat | 24 / 17,138 | 32,190 | 19,341 | 51,840 | 819,200 | 25,814 |

Fat saves 2,176 bytes in MacBinary and 2,679 bytes in ZIP compared with both thin artifacts. Use Fat for general distribution after both historical launch paths pass. Keep thin variants for diagnostics and systems with limited storage. Packaging redistributes project-owned resources and compiled programs using the existing Retro68 runtime and Multiversal interfaces. The MIT grant covers MacInfo source and project-owned resources. The toolchains, Apple SDKs, ROMs and system images stay local. The pinned toolchain review records the GCC Runtime Library Exception, host tool terms, Multiversal terms and import-library provenance. See [the toolchain licensing audit](phase-5.0.md#toolchain-and-probes) and [distribution research](../compatibility/distribution-research.md).

## Memory and API audit

| Release measurement | 68k | PPC | Fat |
| --- | ---: | ---: | --- |
| Code container | CODE 1, 17,138 B | PEF code section, 28,672 B | Selected by guest |
| Initialized data | ELF .data, 2,444 B | PEF data section, 1,040 B | Selected by guest |
| BSS / zero-fill | ELF .bss, 16,104 B | PEF data zero-fill, 16,112 B | Selected by guest |
| Static snapshot, included above | 15,116 B | 15,116 B | One instance per process |
| Preferred / minimum SIZE | 1 MiB / 1 MiB | 1 MiB / 1 MiB | 1 MiB / 1 MiB |
| Stack frames (main / collect / summary) | 378 / 488 / 108 B | 448 / 528 / 208 B | Selected by guest |
| Application heap and List Manager peak | Guest measurement pending | Guest measurement pending | Measure both selections |
| Summary allocation | Generated text byte count + one byte | Same | Same |

Stack frame sizes come from GCC 16.1 `-fstack-usage` with the Release flags; total stack high-water includes startup, nested calls and Toolbox frames and remains unmeasured.

Snapshot rows hold inline fixed-capacity values and static label pointers. Refresh reuses the same snapshot and replaces the detail rows. The list records are owned by List Manager and disposed on partial initialization failure and normal exit. The app dereferences list handles transiently and retains zero interior pointers across Toolbox calls that can relocate handles. The report's Ptr lives from successful NewPtr through synchronous PutScrap to DisposePtr. The old scrap remains intact if NewPtr fails because this path never calls ZeroScrap. Once ZeroScrap succeeds, a PutScrap error can leave the scrap empty. Historical Toolbox allocation and scrap failure injection remain runtime cases. The About dialog is disposed after use, and window disposal follows list disposal. Process teardown releases the remaining menu/resource state.

Window, Menu, Control, List and Resource managers, basic QuickDraw, Scrap Manager and the cooperative event loop predate System 7, with specific calls requiring different ROMs or System releases. System 7 supplies the baseline for the unguarded collection/event path. Optional Gestalt selectors can fail independently. Color device enumeration follows the QuickDraw version probe, with monochrome geometry read from the screen bitmap. HFS volume queries are part of the current storage provider. PPC imports InterfaceLib while 68k uses Toolbox traps, startup relocation and compiler integer helpers. The model separately reports hardware and compiled process ISA. The 68000 audit supports the instruction target. Actual 24-bit addressing behavior, application heap stability and PowerPC InterfaceLib symbol availability on 7.1.2 remain open. See [Classic architecture](../compatibility/classic-architecture.md).

## Historical runtime protocol

Use the HFS images with the identified OS, ROM/model, RAM and emulator version recorded. Confirm Finder type, bundle icon and launch. Use a debugger or an execution trace to show the 68k entry trampoline on Plus and Quadra and the native PEF transition vector on PPC. Also run the thin 68k artifact under PPC emulation as a separate case. Record OS version/build, addressing mode, selected executable, menus and About, seven sections, navigation, resize, Refresh, Copy Value, both TEXT reports, Quit and relaunch. Check values against the guest's hardware and OS configuration. Exercise monochrome and color. Measure FreeMem at entry, after building the window and lists, after each export, after 25 refresh/section-switch cycles and across quit/relaunch. Record both normal and memory pressure cases. Run the separate 512 and 256 KiB test copies with modified SIZE. Both test copies were generated and checked against the Fat build, with SIZE as the sole changed resource. Runtime measurements remain pending. The production Fat build declares 1 MiB. A scrap-preservation probe should prefill TEXT, inject failure at NewPtr, and compare the clipboard bytes.

Start with Plus/68000 on System 7.0 or 7.0.1 with 2–4 MiB at 512 × 342, then Quadra on 8.1, early PPC on 7.1.2 and PPC on Mac OS 9. Provide an authorized offline guest or real hardware, matching licensed ROM and OS if emulated, fork-preserving transfer access and debugger/trace facilities or equivalent instrumentation. No Classic runtime environment was used. Existing Cheetah evidence remains in [Phase 4.4](phase-4.4.md).

## Early Macintosh research

- **6.0 — System 6.** Start with 6.0.8, then exercise earlier 6.x with and without MultiFinder. Gestalt arrived in 6.0.4. Detect its trap and probe selectors individually. Where available, SysEnvirons supplies a smaller capability record. Use a trap-tested WaitNextEvent path and a GetNextEvent/SystemTask loop on configurations that need it. Account for pre-System 7 Plus/SE trap-table aliasing. [Apple Trap Manager](https://dev.os9.ca/techpubs/mac/pdf/Operating_System_Utilities/Trap_Manager.pdf) · [Apple event processing](https://macrewind.com/techpubs/mac-toolbox/processing-events/)
- **6.1 — System Software 5, System 4 and System 3.** Validate Basic QuickDraw and Window/Menu/Control Manager entry points against each supported ROM/System pair. Treat List Manager and SysEnvirons as conditional. Select original File Manager volume calls for MFS and capability-gate hierarchical HFS calls. Test Finder and MultiFinder separately. [Apple OV02 compatibility notes](https://leopard-adc.pepas.com/technotes/ov/ov_02.html) · [Apple File Manager](https://developer.apple.com/library/archive/documentation/mac/pdf/Files/File_Manager.pdf)
- **6.2 — Systems 1–2.** Start with a synthetic 68000 startup probe on original 64 KiB ROM and repeat on a 128 KiB ROM machine. Validate Segment Manager LoadSeg, A5-world startup, Retro68 relocator traps and 24-bit pointer semantics before adopting the current startup. Keep near CODE segments within the existing verifier's 32 KiB limit. Early Finder may handle the application heap differently from MultiFinder/Process Manager SIZE partitioning. Verify actual heap and stack boundaries on each OS/ROM pair. Use native compact QuickDraw drawing, a short bounded snapshot and small streamed exports if space permits.
- **6.3 — Consolidation.** Record baseline API, per-machine memory and runtime evidence. Keep one C source tree with small era-specific providers and UI adapters.

### Planning envelope

These are hypothetical KiB allocations, rounded upward to cover 512 × 342 × 1-bit QuickDraw at 64 bytes per row (21,888 bytes). System and Finder estimates include their heap and vary by system version, disk buffers, accessories and active Finder. Code, data/resources, stack and heap are application allocations. Reserve allows for fragmentation and system overhead. The 128K column assumes a compact probe and UI, with a much smaller snapshot. The current 1 MiB partition requires different launch conditions.

| KiB | Macintosh 128K | Macintosh 512K | Macintosh Plus, 1 MiB |
| --- | ---: | ---: | ---: |
| Framebuffer | 22 | 22 | 22 |
| System/Finder and their heap | 56 | 128 | 224 |
| Code | 10 | 18 | 18 |
| Static data and loaded resources | 8 | 24 | 24 |
| Application stack | 4 | 12 | 16 |
| Application heap and UI | 16 | 64 | 128 |
| Reserve and headroom | 12 | 244 | 612 |
| Physical RAM | 128 | 512 | 1024 |

The current 68k code plus BSS already exceeds the 128K scenario's entire code/data allowance. The budget gives the compact approach a testable ceiling. Validate actual application-zone capacity before promising support. Phase 5.3 adds no System 1–6 product profile.


## Regression evidence

Both Classic profiles passed their shared host model assertions, target probes and instruction audits. Fat passed the six negative tests in Debug and Release. Local modern Release and 16 XCTest cases passed on Apple Silicon macOS 27.2.1. The eight historical OS X targets rebuilt and linked their tests. Lion, Snow Leopard, the Leopard x86_64 slice and Legacy Intel Local ran the local test program. The Tiger multiple-stub fixture reproduced the original `sectionForNum(3)` failure. The patched linker generated a reference matching the `_exit` stub at `0x1f10`. The SwiftUI, Objective-C/AppKit and historical startup source trees use their existing implementations. The shared version is 0.5.3 (19).

Hosted builds cover modern, both Big Sur jobs and Legacy Intel. [Modern](https://github.com/Rarmash/MacInfo/actions/runs/49480041747) · [Big Sur](https://github.com/Rarmash/MacInfo/actions/runs/49480041189) · [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/49480041602)
