# Phase 5.2 · System 7

MacInfo 0.5.2 (build 18) keeps the shared Classic code and the two existing profiles. The API targets are **System 7.0 on 68k** and **System 7.1.2 on early PowerPC**. Both are provisional. Build, import and instruction evidence below is separate from historical execution.

## Toolbox and data providers

| Area | Tested linkage and API floor rationale |
| --- | --- |
| Window, Menu, Control and Dialog | Basic Window Manager, classic Menu Manager, desk accessories, modal dialogs and stock grow box/scroll controls. These APIs are in the pre-System-7 Toolbox. Window movement, resizing and WIND resources use the same path on both architectures. |
| Lists and events | Classic List Manager handles and its built-in scrollbars. WaitNextEvent is a MultiFinder-era call present by System 6. The System 7 minimum covers cooperative wait, update and activation. No Appearance, Navigation Services, Carbon or QuickDraw GX dependency. |
| QuickDraw and displays | InitGraf and the screen bitmap provide verified source-level access to bounds. Only a documented Color QuickDraw reading (0x0100 or later) enables GDevice calls. Original QuickDraw reports one display with 1-bit depth. If the capability query fails, the bitmap supplies bounds and depth stays unavailable. |
| Memory, scrap and resources | Classic FreeMem, NewPtr/DisposePtr, TEXT ZeroScrap/PutScrap and the Resource Manager. FreeMem remains application heap space. Legacy selectors retain unavailable/error states. Mode is derived from the Gestalt address-mode bit and does not change machine settings. |
| Volume Manager | PBHGetVInfoSync uses the older HFS parameter block. Its 68k offsets are checked at compile time. Volume counts and allocation sizes are checked before 64-bit multiplication. Floppy and removable storage are reported as mounted volumes; names do not identify a physical device. Older HFS APIs can limit accuracy; extended HFS+ parameters stay unavailable. |
| Gestalt and power | Gestalt itself dates to System 6.0.4. Individual selectors are queried independently. With known 68k hardware the older processor selector is tried when the native CPU selector is undefined. Classic Macintosh families, power-manager presence and attributes are reported when available. Battery fields still require separately verified interfaces. |

On 68k, Multiversal provides A-line Toolbox traps and the Gestalt wrapper. PPC imports only InterfaceLib. The generated PEF loader information lists every symbol and checks the entry transition vector and cfrg. List Manager calls and the HFS volume call have InterfaceLib 7.1 availability in Apple's headers. No original 7.1.2 InterfaceLib or booted system was available for a symbol-by-symbol comparison, so the baseline remains provisional. [Apple Toolbox reference](https://macrewind.com/techpubs/mac-toolbox/macintosh-toolbox-essentials/) · [Apple Operating System Utilities](https://vintageapple.org/inside_r/pdf/Operating_System_Utils_1994.pdf) · [Apple File Manager](https://developer.apple.com/library/archive/documentation/mac/pdf/Files/File_Manager.pdf)

The window derives its initial size from the screen bitmap and uses native lists, horizontal/vertical scrolling in details, standard highlighting, and the same menus and exports in either display mode. At 512 × 342 the layout tests give a 488 × 278 window, with the top margin reserved for the menu bar and title. The 68k and PPC compact Toolbox probes link the same window and scrolling operations. These results establish geometry and linkage. Rendering, responsiveness and resize still require a guest.

## ISA, 24-bit addressing and memory

The 68k flags remain `-mcpu=68000 -msoft-float -Os -fno-jump-tables`. The linked executable region, including startup and library routines, passed matching 68000/68040 decoding and the no-FPU check. The verifier checks CODE 0, the LoadSeg entry, CODE 1, the trampoline to the ELF entry and bounds. CODE 0 uses the standard A5 jump table and declares zero below-A5 application bytes. Flat CODE 1 carries initialized data and relocation data. Retro68 initializes BSS separately before main.

