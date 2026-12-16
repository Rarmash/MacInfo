"""Fake process lifecycle and static package checks; never launch MacInfo."""
import ctypes
import errno
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
import zipfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from toolkit import __main__ as ui
from toolkit.journal import Journal, axes
from toolkit.darwin_arch import Probe, ProcArchInfo, live_architecture
from toolkit.pilot import (
    ARM64, ARTIFACT, BRIDGE, IDENTIFIER, Instance, NativeBackend, PilotError, Recorder,
    Target, automate, describe_artifact, stage,
)
from toolkit.report import export

X86_64 = 0x01000007
TEST_TARGET = Target("/test/pilot-uuid/MacInfo.app", "/test/pilot-uuid/MacInfo.app/Contents/MacOS/MacInfo")
HOST = {"os_version": "27.2.1", "os_build": "26B131", "model": "Mac17,9",
        "memory_bytes": "25769803776", "logical_cpu_count": "15"}

class Clock:
    def __init__(self):
        self.tick = 0.0
    def advance(self, amount):
        self.tick += amount
    def now(self):
        return self.tick
    def wall(self):
        return 1_800_000_000 + self.tick

class FakeBackend:
    def __init__(self, clock, fault=None):
        self.clock = clock
        self.fault = fault
        self.records = []
        self.quit_calls = []
        self.launches = 0
        self.next_pid = 200
        self.external = Instance(101, clock.wall() - 10, "/Users/private/MacInfo.app",
                                 "/Users/private/MacInfo.app/Contents/MacOS/MacInfo",
                                 IDENTIFIER, ARM64)
        if fault == "already-running":
            self.records = [self.external]
    def snapshot(self, timeout):
        assert timeout > 0
        return list(self.records)
    def launch(self, target, timeout):
        assert timeout > 0
        self.launches += 1
        self.clock.advance(0.01)
        if self.fault == "spawn-fails":
            raise PilotError("launch_failed", "failed")
        if self.fault == "no-pid":
            return
        if self.fault == "foreign-arrives":
            self.records = [self.external]
            return
        stamp = self.clock.wall()
        if self.fault == "old-instance":
            stamp -= 60
        self.next_pid += 1
        cpu = 0 if self.fault == "unknown-arch" else X86_64 if self.fault == "wrong-arch" else ARM64
        p = Instance(self.next_pid, stamp, target.bundle, target.executable, target.identifier, cpu)
        self.records = [p]
        if self.fault == "ambiguous":
            self.records.append(replace(p, pid=p.pid + 20))
        if self.fault == "foreign-also":
            self.records.append(self.external)
    def live_cpu(self, process):
        return Probe()

    def request_quit(self, process, timeout):
        assert timeout > 0
        self.quit_calls.append(process)
        if self.fault == "declined":
            return False
        if self.fault == "quit-timeout":
            return True
        if self.fault == "pid-reused":
            self.records = [replace(process, started=process.started + 12)]
            return True
        self.records = [p for p in self.records if p.identity != process.identity]
        self.clock.advance(0.01)
        return True

