#!/bin/bash
# Try current Xcode on the full x86_64 launcher with a Leopard target.
# An accepted object/load command never claims Leopard runtime compatibility.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
s="$root/platforms/universal-macos"
out=${1:?Usage: scripts/probe-universal-leopard.sh NEW-OUTPUT-DIR}
mkdir -p "$out"
test -z "$(ls -A "$out")"
export LC_ALL=C
xcrun clang --version | tee "$out/toolchain.txt"
for flag in default classic; do
    opts=()
    if [[ $flag == classic ]]; then opts+=(-Wl,-ld_classic); fi
    binary="$out/dispatcher-$flag"
    log="$out/link-$flag.txt"
    if xcrun clang -target x86_64-apple-macos10.5 -Os -Wall -Wextra \
        "${opts[@]}" "$s/launcher.c" "$s/selector.c" "$s/macho.c" -o "$binary" >"$log" 2>&1; then
        xcrun otool -l "$binary" >>"$log"
        xcrun nm -um "$binary" >>"$log"
        if grep -Fq 'cmd LC_UNIXTHREAD' "$log" && ! grep -Fq 'cmd LC_MAIN' "$log" &&
           grep -Eq '^ +(version|minos) 10\.5(\.0)?$' "$log"; then
            echo "leopard_$flag=encoded-entry-and-floor"
        else
            echo "leopard_$flag=linked-but-entry-or-floor-not-verified"
        fi
    else
        echo "leopard_$flag=link-rejected"
    fi
    grep -Ei 'warning:|error:|cmd LC_(MAIN|UNIXTHREAD|VERSION_MIN_MACOSX|BUILD_VERSION)|minos |version 10\.' "$log" || true
done