The pinned relocator probes the ROM and uses StripAddress when present, with its 24-bit fallback otherwise. It applies separate code, data and BSS displacements, allocates cleared BSS and owns its disposal. The code uses regular Toolbox handles and pointers, with no application pointer tagging. Apple documents that the Segment Manager locks a loaded code segment and that 24-bit StripAddress strips the high byte. Local verification covers resource structure, address-mode fixtures, the 68k layout and linked instructions. An actual 24-bit launch, relocations under memory pressure and low-memory startup behavior are open. [Apple Segment Manager](https://developer.apple.com/library/archive/documentation/mac/pdf/Processes/Segment_Manager.pdf) · [Apple 24-bit Memory Manager guidance](https://vintageapple.org/develop/pdf/develop-01_9001_January_1990.pdf#page=56)

PowerPC compiles for generic `powerpc` tuned for the 601 with AltiVec disabled. The XCOFF audit walked 5,006 linked instructions in 68 program csects, excluding ABI traceback and recognized switch tables, with no later-vector or 64-bit mnemonics detected. This covers the checked input to MakePEF. A real 601 launch remains open.

| 68k Release measurement | 0.5.1 | 0.5.2 |
| --- | ---: | ---: |
| Snapshot | 41,244 bytes | 15,116 bytes |
| Static report buffer | 54,272 bytes | 0 |
| Linked BSS | 96,512 bytes | 16,104 bytes |
| CODE 1 | 15,570 bytes | 17,138 bytes |
| SIZE minimum / preferred | 1 MiB / 1 MiB | 1 MiB / 1 MiB |

The snapshot reserves larger row groups for displays and volumes. Both exports count the current snapshot before allocating a temporary, exact-sized buffer. Allocation failure leaves the existing clipboard intact. The UI holds two native lists and rebuilds the visible rows on demand. A 256–512 KiB partition is a reasonable trial after measuring window, dialog, startup stack, Toolbox allocations and heap fragmentation on a low-memory guest. The SIZE declaration remains at the Retro68 default until that trial.

## Artifacts and regression

Debug and Release build for both Classic profiles. Two separate Release build directories produced identical ZIP bytes per profile. HFS read-back preserved both forks and APPL/McIn. MacBinary CRC, resource maps, SIZE, vers, icon resources, BNDL/FREF and native code were verified.

| Artifact | 68k | PPC |
| --- | ---: | ---: |
| ELF intermediate / PEF | 81,524 bytes | 32,190 bytes |
| MacBinary | 19,456 bytes | 34,560 bytes |
| HFS image | 819,200 bytes | 819,200 bytes |
| ZIP | 11,725 bytes | 16,767 bytes |
| ZIP SHA-256 | `e2b915ca6ee9157d778ad3979486f6519f4f47e938207b9eee8734bfd998193e` | `84cd72422a3c78e640eb617347c52a044a6ee050f91e2a50dc4daf8fb9715854` |

Host fixtures cover machine and CPU states, address mode, monochrome geometry, 2 MiB RAM, unavailable readings, floppy arithmetic, bounded storage and exports. The Toolbox and arithmetic probes were built and inspected. Modern passed 16 host XCTest cases. The eight local historical OS X profiles rebuilt and linked their tests. Lion, Snow Leopard, the Leopard x86_64 slice and Legacy Intel Local ran their local tests. Tiger’s synthetic multiple-stub regression still reproduces the original failure and resolves the intended stub with the patched linker. [Modern CI](https://github.com/Rarmash/MacInfo/actions/runs/48882044110) · [Big Sur CI](https://github.com/Rarmash/MacInfo/actions/runs/48882044289) · [Legacy Intel CI](https://github.com/Rarmash/MacInfo/actions/runs/48882044115)

## Historical execution and next research

No permitted System 7 guest or matching media was available. For the earliest 68k check, use a Macintosh Plus ROM dumped from owned hardware, original System 7.0 or 7.0.1 disks and a separately approved offline Mini vMac configuration with 2–4 MiB RAM. Check its original 512 × 342 monochrome display and 24-bit mode. A compatible Quadra ROM plus retail Mac OS 8.1 can separately test the color path in Basilisk II or a supported QEMU/UTM machine. Neither test represents the other machine. [Mini vMac](https://www.gryphel.com/c/minivmac/) · [Basilisk II](https://basilisk.cebix.net/) · [UTM guest guide](https://docs.getutm.app/guides/classic-macos/)

For native early PPC, use an owner-supplied Power Macintosh 6100/7100/8100 System 7.1.2 install CD 691-0276-A with the matching enabler on compatible hardware. SheepShaver is a separate route for a compatible 7.5.x installation with the correct ROM. NewWorld QEMU/UTM Mac OS 9 tests later PPC regression and cannot supply 7.1.2 evidence. The 7.1 family requires model-specific enablers where applicable. System 7.5–7.5.5 needs the matching model and update. Mac OS 7.6/7.6.1 requires a 32-bit-clean machine and at least 68030 on 68k. [Apple 7100/66 specifications](https://support.apple.com/en-ca/112087) · [Original media identifiers](https://applepc.org/part-number-reference/macintosh-systems/) · [Apple Mac OS 7.6 note](https://leopard-adc.pepas.com/technotes/tn/tn1090.html) · [SheepShaver](https://github.com/cebix/macemu)

Phase 6 can first qualify System 6 (including Gestalt on 6.0.4 and later), then System 5/MultiFinder, then System 3–4/HFS, and finally Systems 1–2 and the earliest 64 KiB ROM/MFS machines. Probe trap availability before substituting SysEnvirons or original ROM information for Gestalt. Single Finder may require GetNextEvent/SystemTask instead of mandatory WaitNextEvent. Earlier storage needs independently verified HFS/basic File Manager/MFS paths. Compare the 128 KiB and 64 KiB ROM startup, Segment Manager, CODE limits, relocator and Resource Manager paths on actual supported models. The modern fixed memory floor is unsuitable for a 128K Mac, so measure each stage independently. No older-system product code is included here. [Apple Trap Manager notes](https://macrewind.com/techpubs/mac-os-utilities/using-the-trap-manager/) · [Early system chronology](https://www.earlymacintosh.org/index.html)
