"""Portable structural tests. Synthetic headers never execute."""
import json
from pathlib import Path
import plistlib
import struct
import tempfile
import unittest
from zipfile import ZipFile

from assemble import archive, assemble, mach_architectures, require_complete, verify, MANIFEST, PROFILE_CPUS, GUI_BRIDGE


def executable(path, cpu=0x1000007, subtype=3):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<IIIIIIII", 0xFEEDFACF, cpu, subtype, 2, 0, 0, 0, 0))
    path.chmod(0o755)
    return path


class Assembly(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.launch = executable(self.root / "launcher")
        self.license = self.root / "LICENSE"
        self.license.write_text("testing", encoding="utf-8")
        self.child = self.root / "Source.app"
        self.child_main = executable(self.child / "Contents/MacOS/MacInfo")
        info = {
            "CFBundleIdentifier": "example.macinfo",
            "CFBundlePackageType": "APPL",
            "CFBundleExecutable": "MacInfo",
            "CFBundleShortVersionString": "0.7.0",
            "CFBundleVersion": "24",
        }
        (self.child / "Contents/Info.plist").write_bytes(plistlib.dumps(info))
        self.seal = self.child / "Contents/_CodeSignature/CodeResources"
        self.seal.parent.mkdir()
        self.seal.write_bytes(b"fixture only, never a verified signature")
        self.out = self.root / "Destination.app"

    def run_assembly(self, output=None, payloads=None):
        return assemble(self.launch, payloads if payloads is not None else {"modern": self.child},
                        output or self.out, "0.7.0", "24", self.license, {}, False)

    def test_complete_rejects_partial_and_missing_cpu(self):
        with self.assertRaisesRegex(ValueError, "missing native payloads"):
            assemble(self.launch, {"modern": self.child}, self.out, "0.7.0", "24",
                     self.license, {}, False, complete=True)
        self.assertFalse(self.out.exists())
        payloads = {profile: {"slice_types": [[cpu, 0] for cpu in kinds]}
                    for profile, kinds in PROFILE_CPUS.items()}
        with self.assertRaisesRegex(ValueError, "five distinct"):
            require_complete([[0x1000007, 3]], payloads)
        launchers = [[cpu, 0] for cpu in {7, 18, 0x1000007, 0x1000012, 0x100000c}]
        with self.assertRaisesRegex(ValueError, "GUI bridge"):
            require_complete(launchers, payloads)
        require_complete(launchers, payloads, [[0x1000007, 3]])
        payloads["legacy-leopard"]["slice_types"].pop()
        with self.assertRaisesRegex(ValueError, "all CPU slices"):
            require_complete(launchers, payloads)

    def test_optional_bridge_has_separate_architecture_and_byte_inventory(self):
        bridge = executable(self.root / "Bridge")
        record = assemble(self.launch, {"modern": self.child}, self.out, "0.7.0", "24",
                          self.license, {}, False, gui_bridge=bridge)
        self.assertEqual(record["gui_bridge_slice_types"], [[0x1000007, 3]])
        self.assertEqual((self.out / GUI_BRIDGE).read_bytes(), bridge.read_bytes())
        self.assertEqual(verify(self.out), record)
        (self.out / GUI_BRIDGE).unlink()
        with self.assertRaisesRegex(ValueError, "inventory mismatch"):
            verify(self.out)
        with self.assertRaisesRegex(ValueError, "GUI bridge requires"):
            assemble(self.launch, {"modern": self.child}, self.root / "Bad.app",
                     "0.7.0", "24", self.license, {}, False,
                     gui_bridge=executable(self.root / "WrongBridge", 0x100000c))

    def test_refuse_mislabeled_native_profile(self):
        path = self.child / "Contents/Info.plist"
        info = plistlib.loads(path.read_bytes())
        info["MacInfoBuildProfile"] = "legacy-tiger"
        path.write_bytes(plistlib.dumps(info))
        with self.assertRaisesRegex(ValueError, "declared payload profile"):
            self.run_assembly()

    def test_partial_and_deterministic_trees(self):
        x = self.run_assembly()
        y = self.run_assembly(self.root / "Later.app")
        self.assertEqual(x, y)
        self.assertEqual(verify(self.out), x)
        self.assertEqual(x["macos_payloads"]["modern"]["bundle_id"], "example.macinfo")
        self.assertEqual((self.out / "Contents/Helpers/modern.app/Contents/Info.plist").read_bytes(),
                         (self.child / "Contents/Info.plist").read_bytes())
        self.assertEqual((self.out / "Contents/Helpers/modern.app/Contents/_CodeSignature/CodeResources").read_bytes(),
                         self.seal.read_bytes())
        self.assertIn("big-sur", x["missing_macos_profiles"])
        self.assertIn("classic-fat", x["separate_classic_profiles"])

    def test_deterministic_zip_and_modes(self):
        self.run_assembly()
        p, q = (self.root / name for name in ("prototype-a.zip", "prototype-b.zip"))
        self.assertEqual(archive(self.out, p), archive(self.out, q))
        self.assertEqual(p.read_bytes(), q.read_bytes())
        with ZipFile(p) as z:
            x = z.getinfo("Destination.app/Contents/MacOS/MacInfo")
            self.assertEqual((x.external_attr >> 16) & 0o777, 0o755)
            self.assertEqual(z.read(x), self.launch.read_bytes())
        with self.assertRaises(ValueError):
            archive(self.out, p)

    def test_refuse_symlink_sidecars_and_specials(self):
        for name, create in (
            ("link", lambda p: p.symlink_to(self.launch)),
            ("._file", lambda p: p.touch()),
        ):
            with self.subTest(name=name):
                path = self.child / name
                create(path)
                with self.assertRaises(ValueError):
                    self.run_assembly()
                path.unlink()
                self.assertFalse(self.out.exists())

    def test_no_overwrite(self):
        self.run_assembly()
        with self.assertRaises(ValueError):
            self.run_assembly()

    def test_reject_modified_payload_and_manifest(self):
        self.run_assembly()
        profile = self.out / "Contents/Helpers/modern.app"
        target = profile / "Contents/MacOS/MacInfo"
        target.write_bytes(target.read_bytes() + b"bad")
        with self.assertRaisesRegex(ValueError, "inventory mismatch"):
            verify(self.out)
        target.write_bytes(self.child_main.read_bytes())
        manifest = self.out / MANIFEST
        changed = json.loads(manifest.read_text())
        changed["missing_macos_profiles"] = []
        manifest.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "profile inventory mismatch"):
            verify(self.out)

    def test_unknown_profile(self):
        with self.assertRaises(ValueError):
            self.run_assembly(payloads={"legacy-intel-local": self.child})
        with self.assertRaises(ValueError):
            self.run_assembly(payloads={"classic-fat": self.child})

    def test_fake_header_and_wrong_binary_kind(self):
        self.launch.write_text("#!/bin/sh\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_assembly()
        executable(self.launch)
        b = bytearray(self.launch.read_bytes())
        struct.pack_into("<I", b, 12, 1)
        self.launch.write_bytes(b)
        with self.assertRaises(ValueError):
            self.run_assembly()

    def test_fat_header_bounds_and_match(self):
        a = self.launch.read_bytes()
        b = executable(self.root / "arm", 0x100000C, 0).read_bytes()
        pack = struct.pack(">IIIIIIIIIIII", 0xCAFEBABE, 2,
                           0x1000007, 3, 64, len(a), 0,
                           0x100000C, 0, 96, len(b), 0).ljust(64, b"\0")
        self.launch.write_bytes(pack + a + b)
        self.assertEqual(mach_architectures(self.launch), [[0x1000007, 3], [0x100000C, 0]])
        bad = bytearray(self.launch.read_bytes())
        struct.pack_into(">I", bad, 36, 64)
        self.launch.write_bytes(bad)
        with self.assertRaisesRegex(ValueError, "overlap"):
            mach_architectures(self.launch)

    def test_wrong_profile_arch_and_version(self):
        with self.assertRaisesRegex(ValueError, "CPU"):
            self.run_assembly(payloads={"legacy-cheetah": self.child})
        plist_path = self.child / "Contents/Info.plist"
        info = plistlib.loads(plist_path.read_bytes())
        info["CFBundleVersion"] = "23"
        plist_path.write_bytes(plistlib.dumps(info))
        with self.assertRaisesRegex(ValueError, "version"):
            self.run_assembly()

    def test_duplicate_cpu_different_subtype(self):
        a = self.launch.read_bytes()
        b = executable(self.root / "subtype", subtype=8).read_bytes()
        pack = struct.pack(">IIIIIIIIIIII", 0xCAFEBABE, 2,
                           0x1000007, 3, 64, len(a), 0,
                           0x1000007, 8, 96, len(b), 0).ljust(64, b"\0")
        self.launch.write_bytes(pack + a + b)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            mach_architectures(self.launch)

    def test_case_collision(self):
        (self.child / "FILE").touch()
        (self.child / "file").touch()
        if len([p for p in self.child.iterdir() if p.name.lower() == "file"]) == 2:
            with self.assertRaisesRegex(ValueError, "collision"):
                self.run_assembly()


if __name__ == "__main__":
    unittest.main()
