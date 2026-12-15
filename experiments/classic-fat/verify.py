#!/usr/bin/env python3
"""Check that Fat MacInfo contains exactly the audited component forks."""
import argparse
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from classic_resources import read_macbinary

CODE = {(b"CODE", 0), (b"CODE", 1)}
CFRG = (b"cfrg", 0)
VERSION = (b"vers", 1)


def expected(m68k, ppc):
    cpu68, data68, _, resources68 = m68k
    cpu_ppc, pef, _, resources_ppc = ppc
    if cpu68 != b"McIn" or cpu_ppc != b"McIn" or data68 or not pef.startswith(b"Joy!peffpwpc"):
        raise ValueError("Invalid MacInfo architecture components")
    if resources68.get(VERSION) != resources_ppc.get(VERSION) or VERSION not in resources68:
        raise ValueError("Component versions differ")
    if {key for key in resources68 if key[0] == b"CODE"} != CODE:
        raise ValueError("Missing or unexpected 68k CODE resources")
    if any(key[0] == b"CODE" for key in resources_ppc) or any(
        key[0] == b"cfrg" for key in resources68
    ):
        raise ValueError("Unexpected architecture resource in thin component")
    check_cfrg(resources_ppc, pef)
    ui68 = {key: entry for key, entry in resources68.items() if key not in CODE}
    ui_ppc = {key: entry for key, entry in resources_ppc.items() if key != CFRG}
    if ui68 != ui_ppc:
        raise ValueError("Conflicting shared resources")
    size = ui68.get((b"SIZE", -1), (b"", 0, None))[0]
    if len(size) != 10 or struct.unpack_from(">II", size, 2) != (1048576, 1048576):
        raise ValueError("Expected 1 MiB minimum and preferred Classic partition")
    return pef, resources68 | {CFRG: resources_ppc[CFRG]}


def check_cfrg(resources, pef):
    fragment = resources.get(CFRG, (b"", 0, None))[0]
    if (
        len(fragment) < 76
        or struct.unpack_from(">I", fragment, 8)[0] != 1
        or struct.unpack_from(">I", fragment, 28)[0] != 1
        or fragment[32:36] != b"pwpc"
        or fragment[54] != 1  # Application, with an entry in the PEF loader.
        or struct.unpack_from(">H", fragment, 72)[0] != len(fragment) - 32
        or len(fragment) % 4
        or fragment[74:82] != b"\x07MacInfo"
    ):
        raise ValueError("Invalid PowerPC cfrg")
    location, offset, length = struct.unpack_from(">BII", fragment, 55)
    if location != 1 or offset != 0 or length not in (0, len(pef)):
        raise ValueError("Invalid PEF fork offset or length")


def verify(binary, pef, entries):
    creator, data, fork, resources = read_macbinary(binary, metadata=True)
    check_cfrg(resources, data)
    if creator != b"McIn" or data != pef or resources != entries:
        raise ValueError("Fat output differs from audited component resources or data fork")
    print(f"{binary.name}: APPL/McIn, PEF {len(data)}, resource fork {len(fork)} bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("m68k", type=Path)
    parser.add_argument("ppc", type=Path)
    parser.add_argument("binary", type=Path, nargs="?")
    args = parser.parse_args()
    pef, entries = expected(read_macbinary(args.m68k, metadata=True),
                            read_macbinary(args.ppc, metadata=True))
    if args.binary:
        verify(args.binary, pef, entries)


if __name__ == "__main__":
    main()
