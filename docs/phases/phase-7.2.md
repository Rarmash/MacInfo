# Phase 7.2 — Historical Dispatcher Completion

**In progress.** Baseline: v0.7.1, build 25. Target: 0.7.2,
build 26. All 15 standalone profiles remain supported by the build
layout; adding a launcher slice does not replace any profile. The
current two-slice dispatcher and separate Compact MFS/Classic Fat HFS
distribution are still the tested fallback.

## Leopard, then Tiger

| Lane | Ingredients for original Apple link | Real runtime evidence required |
| --- | --- | --- |
| Leopard i386, x86_64, PPC and PPC64 | Apple Xcode 3.1.4 (9M2809; `xcode314_2809_developerdvd.dmg`), or original GCC and cctools packages from that release plus a complete `MacOSX10.5.sdk` with headers, link libraries, original `crt*.o` and symlinks | Authorized universal 10.5.x retail media or clean Intel and PowerPC installations. Use 10.5.0 to verify a 10.5.0 floor; 10.5.8 is a separate control. PPC64 needs a suitable G5 environment. |
| Tiger i386 and PPC | Xcode 2.5 (8M2558), `MacOSX10.4u.sdk` and original GCC 4.0.1 and cctools | PPC retail Tiger; separately, Intel 10.4.4 Install/Restore Disc 1 for a matching model, or corresponding authorized installations. The open Darwin 8 media is a separate startup control, not retail Tiger. |

Keep third-party Apple inputs private and outside Git, Actions and
distributed artifacts. Original media alone does not grant authorization
to execute on arbitrary host hardware: check the terms and eligibility
of the intended environment before retail OS tests. No use of the
owner's Mac, paid hosts or modern CI emulating a retail historical result.

For each slice, collect compiler/assembler/linker versions, source
revision and SDK/CRT hashes, exact deployment flags, CPU type/subtype,
endian order, LC commands, linked dylib versions and undefined imports.
Record an original Apple executable from the same guest as control.
In the real guest, distinguish kernel rejection, dyld load/bind failure,
CRT handoff to main, payload selection and payload launch. Verify the
real helper app under Finder separately from command-line process
startup. Record activation, reopen/relaunch, About, Apple events, and
Quit separately. Do not mix these with a static build pass.

Keep modern Intel activation covered if lowering the x86_64 floor. A
plain historical C launcher does not inherit the 7.1 Launch Services
bridge. A single FAT entry per CPU must support the new floor without
regressing modern Intel; otherwise keep the validated modern and
historical entries in separate packages. Do not select a second
same-architecture slice by relying on lipo or Finder.

## Initial static control

The FAT32 composer now reports every LC_UNIXTHREAD record's flavor and
32-bit word count and refuses empty/truncated thread-state records. It
does not rewrite state or judge whether a given historical kernel accepts
it. This preserves the ability to compare original and newly linked
binaries without silently treating them as interchangeable.

| Existing binary re-inspected in Phase 7.2 | Flavor / words | Evidence |
| --- | ---: | --- |
| Apple Darwin 8.0.1 i386 `/bin/ls` | `0xffffffff` / 16 | Original guest binary/control |
| Phase 7.1 i386 dispatcher, current linker with original Darwin CRT | `0x00000001` / 16 | Prior historical guest rejected with status 126 |
| Phase 7.1 i386 lab copy, same code and dynamic linkage | `0xffffffff` / 16 | Prior guest reached the real C selector and returned 69 (unsupported standalone Darwin), not Finder or payload execution |
| Phase 7.1 default and classic linker x86_64 Leopard probes | `0x00000004` / 42 each | 10.5.0 encoded, static only |

