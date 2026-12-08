#!/bin/sh
# GCC's Darwin archive creation step. XTools libtool writes the symbol index.
set -eu
: "${MACINFO_PPC_XTOOLS:?Set MACINFO_PPC_XTOOLS to XTools bin}"
[ "$#" -ge 3 ] && [ "$1" = rc ] || { echo "Expected rc ARCHIVE OBJECT..." >&2; exit 2; }
shift
archive=$1
shift
exec "$MACINFO_PPC_XTOOLS/libtool" -static -noflush -o "$archive" "$@"
