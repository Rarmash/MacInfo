#!/usr/bin/env python3
"""Verify early MacInfo's CODE resources and minimal product metadata."""
import argparse
import importlib.util
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
shared = Path(__file__).resolve().parents[1] / "classic-68k"
spec = importlib.util.spec_from_file_location("verify_shared_68k", shared / "verify.py")
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)


CODE_MAIN = (b"CODE", 1)
RES_LOCKED = 0x10


def lock_main_segment(binary):
    # Inside Macintosh IV, The Segment Loader: keep executable segments
    # locked in the resource file for the original 64K ROM.
    attributes = {}
    _, _, _, resources = baseline.read_macbinary(binary, metadata=True, attribute_offsets=attributes)
    if {key for key in resources if key[0] == b"CODE"} != {(b"CODE", 0), CODE_MAIN}:
        raise ValueError("Expected the Elf2Mac single-segment CODE layout")
    offset = attributes[CODE_MAIN]
    blob = bytearray(binary.read_bytes())
    if not blob[offset] & RES_LOCKED:
        blob[offset] |= RES_LOCKED
        binary.write_bytes(blob)


def verify(binary, elf, product=False):
    baseline.verify(binary, elf)
    creator, data, _, entries = baseline.read_macbinary(binary, metadata=True)
    resources = {key: value[0] for key, value in entries.items()}
    if not entries[CODE_MAIN][1] & RES_LOCKED:
        raise ValueError("Main CODE segment must be locked for the original 64K ROM")
    if data:
        raise ValueError("Unexpected data fork in the packaged early profile")
    # Elf2Mac applies runtime relocations before Rez combines the resources.
    # The ELF disassembly checks instructions; compare the entire serialized
    # CODE resources with the paired linker output, not just the entry header.
    if elf.suffix != ".gdb":
        raise ValueError("Expected the Elf2Mac .code.bin.gdb intermediate")
    _, _, _, linked_resources = baseline.read_macbinary(elf.with_suffix(""))
    linked_code = {key: value for key, value in linked_resources.items() if key[0] == b"CODE"}
    packaged_code = {key: value for key, value in resources.items() if key[0] == b"CODE"}
    if linked_code != packaged_code:
        raise ValueError("Packaged CODE differs from the paired Elf2Mac output")
    if not product:
        return
    if creator != b"McIn":
        raise ValueError("Early MacInfo is not APPL/McIn")
    expected = {(b"SIZE", -1), (b"vers", 1), (b"WIND", 128), (b"BNDL", 128),
                (b"ICN#", 128), (b"FREF", 128), (b"McIn", 0)}
    expected.update((b"MENU", n) for n in range(128, 132))
    if not expected <= resources.keys():
        raise ValueError("Early MacInfo is missing resources")
    if any(k in {b"DLOG", b"DITL", b"icl4", b"ics#", b"ics4", b"cfrg"}
           for k, _ in resources):
        raise ValueError("Unexpected later profile UI or CFM resource")
    if len(resources[(b"ICN#", 128)]) != 256 or resources[(b"vers", 1)][:2] != b"\x00\x62":
        raise ValueError("Incorrect monochrome icon or product version")
    size = resources[(b"SIZE", -1)]
    if len(size) != 10 or struct.unpack_from(">II", size, 2) != (65536, 49152):
        raise ValueError("Unexpected MultiFinder estimate; not a 128K launch guarantee")
    print("Early resources: monochrome Finder icon, four native menus, one window")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("elf", type=Path, nargs="?")
    p.add_argument("--lock-main-segment", action="store_true")
    p.add_argument("--product", action="store_true")
    args = p.parse_args()
    if args.lock_main_segment and args.elf is None and not args.product:
        lock_main_segment(args.binary)
    elif not args.lock_main_segment and args.elf is not None:
        verify(args.binary, args.elf, args.product)
    else:
        p.error("Specify the ELF intermediate or --lock-main-segment")
