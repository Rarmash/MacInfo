#!/usr/bin/env python3
"""Compare the final linked executable region under two Motorola decoders."""
import argparse
from pathlib import Path
import re
import subprocess


def reject_privileged_or_fpu(instructions):
    # The decoder can agree on supervisor-only instructions. A read of SR
    # also becomes privileged on later processors, so reject both directions.
    if re.search(r"%(?:fp[0-7]|fpcr|fpsr|fpiar|sr|usp)\b|^(?:f[a-z]+|movec|reset|stop|rte)\b",
                 instructions, re.MULTILINE):
        raise ValueError("FPU or privileged instruction in executable range")


def audit(prefix, elf, cpu):
    def run(tool, *args):
        return subprocess.check_output([f"{prefix}-{tool}", *args, elf], text=True)

    symbols = {
        row[2]: int(row[0], 16)
        for line in run("nm", "-n").splitlines()
        if len(row := line.split()) == 3
    }
    header = run("readelf", "-h")
    entry = re.search(r"Entry point address:\s*(0x[0-9a-f]+)", header)
    if not entry or int(entry[1], 16) != symbols["_start"] or symbols["_entry_trampoline"] != 0:
        raise ValueError("Unexpected ELF entry or resource trampoline")
    if run("nm", "-u").strip() and any(
        line.split()[0] != "w" for line in run("nm", "-u").splitlines()
    ):
        raise ValueError("Unresolved strong symbol in linked ELF")

    stop = f"--stop-address={symbols['__EH_FRAME_BEGIN__']}"
    baseline = run("objdump", "-d", "-m", f"m68k:{cpu}", stop)
    advanced = run("objdump", "-d", "-m", "m68k:68040", stop)
    if baseline != advanced:
        raise ValueError(f"{cpu} and 68040 decode executable instructions differently")
    instructions = "\n".join(
        "\t".join(fields[2:]) for line in baseline.splitlines()
        if re.match(r"^\s*[0-9a-f]+:", line) and len(fields := line.split("\t")) >= 3
    )
    reject_privileged_or_fpu(instructions)
    if re.search(r"^\.short 0x(?!a[0-9a-f]{3}\b)[0-9a-f]+", instructions, re.MULTILINE):
        raise ValueError("Unexpected unrecognized instruction outside the Macintosh trap space")
    print(f"{elf.name}: {cpu} decode matches 68040, no FPU instructions, "
          f"BSS {symbols['_ebss'] - symbols['_sbss']} bytes")
    return baseline


def audit_startup(disassembly, forced_failure):
    relocator = disassembly.split("<Retro68Relocate>:\n", 1)[1].split("\n\n", 1)[0]
    if not re.search(r"303c a89f[^\n]*\n[^\n]*\.short 0xa746", relocator):
        raise ValueError("Startup does not look up _Unimplemented in the Toolbox table")
    if ".short 0xa9f4" not in relocator:
        raise ValueError("Startup has no pre-main ExitToShell path")
    allocation = {trap for trap in ("0xa31e", "0xa71e") if f".short {trap}" in relocator}
    expected = set() if forced_failure else {"0xa31e", "0xa71e"}
    if allocation != expected:
        raise ValueError("Unexpected startup allocation traps")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix")
    parser.add_argument("elf", type=Path)
    parser.add_argument("--cpu", default="68000", choices=("68000", "68020"))
    parser.add_argument("--report", type=Path)
    parser.add_argument("--startup", choices=("normal", "failure"))
    args = parser.parse_args()
    disassembly = audit(args.prefix, args.elf, args.cpu)
    if args.startup:
        audit_startup(disassembly, args.startup == "failure")
    if args.report:
        args.report.write_text(disassembly)
