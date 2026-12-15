#!/usr/bin/env python3
"""Audit the entire linked Motorola 68000 range and early entry invariants."""
import argparse
import importlib.util
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
shared = Path(__file__).resolve().parents[1] / "classic-68k"
spec = importlib.util.spec_from_file_location("audit_shared_68k", shared / "audit.py")
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)


def block(asm, symbol):
    parts = asm.split(f"<{symbol}>:\n", 1)
    if len(parts) != 2:
        raise ValueError(f"Missing linked {symbol}")
    return parts[1].split("\n\n", 1)[0]


def verify(prefix, elf, failure):
    asm = baseline.audit(prefix, elf, "68000")
    baseline.audit_startup(asm, failure)
    entry, relocator = block(asm, "_start"), block(asm, "Retro68Relocate")
    if not re.search(r"\.short 0xa9f4\b", entry):
        raise ValueError("Early entry does not directly return to Finder")
    if re.search(r"<(?:atexit|exit|Retro68CallConstructors)>", asm):
        raise ValueError("Generic C runtime exit/constructors linked")
    if bool(re.search(r"\.short 0xa11e\b", relocator)) == failure:
        raise ValueError("Original nonclear NewPtr must be present except in the forced-failure probe")
    return asm


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("prefix")
    p.add_argument("elf", type=Path)
    p.add_argument("--failure", action="store_true")
    p.add_argument("--report", type=Path)
    args = p.parse_args()
    asm = verify(args.prefix, args.elf, args.failure)
    if args.report:
        args.report.write_text(asm)
