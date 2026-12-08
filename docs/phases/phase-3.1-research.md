# Portability notes for OS X 10.7–macOS 10.12

This is an inventory for a future phase. The current deployment target stays at macOS 10.13.

- Keep ARC for the x86_64 Lion-or-later path where the compiler and target runtime support it. An i386 or Snow Leopard effort must review the Objective-C runtime, compiler support libraries, property synthesis and ownership, and may need a narrower manual-memory-management boundary. [Apple 64-bit transition guide](https://developer.apple.com/library/archive/documentation/Darwin/Conceptual/64bitPorting/indications/indications.html)
- Auto Layout dates to Lion, but current split-view controllers and convenience controls arrived later. Audit each used AppKit symbol against the actual target SDK. Replace unavailable view-controller conveniences with frame/autoresizing layouts, ordinary NSSplitView and compatible NSTextField setup where needed.
- Metal arrived on macOS with El Capitan and individual methods arrived later. Earlier targets need a build that excludes the Metal framework and can rely on CGL/IOKit. Audit disk and display APIs against the old headers. Preserve HFS+ as an independent volume type.
- Recheck linking with the appropriate historical Xcode and SDK, including compiler language features, Objective-C ABI, Mach-O version commands, signatures and deployment support. Verify launch on a matching OS separately from modern emulation or CI. GitHub's hosted Xcode inventory is not a permanent archive. [Apple Xcode support matrix](https://developer.apple.com/xcode/system-requirements/)
