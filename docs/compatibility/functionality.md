# Functional coverage by profile

These are provider paths in the source and build. Historical execution
is documented separately in the compatibility matrix.

| Section | SwiftUI Modern / Big Sur | Intel AppKit | PowerPC AppKit |
| --- | --- | --- | --- |
| Overview | Model catalogue, software, hardware architecture and storage summary | Shared AppKit summary with available sysctl readings | Model and process architecture, elapsed time from boot; Puma/Cheetah read SystemVersion.plist |
| Processor | CPU counts and appropriate ISA-specific fields | Intel sysctl and translation detection where available | PPC subtype, available cache and bus readings, AltiVec capability, logical CPU count from sysctl |
| Memory | Mach VM counters, compression when present | Mach counters with old API fallbacks | Historical Mach VM counters; swap structure is unavailable in the earliest SDKs |
| Graphics | Metal and compatible fallback | Metal when supported, otherwise CGL | CGL renderer inventory on Cheetah, Jaguar, Panther, Tiger and Leopard; Puma lacks libGL and libGLU link inputs |
| Storage | Physical devices and mounted volumes | Disk Arbitration and IOKit | Tiger and Leopard use Disk Arbitration; earlier versions list whole media and mounted volumes separately |
| Displays | Core Graphics and native display properties | Core Graphics with older fallbacks | Puma and Cheetah use the active display list; early systems lack modern display IDs, names and scale data |
| Power | Internal battery and documented status fields | IOPowerSources where available | Puma and Cheetah use IOPMCopyBatteryInfo. Missing inventory remains visible. Health and cycles depend on the target API |

All profiles offer a system summary and diagnostic summary. Diagnostic
reports preserve the distinction between absent readings, inapplicable
fields and provider errors. A provider with missing hardware information
can return an unavailable value without hiding the section. CGL counts
renderers, not physical GPUs.

The supplied Puma SDK contains the OpenGL framework and CGL headers.
Its embedded dependency paths point to libGL and libGLU, which are absent
from that SDK payload. Both normal and restricted indirect linking fail.
Revisit with an original 10.1.5 system tree and match architecture,
install names, versions and strong exports. See the [Puma audit](../phases/phase-4.3.md).

Classic PowerPC uses a separate set of Toolbox providers with the same seven
sections and reading states. See the [Classic provider matrix](../phases/phase-5.0.md#product-and-baseline)
for per-section capabilities and historical API boundaries.

The Motorola 68k build shares Classic PowerPC section coverage. It adds
68k family identifiers and the optional hardware FPU reading for 68k hardware.
The [68k product report](../phases/phase-5.1.md#product-and-baseline) records
the API and resource boundaries.

Classic System 7 builds add original QuickDraw display bounds, smaller
window geometry, the Gestalt address-mode reading and a guarded legacy CPU
selector. Provider and UI runtime evidence remains open.
[Phase 5.2](../phases/phase-5.2.md)

## Classic Fat

Uses the same seven-section Toolbox interface, refresh, Copy Value and both summary paths as the thin builds. Host model and static packaging checks passed. Historical Finder launch, display/input, clipboard and heap stability await guest validation on both architectures.

## System 6 candidate

The Classic 68k candidate uses the same seven sections and both TEXT
summaries. Early systems can obtain version, machine family, 68k
processor, FPU and QuickDraw capability through SysEnvirons. Missing
sensors and selectors keep their unavailable state. Host dispatch tests,
68000 instruction and target link checks passed. System 6 UI and runtime
testing are pending. [Phase 6.0](../phases/phase-6.0.md)

## System Software 3–5 candidate

The seven-section interface and both summaries use the same Classic code.
Host fixtures exercise partial hardware information, Finder polling and
volume capabilities in the absence of modern selectors. The build retains
monochrome geometry and accepts HFS or basic volume enumeration. Early
Finder launch, UI and heap behavior remain pending.
[Phase 6.1](../phases/phase-6.1.md)

## Original 64 KiB ROM candidate

The early profile draws one section at a time in a native monochrome
QuickDraw window, without List Manager. It distinguishes the original ROM
family from an exact model, MemTop from physical RAM, application heap
from system-wide memory, and the first mounted logical volume from its
physical drive. System version comes from documented low memory only
when the value is consistent with the early profile. Hardware readings
without an era-appropriate provider remain unavailable. Refresh, About,
Copy Value, two bounded TEXT reports and Quit use the original Toolbox
paths. The summaries resample sections independently. These are source
paths, not historical UI/functionality results.
