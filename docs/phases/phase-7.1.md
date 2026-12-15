# Phase 7.1 · Historical Universal Dispatcher

MacInfo **0.7.1 (build 25)**, based on tag `v0.7.0`.
Keep the four Classic and eleven independent OS X/macOS product profiles;
no build profile is removed or silently replaced by the dispatcher.

## What can be assembled

The [Phase 7.0 selector table](phase-7.0.md#routing-matrix) remains the
policy for choosing an existing app. The supported trial bundle carries
native arm64 and x86_64 entry points; the runnable dispatcher is not
made out of the Phase 7.0 kernel entry diagnostics.

`compose_launcher.py` combines genuine prebuilt thin launchers in a
conventional big-endian FAT32 table, in legacy-compatible CPU order and
with architecture-appropriate page alignment. It preserves each
input slice byte-for-byte, rejects duplicates, mismatched Mach-O
types and unsupported entry layouts, and requires dyld and libSystem
load commands to prevent the old freestanding exit probes from
passing as application launchers. It reports entry command and encoded
OS floor separately. Having those commands is necessary, not sufficient
to prove successful historical launch. The output must go through the
normal native signing checks when applicable.

`assemble.py --require-complete` requires all 11 named native apps,
every required CPU slice for each profile, and all five dispatcher
architectures. The ordinary partial assembly remains explicit about
missing profiles. It never uses placeholder executables to satisfy the
check and does not change the original apps' identities.

## Historical tools and media

PPC/PPC64 need a historical compiler capable of emitting Apple Mach-O,
the exact original CRT and the matching target libSystem/SDK. Retro68
is a Classic XCOFF/PEF toolchain, not a Mach-O substitute. The available
modern LLVM built historical Intel objects; it is not evidence that
its linker, SDK or CRT supports all these targets. Do not paper over
mistmatched thread state or ABI with a changed CPU subtype. For PPC64,
verify that the full 64-bit entry address lies in executable `__TEXT`;
a linker which emits only the low half is unusable even if `file`
recognizes its header.

The early CRT recreates `apple[]` after the environment vector. Apple's
[XNU path handoff](https://github.com/apple-oss-distributions/xnu/blob/xnu-123.5/bsd/kern/kern_exec.c#L575-L652)
and [CRT source](https://github.com/apple-oss-distributions/Csu/blob/main/crt.c)
are direct evidence of the ABI. Resolve the loader location from this
startup vector on pre-10.2 when using the corresponding original CRT;
[`_NSGetExecutablePath`](https://github.com/opensource-apple/dyld/blob/master/include/mach-o/dyld.h)
starts at 10.2. Do not fall back to argv[0], the working directory or a
shell. Past probe success on retail Cheetah 4K78 does not establish
full application launch on the 4Q12 product target.

Two original public Darwin 8.0.1 installer images booted under
isolated QEMU TCG 10.0.13, with networking disabled. This establishes
the 32-bit Darwin environment, not full Mac OS X Tiger, Finder, Dock,
Aqua, native PPC64 GUI or Leopard runtime.

| Apple open media | Actual boot machine | Decompressed SHA-256 |
| --- | --- | --- |
| [Darwin 8.0.1 PPC](https://opensource.apple.com/static/iso/darwinppc-801.cdr.gz) | `mac99`, 7400, OpenBIOS; installer text and license reached | `0a51db81c774cf24d1b1aebc28e521ea56c10ba1be8721ec3b5012935e0f094a` |
| [Darwin 8.0.1 Intel](https://opensource.apple.com/static/iso/darwinx86-801.iso.gz) | `pc`, 32-bit x86, SeaBIOS; installer banner reached | `5f68a7a53b5d029ca96bb6c35052ac023bdfd52714a04f56d7ae54c73438939b` |

### Exact inputs still needed for the full OS X/macOS package

Use only lawful/private original installers, link SDKs or already
installed and authorized guest environments. The filenames below are
labels for requested files unless otherwise stated. For old PowerPC,
the existing pinned cross-GCC/XTools setup and profile-specific linker
instructions are in [the build guide](../build.md). More recent
installation media are obtainable through
[Apple's official macOS installer links](https://support.apple.com/en-us/102662);
availability is not a suitable runtime environment by itself.

| Product targets | Link/toolchain input still needed | Boot/runtime input still needed |
| --- | --- | --- |
| `legacy-cheetah` | Owner media `Developer Tools 10.0.dmg`, `osx_100_4k78_install.iso`, and `Mac_OS_X_10.0.4_UpdateCom.dmg.bin` or verified private 4Q12 link sysroot with original `crt1.o`; [exact hashes](../../experiments/cheetah/README.md) | Installed PowerPC Mac OS X 10.0.4 build 4Q12; 4K78 must be updated for that claim |
| `legacy-puma` | Xcode 1.5 (7K571) `MacOSX10.1.5.sdk` with original startup | PowerPC 10.1.5 installed image or compatible retail 10.1 + exact update |
| `legacy-jaguar`, `legacy-panther` | From Xcode 2.5 (8M2558), `MacOSX10.2.8.sdk`, `MacOSX10.3.9.sdk`, and the documented patched linker | Matching 10.2.8 and 10.3.9 PowerPC boot images (or base and exact updates) |
| `legacy-tiger` | Xcode 2.5 `MacOSX10.4u.sdk` with original CRT and matching i386/PowerPC platform tools | Separate compatible PPC Tiger and Intel i386 10.4.4 installations; use model-matched Intel Restore/Install Disc 1 where needed |
| `legacy-leopard` | `MacOSX10.5.sdk` with original CRT, pinned PPC/PPC64 tools and Xcode 9.4.1 (9F2000) Intel compiler | Retail mixed-architecture Leopard installer or installed PPC and Intel Leopard, plus [10.5.8 Combo](https://support.apple.com/en-us/106460) as needed; a verified G5/970 environment for actual PPC64 GUI |
| `legacy-snow-leopard`, `legacy-lion` | Xcode 9.4.1 (9F2000) with SDK 10.13 and original Clang/ld (`libarclite` for Lion) per existing profile | Compatible Intel Snow Leopard 10.6.8 and Lion 10.7.x installs; test Snow Leopard i386 and x86_64 separately |
| `legacy-intel`, `big-sur`, `modern` | Existing pinned free CI toolchains; not missing for builds | Actual 10.13–10.15/11/12 boundaries on eligible Intel or Apple Silicon hosts, where supported; current CI hosts are newer |
| Classic native PPC (only if revisiting the combined file) | Existing portable Classic toolchain retained | Lawful 4 MiB Power Macintosh 6100 ROM dump and a bootable matching System 7.1.2 with Enabler (alternate verified model/media over claims); original 128K/System 1.0 remains separate required control |

No missing proprietary SDK, boot image or ROM is included in source or
CI artifacts. The independently preserved MFS and HFS products remain
the Classic defaults. Phase 7.0 proved only the compact side of a
combined Classic file, with reduced observed headroom and no verified
native PPC UI; this phase does not ship that combination.

## Real product and signature experiment

The first real payload run showed an on-screen window, one surviving
instance across reopen and a clean quit, but the outer `execv` wrapper
did not become frontmost and Launch Services reported no usable outer
PID. The native modern GUI path now asks Launch Services to open the
exact selected helper bundle, activates it and requests reuse of the
same instance. The C exec path remains for explicit command-line
arguments, translated x86_64 (to preserve the chosen slice), or
historical builds. Older standalone launcher builds do not need an
AppKit dependency. The outer identifier is not substituted for the
helper's own identity.

The native test stages a real Modern Release app, verifies the initial
inventory, checks nested signatures (all slices, strict), and stores
nested bytes, CodeDirectory hashes and entitlement digests. It signs
only the outer envelope ad hoc, verifies again, archives with `ditto`,
restores, compares the nested evidence, then rejects a modified sealed
resource. The original source app is not re-signed. An ad hoc result
is neither Developer ID distribution nor Gatekeeper acceptance or
notarization. See Apple's [TN2206](https://developer.apple.com/library/archive/technotes/tn2206/_index.html).

The native GUI observer uses [NSWorkspace's exact URL open API](https://developer.apple.com/documentation/appkit/nsworkspace/openapplication%28at%3Aconfiguration%3Acompletionhandler%3A%29)
on a disposable restored copy, with substitution and prompts disabled.
It observes the actual helper's executable and PID, visible normal
window and frontmost/activation state where exposed, bundle identity,
repeat-open process count and polite termination. No Accessibility,
Screen Recording, policy override or user credentials are requested.
Opening/reopening via Launch Services is separate from looking at a real
Finder click, visual Dock icon, custom Apple-event handlers or UI
behavior on an older OS. The About test exercises the real MacInfo
menu within the hosted app rather than pretending a fixture is the
About panel.

The modern prototype remains the natively testable variant. Keep
per-era independently verified apps as the supported fallback for 1.0
until the five entry slices, real historical payloads and Launch
Services identity paths have passed exact target machines. Do not
substitute a broad automated build matrix for those runtime results.
