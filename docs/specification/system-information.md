# System information specification

A snapshot describes the local machine at collection time. Each reading is available with a value, unavailable when the platform does not supply it, not applicable when the characteristic does not exist on this system, or failed when the query returned an error. Preserve valid zero values. Identify devices individually within a snapshot and group them by category. Omit Power after a successful inventory confirms no internal battery.

| Group | Fields and semantics |
| --- | --- |
| Overview | Model display name, model identifier, verified family and introduction metadata when known, startup storage, local computer name, hardware ISA, OS version/build and system uptime |
| Processor | Vendor, chip name, hardware and process ISA, physical and logical core counts, core tiers and features where reported, available clock and current translation state |
| Memory | Installed bytes, memory architecture, memory type if reported, kernel page categories and swap bytes used |
| Graphics | Individually enumerated graphics devices or graphics API renderers, capabilities and memory architecture when known. Renderer inventories can overlap. Keep reported renderer video memory distinct from independently verified dedicated VRAM. |
| Storage | Physical device size, medium and protocol where known. Mounted local volumes have their own filesystem, total and available capacities. APFS containers describe a separate layer. Never add shared volume capacities to infer physical capacity. |
| Displays | Online display inventory and known name, connection category when confirmed, logical and backing dimensions, scale, reported refresh, main-display status and potential extended dynamic range |
| Power | Internal batteries, capacity percentage, charging, power source, cycle count and health when attributable, estimated time on battery, and full charge capacity relative to design where the system provides comparable figures |
| About | Product name, version and build in the platform’s standard application information panel |

Memory and disk sizes are obtained in bytes and formatted using the platform conventions for each kind of capacity. Uptime is a duration. A graphics allocation budget is an estimate and must be labeled separately from hardware capacity. Display mode refresh may be unspecified on variable-refresh hardware. Refresh replaces the current snapshot.

A normal report includes applicable readings and readable failure messages. A diagnostic report includes raw source identifiers, omitted readings and technical failure reasons. A capacity indicator uses the reported total and available space of a single storage allocation domain. When boot storage is shared, describe the scope explicitly. Keep free pages, reclaimable memory and swap semantically distinct. Display backing dimensions describe rendering and can differ from the physical panel.

### Historical Intel availability

The Objective-C provider can expose a system version description when the numeric Foundation API is absent. On systems without compressed memory or Metal, those readings are inapplicable. If the OS supports a reading but the provider lacks a compatible API or the expected fields, the reading is unavailable. The logical display mode remains independent of the backing-pixel dimensions. CGL renderer enumeration is independent of Metal and counts renderers separately from displays and physical GPUs. Local storage allocation applies to HFS+, APFS, FAT, ExFAT and other filesystem types that the host mounts and reports through native APIs.


For the Snow Leopard Intel profile, the process architecture can be i386 or x86-64. The Intel hardware capability is read independently of pointer width. The i386 slice excludes Metal. On Snow Leopard both slices use the CGL path and do not query renderer video memory in megabytes. Non-Retina screens can report 1× when AppKit identifies the screen. Local mount classification uses the native filesystem flags. Storage and memory figures use 64-bit arithmetic on both slices.

Future PowerPC support will preserve the distinction between process ABI, hardware architecture and optional capabilities. Native typed integers use the host byte order. Raw hardware payloads require format-specific decoding.


For the Leopard and experimental Tiger profiles, the CPU architecture of the process and hardware are separate readings. PowerPC uses the reported subtype to identify G3, G4 or G5 when available. Historical graphics uses CGL renderer data and does not infer a GPU count from the renderer count. Tiger reports the Core Graphics display unit number and treats backing scale as inapplicable. These are build-verified provider paths. See [Phase 4.1](../phases/phase-4.1.md) for runtime evidence.

For Panther and Jaguar, IOKit whole media may include virtual media. MacInfo
shows these independently of mounted volumes and leaves physical-device
classification unavailable. The historical `hfs` mount type is shown as
HFS family because that reading does not identify the on-disk variant.
The two SDKs do not expose the newer swap structure, battery-health key or
cycle-count key used by later profiles.

Puma uses the Core Graphics active-display list, where the first entry is the
main display. The selected APIs expose no display connection classification.
Power uses IOKit battery flags and charge fields. An inventory failure remains
visible. The graphics renderer inventory is unavailable with the supplied SDK.

Cheetah uses the early display and battery APIs shared with Puma. Its
original OpenGL libraries allow the provider to report CGL renderer IDs
and acceleration. The renderer count is independent of physical GPU
inventory.

A failed filesystem name conversion does not discard capacity or locality. Negative historical block counts and invalid block sizes are unavailable. See the [functional matrix](../compatibility/functionality.md).

Classic PowerPC preserves native system-script bytes for Pascal volume names
and TEXT exports. Its display device is a QuickDraw GDevice. Application heap
free space, logical RAM and the mounted volume allocation reported by the OS
are separate measurements. The [Classic provider matrix](../phases/phase-5.0.md#product-and-baseline)
records which fields the initial implementation can read.

Classic MacInfo reports Gestalt hardware architecture separately from
the architecture of the executing binary. A 68k program on hardware
reported as PowerPC can identify emulated execution. A hardware FPU
reading comes from Gestalt and is independent of the CPU family.

Classic System 7 builds report the Gestalt address-mode bit independently
of hardware and executing architecture. Original QuickDraw provides one
1-bit screen's bounds. A missing capability reading leaves depth unavailable.
