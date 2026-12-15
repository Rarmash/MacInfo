# Phase 6.2 · The Original Macintosh

MacInfo 0.6.2 (build 22) introduces a separate `classic-early-68k`
candidate inside the shared C/Toolbox implementation. It targets the
original 64 KiB ROM and 68000, not the later 128 KiB ROM introduced on
the Plus and 512Ke. This is not a claim that System 1.0 has launched.
The existing thin 68k, PPC and Fat builds remain separate profiles.

## Toolchain and environment

Build and validation ran on a separate Debian 13.7 x86-64 cloud host
(Linux 6.18.64), using CMake 3.31.6, GNU Make 4.4.1, host GCC 14.2.0,
Ruby 3.3.8, Python 3.12.16 and Boost 1.83. No owner Mac, proprietary
Apple SDK, Codex or Work job was used, and no paid runners were requested.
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
leave it empty. Historical desk accessories, window redraw, report
clipboard and Quit behavior require guest tests. MacInfo-only report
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
| CODE 1 | 18,187 B | 6,325 B |
| Initialized data contained in CODE 1 | 2,596 B | 1,112 B |
| Linked BSS | 16,140 B | 216 B |
| Snapshot structure, target ABI | 15,116 B | 268 B |
| Stack frames (main / collect) | 382 / 488 B | 328 / 74 B |
| Report buffer requested by app | Exact text length + 1 | At most one 1,536 B scratch allocation |
| MacBinary resource / data fork | 20,282 / 0 B | 7,570 / 0 B |
| MacBinary, normalized | 20,480 B | 7,808 B |
| ZIP | 12,608 B | 6,315 B |
| Transfer disk | 819,200 B HFS | 409,600 B MFS |
| Declared SIZE preferred / minimum | 1 MiB / 1 MiB | 64 / 48 KiB (estimates only) |

CODE 1 is 65.2% smaller, BSS 98.7% smaller and the snapshot 98.2%
smaller. The early volume reader's own stack frame is 424 B; the menu
dispatcher (including export) is 368 B, and the relocator 80 B. These are
GCC frame estimates, not the combined stack high-water mark. Loaded
resource handles, Toolbox stack, application/system heap peak, Finder
and screen memory, and fragmentation are not measured. The new
SIZE entries are a later MultiFinder hint, not a way to shrink the
original Finder's application zone or evidence of a 128K launch.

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
| ZIP | `e0f30584c3908321d32ec0eda8cca39094d0cf46ac8197bfd5c65a1023799c0b` |
| MacBinary | `e0427355da1c237cc3efab9fade508163ba788f0f45e47ef64466e286aed305c` |
| 400 KiB MFS | `a764ffd373d2cc1b310106d4105dd6f1f3bd65a0d1e3d7b05093fd05ac63dd05` |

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
menu/scrap interaction or clean quit in an actual guest. Mini vMac 36.04
128K and Plus builds were obtained, and an original-ROM 512 KiB
configuration was built on Linux. No historical boot or hardware
verification was run.

## Runtime inputs and sequence

No Apple ROM or System/Finder disk was downloaded. The following are
requested inputs for a future offline guest, not a distribution list.
Use a lawful dump of the matching ROM and a lawful image from the
corresponding boot disk. Keep them outside Git, releases and reports.
Prefer a raw 409,600-byte MFS boot disk for original systems (or a
Disk Copy 4.2 image of the same original disk); retain the original
file as a private read-only source and boot a working copy.

| Gate | Machine and ROM | System/Finder media |
| --- | --- | --- |
| Regression control | Plus/68000, 1 MiB, 128 KiB Plus ROM (`vMac.ROM`) | System 6.0.8 / Finder 6.1.8 on Plus-compatible media |
| Previous floor | Plus or 512Ke, 128 KiB ROM | System 3.0 / Finder 5.1 |
| First original-ROM guest | 512K/68000, 512 KiB, 64 KiB `Mac128K.ROM` | System 1.1 / Finder 1.1g (e.g. original System Disk 690-5003-C/D), then System 2.0 / Finder 4.1 on original MFS media |
| Tight-memory check | Macintosh 128K, 128 KiB, same ROM generation | Same System 1.1 and 2.0 MFS pairs, then the original 690-5003A System Disk: System 1.0 / Finder 1.0 |

