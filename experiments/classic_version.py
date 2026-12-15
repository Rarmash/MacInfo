#!/usr/bin/env python3
"""Check Classic vers metadata against the shared Xcode/legacy build version."""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from classic_resources import read_macbinary


def release(root):
    project = (root / "platforms/modern-macos/MacInfo.xcodeproj/project.pbxproj").read_text()
    versions = set(re.findall(r'MARKETING_VERSION\s*=\s*"([^"]+)"\s*;', project))
    builds = set(re.findall(r"CURRENT_PROJECT_VERSION\s*=\s*(\d+)\s*;", project))
    if len(versions) != 1 or len(builds) != 1:
        raise ValueError("Inconsistent project marketing versions or build numbers")
    return versions.pop(), builds.pop()


def verify(resource, version, build):
    parts = version.split(".")
    if len(parts) != 3 or not all(p.isascii() and p.isdecimal() for p in parts):
        raise ValueError("Expected major.minor.patch in the project version")
    major, minor, patch = map(int, parts)
    if major > 99 or minor > 9 or patch > 9:
        raise ValueError("Version cannot be represented in a Classic vers resource")
    short = version.encode("ascii")
    long = f"MacInfo {version} ({build})".encode("ascii")
    # NumVersion: packed BCD, release stage and zero prerelease revision.
    # MacInfo uses the US region code, then two Pascal strings.
    expected = bytes(((major // 10) * 16 + major % 10, minor * 16 + patch,
                      0x80, 0, 0, 0, len(short))) + short + bytes((len(long),)) + long
    if resource != expected:
        raise ValueError(f"Classic vers resource does not match MacInfo {version} ({build})")


def verify_binary(binary, root):
    version, build = release(root)
    _, _, _, resources = read_macbinary(binary)
    verify(resources.get((b"vers", 1)), version, build)
    return version, build


if __name__ == "__main__":
    version, build = verify_binary(Path(sys.argv[1]), Path(__file__).resolve().parents[1])
    print(f"Classic vers: MacInfo {version} (build {build})")
