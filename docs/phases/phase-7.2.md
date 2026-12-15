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
