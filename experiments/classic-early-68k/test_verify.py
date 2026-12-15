#!/usr/bin/env python3
"""Exercise the early CODE comparison with a real linked startup probe."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
import verify
from audit import baseline as instruction_audit


class PackagedCode(unittest.TestCase):
    def test_missing_main_segment_lock(self):
        offsets = {}
        verify.baseline.read_macbinary(binary, attribute_offsets=offsets)
        blob = bytearray(binary.read_bytes())
        blob[offsets[verify.CODE_MAIN]] &= ~verify.RES_LOCKED
        with tempfile.TemporaryDirectory() as work:
            damaged = Path(work) / "Unlocked.bin"
            damaged.write_bytes(blob)
            with redirect_stdout(io.StringIO()):
                verify.baseline.verify(damaged, elf)
                with self.assertRaisesRegex(ValueError, "must be locked"):
                    verify.verify(damaged, elf)
                verify.lock_main_segment(damaged)
                verify.verify(damaged, elf)
            self.assertEqual(damaged.read_bytes(), binary.read_bytes())

    def test_decoder_agreement_does_not_make_supervisor_instructions_safe(self):
        for opcode in ("movew %d0,%sr", "movel %a0,%usp", "oriw #1,%sr"):
            with self.subTest(opcode=opcode):
                with self.assertRaisesRegex(ValueError, "privileged instruction"):
                    instruction_audit.reject_privileged_or_fpu(opcode)
        instruction_audit.reject_privileged_or_fpu("movew %d0,%ccr")

    def test_modified_code_beyond_entry(self):
        verify.verify(binary, elf)
        _, _, original_fork, resources = verify.baseline.read_macbinary(binary)
        code = resources[b"CODE", 1]
        blob = bytearray(binary.read_bytes())
        # Packaged early profile has no data fork; its resource fork starts
        # directly after the MacBinary header. Flip code, not header/CRC.
        self.assertEqual(bytes(blob[128:128 + len(original_fork)]), original_fork)
        code_offset = original_fork.index(code)
        blob[128 + code_offset + 32] ^= 1
        with tempfile.TemporaryDirectory() as work:
            damaged = Path(work) / "ModifiedCode.bin"
            damaged.write_bytes(blob)
            # Demonstrate what slipped through the earlier trampoline check.
            with redirect_stdout(io.StringIO()):
                verify.baseline.verify(damaged, elf)
                with self.assertRaisesRegex(ValueError, "Packaged CODE differs"):
                    verify.verify(damaged, elf)


if __name__ == "__main__":
    binary, elf = map(Path, sys.argv[1:])
    unittest.main(argv=[sys.argv[0]])