The Apple [Leopard-era Libc header](https://github.com/apple-oss-distributions/Libc/blob/Libc-498/include/stdlib.h#L241-L259)
does declare the Darwin extension variant of realpath. The static
probes reference that symbol; it is not a proven Leopard incompatibility.
Confirm actual imports against the candidate guest's architecture-specific
libraries and dyld. The i386 lab copy is not a shipping fallback. No
historical retail launch is asserted by this initial work.

Original Apple PPC assembler accepted all three dispatcher sources
compiled to assembly by Apple GCC. In the initial standalone Darwin 8
PPC trial, original Apple ld then reported missing
`_fprintf$LDBLStub` and `_printf$LDBLStub`. The real C launcher now
writes its plain status strings with non-variadic stdio, preserving the
output and exit codes. A separate static i386 rebuild against the
original Darwin CRT confirmed `_fputs` and no printf-family imports;
its newer linker still encodes flavor 1/count 16. The stdio change
does not by itself resolve that independent i386 startup mismatch.

### Native PowerPC startup on public Darwin 8

The corrected dispatcher at `5068326` compiled and linked inside the
PowerPC Darwin 8.0.1 guest with original Apple PPC-hosted GCC 4.0
`cc1`, `as`, `ld`, CRT and libSystem. No source-to-assembly or
Mach-O rewrite was applied. Default long-double ABI was retained.
The real launcher reached its unsupported-OS branch and returned 69,
as expected with standalone Darwin ProductVersion 8.0. This verifies
historical process startup, not Mac OS X Finder or real payload launch.

The 21,628-byte output has generic PowerPC CPU subtype, LC_UNIXTHREAD,
no LC_MAIN and no deployment-floor command. SHA-256:
`8a27d0d7719b1aa4ccac8cb31b4743c36b53d2829cc44a304213c60d69314bb0`.
Apple GCC used `-std=gnu99 -nostdinc -Os -mcpu=powerpc -mno-altivec
-fPIC -DMI_LEGACY_APPLE_VECTOR=1` with the original guest GCC, Libc and
kernel headers. Apple `as -arch ppc` assembled each source; Apple
`ld -arch ppc` linked the original `/usr/lib/crt1.o`, three
project objects and original `/usr/lib/libSystem.B.dylib`.
The corresponding all-original i386 trial did not reach the compiler:
one guest panicked during TSC calibration and a retry remained at the
bootloader. Do not conflate this with the earlier i386 modified-state
A/B experiment.

### Leopard SDK and original tools inspected

Xcode 3.1.4 (9M2809) was supplied and its original image verified by
size and SHA-256. The disk image contains original `gcc4.0.pkg`,
`DeveloperToolsCLI.pkg` and `MacOSX10.5.pkg`. The GCC driver and
cc1 (Apple build 5493), assembler wrapper and ld64-85.2.1 / ld_classic
have i386 and PPC7400 **host** slices. Both import host libSystem
111.0.0 (Darwin 8 uses 88). Exact imports such as
`_getrlimit$UNIX2003` (cc1) and `_open$UNIX2003` (linker) are absent
on both tested Darwin 8 architectures. The original Apple Leopard
tools therefore still need a matching authorized Leopard Intel or
G4+ build environment; replacing a guest's libSystem is not the plan.

Independent static cross-build: Clang 19 targeted i386 and x86_64 at
10.5.0 with the authentic Leopard headers; a portable ld64 linked
the three real dispatcher objects and the original `crt1.10.5.o`
and `libSystem.B.dylib` from that SDK. No modern SDK stub was used.
This is not execution of the original Xcode tool binaries.

| Slice | Bytes | LC_UNIXTHREAD flavor / words | SHA-256 |
| --- | ---: | --- | --- |
| i386 | 13488 | 1 / 16 | `d245ad61670fbcfddf37c2db2033c9dcc6c8a04f3665c3afade400840cf57734` |
| x86_64 | 13648 | 4 / 42 | `5860ec47abf68fbd789d13c921988b837e5a980e231db210dd44d1ff1ab1efe5` |

Both encode 10.5.0. The exact SDK library exports
`__NSGetExecutablePath` and `_realpath$DARWIN_EXTSN` on both Intel
slices. This resolves the static symbol question but is not a loader
or Finder result. Neither cross-built slice is a shipping replacement
for the existing native launcher.

### Tiger SDK control

The supplied Xcode 2.5 (8M2558) image also passed size and SHA-256
verification. Extracted `MacOSX10.4u.sdk` and inspected its Apple GCC
and CLI packages. Both i386 and PPC host slices are present in the
original compiler and linker and record libSystem 88.3.4; their exact
startup/import compatibility with public Darwin 8.0.1 is not yet proven.

With the restored SDK-relative header links, Clang 19 and portable
ld64 built the real i386 C launcher using the original Tiger CRT and
libSystem. The portable linker rounded the requested 10.4.4 target
to an encoded 10.4.0, warned about the mismatch and emitted thread
flavor 1/count 16. The 14,152-byte result (SHA-256
`109f3e3df01b9d17d1dc77d18af7b6d331c3e5e2f8419b14555f52098cd3bd31`)
is static research only, not a shipping executable or Tiger runtime
evidence. The original-tool and retail checks remain open.

### Supplied Leopard 10.5.0 installation media

The supplied 6,796,390,392-byte DMG was identified without transferring
or retaining a full local copy. Bounded reads of the UDIF block map
and HFS+ catalog returned the actual
`System/Library/CoreServices/SystemVersion.plist`: Mac OS X 10.5
(build 9A581); `OSInstall` is present and `ServerVersion.plist` was not
found. Provider SHA-256 metadata is not an independent full-image
verification. This records the version, not a successful boot.

The [retail license, section 2A](https://macdailynews.com/wp-content/uploads/2008/04/welcome_to_leopard.pdf#page=73)
specifies Apple-labeled hardware. No authorized, eligible historical
Apple host has been established under this phase's constraints. The
DVD alone does not unblock original-tool or Finder testing in the
current environment. Preserve the existing fallback package and the
separate Classic products rather than treating static results as runtime.

The actual DVD's `/usr/lib/dyld` was extracted read-only via range
requests. Its LC_UNIXTHREAD records (flavor / words) are PPC7400
1/40, PPC64 5/76, i386 1/16 and x86_64 4/42. The Intel records match
the separately linked Leopard candidates' flavor and word count;
the i386 result differs from the older standalone Darwin 8 control.
This is comparative binary metadata, not execution evidence.

The actual DVD libSystem.B.dylib also carries four native slices. For
each Intel candidate, all 25 undefined symbol names appear among the
external definitions in the corresponding DVD libSystem slice. This
rules out a missing symbol in that static comparison; it does not
exercise binding, CRT handoff, or dependencies in an installed system.

## Dispatcher builds and modern GUI handoff

The actual dispatcher C sources compile for both PPC and PPC64 with
Apple GCC 4.0 build 4061 running in the public PowerPC Darwin 8 guest
and the supplied Leopard SDK headers. The final cross-link uses
portable cctools and Apple's Leopard SDK `crt1.o` and libSystem.
It is not a run of the Xcode 3.1.4 linker and is not Leopard runtime.

The pinned Linux port (`c35ae64bd760bdee107c3bd10b2d04db48468553`)
writes a 32-bit thread record structure inside its PPC64 specialization
of `HeaderAndLoadCommands.hpp`. Change the PPC64 specialization's
`macho_thread_command<ppc::P>` to `macho_thread_command<ppc64::P>` and
rebuild the public port for this research lane. This changes link-time
encoding, not the finished binary. The uncorrected link placed SRR0
outside mapped text. The composer now independently rejects wrong
PowerPC flavor/count and any SRR0 outside an executable, file-backed
Mach-O segment. Use the original Apple tools on an eligible vintage
environment where available; no patch of a proprietary linker is needed.

| Real candidate | Build lane | Size | Entry evidence |
| --- | --- | ---: | --- |
| PPC Leopard | Apple GCC + SDK / portable link | 18,480 B | flavor 1/count 40, SRR0 0x23d0 |
| PPC64 Leopard | Apple GCC + SDK / corrected portable link | 18,104 B | flavor 5/count 76, SRR0 0x10000129c |
| x86_64 Leopard, external bridge variant | Clang 19 + original Leopard CRT/SDK / portable link | 13,720 B | flavor 4/count 42, all 25 imports present in DVD libSystem |

The historical x86_64 entry and modern AppKit code now have separate
build inputs. A package with this entry includes a signed
`Contents/MacOS/MacInfoGUIBridge`. At 10.15+ a native GUI invocation
executes that exact bundled bridge with the already selected and
validated payload. The bridge uses the same exact-URL Launch Services
implementation, without running-app substitution. Explicit arguments,
translated x86_64 and earlier OS versions use direct exec as before.
A missing bridge on the modern GUI route is an error, not a second or
silent launch. Packaging and signing keep the child apps unchanged.
The default standalone modern launcher remains available. A five-slice
envelope does not establish that its PPC and i386 slices reach earlier
release floors, that the 11 profiles exist within it, or that it boots.

For public repositories, [GitHub lists free standard macOS Intel runners
for macOS 15 and 26, and standard arm64 runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#standard-github-hosted-runners-for-public-repositories).
They verify the current runner's architecture, builds, current-host
launch, GUI if exposed, and signing. They do not provide Leopard,
Tiger, 32-bit Intel or native PowerPC. Do not copy SDKs or old OS media
into Actions to simulate a historical runtime result. See the Phase 8
backlog for historical settings not executed in this phase.

### Additional real payload builds

The Tiger i386 bundle is the compiled four-source Objective-C product,
with the original Xcode 2.5 10.4u headers, CRT and runtime support.
Its bundle records a 10.4.4 minimum; the portable linker normalized the
binary minimum to 10.4.0. This platform is not declared runtime-verified.
The checked-in Tiger build recipe now looks up the original SDK's
`i686-apple-darwin8/4.0.1/libgcc_static.a` rather than the Leopard path.

The same real product sources were cross-linked separately for Leopard
i386 and x86_64 from the 10.5 SDK and correct CRT. The portable i386
link requires the original SDK static GCC helper archive for
`__udivdi3`; the x86_64 product does not. This checks native payloads,
not just the dispatcher or diagnostic applications.

### Additional supplied link inputs

The Cheetah sysroot identifies itself as 10.0.4 build 4Q12 and has its
original PPC CRT, libSystem, Cocoa and IOKit. The Puma 10.1.5 SDK has
the original PPC CRT and link library. Exact per-OS toolchain and
runtime requirements still apply; presence of these files is not a
successful product link or a boot.

The minimal Xcode 9.4.1 kit and SDK supplement have different archive
roots. Place the minimal kit under `Xcode.app/Contents/Developer` and
the supplement at the app's original relative paths. This makes the
versioned SDK symlink resolve to its genuine `MacOSX.sdk` directory,
with SDKSettings version 10.13 and the original `crt1.10.6.o`. The
original version plist identifies 9.4.1 / 9F2000. Both strong private
dependencies of ld, libtapi and libswiftDemangle, resolve in the
toolchain's usr/lib; LTO is not part of this configuration.

The historical script now validates this exact compiler layout rather
than requiring modern Xcode's unused xcodebuild in a minimal kit.
Running the original Intel Mach-O tools still requires a compatible
macOS environment. No SDK or historical system libraries enter this
repository or CI artifacts.

### Snow Leopard and Lion cross-build evidence

The supplemented SDK layout resolved all 3,288 SDK symlinks checked in
the supplement and supplied the original Intel CRT and mandatory ld
libraries. The Linux native clang cannot execute Apple's Intel Mach-O
linker, and the installed LLVM linker cannot build i386. The
[portable research lane](../../experiments/legacy-intel-linux/README.md)
therefore uses Clang 19.1.7 with a source-side TAPI v3 reader extension
for the existing cctools port. It preserves re-exports, umbrella and
client constraints from the actual stubs instead of dropping those
fields or replacing SDK libraries. The compiler availability shim
calls the original Xcode runtime macOS version query; no post-target
availability symbol is left unresolved.

| Actual product slice | Encoded floor | Size | SHA-256 |
| --- | --- | ---: | --- |
| Snow Leopard i386 | 10.6.0 | 72152 | `9eacd47f90383231cdca15b18331c1c628ace0e517880de1a5850416573dd628` |
| Snow Leopard x86_64 | 10.6.0 | 86072 | `eaee9f0c8735b89a50bf9098a446d7096e47a07ea3b80cbc6390072c0503e9da` |
| Lion x86_64 | 10.7.0 | 126440 | `db9c60d1972d3875b9a34f6c1c8a0e9d6c4058a62f683647daad745b4a61447b` |

Verified LC_UNIXTHREAD, original CRT and weak Metal linkage where
applicable. These are native product slices, not runtime fixtures.
The static five-architecture packaging exercise now includes candidates
for seven of 11 profiles; Leopard and Tiger are still partial payloads.
The outer PPC/i386 dispatcher floors in that candidate remain 10.5, so
the presence of older payloads would not certify their launch. Neither
this ZIP nor the Snow Leopard or Lion candidates have historical
runtime verification. The existing per-profile build paths all remain.

## Completion: one static MacInfo.app

The unsigned build-26 prototype contains one FAT32 dispatcher and **all
11 native product groups**. The stricter gate verifies every launcher
slice, its CPU/subtype and startup command, exact payload CPU coverage,
bundle versions, the external modern GUI bridge, and the declared
dispatcher floors. It refuses to pass a later encoded floor off as an
older one. The four Classic standalone products are not embedded and
remain unchanged as distribution options.

| Dispatcher CPU | Declared package floor | Encoded floor | Startup input |
| --- | --- | --- | --- |
| PPC | 10.0.4 | None (original ld) | Native Apple GCC/as/ld with exact 4Q12 CRT and libSystem |
| PPC64 | 10.5 | 10.5.0 | Original Leopard SDK/CRT; repaired portable cross-link |
| i386 | 10.4.4 | 10.4.0 | Exact Tiger 10.4u SDK/CRT; portable linker rounds the encoded patch component |
| x86_64 | 10.5 | 10.5.0 | Original Leopard SDK/CRT; modern GUI uses separate bridge |
| arm64 | 11.0 | 11.0.0 | Native hosted build; modern GUI uses separate bridge |

The Tiger Intel selector explicitly refuses versions earlier than
10.4.4. This candidate uses i386 thread flavor 1/count 16 as found in
the actual Xcode 2.5 Intel tools and supplied 10.4u SDK. Earlier public
Darwin 8.0.1 used a different layout; the previously observed
modified-state lab binary is **not** this launcher. Exact retail
10.4.4 runtime remains Blocked.

| Payload | Actual executable slices | Executable bytes |
| --- | --- | ---: |
| Cheetah | PPC | 58,936 |
| Puma | PPC | 48,884 |
| Jaguar | PPC | 49,632 |
| Panther | PPC | 53,520 |
| Tiger | PPC + i386 | 123,644 |
| Leopard | PPC + PPC64 + i386 + x86_64 | 270,748 |
| Snow Leopard | i386 + x86_64 | 163,896 |
| Lion | x86_64 | 117,056 |
| Legacy Intel | x86_64 | 116,768 |
| Big Sur | x86_64 + arm64 | 1,411,168 |
| Modern | x86_64 + arm64 | 1,345,968 |

### Remaining PPC build fixes

The actual GUI payloads for all PowerPC eras were compiled with the
pinned Linux-host GCC 16.1 frontend and exact older Apple headers, not
substituted with probes. Cheetah and Puma use the existing early
portability conditions; for this newer GCC-only lane
`-D__FP__=1` prevents obsolete CarbonCore fp.h from redeclaring
the same classifications as the SDK's own math.h. No headers were
edited. Link matching static GCC runtime helpers and the original
CRT/framework stubs per target; the final PPC applications do not
depend on a private dynamically loaded GCC runtime. The legacy UI now
decodes its few non-ASCII strings explicitly, preserving the original
glyphs and avoiding the older GNU frontend's ASCII CFString flag.

For Tiger and Panther, apply the existing
[full XTools multiple-stub patch](../../experiments/tiger-startup/README.md)
to the separately configured cctools-port source. The two context
differences in its parser are the declaration and initializers of
`_stubsSectionNum` and `_stubsMachOSection`: remove those two stale
members and initializers while preserving the portable branch's
other members (including `_ignoreMismatchPlatform`). Apply the rest
of the patch unchanged, including fixup metadata and stub pass, and
**clean-rebuild the whole ld64 tree**, not just the parser, after
changing the Fixup layout. Mere acceptance of a second stub section
is insufficient. On the final Tiger/Panther programs an independent
read of all 89 PPC stubs confirmed the reconstructed addresses land
on valid aligned entries in their actual lazy-pointer sections.
The original-Apple-linker comparison for these GUI payloads did not
produce usable applications in the Darwin control guest; do not
conflate that with the successful portable proof.

Older payloads were linked with build-debug paths omitted; the same
was done in the Lion link for the arclite path. This does not rewrite
CRT or final thread state. Uploaded product output includes no SDK,
boot image, or tool binary.

### Independent checks and boundaries

Two complete ZIP assemblies matched byte for byte. Archive CRC,
manifest, executable modes and the strict matrix gate passed; 21
portable packaging tests and the C selector/Mach-O boundary tests
passed. The delivered full static ZIP is **1,994,232 bytes**, SHA-256
`b17ebadf81ce53c16948d0e384ad17461b26a1f476b8ef0e2d55dfc1d3a5a003`.
The actual native hosted modern-only bridge test separately verified a
visible activated window, reuse on reopen, graceful Quit, and ad-hoc
signing round trip with unchanged child bytes. It is not a signature
or launch result for the full five-slice distribution.

All retail historical runtime and Finder rows remain as **Blocked**
in the [Phase 8 backlog](../compatibility/phase-8-qa.md#deferred-phase-72-historical-dispatcher-checks).
This closes the static build/packaging goal only; no merge, tag,
GitHub Release, or Phase 8 testing is implied.
