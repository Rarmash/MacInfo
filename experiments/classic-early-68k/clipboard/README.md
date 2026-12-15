# Early Finder Clipboard handoff probe

This is a standalone 68000 application, not a MacInfo build. It uses
`ZeroScrap`, `PutScrap` and `GetScrap` to replace the Clipboard with a
fixed TEXT payload and check its byte count, then waits 110 ticks and
exits. It has no window, menu or MacInfo dependencies. The optional
debugger trace is a stack record bracketed by `ASCP` and `PRBE`; no
changes to the emulator are needed to reproduce the visible result.

With the same Retro68 prefix as the early MacInfo build, from the
repository root:

```sh
cmake -S experiments/classic-early-68k/clipboard -B build/clipboard-probe \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY \
  -DRETRO68_ROOT="$RETRO68_ROOT" \
  -DCMAKE_TOOLCHAIN_FILE="$RETRO68_ROOT/m68k-apple-macos/cmake/retro68.toolchain.cmake"
cmake --build build/clipboard-probe
for size in 24 869; do
  python3 platforms/classic-macos/mfs.py build --probe \
    "build/clipboard-probe/Probe${size}.bin" \
    "build/clipboard-probe/Probe${size}-400k.dsk"
done
```

1. Boot Mini vMac from your own System 1.0 or 1.1 disk. Insert the
   probe's separate transfer disk (on 1.0, after Finder appears).
2. On that disk, double-click **Probe869**. Wait for Finder to return,
   then choose **Edit > Show Clipboard** when available. With a
   write-protected startup disk, Finder can briefly receive the text
   before its save attempt fails. It shows a disk-space alert and then
   loses the payload. **Probe24**, tested from a fresh boot, did not
   show the alert.
3. Repeat with a writable working copy of the same startup disk. Keep
   the probe on the separate disk. There should be no save alert;
   Finder can display the text beginning with `CLIP-PROBE|`. If your
   Mini vMac build supports writable raw 400 KiB disks but mounts
   Disk Copy 4.2 (DC42) images read-only, use a raw sector copy of the
   startup disk or a build that supports writing the DC42 image. Do
   not change the original system image. Repeat from a fresh boot so
   the previous Clipboard does not influence the result.

The original 128K test held all 869 bytes in memory (`PutScrap=0`,
`GetScrap=869`) before Quit. The same read-only failure was observed
on a 512K with System 1.1. On the 128K with System 2.0 the same long
payload reached Finder without the failing disk-write sequence.
Observed payload sizes are test points, not a documented cutoff.

For the exact File Manager result and MacInfo tests, see the
[Phase 6.2 report](../../../docs/phases/phase-6.2.md#clipboard-handoff-on-system-1x).
