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


def verify(binary, elf, product=False):
    baseline.verify(binary, elf)
    if not product:
        return
    creator, _, _, resources = baseline.read_macbinary(binary)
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
    p.add_argument("elf", type=Path)
    p.add_argument("--product", action="store_true")
    args = p.parse_args()
    verify(args.binary, args.elf, args.product)
