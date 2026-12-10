# Panther and Jaguar probes

Cross-link the checked-in AppKit/ABI probe with either SDK. Use the same
GCC and patched linker as the product. The example uses Panther and can
also run with the Jaguar variables and deployment flag 10.2.8.

```sh
sdk="$MACINFO_PANTHER_SDK"
minimum=10.3.9
output="$PWD/build/phase-4.2/AppKitProbe"
mkdir -p "$(dirname "$output")"

"$MACINFO_PPC_GCC/xgcc" -B"$MACINFO_PPC_GCC/" -B"$MACINFO_PPC_XTOOLS/" \
  -m32 -mcpu=powerpc -mno-altivec -mlong-double-64 -std=gnu99 \
  -fnext-runtime -O0 -isysroot "$sdk" -mmacosx-version-min="$minimum" \
  -c experiments/panther-jaguar/Probe.m -o "$output.o"
"$MACINFO_TIGER_PPC_LD" -arch ppc -macosx_version_min "$minimum" -no_uuid \
  -syslibroot "$sdk" "$sdk/usr/lib/crt1.o" "$output.o" \
  "$MACINFO_PPC_GCC/libef_ppc.a" "$MACINFO_PPC_GCC/libgcc.a" \
  -framework Cocoa -framework ApplicationServices -framework IOKit \
  -framework OpenGL -lSystem -o "$output"
PATH="$MACINFO_PPC_XTOOLS:$PATH" \
  scripts/verify-leopard-slice.sh "$output" ppc "$minimum"
```

Use a native PowerPC installation to execute the probe. For the other
probes, `scripts/test.sh legacy-panther` and `scripts/test.sh legacy-jaguar`
produce startup, arithmetic and standalone provider test executables.
