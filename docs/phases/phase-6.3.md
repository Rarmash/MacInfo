# Phase 6.3 · Early Macintosh Consolidation

MacInfo **0.6.3 (build 23)**, based on the `v0.6.2` tag (build 22).
This phase keeps all four Classic profiles and does not implement Phase 7
or begin Phase 8 testing. The [Phase 6.2 runtime and Clipboard trace](phase-6.2.md)
remains unchanged.

## Audit and fixes

| Profile | Native runtime and evidence boundary |
| --- | --- |
| `classic-early-68k` | Locked single CODE 1, CODE 0/A5 world and 68000 startup audited; compact native Basic QuickDraw UI, one collected section per snapshot, verified 400 KiB MFS. Original 64 KiB path and later-ROM compatibility path exercised. |
| `classic-68k` | Traditional CODE 0/1 and A5 relocations; paired 68000 versus 68040 decode and no-FPU/privileged-instruction checks. Later 128 KiB ROM trap path selected in runtime; 24-bit guest exercised through System 7.0.1. |
| `classic-ppc` | XCOFF instructions audited at the generic PowerPC ceiling, tuned for 601 without AltiVec; linked native PEF/CFM with InterfaceLib imports. Static evidence only for PowerPC 601; no native PPC guest or physical hardware run. |
| `classic-fat` | Exact verified thin components: traditional `CODE` in the resource fork, native PPC `PEF` in the data fork, `cfrg` offset and length verified. Tested 68k launch selection, not native PPC selection. |

- **Desk accessories:** clicking Edit > Copy Value in the standard UI
  copied MacInfo's stale selection while an accessory had focus, and
  summary commands could overwrite accessory scrap. On both 512Ke / 3.2
  and Plus / 3.0, a selected `abc` in Key Caps reproduced the bug:
  mouse Copy produced `Unavailable` in 0.6.2; requesting the summary
  replaced the accessory TEXT. In 0.6.3 mouse Copy and Command-C took
  `abc`, the summary produced no replacement, and closing the accessory
  returned control to MacInfo. Use `SystemEdit(3)` for the front
  accessory and ignore activation events for unrelated windows.
- **Redraw:** detail titles were drawn over stale characters on System
  7.0.1. Clear the small header band in the update region before drawing;
  the adjacent list contents are not erased. The patched thin and Fat
  builds displayed all seven distinct headings.
- **Version metadata:** validate the compiled Classic `vers` resource
  (BCD, release stage and both Pascal strings), the install-guide header
  and the ZIP name against the single version/build used by modern and
  legacy macOS builds. Added negative tests for stale metadata, a
  wrong build number and a truncated or missing resource.
- **Shared semantics:** preserve known absent, inapplicable, unavailable
  and API-error states separately. Keep the compact and standard view
  models distinct: the standard model describes more data and retains
  all sections, and the compact app must not infer exact hardware or
  installed RAM on the original ROM. They share the state model and
  release metadata checks but do not require identical report fields or
  tables. Both use native Toolbox and Scrap Manager routines.

The review covered startup relocation, A5 and initialized/BSS data,
original versus later trap tables, 24-bit addressing, Basic versus
Color QuickDraw guards, Finder selection, MFS/HFS, and allocation
failure. The pinned Retro68 relocator remains unchanged. Static checks
cover the conditional scheduling/trap and QuickDraw paths; this phase
did not run full Color QuickDraw hardware coverage or native PowerPC.
The System 7.0.1 guest exercises its integrated Process Manager,
separately from the System 6.0.8 MultiFinder test. On a 128K/System 1.1 the forced-allocation startup
probe
returned to Finder without opening the inspector; no physical memory
failure or hardware result is inferred.

## Compact memory and instrumentation

| Evidence | v0.6.2 | v0.6.3 |
| --- | ---: | ---: |
| CODE 1 | 6,196 B | 6,196 B |
| Static BSS | 216 B | 216 B |
| Target snapshot | 268 B | 224 B |
| Report scratch | 1,024 B | 1,024 B |
| Static `main` frame | 328 B | 284 B |
| Static menu handler frame | 368 B | 356 B |
| Smallest free application heap, matched short interaction replay | 598 B | 598 B |

The largest compact section is Storage: volume name, three allocation
readings and physical drive identity. Five rows retain all fields.
The sixth, never populated slot had cost 44 target bytes in each
snapshot. This change saves stack space, not application heap. Compared
with the six-row 0.6.3 control, short replays retained the same sections
and exports; genuinely changing memory or volume readings are not fixed
constants.

| 128K system | Lowest sampled total free heap | Lowest sampled largest free block | Deepest observed A7 displacement (six → five rows) |
| --- | ---: | ---: | ---: |
| 1.0 | 634 B | 338 B | 2,220 → 2,220 B |
| 1.1 | 618 B | 280 B | 2,184 → 2,128 B |
| 2.0 | 598 B | 260 B | 2,184 → 2,128 B |

