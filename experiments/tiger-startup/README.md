# Tiger PowerPC startup

Apply the patch in a separate Darwin XTools checkout at
`7e5dec828d2197685950e4651643126e0cf13d36`. The modified ld64 files
and their patch are under the Apple Public Source License 2.0. See
`ld64/APPLE_LICENSE` in the upstream [Darwin XTools repository](https://github.com/iains/darwin-xtools).
The MacInfo probe is MIT-licensed.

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
registration at link time. These probes still need execution on Tiger.
