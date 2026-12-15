#!/bin/sh
set -eu
[ "$#" -eq 3 ] || { echo "usage: $0 OUT.dsk CLASSIC.bin MACHO" >&2; exit 2; }
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export HOME=$scratch
hmount "$1" >/dev/null
hcopy -m ':MacInfo alias' "$scratch/alias.bin"
hcopy -m ':MacInfo.app:Contents:MacOSClassic:MacInfo' "$scratch/classic.bin"
hcopy -r ':MacInfo.app:Contents:MacOS:MacInfo' "$scratch/modern"
humount
cmp "$3" "$scratch/modern"
python3 - "$scratch" "$2" <<'PY'
from pathlib import Path
import struct
import sys
scratch = Path(sys.argv[1])
def inspect(path):
    data = path.read_bytes()
    dlen, rlen = struct.unpack_from(">II", data, 83)
    rstart = 128 + (dlen + 127) // 128 * 128
    return (data[65:73], data[73] << 8 | data[101],
            data[128:128 + dlen], data[rstart:rstart + rlen])
source, found = inspect(Path(sys.argv[2])), inspect(scratch / 'classic.bin')
assert found[0] == source[0] == b'APPLMcIn' and found[2:] == source[2:]
assert found[2][:8] == b'Joy!peff' and found[3]
kind, flags, data, resource = inspect(scratch / 'alias.bin')
assert kind == b'adrpMcIn' and flags & 0x8000 and not data and b'alis' in resource
print(f'Verified alias: {len(resource)} resource bytes; Classic Fat: {len(found[2])} data and {len(found[3])} resource bytes; Mach-O unchanged.')
PY
