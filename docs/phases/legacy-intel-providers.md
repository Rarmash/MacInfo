# Legacy Intel native providers

| Section | Sources and limits |
| --- | --- |
| Overview | Foundation OS version and uptime, `sysctl` model/chip/build/physical memory, and POSIX startup allocation. The independent identifier-based model lookup has a small exact introduction catalog. Unknown identifiers remain visible. |
| Processor | Darwin `sysctl` reports vendor, chip, core topology, Intel feature strings, maximum reported clock and cache. The process is x86_64. The translation flag or ARM capability identifies ARM64 hardware. Translated runs omit Intel ISA features and Intel clock. |
| Memory | Mach VM page counters, hardware memory and `vm.swapusage`. Free, active, inactive, wired and compressor footprint are separate figures. Memory technology is unavailable through these calls. |
| Graphics | Metal device enumeration and independent OpenGL CGL renderer inventory. The latter uses public renderer IDs and maps recognized vendor families, without creating an OpenGL context. Renderer-reported memory is not treated as independently verified dedicated VRAM. Metal and CGL entries can overlap and are not matched across APIs. Shared/dedicated Metal memory classification is available from Catalina when reported. |
| Storage | Disk Arbitration and IOKit distinguish whole physical devices with block-driver parents from virtual devices. Mounted local volumes use Foundation and POSIX `statfs` for HFS+, APFS and other filesystem data. Allocation-domain totals are never added. APFS containers are not enumerated independently. |
| Displays | Core Graphics modes, display IDs and built-in/main flags, and AppKit scale. It uses NSScreen names on Catalina or a documented IOKit display product-name fallback when the legacy I/O service is exposed. Non-built-in displays may be external or virtual. |
| Power | IOPowerSources distinguishes internal batteries from UPS devices and reports charge, charging, source and system estimates where supplied. The documented IOPMCopyBatteryInfo call may supply one unambiguous battery's cycle count. Power is hidden when battery absence is confirmed. |

The ordinary report keeps readable availability and error labels. The diagnostic report includes raw identifiers, errors and the profile. See [Apple's documented CGL VRAM query](https://developer.apple.com/library/archive/qa/qa1168/_index.html) and [IOKit display metadata](https://developer.apple.com/documentation/iokit/1574917-iodisplaycreateinfodictionary).
