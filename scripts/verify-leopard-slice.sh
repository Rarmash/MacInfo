#!/bin/sh
set -eu
binary=$1
slice=$2
case "$slice" in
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
if printf '%s\n' "$dependencies" | grep -Eq 'Metal|Swift|libgcc|@rpath|^[[:space:]]*/(Users|Applications)/' ||
   printf '%s\n' "$imports" | grep -Eq '_objc_(retain|release|storeStrong|autoreleasePool(Push|Pop))([[:space:]]|$)'; then
    printf '%s has unexpected runtime imports.\n' "$slice" >&2
    exit 1
fi
