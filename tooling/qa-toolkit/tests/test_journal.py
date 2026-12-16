import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from toolkit import __main__ as ui
from toolkit.journal import Journal, outcome, axes
from toolkit.report import export

class JournalTest(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.j=Journal(self.root)
        self.facts={"os":"System 1.0","private_path":"/Users/private-person/secret","app_version":"0.7.2","app_build":"26"}

    def make(self,sha="1"*64,mode="emulator",old=None):
        return self.j.create({"environment_id":"compact-128k-1.0"},"classic-early-68k",
                             "MacInfo.zip",sha,mode,dict(self.facts),retest_of=old)

    def complete(self,r,step=None,status=None):
        for k in r["steps"]:
            self.j.mark(r,k,status if k==step else "passed","local test note")
        self.j.finish(r)

    def test_passing_keeps_build_physical_separate(self):
        r=self.make()
        self.complete(r)
        self.assertEqual(outcome(self.j.read(r["id"])),"partially_tested")
        self.assertEqual(axes(r)["build"],"untested")
        self.assertEqual(axes(r)["physical"],"na")
        self.assertEqual(axes(r)["launch"],"passed")
        with self.assertRaises(ValueError):
            self.j.resume(r)

    def test_fail_and_retest_preserves_previous(self):
        old=self.make()
        self.complete(old,"fields","failed")
        before=self.j.path(old["id"]).read_bytes()
        new=self.make(sha="2"*64,old=old["id"])
        self.assertEqual(new["retest_of"],old["id"])
        self.assertNotEqual(old["artifact_sha256"],new["artifact_sha256"])
        self.complete(new)
        self.assertEqual(before,self.j.path(old["id"]).read_bytes())
        self.assertEqual(outcome(old),"failed")

    def test_blocked_and_premature_finish(self):
        r=self.make(sha=None)
        with self.assertRaises(ValueError): self.j.finish(r)
        with self.assertRaises(ValueError): self.j.mark(r,"prepare","blocked")
        with self.assertRaises(ValueError): self.j.mark(r,"finder","passed")
        self.j.mark(r,"prepare","blocked","missing asset")
        for key in r["steps"]:
            if key!="prepare": self.j.mark(r,key,"untested")
        self.j.finish(r)
        self.assertEqual(outcome(r),"blocked")
        self.assertEqual(axes(r)["launch"],"untested")

    def test_interruption_restores_same_run(self):
        r=self.make()
        self.j.mark(r,"prepare","passed")
        self.j.pause(r)
        other=Journal(self.root)
        restored=other.read(r["id"])
        self.assertEqual(outcome(restored),"interrupted")
        self.assertTrue(restored["steps"]["prepare"]["answered"])
        self.assertFalse(restored["steps"]["finder"]["answered"])
        other.resume(restored)
        with self.assertRaises(ValueError): other.mark(restored,"prepare","failed","overwrite")
        other.mark(restored,"finder","passed")
        self.assertEqual(other.read(r["id"])["steps"]["finder"]["status"],"passed")

    def test_wizard_eof_creates_paused_run(self):
        r=self.make()
        with patch("builtins.input",side_effect=EOFError):
            ui.wizard(self.j,r)
        self.assertEqual(outcome(self.j.read(r["id"])),"interrupted")

    def test_tampered_attachment_export_redacts(self):
        r=self.make()
        raw=self.root/"private-file.log"
        raw.write_text("account=/Users/private-person",encoding="utf-8")
        self.j.attach(r,raw)
        self.assertEqual(self.j.verify_evidence(r),[])
        copy=self.j.path(r["id"]).parent/r["evidence"][0]["file"]
        copy.write_text("modified",encoding="utf-8")
        self.assertEqual(len(self.j.verify_evidence(r)),1)
        self.complete(r)
        pub=export(self.j,self.root/"out",{r["case"]["environment_id"]},{r["profile"]},{"MacInfo.zip":"1"*64})
        self.assertEqual({p.name for p in pub.iterdir()},{"report.json","report.md","matrix.csv"})
        for x in pub.iterdir():
            out=x.read_text(encoding="utf-8-sig")
            self.assertNotIn("private-person",out)
            self.assertNotIn("private-file",out)
            self.assertNotIn("local test note",out)
        self.assertEqual(json.loads((pub/"report.json").read_text())["runs"][0]["missing_or_changed_evidence"],1)

    def test_forged_provider_rejected(self):
        r=self.make()
        with self.j.path(r["id"]).open("w") as f:
            json.dump({**r,"mode":"=PRIVATE(path)"},f)
        with self.assertRaises(ValueError):
            self.j.read(r["id"])

    def test_candidate_export_omits_private_filename(self):
        r=self.j.create({"environment_id":"compact-128k-1.0"},"classic-early-68k",
                        "local-candidate","e"*64,"emulator",
                        {"candidate":"private-secret.zip","os":"System 1.0","app_version":"0.7.3",
                         "app_build":"27","source_commit":"b"*40})
        self.complete(r)
        pub=export(self.j,self.root/"out",{r["case"]["environment_id"]},{r["profile"]},{})
        out=(pub/"report.json").read_text()
        self.assertNotIn("private-secret",out)
        only=json.loads(out)["runs"][0]
        self.assertEqual(only["artifact_sha256"],"e"*64)
        self.assertEqual(only["source_commit"],"b"*40)
        self.assertEqual(only["os"],"System 1.0")

    def test_workspace_lock_has_no_duplicate_menu(self):
        self.root.mkdir(exist_ok=True)
        with ui.lock_root(self.root):
            with self.assertRaises(ValueError):
                with ui.lock_root(self.root):
                    self.fail("Concurrent lock accepted")

    def test_invalid_run_and_traversal(self):
        r=self.make()
        with self.assertRaises(ValueError): self.j.read("../outside")
        r["evidence"].append({"file":"../../outside.txt","sha256":"0"*64,"bytes":42})
        self.assertEqual(self.j.verify_evidence(r),["invalid"])
        self.j.path(r["id"]).write_text('{"schema":999}')
        with self.assertRaises(ValueError): self.j.read(r["id"])

class EndToEndTest(unittest.TestCase):
    def test_menu_offline_and_paused_resume(self):
        official=os.environ.get("MACINFO_ASSET_TEST_DIR")
        if not official:
            self.skipTest("official asset directory not staged")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"qa with spaces"
            release=root/"release"
            release.mkdir(parents=True)
            a="MacInfo-0.7.2-classic-early-68k.zip"
            (release/a).write_bytes((Path(official)/a).read_bytes())
            code="import socket,runpy; socket.socket=lambda *a,**k: (_ for _ in ()).throw(AssertionError('network disabled')); runpy.run_module('toolkit',run_name='__main__')"
            args=[os.sys.executable,"-c",code,"--workspace",str(root)]
            session="\n".join(["4","compact-128k-1.0","1","1","","System 1.0","128K","emulator fixture","68k","128 KiB","1","","",""])
            r=subprocess.run(args,input=session,text=True,capture_output=True,timeout=10)
            self.assertEqual(r.returncode,0,r.stderr)
            j=Journal(root); run=j.list()[0]
            self.assertEqual(outcome(run),"interrupted",r.stdout)
            self.assertEqual(run["steps"]["prepare"]["status"],"passed")
            session="\n".join(["5","1","1","68000 via fixture","","1","","1","","1","","1","60 refreshes and 120 reports","",""])
            r=subprocess.run(args,input=session,text=True,capture_output=True,timeout=10)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(outcome(j.read(run["id"])),"partially_tested",r.stdout)

if __name__=="__main__":
    unittest.main()
