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
profile, *components = sys.argv[3:]
artifact = bytearray((output / "MacInfo.bin").read_bytes())
# Set the Finder bundle flag for the BNDL resource and normalize timestamps.
artifact[73] |= 0x20
struct.pack_into(">II", artifact, 91, 3850070400, 3850070400)
struct.pack_into(">H", artifact, 124, binascii.crc_hqx(artifact[:124], 0))
checksum = f"{hashlib.sha256(artifact).hexdigest()}  MacInfo.bin\n"
dist = output.parent / "dist"
dist.mkdir(exist_ok=True)
archive = dist / f"MacInfo-0.6.1-{profile}.zip"
with tempfile.TemporaryDirectory(dir=dist) as temporary:
    staging = Path(temporary)
    candidate = staging / archive.name
    with ZipFile(candidate, "w") as bundle:
        for name, data in (
            ("MacInfo.bin", artifact),
            ("LICENSE", (root / "LICENSE").read_bytes()),
            ("INSTALL.txt", (Path(__file__).parent / "INSTALL.txt").read_text().replace("@PROFILE@", profile).encode()),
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
    subprocess.run([sys.executable, verifier, *arguments], check=True)
    candidate.replace(archive)
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n")
print(archive)
