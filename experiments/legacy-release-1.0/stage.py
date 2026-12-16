#!/usr/bin/env python3
"""Stage build-27 historical bundles from the pinned, unsigned 0.7.2 product.

This is a release-specific packaging recipe, not a Mach-O compiler or a general
binary editor. The only executable change is the audited Leopard PPC64 fix.
"""
import argparse
import hashlib
import plistlib
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "platforms" / "universal-macos"))
from assemble import payload_info  # noqa: E402

OLD_ZIP = "b17ebadf81ce53c16948d0e384ad17461b26a1f476b8ef0e2d55dfc1d3a5a003"
OLD_LEOPARD = "0342a455d4756f7a61e4b7c86cb62ff5b42cf188ea8625f13359821c11bc272b"
NEW_LEOPARD = "2e6520d82eb5a93debe4679fa8762d457289150ecc91ce2e26f48a1559ab1d21"
PROFILES = ("cheetah", "puma", "jaguar", "panther", "tiger", "leopard", "snow-leopard", "lion")
APP_FILES = ("Contents/Info.plist", "Contents/MacOS/MacInfo", "Contents/Resources/AppIcon.icns")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def repair_leopard(data):
    require(digest(data) == OLD_LEOPARD, "Not the pinned unsigned Leopard executable")
    def u(pos):
        return struct.unpack_from(">I", data, pos)[0]

    require((u(0), u(4)) == (0xcafebabe, 4), "Expected original four-slice FAT32")
    offsets = [(u(i + 8), u(i + 12)) for i in range(8, 88, 20) if u(i) == 0x01000012]
    require(len(offsets) == 1, "Expected exactly one PPC64 slice")
    off, size = offsets[0]
    require((u(off), u(off + 4)) == (0xfeedfacf, 0x01000012), "Unexpected PPC64 slice header")
    # dyld-97.1 uses the first writable segment as the PPC64 relocation base
    # here, since the nonempty __PAGEZERO makes the writable span exceed 4 GiB.
    # Known __TEXT -> __DATA delta (0xa000) and file-backed __DATA length (0x4000).
    # DYSYMTAB extreloff=60400, nextrel=507 and LC_SYMTAB nsyms=191;
    # all of these are tied to the exact approved input hash above.
    rel, count = 60400, 507
    require(rel + count * 8 <= size, "Relocations do not fit in the PPC64 slice")
    patched = bytearray(data)
    for pos in range(off + rel, off + rel + count * 8, 8):
        previous, flags = u(pos), u(pos + 4)
        require(flags & 0xff == 0x70 and flags >> 8 < 191, "Unexpected external PPC64 relocation")
        require(0xa000 <= previous <= 0xdff8 and previous % 8 == 0,
                "Relocation leaves file-backed writable __DATA")
        struct.pack_into(">I", patched, pos, previous - 0xa000)
    require(digest(patched) == NEW_LEOPARD, "Unexpected Leopard output")
    return bytes(patched)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    require(digest(args.upstream.read_bytes()) == OLD_ZIP, "Wrong 0.7.2 artifact SHA-256")
    args.output.mkdir()
    with zipfile.ZipFile(args.upstream) as source:
        for era in PROFILES:
            profile = "legacy-" + era
            prefix = f"MacInfo.app/Contents/Helpers/{profile}.app/"
            folder = args.output / (profile + ".app")
            data = {}
            for name in APP_FILES:
                item = source.read(prefix + name)
                if name.endswith("/Info.plist"):
                    info = plistlib.loads(item)
                    require((info["CFBundleShortVersionString"], info["CFBundleVersion"]) ==
                            ("0.7.2", "26"), "Unexpected source version")
                    info.update(CFBundleShortVersionString="1.0.0", CFBundleVersion="27")
                    item = plistlib.dumps(info, sort_keys=False)
                if era == "leopard" and name.endswith("/MacOS/MacInfo"):
                    item = repair_leopard(item)
                path = folder / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(item)
                mode = 0o755 if name.endswith("/MacOS/MacInfo") else 0o644
                path.chmod(mode)
                data["MacInfo.app/" + name] = (item, mode)
            payload_info(folder, profile, "1.0.0", "27")
            data["LICENSE"] = ((ROOT / "LICENSE").read_bytes(), 0o644)
            with zipfile.ZipFile(args.output / f"MacInfo-1.0.0-build27-{profile}.zip", "x") as archive:
                for name, (item, mode) in sorted(data.items()):
                    entry = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                    entry.create_system = 3
                    entry.external_attr = (0o100000 | mode) << 16
                    archive.writestr(entry, item, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


if __name__ == "__main__":
    main()
