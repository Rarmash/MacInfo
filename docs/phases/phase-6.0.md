# Phase 6.0 · System 6

MacInfo 0.6.0 (build 20) targets a **provisional System 6.0 API floor for traditional 68000 CODE**. PowerPC retains the provisional System 7.1.2 CFM baseline. All three profiles build the same seven-section Classic application and support the normal and diagnostic TEXT summaries. Use the thin 68k application for the first System 6 launch. Finder selection of the combined Fat file on System 6 still needs historical execution.

## Trap and event dispatch

The 68k adapter splits traps by bit 11 and queries the OS or Toolbox dispatch table using the documented explicit-kind aliases of `GetTrapAddress`. The Plus 128 KiB ROM generation provides the typed lookup mechanism. For a Toolbox slot at or above 0x200, the adapter compares the 0xA86E and 0xAA6E entries to detect the old 512-entry table before examining the requested slot. For valid slots, it compares the resolved address with Toolbox `_Unimplemented` (0xA89F). It examines the active tables, which include System-file patches. The host mock confirms the alias case and ensures that probes do not invoke the candidate trap. The target probe displays the result without issuing 0xAA6E. [Inside Macintosh Trap Manager](https://dev.os9.ca/techpubs/mac/OSUtilities/OSUtilities-171.html) · [Inside Macintosh Volume IV](https://vintageapple.org/inside_o/pdf/Inside_Macintosh_Volume_IV_1986.pdf#page=26) · [Apple Technical Note OV02](https://leopard-adc.pepas.com/technotes/ov/ov_02.html)

On 68k the event adapter calls WaitNextEvent only when its trap exists. Otherwise it calls SystemTask followed by GetNextEvent. Both paths feed the same update/activation, mouse, keyboard, menu, desk accessory, grow, refresh and quit handling. The absence of WaitNextEvent can be simulated in the probe with **F**. PPC retains its normal CFM WaitNextEvent import. The application requires neither Process Manager calls nor Apple Events. Finder and MultiFinder execution is pending. [Apple Event Manager](https://macrewind.com/techpubs/mac-toolbox/processing-events/)

## Providers and Toolbox requirements

| Area | API and failure behavior |
| --- | --- |
| Overview and CPU | Gestalt is called through its checked trap. The pinned Multiversal wrapper emits A1AD directly and supplies no SysEnvirons compatibility. System 6.0.4 added Gestalt, and some ROMs supply it. SysEnvirons version 1 supplies early-system fields when the trap exists and Gestalt is absent or reports a pre-7 System version. Its machine namespace and processor enumeration are decoded separately. Hardware ISA comes from the relevant reading and compiled process ISA comes from the binary. Undefined selectors and actual errors remain distinguishable. |
| Memory | Gestalt reports physical and logical RAM and the active addressing mode when available. With a verified early native Macintosh Plus and absent physical-RAM selector, the app reports its bounded MemTop address as a separate RAM-boundary reading. The 68000 baseline uses a 24-bit address bus. FreeMem reports the application heap. System-wide free RAM and partition capacity remain unavailable. |
| Graphics and displays | Basic QuickDraw reads the screen bitmap geometry. An identified monochrome QuickDraw path reports one bit. GetDeviceList, GetNextDevice, TestDeviceAttribute and GetMainDevice run only after Gestalt or SysEnvirons confirms Color QuickDraw. GPU identity and VRAM remain unavailable. |
| Storage | System 6 has the HFS File Manager. PBHGetVInfoSync (A207) enumerates mounted logical volumes. On the confirmed legacy path, paramErr permits a retry via the older PBGetVInfoSync (A007) with its own parameter block. Bounds and units are checked before multiplying block counts. A007 and A207 differ in dispatch flags, so an address lookup alone cannot prove support for the HFS form. Physical drive inventory remains unavailable. |
| Power | Portable hardware may have a Power Manager. A valid Gestalt attribute is shown when available. Power-source and battery measurements remain unavailable in this Classic implementation. |
| Native UI | InitGraf, InitFonts, TextEdit initialization and basic QuickDraw, Window, Dialog, Menu and Control managers use documented pre-System 7 APIs. The List Manager package supplies LNew, drawing, selection, sizing and scrollbars. Resource Manager window/menu/dialog lookups and classic Scrap Manager TEXT operations also predate System 7. The window remains 488 × 278 on a 512 × 342 screen. Displayed rows and keyboard selection use the actual List Manager bounds after allocation. |

The required List Manager selectors are LNew/LDispose, LAddRow/LDelRow,
LSetCell, LSetSelect/LGetSelect, LSetDrawingMode, LClick, LUpdate,
LActivate, LAutoScroll and LSize. They belong to the List Manager
package documented with the 128 KiB-ROM generation. Application
window creation, disposal, movement, sizing, selection and update
tracking use the original Window Manager. The menu dispatch uses
GetMenu, AppendResMenu, InsertMenu, DrawMenuBar, MenuSelect, MenuKey,
GetMenuHandle, GetMenuItemText, HiliteMenu and OpenDeskAcc, with
SystemClick for desk-accessory windows. GetNewDialog, ModalDialog and
DisposeDialog provide About. QuickDraw uses standard port, text and
rectangle operations. The linked runtime still references historical
File Manager I/O calls. [Apple List Manager summary](https://macrewind.com/techpubs/mac-more-toolbox/summary-of-the-list-manager/) · [Inside Macintosh Volume IV](https://vintageapple.org/inside_o/pdf/Inside_Macintosh_Volume_IV_1986.pdf#page=8)

Sources for the provider audit include [Apple Gestalt and SysEnvirons](https://vintageapple.org/inside_r/pdf/Operating_System_Utils_1994.pdf#page=49), [Apple Toolbox Essentials](https://macrewind.com/techpubs/mac-toolbox/macintosh-toolbox-essentials/), [Apple File Manager](https://developer.apple.com/library/archive/documentation/mac/pdf/Files/File_Manager.pdf), and [Apple Macintosh hardware guide](https://vintageapple.org/inside_o/pdf/Guide_to_Macintosh_Family_Hardware_2nd_Edition_1990.pdf#page=244).

## Before main

Keep the same pinned Retro68 and Multiversal revisions as [Phase 5.3](phase-5.3.md). Elf2Mac emits a 24-byte CODE 0 with one A5 jump table entry using LoadSeg (A9F0) and a single near CODE 1. The entry trampoline reaches the linked ELF entry. Disassembly and compiler settings verify the 68000 `-mcpu=68000 -msoft-float` baseline, relocation and integer helper machine code without FPU instructions.

The linked startup runs Retro68Relocate before reaching the C entry point. The relocator checks the ROM generation using the ROM85 low-memory value and uses GetOSTrapAddress on the Plus-class path. It selects StripAddress (A055) or an explicit 24-bit mask and conditionally invokes FlushCodeCache (A0BD). Its source looks up SysEnvirons for capability detection but does not call SysEnvirons before main. Single-segment relocation reads the records attached to CODE, resolves code/data/BSS references, and allocates zeroed BSS through the Memory Manager (NewPtrClear A31E or NewPtrSysClear A71E). The multi-segment resource branch is outside the product's near-CODE path. Its initialized data lives in CODE. The upstream relocator looks up its unimplemented sentinel using the OS lookup and assumes successful BSS allocation. The actual sentinel match, active ROM patches and available application space remain pre-main runtime checks on Plus/SE. No runtime patch was applied.

`Entry68000.dsk` exercises the pinned startup alone. `System6Probe.dsk` adds initialized data/BSS checks, the trap alias guard, SysEnvirons/Gestalt reporting and both event routes. The probes passed link, CODE and instruction checks. Observe them before opening MacInfo on an emulated or physical Plus.

## Memory and packaging

| Release measure | 0.5.3 68k | 0.6.0 68k | 0.6.0 PPC |
| --- | ---: | ---: | ---: |
| CODE 1 or PEF code section | 17,138 B | 18,557 B | 32,768 B |
| Initialized data | 2,444 B | 2,580 B | 1,072 B |
| BSS / PEF zero-fill | 16,104 B | 16,132 B | 16,144 B |
| Snapshot | 15,116 B | 15,116 B | 15,116 B |
| Static frame estimates (main / collect / summary) | 378 / 488 / 108 B | 378 / 568 / 108 B | 464 / 544 / 208 B |

Each summary allocates its generated byte count plus one, and releases the temporary pointer after Scrap Manager submission. Allocation failure returns before ZeroScrap. Once ZeroScrap succeeds, a PutScrap failure can still leave the clipboard empty. The two List Manager handles use Toolbox-owned storage and the selected section supplies the displayed rows. There is no second persistent snapshot across refresh. Loaded resources, startup overhead, total stack high-water, List Manager allocations and fragmentation require guest instrumentation.

A 1 MiB Macintosh Plus uses 21,888 B for a 64-byte-row monochrome framebuffer. System/Finder, file buffers and desk accessories consume part of the rest and MultiFinder must reserve a partition. The production 1 MiB minimum/preferred SIZE remains for all variants while guest measurements are pending. The 256 and 512 KiB thin HFS copies under `build/phase60/memory` vary only the SIZE resource. Compare single Finder application-zone behavior and MultiFinder's partition handling. [Prior Plus planning estimate](phase-5.3.md#planning-envelope)

| Profile | Data fork | Resource fork | MacBinary | HFS image | ZIP (change vs 0.5.3) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 68k | 0 | 20,652 | 20,864 | 819,200 | 12,499 (+774) |
| PPC | 36,342 | 2,139 | 38,656 | 819,200 | 17,318 (+550) |
| Fat | 36,342 | 20,760 | 57,344 | 819,200 | 27,176 (+1,362) |

Independent Release directories produced byte-identical ZIPs. All inner and outer SHA-256 checks passed. HFS round trips preserved both forks and APPL/McIn. The Fat verifier compared both CODE resources and the PEF with the standalone builds, checked cfrg, common resources, version, SIZE and MacBinary CRC, and passed all six negative cases in Debug and Release. The Fat packaging uses Apple's documented layout. Selection by early System 6 Finder is a guest test. [Apple Fat Applications](https://dev.os9.ca/techpubs/mac/runtimehtml/RTArch-87.html)

## Test boundaries and next historical run

Host assertions cover the old trap-table alias, Gestalt/SysEnvirons selection and error, absent managers, polling event order, machine and processor mapping, a 1 MiB MemTop fixture, window sizing, 24-bit mode, snapshot/export consistency and report allocation refusal. Target probes validate compilation, layout and instructions. They have not run in a System 6 environment.

Provide an authorized offline Mini vMac Plus variation configured for 68000 and 1 MiB RAM, a matching lawfully obtained 128 KiB Macintosh Plus ROM, bootable System 6.0.8 media and a separate earlier supported System release (preferably 6.0.3 or 6.0). Add MultiFinder and System 7.0 media for comparison. HFS probe and test images are build outputs. Start with Entry68000 and System6Probe. Record ROM code, System/Finder versions, active event path and monitor geometry. Run the thin 68k test copies from Finder, then repeat with MultiFinder and Fat. Exercise seven sections, About, keyboard and mouse, dragging and resize, Command-R, Copy Value and both summaries. Record FreeMem before/after startup, window setup, reports, 25 refresh/section-switch cycles and quit/relaunch. Use a debugger or instrumented build to distinguish startup and Toolbox allocation failures and capture screenshots. Test System 7.0, Mac OS 8.1 and native PPC Mac OS 9 if those environments become available. Existing Cheetah evidence remains in [Phase 4.4](phase-4.4.md). [Mini vMac](https://www.gryphel.com/c/minivmac/)

## Regression evidence

Both local Classic configurations passed their verification checks and host tests. Local modern passed 16 XCTest cases. The eight historical OS X targets rebuilt and linked their tests. Lion, Snow Leopard, the Leopard x86_64 slice and Legacy Intel Local ran the local test program. The Tiger multiple-stub fixture reproduced the original failure and the patched linker resolved the intended _exit stub. SwiftUI and its Liquid Glass path, AppKit, and the historical startup sources were unchanged aside from the shared version settings. Hosted checks on the implementation commit include [Modern](https://github.com/Rarmash/MacInfo/actions/runs/49481756673), [Big Sur ARM64 and Intel](https://github.com/Rarmash/MacInfo/actions/runs/49481756725), and [Legacy Intel](https://github.com/Rarmash/MacInfo/actions/runs/49481756698).

## Phase 6.1 research

System Software 5 bundles a System file version in the 4.x family. For example, 5.0 pairs System 4.2 with Finder 6.0 and optional MultiFinder 1.0. Record all component versions. For System 4.x and 3.x on Macintosh 512Ke and Plus, verify the 128 KiB ROM and active trap table before trusting SysEnvirons, WaitNextEvent or newer List/Control Manager operations. Reuse polling where required. Audit List Manager allocation and dialog behavior per system. Probe HFS versus MFS and maintain a legacy volume query for the applicable filesystem. Repeat the pre-main relocator probes before using the product build. These tasks are proposed research for Phase 6.1. [Early System/Finder chronology](https://www.earlymacintosh.org/index.html) · [Apple Technical Note OV02](https://leopard-adc.pepas.com/technotes/ov/ov_02.html)
