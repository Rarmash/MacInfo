# Phase 7.0 · Universal Packaging

MacInfo **0.7.0 (build 24)**, based on tag `v0.6.3` (build 23).
The prototype selects an existing native product without downloading
code, using a shell, or reading executable paths from a manifest. All
15 independent product profiles remain available. This is a draft
architecture decision, not a 1.0 release or the start of Phase 8.

## Working design

```text
MacInfo.app/
  Contents/
    Info.plist                            # launcher identity, per-arch minima
    MacOS/MacInfo                         # one initial slice per CPU type
    Helpers/
      modern.app/                         # unmodified native payload
      big-sur.app/
      legacy-intel.app/
      …                                   # optional existing historical payloads
    Resources/
      PrototypeManifest.json              # verification only; not launch policy
      LICENSE
```

The launcher selects using its executing CPU slice and the ProductVersion
from the kernel (`kern.osproductversion`) or the system's bounded XML
`SystemVersion.plist` on older systems. It does not interpret Darwin
release numbers as macOS versions or consult the caller's environment for
dispatch. Launch Services and dyld choose the first slice, then the
selector chooses a profile. An active Rosetta x86_64 slice is still
x86_64 for selection; native arm64 remains arm64. For an eligible running
slice, policy is deterministic; there is no silent fallback to a
different profile merely because the package is incomplete. Missing,
wrong-architecture, malformed or unsupported choices fail closed with
a diagnostic and exit code. This is structural inspection, not a
security signature or a replacement for dyld. Offline inspection can
verify the complete bundle inventory against SHA-256, modes and paths.

After preflight, `execv` replaces the wrapper in the same process, passes
arguments to the payload, and lets it use its own resources and native
UI. It does not spawn a supervisor or translate frameworks. Each enclosed
app retains its original bundle identity; the outer wrapper has its own.
A direct launch or Launch Services fixture does not establish every
Finder event, Dock icon, reopen/activation or Apple event route for the
real nested GUI. Those are release gates, not assumptions. CLI
`--macinfo-check` reports the selected profile without executing it.
The app refuses unsafe helper paths, including symlinks. No privileged
launch or integrity against someone who can replace the whole unsealed
bundle is claimed.

## Routing matrix

These are conservative profile routes, not blanket runtime claims.
A row also needs a bootable launcher slice for its minimum OS and the
matching nested payload present. The tested modern dispatcher has
arm64 and x86_64 entry slices (build minima 11.0 and 10.13 respectively).
Older candidate rows remain available as independently built apps.

| Executing slice | OS range | Selected profile |
| --- | --- | --- |
| PPC | 10.0.4+ within 10.0 / 10.1.5+ within 10.1 | `legacy-cheetah` / `legacy-puma` |
| PPC | 10.2.8+ within 10.2 / 10.3.9+ within 10.3 | `legacy-jaguar` / `legacy-panther` |
| PPC | 10.4.x / 10.5.x | `legacy-tiger` / `legacy-leopard` |
| PPC64 | 10.5.x | `legacy-leopard` |
| i386 | 10.4.4+ within 10.4 / 10.5.x | `legacy-tiger` / `legacy-leopard` |
| i386 | 10.6–10.14 (where an i386 process can run) | `legacy-snow-leopard` |
| x86_64 | 10.5 / 10.6 / 10.7–10.12 | `legacy-leopard` / `legacy-snow-leopard` / `legacy-lion` |
| x86_64 | 10.13–10.15 | `legacy-intel` |
| x86_64 or arm64 | 11.x / 12+ on eligible native or translated hosts | `big-sur` / `modern` |
| Any | Unlisted combinations, including arm64 before 11 or i386 on 10.15+ | Rejected |

The portable tests cover the version edges and both architectures in
each modern range. They do not prove an OS that cannot be booted
here. Native hosted tests on macOS 26/27 use the actual OS version; they
are not Big Sur/High Sierra runtime tests merely because of a build
profile name. Actual dispatch to distinct x86_64 implementations on
those older host OS versions is a Phase 8 requirement.