class LifecycleTests(unittest.TestCase):
    def simulate(self, fault=None, cancel_after_observation=False, fail_recorder=False):
        clock = Clock()
        api = FakeBackend(clock, fault)
        log = []
        cancelled = False
        def observe(action, **fields):
            nonlocal cancelled
            log.append((action, fields))
            if action == "identity_observed":
                cancelled = cancel_after_observation
                if fail_recorder:
                    raise OSError("disk full")
        r = automate(api, TEST_TARGET, observe, timeout=0.5,
                     monotonic=clock.now, wall=clock.wall, sleep=clock.advance,
                     stop=lambda: cancelled)
        return r, api, log

    def test_three_distinct_owned_cycles(self):
        r, api, log = self.simulate()
        self.assertEqual((r["status"], r["completed_cycles"]), ("passed", 3))
        self.assertGreater(r["elapsed_seconds"], 0)
        self.assertEqual(r["manual_actions_during_automation"], 0)
        self.assertEqual(len({p.pid for p in api.quit_calls}), 3)
        self.assertEqual({p.executable for p in api.quit_calls}, {TEST_TARGET.executable})
        self.assertEqual({p.cpu for p in api.quit_calls}, {ARM64})
        self.assertEqual([x[0] for x in log].count("cycle_passed"), 3)
        self.assertEqual(api.records, [])

    def test_refuses_previous_instance_and_unowned_pids(self):
        for fault in ("already-running", "foreign-arrives", "old-instance", "ambiguous"):
            with self.subTest(fault=fault):
                r, api, _ = self.simulate(fault)
                self.assertEqual(r["status"], "blocked")
                self.assertEqual(api.quit_calls, [])
                self.assertTrue(api.records)
                if fault == "already-running":
                    self.assertEqual(api.launches, 0)
        r, api, _ = self.simulate("foreign-also")
        self.assertEqual(r["completed_cycles"], 1)
        self.assertEqual(api.records, [api.external])
        self.assertNotIn(api.external, api.quit_calls)

    def test_failed_spawn_and_launch_timeout(self):
        for fault, status, reason in (("spawn-fails", "failed", "launch_failed"),
                                      ("no-pid", "blocked", "launch_timeout")):
            r, api, _ = self.simulate(fault)
            self.assertEqual((r["status"], r["reason"]), (status, reason))
            self.assertEqual((api.launches, r["completed_cycles"], api.quit_calls), (1, 0, []))

    def test_wrong_and_unknown_arch_never_pass(self):
        for fault, status in (("wrong-arch", "failed"), ("unknown-arch", "blocked")):
            r, api, _ = self.simulate(fault)
            self.assertEqual((r["status"], r["completed_cycles"]), (status, 0))
            self.assertEqual(len(api.quit_calls), 1)  # Graceful cleanup of the proven owned instance only.

    def test_cold_appkit_recovers_without_changing_identity(self):
        class ColdBackend(FakeBackend):
            def launch(self, target, timeout):
                super().launch(target, timeout)
                self.count = 0
            def snapshot(self, timeout):
                return list(self.records)
            def live_cpu(self, process):
                self.count += 1
                if self.count == 2:
                    self.records = [replace(process, cpu=ARM64, cpu_bridge="boxed-int")]
                return Probe()
        clock = Clock()
        api = ColdBackend(clock, "unknown-arch")
        events = []
        result = automate(api, TEST_TARGET, lambda action, **kw: events.append((action, kw)),
                          monotonic=clock.now, wall=clock.wall, sleep=clock.advance)
        self.assertEqual((result["status"], result["completed_cycles"]), ("passed", 3))
        self.assertEqual({p.cpu for p in api.quit_calls}, {0})
        self.assertEqual([x[1]["appkit_cpu_type"] for x in events if x[0]=="architecture_probe"],
                         [0, ARM64] * 3)
        self.assertEqual({x[1]["architecture_source"] for x in events if x[0]=="cycle_passed"}, {"appkit"})

    def test_independent_live_fallback_and_disagreement(self):
        for initial, fallback, expected in (
            ("unknown-arch", ARM64, ("passed", "", 3)),
            ("unknown-arch", X86_64, ("failed", "wrong_process_architecture", 0)),
            (None, X86_64, ("blocked", "conflicting_process_architecture", 0)),
        ):
            with self.subTest(initial=initial,fallback=fallback):
                clock=Clock()
                api=FakeBackend(clock,initial)
                api.live_cpu=lambda _p:Probe(fallback,"observed")
                events=[]
                result=automate(api,TEST_TARGET,lambda action,**data:events.append((action,data)),
                                monotonic=clock.now,wall=clock.wall,sleep=clock.advance)
                self.assertEqual((result["status"],result["reason"],result["completed_cycles"]),expected)
                if expected[0]=="passed":
                    self.assertEqual({e[1]["architecture_source"] for e in events if e[0]=="cycle_passed"},{"libproc"})

    def test_missing_arch_is_bounded_and_no_optimistic_pass(self):
        clock=Clock()
        api=FakeBackend(clock,"unknown-arch")
        events=[]
        result=automate(api,TEST_TARGET,lambda action,**data:events.append((action,data)),
                        monotonic=clock.now,wall=clock.wall,sleep=clock.advance)
        self.assertEqual((result["status"],result["reason"]),("blocked","process_architecture_unavailable"))
        count=sum(action=="architecture_probe" for action,_ in events)
        self.assertLessEqual(count,8)
        self.assertGreater(count,1)
        self.assertLess(result["elapsed_seconds"],4)
        self.assertEqual(result["completed_cycles"],0)

    def test_pid_reuse_or_conflicting_executable_during_probe_does_not_quit(self):
        for replace_pid in (True,False):
            clock=Clock()
            api=FakeBackend(clock,"unknown-arch")
            def probe(p):
                if replace_pid:
                    api.records=[replace(p,started=p.started+2,cpu=ARM64)]
                    return Probe(ARM64,"observed")
                return Probe(status="pid_path_mismatch")
            api.live_cpu=probe
            r=automate(api,TEST_TARGET,lambda _action, **_kw: None,
                       monotonic=clock.now,wall=clock.wall,sleep=clock.advance)
            self.assertEqual((r["status"],r["reason"]),("blocked","identity_changed_during_architecture_probe"))
            self.assertEqual(api.quit_calls,[])

    def test_completion_requires_owned_pid_disappears_after_request(self):
        for fault, reason in (("declined", "graceful_quit_declined_or_identity_changed"),
                              ("quit-timeout", "quit_timeout"),
                              ("pid-reused", "identity_changed")):
            r, api, _ = self.simulate(fault)
            self.assertEqual((r["completed_cycles"],r["reason"]), (0,reason))
            self.assertLessEqual(r["elapsed_seconds"], 1.3)
            if fault == "pid-reused":
                self.assertEqual(len(api.quit_calls), 1)
                self.assertNotEqual(api.records[0].started, api.quit_calls[0].started)

    def test_interrupt_and_record_error_cleanup(self):
        for cancellation, recorderror, status in ((True, False, "interrupted"), (False, True, "blocked")):
            r, api, log = self.simulate(cancel_after_observation=cancellation, fail_recorder=recorderror)
            self.assertEqual((r["status"],r["completed_cycles"]), (status,0))
            self.assertEqual(len(api.quit_calls),1)
            self.assertIn("owned_cleanup_observed",[x[0] for x in log])
            self.assertEqual(r["manual_actions_during_automation"],int(cancellation))

    def test_malformed_bridge_result_blocks(self):
        b = NativeBackend()
        with patch.object(b,"bridge",return_value=[{"pid":True}]), self.assertRaises(PilotError):
            b.snapshot(1)
        with patch.object(b,"bridge",return_value={"requested":1}):
            self.assertFalse(b.request_quit(Instance(1,1.0,TEST_TARGET.bundle,TEST_TARGET.executable,
                                                    IDENTIFIER,ARM64),1))

