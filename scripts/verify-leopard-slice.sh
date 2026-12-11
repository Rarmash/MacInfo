#!/bin/sh
set -eu
binary=$1
slice=$2
deployment=${3:-10.5}
case "$slice" in
    i386) cpu=I386; metadata=__module_info; magic=cefaedfe ;;
    x86_64) cpu=X86_64; metadata=__objc_imageinfo; magic=cffaedfe ;;
    ppc) cpu=PPC; metadata=__OBJC; magic=feedface ;;
    ppc64) cpu=PPC64; metadata=__objc_imageinfo; magic=feedfacf ;;
    *) exit 2 ;;
esac
header=$(otool -arch "$slice" -hv "$binary")
commands=$(otool -arch "$slice" -l "$binary")
dependencies=$(otool -arch "$slice" -L "$binary" | sed '1d')
imports=$(nm -arch "$slice" -m -u "$binary")
printf '%s\n%s\n%s\n%s\n' "$header" "$commands" "$dependencies" "$imports"
printf '%s\n' "$header" | awk -v cpu="$cpu" '$2 == cpu && $3 == "ALL" && $5 == "EXECUTE" { ok=1 } END { exit !ok }'
printf '%s\n' "$commands" | awk -v metadata="$metadata" '
    $2 == metadata { abi = 1 }
    $1 == "cmd" && $2 == "LC_UNIXTHREAD" { entry = 1 }
    $1 == "cmd" && $2 ~ /^LC_(MAIN|BUILD_VERSION|DYLD_CHAINED_FIXUPS|DYLD_EXPORTS_TRIE|RPATH)$/ { bad = 1 }
    END { exit !(entry && abi && !bad) }
'
thin=$(mktemp)
trap 'rm -f -- "$thin"' EXIT
info=$(lipo -info "$binary")
if [ "${info##* is architecture: }" = "$slice" ]; then
    cp "$binary" "$thin"
else
    lipo -thin "$slice" "$binary" -output "$thin"
fi
[ "$(od -An -tx1 -N4 "$thin" | tr -d '[:space:]')" = "$magic" ]
if printf '%s\n' "$dependencies" | grep -Eq 'Metal|Swift|@rpath|^[[:space:]]*/(Users|Applications)/' ||
   printf '%s\n' "$imports" | grep -Eq '_objc_(retain|release|storeStrong|autoreleasePool(Push|Pop))([[:space:]]|$)'; then
    printf '%s has unexpected runtime imports.\n' "$slice" >&2
    exit 1
fi
if [ "$slice" = ppc ]; then
    disassembly=$(otool -arch ppc -tv "$binary")
    if printf '%s\n' "$disassembly" |
       grep -Eq '^[0-9a-f]+[[:space:]]+(mtocrf|mfocrf|lvx|lvxl|lvebx|lvehx|lvewx|stvx|stvxl|stvebx|stvehx|stvewx|v[[:alnum:].]+)[[:space:]]'; then
        printf 'Generic PowerPC contains a later CPU instruction.\n' >&2
        exit 1
    fi
fi
if [ "$deployment" = 10.0.4 ]; then
    if printf '%s\n' "$header" | grep -Eq 'TWOLEVEL|WEAK_DEFINES|BINDS_TO_WEAK'; then
        printf 'Cheetah requires flat namespace without weak binding.\n' >&2
        exit 1
    fi
    if nm -arch "$slice" -m "$binary" |
       grep -E ' (_mach_init_routine|__cthread_init_routine)$' |
       grep -qv '(undefined)'; then
        printf 'Cheetah startup globals must bind to libSystem.\n' >&2
        exit 1
    fi
fi
case "$deployment" in
    10.0.4|10.1.5|10.2.8|10.3.9)
        if printf '%s\n' "$commands" | grep -Eq 'LC_(UUID|DYLD_INFO|LOAD_WEAK_DYLIB|FUNCTION_STARTS|DATA_IN_CODE)' ||
           printf '%s\n' "$imports" | grep -Eq '___cxa_atexit|DiskArbitration|\$LDBL128'; then
            printf '%s has unexpected early Mac OS X imports or loader commands.\n' "$slice" >&2
            exit 1
        fi ;;
esac
case "$deployment" in
    10.0.4|10.1.5|10.2.8|10.3.9|10.4|10.4.4)
        if printf '%s\n' "$commands" | grep -q LC_VERSION_MIN_MACOSX ||
           printf '%s\n' "$dependencies" | grep -q libgcc ||
           printf '%s\n' "$imports" | grep -Eq '_objc_(enumerationMutation|getProperty|setProperty)'; then
            printf '%s has unexpected historical loader or runtime dependencies.\n' "$slice" >&2
            exit 1
        fi
        printf '%s\n' "$commands" | grep -q 'sectname __module_info'
        exit ;;
esac
case "$slice" in
    ppc|ppc64)
        if printf '%s\n' "$dependencies" | grep -q 'libgcc'; then
            printf '%s unexpectedly links a GCC dylib.\n' "$slice" >&2
            exit 1
        fi ;;
    i386|x86_64)
        if printf '%s\n' "$dependencies" | grep 'libgcc' | grep -qvE '^[[:space:]]*/usr/lib/libgcc_s[.]1[.]dylib '; then
            printf '%s links an unexpected GCC dylib.\n' "$slice" >&2
            exit 1
        fi
        printf '%s\n' "$commands" | awk '
            $1 == "cmd" { minimum = ($2 == "LC_VERSION_MIN_MACOSX") }
            minimum && $1 == "version" && $2 ~ /^10[.]5([.]0)?$/ { ok = 1 }
            END { exit !ok }
        ' ;;
esac
