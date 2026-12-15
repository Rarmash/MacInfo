#!/usr/bin/env python3
"""Build and validate a non-bootable 400 KiB MFS transfer disk for MacInfo."""
import argparse
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "experiments"))
from classic_resources import read_macbinary

SECTOR = 512
DISK_SIZE = 800 * SECTOR
ALLOC_SIZE = 1024
CLUMP_SIZE = 8192
MDB = 2 * SECTOR
DIR = 4 * SECTOR
DATA = 16 * SECTOR
LAST = 798 * SECTOR
COUNT = (LAST - DATA) // ALLOC_SIZE
STAMP = 3850070400  # Stable on-disk timestamps, as in the Classic ZIP.
# Inside Macintosh Vol. II, File Manager: Volume Information and File Directory.
VOLUME = struct.Struct(">HIIHHHHHIIHIH")
ENTRY = struct.Struct(">BB16sIHIIHIIII")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def blocks(length):
    return (length + ALLOC_SIZE - 1) // ALLOC_SIZE


def source(path, probe=False):
    creator, data, resource, resources = read_macbinary(path)
    blob = path.read_bytes()
    expected = b"????" if probe else b"McIn"
    check(creator == expected and all(resources.get((b"CODE", n)) for n in (0, 1)),
          f"Expected an APPL/{expected.decode()} MacBinary with CODE 0 and CODE 1")
    check(not any(k == b"cfrg" for k, _ in resources), "Expected a thin 68k application")
    n = blob[1]
    check(0 < n <= 31 and b":" not in blob[2:2 + n] and b"\0" not in blob[2:2 + n],
          "Invalid Classic Finder name")
    flags = (blob[73] << 8) | blob[101] | (0 if probe else 0x2000)
    # MacBinary does not retain the Finder folder number. Leave the file on the volume.
    location = blob[75:79]
    info = b"APPL" + creator + struct.pack(">H", flags) + location + bytes(2)
    return blob[2:2 + n], info, data, resource


def build(app, probe=False):
    name, info, data, resource = source(app, probe)
    disk = bytearray(DISK_SIZE)
    mapping = [0] * (COUNT + COUNT % 2)
    used = blocks(len(data)) + blocks(len(resource))
    check(used <= COUNT, "Both forks do not fit on a 400 KiB MFS disk")
    cursor = 0

    def write_fork(content):
        nonlocal cursor
        n = blocks(len(content))
        if not n:
            return 0
        start = cursor
        offset = DATA + start * ALLOC_SIZE
        disk[offset:offset + len(content)] = content
        for index in range(start, start + n):
            mapping[index] = 1 if index == start + n - 1 else index + 3
        cursor += n
        return start + 2

    df, rf = write_fork(data), write_fork(resource)
    VOLUME.pack_into(disk, MDB, 0xD2D7, STAMP, 0, 0, 1, DIR // SECTOR,
                     (DATA - DIR) // SECTOR, COUNT, ALLOC_SIZE, CLUMP_SIZE,
                     DATA // SECTOR, 3, COUNT - used)
    volume_name = b"MacInfo Transfer"
    disk[MDB + 36:MDB + 37 + len(volume_name)] = bytes([len(volume_name)]) + volume_name
    for i in range(0, COUNT, 2):
        value = (mapping[i] << 12) | mapping[i + 1]
        offset = MDB + 64 + i * 3 // 2
        disk[offset:offset + 3] = value.to_bytes(3, "big")
    ENTRY.pack_into(disk, DIR, 0x80, 0, info, 2, df, len(data), blocks(len(data)) * ALLOC_SIZE,
                    rf, len(resource), blocks(len(resource)) * ALLOC_SIZE, STAMP, STAMP)
    disk[DIR + ENTRY.size:DIR + ENTRY.size + 1 + len(name)] = bytes([len(name)]) + name
    return bytes(disk)


def verify(app, disk, probe=False):
    name, info, data, resource = source(app, probe)
    check(len(disk) == DISK_SIZE and not any(disk[:MDB]), "Incorrect non-bootable disk geometry")
    signature, _, _, _, files, first_dir, dir_len, count, size, clump, first_data, nxt, free = (
        VOLUME.unpack_from(disk, MDB))
    check((signature, files, first_dir, dir_len, count, size, clump, first_data, nxt) ==
          (0xD2D7, 1, 4, 12, COUNT, ALLOC_SIZE, CLUMP_SIZE, 16, 3), "Incorrect MFS volume geometry")
    check(not any(disk[LAST:]), "Nonempty reserved MFS tail")
    check(0 < disk[MDB + 36] <= 27, "Invalid MFS volume name")
    flags, version, finder, number, df, dl, dp, rf, rl, rp, _, _ = ENTRY.unpack_from(disk, DIR)
    name_end = DIR + ENTRY.size + 1 + disk[DIR + ENTRY.size]
    check((flags, version, finder, number, dl, rl) == (0x80, 0, info, 2, len(data), len(resource))
          and disk[DIR + ENTRY.size + 1:name_end] == name and not any(disk[name_end:DATA]),
          "Wrong directory entry or Finder metadata")
    seen = set()

    def link(block):
        index = block - 2
        off = MDB + 64 + 3 * index // 2
        pair = int.from_bytes(disk[off:off + 2], "big")
        return pair >> 4 if index % 2 == 0 else pair & 0xFFF

    def extract(start, length, physical):
        n = blocks(length)
        check(physical == n * ALLOC_SIZE, "Incorrect physical fork length")
        if not n:
            check(start == 0, "Empty fork claims a block")
            return b""
        current = start
        payload = bytearray()
        for _ in range(n):
            check(2 <= current < COUNT + 2 and current not in seen, "Broken or shared MFS block chain")
            seen.add(current)
            off = DATA + (current - 2) * ALLOC_SIZE
            payload.extend(disk[off:off + ALLOC_SIZE])
            current = link(current)
        check(current == 1, "MFS chain lacks an end marker")
        return payload[:length]

    check(extract(df, dl, dp) == data and extract(rf, rl, rp) == resource, "MFS changed a fork")
    check(free == COUNT - len(seen) and all(link(b) == 0 for b in range(2, COUNT + 2)
                                             if b not in seen), "Incorrect MFS free block count or orphan")
    return len(seen), free


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify"))
    parser.add_argument("macbinary", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("--probe", action="store_true", help="accept Retro68 APPL/???? startup probes")
    args = parser.parse_args()
    try:
        if args.action == "build":
            check(args.macbinary.resolve() != args.image.resolve(), "Use a separate output image path")
            disk = build(args.macbinary, args.probe)
            verify(args.macbinary, disk, args.probe)
            args.image.write_bytes(disk)
        used, free = verify(args.macbinary, args.image.read_bytes(), args.probe)
    except (OSError, ValueError, struct.error) as error:
        parser.exit(1, f"MFS: {error}\n")
    creator = "????" if args.probe else "McIn"
    print(f"MFS 400 KiB: APPL/{creator}, both forks verified, {used} used / {free} free allocation blocks")


if __name__ == "__main__":
    main()
