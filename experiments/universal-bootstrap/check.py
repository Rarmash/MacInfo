#!/usr/bin/env python3
"""Independent LLVM disassembly and structural LC_UNIXTHREAD checks."""
from ctypes import *
from pathlib import Path
import struct
import sys

lib = CDLL("libLLVM.so.19.1")
for target in ("PowerPC", "X86"):
    for component in ("TargetInfo", "Target", "TargetMC", "Disassembler"):
        getattr(lib, "LLVMInitialize" + target + component)()
lib.LLVMCreateDisasm.argtypes = [c_char_p, c_void_p, c_int, c_void_p, c_void_p]
lib.LLVMCreateDisasm.restype = c_void_p
lib.LLVMDisasmInstruction.argtypes = [c_void_p, c_char_p, c_uint64, c_uint64, c_char_p, c_size_t]
lib.LLVMDisasmInstruction.restype = c_size_t
lib.LLVMDisasmDispose.argtypes = [c_void_p]
for name in sys.argv[1:]:
    x = Path(name).read_bytes()
    order = ">" if x[0] == 0xfe else "<"
    magic, cpu, subtype, typ, ncmds, cmdsize, flags = struct.unpack_from(order + "7I", x)
    wide = magic == 0xfeedfacf
    pos = 32 if wide else 28
    start = pos
    assert (typ, ncmds, flags) == (2, 3, 1)
    triple, expect_flavor, count, pc_at, syscall = {
        18: (b"powerpc-apple-darwin", 1, 40, 0, "sc"),
        0x1000012: (b"powerpc64-apple-darwin", 5, 76, 0, "sc"),
        7: (b"i386-apple-darwin", 1, 16, 40, "int"),
        0x1000007: (b"x86_64-apple-darwin", 4, 42, 128, "syscall"),
    }[cpu]
    commands = []
    code = None
    pc = None
    for _ in range(ncmds):
        cmd, size = struct.unpack_from(order + "2I", x, pos)
        commands.append(cmd)
        assert size and pos + size <= start + cmdsize
        if cmd == 5:
            flavor, words = struct.unpack_from(order + "2I", x, pos + 8)
            assert flavor == expect_flavor and words == count and words * 4 + 16 == size
            pc = struct.unpack_from(order + ("Q" if wide else "I"), x, pos + 16 + pc_at)[0]
        if x[pos+8:pos+14] == b"__TEXT":
            segfmt = "QQQQIIII" if wide else "IIIIIIII"
            seg = struct.unpack_from(order + segfmt, x, pos + 24)
            assert seg[2] == 0 and seg[3] == len(x) and seg[4:7] == (5,5,1)
            address, length, off = struct.unpack_from(order + ("QQI" if wide else "III"),
                                                      x, pos + 24 + struct.calcsize(order + segfmt) + 32)
            assert address == seg[0] + off and off + length < len(x)
            code = x[off:off+length]
        pos += size
    assert commands == ([25,25,5] if wide else [1,1,5])
    assert pos == start + cmdsize and pc == address and code
    d = lib.LLVMCreateDisasm(triple, None, 0, None, None)
    assert d
    seen = []
    while code:
        out = create_string_buffer(128)
        n = lib.LLVMDisasmInstruction(d, code, len(code), address, out, len(out))
        assert n
        seen.append(out.value.decode().strip())
        address += n
        code = code[n:]
    assert seen[-1].split()[0] == syscall
    lib.LLVMDisasmDispose(d)
    print(f"{Path(name).name}: LC_UNIXTHREAD flavor {flavor}, {words} words, pc {pc:#x}, {', '.join(seen)}")