Four Classic standalone profiles retain their fork-aware launch and
transport: `classic-early-68k`, `classic-68k`, `classic-ppc` and
`classic-fat`. Together with the 11 OS X/macOS routes, that is the
original 15. `legacy-intel-local` remains unchanged as an existing
toolchain alias, not a different release payload.

## Historical loader boundaries

- Early Apple XNU's [FAT parser](https://github.com/apple-oss-distributions/xnu/blob/xnu-123.5/bsd/kern/mach_fat.c#L87-L138)
  reads the first 512 bytes and ordinary 20-byte FAT32 records. A 64-bit
  Mach-O slice does **not** require a FAT64 container. Five CPU entries
  fit in 108 bytes; each slice still needs its page alignment, correct
  CPU type/subtype and a compatible loader/ABI. Do not fake subtypes
  or rely on duplicate x86_64 entries. The
  [Apple header](https://github.com/apple-oss-distributions/xnu/blob/main/EXTERNAL_HEADERS/mach-o/loader.h)
  distinguishes `LC_UNIXTHREAD` from the newer `LC_MAIN` dyld entry;
  newer required load commands cannot replace a historical entry.
- Independently built and disassembled 4,096-byte PPC, PPC64, i386 and
  x86_64 [entry diagnostics](../../experiments/universal-bootstrap).
  Register state, file ranges, entry PC and exit instruction decode were
  verified. They have no dyld or SDK dependencies and are **not**
  shipping launcher slices, old-OS runtime results, or a proposed way
  to avoid the SDK/CRT. [Apple QA1118](https://leopard-adc.pepas.com/qa/qa2001/qa1118.html)
  does not support statically linked user programs as an application ABI.
- Apple's [dyld header](https://github.com/opensource-apple/dyld/blob/master/include/mach-o/dyld.h)
  declares `_NSGetExecutablePath` from 10.2. Strong-linking it into a
  Cheetah/Puma entry is wrong. The explicit legacy CRT branch uses the
  kernel-supplied path from the startup `apple` vector, never trusting
  caller `argv[0]`. Apple's
  [old kernel](https://github.com/apple-oss-distributions/xnu/blob/xnu-123.5/bsd/kern/kern_exec.c#L575-L652)
  and [older CRT implementation](https://github.com/apple-oss-distributions/Csu/blob/main/crt.c)
  document this handoff. The exact CRT and imports on 10.0/10.1 still
  need to be cross-linked and tested with the pinned historical SDK on
  a lawful target. SDKs and full OS X boot media from other environments
  were not used here. On PPC64/Tiger, do not assume the Leopard PPC64
  GUI or a compatible launcher can run; retain the PPC32-era app.
- A launcher and payload have separate minima. The modern bootstrap's
  x86_64 10.13 and arm64 11.0 compiler targets are not evidence of
  successful launch on those OS releases. No historical loader claims
  are inferred from the modern app or static probes.

## Classic / Mach-O experiments

1. **HFS hybrid and real alias.** An 819,200-byte image contained a
   4,096-byte PPC Mach-O diagnostic in `Contents/MacOS` and a real
   Classic Fat app in `Contents/MacOSClassic`. System 7.0.1 Finder
   treated the outer `.app` as a folder. A genuine root Finder alias
   (type `adrp`, creator `McIn`; alias flag and 562-byte resource fork)
   successfully started the Fat **68k** slice before and after a
   clean eject and restart. The 36,403-byte PEF data and 20,653-byte
   resource forks and the separate Mach-O data matched their inputs
   byte-for-byte. Exporting only the Fat data fork lost CODE/cfrg;
   moving only the alias to an orphan volume prompted for the original
   disk. System 1.0 on Macintosh 128K rejected the HFS disk without
   mounting it. No HFS init was performed. [Recipe](../../experiments/classic-hybrid).
   Saved witness SHA-256:
   `e74439faf0014856136536286f1deaee6d48ab78364de6c8540765dfc167baa4`.
   [Apple TN1150](https://developer.apple.com/library/archive/technotes/tn/tn1150.html)
   describes HFS Plus fork and mode metadata, but the HFS test is not a
   test of HFS+ permissions, OS X launch, modern signing or PPC runtime.
2. **Compact+PEF on original MFS.** This is possible at the file-record
   level, so we do not claim a fundamental prohibition. A lab APPL
   preserved all 13 compact resources, locked CODE, and added the exact
   standard `cfrg` plus 36,403-byte PPC data PEF. The 400 KiB MFS held
   44 allocation blocks and launched compact CODE on the 128K/System
   1.0. Paired replay against stock 0.7.0 gave ten Clipboard updates
   and eight pixel-identical section/title views; TEXT differences were
   limited to genuine free-heap readings. The sampled free minimum
   was 634 B stock versus 628 B combined. This is not a guaranteed
   floor. The early 64/48 KiB SIZE partition and MENU IDs differ from
   standard PPC's 1 MiB SIZE and expected DLOG/DITL/shared menus. PEF
   bytes alone do not turn those early resources into a working PPC app.
   Do not weaken the production MFS packer's thin-file checks or ship
   the combined witness. Preserve independent compact MFS and Classic
   Fat HFS. Lab MFS SHA-256:
   `f4b345567b0e9e00984cac271c0b69fc996cf55edfb6c817ccd452056d1551e8`.

## Evidence gates and distribution

| Layer | Phase 7.0 evidence | Not inferred |
| --- | --- | --- |
| Build/static | Compact, thin 68k, PPC and Fat rebuilt; deterministic pre-sign assemblies, fork-aware checks, portable selector and negative tests; four diagnostic historical entry slices. | Older dyld, launch, native PowerPC or full GUI. |
| Classic launch/function | Eight compact System 1–6 replays; repeated Fat 68k workflows on 512Ke / 3.2 and Plus / 6.0.8; Classic alias System 7.0.1; original MFS lab control. | Native PPC, all Classic OS versions or physical hardware. |
| macOS | Existing CI tests plus a native ARM/Intel dispatcher fixture, with actual Modern payload inspection in the MacInfo bundle where verified. | UI behavior on older systems or all bundles on every supported version. |
| Signing | Existing nested payload bytes remain intact. Modern fixture supports inside-out ad hoc signing plus strict recursive verification and a transport round trip. | Developer ID, hardened runtime/Gatekeeper acceptance, notarization or compatibility of signed code with vintage dyld. |

For a practical 1.0, offer a unified download page and one modern
dispatcher where validated, alongside independently launched historic OS
X builds and the two Classic transfer families. Add historical launcher
slices only after checking each dyld minimum, bundle location, native and
translated selection across OS edges, actual MacInfo Finder activation,
Dock identity and Apple events. Do not add FinderInfo or resource-fork
xattrs to a bundle intended for current signing
([QA1940](https://developer.apple.com/library/archive/qa/qa1940/_index.html)).
Verified nested signing needs a native inside-out pipeline
([TN2206](https://developer.apple.com/library/archive/technotes/tn2206/)).
Developer ID/notarization require separate authorization and evidence.

Follow the [prototype build and verification guide](../../platforms/universal-macos/README.md).
The [Phase 8 QA foundation](../compatibility/phase-8-qa.md) remains
planned. Additional Phase 8 gates: exact CRT/load commands on historical
hosts; launch of all five CPU families and actual same-CPU OS boundaries;
physical original-Mac launch/memory/clipboard; Classic Fat PPC; native
Finder/Dock events, Apple Events and exit under both signed and legacy
paths; Gatekeeper and notarization with a real Developer ID if approved.
