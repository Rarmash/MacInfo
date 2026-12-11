# Phase 5.1 · Motorola 68k

## Toolchain

Build the pinned Retro68 `64893d42abe4d4b0ea0285786616a12d38d62843` and Multiversal Interfaces `c834df79f5c1174b52b9133f1d88a57bcd6ff299` in a fresh directory with `build-toolchain.bash --no-ppc --no-carbon --multiversal`. In this revision `--no-ppc` also disables Carbon. The 68k compiler target is `m68k-apple-macos`, configured with base CPU 68000. Reuse the native ARM64 host dependencies described in Phase 5.0. Keep the 68k and PPC prefixes separate. [Pinned source](https://github.com/autc04/Retro68/tree/64893d42abe4d4b0ea0285786616a12d38d62843) · [Host and licensing audit](phase-5.0.md#toolchain-and-probes)

Classic 68k uses a big-endian ELF intermediate, Elf2Mac and Rez. The traditional application puts its executable in CODE resources and uses Toolbox traps or Multiversal glue, including the Gestalt wrapper. PPC continues to use PEF, cfrg and CFM imports. [Apple 68k runtime architecture](https://leopard-adc.pepas.com/documentation/mac/runtimehtml/RTArch-115.html)

## Product and baseline

MacInfo 0.5.1 (build 17) shares the existing Classic C snapshot, all seven sections, Toolbox menus, List Manager, QuickDraw window and both TEXT summaries with the PowerPC build. It adds 68k CPU identifiers, some Quadra, Centris, LC/Performa and PowerBook families and the documented Gestalt FPU reading. Hardware ISA and executable ISA are independent fields. With a 68k executable on hardware reported as PowerPC, the snapshot identifies emulated execution. The CPU family code does not distinguish an LC chip from a full 68040 without a separate reading.

The candidate OS baseline is Mac OS 8.0 on 68040/68LC040. The product compiles with `-mcpu=68000 -msoft-float -Os -fno-jump-tables`. Debug symbols remain in the sidecar ELF. The 68000 instruction baseline is independent of the Toolbox floor. Mac OS 8.1 and Apple’s 68k emulation on PPC remain runtime targets. Compiler, assembler, Elf2Mac and Rez were built as native ARM64 host executables. The separate toolchain build tree used 5.3 GiB. It reused the previous host libraries without new downloads or installations.

The final ELF disassembly from the trampoline to the beginning of unwind metadata matches the 68000 and 68040 decoders. This covers the application and linked runtime code. The verifier rejects FPU register use, FPU instructions, decoder mismatches and undecodable words outside the Macintosh trap space. The 68000 and 68020 entry probes were compiled separately with the matching multilib selection and decoded without FPU instructions. Arithmetic and startup verification covers retained relocations, 64-bit integer division and remainder helpers, and the linked startup/relocator. This is static evidence. The target-mode probes have yet to execute.

The CODE application uses a near single-segment layout. CODE 0 holds the 8-byte jump entry at the standard A5 offset 32, with 40 bytes above A5 and no allocated below-A5 application data. Its LoadSeg entry selects CODE 1. The CODE 1 trampoline reaches the ELF `_start`, and Retro68 relocates flat code/data and initializes the runtime before calling main. The 15,570-byte CODE 1 stays below 32 KiB. File Manager parameter blocks use two-byte alignment. The product checks the 68k offsets of the fields it reads from `HVolumeParam`. The snapshot occupies about 41 KiB of static storage, and the total BSS is about 94 KiB with the existing 1 MiB SIZE partition. Heap stability needs a historical test.

Color QuickDraw, mounted volumes, memory and Power Manager presence reuse the Classic providers. Legacy volume arithmetic supports values above 4 GiB; the API still bounds the precision of the reported allocation figures. The selected headers lack the HFS+ extended volume call and Power Manager battery declarations. Battery charge and health, GPU identity, VRAM and CPU clock remain unavailable. Optional hardware fields use the same reading states as the PPC build.

## Artifacts and tests

| Release output | Classic 68k | Classic PPC |
| --- | ---: | ---: |
| Intermediate or native executable | ELF 77,848 bytes | PEF 32,177 bytes |
| Application code resources | CODE 0 24 bytes, CODE 1 15,570 bytes | CFM metadata in resource fork, PEF in data fork |
| MacBinary | 17,920 bytes, empty data fork | 34,560 bytes |
| HFS image | 819,200 bytes | 819,200 bytes |
| ZIP | 10,835 bytes | 15,369 bytes |
| ZIP SHA-256 | `0d52db2b39ae436ddf74c039fe6469bbc6e76b34e1d6aeef4dc411ae2d2a8c8d` | `f6761f51270df75d4efd87b8525814fe8b9f50e69089869eee01cfc79c048741` |

Both Classic products built in Debug and Release. Two independent Release build directories produced byte-identical ZIPs for each profile. The HFS round trips preserved exact data and resource forks and type/creator `APPL/McIn`. MacBinary CRC, resource maps, icons and version resources were checked; the PPC audit still verifies the PEF, cfrg and imports. Each archive contains LICENSE, installation instructions and an internal SHA-256. Retro68 runtime code remains under its GCC Runtime Library Exception, subject to the same conditions as Phase 5.0. No Apple SDK, ROM or system image is distributed.

The native Rez unit test passed. The nine 68k probes build C entry for two CPUs, Toolbox initialization, Gestalt, window, events and menus, Rez marker, TEXT scrap, and arithmetic with data/BSS checks. Native host tests cover processor and hardware state, PPC-hosted 68k process reporting, absent FPU, Pascal/MacRoman bytes, integer bounds and both snapshot summaries. Modern ran 16 local tests. All eight local historical Mac OS X profiles rebuilt and linked their applicable tests. Lion, Snow Leopard, Leopard and Legacy Intel Local ran their x86_64 tests locally. [Modern CI](https://github.com/Rarmash/MacInfo/actions/runs/48879615246) · [Big Sur CI](https://github.com/Rarmash/MacInfo/actions/runs/48879616080) · [Legacy Intel CI](https://github.com/Rarmash/MacInfo/actions/runs/48879615337)

## Historical execution

Historical execution remains unverified. No approved guest or qualifying owner-supplied media were located. For a first 68k run, use an owner-supplied bootable retail Mac OS 8.1 CD image and a lawfully dumped Quadra 800 ROM in an independently approved offline UTM/QEMU q800 VM. These inputs provide the target OS and compatible machine firmware. Test Mac OS 8.0 separately with the retail 8.0 medium. Basilisk II is another candidate for both systems with a suitable ROM. A physical 68LC040 machine separately tests the no-FPU case. A Classic 68k launch on PowerPC Mac OS 9 tests Apple’s emulation path; keep that result separate from the Motorola hardware check. [UTM guest guide](https://docs.getutm.app/guides/classic-macos/) · [Basilisk II](https://basilisk.cebix.net/)

## System 7 and future packaging

Track instruction level, Toolbox API floor and approved runtime as independent axes. Probe Gestalt availability and selectors on 7.0 and each applicable 7.1 variant, including 7.1.2 for early Power Macintosh. Check List Manager, Window Manager, classic TEXT scrap, Color QuickDraw and volume variants on representative 7.5.x systems. Qualify 7.6 and 7.6.1 separately; 7.6 requires a 32-bit-clean machine and at least a 68030 for 68k. Earlier CPUs need their own executable and runtime evidence if an instruction baseline changes. System 7 implementation is a separate phase. [Apple Technical Note TN1090](https://leopard-adc.pepas.com/technotes/tn/tn1090.html)

A future Classic fat application can keep traditional 68k CODE resources in the resource fork and PowerPC PEF in the data fork, addressed by cfrg. The respective Process Managers choose the implementation. A shared UI resource set is feasible if resource IDs, SIZE requirements and OS-specific resources agree. Validate both forks, Finder metadata and both launch paths in Phase 5.3. Mach-O packaging in Phase 7 has a separate loader and format. [Apple fat application layout](https://dev.os9.ca/techpubs/mac/runtimehtml/RTArch-87.html)