Disk pairings are from [catalogued original disks and Apple manuals](https://www.earlymacintosh.org/index.html)
and the [original Apple Macintosh owner's guide](https://lastin.dti.supsi.ch/VET/sys/Apple/MAC-128K/Macintosh_Manual_1984.pdf).
Do not conflate System 1.1 / Finder 1.1g with System 2.0. Do not equate
an HFS-equipped 512Ke with the original 512K. A separate System 2.1 /
Finder 5.0 result would require identifying the exact boot disk and
applicable hardware; it is not inferred from a System 2.0 result.

[Gryphel Mini vMac 36.04](https://www.gryphel.com/c/minivmac/download.html)
offers separate Plus and 128K Linux x86-64 binaries. For original 512K,
build stable source with `gcc setup/tool.c -o setup_t`, then
`./setup_t -t lx64 -m 128K -mem 512K > setup.sh; sh setup.sh; make`.
This sets 512 KiB RAM while retaining the original-ROM machine variation.
The [recognized original ROM revisions](https://www.gryphel.com/c/minivmac/extras/fdisasm/c/roms.html)
have checksums 28BA61CE and 28BA4E50. Checksums identify dumps, not
redistribution permission. Mini vMac patches the disk driver; emulator
launch would be separate evidence from real floppy and hardware tests.

For each run, record the emulator/model, RAM, addressing, ROM checksum,
System and Finder versions, and SHA-256 of the MacBinary or transfer
image. Boot the matching System disk first, then mount the transfer disk
and try the smallest startup probe before the full inspector. Record
Finder icon/launch, draw and activation events, menu and keyboard
navigation, Refresh, values, Copy Value, both TEXT reports, Quit and
relaunch. Record startup and peak heap on both RAM sizes, and exercise an
allocation refusal while preserving prior scrap where possible. Capture
only the project window and non-sensitive evidence.

## Regression scope

Host checks, linked instructions, ZIP/MFS transport, historical launch,
and actual features each have separate pass criteria. Linux Release build/test/verify/package passed for early 68k, existing
68k, PPC and Fat. Debug build/test/verify also passed for early 68k
and Fat (both Classic thin components built and verified). The 68k compatibility/model suites, compact model
suite, eight MFS tests, three early probes, twelve existing 68k probes,
seven PPC probes and six negative Fat cases passed. The existing
68k/PPC/Fat HFS disks round-tripped both forks via hfsutils. The existing
68k CODE 1 and BSS sizes matched 0.6.1; the PPC code size remained 36,342
bytes. On the final review candidate, early Release and Debug, Fat Release
(including both thin builds), and the thin 68k/PPC probe suites passed
again. Modern, Big Sur and Legacy Intel are checked separately in the
existing free macOS workflows; use the results for the current PR head,
not an earlier green SHA.

## Review and next gate

`phase-6.2` is based on `v0.6.1`; no merge, tag or release is part of
this phase. The draft candidate's local commits use the project owner's
confirmed Git author identity with an explicit actual committer for the
automated work. They are unsigned, not GitHub Verified. Astra led the
original ROM, startup, compact inspector and cross-toolchain work;
Atlas integrated and independently checked transport, regression and
synthetic execution.

The first priority before treating this candidate as compatible is an
authorized original-ROM boot, 512K before 128K, with Finder mount,
entry, redraw, reports and a memory high-water measurement. If the
128K fails, capture the failing gate rather than lower the published
floor speculatively. For any later phase, defer feature expansion
until that evidence and previous-floor historical regression exist.
No work on Phase 6.3 has been started.