class LibprocTests(unittest.TestCase):
    def test_abi_and_exact_live_path(self):
        exe=TEST_TARGET.executable
        class Library:
            paths=iter([exe,exe])
            def proc_pidpath(self,pid,buffer,size):
                assert pid==123 and size==4096
                value=os.fsencode(next(self.paths))
                buffer.value=value
                return len(value)
            def proc_pidinfo(self,pid,flavor,arg,buffer,size):
                assert (pid,flavor,arg,size)==(123,19,0,8)
                ctypes.cast(buffer,ctypes.POINTER(ProcArchInfo)).contents.cpu=ARM64
                return 8
        self.assertEqual(live_architecture(123,exe,Library),Probe(ARM64,"observed"))
        lib=Library()
        lib.paths=iter([exe,"/different/MacInfo"])
        self.assertEqual(live_architecture(123,exe,lambda:lib).status,"pid_path_mismatch")
        lib.paths=iter([exe])
        def short(*_):
            ctypes.set_errno(errno.EPERM)
            return 0
        lib.proc_pidinfo=short
        self.assertEqual(live_architecture(123,exe,lambda:lib),Probe(status="arch_info_unavailable",errno=errno.EPERM))

class ToolIntegration(unittest.TestCase):
    def test_pilot_report_preserves_public_schema_and_manual_untested(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            j = Journal(root)
            cases, release = ui.data()
            case, facts = describe_artifact(HOST,cases,release)
            self.assertEqual(case["environment_id"],"m5-native-27")
            sha = release["sha256"][ARTIFACT]
            r = j.create(case,"modern",ARTIFACT,sha,"physical",facts)
            j.mark(r,"prepare","passed",source="automatic")
            side = j.path(r["id"]).with_name("native-pilot.json")
            recorder = Recorder(side,"automated",r["id"],HOST,{"artifact":ARTIFACT})
            clock = Clock()
            result = automate(FakeBackend(clock),TEST_TARGET,recorder.observe,
                              monotonic=clock.now,wall=clock.wall,sleep=clock.advance)
            recorder.finish(result["status"],result["elapsed_seconds"])
            j.pause(r)
            old = j.read(r["id"])
            self.assertEqual(old["steps"]["prepare"]["source"],"automatic")
            self.assertEqual(axes(old)["static"],"passed")
            self.assertTrue(all(axes(old)[name]=="untested" for name in ("launch","functional","stability","physical")))
            private = json.loads(side.read_text())
            self.assertEqual(private["completed_cycles"],3)
            self.assertEqual(private["manual_actions_to_start"],1)
            self.assertGreater(private["automatic_duration_ms"],0)
            report = export(j,root/"exports",cases,ui.PROFILE_INFO,release["sha256"])
            public = json.loads((report/"report.json").read_text())
            self.assertEqual(public["schema"],2)
            self.assertEqual(public["runs"][0]["launch_status"],"untested")
            self.assertEqual(public["runs"][0]["hardware_model"],"Mac17,9")
            self.assertEqual(public["runs"][0]["execution_arch"],"")
            self.assertNotIn("pilot-uuid",json.dumps(public))

    def test_unverified_archive_does_not_extract(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            work=root/"work"
            work.mkdir()
            archive=root/"a.zip"
            archive.write_bytes(b"synthetic")
            with patch("toolkit.pilot.command") as cmd, self.assertRaisesRegex(PilotError,"official_archive_hash_mismatch"):
                stage(work,archive,"0"*64,len(b"synthetic"))
            cmd.assert_not_called()
            self.assertEqual(archive.read_bytes(),b"synthetic")

    def test_mutated_bundle_is_not_sent_to_launch_services(self):
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            bundle = Path(d) / "MacInfo.app"
            exe = bundle / "Contents" / "MacOS" / "MacInfo"
            exe.parent.mkdir(parents=True)
            info = bundle / "Contents" / "Info.plist"
            blob, plist = b"fixture binary", b"fixture plist"
            exe.write_bytes(blob)
            info.write_bytes(plist)
            target = Target(str(bundle), str(exe), executable_sha256=hashlib.sha256(blob).hexdigest(),
                            info_sha256=hashlib.sha256(plist).hexdigest())
            b = NativeBackend()
            with patch("toolkit.pilot.command") as cmd:
                b.launch(target, 1)
                self.assertEqual(cmd.call_args.args[0], ["/usr/bin/open", "-n", str(bundle)])
                cmd.reset_mock()
                info.write_bytes(b"modified")
                with self.assertRaises(PilotError):
                    b.launch(target, 1)
                cmd.assert_not_called()

    @unittest.skipUnless(os.environ.get("MACINFO_ASSET_TEST_DIR"), "official assets not staged")
    def test_official_package_can_prepare_without_running(self):
        release_dir=Path(os.environ["MACINFO_ASSET_TEST_DIR"]).resolve()
        source=release_dir/ARTIFACT
        self.assertTrue(source.is_file())
        _, release=ui.data()
        def extract(argv, _timeout, purpose):
            self.assertEqual(purpose,"archive_extract")
            with zipfile.ZipFile(argv[-2]) as z:
                z.extractall(argv[-1])
                for item in z.infolist():
                    mode=item.external_attr >> 16
                    if stat.S_ISREG(mode):
                        (Path(argv[-1])/item.filename).chmod(mode & 0o777)
            return ""
        with (tempfile.TemporaryDirectory() as d,
              patch("toolkit.pilot.command",side_effect=extract),
              patch("toolkit.pilot.platform.system",return_value="Linux")):
            target=stage(Path(d),source,release["sha256"][ARTIFACT],release["sizes"][ARTIFACT])
            self.assertEqual(Path(target.executable).name,"MacInfo")
            self.assertEqual(target.identifier,IDENTIFIER)

    @unittest.skipUnless(shutil.which("node"), "optional bridge simulation uses an installed Node")
    def test_bridge_quit_rechecks_exact_identity_without_force(self):
        fixture = r'''
const vm = require('node:vm');
const fs = require('node:fs');
const t = '/tmp/private-instance/MacInfo.app';
function objcPath(path) {
  return {isNil: () => false, URLByStandardizingPath: {path}};
}
let calls = [];
function app(pid, started, path, cpu) {
  return {bundleIdentifier: 'org.macinfo.MacInfo', processIdentifier: pid,
          launchDate: {isNil: () => false,timeIntervalSince1970:started},
          bundleURL: objcPath(path), executableURL:objcPath(path+'/Contents/MacOS/MacInfo'),
          executableArchitecture:cpu, get terminate(){calls.push(pid);return true;}};
}
let objects=[app(101, 100, '/Users/person/MacInfo.app',16777228), app(200, 200, t,0)];
let context={ObjC:{import(){},unwrap(x){return x;}}, $:{NSWorkspace:{sharedWorkspace:{
 runningApplications:{count:objects.length,objectAtIndex(i){return objects[i];}}
}}}};
vm.createContext(context);
vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),context);
let call=(...args)=>JSON.parse(context.run(args));
let rows=call('list','org.macinfo.MacInfo');
let owned=rows[1];
if(owned.cpu!==0 || owned.cpu_bridge!=='number-unknown') process.exit(5);
objects[1].executableArchitecture={intValue:16777228};
let hot=call('list','org.macinfo.MacInfo')[1];
if(hot.cpu!==16777228 || hot.cpu_bridge!=='boxed-int') process.exit(6);
objects[1].executableArchitecture=null;
let missing=call('list','org.macinfo.MacInfo')[1];
if(missing.cpu!==0 || missing.cpu_bridge!=='missing') process.exit(7);
objects[1].executableArchitecture=16777228;
if(call('quit','org.macinfo.MacInfo',JSON.stringify({...owned,started:199})).requested) process.exit(1);
if(call('quit','org.macinfo.MacInfo',JSON.stringify({...owned,pid:101})).requested) process.exit(2);
if(!call('quit','org.macinfo.MacInfo',JSON.stringify(owned)).requested) process.exit(3);
if(calls.join(',')!=='200') process.exit(4);
'''
        subprocess.run(["node","-e",fixture,str(BRIDGE)],check=True,capture_output=True,timeout=10)

if __name__=="__main__":
    unittest.main()
