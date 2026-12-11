#!/usr/bin/env python3
"""Check MacBinary forks and the PPC PEF and Rez markers in a probe."""
import argparse
import binascii
from pathlib import Path
import struct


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
    blob = archive.read_bytes()
    if len(blob) < 128 or blob[65:69] != b"APPL":
        raise ValueError("Missing MacBinary APPL header")
    if binascii.crc_hqx(blob[:124], 0) != struct.unpack_from(">H", blob, 124)[0]:
        raise ValueError("Invalid MacBinary header CRC")
    data_len, resource_len = struct.unpack_from(">II", blob, 83)
    resource_start = 128 + ((data_len + 127) // 128) * 128
    data = blob[128:128 + data_len]
    resources = blob[resource_start:resource_start + resource_len]
    if data != pef.read_bytes() or data[:12] != b"Joy!peffpwpc":
        raise ValueError("MacBinary data fork does not match the PowerPC PEF")
    if len(resources) != resource_len or resource_len < 28:
        raise ValueError("Missing MacBinary resource fork")
    data_offset, map_offset, data_size, map_size = struct.unpack_from(">IIII", resources)
    if data_offset + data_size > len(resources) or map_offset + map_size > len(resources):
        raise ValueError("Resource fork extends beyond its declared bounds")
    type_offset = map_offset + struct.unpack_from(">H", resources, map_offset + 24)[0]
    type_count = struct.unpack_from(">H", resources, type_offset)[0] + 1
    entries = {}
    for index in range(type_count):
        kind, count, references = struct.unpack_from(">4sHH", resources, type_offset + 2 + index * 8)
        for reference in range(count + 1):
            entry = type_offset + references + reference * 12
            resource_id = struct.unpack_from(">h", resources, entry)[0]
            offset = data_offset + int.from_bytes(resources[entry + 5:entry + 8], "big")
            length = struct.unpack_from(">I", resources, offset)[0]
            if offset + 4 + length > data_offset + data_size:
                raise ValueError("Invalid resource entry")
            entries[kind, resource_id] = resources[offset + 4:offset + 4 + length]
    types = {kind for kind, _ in entries}
    fragment = entries.get((b"cfrg", 0), b"")
    if len(fragment) < 75 or fragment[32:36] != b"pwpc":
        raise ValueError("Missing or invalid PowerPC cfrg member")
    location, offset, length = struct.unpack_from(">BII", fragment, 55)
    if location != 1 or offset != 0 or length not in {0, data_len}:
        raise ValueError("CFM resource does not address the complete data fork")
    if marker and entries.get((b"MInf", 128)) != b"MacInfo":
        raise ValueError("Missing Rez marker")
    if product:
        if blob[69:73] != b"McIn" or not {b"BNDL", b"FREF", b"vers", b"SIZE",
                                           b"ICN#", b"icl4", b"ics#", b"ics4", b"MENU", b"WIND"} <= types:
            raise ValueError("Missing MacInfo Finder metadata or resources")
    section, offset, libraries = imports(data)
    if any(name not in {"InterfaceLib", "MathLib"} for name, _ in libraries):
        raise ValueError(f"Unexpected PEF dependencies: {libraries}")
    print(f"PEF main: section {section}, offset {offset}")
    for library, symbols in libraries:
        print(f"{library}: {', '.join(symbols)}")
    print(f"{archive.name}: APPL/{blob[69:73].decode('ascii')}, "
          f"PPC PEF {data_len} bytes, resource fork {resource_len} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("pef", type=Path)
    parser.add_argument("--marker", action="store_true")
    parser.add_argument("--product", action="store_true")
    args = parser.parse_args()
    verify(args.archive, args.pef, args.marker, args.product)
