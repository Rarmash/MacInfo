#!/usr/bin/env python3
"""Read the original 10.0.4 Combo Update's UFS partition without mounting it."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile

IMAGE_SHA256 = "021369a87bd67928bc8595f2d1f8d33b2c75dc7e84331fccecb8baf0131710c2"
PACKAGE = "10.0.4UpdateCombined"
RESOURCES = (PACKAGE + ".pkg", "Contents", "Resources")


def extract(image, output):
    macbinary = image.read_bytes()
    if hashlib.sha256(macbinary).hexdigest() != IMAGE_SHA256:
        raise ValueError("Unexpected Combo Update image")
    length = struct.unpack_from(">I", macbinary, 83)[0]
    with tempfile.TemporaryDirectory() as temporary:
        dmg = Path(temporary) / "Update.dmg"
        dmg.write_bytes(macbinary[128:128 + length])
        ufs = subprocess.check_output(["7z", "x", "-so", str(dmg), "2.ufs"])

    # This reader is pinned to the audited big-endian Apple UFS1 layout.
    block_size, fragment_size, _ = struct.unpack_from(">III", ufs, 8192 + 48)
    if (block_size, fragment_size) != (4096, 1024):
        raise ValueError("Unexpected UFS geometry")

    def read_inode(number):
        group, index = divmod(number, 960)
        offset = (4096 * group + 16 * (group & 15) + 28) * 1024 + index * 128
        mode = struct.unpack_from(">H", ufs, offset)[0] & 0xF000
        size = struct.unpack_from(">Q", ufs, offset + 8)[0]
        pointers = struct.unpack_from(">15I", ufs, offset + 40)
        remaining = (size + block_size - 1) // block_size
        blocks = list(pointers[:min(12, remaining)])
        for depth, address in enumerate(pointers[12:], start=1):
            remaining = (size + block_size - 1) // block_size - len(blocks)
            if remaining <= 0:
                break
            if depth > 2:
                raise ValueError("Unexpected triple-indirect block")
            blocks.extend(read_indirect(address, depth, remaining))
        if any(not block or block * fragment_size >= len(ufs) for block in blocks):
            raise ValueError("Invalid UFS block address")
        data = b"".join(ufs[block * fragment_size:block * fragment_size + block_size] for block in blocks)
        if len(data) < size:
            raise ValueError("Truncated UFS file")
        return mode, data[:size]

    def read_indirect(address, depth, count):
        entries = struct.unpack_from(">1024I", ufs, address * fragment_size)
        if depth == 1:
            return list(entries[:count])
        blocks = []
        for entry in entries[:(count + 1023) // 1024]:
            blocks.extend(read_indirect(entry, depth - 1, count - len(blocks)))
        return blocks

    def entries(number):
        mode, data = read_inode(number)
        if mode != 0x4000:
            raise ValueError("Expected a UFS directory")
        result = {}
        offset = 0
        while offset < len(data):
            child, length, name_length = struct.unpack_from(">IHH", data, offset)
            name_length &= 255
            if length < 8 + name_length or offset + length > len(data):
                raise ValueError("Invalid UFS directory record")
            name = data[offset + 8:offset + 8 + name_length].decode("mac_roman")
            if child:
                result[name] = child
            offset += length
        return result

    directory = 2
    for component in RESOURCES:
        directory = entries(directory)[component]
    files = entries(directory)
    output.mkdir(parents=True, exist_ok=True)
    for name in (PACKAGE + ".bom", PACKAGE + ".pax.gz", "preflight", "postflight", "software_version"):
        mode, data = read_inode(files[name])
        if mode != 0x8000:
            raise ValueError("Expected a regular package file")
        with (output / name).open("xb") as destination:
            destination.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    extract(args.image, args.output)
