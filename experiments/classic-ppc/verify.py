#!/usr/bin/env python3
"""Check MacBinary forks and the PPC PEF and Rez markers in a probe."""
import argparse
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from classic_resources import read_macbinary


def imports(data):
    section_count = struct.unpack_from(">H", data, 32)[0]
    sections = [struct.unpack_from(">6IBBBB", data, 40 + i * 28)
                for i in range(section_count)]
    loader = next(section for section in sections if section[6] == 4)
    start, size = loader[5], loader[4]
    body = data[start:start + size]
    main_section, main_offset = struct.unpack_from(">iI", body)
    if not 0 <= main_section < len(sections) or main_offset >= sections[main_section][2]:
        raise ValueError("Invalid PEF main transition vector")
    library_count, symbol_count = struct.unpack_from(">II", body, 24)
    strings = struct.unpack_from(">I", body, 40)[0]

    def name(offset):
        offset += strings
        return body[offset:body.index(0, offset)].decode("ascii")

    libraries = []
    for index in range(library_count):
        offset, _, _, count, first = struct.unpack_from(">5I", body, 56 + index * 24)
        if first + count > symbol_count:
            raise ValueError("Invalid PEF library symbol range")
        symbols = []
        for symbol in range(first, first + count):
            word = struct.unpack_from(">I", body, 56 + library_count * 24 + symbol * 4)[0]
            symbols.append(name(word & 0xFFFFFF))
        libraries.append((name(offset), symbols))
    return main_section, main_offset, libraries


def verify(archive, pef, marker, product=False):
    creator, data, resources, entries = read_macbinary(archive)
    if data != pef.read_bytes() or data[:12] != b"Joy!peffpwpc":
        raise ValueError("MacBinary data fork does not match the PowerPC PEF")
    types = {kind for kind, _ in entries}
    fragment = entries.get((b"cfrg", 0), b"")
    if len(fragment) < 75 or fragment[32:36] != b"pwpc":
        raise ValueError("Missing or invalid PowerPC cfrg member")
    location, offset, length = struct.unpack_from(">BII", fragment, 55)
    if location != 1 or offset != 0 or length not in {0, len(data)}:
        raise ValueError("CFM resource does not address the complete data fork")
    if marker and entries.get((b"MInf", 128)) != b"MacInfo":
        raise ValueError("Missing Rez marker")
    if product:
        if creator != b"McIn" or not {b"BNDL", b"FREF", b"vers", b"SIZE",
                                           b"ICN#", b"icl4", b"ics#", b"ics4", b"MENU", b"WIND"} <= types:
            raise ValueError("Missing MacInfo Finder metadata or resources")
    section, offset, libraries = imports(data)
    if any(name not in {"InterfaceLib", "MathLib"} for name, _ in libraries):
        raise ValueError(f"Unexpected PEF dependencies: {libraries}")
    print(f"PEF main: section {section}, offset {offset}")
    for library, symbols in libraries:
        print(f"{library}: {', '.join(symbols)}")
    print(f"{archive.name}: APPL/{creator.decode('ascii')}, "
          f"PPC PEF {len(data)} bytes, resource fork {len(resources)} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("pef", type=Path)
    parser.add_argument("--marker", action="store_true")
    parser.add_argument("--product", action="store_true")
    args = parser.parse_args()
    verify(args.archive, args.pef, args.marker, args.product)
