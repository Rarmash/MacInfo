#!/usr/bin/env python3
"""Compose supplied native thin launchers in a legacy-readable FAT32 container."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile

CPU = {"ppc": 18, "ppc64": 0x01000012, "i386": 7,
       "x86_64": 0x01000007, "arm64": 0x0100000c}
# 32-bit PPC first for old consumers; architecture choice is still the loader's.
ORDER = tuple(CPU)
FAT_MAX = 0xffffffff


def require(ok, message):
    if not ok:
        raise ValueError(message)


def cstring(command, field):
    offset = field
    require(12 <= offset < len(command), "Mach-O load command string offset outside record")
    value = command[offset:].partition(b"\0")
    require(bool(value[1]), "unterminated Mach-O load command string")
    return value[0]


def unixthread_records(record, endian):
    """Return bounded (flavor, count, value) tuples; this is not a loader."""
    states = []
    offset = 8
    while offset < len(record):
        require(len(record) - offset >= 8, "truncated LC_UNIXTHREAD state header")
        flavor, count = struct.unpack_from(endian + "II", record, offset)
        offset += 8
        require(0 < count <= (len(record) - offset) // 4,
                "invalid LC_UNIXTHREAD state word count")
        end = offset + 4 * count
        states.append((flavor, count, record[offset:end]))
        offset = end
    return states


def inspect(data, arch):
    require(arch in CPU, f"unknown CPU: {arch}")
    require(len(data) >= 32, "truncated Mach-O header")
    # We accept only genuine thin executables, not packed archives or probes.
    endian = ">" if arch in ("ppc", "ppc64") else "<"
    magic, cpu, subtype, kind, ncmds, size, _ = struct.unpack_from(endian + "7I", data)
    wide = bool(cpu & 0x01000000)
    start = 32 if wide else 28
    require(magic == (0xfeedfacf if wide else 0xfeedface) and cpu == CPU[arch] and kind == 2,
            f"not a thin {arch} Mach-O executable")
    require(1 <= ncmds <= 4096 and 8 * ncmds <= size <= len(data) - start, "invalid Mach-O command table")
    end = start + size
    cursor = start
    entries, versions, thread_states = [], [], []
    dylibs, dyld, executable_segments = [], [], []
    for _ in range(ncmds):
        require(cursor + 8 <= end, "truncated Mach-O load command")
        cmd, width = struct.unpack_from(endian + "II", data, cursor)
        require(width >= 8 and width % 4 == 0 and width <= end - cursor,
                "invalid Mach-O load command size")
        record = data[cursor:cursor + width]
        if cmd in (0x80000028, 5):
            require(width >= (24 if cmd == 0x80000028 else 16), "invalid entry command")
            entries.append("LC_MAIN" if cmd == 0x80000028 else "LC_UNIXTHREAD")
            if cmd == 5:
                thread_states = unixthread_records(record, endian)
        elif cmd in (1, 0x19) and arch in ("ppc", "ppc64"):
            require((wide and cmd == 0x19 and width >= 72) or
                    (not wide and cmd == 1 and width >= 56), "invalid PowerPC segment command")
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from(
                endian + ("4Q" if wide else "4I"), record, 24)
            initprot = struct.unpack_from(endian + "I", record, 60 if wide else 44)[0]
            require(fileoff <= len(data) and filesize <= len(data) - fileoff,
                    "invalid PowerPC segment file bounds")
            if initprot & 4:
                executable_segments.append((vmaddr, min(vmsize, filesize)))
        elif cmd in (0xe, 0xc):
            require(width >= (12 if cmd == 0xe else 24), "invalid linkage command")
            name = cstring(record, struct.unpack_from(endian + "I", record, 8)[0])
            (dyld if cmd == 0xe else dylibs).append(name)
        elif cmd in (0x24, 0x32):
            require(width >= (16 if cmd == 0x24 else 24), "invalid version command")
            if cmd == 0x32:
                require(struct.unpack_from(endian + "I", record, 8)[0] == 1, "not a macOS slice")
            raw = struct.unpack_from(endian + "I", record, 8 if cmd == 0x24 else 12)[0]
            versions.append(f"{raw >> 16}.{raw >> 8 & 255}.{raw & 255}")
        elif cmd in (0x25, 0x2f, 0x30):
            raise ValueError("not a macOS slice")
        cursor += width
    require(cursor == end and len(entries) == 1, "expected exactly one native entry command")
    require(dyld == [b"/usr/lib/dyld"] and b"/usr/lib/libSystem.B.dylib" in dylibs,
            "no standard dyld/libSystem linkage; diagnostic stubs are not launchers")
    require(len(versions) <= 1, "conflicting deployment commands")
    entry_address = None
    if arch in ("ppc", "ppc64"):
        # Apple PPC state puts SRR0 first. A known old linker port writes the
        # 32-bit shape in the 64-bit record, shifting SRR0 out of mapped text.
        shape = (5, 76) if wide else (1, 40)
        matches = [data for flavor, count, data in thread_states if (flavor, count) == shape]
        require(len(matches) == 1, "missing or ambiguous native PowerPC thread state")
        entry_address = struct.unpack_from(endian + ("Q" if wide else "I"), matches[0])[0]
        require(entry_address % 4 == 0 and
                any(start <= entry_address < start + length for start, length in executable_segments),
                "PowerPC SRR0 is outside executable file-backed segments")
    return {"architecture": arch, "cpu": cpu, "subtype": subtype, "entry": entries[0],
            "thread_states": [{"flavor": f"0x{flavor:08x}", "word_count": count}
                              for flavor, count, _ in thread_states],
            "entry_address": f"0x{entry_address:x}" if entry_address is not None else None,
            "encoded_minimum": versions[0] if versions else None,
            "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}


def compose(slices):
    require(slices and not (set(slices) - set(CPU)), "supply known thin launcher slices")
    blocks = [(name, slices[name], inspect(slices[name], name)) for name in ORDER if name in slices]
    header_size = 8 + 20 * len(blocks)
    # First-generation OS X XNU consumes only the first 512 bytes.
    require(header_size <= 512, "FAT32 table would exceed legacy reader bounds")
    out = bytearray(header_size)
    struct.pack_into(">II", out, 0, 0xcafebabe, len(blocks))
    for index, (arch, data, record) in enumerate(blocks):
        align = 14 if arch == "arm64" else 12
        pos = (len(out) + (1 << align) - 1) & ~((1 << align) - 1)
        require(pos + len(data) <= FAT_MAX, "FAT32 offset or size overflow")
        out.extend(b"\0" * (pos - len(out)))
        struct.pack_into(">IIIII", out, 8 + 20 * index, record["cpu"], record["subtype"], pos, len(data), align)
        out.extend(data)
        record["offset"] = pos
        record["alignment_log2"] = align
    return bytes(out), [rec for _, _, rec in blocks]



def inspect_fat(data):
    """Independently inspect a FAT32 dispatcher, including each real entry."""
    require(8 <= len(data) <= FAT_MAX, "invalid dispatcher size")
    magic, count = struct.unpack_from(">II", data)
    header = 8 + 20 * count
    require(magic == 0xcafebabe and 1 <= count <= len(CPU) and header <= len(data),
            "expected one bounded FAT32 dispatcher")
    names = {cpu: name for name, cpu in CPU.items()}
    ranges, seen, out = [], set(), []
    for i in range(count):
        cpu, subtype, offset, size, align = struct.unpack_from(">IIIII", data, 8 + 20 * i)
        end = offset + size
        require(cpu in names and cpu not in seen and header <= offset < end <= len(data)
                and align <= 31 and offset % (1 << align) == 0
                and all(end <= lo or offset >= hi for lo, hi in ranges),
                "invalid FAT32 dispatcher slice")
        record = inspect(data[offset:end], names[cpu])
        require(record["subtype"] == subtype, "FAT32 dispatcher subtype mismatch")
        out.append(record)
        seen.add(cpu)
        ranges.append((offset, end))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slice", action="append", required=True, metavar="ARCH=THIN")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-all-cpus", action="store_true")
    args = parser.parse_args()
    try:
        slices = {}
        for arg in args.slice:
            arch, sep, path = arg.partition("=")
            require(sep and arch in CPU and arch not in slices, "expected unique ARCH=THIN entries")
            source = Path(path)
            require(source.is_file() and not source.is_symlink() and source.stat().st_size <= 128 * 1024**2,
                    "invalid thin file or exceeds bounded launcher size")
            slices[arch] = source.read_bytes()
        if args.require_all_cpus:
            require(set(slices) == set(CPU), "missing historical native launcher: " + ", ".join(sorted(set(CPU) - set(slices))))
        output, records = compose(slices)
        with tempfile.TemporaryDirectory(prefix=".fat32-", dir=args.output.parent) as temp:
            path = Path(temp) / "dispatcher"
            path.write_bytes(output)
            path.chmod(0o755)
            os.link(path, args.output)
        print(json.dumps({"format": "FAT32", "bytes": len(output), "slices": records,
                          "scope": "structure only; per-OS runtime and signatures are independent"},
                         indent=2, sort_keys=True))
    except (OSError, ValueError, struct.error) as error:
        parser.exit(1, f"launcher composition: {error}\n")


if __name__ == "__main__":
    main()
