#!/usr/bin/env python3
"""Check XCOFF program csects, excluding the AIX traceback records."""
import argparse
from pathlib import Path
import re
import subprocess


def audit(objdump, executable):
    table = subprocess.check_output([objdump, "-t", executable], text=True)
    sections = sorted(
        (int(address, 16), int(length))
        for address, length in re.findall(
            r"\(sec\s+1\)[^\n]+ 0x([0-9a-f]+) [^\n]+\n"
            r"AUX val\s+(\d+) [^\n]+ typ 1 algn \d+ clss 0\b", table
        ) if int(length)
    )
    if not sections:
        raise ValueError("No PowerPC XCOFF program csects")
    disassembly = subprocess.check_output([objdump, "-d", executable], text=True)
    instructions = {}
    for address, word, mnemonic in re.findall(
        r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2} ){3}[0-9a-f]{2})\s+(\S+)",
        disassembly, re.MULTILINE,
    ):
        instructions[int(address, 16)] = int(word.replace(" ", ""), 16), mnemonic

    count = 0
    for start, length in sections:
        jump_table = None
        for address in range(start, start + length, 4):
            if address not in instructions:
                raise ValueError(f"Undecoded program word at {address:#x}")
            word, mnemonic = instructions[address]
            if jump_table is not None and mnemonic == ".long":
                displacement = word if word < 0x80000000 else word - 0x100000000
                target = jump_table + displacement
                if displacement % 4 == 0 and start <= target < start + length:
                    continue
            jump_table = address + 4 if mnemonic == "bctr" else None
            if word == 0:
                break  # AIX ABI traceback starts with an illegal zero word.
            count += 1
            if re.match(r"^(?:v|lv|stv|dst|dss|rld|rotld|sradi|cmp[ld]*di|"
                        r"ld\b|std\b|ld[ux]|std[ux]|mfocrf|mtocrf)", mnemonic) or mnemonic == ".long":
                raise ValueError(f"Unexpected instruction {mnemonic} at {address:#x}")
    print(f"{Path(executable).name}: {count} instructions in {len(sections)} program csects")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("objdump")
    parser.add_argument("executable", type=Path)
    arguments = parser.parse_args()
    audit(arguments.objdump, arguments.executable)
