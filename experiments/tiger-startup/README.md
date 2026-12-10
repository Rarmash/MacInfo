# Tiger PowerPC startup

Apply the patch in a separate Darwin XTools checkout at
`7e5dec828d2197685950e4651643126e0cf13d36`. The modified ld64 files
and their patch are under the Apple Public Source License 2.0. See
`ld64/APPLE_LICENSE` in the upstream [Darwin XTools repository](https://github.com/iains/darwin-xtools).
The MacInfo C and assembly probes are MIT-licensed. MacInfo's changes
to the Apple ld64 code were made on 2026-12-10 and are supplied in the
patch. See the [APSL 2.0 text](APSL-2.0.txt).

```sh
git -C "$xtools_source" apply /path/to/MacInfo/experiments/tiger-startup/xtools-multiple-ppc-stubs.patch
cmake -S "$xtools_source" -B "$xtools_build" -DCMAKE_OSX_ARCHITECTURES=arm64 -DBUILD_TESTING=OFF
cmake --build "$xtools_build" -j 6
export MACINFO_TIGER_PPC_LD="$xtools_build/bin/ld"
```

The original 10.4u PPC object's `__TEXT,__text` relocation at offset
`0x374` is a non-scattered, local `PPC_RELOC_LO16` followed by
`PPC_RELOC_PAIR`. Ordinal 4 points to the existing
`__TEXT,__symbol_stub1` section. The parser drops stub sections from the
normal atom list and tracked just the first stub section. Resolving ordinal 4
through the original section table lets the existing indirect symbol machinery
find the symbol. The split immediates must bind to the synthesized callable
stub. Binding directly to the dylib proxy causes a half-word text relocation
error. The patch passes this provenance to the existing stub pass.

The original 10.4u startup also contains historical JBSR pairs and separate
symbol, PIC-symbol, lazy and non-lazy pointer sections. The two Apple startup
objects share unresolved symbols, but their instructions and relocation tables
differ. The product uses the original SDK 10.4u object for both Tiger slices.
The startup probe covers initialized data, arguments and constructor/destructor
registration at link time. The PPC probe's destructor is registered
through `__cxa_atexit`, which resolves in 10.4u. The app itself has no
such import. These probes still need execution on Tiger.

## Synthetic reproduction

Assemble the project-owned `MultipleStubs.s`. Its second stub section
produces local LO16 and HA16 relocation pairs targeting ordinal 3.
Use the known-good 10.5 startup in this isolated test so any error
comes from the synthetic object.

```sh
"$xtools_build/bin/ppc/as" -arch ppc -o MultipleStubs.o MultipleStubs.s
"$xtools_build/bin/ld" -arch ppc -macosx_version_min 10.5 \
  -syslibroot "$sdk_105" "$sdk_105/usr/lib/crt1.o" MultipleStubs.o -lSystem -o MultipleStubs
"$xtools_build/bin/otool" -rv MultipleStubs.o
"$xtools_build/bin/otool" -tv -Iv MultipleStubs
```

The original linker reports `sectionForNum(3)`. The patched linker
encodes the address shown for `_exit` in the output stub table into the
`lis`/`addi` pair. The separately linked minimal C program reproduces
`sectionForNum(4)` with the original 10.4u startup and succeeds with
the patched linker. The generic PPC startup retains `LC_UNIXTHREAD`
and classic indirect symbols. The patched tools also repacked both
`libef_ppc.a` variants with the existing sorted archive index and
preserved the register-save symbols. Repacked `libgcc.a` archives for both PPC variants retained their sorted index and integer division and remainder symbols.

The next runtime check needs a PowerPC Tiger host (a G3 on 10.4.0
if available) and an Intel Mac with its compatible first Tiger build
of 10.4.4. Run both startup and arithmetic probes, the standalone
AppKit tests and the application on each machine. Record the OS build,
hardware, startup behavior and results independently.
