"""Produce a deterministic ZIP of the fork-preserving MacBinary payload."""
import binascii
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root, output = map(Path, sys.argv[1:3])
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "experiments"))
from classic_version import verify_binary

version, build = verify_binary(output / "MacInfo.bin", root)
profile, *components = sys.argv[3:]
artifact = bytearray((output / "MacInfo.bin").read_bytes())
# Set the Finder bundle flag for the BNDL resource and normalize timestamps.
artifact[73] |= 0x20
struct.pack_into(">II", artifact, 91, 3850070400, 3850070400)
struct.pack_into(">H", artifact, 124, binascii.crc_hqx(artifact[:124], 0))
checksum = f"{hashlib.sha256(artifact).hexdigest()}  MacInfo.bin\n"
dist = output.parent / "dist"
dist.mkdir(exist_ok=True)
stem = f"MacInfo-{version}-{profile}"
archive = dist / f"{stem}.zip"
early = profile == "classic-early-68k"
install = Path(__file__).parent / ("INSTALL-early.txt" if early else "INSTALL.txt")
install_text = install.read_text().replace("@PROFILE@", profile)
if not install_text.startswith(f"MacInfo {version} (build {build}), {profile}\n"):
    raise ValueError("Install guide version does not match the binary")
with tempfile.TemporaryDirectory(dir=dist) as temporary:
    staging = Path(temporary)
    candidate = staging / archive.name
    with ZipFile(candidate, "w") as bundle:
        for name, data in (
            ("MacInfo.bin", artifact),
            ("LICENSE", (root / "LICENSE").read_bytes()),
            ("INSTALL.txt", install_text.encode()),
            ("SHA256.txt", checksum.encode()),
        ):
            info = ZipInfo(name)
            info.compress_type = ZIP_DEFLATED
            bundle.writestr(info, data)
    with ZipFile(candidate) as bundle:
        restored = bundle.read("MacInfo.bin")
    if restored != artifact:
        raise ValueError("Archive round trip changed the MacBinary")
    binary = staging / "MacInfo.bin"
    binary.write_bytes(restored)
    verifier = root / "experiments" / profile / "verify.py"
    if profile == "classic-fat":
        arguments = [*components, binary]
    else:
        extension, = components
        arguments = [binary, output / f"MacInfo.{extension}", "--product"]
    verification = subprocess.check_output([sys.executable, verifier, *arguments], text=True)
    print(verification, end="")
    if early:
        disk = staging / f"{stem}-400k.dsk"
        verification += subprocess.check_output(
            [sys.executable, Path(__file__).with_name("mfs.py"), "build", binary, disk], text=True)
        print(verification.splitlines()[-1])
        standalone = staging / f"{stem}.bin"
        binary.rename(standalone)
        checksums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                            for p in (candidate, standalone, disk))
        report = staging / f"{stem}-verification.txt"
        report.write_text(verification + "\nHistorical runtime: not established by packaging.\n" + checksums)
        sums = staging / f"{stem}-SHA256.txt"
        sums.write_text(checksums)
        for file in (standalone, disk, report, sums):
            file.replace(dist / file.name)
    candidate.replace(archive)
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n")
print(archive)
