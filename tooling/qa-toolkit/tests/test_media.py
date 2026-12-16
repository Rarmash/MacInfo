import json
import tempfile
import unittest
from pathlib import Path
from toolkit.media_inventory import inventory, register

class MediaTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.media=self.root/"vault/media";self.media.mkdir(parents=True)
        self.route="compact-128k-1.0"
    def state(self,verify=False):
        return inventory(self.root,self.route,verify=verify)["routes"][self.route]
    def test_partial_conflict_and_pinned_bytes(self):
        self.assertEqual(self.state()["status"],"missing")
        (self.media/"rom-128k-512k-64k.rom").write_bytes(b"synthetic A")
        self.assertEqual(self.state()["items"][0]["status"],"unregistered")
        (self.media/"rom-128k-512k-64k.bin").write_bytes(b"synthetic B")
        self.assertEqual(self.state()["status"],"conflict")
        register(self.root,"rom-128k-512k-64k","rom-128k-512k-64k.rom")
        disk=self.media/"private-name.dsk";disk.write_bytes(b"allowable fixture")
        register(self.root,"boot-compact-128k-1-0","private-name.dsk")
        self.assertEqual(self.state(True)["status"],"verified")
        self.assertNotIn("private-name",json.dumps(self.state(True)))
        disk.write_bytes(b"modified")
        self.assertEqual(self.state(True)["status"],"conflict")
    def test_no_traversal_and_external_symlinks(self):
        p=self.root/"outside.dsk";p.write_bytes(b"fixture")
        for name in ("../../outside.dsk",str(p)):
            with self.assertRaises(ValueError): register(self.root,"boot-compact-128k-1-0",name)
        (self.media/"boot-compact-128k-1-0.dsk").symlink_to(p)
        self.assertEqual(self.state()["status"],"conflict")
    def test_nothing_required_for_native(self):
        self.assertEqual(inventory(self.root,"m5-native-27")["routes"]["m5-native-27"]["status"],"not-required")

if __name__=="__main__":
    unittest.main()
