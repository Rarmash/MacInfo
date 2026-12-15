# Classic / Mach-O co-existence witness

Use project-owned artifacts only for the transfer disk. Inputs are a
Classic Fat MacBinary and any structurally valid project-owned Mach-O
(for the reported experiment, the 4,096-byte PPC entry diagnostic from
[universal-bootstrap](../universal-bootstrap)). Requires hfsutils and
Python 3 on the host.

```sh
sh experiments/classic-hybrid/create-hybrid.sh hybrid.dsk /path/to/ClassicFat.bin /path/to/exit-ppc
```

With a lawful System 7.0.1 guest, mount that HFS image. Open
`MacInfo.app:Contents:MacOSClassic`, select `MacInfo` and choose Finder's
File > Make Alias. Move the alias to the volume root, double-click it
and verify the Classic inspector and Quit. Eject cleanly, reboot, and
repeat from the saved copy. Do not initialize a disk offered by Finder
during a negative-control run. Then verify:

```sh
sh experiments/classic-hybrid/verify-hybrid.sh hybrid.dsk /path/to/ClassicFat.bin /path/to/exit-ppc
```

HFS records the Alias Manager resource and both Classic forks; the
entire unchanged Mach-O is a separate data fork. The alias is not a
symlink or the Mach-O entry point. Copying an alias file alone to another
volume does not transport its target. This fixture does not establish
POSIX execute permission, HFS+ behavior or Mac OS X Finder launch, and is
not an OS X application artifact or a signed package.
