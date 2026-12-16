"""Importer regressions. Use synthetic operator observations, never real evidence."""
import errno
import json
import select
import subprocess
import sys
import shutil
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import qa_results as qa


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "qa"
        shutil.copytree(qa.DATA, self.data)
        self.report = self.root / "report.json"
        self.path = self.data / qa.LEDGER
        self.one = {
            "run": "20010101T000000Z-abcd1234", "scenario": "m5-native-27", "profile": "modern",
            "artifact": "MacInfo-0.7.2-modern-universal.zip",
            "artifact_sha256": "3cd902cbf75516b304ce3e52c21393592233bccdf4329a9f28a9dde7d5a4b1da",
            "os": "27.2.1 (26B131)", "version": "0.7.2", "app_build": "26",
            "source_commit": "23889611e32105389a1d47afdfb774f097ae1206",
            "provider": "physical", "execution_arch": "ARM64", "selected_payload": "modern",
            "hardware_model": "Mac17,9", "outcome": "partially_tested", "retest_of": "",
            "missing_or_changed_evidence": 0,
            "build_status": "untested", "static_status": "passed", "launch_status": "passed",
            "functional_status": "passed", "stability_status": "untested", "physical_status": "passed",
        }
        self.two = {**self.one, "run": "20010101T000001Z-abcd1234", "scenario": "m5-rosetta-27",
                    "provider": "translated", "execution_arch": "x86_64", "physical_status": "na"}

    def give(self, *runs, schema=2):
        self.report.write_text(json.dumps({"schema": schema, "runs": runs}), encoding="utf-8")
        return self.report

    def snapshot(self):
        return self.path.read_bytes(), self.path.stat().st_mtime_ns

    def test_preview_and_no_wildcard(self):
        before = self.snapshot()
        incoming = self.give(self.one, self.two)
        _, _, new, dup = qa.plan(incoming, self.data)
        self.assertEqual(new, [self.one, self.two])
        self.assertEqual(dup, [])
        self.assertEqual(self.snapshot(), before)
        for approvals in ([], ["*"], [self.one["run"]], [qa.token(self.one)] * 2):
            with self.assertRaises(qa.QAError):
                qa.apply(incoming, approvals, self.data)
        self.assertEqual(self.snapshot(), before)

    def test_accept_one_then_idempotent_batch_after_reformat(self):
        report = self.give(self.one, self.one, self.two)
        self.assertEqual(len(qa.plan(report, self.data)[2]), 2)
        self.assertEqual(qa.apply(report, [qa.token(self.one)], self.data), 1)
        self.assertEqual(qa.accepted(self.data), [self.one])
        before = self.snapshot()
        report.write_text(json.dumps({"runs": [self.one, self.two], "schema": 2}, sort_keys=True, indent=2))
        renamed = report.with_suffix(".report.json")
        report.rename(renamed)
        self.assertEqual(qa.apply(renamed, [qa.token(self.one)], self.data), 0)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(qa.apply(renamed, [qa.token(self.two)], self.data), 1)
        self.assertEqual(qa.accepted(self.data), [self.one, self.two])

    def test_conflicts_abort_without_partial_write(self):
        changed = {**self.one, "os": "27.2.2 (26B132)"}
        before = self.snapshot()
        with self.assertRaisesRegex(qa.QAError, "Conflicting run ID"):
            qa.apply(self.give(self.one, self.two, changed), [qa.token(self.two)], self.data)
        self.assertEqual(self.snapshot(), before)
        qa.apply(self.give(self.one), [qa.token(self.one)], self.data)
        before = self.snapshot()
        with self.assertRaisesRegex(qa.QAError, "Conflicting run ID"):
            qa.apply(self.give(self.two, changed), [qa.token(self.two)], self.data)
        self.assertEqual(self.snapshot(), before)

    def test_approval_is_bound_to_full_record(self):
        edited = {**self.one, "missing_or_changed_evidence": 1}
        before = self.snapshot()
        with self.assertRaisesRegex(qa.QAError, "Approval does not match"):
            qa.apply(self.give(edited), [qa.token(self.one)], self.data)
        self.assertEqual(self.snapshot(), before)

    def test_concurrent_imports_lock_and_append(self):
        p = self.give(self.one, self.two)
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(lambda row: qa.apply(p, [qa.token(row)], self.data), (self.one, self.two)))
        self.assertEqual(result, [1, 1])
        self.assertCountEqual(qa.accepted(self.data), [self.one, self.two])

    def test_manifest_digest_source_build_and_artifact_role(self):
        before = self.snapshot()
        for changes in ({"artifact_sha256": "f" * 64}, {"app_build": "27"},
                        {"source_commit": "1" * 40}, {"artifact": "local-candidate"},
                        {"profile": "classic-fat"}, {"selected_payload": "legacy-intel"}):
            with self.subTest(changes=changes), self.assertRaises(qa.QAError):
                qa.plan(self.give({**self.one, **changes}), self.data)
        manifest = self.data / "v0.7.2-SHA256SUMS.txt"
        manifest.write_bytes(manifest.read_bytes() + b"\n")
        with self.assertRaisesRegex(qa.QAError, "Pinned release checksum manifest has changed"):
            qa.plan(self.give(self.one), self.data)
        self.assertEqual(self.snapshot(), before)

    def test_second_trusted_version_does_not_replace_first(self):
        history = qa.json_read(self.data / "releases.json", 10_000)
        asset = "MacInfo-0.7.3-modern-universal.zip"
        raw = ("a" * 64 + "  " + asset + "\n").encode()
        (self.data / "v0.7.3-SHA256SUMS.txt").write_bytes(raw)
        history["v0.7.3"] = {"build": "27", "source_commit": "b" * 40, "manifest_sha256": qa.digest(raw)}
        (self.data / "releases.json").write_text(json.dumps(history))
        new = {**self.two, "version": "0.7.3", "app_build": "27", "source_commit": "b" * 40,
               "artifact": asset, "artifact_sha256": "a" * 64, "retest_of": self.one["run"]}
        p = self.give(self.one, new)
        self.assertEqual(qa.apply(p, [qa.token(self.one), qa.token(new)], self.data), 2)
        self.assertEqual(qa.accepted(self.data), [self.one, new])

    def test_schema_migration_requires_toolkit_reexport(self):
        old = {k: v for k, v in self.one.items() if k not in (
            "app_build", "execution_arch", "selected_payload", "hardware_model", *(a + "_status" for a in qa.AXES))}
        old.update({"build": "untested", "static": "passed", "launch": "passed", "functional": "passed",
                    "stability": "untested", "physical": "passed"})
        p = self.give(old, schema=1)
        old_bytes = p.read_bytes()
        before = self.snapshot()
        with self.assertRaisesRegex(qa.QAError, "re-export the original journal"):
            qa.plan(p, self.data)
        self.assertEqual(p.read_bytes(), old_bytes)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(qa.apply(self.give(self.one), [qa.token(self.one)], self.data), 1)
        for schema in (True, 3, "2", 2.0):
            with self.subTest(schema=schema), self.assertRaises(qa.QAError):
                qa.plan(self.give(self.one, schema=schema), self.data)

    def test_duplicate_keys_unexpected_root_missing_field_and_privacy(self):
        before = self.snapshot()
        for patch_fields in ({"private_note": "/Users/secret"}, {"hardware_model": "Mac17,9 serial SECRET"},
                             {"os": "27.2.1 (SERIAL99)"}, {"selected_payload": "=FORMULA(secret)"},
                             {"scenario": "hidden-private-name"}, {"run": "../private"},
                             {"artifact": "https://example.com/secret"}, {"source_commit": "UUID-private"},
                             {"missing_or_changed_evidence": False}):
            with self.subTest(patch_fields=patch_fields), self.assertRaises(qa.QAError) as error:
                qa.plan(self.give({**self.one, **patch_fields}), self.data)
            self.assertNotIn("secret", str(error.exception).lower())
        self.report.write_text('{"schema":2,"schema":2,"runs":[]}')
        with self.assertRaisesRegex(qa.QAError, "Duplicate JSON key"):
            qa.plan(self.report, self.data)
        self.report.write_text('{"schema":2,"runs":[],"private":"/Users/secret"}')
        with self.assertRaises(qa.QAError):
            qa.plan(self.report, self.data)
        with self.assertRaises(qa.QAError):
            qa.plan(self.give({k: v for k, v in self.one.items() if k != "hardware_model"}), self.data)
        self.assertEqual(self.snapshot(), before)

    def test_overstatement_and_mixed_environments(self):
        for changes in ({"outcome": "passed"}, {"outcome": "partially_tested", "launch_status": "failed"},
                        {"provider": "translated", "execution_arch": "x86_64"},
                        {"launch_status": "untested", "selected_payload": "modern"}):
            with self.subTest(changes=changes), self.assertRaises(qa.QAError):
                qa.plan(self.give({**self.one, **changes}), self.data)
        virt = {**self.two, "scenario": "arm-vm-27", "provider": "virtual",
                "execution_arch": "ARM64", "hardware_model": ""}
        emu = {**self.two, "scenario": "intel-26-family", "provider": "emulator",
               "os": "26.1", "hardware_model": ""}
        for row in (self.one, self.two, virt, emu):
            self.assertEqual(qa.plan(self.give(row), self.data)[2], [row])
        blocked = {**self.two, "static_status": "blocked", "outcome": "blocked"}
        self.assertEqual(qa.plan(self.give(blocked), self.data)[2], [blocked])
        unfinished = {**self.two, "functional_status": "untested", "outcome": "interrupted"}
        report = self.give(unfinished)
        before = self.snapshot()
        self.assertEqual(qa.plan(report, self.data)[2], [])
        with self.assertRaises(qa.QAError):
            qa.apply(report, [qa.token(unfinished)], self.data)
        self.assertEqual(self.snapshot(), before)
        # A successfully resumed run uses the same ID; it can now be approved.
        self.assertEqual(qa.apply(self.give(self.two), [qa.token(self.two)], self.data), 1)


    def _classic(self):
        return {**self.one, "scenario": "compact-128k-1.0", "provider": "emulator",
                "profile": "classic-early-68k", "selected_payload": "classic-early-68k",
                "hardware_model": "Macintosh 128K", "execution_arch": "68k", "os": "System 1.0",
                "physical_status": "na", "artifact": "MacInfo-0.7.2-classic-early-68k-400k.dsk",
                "artifact_sha256": "adbbc66deb553e908ed8692af1d99daeb76097e53787d4abb8d0bbca20ea7fb0"}

    def test_scenario_model_arch_provider_and_profile_consistency(self):
        classic = self._classic()
        variants = [
            (self.one, {"scenario": "m5-rosetta-27"}),
            (self.one, {"scenario": "arm-vm-27"}),
            (self.one, {"scenario": "compact-128k-1.0"}),
            (self.one, {"execution_arch": "x86_64"}),
            (self.one, {"hardware_model": "MacBookPro16,1"}),
            (self.one, {"os": "26.9.9"}),
            (self.two, {"execution_arch": "ARM64"}),
            (self.two, {"scenario": "intel-26-family"}),
            (self.one, {"scenario": "custom", "execution_arch": "x86_64"}),
            (self.one, {"scenario": "custom", "hardware_model": "Power Mac G5"}),
            (self.one, {"scenario": "custom", "hardware_model": "MacPro7,1"}),
            (self.two, {"scenario": "custom", "hardware_model": "Macmini8,1"}),
            (classic, {"hardware_model": "Macintosh 512K"}),
            (classic, {"os": "System 2.0"}),
            (classic, {"os": "macOS 1.0"}),
            (classic, {"scenario": "custom", "os": "Mac OS X 10.1"}),
            (classic, {"provider": "virtual"}),
            (classic, {"hardware_model": "Mac17,9"}),
            (classic, {"scenario": "custom", "provider": "translated",
                       "execution_arch": "", "hardware_model": ""}),
        ]
        for row, changes in variants:
            with self.subTest(changes=changes), self.assertRaises(qa.QAError):
                qa.plan(self.give({**row, **changes}), self.data)
        unknown = {**self.two, "hardware_model": "", "execution_arch": "", "os": "", "selected_payload": ""}
        for row in (self.one, self.two, classic, unknown):
            self.assertEqual(qa.plan(self.give(row), self.data)[2], [row])
        intel = {**self.two, "scenario": "intel-26-family", "os": "26.1",
                 "hardware_model": "MacPro7,1", "provider": "emulator"}
        self.assertEqual(qa.plan(self.give(intel), self.data)[2], [intel])
        intel.update(provider="physical", physical_status="untested")
        self.assertEqual(qa.plan(self.give(intel), self.data)[2], [intel])

    def test_payload_mismatch_and_g5_vs_g4(self):
        universal = {**self.two, "artifact": "MacInfo-0.7.2-build26-universal.zip",
                     "artifact_sha256": "b17ebadf81ce53c16948d0e384ad17461b26a1f476b8ef0e2d55dfc1d3a5a003"}
        self.assertEqual(qa.plan(self.give(universal), self.data)[2], [universal])
        misrouted = {**universal, "selected_payload": "legacy-intel"}
        with self.assertRaisesRegex(qa.QAError, "unexpected selected payload"):
            qa.plan(self.give(misrouted), self.data)
        failed = {**misrouted, "functional_status": "failed", "outcome": "failed"}
        self.assertEqual(qa.plan(self.give(failed), self.data)[2], [failed])
        wrong_arch = {**failed, "scenario": "arm-vm-27", "provider": "virtual",
                      "hardware_model": "", "execution_arch": ""}
        with self.assertRaisesRegex(qa.QAError, "Effective execution architecture"):
            qa.plan(self.give(wrong_arch), self.data)
        leopard = {**universal, "scenario": "ppc64-10.5.8-external", "provider": "physical",
                   "profile": "legacy-leopard", "selected_payload": "legacy-leopard",
                   "os": "Mac OS X 10.5.8", "hardware_model": "Power Mac G5",
                   "execution_arch": "PPC64", "physical_status": "passed"}
        self.assertEqual(qa.plan(self.give(leopard), self.data)[2], [leopard])
        for arch in ("PPC64", ""):
            with self.assertRaisesRegex(qa.QAError, "classic machine"):
                qa.plan(self.give({**leopard, "hardware_model": "Power Mac G4", "execution_arch": arch}), self.data)

    def test_malformed_partial_report_and_ledger_fail_closed(self):
        qa.apply(self.give(self.one), [qa.token(self.one)], self.data)
        before = self.snapshot()
        good = json.dumps(self.two).encode()
        # A partial valid prefix never results in partial acceptance.
        prefix = b'{"schema":2,"runs":[' + good + b','
        bad_reports = [
            prefix + b'{"run":',
            prefix + b'{"x":"\xff"}]}',
            prefix + b'{"x":' + b"9" * 10_000 + b"}]}",
            prefix + b'{"x":NaN}]}',
            prefix + b"null]}",
            prefix + b'{"run":"malformed"}]}',
        ]
        for payload in bad_reports:
            self.report.write_bytes(payload)
            with self.assertRaises(qa.QAError):
                qa.apply(self.report, [qa.token(self.two)], self.data)
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(self.report.read_bytes(), payload)
        damaged = before[0][:-7]
        self.path.write_bytes(damaged)
        before_damage = self.snapshot()
        with self.assertRaises(qa.QAError):
            qa.apply(self.give(self.two), [qa.token(self.two)], self.data)
        self.assertEqual(self.snapshot(), before_damage)

    def test_atomic_write_failures_preserve_committed_ledger(self):
        qa.apply(self.give(self.one), [qa.token(self.one)], self.data)
        before = self.snapshot()
        p = self.give(self.two)
        for stage, number in (("fsync", errno.ENOSPC), ("replace", errno.EACCES)):
            with self.subTest(stage=stage), patch.object(qa.os, stage, side_effect=OSError(number, "injected")):
                with self.assertRaises(OSError):
                    qa.apply(p, [qa.token(self.two)], self.data)
            self.assertEqual(before, self.snapshot())
            self.assertEqual(qa.accepted(self.data), [self.one])
            self.assertEqual(list(self.data.glob(".qa-*")), [])
        self.assertEqual(qa.apply(p, [qa.token(self.two)], self.data), 1)
        self.assertEqual(qa.accepted(self.data), [self.one, self.two])

    def _apply_processes(self, votes):
        script = """
import sys, time
from pathlib import Path
import qa_results as qa
real_plan = qa.plan
def delayed_plan(*args):
    proposed = real_plan(*args)
    time.sleep(0.2)  # Make concurrent read-before-write visible without the lock.
    return proposed
qa.plan = delayed_plan
print("ready", flush=True)
if sys.stdin.read(1) != "x":
    raise SystemExit(4)
try:
    print(qa.apply(Path(sys.argv[1]), [sys.argv[2]], Path(sys.argv[3])))
except qa.QAError as exc:
    print(exc, file=sys.stderr)
    raise SystemExit(2)
"""
        procs = []
        try:
            for path, row in votes:
                procs.append(subprocess.Popen(
                    [sys.executable, "-B", "-c", script, str(path), qa.token(row), str(self.data)],
                    cwd=Path(qa.__file__).parent, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True))
            for p in procs:
                self.assertTrue(select.select([p.stdout], [], [], 5)[0], "worker did not become ready")
                self.assertEqual(p.stdout.readline().strip(), "ready")
            for p in procs:
                p.stdin.write("x")
                p.stdin.close()
                p.stdin = None
            results = []
            for p in procs:
                out, err = p.communicate(timeout=10)
                results.append((p.returncode, out.strip(), err.strip()))
            return results
        finally:
            for p in procs:
                if p.poll() is None:
                    p.kill()
                p.communicate(timeout=5)

    def test_independent_processes_append_and_duplicate_without_loss(self):
        p = self.give(self.one, self.two)
        results = self._apply_processes([(p, self.one), (p, self.two), (p, self.one)])
        self.assertCountEqual(results, [(0, "1", ""), (0, "1", ""), (0, "0", "")])
        self.assertCountEqual(qa.accepted(self.data), [self.one, self.two])

    def test_independent_processes_conflicting_same_id(self):
        p = self.give(self.one)
        changed = {**self.one, "os": "27.3.1 (26C512)"}
        q = self.root / "different.json"
        q.write_text(json.dumps({"schema": 2, "runs": [changed]}))
        results = self._apply_processes([(p, self.one), (q, changed)])
        self.assertCountEqual([status for status, _, _ in results], [0, 2])
        self.assertTrue(any("Conflicting run ID" in err for _, _, err in results))
        self.assertTrue(qa.accepted(self.data) in ([self.one], [changed]))

    def test_markdown_and_html_same_rows_and_boundaries(self):
        original = "Historical content\n\n" + qa.BEGIN + "\nold\n" + qa.END + "\n\nAfter\n"
        md = qa.render_matrix(original, [self.one, self.two])
        markup = qa.html_section([self.one, self.two])
        self.assertTrue(md.startswith("Historical content\n\n"))
        self.assertTrue(md.endswith("\n\nAfter\n"))
        self.assertEqual(qa.render_matrix(md, [self.one, self.two]), md)
        for row in (self.one, self.two):
            for value in qa.display(row):
                self.assertIn(value, md)
                self.assertIn(value, markup)
        for label in qa.HEADERS[-6:]:
            self.assertIn(label, md)
            self.assertIn(label, markup)
        with self.assertRaises(qa.QAError):
            qa.render_matrix(md + qa.BEGIN, [])
        self.assertEqual(qa.html_section([]), "")

    def test_cli_preview_apply_render_check_separate(self):
        p = self.give(self.one)
        matrix = self.root / "matrix.md"
        matrix.write_text(qa.render_matrix(qa.BEGIN + "\n" + qa.END, []))
        with patch.object(qa, "DATA", self.data), patch.object(qa, "MATRIX", matrix), \
                patch("sys.stdout"), patch("sys.stderr"):
            self.assertEqual(qa.main(["preview", str(p)]), 0)
            self.assertEqual(qa.main(["apply", str(p), "--accept", qa.token(self.one)]), 0)
            self.assertEqual(qa.main(["render", "--check"]), 2)
            self.assertEqual(qa.main(["render"]), 0)
            self.assertEqual(qa.main(["render", "--check"]), 0)

    def test_symlink_and_oversize_inputs(self):
        p = self.give(self.one)
        alias = self.root / "alias.json"
        alias.symlink_to(p)
        with self.assertRaises(qa.QAError):
            qa.plan(alias, self.data)
        with patch.object(qa, "MAX_REPORT", 8), self.assertRaises(qa.QAError):
            qa.plan(p, self.data)


if __name__ == "__main__":
    unittest.main()
