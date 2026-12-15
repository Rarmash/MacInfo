# Original Macintosh transfer disk

A raw 409,600-byte MFS image carries MacInfo with both forks and Finder
identity `APPL/McIn`. It is not a startup disk. Mount it as a second disk
after booting a matching System/Finder disk, or transfer it with a tool
that writes 400 KiB Macintosh media. This image has no Apple system
files, ROM, Disk Copy wrapper, or per-sector tags. Writing it to actual
400 KiB media requires a suitable Macintosh-compatible drive and writer;
copying the image onto a floppy as an ordinary file is not equivalent.

Use the MacBinary produced by the thin 68k build. The host tool validates
its CRC and CODE resource IDs before writing an image.

```sh
python3 platforms/classic-macos/mfs.py build /path/to/MacInfo.bin /path/to/MacInfo-400k.dsk
python3 platforms/classic-macos/mfs.py verify /path/to/MacInfo.bin /path/to/MacInfo-400k.dsk
PYTHONDONTWRITEBYTECODE=1 python3 platforms/classic-macos/test_mfs.py -v
```

The early test wrapper also builds separate MFS images for the three startup probes.
Use the optional `--probe` mode for the Retro68 `APPL/????` probe MacBinaries;
it keeps the generic Finder identity and does not add a bundle flag.

The layout is deliberately restricted to one file on a 400 KiB image:
two zero boot blocks, the volume information and 12-bit allocation map,
a 12-sector flat directory, 391 one-KiB allocation blocks (8 KiB clump),
and two reserved tail sectors. The reserved tail is empty on this transfer
format; it isn't a second MDB. That matches the allocation geometry
reported for Apple-formatted media by [macfs](https://docs.rs/crate/macfs/0.1.0).
There is no HFS conversion. The verifier checks geometry, directory, Finder information, block
chains, free counts, and byte identity of both forks with the source.
The host fixtures use synthetic, non-executable resources. An independent
[mfsjs reader at 2933d52](https://github.com/minorbug/mfsjs/tree/2933d524d55123edf26935dde98a6bebe3622079)
read the fixture's file type, creator, and both forks byte-for-byte; the
reader is not a build dependency.

Mini vMac tests with original ROMs and System/Finder disks mounted this
image and launched MacInfo on the [Phase 6.2 test configurations](../phases/phase-6.2.md#historical-emulation).
On System 1.0, insert the transfer image after Finder appears. Physical
floppy transfer and launch are not verified.

For copying long summaries on System 1.0 or 1.1, make sure the
**startup disk is writable in the guest**. MacInfo can stay on the
separate MFS disk. Finder needs to write its Clipboard file after
Quit and may report a disk-space error when the write actually fails
with write protection. Some Mini vMac builds mount DC42 images
read-only even if the host file is writable. Use a writable copy
supported by your emulator (a raw sector image worked in testing).
Keep the original startup image untouched. See the
[probe and results](../phases/phase-6.2.md#clipboard-handoff-on-system-1x).

Format references:
[Apple, Inside Macintosh Vol. IV, File Manager, pp. IV-160+](https://vintageapple.org/inside_o/pdf/Inside_Macintosh_Volume_IV_1986.pdf#page=171)
and [Apple's MFSLives sample](https://developer.apple.com/library/archive/samplecode/MFSLives/Introduction/Intro.html).
