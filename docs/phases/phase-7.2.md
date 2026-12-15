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
