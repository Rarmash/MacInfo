import struct
import tempfile
import unittest
from pathlib import Path

from assemble import DISPATCHER_FLOORS, require_dispatcher_floors

from compose_launcher import CPU, ORDER, compose, inspect, inspect_fat


def thin(arch, dynamic=True, record=None, minimum=0x0a0500):
    cpu = CPU[arch]
    wide = bool(cpu & 0x01000000)
    endian = ">" if arch in ("ppc", "ppc64") else "<"
    words = lambda *values: struct.pack(endian + "I" * len(values), *values)
    def linked(name, is_dyld):
        offset = 12 if is_dyld else 24
        path = name + b"\0"
        path = path.ljust((len(path) + 3) & ~3, b"\0")
        return words(14 if is_dyld else 12, offset + len(path), offset) + bytes(offset - 12) + path
    base = 0x100000000 if wide else 0x1000
    is_ppc = arch in ("ppc", "ppc64")
    if record is None:
        if is_ppc:
            count = 76 if wide else 40
            reg = struct.pack(endian + ("Q" if wide else "I"), base + 4)
            record = words(5, 16 + 4 * count, 5 if wide else 1, count)
            record += reg + bytes(4 * count - len(reg))
        else:
            record = words(5, 20, 1, 1, 0)
    commands = [record]
    if is_ppc:
        fmt = endian + ("II16sQQQQIIII" if wide else "II16sIIIIIIII")
        commands.append(struct.pack(fmt, 0x19 if wide else 1,
                                    struct.calcsize(fmt), b"__TEXT",
                                    base, 0x1000, 0, 64, 7, 5, 0, 0))
    if dynamic:
        commands += [linked(b"/usr/lib/dyld", True), linked(b"/usr/lib/libSystem.B.dylib", False)]
    if minimum is not None:
        commands += [words(0x24, 16, minimum, 0)]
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

    def test_rejects_ppc64_wrong_endian_or_unmapped_entry(self):
        for addr in [0x00000d6800000000, 0x100000003, 0x100000040]:
            with self.subTest(addr=addr):
                r = struct.pack(">IIIIQ", 5, 320, 5, 76, addr) + bytes(296)
                with self.assertRaisesRegex(ValueError, "SRR0"):
                    inspect(thin("ppc64", record=r), "ppc64")

    def test_incomplete_thread_state_is_rejected(self):
        for payload in [struct.pack("<3I", 1, 4, 0),
                        struct.pack("<3I", 1, 0, 0),
                        struct.pack("<4I", 1, 1, 0, 2)]:
            with self.subTest(payload=payload):
                record = struct.pack("<2I", 5, 8 + len(payload)) + payload
                with self.assertRaisesRegex(ValueError, "LC_UNIXTHREAD state"):
                    inspect(thin("i386", record=record), "i386")

    def test_verify_each_fat_slice(self):
        fat, _ = compose({a: thin(a) for a in ORDER})
        self.assertEqual([x["architecture"] for x in inspect_fat(fat)], list(ORDER))
        edited = bytearray(fat)
        struct.pack_into(">I", edited, 12, 1)
        with self.assertRaisesRegex(ValueError, "subtype mismatch"):
            inspect_fat(edited)

    def test_complete_rejects_late_dispatcher_floor(self):
        def launcher(ppc_min):
            floors = {"ppc": ppc_min, "ppc64": 0x0a0500, "i386": 0x0a0400,
                      "x86_64": 0x0a0500, "arm64": 0x0b0000}
            return compose({a: thin(a, minimum=floors[a]) for a in ORDER})[0]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "dispatcher"
            path.write_bytes(launcher(0x0a0500))
            with self.assertRaisesRegex(ValueError, "encoded ppc dispatcher minimum"):
                require_dispatcher_floors(path, DISPATCHER_FLOORS)
            path.write_bytes(launcher(None))
            require_dispatcher_floors(path, DISPATCHER_FLOORS)

    def test_diagnostic_and_wrong_arch_fail(self):
        with self.assertRaisesRegex(ValueError, "diagnostic stubs"):
            compose({"ppc": thin("ppc", False)})
        with self.assertRaisesRegex(ValueError, "not a thin"):
            compose({"ppc": thin("i386")})
        with self.assertRaisesRegex(ValueError, "invalid Mach-O"):
            compose({"ppc": thin("ppc")[:-1]})
