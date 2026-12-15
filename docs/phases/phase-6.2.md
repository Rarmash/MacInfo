# Phase 6.2 · The Original Macintosh

MacInfo 0.6.2 (build 22) introduces a separate `classic-early-68k`
candidate inside the shared C/Toolbox implementation. It targets the
original 64 KiB ROM and 68000, not the later 128 KiB ROM introduced on
the Plus and 512Ke. Finder launch and interactive checks are recorded below.
The existing thin 68k, PPC and Fat builds remain separate profiles.

## Toolchain and environment

Build and validation ran on a separate Debian 13.7 x86-64 cloud host
(Linux 6.18.64), using CMake 3.31.6, GNU Make 4.4.1, host GCC 14.2.0,
Ruby 3.3.8, Python 3.12.16 and Boost 1.83.
Retro68 source was pinned to `64893d42abe4d4b0ea0285786616a12d38d62843`
and Multiversal to `c834df79f5c1174b52b9133f1d88a57bcd6ff299`.
The native build produced pinned Rez, Elf2Mac and MakePEF (RezUnitTests
passed). Building the full GCC cross toolchain from source locally was
started but not relied on. The exact pin's GCC 16.1 and target sysroots
came from the [upstream linux build](https://github.com/autc04/Retro68/actions/runs/47572555043/job/145838466459),
not an unpinned `latest` tag. The upstream OCI release index digest is
`sha256:7cbeb20da2ce29a726011cc0b6aac8ebf32a56b5ceac66ed19447a7cefc54ed1`.
The verified Linux toolchain layer digest is
`sha256:82902ee45540342b020bd230e70dd82869659b315c83648ad214fc7f004d9e0d`.
The three native tools replace their Ubuntu-linked counterparts in a
separate test toolchain prefix for the initial validation. The final review
rebuilt twice from separate checkouts using the pinned OCI tools directly
with their verified Ubuntu runtime libraries. The source and cache
remain unchanged.

## Historical and API basis

[Apple's Inside Macintosh I, System Architecture](https://vintageapple.org/inside_o/pdf/Inside_Macintosh_Volume_I_1985.pdf#page=100)
describes the original compressed trap dispatch table and System patches.
[Volume IV](https://vintageapple.org/inside_o/pdf/Inside_Macintosh_Volume_IV_1986.pdf#page=26)
explains the split OS/Toolbox tables on the 128 KiB ROM. On the original
ROM a new Toolbox trap can appear present when its number refers to an
unrelated original OS trap. Apple's
[OV02](https://leopard-adc.pepas.com/technotes/ov/ov_02.html) gives
`PopUpMenuSelect` vs. `Rename` as a specific case. The compact product
does not use typed lookup to discover optional APIs on the original ROM.
Legacy lookup is useful for a probe of original entries, not as proof
that a later manager or System resource is available.

The early profile uses basic QuickDraw, menus, a native window,
the cooperative `SystemTask`/`GetNextEvent` loop and the classic TEXT
scrap. It does not depend on List Manager, Color QuickDraw, Gestalt,
SysEnvirons, WaitNextEvent, the Process Manager or HFS. The window draws
one bounded section, not all seven in a retained snapshot. Report export
resamples sections separately; an allocation failure before ZeroScrap
does not erase the existing scrap. Failure after ZeroScrap may still
leave it empty. Guest results for redraw, report Clipboard handling and Quit are recorded below. MacInfo-only report
commands do not replace the Clipboard while a desk accessory is frontmost;
standard Copy continues to route to the Desk Manager.

Reported System version (including known .85 and .97 builds), ROM family, 68000 designation, 24-bit addressing,
QuickDraw bounds/depth and application free heap are separate readings.
MemTop is an address boundary, not installed RAM. The storage provider
reads allocation information for the first mounted logical volume using
the original parameter-block request; it does not identify a physical
disk. Exact Mac model, CPU clock, GPU/VRAM, installed memory and battery
details are not inferred from the ROM or screen geometry.

## Startup and static evidence

The candidate keeps traditional near CODE resources and reuses the
application-local Retro68 relocator. The original-ROM control flow skips
typed trap queries and uses explicit 24-bit masking. The later-ROM control
flow retains the Phase 6.1 Toolbox Unimplemented correction, and the
allocation failure path must still exit before main. A normal static
build cannot prove that the original Finder accepts the A5 world or
that the early ROM executes the trampoline. See the [earlier startup
working notes](phase-6.1.md#startup-and-instruction-audit).

The linked Release product and original entry, QuickDraw and forced
failure probes decode identically with 68000 and 68040 objdump settings,
with no FPU instructions or unexpected opcodes. CODE 0 describes the
traditional near entry, and CODE 1 routes through the linked trampoline.
The normal relocator contains original `NewPtr`; the forced-failure
relocator omits allocation and takes the pre-main ExitToShell path.
Typed lookup and newer allocator modifiers remain confined to the later
ROM branch. This is static control-flow evidence, not an execution of
the original ROM dispatcher.

## Memory and artifacts

| Release measure | 0.6.1 Classic 68k | 0.6.2 Classic Early 68k |
| --- | ---: | ---: |
| CODE 0 | 24 B | 24 B |
| CODE 1 | 18,187 B | 6,196 B |
| Initialized data contained in CODE 1 | 2,596 B | 1,112 B |
| Linked BSS | 16,140 B | 216 B |
| Snapshot structure, target ABI | 15,116 B | 268 B |
| Stack frames (main / collect) | 382 / 488 B | 328 / 74 B |
| Report buffer requested by app | Exact text length + 1 | At most one 1,024 B scratch allocation |
| MacBinary resource / data fork | 20,282 / 0 B | 7,441 / 0 B |
| MacBinary, normalized | 20,480 B | 7,680 B |
| ZIP | 12,608 B | 6,219 B |
| Transfer disk | 819,200 B HFS | 409,600 B MFS |
| Declared SIZE preferred / minimum | 1 MiB / 1 MiB | 64 / 48 KiB (estimates only) |

CODE 1 is 65.9% smaller, BSS 98.7% smaller and the snapshot 98.2%
smaller. The early volume reader's own stack frame is 424 B; the menu
dispatcher (including export) is 368 B, and the relocator 80 B. These are
GCC frame estimates, not the combined stack high-water mark. Loaded
resource handles, Toolbox stack, system heap peak, Finder and screen
memory, and fragmentation are not measured by this static sizing. The
SIZE entries are a later MultiFinder hint, not a way to shrink the
original Finder's application zone. Compared with the first 6.2 test build,
the optimized profile saves 129 B of CODE 1 and requests 512 B less
scratch space during exports. The longest possible diagnostic report
is bounded at 937 bytes including termination and truncation reserve.
The smallest sampled free heap across the same eight interaction
replays rose from 466 to 598 B; that difference is not added to the
static buffer savings.

## MFS transfer

The project-owned Python writer produces a deterministic raw, nonbootable
400 KiB MFS transfer image, not a 400 KiB HFS container. It checks the
MacBinary CRC and CODE resource IDs; retains both forks and APPL/McIn;
and validates its directory entry, allocation chain and free counts.
Eight host tests cover round trip, probe identity, empty data fork, a full image,
overflow, geometry/metadata corruption, damaged chains and corrupt
MacBinary. An independently implemented reader extracted both synthetic
fixture forks byte-for-byte; the same reader reproduced the product's
Finder type/creator and both real forks. The product uses 8 of 391
allocation blocks. Each of the three startup probes also has its own
400 KiB MFS transfer disk. Independent clean Release builds produced
identical normalized MacBinary, MFS image and ZIP.
See [the transfer guide](../compatibility/early-mfs.md).

| Product artifact | SHA-256 |
| --- | --- |
| ZIP | `43bc4303d41bbd2700c065b4bcf5513272aa95029e93fde98a38777936d7c057` |
| MacBinary | `f7238d0f528ef2d2c63c8c3c36b424b751537907bc260f4cf13a1ee55855d191` |
| 400 KiB MFS | `d4c3cc70725993b542e4ffeacf36cc393d01fd5acbc68da084106de56577ac86` |

## Synthetic execution

[Executor 2000 0.1.0](https://github.com/autc04/executor/releases/tag/v0.1.0)
started the exact pinned-build AppleDouble application, opened a native
window, drew the Overview and resumed polling after update. The entry
probe reached its success marker and exited cleanly. The window probe
opened and redrew its window. The forced allocation refusal reached
ExitToShell without the allocator or its main marker. The two
interactive cases were stopped by the harness. Run this optional
smoke test after the early profile build and test commands:

```sh
python3 experiments/classic-early-68k/executor_smoke.py   /path/to/executor-headless build/classic-early-68k/Release
```

Executor implements its own Toolbox/system and reports a later ROM
value; it does not boot an Apple ROM, System or Finder. It does not
exercise the original-ROM branch, original disk mount, tight memory,
menu/scrap interaction or clean quit in an actual guest.

## Historical emulation

Mini vMac 36.04 booted original Apple ROMs and System/Finder disks in
an isolated environment. The original 128K and 512K tests used the
64 KiB ROM revision 28BA61CE; the 512Ke and Plus tests used the 128 KiB
Plus ROM revision 4D1F8172. The 512K used the original-ROM machine
variation with 512 KiB RAM; it was not emulated as a 512Ke. The Plus
used 1 MiB. The [Gryphel ROM reference](https://www.gryphel.com/c/minivmac/extras/fdisasm/c/roms.html)
lists the revisions. The second original ROM (28BA4E50) was not tested.

Each row used the compact product on the exact 400 KiB MFS transfer
image hashed above. All eight runs mounted the disk, opened MacInfo
from Finder, displayed all seven sections and About, refreshed,
produced the exact selected value and both summaries as TEXT scrap,
repeated the exports, and returned to Finder after copying a short value. On System 1.0, insert the
MFS transfer disk after Finder appears.

| Mini vMac model | RAM | System release | Lowest observed free application heap |
| --- | ---: | --- | ---: |
| Macintosh 128K | 128 KiB | 1.0 | 634 B |
| Macintosh 128K | 128 KiB | 1.1 | 618 B |
| Macintosh 128K | 128 KiB | 2.0 | 598 B |
| Macintosh 512K | 512 KiB | 1.1 | 618 B |
| Macintosh 512K | 512 KiB | 2.0 | 598 B |
| Macintosh 512Ke | 512 KiB | 3.2 | 2,536 B |
| Macintosh Plus | 1 MiB | 3.0 | 2,536 B |
| Macintosh Plus | 1 MiB | 6.0.8 | 1,036 B |

The RAM values describe the configurations, not what the inspector
reports. Free bytes are sampled from the guest application zone's
`zcbFree` during the interaction loop. They are not a worst-case heap
or stack watermark, a measure of contiguous free space, or a measure
of total memory use. Separate two-minute runs on the 128K with Systems
1.0, 1.1 and 2.0 each cycled through the sections and generated 48
summaries before exiting; all three retained a responsive UI. Mini vMac emulates the disk controller and patches
the disk driver; this does not certify physical floppy media or hardware.

### Clipboard handoff on System 1.x

Finder on Systems 1.0 and 1.1 tried to write longer Clipboard
payloads after the application quit. In the failing runs, Mini vMac
mounted the DC42 startup disk write-protected: this build did not
update DC42 checksums. The dialog's claim about insufficient disk space
was misleading. A [standalone 68000 probe](../../experiments/classic-early-68k/clipboard)
showed the same behavior on a 128K with both Systems and on a 512K
with System 1.1. It successfully stored 869 bytes of TEXT and queried that length
while running. The 24-byte control did not trigger the alert.
On System 2.0 the long payload reached Finder without a failing disk
write.

The trap trace on both 1.x systems showed Finder calling
`UnloadScrap` after the switch. The file opened, but `PBWrite` to
`Clipboard File` returned `wPrErr` (-44); `UnloadScrap` returned the
same error, not a disk-full or memory error. With the identical
startup disk sectors mounted as a writable raw image, the write
succeeded on both 1.x systems. The same probe was still launched from
the separate transfer disk. This confirms a Finder handoff that
depends on writable startup media in this configuration, not a MacInfo
export defect or a 128K memory limit. See
[Inside Macintosh Vol. I, Scrap Manager](https://puyoman.net/documentation/Inside_Macintosh.pdf#page=468)
for the early documented disk-scrap behavior and
[Mini vMac's DC42 notes](https://www.gryphel.com/c/minivmac/change/v3.1.html)
for writable image support.

MacInfo kept the standard Scrap Manager calls. Both full reports
survived Quit when launched from the same **separate** MFS disk with a
writable startup image on 128K / 1.0, 128K / 1.1 and 512K / 1.1. The
full 870-byte diagnostic and 866-byte system reports matched the TEXT
records written to the startup disk byte for byte. No
application copy to the startup disk is needed. The five configurations
from System 2.0 onward also displayed the diagnostic report after
returning to Finder.

Launched the previous v0.6.1 and current standard thin 68k builds from
Finder on the 512Ke / 3.2 and Plus / 3.0 and 6.0.8. The comparisons
cover launch, Overview and Quit, not a full functional pass of the
standard UI on those systems. On the official 6.0.8 disk, the Toolbox
reported 6.0.7. The thin 68k profile now corrects this only when the boot
System file's own `vers` resource identifies the 6.0.8 final release.
Overview showed 6.0.8 on retest, and pixel comparisons of the 3.0 and
3.2 Overview screens were unchanged. A private 6.0.8 control image with
a deliberately nonmatching resource retained the 6.0.7 fallback; this
is a fallback test, not a test of a System 6.0.7 boot. The guarded correction increases thin CODE 1 by 193 B; BSS
and the compact and PPC profiles are unchanged.

The compact profile treats low-memory
version values that cannot establish the exact System release as
unavailable.

## Regression scope

Host checks, linked instructions, ZIP/MFS transport, historical launch,
and actual features each have separate pass criteria. Linux Release build/test/verify/package passed for early 68k, existing
68k, PPC and Fat. Debug build/test/verify also passed for early 68k
and Fat (both Classic thin components built and verified). The 68k compatibility/model suites, compact model
suite, eight MFS tests, three early probes, twelve existing 68k probes,
seven PPC probes and six negative Fat cases passed. The existing
68k/PPC/Fat HFS disks round-tripped both forks via hfsutils. The existing
68k BSS size matched 0.6.1; the PPC code size remained 36,342
bytes. On the final review candidate, early Release and Debug, Fat Release
(including both thin builds), and the thin 68k/PPC probe suites passed
again. Modern, Big Sur and Legacy Intel are checked separately in the
existing free macOS workflows; use the results for the current PR head,
not an earlier green SHA.

## Review and limits

`phase-6.2` is based on `v0.6.1`. The table records the tested
configurations, not a compatibility guarantee for every minor release,
ROM revision or machine. Extended runs, other configurations and
physical-hardware validation are part of the [Phase 8 release matrix](../../ROADMAP.md#phase-8--macinfo-10-release-validation).
No work on Phase 6.3 has been started.
