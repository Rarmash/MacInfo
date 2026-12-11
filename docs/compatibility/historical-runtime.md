# Historical runtime validation

Record the archive SHA-256, exact OS build from SystemVersion.plist, process and hardware architectures, emulator version and machine model, startup status, provider results and UI results individually. Use freshly checked copies with executable permissions and license intact. Record observations against the actual OS build tested.

## Validation order

| Priority | Runtime | Candidate environment and boundary |
| --- | --- | --- |
| 1 | Cheetah 10.0.4 (4Q12) | Offline QEMU G4 for the first check. Use a supported physical Macintosh to validate G3 and actual device readings. |
| 2 | Puma 10.1.5, Jaguar 10.2.8, Panther 10.3.9 | Separate PPC QEMU guests with owner-supplied media and exact updates. Real devices for physical IOKit and GPU results. |
| 3 | Tiger PPC, Tiger i386 | PPC QEMU and a compatible G3 at 10.4.0. Test i386 with a compatible 10.4.4 installation and model-specific media where required. |
| 4 | Leopard PPC, PPC64 and Intel | PPC QEMU for 32-bit. A G5 running Leopard for PPC64 Aqua. Use an Intel Mac or a separately qualified x86 guest for Intel. |
| 5 | Snow Leopard i386 and x86_64, then Lion | Qualified Intel hardware or guests. Explicitly select each Snow Leopard slice. [Intel setup and checks](intel-runtime.md) |
| 6 | Big Sur | Test native ARM64 and Intel on Big Sur. Hosted jobs verify the build and execute tests on their runner OS. |

G4 emulation establishes evidence for that guest’s virtual hardware and 32-bit PPC. Treat physical GPU, batteries, storage transport, PPC64, and G3 as separate results.

## Guest test protocol

Start with the exact Apple baseline and verify the installed updater completed before recording the target OS build. Transfer the startup, arithmetic, AppKit and model-test probes with the verified product archive over local read-only media. Run command-line probes and record exit codes before opening the app from Finder. Check icon, Aqua appearance, seven sections, resizing, Refresh, Copy Value, About, both exports, repeated refresh and clean quit. Compare selected fields with available Apple utilities and record virtual-device limitations. Preserve screenshots and minimal reproductions locally. Keep OS launch failures separate from application failures. [UTM guest guide](https://docs.getutm.app/guides/classic-macos/) · [PPC QEMU guide](https://www.emaculation.com/doku.php/ppc-osx-on-qemu-for-osx) · [QEMU Cheetah issue](https://gitlab.com/qemu-project/qemu/-/issues/3276)
