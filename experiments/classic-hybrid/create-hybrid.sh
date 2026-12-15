#!/bin/sh
# Static HFS coexistence witness only; not a modern launchable distribution.
set -eu
[ "$#" -eq 3 ] || { echo "usage: $0 OUT.dsk CLASSIC.bin MACHO" >&2; exit 2; }
[ ! -e "$1" ] || { echo "refusing to overwrite $1" >&2; exit 2; }
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export HOME=$scratch
truncate -s 819200 "$1"
hformat -l Hybrid "$1"
hmount "$1"
hmkdir ':MacInfo.app'
hmkdir ':MacInfo.app:Contents'
hmkdir ':MacInfo.app:Contents:MacOS'
hmkdir ':MacInfo.app:Contents:MacOSClassic'
cat >"$scratch/Info.plist" <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>CFBundleExecutable</key><string>MacInfo</string><key>CFBundleIdentifier</key><string>ru.rarmash.macinfo.experiment</string><key>CFBundlePackageType</key><string>APPL</string><key>LSMinimumSystemVersion</key><string>10.0.4</string></dict></plist>
XML
hcopy -r "$scratch/Info.plist" ':MacInfo.app:Contents:Info.plist'
hcopy -r "$3" ':MacInfo.app:Contents:MacOS:MacInfo'
hcopy -m "$2" ':MacInfo.app:Contents:MacOSClassic:MacInfo'
hls -laR
humount
