#!/usr/bin/env python3
"""Assemble/verify a local Phase 7 dispatcher prototype; never fetch or sign code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import stat
import struct
import subprocess
import sys
import re
import unicodedata
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

MACOS = (
    "legacy-cheetah", "legacy-puma", "legacy-jaguar", "legacy-panther",
    "legacy-tiger", "legacy-leopard", "legacy-snow-leopard", "legacy-lion",
    "legacy-intel", "big-sur", "modern",
)
CLASSIC = ("classic-early-68k", "classic-68k", "classic-ppc", "classic-fat")
OUTER_ID = "org.macinfo.MacInfo.Dispatcher"
PPC, PPC64, I386, X64, ARM64 = 18, 0x1000012, 7, 0x1000007, 0x100000c
PROFILE_CPUS = {
    **{p: {PPC} for p in ("legacy-cheetah", "legacy-puma", "legacy-jaguar", "legacy-panther")},
    "legacy-tiger": {PPC, I386},
    "legacy-leopard": {PPC, PPC64, I386, X64},
    "legacy-snow-leopard": {I386, X64},
    "legacy-lion": {X64},
    "legacy-intel": {X64},
    "big-sur": {X64, ARM64},
    "modern": {X64, ARM64},
}
MAIN = Path("Contents/MacOS/MacInfo")
HELPERS = Path("Contents/Helpers")
GUI_BRIDGE = MAIN.with_name("MacInfoGUIBridge")
MANIFEST = Path("Contents/Resources/PrototypeManifest.json")
MACH = {
    b"\xfe\xed\xfa\xce": (">", 28), b"\xce\xfa\xed\xfe": ("<", 28),
    b"\xfe\xed\xfa\xcf": (">", 32), b"\xcf\xfa\xed\xfe": ("<", 32),
}
FAT = {
    b"\xca\xfe\xba\xbe": (">", "IIIII"), b"\xbe\xba\xfe\xca": ("<", "IIIII"),
    b"\xca\xfe\xba\xbf": (">", "IIQQII"), b"\xbf\xba\xfe\xca": ("<", "IIQQII"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def attrs(path):
    if hasattr(os, "listxattr"):
        return os.listxattr(path, follow_symlinks=False)
    if sys.platform == "darwin":
        return subprocess.check_output(["/usr/bin/xattr", str(path)], text=True).splitlines()
    raise ValueError("this host cannot verify absence of extended attributes")


def validate_type(path, directory=False):
    mode = path.lstat().st_mode
    valid = stat.S_ISDIR(mode) if directory else stat.S_ISREG(mode)
    require(valid, f"not a regular {'directory' if directory else 'file'}: {path}")
    require(not (mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX)),
            f"special permission bits refused: {path}")
    require(not attrs(path), f"extended attributes would not be preserved: {path}")
    return stat.S_IMODE(mode)


def validate_ancestors(path):
    for entry in path.absolute().parents:
        require(stat.S_ISDIR(entry.lstat().st_mode), f"unsafe parent path: {entry}")


def reject_fork_artifacts(name):
    require(not name.startswith("._") and name not in {".DS_Store", "__MACOSX"},
            f"fork sidecar or filesystem metadata refused: {name}")


def files(root, omit=None):
    """Inventory paths, modes, and contents; reject symlinks, specials and case collisions."""
    items = {}

    def walk(directory):
        validate_type(directory, directory=True)
        seen = set()
        for path in sorted(directory.iterdir()):
            name = path.name
            reject_fork_artifacts(name)
            key = unicodedata.normalize("NFD", name).casefold()
            require(key not in seen, f"case/normalization collision in {directory}: {name}")
            seen.add(key)
            rel = path.relative_to(root).as_posix()
            if stat.S_ISDIR(path.lstat().st_mode):
                items[rel] = {"mode": validate_type(path, directory=True)}
                walk(path)
            else:
                mode = validate_type(path)
                if Path(rel) != omit:
                    items[rel] = {"mode": mode, "sha256": sha256(path)}
    walk(root)
    return items


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else _sha256(stream)


def _sha256(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def mach_architectures(path):
    """Check executable headers and slice geometry, not dyld linkage or signatures."""
    require(path.is_file() and os.access(path, os.X_OK), f"file not executable: {path}")
    with path.open("rb") as stream:
        length = os.fstat(stream.fileno()).st_size

        def thin(offset, limit):
            require(offset + 28 <= limit, f"truncated Mach-O header: {path}")
            stream.seek(offset)
            h = stream.read(min(limit - offset, 32))
            require(h[:4] in MACH, f"not a Mach-O executable: {path}")
            endian, header = MACH[h[:4]]
            require(len(h) >= header, f"truncated Mach-O header: {path}")
            cputype, subtype, kind, ncmds, cmdsize = struct.unpack_from(endian + "IIIII", h, 4)
            require(kind == 2 and ncmds <= cmdsize // 8 and offset + header + cmdsize <= limit,
                    f"invalid Mach-O executable header: {path}")
            return cputype, subtype

        magic = stream.read(4)
        if magic not in FAT:
            types = [thin(0, length)]
        else:
            endian, fmt = FAT[magic]
            count_bytes = stream.read(4)
            require(len(count_bytes) == 4, f"truncated fat Mach-O header: {path}")
            count, = struct.unpack(endian + "I", count_bytes)
            unit = struct.Struct(endian + fmt)
            start = 8 + count * unit.size
            require(1 <= count <= 64 and start <= length, f"invalid fat Mach-O count: {path}")
            records = [unit.unpack(stream.read(unit.size)) for _ in range(count)]
            types, ranges = [], []
            for cpu, subtype, offset, size, align, *_ in records:
                limit = offset + size
                require(start <= offset < limit <= length and align < 63 and offset % (1 << align) == 0,
                        f"invalid Mach-O slice geometry: {path}")
                require(all(limit <= lo or offset >= hi for lo, hi in ranges),
                        f"overlapping Mach-O slices: {path}")
                require(thin(offset, limit) == (cpu, subtype), f"Mach-O slice/header mismatch: {path}")
                ranges.append((offset, limit))
                types.append((cpu, subtype))
        require(len({cpu for cpu, _ in types}) == len(types), f"duplicate Mach-O architecture: {path}")
        return [[a, b] for a, b in types]


def metadata(path):
    with path.open("rb") as stream:
        value = plistlib.load(stream)
    require(isinstance(value, dict), f"Info.plist must be a dictionary: {path}")
    return value


def payload_info(bundle, profile, version, build):
    info = metadata(bundle / "Contents/Info.plist")
    ident = info.get("CFBundleIdentifier")
    require(info.get("CFBundleExecutable") == "MacInfo"
            and info.get("CFBundlePackageType") == "APPL"
            and isinstance(ident, str) and ident and ident != OUTER_ID,
            f"unexpected native bundle metadata: {bundle}")
    require(info.get("MacInfoBuildProfile", profile) == profile,
            f"unexpected declared payload profile for {profile}: {bundle}")
    require(info.get("CFBundleShortVersionString") == version
            and info.get("CFBundleVersion") == build, f"unexpected payload version: {bundle}")
    types = mach_architectures(bundle / MAIN)
    require({cpu for cpu, _ in types} <= PROFILE_CPUS[profile], f"unexpected payload CPU for {profile}")
    return {"bundle_id": ident, "slice_types": types, "main_sha256": sha256(bundle / MAIN),
            "code_resources_present": (bundle / "Contents/_CodeSignature/CodeResources").is_file()}


def code_check(bundle):
    require(sys.platform == "darwin", "codesign verification requires macOS")
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(bundle)], check=True)


def require_complete(launcher_slices, payloads, gui_bridge=None):
    missing = sorted(set(MACOS) - set(payloads))
    require(not missing, "missing native payloads: " + ", ".join(missing))
    require({cpu for cpu, _ in launcher_slices} == {PPC, PPC64, I386, X64, ARM64},
            "complete package requires five distinct native launcher architectures")
    for profile, record in payloads.items():
        require({cpu for cpu, _ in record["slice_types"]} == PROFILE_CPUS[profile],
                f"complete package requires all CPU slices for {profile}")
    require(gui_bridge and X64 in {cpu for cpu, _ in gui_bridge},
            "complete package requires the modern Intel GUI bridge")



# Old native Apple linkers do not always encode a minimum version command.
# This is a package wiring check, not an assertion about historical startup.
DISPATCHER_FLOORS = {"ppc": "10.0.4", "ppc64": "10.5", "i386": "10.4.4",
                     "x86_64": "10.5", "arm64": "11.0"}


def version_parts(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", value),
            "invalid architecture deployment minimum")
    parts = tuple(map(int, value.split(".")))
    return parts + (0,) * (3 - len(parts))


def require_dispatcher_floors(launcher, minima):
    # This optional import also keeps signer inventory-only loading unchanged.
    from compose_launcher import inspect_fat

    require(set(minima) == set(DISPATCHER_FLOORS), "complete package must declare all dispatcher minima")
    require(launcher.stat().st_size <= 128 * 1024**2, "dispatcher exceeds bounded inspection size")
    slices = inspect_fat(launcher.read_bytes())
    require({record["architecture"] for record in slices} == set(DISPATCHER_FLOORS),
            "complete package requires five distinct native launcher architectures")
    for record in slices:
        arch = record["architecture"]
        encoded = record["encoded_minimum"]
        expected = version_parts(DISPATCHER_FLOORS[arch])
        require(version_parts(minima[arch]) == expected,
                f"unexpected declared dispatcher minimum for {arch}")
        require(encoded is None or version_parts(encoded) <= expected,
                f"encoded {arch} dispatcher minimum {encoded} exceeds {minima[arch]}")


def bridge_architectures(path):
    validate_ancestors(path)
    require(validate_type(path) & 0o111, "GUI bridge is not executable")
    result = mach_architectures(path)
    cpus = {cpu for cpu, _ in result}
    require(X64 in cpus and cpus <= {X64, ARM64},
            "GUI bridge requires an Intel slice and may add only arm64")
    return result


def assemble(launcher, payloads, output, version, build, license_path, minima, verify_signed_inputs,
             complete=False, gui_bridge=None):
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) and re.fullmatch(r"[0-9]+", build),
            "version must be major.minor.patch and build must be decimal")
    require(all(key in {"ppc", "ppc64", "i386", "x86_64", "arm64"}
                and re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", value) for key, value in minima.items()),
            "invalid architecture or version in --minimum")
    require(output.suffix == ".app" and not output.exists() and not output.is_symlink(),
            f"expected a new .app output: {output}")
    validate_ancestors(output)
    validate_ancestors(launcher)
    validate_type(launcher)
    launcher_slices = mach_architectures(launcher)
    validate_ancestors(license_path)
    validate_type(license_path)
    require(not (set(payloads) - set(MACOS)), "unknown or Classic profile in launcher payloads")
    source, info = {}, {}
    for profile, bundle in payloads.items():
        validate_ancestors(bundle)
        require(bundle.suffix == ".app", f"expected native .app source: {bundle}")
        source[profile] = files(bundle)
        info[profile] = payload_info(bundle, profile, version, build)
        if verify_signed_inputs:
            code_check(bundle)
    bridge_slices = bridge_architectures(gui_bridge) if gui_bridge is not None else None
    if complete:
        require_complete(launcher_slices, info, bridge_slices)
        require_dispatcher_floors(launcher, minima)

    with tempfile.TemporaryDirectory(prefix=".macinfo-dispatch-", dir=output.parent) as temp:
        stage = Path(temp) / output.name
        (stage / MAIN.parent).mkdir(parents=True)
        (stage / HELPERS).mkdir()
        (stage / MANIFEST.parent).mkdir()
        shutil.copy2(launcher, stage / MAIN)
        if gui_bridge is not None:
            shutil.copy2(gui_bridge, stage / GUI_BRIDGE)
        shutil.copy2(license_path, stage / "Contents/Resources/LICENSE")
        plist = {
            "CFBundleIdentifier": OUTER_ID,
            "CFBundleExecutable": MAIN.name,
            "CFBundleName": "MacInfo Dispatcher",
            "CFBundlePackageType": "APPL",
            "CFBundleShortVersionString": version,
            "CFBundleVersion": build,
        }
        if minima:
            plist["LSMinimumSystemVersionByArchitecture"] = minima
        (stage / "Contents/Info.plist").write_bytes(plistlib.dumps(plist, sort_keys=True))
        present = {}
        for profile in sorted(payloads):
            child = stage / HELPERS / (profile + ".app")
            shutil.copytree(payloads[profile], child, symlinks=True, copy_function=shutil.copy2)
            require(files(child) == source[profile], f"copy changed bundle contents: {profile}")
            present[profile] = payload_info(child, profile, version, build)
            if verify_signed_inputs:
                code_check(child)
        manifest = {
            "schema": 1,
            "macos_payloads": present,
            "missing_macos_profiles": sorted(set(MACOS) - set(present)),
            "separate_classic_profiles": list(CLASSIC),
            "launcher_slice_types": mach_architectures(stage / MAIN),
            "signing_note": "Assembly retains bundle bytes; no signature validity asserted by the manifest.",
            "files": files(stage, MANIFEST),
        }
        if bridge_slices is not None:
            manifest["gui_bridge_slice_types"] = bridge_slices
        (stage / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        verify(stage)
        require(not output.exists() and not output.is_symlink(), f"output appeared: {output}")
        stage.rename(output)
    return manifest


def verify(bundle):
    validate_ancestors(bundle)
    result = files(bundle, MANIFEST)
    record = json.loads((bundle / MANIFEST).read_text(encoding="utf-8"))
    require(record.get("schema") == 1 and record.get("files") == result, "unexpected manifest or inventory mismatch")
    info = metadata(bundle / "Contents/Info.plist")
    require(info.get("CFBundleIdentifier") == OUTER_ID and info.get("CFBundleExecutable") == MAIN.name
            and info.get("CFBundlePackageType") == "APPL", "unexpected dispatcher bundle identity")
    require(record.get("launcher_slice_types") == mach_architectures(bundle / MAIN), "launcher slice mismatch")
    bridge = bundle / GUI_BRIDGE
    require(record.get("gui_bridge_slice_types") ==
            (bridge_architectures(bridge) if bridge.exists() else None),
            "GUI bridge inventory or architecture mismatch")
    found = {}
    for child in (bundle / HELPERS).iterdir():
        profile = child.stem
        require(child.suffix == ".app" and profile in MACOS, f"unexpected helper: {child}")
        found[profile] = payload_info(child, profile, info.get("CFBundleShortVersionString"), info.get("CFBundleVersion"))
    require(record.get("macos_payloads") == found and record.get("missing_macos_profiles") == sorted(set(MACOS) - set(found))
            and record.get("separate_classic_profiles") == list(CLASSIC), "profile inventory mismatch")
    return record


def archive(bundle, output):
    """Export a verified, pre-sign app. Timestamps are not part of this artifact."""
    require(output.suffix == ".zip" and not output.exists() and not output.is_symlink(),
            f"expected a new ZIP output: {output}")
    validate_ancestors(output)
    verify(bundle)
    root = bundle.name
    require(root.endswith(".app") and "/" not in root, "expected an .app bundle")
    entries = [bundle, *sorted(bundle.rglob("*"))]
    with tempfile.TemporaryDirectory(prefix=".macinfo-archive-", dir=output.parent) as temp:
        candidate = Path(temp) / "archive.zip"
        with ZipFile(candidate, "w", compression=ZIP_DEFLATED) as z:
            for path in entries:
                directory = path.is_dir()
                name = root if path == bundle else root + "/" + path.relative_to(bundle).as_posix()
                mode = validate_type(path, directory=directory)
                info = ZipInfo(name + ("/" if directory else ""))
                info.create_system = 3  # POSIX modes, including executable bits.
                info.external_attr = ((mode | (stat.S_IFDIR if directory else stat.S_IFREG)) << 16)
                info.compress_type = ZIP_DEFLATED
                if directory:
                    z.writestr(info, b"")
                else:
                    with path.open("rb") as source, z.open(info, "w") as member:
                        shutil.copyfileobj(source, member)
        with ZipFile(candidate) as z:
            require(z.testzip() is None, "ZIP verification failed")
            for path in entries:
                directory = path.is_dir()
                name = root if path == bundle else root + "/" + path.relative_to(bundle).as_posix()
                member = z.getinfo(name + ("/" if directory else ""))
                require(stat.S_IMODE(member.external_attr >> 16) == stat.S_IMODE(path.stat().st_mode),
                        f"archive changed modes: {name}")
                if not directory:
                    with z.open(member) as f:
                        require(_sha256(f) == sha256(path), f"archive changed bytes: {name}")
        # Publish only a complete artifact without replacing a pre-existing path.
        os.link(candidate, output)
    return sha256(output)


def key_values(pairs):
    values = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
        require(sep and key and value and key not in values, f"expected a single name=value assignment: {pair}")
        values[key] = value
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    pack = modes.add_parser("assemble")
    pack.add_argument("--launcher", type=Path, required=True)
    pack.add_argument("--gui-bridge", type=Path)
    pack.add_argument("--output", type=Path, required=True)
    pack.add_argument("--license", type=Path, required=True)
    pack.add_argument("--payload", action="append", default=[], metavar="PROFILE=APP")
    pack.add_argument("--minimum", action="append", default=[], metavar="ARCH=VERSION",
                      help="optional outer per-architecture minima, only with separately verified evidence")
    pack.add_argument("--version", required=True)
    pack.add_argument("--build", required=True)
    pack.add_argument("--verify-signed-inputs", action="store_true")
    pack.add_argument("--require-complete", action="store_true",
                      help="require all 11 payloads and all five CPU families")
    check = modes.add_parser("verify")
    check.add_argument("bundle", type=Path)
    check.add_argument("--require-complete", action="store_true")
    zipped = modes.add_parser("archive", help="create a deterministic, pre-sign prototype ZIP")
    zipped.add_argument("bundle", type=Path)
    zipped.add_argument("output", type=Path)
    signed = modes.add_parser("verify-signature", help="macOS codesign check after separate signing; does not check the assembly inventory")
    signed.add_argument("bundle", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "assemble":
            record = assemble(args.launcher, {k: Path(v) for k, v in key_values(args.payload).items()},
                              args.output, args.version, args.build, args.license,
                              key_values(args.minimum), args.verify_signed_inputs, args.require_complete, args.gui_bridge)
        elif args.action == "verify":
            record = verify(args.bundle)
            if args.require_complete:
                require_complete(record["launcher_slice_types"], record["macos_payloads"],
                                 record.get("gui_bridge_slice_types"))
                require_dispatcher_floors(args.bundle / MAIN,
                                          metadata(args.bundle / "Contents/Info.plist").get(
                                              "LSMinimumSystemVersionByArchitecture", {}))
        elif args.action == "archive":
            print(archive(args.bundle, args.output), args.output.name)
            return
        else:
            validate_ancestors(args.bundle)
            validate_type(args.bundle, directory=True)
            code_check(args.bundle)
            print("macOS codesign verification passed (not Gatekeeper or notarization).")
            return
        print("Supplied: " + (", ".join(sorted(record["macos_payloads"])) or "(none)"))
        print("Missing: " + ", ".join(record["missing_macos_profiles"]))
        print("Classic (separate): " + ", ".join(record["separate_classic_profiles"]))
    except (OSError, ValueError, TypeError, plistlib.InvalidFileException, subprocess.CalledProcessError) as error:
        parser.exit(1, f"packaging: {error}\n")


if __name__ == "__main__":
    main()
