#!/usr/bin/env python3
"""Exercise Startup/QuickDraw against Executor 2000, not historical Mac OS."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile


def run_smoke(executor, output):
    # Executor creates its own reimplementation of the System Folder. Do not
    # read a user's real System Folder, and capture only selected trace lines.
    def run(name, relative, required, prohibited=(), interactive=False):
        app = output / relative
        if not app.is_file() or not app.with_name("%" + app.name).is_file():
            raise ValueError(f"{name}: both AppleDouble files are required")
        with tempfile.TemporaryFile() as logs:
            try:
                status = subprocess.run(
                    [executor, "-nosound", "-logtraps", app],
                    env=env, stdout=logs, stderr=subprocess.STDOUT, timeout=2).returncode
            except subprocess.TimeoutExpired:
                status = None
            if (interactive and status is not None) or (not interactive and status != 0):
                raise ValueError(f"{name}: unexpected process status {status}")
            logs.seek(0)
            trace = logs.read().decode(errors="replace")
        for pattern in required:
            if not re.search(r"^  " + pattern, trace, re.MULTILINE):
                raise ValueError(f"{name}: did not observe {pattern}")
        for pattern in prohibited:
            if re.search(r"^  " + pattern, trace, re.MULTILINE):
                raise ValueError(f"{name}: unexpectedly observed {pattern}")
        print(f"{name}: " + ("QuickDraw updates and event polling observed; stopped by timeout"
                            if interactive else "expected trap trace and normal exit"))

    with tempfile.TemporaryDirectory() as home:
        env = os.environ.copy()
        env["HOME"] = home
        env.pop("SystemFolder", None)
        run("Entry probe", "probes/OriginalEntry.ad",
            (r"LoadSeg ", r"SysBeep\(8\)", r"ExitToShell\("), (r"SysBeep\(35\)",))
        run("Window probe", "probes/OriginalWindow.ad",
            (r"NewWindow\(", r"BeginUpdate\(", r"DrawText\(.*?, 0, 37\)",
             r"EndUpdate\(", r"GetNextEvent\("), interactive=True)
        run("Forced allocation refusal", "probes/OriginalAllocationFailure.ad",
            (r"LoadSeg ", r"ExitToShell\("), (r"_NewPtr_flags\(", r"SysBeep\("))
        run("MacInfo", "MacInfo.ad",
            (r"GetNewWindow\(", r"DrawMenuBar\(", r"BeginUpdate\(",
             r"DrawText\(", r"EndUpdate\(", r"SystemTask\(", r"GetNextEvent\("),
            interactive=True)
    print("Executor reimplements Toolkit/OS; this does not exercise a 64 KiB ROM or original System/Finder.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executor", type=Path)
    parser.add_argument("build_output", type=Path)
    args = parser.parse_args()
    run_smoke(args.executor.resolve(), args.build_output.resolve())
