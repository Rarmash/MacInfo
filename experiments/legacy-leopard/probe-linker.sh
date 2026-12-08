#!/bin/sh
# Isolate Darwin assembler and linker validation from compiler frontend validation.
set -eu
[ "$#" -eq 3 ] || { echo "Usage: $0 XTOOLS_BIN SDK NEW_OUTPUT_DIRECTORY" >&2; exit 2; }
tools=$1
sdk=$2
case "$tools:$sdk" in /*:/*) ;; *) echo "Use absolute paths." >&2; exit 2 ;; esac
mkdir "$3"
cd "$3"
cat > Main.s <<'SOURCE'
.text
.globl _main
_main:
    li r3,0
    blr
.data
.long 0x01234567
SOURCE

for slice in ppc ppc64; do
    "$tools/$slice/as" -arch "$slice" -o "$slice.o" Main.s
    "$tools/ld" -arch "$slice" -macosx_version_min 10.5 -syslibroot "$sdk" \
        "$sdk/usr/lib/crt1.o" "$slice.o" -lSystem -o "$slice"
    file "$tools/$slice/as" "$tools/ld" "$slice"
    "$tools/otool" -hv "$slice"
    commands=$("$tools/otool" -l "$slice")
    printf '%s\n' "$commands"
    printf '%s\n' "$commands" | grep -q LC_UNIXTHREAD
    "$tools/otool" -s __DATA __data "$slice"
    "$tools/otool" -L "$slice"
    "$tools/nm" -m -u "$slice"
done
