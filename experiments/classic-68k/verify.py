#!/usr/bin/env python3
"""Verify Retro68 single-segment CODE and Finder application packaging."""
import argparse
from pathlib import Path
import struct


import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from classic_resources import read_macbinary


def verify(binary, elf, marker=False, product=False):
    creator, data, fork, resources = read_macbinary(binary)
    if data not in (b"", b"Built using Retro68.") or any(k == b"cfrg" for k, _ in resources):
        raise ValueError("Unexpected data fork or CFM metadata in traditional 68k application")
    elf_header = elf.read_bytes()[:52]
    if elf_header[:7] != b"\x7fELF\x01\x02\x01" or struct.unpack_from(">H", elf_header, 18)[0] != 4:
        raise ValueError("Expected 32-bit big-endian Motorola 68k ELF intermediate")

    jump = resources.get((b"CODE", 0), b"")
    code = resources.get((b"CODE", 1), b"")
    if len(jump) != 24 or len(code) <= 4 or len(code) > 32768:
        raise ValueError("Missing or oversized near CODE segments")
    above, below, length, offset = struct.unpack_from(">4I", jump)
    entry, push_word, segment, load_segment = struct.unpack_from(">4H", jump, 16)
    if (above, below, length, offset) != (40, 0, 8, 32):
        raise ValueError("Invalid Retro68 single-segment CODE 0 header")
    if (entry, push_word, segment, load_segment) != (0, 0x3F3C, 1, 0xA9F0):
        raise ValueError("CODE 0 does not load the first entry in CODE 1")
    if code[:4] != b"\0\0\0\x01" or sorted(i for k, i in resources if k == b"CODE") != [0, 1]:
        raise ValueError("Invalid near CODE 1 header or unexpected CODE segments")
    elf_entry = struct.unpack_from(">I", elf_header, 24)[0]
    if code[4:12] != bytes.fromhex("4e71 6100 0002 0697") or        struct.unpack_from(">i", code, 12)[0] + 6 != elf_entry:
        raise ValueError("CODE 1 trampoline does not reach the linked ELF entry")
    if marker and resources.get((b"MInf", 128)) != b"MacInfo":
        raise ValueError("Missing Rez marker")
    if product:
        expected = {b"SIZE", b"vers", b"MENU", b"WIND", b"DLOG", b"DITL",
                    b"ICN#", b"icl4", b"ics#", b"ics4", b"BNDL", b"FREF"}
        if creator != b"McIn" or not expected <= {kind for kind, _ in resources}:
            raise ValueError("Missing Finder resources or creator")
    print(f"{binary.name}: APPL/{creator.decode('ascii')}, ELF m68k, "
          f"CODE 0={len(jump)}, CODE 1={len(code)}, data fork={len(data)}, "
          f"resource fork={len(fork)} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("elf", type=Path)
    parser.add_argument("--marker", action="store_true")
    parser.add_argument("--product", action="store_true")
    args = parser.parse_args()
    verify(args.binary, args.elf, args.marker, args.product)
