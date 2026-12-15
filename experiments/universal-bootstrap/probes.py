#!/usr/bin/env python3
"""Emit dependency-free historical Darwin Mach-O exit probes, not launchers."""
import argparse
from pathlib import Path
import struct

# name: byte order, CPU type, subtype, thread flavor, state words, PC word, opcode
ARCHES = {
    "ppc": (">", 18, 0, 1, 40, 0, "386000293800000144000002"),
    "ppc64": (">", 0x01000012, 0, 5, 76, 0, "3860002a3800000144000002"),
    "i386": ("<", 7, 3, 1, 16, 10, "6a2b6a00b801000000cd80"),
    "x86_64": ("<", 0x01000007, 3, 4, 42, 32, "bf2c000000b8010000020f05"),
}


def make(architecture):
    order, cpu, subtype, flavor, words, pc_word, code = ARCHES[architecture]
    code = bytes.fromhex(code)
    wide = bool(cpu & 0x01000000)
    base = 0x100000000 if wide else 0x10000
    page = 4096
    offset = 1024
    pack = lambda form, *values: struct.pack(order + form, *values)
    state = bytearray(words * 4)
    state[pc_word * 4:pc_word * 4 + (8 if wide else 4)] = pack("Q" if wide else "I", base + offset)
    segment_code = 0x19 if wide else 1
    seg_form, sec_form = ("II16sQQQQIIII", "16s16sQQIIIIIIII") if wide else ("II16sIIIIIIII", "16s16sIIIIIIIII")
    seg_size, sec_size = struct.calcsize(order + seg_form), struct.calcsize(order + sec_form)
    commands = [
        pack(seg_form, segment_code, seg_size, b"__PAGEZERO", 0, base, 0, 0, 0, 0, 0, 0),
        pack(seg_form, segment_code, seg_size + sec_size, b"__TEXT", base, page, 0, page, 5, 5, 1, 0) +
        pack(sec_form, b"__text", b"__TEXT", base + offset, len(code), offset, 2, 0, 0,
             0x80000400, 0, 0, *([0] if wide else [])),
        pack("IIII", 5, 16 + len(state), flavor, words) + state,
    ]
    header = pack("IIIIIII" + ("I" if wide else ""), 0xfeedfacf if wide else 0xfeedface,
                  cpu, subtype, 2, len(commands), sum(map(len, commands)), 1,
                  *([0] if wide else []))
    prefix = header + b"".join(commands)
    assert len(prefix) <= offset and offset + len(code) < page
    return (prefix.ljust(offset, b"\0") + code).ljust(page, b"\0")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    opt = cli.parse_args()
    opt.output.mkdir(parents=True, exist_ok=True)
    for name in ARCHES:
        path = opt.output / ("exit-" + name)
        path.write_bytes(make(name))
        path.chmod(0o755)
