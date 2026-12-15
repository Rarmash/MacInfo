# Historical Intel portable build (static evidence)

This optional research lane builds the actual shared MacInfo application
for Snow Leopard i386/x86_64 and Lion x86_64. It does not replace the
supported Xcode 9.4.1 recipe, execute the original Intel Mach-O tools on
Linux, or demonstrate runtime on a historical OS.

- Use the exact private Xcode 9.4.1 Developer layout and SDK 10.13
  described in the Phase 7.2 report. Keep SDKs and tools private.
- Use Clang 19.1.7 and the cctools-port source pin
  `c35ae64bd760bdee107c3bd10b2d04db48468553`. Apply
  `ld64-tbd-v3.patch` with `git apply --unidiff-zero` in a separate checkout and rebuild ld64 (including
  its parsers subdirectory). The patch is against the prior port from
  Phase 7.1, under its upstream license. It accepts the v3 headers
  needed by this macOS 10.13 closure while preserving parent umbrellas,
  architecture-filtered clients, re-exports, weak and TLS symbols.
  Unsupported syntax is not silently stripped from the source stubs.
- Run `build.sh PORTABLE-CLANG PORTABLE-LD64 XCODE-DEVELOPER CLANG-RESOURCE-DIR NEW-OUTPUT`.
  Preserve the source SDK and output separately. The availability wrapper
  delegates to the original Xcode runtime's macOS version comparison
  rather than importing a platform check from a later OS.

Validate actual Mach-O load commands and imports, not just filenames:
Snow Leopard slices encode 10.6 and Lion x86_64 encodes 10.7. All three
use LC_UNIXTHREAD and the supplied CRT 10.6, not LC_MAIN or chained
fixups. Metal remains a weak dependency on the applicable x86_64 builds.
The Lion slice uses ARC with the supplied arclite. Package only the
MacInfo executable and its project resources in the product; never
include the original toolkit or SDK.
