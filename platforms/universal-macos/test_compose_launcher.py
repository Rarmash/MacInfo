import struct
import unittest

from compose_launcher import CPU, ORDER, compose, inspect


def thin(arch, dynamic=True, record=None):
    cpu = CPU[arch]
    wide = bool(cpu & 0x01000000)
    endian = ">" if arch in ("ppc", "ppc64") else "<"
    words = lambda *values: struct.pack(endian + "I" * len(values), *values)
    def linked(name, is_dyld):
        offset = 12 if is_dyld else 24
        path = name + b"\0"
        path = path.ljust((len(path) + 3) & ~3, b"\0")
        return words(14 if is_dyld else 12, offset + len(path), offset) + bytes(offset - 12) + path
    if record is None:
        record = words(5, 20, 1, 1, 0)
    commands = [record]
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

    def test_historical_i386_thread_states_are_distinguished(self):
        for flavor, count in [(0xffffffff, 16), (1, 16), (1, 17)]:
            with self.subTest(flavor=flavor, count=count):
                record = struct.pack("<4I", 5, 16 + 4 * count, flavor, count) + bytes(4 * count)
                self.assertEqual(inspect(thin("i386", record=record), "i386")["thread_states"],
                                 [{"flavor": f"0x{flavor:08x}", "word_count": count}])

    def test_incomplete_thread_state_is_rejected(self):
        for payload in [struct.pack("<3I", 1, 4, 0),
                        struct.pack("<3I", 1, 0, 0),
                        struct.pack("<4I", 1, 1, 0, 2)]:
            with self.subTest(payload=payload):
                record = struct.pack("<2I", 5, 8 + len(payload)) + payload
                with self.assertRaisesRegex(ValueError, "LC_UNIXTHREAD state"):
                    inspect(thin("i386", record=record), "i386")

    def test_diagnostic_and_wrong_arch_fail(self):
        with self.assertRaisesRegex(ValueError, "diagnostic stubs"):
            compose({"ppc": thin("ppc", False)})
        with self.assertRaisesRegex(ValueError, "not a thin"):
            compose({"ppc": thin("i386")})
        with self.assertRaisesRegex(ValueError, "invalid Mach-O"):
            compose({"ppc": thin("ppc")[:-1]})
