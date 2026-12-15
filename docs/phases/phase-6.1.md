# Phase 6.1 · System Software 3–5

MacInfo 0.6.1 (build 21) has a **provisional System 3.0 API floor on the 128 KiB ROM generation** for traditional 68000 CODE. The Plus (1 MiB) and 512Ke (512 KiB) are the first guest targets. The PPC CFM baseline remains System 7.1.2. Historical runtime evidence is pending for both the standalone and Fat candidates.

System Software 5.0 pairs System 4.2 with Finder 6.0 and optional MultiFinder 1.0. System Software 5.1 uses System 4.3. Earlier targets are System 4.1, 4.0, 3.2 and 3.0, including compatible System 3.x maintenance distributions. Capture the System file, Finder and optional MultiFinder versions independently. [Early Macintosh chronology](https://www.earlymacintosh.org/index.html)

## Trap and provider audit

- **Trap Manager.** The 128 KiB ROM implements typed trap lookup. The Phase 6.0 adapter selects the OS or Toolbox table, detects the 512-slot Toolbox alias using A86E/AA6E, and compares valid entries against the Toolbox Unimplemented handler. Queries resolve the active tables, including System patches. A package dispatcher and its System resources are independent checks. [Apple Trap Manager](https://dev.os9.ca/techpubs/mac/OSUtilities/OSUtilities-171.html) · [Apple OV02](https://leopard-adc.pepas.com/technotes/ov/ov_02.html) · [System-file architecture](https://preserve.mactech.com/articles/mactech/Vol.03/03.08/SystemFile/index.html)
- **Overview and CPU.** The adapter tests Gestalt and SysEnvirons before use. Apple documents SysEnvirons for supported ROMs from System 4.1. When both APIs are absent, it accepts only a positive new-ROM indicator in ROM85 and a 3.x/4.x BCD System file version in SysVersion. CPUFlag supplies recognized CPU identifiers. ROM85 describes the ROM generation and supplies no exact model, RAM or Finder version. Machine identity and FPU capability remain unavailable when neither provider reports them. A SysEnvirons error remains distinguishable from the trap being absent. Hardware and compiled process ISA are separate fields. [Apple OV02](https://leopard-adc.pepas.com/technotes/ov/ov_02.html) · [Apple hardware documentation](https://vintageapple.org/inside_o/pdf/Inside_Macintosh_Volume_IV_1986.pdf#page=26)
- **Memory.** The early fallback displays MemTop as an address boundary. It reports no installed RAM from that global. A known 68000 has 24-bit addressing. FreeMem reports the application heap. System-wide free RAM and partition capacity remain unavailable.
- **Displays.** Basic QuickDraw reads the screen bounds. An identified monochrome path reports 1 bit. Where the early fallback detects the GDevice trap, it withholds depth unless Gestalt or SysEnvirons confirms Color QuickDraw; only those confirmed paths enumerate devices. The app supplies no inferred GPU or VRAM values.
- **Storage.** A positive FSFCBLen selects the hierarchical File Manager. Otherwise use PBGetVInfoSync (A007). The HFS path uses PBHGetVInfoSync (A207), with the legacy paramErr fallback. Both volume parameter-block offsets are asserted at build time on 68k. The two calls share an OS slot and differ in dispatch flags, so a trap-address lookup cannot tell them apart. FSFCBLen describes the File Manager, and an HFS-capable system can mount MFS volumes. Volume rows report mounted logical volumes and allocation totals. They do not label physical drives or infer a per-volume format. 400 KiB MFS transport can be useful for 64 KiB ROM machines and single-sided drives. Keep the existing 800 KiB HFS image for Plus and 512Ke. [Apple File Manager](https://vintageapple.org/inside_o/pdf/Inside_Macintosh_Volume_IV_1986.pdf#page=107) · [Apple TN405](https://spinsidemacintosh.neocities.org/tn405)
- **Power.** The Power Manager selector is optional. Battery inventory and power-source measurements remain unavailable on the early path.

## UI and event audit

The original QuickDraw, Window, Menu, Control, Dialog, Resource, Scrap and Memory Managers supply the build's native window, menus, controls, About, temporary buffers and TEXT scrap. The existing compact geometry is 488 × 278 on a 512 × 342 screen. Earlier Finder uses SystemTask/GetNextEvent and delays one tick on an empty poll. WaitNextEvent remains available where the trap resolves, including the supported MultiFinder path. No Process Manager or Apple Events calls are needed.

The System 3.0 List Manager package is the documented static baseline. The used operations are LActivate (00), LAddRow (08), LAutoScroll (10), LClick (18), LDelRow (24), LDispose (28), LSetDrawingMode/LDoDraw (2C), LGetSelect (3C), LNew (44), LSetCell (58), LSetSelect (5C), LSize (60) and LUpdate (64). The early path requires the Pack0 dispatcher, PACK 0 and the default LDEF 0 before calling LNew. Resource presence cannot prove an individual selector works on a given System disk. The guest checklist exercises each selector through normal interaction. The code keeps the shared native List Manager path. A missing package returns before lists are created. [Inside Macintosh Volume IV List Manager Package](https://vintageapple.org/inside_o/pdf/Inside_Macintosh_Volume_IV_1986.pdf#page=8) · [Apple selector table](https://macrewind.com/techpubs/mac-more-toolbox/summary-of-the-list-manager/#trap-macros-requiring-routine-selectors)

## Startup audit and local correction

The linked binary retains CODE 0 with the LoadSeg entry and A5 jump table, and a single near CODE 1 with the trampoline, initialized data and relocation records. Startup uses the ROM85 test, typed trap lookups, conditional StripAddress and FlushCodeCache, and explicit 24-bit masking when StripAddress is absent. Inline integer helpers and the entire linked executable range pass the 68000/68040 decode comparison and no-FPU check.

The pinned Retro68 relocator used the OS table to obtain its Unimplemented comparator, despite A89F being a Toolbox trap. It also used the pointer returned by zeroed BSS allocation to compute relocation displacement without checking null. The app-local generated relocator selects the Toolbox comparator and calls ExitToShell before relocation if BSS allocation fails. CMake authenticates the pinned upstream source by SHA-256, applies the two changes at build time and links the local object. The installation and original checkout are untouched. The generated relocator retains Retro68's GPLv3-or-later and GCC Runtime Library Exception 3.1 terms. MacInfo's MIT license is unchanged. [Pinned Retro68 source](https://github.com/autc04/Retro68/blob/64893d42abe4d4b0ea0285786616a12d38d62843/libretro/relocate.c)

System6Probe now exercises the patched startup, original 68000 CODE execution, initialized data/BSS, ROM fallback and package availability. StartupAllocationFailure forces the same relocator's BSS refusal path. The instruction audit verifies the Toolbox-table sentinel, ExitToShell and that the forced refusal binary omits both allocator traps. On a guest, the latter should return to Finder without its main marker. This outcome still needs observation. Existing Entry68000 remains available as the upstream startup control.

## Memory and artifacts

| Release measure | 0.6.0 68k | 0.6.1 68k | 0.6.1 PPC |
| --- | ---: | ---: | ---: |
| CODE 1 / PEF code section | 18,557 B | 18,187 B | 32,768 B |
| Initialized data | 2,580 B | 2,596 B | 1,072 B |
| BSS / data zero-fill | 16,132 B | 16,140 B | 16,144 B |
| Snapshot | 15,116 B | 15,116 B | 15,116 B |
| GCC stack frames, main / collect / summary | 378 / 568 / 108 B | 382 / 488 / 108 B | 464 / 528 / 208 B |

The 68k initialized data is included in CODE 1. The CODE resource, BSS and static stack frames are a partial footprint. The 21,888-byte framebuffer is part of machine memory. Loaded window/icon/menu/dialog/default LDEF resources, both lists and scrollbars, application and system heaps, nested startup/Toolbox frames and fragmentation need runtime measurements. Reports allocate the exact exported size plus one. Report allocation refusal leaves the previous clipboard intact. A later PutScrap failure can still leave it empty.

The 512Ke and Plus have 512 and 1,024 KiB physical RAM respectively. Using the Phase 5.3 planning envelope, reserve 150 and 246 KiB respectively for System/Finder and screen before considering application partitions and additional disk/accessory buffers. This is a hypothesis, not a measured launch budget. On 512Ke start with the 128 or 256 KiB test copy; on Plus compare 256 and 512 KiB with ordinary Finder and under MultiFinder if applicable. These copies alter only SIZE. The production 1 MiB declaration remains pending heap measurements. [Phase 5.3 planning envelope](phase-5.3.md#planning-envelope)

| Profile | Data fork | Resource fork | MacBinary | HFS | ZIP |
| --- | ---: | ---: | ---: | ---: | ---: |
| Classic 68k | 0 | 20,282 | 20,480 | 819,200 | 12,608 |
| Classic PPC | 36,342 | 2,139 | 38,656 | 819,200 | 17,633 |
| Classic Fat | 36,342 | 20,390 | 56,960 | 819,200 | 27,569 |

All sizes are in bytes. Debug and Release pass CODE/PEF/cfrg, CPU, duplicate/resource map, APPL/McIn and MacBinary checks. Fat matches the two standalone components exactly. Its six negative tests passed. HFS decoding preserved both forks and Finder type/creator. Independent Release ZIPs matched byte for byte and validated their inner and outer SHA-256. Host fixtures cover absent providers, SysVersion/CPUFlag/512 KiB MemTop, trap aliasing, missing Pack0 resources, MFS/HFS selection, polling, snapshot consistency and summary allocation failure.

## Guest test order and regression evidence

Provide an authorized offline Mini vMac Plus-compatible configuration or real Macintosh Plus and 512Ke hardware. For emulation supply a lawful matching 128 KiB ROM, 68000/1 MiB and 68000/512 KiB configurations, and bootable local media. Start on Plus with System 6.0.8, then System 4.3, 4.1, 3.2 and 3.0. Add 4.2 and 4.0 where supported by the machine. Run 3.x on 512Ke. Compare Finder and MultiFinder on System Software 5, and test System 7, Mac OS 8.1 and Mac OS 9 if available. [Mini vMac](https://www.gryphel.com/c/minivmac/)

Run Entry68000, System6Probe and StartupAllocationFailure first. Capture screen and machine/system details including Finder version and addressing mode. Launch thin 68k from a fork-preserving HFS image and check clipping, grow box, mouse, keyboard, all seven sections, About, Refresh, Copy Value, both summaries, desk accessories, Quit and relaunch. Record FreeMem before/after list creation and reports, and after 25 refresh/section-switch cycles. Then repeat applicable tests on Fat, including actual architecture selection. No older Mac environment was used in this phase.

Modern passed 16 local XCTest cases. The eight historical OS X targets rebuilt and linked their tests. Lion, Snow Leopard, the Leopard x86_64 slice and Legacy Intel Local ran the local test program. The Tiger multiple-stub fixture reproduced the original link failure and the patched link resolved the expected stub. Existing Cheetah runtime evidence remains in [Phase 4.4](phase-4.4.md). Hosted runs on the implementation commit are [Modern](https://github.com/Rarmash/MacInfo/actions/runs/49483552723), [Big Sur ARM64 and Intel](https://github.com/Rarmash/MacInfo/actions/runs/49483553215), and [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/49483552708).

## Research for the 64 KiB ROM and System 1–2

The original 128K and 512K machines use the original trap-table arrangement and single-sided 400 KiB MFS transport. Test System 1.0/1.1 and 2.0 with their period Finder releases as documented pairs. Apple documents the typed lookup distinction for the later 128 KiB ROM generation. For the original ROM, a Phase 6.2 probe should validate legacy GetTrapAddress and only original ROM/System calls. It should verify LoadSeg, segment lifetime, jump-table entry, relocator and the app zone on actual System/Finder combinations. Gestalt, SysEnvirons and the List Manager must be optional or absent from that era's code path. [Apple original hardware documentation](https://mirrors.apple2.org.za/ftp.apple.asimov.net/documentation/macintosh/Mac%20Hardware%20Info%20-%20Mac%20128K.pdf#page=35) · [System and Finder chronology](https://www.earlymacintosh.org/index.html)

Start with a single native QuickDraw window, a small menu and direct drawing of one section at a time. Use fewer fixed-capacity rows and string storage, bounded or streamed summaries, MFS volume queries and minimal startup. Compare an early link map against the hypothetical 128K budget of 10 KiB code, 8 KiB static data/resources, 4 KiB stack and 16 KiB heap/UI. Validate the system and display overhead with a guest before declaring any minimum. No System 1–2 profile is added in this phase.
