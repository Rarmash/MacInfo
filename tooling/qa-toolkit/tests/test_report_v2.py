"""Schema 2 regressions. All observations here are synthetic fixtures."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from toolkit.journal import AXES,Journal,outcome
from toolkit.report import COLUMNS,export,public_fields,save_public_fields

class PublicReportTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.journal=Journal(self.root)
        self.scenario="m5-native-27"
        self.artifact="MacInfo-0.7.2-modern-universal.zip"
        self.sha="3cd902cbf75516b304ce3e52c21393592233bccdf4329a9f28a9dde7d5a4b1da"
        self.profiles={"modern","legacy-intel"}
        self.cases={self.scenario}
        self.artifacts={self.artifact:self.sha}

    def fixture(self,*,mode="physical",private=None,marks=None):
        data={"os":"27.2.1 (26B131)","app_version":"0.7.2","app_build":"26",
              "source_commit":"23889611e32105389a1d47afdfb774f097ae1206"}
        data.update(private or {})
        run=self.journal.create({"environment_id":self.scenario},"modern",self.artifact,self.sha,mode,data)
        for key in run["steps"]:
            status=marks.get(key,"untested") if marks is not None else ("untested" if key=="repeat" else "passed")
            self.journal.mark(run,key,status,"fixture private note")
        self.journal.finish(run)
        return run

    def files(self):
        p=export(self.journal,self.root/"export",self.cases,self.profiles,self.artifacts)
        structured=json.loads((p/"report.json").read_text())
        self.assertEqual(structured["schema"],2)
        with (p/"matrix.csv").open(newline="",encoding="utf-8-sig") as src:
            reader=csv.DictReader(src)
            self.assertEqual(reader.fieldnames,list(COLUMNS))
            self.assertEqual(len(reader.fieldnames),len(set(reader.fieldnames)))
            csv_rows=list(reader)
        markdown=(p/"report.md").read_text()
        return structured["runs"],csv_rows,markdown

    def test_native_user_pattern_from_legacy(self):
        run=self.fixture()
        path=self.journal.path(run["id"])
        before=(path.read_bytes(),path.stat().st_mtime_ns)
        rows,csv_rows,markdown=self.files()
        expected={"app_build":"26","build_status":"untested","static_status":"passed","launch_status":"passed",
                  "functional_status":"passed","stability_status":"untested","physical_status":"passed",
                  "outcome":"partially_tested","execution_arch":"","selected_payload":"","hardware_model":""}
        for key,value in expected.items():
            self.assertEqual(rows[0][key],value,key)
            self.assertEqual(csv_rows[0][key],value,key)
        self.assertNotIn("build",rows[0])
        self.assertIn("| App build |",markdown)
        for heading in ("Build","Static","Launch","Functional","Stability","Physical"):
            self.assertIn(f"| {heading} status |",markdown)
        self.assertIn("| 26 |",markdown)
        self.assertIn("partially_tested",markdown)
        self.assertIn("MacInfo QA: run summary",markdown)
        self.assertNotRegex(markdown,r"[А-Яа-я]")
        self.assertEqual((path.read_bytes(),path.stat().st_mtime_ns),before)

    def test_complete_reexport_adds_fields_without_migration(self):
        raw=self.root/"local.log"
        raw.write_text("test-only raw evidence")
        run=self.journal.create({"environment_id":self.scenario},"modern",self.artifact,self.sha,"physical",
                                {"arch":"arm64","model":"Mac17,9","app_build":"26"})
        self.journal.attach(run,raw)
        self.journal.mark(run,"finder","passed","local")
        for key in run["steps"]:
            if key!="finder":
                self.journal.mark(run,key,"untested")
        self.journal.finish(run)
        path=self.journal.path(run["id"])
        proof=path.parent/run["evidence"][0]["file"]
        snapshots=[(p.read_bytes(),p.stat().st_mtime_ns) for p in (path,proof)]
        save_public_fields(self.journal,run,{"selected_payload":"modern"},self.profiles)
        self.assertEqual(self.files()[0][0]["selected_payload"],"modern")
        self.assertEqual(self.files()[0][0]["execution_arch"],"ARM64")
        self.assertEqual(self.files()[0][0]["hardware_model"],"Mac17,9")
        self.assertEqual([(p.read_bytes(),p.stat().st_mtime_ns) for p in (path,proof)],snapshots)
        save_public_fields(self.journal,run,{"hardware_model":""},self.profiles)
        self.assertEqual(self.files()[0][0]["hardware_model"],"")

    def test_personal_metadata_and_spreadsheet_strings_not_exported(self):
        bad="SECRETXYZ"
        run=self.fixture(private={"execution_arch":"ARM64 | "+bad,"selected_payload":"=HYPERLINK("+bad+")",
                                  "hardware_model":"Mac17,9 serial "+bad,"launch_witness":"modern "+bad,
                                  "os":"27.2.1 ("+bad+")","model":"/Users/"+bad,
                                  "app_version":"0.7.2+"+bad,"arch":"ARM64"})
        with self.assertRaises(ValueError):
            save_public_fields(self.journal,run,{"hardware_model":"Mac17,9\n"+bad},self.profiles)
        p=self.journal.path(run["id"]).with_name("public-fields.json")
        p.write_text(json.dumps({"hardware_model":bad,"selected_payload":bad,"execution_arch":bad}))
        data,rows,markdown=self.files()
        for x in (json.dumps(data),json.dumps(rows),markdown):
            self.assertNotIn(bad,x)
            self.assertNotIn("fixture private note",x)
        self.assertEqual(public_fields(self.journal,run,self.profiles),dict.fromkeys(("execution_arch","selected_payload","hardware_model"),""))

    def test_no_selected_payload_without_launch(self):
        self.fixture(private={"selected_payload":"modern"},marks={"finder":"blocked"})
        self.assertEqual(self.files()[0][0]["selected_payload"],"")

    def test_status_precedence_and_no_forced_physical(self):
        self.assertEqual(outcome(self.fixture(marks={})),"untested")
        self.assertEqual(outcome(self.fixture(marks={"fields":"passed"})),"partially_tested")
        self.assertEqual(outcome(self.fixture(marks={"finder":"passed","fields":"blocked"})),"blocked")
        self.assertEqual(outcome(self.fixture(marks={"finder":"failed","fields":"blocked"})),"failed")
        translated=self.fixture(mode="translated")
        with patch("toolkit.journal.axes",return_value={**dict.fromkeys(AXES,"passed"),"physical":"na"}):
            self.assertEqual(outcome(translated),"passed")

    def test_concurrent_progress_survives_read_only_export(self):
        old=self.journal.create({"environment_id":self.scenario},"modern",self.artifact,self.sha,"physical",{})
        self.journal.mark(old,"prepare","passed")
        self.journal.pause(old)
        path=self.journal.path(old["id"])
        saved=path.read_bytes()
        self.assertEqual(self.files()[0][0]["outcome"],"interrupted")
        self.assertEqual(path.read_bytes(),saved)
        self.journal.resume(old)
        self.journal.mark(old,"finder","blocked","fixture")
        self.assertEqual(self.journal.read(old["id"])["steps"]["prepare"]["status"],"passed")
        self.assertEqual(self.journal.read(old["id"])["steps"]["finder"]["status"],"blocked")

if __name__=="__main__":
    unittest.main()
