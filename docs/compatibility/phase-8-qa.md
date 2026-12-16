# Phase 8 QA foundation

Phase 8 remains planned, not started. This checklist describes comprehensive
validation, not a prerequisite for the Standalone Modern 1.0 release. See the
[separate Modern release gate](../../ROADMAP.md#standalone-modern-10).
Do not fold different Finder builds, models, boot modes or architecture
slices into a single pass.

## Status per exact configuration

| Record field | What may earn Verified |
| --- | --- |
| Build | Clean profile build and package for that architecture and deployment floor, with toolchain pin and SHA-256. |
| Static verification | Actual transported executable architecture, headers, minimum/required APIs, forks, metadata, signature where supported, and negative inputs. |
| Launch | Finder/loader on the exact listed OS and hardware/emulator, including first run and clean exit. |
| Functional | Native UI, all supported sections, actual/unknown/error data, refresh, Copy Value, both reports, handoff and relevant device/desk accessory interactions. Record exceptions. |
| Stability | Named workload and duration, repeated start/quit/refresh/export, lowest memory and observed failure paths. Record measurement method and what was not measured. |
| Physical hardware | Exact physical model, installed RAM and firmware, storage/real floppy behavior, device-specific readings and tests exercised. Emulator/runner evidence never fills this cell. |
| Blocked / Untested | Use **Blocked** with a concrete missing input or capability; **Untested** for a test not run. Unsupported targets and known failures get their own explicit status. |

Store profile, build SHA and artifact SHA-256, machine/model, ROM revision,
RAM/addressing mode, System/OS and Finder versions, media/transport,
emulator version or physical machine, method, result, evidence reference
and limitations. Distinguish a historical result from the corresponding
current build's result; inherited evidence does not silently become a
1.0 pass.

## Row families to expand into exact configurations

| Family | Required expansion and existing evidence |
| --- | --- |
| Original 64 KiB 68000 | Macintosh 128K and 512K; System 1.x/2.x candidates, known ROM variations, memory partitions, writable versus protected startup media. Preserve [Phase 6.2 trace](../phases/phase-6.2.md#clipboard-handoff-on-system-1x) and [Phase 6.3 exact rows](../phases/phase-6.3.md#historical-runtime). |
| Later ROM 68k | 512Ke, Plus, SE and other eligible 68000 models; System 3–6 including single Finder and MultiFinder; per-model Basic QuickDraw and MFS/HFS. |
| Later 68k | 68020/68030/68040 and 68LC040 variants; System 6 where eligible, System 7.x and Mac OS 8.0/8.1; 24/32-bit cases where available, mono and Color QuickDraw. |
| Classic PPC | PowerPC 601 and later applicable CPUs; compatible System 7.1.2/7.5 variants and Mac OS 8–9; verify both thin PEF and Fat's native PPC selection, plus eligible translated 68k scenarios separately. |
| Mac OS X PPC | Cheetah, Puma, Jaguar, Panther, Tiger and Leopard; G3/G4 and eligible G5/ppc64, minimum OS/build, loaded slice, AppKit startup, GUI and real device support. See [runtime history](historical-runtime.md). |
| Mac OS X/macOS Intel | Tiger through the eligible later macOS releases; i386, x86_64 and applicable Universal products; each distinct profile minimum and true vintage runtime versus modern Rosetta. |
| Modern macOS | Apple Silicon and eligible Intel releases; native and translated launches, OS-specific UI, archive/slice integrity, signing/notarization and Gatekeeper where required. |

The [compatibility matrix](matrix.md) retains the historical and current
source evidence. In Phase 8, expand each row family before claiming
support, then attach reproducible evidence for each positive cell.

## Evidence gates for widening support

- No known release blocker in a claimed configuration: wrong machine/OS
  data, startup crash, data loss, broken archive or incorrect executable
  selection. Every narrower claim or documented historical constraint
  must point to evidence. Fix or narrow rather than advertise an
  unverified target.
- Validate both clean and upgrade/install-from-archive routes as
  applicable. Verify physical media and device-specific claims on
  hardware; mark missing hardware explicitly.
- Lock final source, toolchains and artifact hashes. Re-run applicable
  build, unit, format, GUI/launch, functional and stability checks.
  Require a separate release decision; this checklist does not authorize
  shipping, signing or notarizing anything now.

## Deferred Phase 7.2 historical dispatcher checks

This is a Phase 8 backlog, not the start of Phase 8. Keep static build
evidence in each row independently of execution status.

| Target | Runtime status | Evidence still needed |
| --- | --- | --- |
| Leopard 10.5.0 (9A581) and 10.5.8, Intel i386 and x86_64 | **Blocked** | Authorized compatible host; exact launcher and payload hashes, kernel/CRT/dyld startup and Finder activation. |
| Leopard 10.5.0 and 10.5.8, native PPC and PPC64 | **Blocked** | Authorized G4-class and G5-class hosts; separate 32-bit and 64-bit launches, actual payload and Finder checks. |
| Tiger 10.4.4 Intel and Tiger PowerPC | **Blocked** | Matching legal boot environment; test original CRT/thread state and actual payload, not standalone Darwin. |
| Cheetah, Puma, Jaguar, Panther native PPC | **Blocked** | Matching legal system/host, release-specific startup and actual payload; do not infer compatibility from Leopard or Darwin 8. |

Each runtime row records Finder launch and activation, Dock identity and
reopen, Apple events, About, real product functionality, and orderly
quit. No row above was marked passed by cross-linking or modern CI.
