import struct
import unittest

from compose_launcher import CPU, ORDER, compose


def thin(arch, dynamic=True):
    cpu = CPU[arch]
    wide = bool(cpu & 0x01000000)
    endian = ">" if arch in ("ppc", "ppc64") else "<"
    words = lambda *values: struct.pack(endian + "I" * len(values), *values)
    def linked(name, is_dyld):
        offset = 12 if is_dyld else 24
        path = name + b"\0"
        path = path.ljust((len(path) + 3) & ~3, b"\0")
        return words(14 if is_dyld else 12, offset + len(path), offset) + bytes(offset - 12) + path
    commands = [words(5, 16, 0, 0)]
    if dynamic:
        commands += [linked(b"/usr/lib/dyld", True), linked(b"/usr/lib/libSystem.B.dylib", False)]
    commands += [words(0x24, 16, 0x0a0500, 0)]
    h = words(0xfeedfacf if wide else 0xfeedface, cpu, 3, 2, len(commands),
              sum(map(len, commands)), 0)
    return h + (bytes(4) if wide else b"") + b"".join(commands)


class Composer(unittest.TestCase):
    def test_all_structures_and_determinism(self):
        fixture = {name: thin(name) for name in reversed(ORDER)}
        out, records = compose(fixture)
        self.assertEqual((out, records), compose(dict(reversed(list(fixture.items())))))
        self.assertEqual(struct.unpack_from(">II", out), (0xcafebabe, 5))
        for index, name in enumerate(ORDER):
            cpu, _, pos, size, shift = struct.unpack_from(">IIIII", out, 8 + index * 20)
            self.assertEqual(cpu, CPU[name])
            self.assertEqual(pos % (1 << shift), 0)
            self.assertEqual(out[pos:pos + size], fixture[name])

    def test_diagnostic_and_wrong_arch_fail(self):
        with self.assertRaisesRegex(ValueError, "diagnostic stubs"):
            compose({"ppc": thin("ppc", False)})
        with self.assertRaisesRegex(ValueError, "not a thin"):
            compose({"ppc": thin("i386")})
        with self.assertRaisesRegex(ValueError, "invalid Mach-O"):
            compose({"ppc": thin("ppc")[:-1]})
