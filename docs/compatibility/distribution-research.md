# Distribution research

Keep the existing profiles as separately verifiable archives. Draw up a
smaller public set only after representative runtime comparisons.

| Candidate substitution | Build-level result and tradeoff |
| --- | --- |
| Big Sur instead of Modern | Same ARM64 and x86_64 coverage and shared SwiftUI code. SDK and deployment differ. Verify feature guards, packaging and actual 11.0/12.0/27 runtime before choosing one. |
| Snow Leopard instead of Lion or Legacy Intel | Adds i386 and retains x86_64. Uses MRC and SDK 10.13. Later SDK builds retain additional provider coverage and independent Intel CI. Verify CGL, Metal and diagnostic outputs per host. |
| Four-slice Leopard instead of separate PPC/Intel profiles | One archive spans four architectures. The older SDK and providers have a lower data ceiling than later profiles; only Leopard x86_64 on modern Rosetta has runtime evidence. |
| Jaguar instead of Panther | Same generic PPC slice. Jaguar uses older controls and renderer constants. No evidence that it can substitute on a Panther installation. |
| Cheetah instead of Puma | Same generic PPC slice. Cheetah uses flat namespace, NSString literals and CGL; Puma has different link inputs and lacks a CGL inventory. Cross-OS launch is unverified. |

Fat Mach-O records CPU type and subtype, not a selection policy for
multiple versions of the same subtype. Different deployment flags do
not disambiguate duplicate slices. A merged executable would also need
a coherent bundle contract for modern SwiftUI and early AppKit, including
Finder recognition, icon resources, Info.plist and code signing. Historical
unsigned packages and modern signed/notarized packages require independent
validation. Keep a profile-selection decision table and checksums for now.
An eventual launcher and notarization pipeline belong to Phase 7.

## Classic Fat

A single Classic MacBinary carries both forks with APPL/McIn metadata. Fat should become the general Classic download after both historical launch paths pass. Keep thin MacBinary ZIPs for diagnostics and storage-constrained systems. HFS images support offline test transfers.
