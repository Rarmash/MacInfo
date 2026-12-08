# Compatibility matrix

| OS | Architecture | Status | Evidence |
| --- | --- | --- | --- |
| macOS 27.2.1 (26B131) | arm64 | Runtime verified | 0.1.1 Release launch, live snapshot, clipboard export and light interface verified on M5 Pro |
| Other macOS 27 versions | arm64 | Not tested | No runtime evidence |
| macOS 26 | arm64 and x86_64 | Build verified | Both slices link with minimum OS 26.0. Runtime not tested. See [compatible Tahoe models](https://support.apple.com/en-la/122867). |
| macOS 27 on Intel hardware | x86_64 | Unsupported | [Apple lists Apple silicon hardware](https://support.apple.com/en-us/127255) |
| macOS 27.2.1 on Apple silicon via Rosetta | x86_64 | Runtime verified | Release launch, Processor UI and summary; hardware ARM64 / process x86-64 / Rosetta Yes |
| macOS 11–15 | arm64 and x86_64 | Planned | Phase 2 |
| OS X 10.6–macOS 10.15 | i386 and x86_64 where applicable | Planned | Phase 3 |
| OS X 10.0–10.5 | PowerPC and PPC64 where applicable | Planned | Phase 4 |
| System 7 and Mac OS 8–9 | 68k and PowerPC where applicable | Planned | Phase 5 |
| System Software 1–6 | 68k | Planned | Phase 6 research |
| Lisa Office System | Lisa | Unsupported | Outside project scope |

**Planned** means future work. **Build verified** means compilation/linking and minimum-OS load command verified. **Runtime verified** means execution on the recorded combination. **Partially supported** is reserved for a verified runtime with a major category or workflow missing on that configuration. **Unsupported** means excluded by scope or by the OS/hardware combination. **Not tested** means no matching runtime evidence. Functionality and appearance evidence are listed separately in the [Phase 1.1 validation](../phases/phase-1.1.md).