These are measurements from the matched short interaction workload, not
guaranteed lower/upper bounds over all use. A host observer walked the
guest's classic 24-bit application-zone blocks from `heapData` to
`bkLim` at periodic host samples, rejecting invalid layouts and any
sum that disagreed with `zcbFree`. With more than one free block,
the difference between total free and the largest block measures how
much space was not in that single block; it does not predict
post-compaction extent, and headers reduce usable payload. For stack,
the host sampled active 68000 A7 at instruction boundaries while
MacInfo was foreground, measured against the corresponding
`CurStackBase`; it includes Toolbox/interrupt frames sharing that
stack. `ApplLimit` was recorded separately, not treated as a guard.
This is observed depth rather than a static call-graph estimate or
a physical-hardware guarantee. No runtime instrumentation is shipped.
Layouts follow [Apple Inside Macintosh II](https://bitsavers.org/pdf/apple/mac/Inside_Macintosh_Vol_2_1984.pdf#page=114).

## Historical runtime

Offline Mini vMac with the same original 64 KiB ROM 28BA61CE and later
128 KiB ROM 4D1F8172 used in [Phase 6.2](phase-6.2.md#historical-emulation).
The compact product opens from a **separate** MFS disk. The three early
1.x tests use a writable working copy of the startup disk. As established
in Phase 6.2, Finder's `PBWrite` and `UnloadScrap` return `wPrErr`
(-44) on a write-protected DC42 startup disk, regardless of available
disk blocks. The independent probe, trap trace and workaround remain
in the repo. Both full reports (866 and 870 bytes) matched the startup
disk's TEXT records on all three 1.x configurations.

In the table, **Yes** means exercised here, **—** means not exercised,
and **Blocked** or **Untested** identify the reason for incomplete
coverage. Static includes the applicable checks in the profile table;
real-hardware tests are not implied.

| Product / model / system | Build | Static | Launch | Functional | Stability | Physical | Blocked / Untested |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Compact / 128K / 1.0 | Yes | Yes | Yes | Yes | 120 reports, 60 refreshes | — | Physical floppy |
| Compact / 128K / 1.1 | Yes | Yes | Yes | Yes | 120 reports, 60 refreshes | — | Physical floppy |
| Compact / 128K / 2.0 | Yes | Yes | Yes | Yes | 120 reports, 60 refreshes | — | Physical floppy |
| Compact / 512K / 1.1 | Yes | Yes | Yes | Yes | Short repeat | — | Longer soak |
| Compact / 512K / 2.0 | Yes | Yes | Yes | Yes | Short repeat | — | Longer soak |
| Compact / 512Ke / 3.2 | Yes | Yes | Yes | Yes | Short repeat | — | Longer soak |
| Compact / Plus / 3.0 | Yes | Yes | Yes | Yes | Short repeat | — | Longer soak |
| Compact / Plus / 6.0.8 | Yes | Yes | Yes | Yes | Short repeat | — | Longer soak |
| Thin 68k and Fat 68k / 512Ke / 3.2 | Yes | Yes | Yes | Yes | — | — | Longer soak; Fat PPC not applicable here |
| Thin 68k and Fat 68k / Plus / 3.0 | Yes | Yes | Yes | Yes | — | — | Longer soak; Fat PPC not applicable here |
| Thin 68k and Fat 68k / Plus / 6.0.8 | Yes | Yes | Yes | Yes | — | — | Longer soak |
| Thin 68k and Fat 68k / Plus 4 MiB / 6.0.8 MultiFinder | Yes | Yes | Yes | Yes | — | — | Background switching, longer soak |
| Thin 68k and Fat 68k / Plus 4 MiB / 7.0.1 UK Disk Tools | Yes | Yes | Yes | Yes | — | — | Partial System 7 installation, no broader claim |
| Classic PPC and Fat native PPC | Yes | Yes | — | — | — | — | Blocked: no verified licensed PPC ROM/system guest pair |
| System 4–5 and Mac OS 8–9 | Profile evidence only | Profile evidence only | — | — | — | — | Blocked: boot media/configurations not established |

Compact functional replay: seven sections, About, refresh, Copy Value,
both summaries, repeated exports, and Quit. Each 128K long run performs
60 section changes and refreshes over about five minutes, alternating
system and diagnostic exports, then a short copy and Quit; the 120
long reports exclude the final short copy. Standard and Fat 68k replay
uses the HFS carrier and checks all seven headings, refresh, one value,
both summaries, About and Finder after Quit. The separate System 6.0.8 MultiFinder pass used the original Apple
800 KiB Utilities 1 (DC42 SHA-256
`955e26d9db212abaab12f4534b1529a8be10726ce10e1b289e92849ff2ddc725`).
On a writable copy, set Finder → Special → Set Startup to MultiFinder
and restart, then launch from a separate HFS disk. The startup shell
persisted as MultiFinder and the Application menu was present; MacInfo
reported 6.0.8 and native 68k. Both builds showed all seven sections and
About, refreshed, copied one value, generated both complete TEXT
reports (1,131 and 1,135 bytes), and returned to Finder on Quit.
On read-only startup media
even the System 6 Finder could refuse the larger standard report after
Quit; repeat the functional pass using writable startup copies. No
claim is made that every Finder preserves reports on locked media.

Apple supplied the British 7.0.1 Disk Tools image on its public
software-update FTP. The test used the
[archived original Apple distribution](https://archive.org/download/download.info.apple.com.2012.11/download.info.apple.com.2012.11.zip/download.info.apple.com%2FApple_Support_Area%2FApple_Software_Updates%2FEnglish-British%2FMacintosh%2FSystem%2FSystem_7.0.1%2FDisk_Tools.image.sea.bin)
with archive SHA-256
`6e43039ab0f9b01ab23c010c18338e7561e7e9e7fa868fae7d1daeed1a02f049`
and original DC42 image SHA-256
`9b33f860f25d9095f0a6d844501744a0f81a3c44c05411f80a2e70256561c191`.
The guest presented Finder and the `Motorola 68k (32-bit CODE)` product
process on a 24-bit-addressing Plus guest; binary generation nomenclature
is not the active addressing mode. The full PPC or 7.5 runtime is not
inferred from Disk Tools. No Apple media is included in this repository.

## Reproducibility

Two independent clean x86-64 Linux Release worktrees from the same
source, pinned [Phase 6.2 Retro68 and Multiversal](phase-6.2.md#toolchain-and-environment),
produced byte-identical ZIPs, normalized MacBinary and compact MFS.
The tested environment used Debian 13.7, CMake 3.31.6, GNU Make 4.4.1,
Python 3.12.16 and the upstream GCC 16.1 cross-compilers; native packaged
utilities were built as documented in Phase 6.2. See the [commands](../build.md#independently-reproduce-the-four-classic-release-profiles-on-linux).

| Profile | MacBinary (B) | CODE 1 / PEF (B) | Transfer disk (B) | ZIP (B) | ZIP SHA-256 |
| --- | ---: | --- | ---: | ---: | --- |
| Compact | 7,680 | 6,196 / — | 409,600 MFS | 6,215 | `de4bd6e83ba0b29b5c703e61a016aff1927064f0a8a3b7f54842dcf70a887728` |
| Thin 68k | 20,736 | 18,450 / — | 819,200 HFS | 12,807 | `f80288cc3f70a1d0164f928385c0c3b82c79fe5459aa602118a10253589fedd2` |
| Thin PPC | 38,784 | — / 36,403 | 819,200 HFS | 17,755 | `1000dd65418b26b5f999af6fd16a77c6c50493470a6013fbca21196b27c3fe2f` |
| Classic Fat | 57,344 | 18,450 / 36,403 | 819,200 HFS | 27,892 | `c32f005ad040eb58a7bd55d467016898c3ce3fb930206b2734d78e0991aa69d2` |

Compact MFS SHA-256:
`6c8fb6b3c031ac05165d25eb36a9502eb190a8f8f8ecae4a94cd4c771711cc1f`.
Normalized Compact MacBinary SHA-256:
`ad845124d678a70eeee2306cdcdef28d4e285dc2756263f75fc4475e4de73079`.
HFS carrier checks used independent hfsutils extraction on the two
clean builds and on the runtime build. All three profiles preserved
`APPL/McIn` and exact expected fork bytes (data/resource):
68k 0/20,545, PPC 36,403/2,139, Fat 36,403/20,653. Raw HFS carrier
header/volume/catalog times vary; the normalized MacBinary in each ZIP
and the MFS carrier set the Finder bundle flag. Raw Rez HFS test
carriers do not inherit that normalization. Negative tests covered
altered/privileged code, missing segment lock, forged or stale metadata,
MFS damage, and bad Fat component/fork/cfrg combinations.

### CI and next phases

The existing Modern, Big Sur arm64/Intel and Legacy Intel workflows
remain separate from Classic evidence. Classic build/format CI is
feasible on a free standard Linux runner with the pinned upstream
OCI digest, `INTERFACES=multiversal`, read-only source access and
no SDK installers, toolchain caches, ROMs or boot media. Confirm
prerequisite tool versions inside the pinned container and publish
only text verification outputs if enabled. No Classic workflow was
enabled in this phase; PPC import symbol-name stubs in the upstream
package are not permission to redistribute an Apple SDK or any
historical system asset.

The [Phase 7 packaging study](../compatibility/phase-7-packaging.md)
compares a version-aware OS X/macOS launcher with separate era-specific
bundles and records what cannot be solved by `lipo`.
The [Phase 8 QA foundation](../compatibility/phase-8-qa.md) defines
independent evidence statuses and release gates. Neither phase is started.
