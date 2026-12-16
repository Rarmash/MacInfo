"""Offline standalone Modern pilot; only the backend below knows about macOS."""
import hashlib
import json
import math
import os
import platform
import plistlib
import re
import signal
import stat
import subprocess
import time
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

from .asset_verify import validate_zip
from .darwin_arch import Probe, live_architecture
from .journal import file_hash, write_json

ARTIFACT = "MacInfo-0.7.2-modern-universal.zip"
IDENTIFIER = "org.macinfo.MacInfo"
ARM64 = 0x0100000C
BRIDGE = Path(__file__).with_name("native_appkit.js")
DEFAULT_TIMEOUT = 15.0
CYCLES = 3
ARCH_PROBE_SECONDS = 3.0
ARCH_PROBES = 8

class PilotError(Exception):
    def __init__(self, reason, status="blocked"):
        super().__init__(reason)
        self.reason, self.status = reason, status

@dataclass(frozen=True)
class Target:
    bundle: str
    executable: str
    identifier: str = IDENTIFIER
    cpu: int = ARM64
    executable_sha256: str = ""
    info_sha256: str = ""

@dataclass(frozen=True)
class Instance:
    pid: int
    started: float | None
    bundle: str
    executable: str
    identifier: str
    cpu: int
    cpu_bridge: str = "not-recorded"

    @property
    def identity(self):
        return (self.pid, self.started, self.bundle, self.executable, self.identifier)

    def matches(self, target):
        return (self.pid > 0 and self.started is not None and math.isfinite(self.started) and
                self.started > 0 and self.bundle == target.bundle and
                self.executable == target.executable and self.identifier == target.identifier)

class Backend(Protocol):
    def snapshot(self, timeout: float) -> list[Instance]: ...
    def launch(self, target: Target, timeout: float) -> None: ...
    def request_quit(self, process: Instance, timeout: float) -> bool: ...
    def live_cpu(self, process: Instance) -> Probe: ...

def command(argv, timeout, purpose):
    try:
        # Absolute system executables, an argv vector, and no shell interpolation.
        result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as e:
        raise PilotError(purpose + "_timeout") from e
    except (OSError, UnicodeError) as e:
        raise PilotError(purpose + "_unavailable") from e
    if result.returncode:
        # Do not log stdout/stderr (may contain local paths or account metadata).
        raise PilotError(purpose + "_failed", "failed" if purpose == "launch" else "blocked")
    return result.stdout.strip()

class NativeBackend:
    def bridge(self, operation, timeout, *arguments):
        raw = command(["/usr/bin/osascript", "-l", "JavaScript", str(BRIDGE),
                       operation, IDENTIFIER, *arguments], timeout, "process_probe")
        try:
            return json.loads(raw)
        except (ValueError, RecursionError) as e:
            raise PilotError("invalid_process_probe") from e

    def snapshot(self, timeout):
        data = self.bridge("list", timeout)
        if not isinstance(data, list) or len(data) > 1024:
            raise PilotError("invalid_process_probe")
        rows = []
        seen = set()
        for row in data:
            if (not isinstance(row, dict) or set(row) != set(Instance.__annotations__) or
                type(row["pid"]) is not int or row["pid"] <= 0 or row["pid"] in seen or
                (row["started"] is not None and
                 (type(row["started"]) not in (int, float) or not math.isfinite(row["started"]))) or
                any(not isinstance(row[k], str) for k in ("bundle", "executable", "identifier")) or
                row["identifier"] != IDENTIFIER or type(row["cpu"]) is not int or
                not 0 <= row["cpu"] <= 0x7fffffff or row["cpu_bridge"] not in (
                    "unavailable", "number", "number-unknown", "missing", "boxed-number",
                    "boxed-unknown", "boxed-int", "unrecognized")):
                raise PilotError("invalid_process_identity")
            rows.append(Instance(**row))
            seen.add(row["pid"])
        return rows

    def launch(self, target, timeout):
        # Launch Services with the unique private bundle path, never a name/ID search.
        bundle, executable = Path(target.bundle), Path(target.executable)
        info = bundle / "Contents" / "Info.plist"
        try:
            if (bundle.resolve() != bundle or executable.resolve() != executable or info.resolve() != info or
                not executable.is_file() or not target.executable_sha256 or
                not info.is_file() or not target.info_sha256 or file_hash(info) != target.info_sha256 or
                file_hash(executable) != target.executable_sha256):
                raise PilotError("staged_bundle_changed")
        except OSError as e:
            raise PilotError("staged_executable_unavailable") from e
        command(["/usr/bin/open", "-n", target.bundle], timeout, "launch")

    def live_cpu(self, process):
        return live_architecture(process.pid, process.executable)

    def request_quit(self, process, timeout):
        result = self.bridge("quit", timeout, json.dumps(asdict(process), allow_nan=False))
        return isinstance(result, dict) and result == {"requested": True} and result["requested"] is True

class Recorder:
    """Optional private sidecar; no changes to the report schema or old journals."""
    def __init__(self, path, mode, run_id, host, facts):
        self.path = path
        self.started = time.monotonic()
        self.data = {"schema": 1, "mode": mode, "run": run_id, "status": "in_progress",
                     "host": host, "subject": facts, "automatic_duration_ms": 0,
                     "manual_actions_to_start": 1, "manual_actions_during_automation": 0,
                     "completed_cycles": 0, "observations": []}
        self.save()

    def save(self):
        write_json(self.path, self.data)

    def observe(self, action, *, source="automatic", **values):
        elapsed = max(0, round((time.monotonic() - self.started) * 1000))
        self.data["automatic_duration_ms"] = elapsed
        self.data["observations"].append({"action": action, "source": source, "elapsed_ms": elapsed, **values})
        if action == "automation_stopped" and values.get("status") == "interrupted":
            self.data["manual_actions_during_automation"] += 1
        if action == "cycle_passed":
            self.data["completed_cycles"] += 1
        self.save()

    def finish(self, status, duration):
        self.data["status"] = status
        self.data["automatic_duration_ms"] = max(0, round(duration * 1000))
        self.save()

def automate(backend: Backend, target: Target, observe, *, timeout=DEFAULT_TIMEOUT, cycles=CYCLES,
             stop=lambda: False, monotonic=time.monotonic, wall=time.time, sleep=time.sleep):
    """Run three sequential cycles. An owned identity is never reloaded from disk."""
    if not math.isfinite(timeout) or timeout <= 0 or not 1 <= cycles <= CYCLES:
        raise ValueError("Invalid pilot limits.")
    start = monotonic()
    owned = None
    successful = 0
    history = set()

    def remaining(deadline):
        rest = deadline - monotonic()
        if rest <= 0:
            return 0
        return min(rest, 4.0)

    def check_stop():
        if stop():
            raise PilotError("operator_interrupted", "interrupted")

    def confirmed_cpu(process, cycle, launch_deadline):
        # AppKit may not have a CPU type yet. Never use host properties or ZIP
        # slices as a replacement. The earliest snapshot is part of the evidence.
        deadline = min(launch_deadline, monotonic() + ARCH_PROBE_SECONDS)
        current = process
        appkit_seen = {current.cpu} if current.cpu > 0 else set()
        for attempt in range(1, ARCH_PROBES + 1):
            check_stop()
            if not remaining(deadline):
                break
            proc = backend.live_cpu(current)
            check_stop()
            budget = remaining(deadline)
            if not budget:
                break
            rows = backend.snapshot(budget)
            if monotonic() >= deadline:
                break
            matches = [p for p in rows if p.pid == process.pid]
            if len(matches) != 1 or matches[0].identity != process.identity:
                raise PilotError("identity_changed_during_architecture_probe")
            current = matches[0]
            if current.cpu > 0:
                appkit_seen.add(current.cpu)
            observe("architecture_probe", cycle=cycle, attempt=attempt, pid=current.pid,
                    appkit_cpu_type=current.cpu, appkit_bridge=current.cpu_bridge,
                    libproc_cpu_type=proc.cpu, libproc_status=proc.status, libproc_errno=proc.errno)
            if proc.status == "pid_path_mismatch":
                raise PilotError("identity_changed_during_architecture_probe")
            values = appkit_seen | ({proc.cpu} if proc.cpu > 0 else set())
            if len(values) > 1:
                raise PilotError("conflicting_process_architecture")
            if values:
                cpu = next(iter(values))
                source = ("appkit+libproc" if appkit_seen and proc.cpu > 0 else
                          "libproc" if proc.cpu > 0 else "appkit")
                observe("architecture_confirmed", cycle=cycle, pid=current.pid,
                        cpu_type=cpu, architecture_source=source)
                return cpu, source
            sleep(min(0.20, max(deadline - monotonic(), 0)))
        raise PilotError("process_architecture_unavailable")

    def quiet_exit(process, *, cancellable, limit):
        deadline = monotonic() + limit
        while budget := remaining(deadline):
            if cancellable:
                check_stop()
            rows = backend.snapshot(budget)
            if monotonic() >= deadline:
                break
            same_pid = [p for p in rows if p.pid == process.pid]
            if not same_pid:
                return
            if len(same_pid) != 1 or same_pid[0].identity != process.identity:
                raise PilotError("identity_changed")
            sleep(min(0.15, max(deadline - monotonic(), 0)))
        raise PilotError("quit_timeout", "failed")

    status, reason = "passed", ""
    try:
        for index in range(1, cycles + 1):
            check_stop()
            before = backend.snapshot(min(timeout, 4.0))
            check_stop()
            if before:
                raise PilotError("existing_macinfo_left_untouched")
            request_time = wall()
            deadline = monotonic() + timeout
            observe("launch_requested", cycle=index, bundle=target.bundle)
            budget = remaining(deadline)
            if not budget:
                raise PilotError("launch_timeout")
            backend.launch(target, budget)
            while budget := remaining(deadline):
                check_stop()
                rows = backend.snapshot(budget)
                if monotonic() >= deadline:
                    break
                candidates = [p for p in rows if p.matches(target) and p.identity not in history and
                              p.started >= request_time - 0.1]
                if len(candidates) > 1:
                    raise PilotError("ambiguous_instance")
                if candidates:
                    owned = candidates[0]
                    history.add(owned.identity)
                    break
                sleep(min(0.15, max(deadline - monotonic(), 0)))
            if owned is None:
                raise PilotError("launch_timeout")
            observe("identity_observed", cycle=index, pid=owned.pid, launch_time=owned.started,
                    executable=owned.executable, bundle=owned.bundle, cpu_type=owned.cpu,
                    appkit_bridge=owned.cpu_bridge)
            observed_cpu, arch_source = confirmed_cpu(owned, index, deadline)
            if observed_cpu != target.cpu:
                raise PilotError("wrong_process_architecture", "failed")
            check_stop()
            if not backend.request_quit(owned, min(timeout, 4.0)):
                raise PilotError("graceful_quit_declined_or_identity_changed", "failed")
            observe("quit_requested", cycle=index, pid=owned.pid)
            quiet_exit(owned, cancellable=True, limit=timeout)
            observe("cycle_passed", cycle=index, pid=owned.pid, architecture="ARM64", architecture_source=arch_source,
                    exit_evidence="normal_quit_request_accepted_process_no_longer_listed")
            owned = None
            successful += 1
    except (PilotError, KeyboardInterrupt, OSError) as error:
        if isinstance(error, PilotError):
            status, reason = error.status, error.reason
        elif isinstance(error, KeyboardInterrupt):
            status, reason = "interrupted", "operator_interrupted"
        else:
            status, reason = "blocked", "evidence_write_failed"

        def note(action, **fields):
            # A full disk must not prevent bounded cleanup of a known instance.
            try:
                observe(action, **fields)
            except OSError:
                pass

        note("automation_stopped", source="operator" if status == "interrupted" else "automatic",
             status=status, reason=reason)
        if owned is not None and reason == "identity_changed_during_architecture_probe":
            note("cleanup_not_proven", pid=owned.pid)
        elif owned is not None:
            # At most one bounded cleanup request. Recheck full identity in the
            # bridge too. On any ambiguity, do not signal or force-quit anything.
            try:
                current = [p for p in backend.snapshot(min(3.0, timeout)) if p.pid == owned.pid]
                if (len(current) == 1 and current[0].identity == owned.identity and
                    backend.request_quit(owned, min(3.0, timeout))):
                    quiet_exit(owned, cancellable=False, limit=min(3.0, timeout))
                    note("owned_cleanup_observed", pid=owned.pid)
                elif current:
                    note("cleanup_not_proven", pid=owned.pid)
            except (PilotError, KeyboardInterrupt, OSError):
                note("cleanup_not_proven", pid=owned.pid)
    return {"status": status, "reason": reason, "completed_cycles": successful,
            "elapsed_seconds": monotonic() - start,
            "manual_actions_during_automation": int(status == "interrupted")}

def host_info():
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise PilotError("requires_native_python_on_apple_silicon")
    result = {
        "os_version": command(["/usr/bin/sw_vers", "-productVersion"], 4, "host_metadata"),
        "os_build": command(["/usr/bin/sw_vers", "-buildVersion"], 4, "host_metadata"),
        "model": command(["/usr/sbin/sysctl", "-n", "hw.model"], 4, "host_metadata"),
        "memory_bytes": command(["/usr/sbin/sysctl", "-n", "hw.memsize"], 4, "host_metadata"),
        "logical_cpu_count": command(["/usr/sbin/sysctl", "-n", "hw.logicalcpu"], 4, "host_metadata"),
    }
    if (not re.fullmatch(r"[0-9]{1,2}(?:\.[0-9]{1,3}){0,3}", result["os_version"]) or
        not re.fullmatch(r"[0-9]{1,3}[A-Z][0-9]{1,6}[a-z]?", result["os_build"]) or
        not re.fullmatch(r"[A-Za-z]+[0-9]{1,3},[0-9]{1,3}", result["model"]) or
        not re.fullmatch(r"[0-9]{1,16}", result["memory_bytes"]) or
        not re.fullmatch(r"[0-9]{1,5}", result["logical_cpu_count"])):
        raise PilotError("invalid_host_metadata")
    if int(result["os_version"].split(".")[0]) < 12:
        raise PilotError("requires_macos_12_or_later")
    return result

def stage(workspace, original, expected, size):
    """Verify a private copy before any extraction. Do not write to the source."""
    workspace = Path(workspace)
    original = Path(original)
    if original.resolve() != original or not original.is_file():
        raise PilotError("missing_official_modern_archive")
    try:
        # A manifest-sized bounded copy; no room for an unbounded bad input.
        fd = os.open(original, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        copy = workspace / ARTIFACT
        with os.fdopen(fd, "rb") as src:
            info = os.fstat(src.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size != size:
                raise PilotError("official_archive_size_mismatch")
            payload = src.read(size + 1)
        if len(payload) != size:
            raise PilotError("official_archive_size_mismatch")
        with copy.open("xb") as dst:
            dst.write(payload)
        # Preserve a present quarantine marker on the staged archive; never strip one.
        if hasattr(os, "getxattr") and hasattr(os, "setxattr"):
            try:
                quarantine = os.getxattr(original, "com.apple.quarantine")
            except OSError:
                quarantine = None
            if quarantine:
                os.setxattr(copy, "com.apple.quarantine", quarantine)
        elif platform.system() == "Darwin":
            # Python builds without Darwin xattr wrappers use the system copy
            # tool to preserve extended attributes. The copy is hashed again.
            command(["/usr/bin/ditto", str(original), str(copy)], 10, "stage_copy")
        if file_hash(copy) != expected:
            raise PilotError("official_archive_hash_mismatch")
        validate_zip(copy, ARTIFACT)
        dest = workspace / "staged"
        dest.mkdir(mode=0o700)
        command(["/usr/bin/ditto", "-x", "-k", str(copy), str(dest)], 15, "archive_extract")
        bundle = dest / "MacInfo.app"
        info = bundle / "Contents" / "Info.plist"
        if info.resolve() != info:
            raise PilotError("invalid_staged_bundle")
        with info.open("rb") as f:
            p = plistlib.load(f)
        if not isinstance(p, dict) or (p.get("CFBundleIdentifier"), p.get("CFBundleExecutable"),
            p.get("CFBundleShortVersionString"), p.get("CFBundleVersion")) != (IDENTIFIER, "MacInfo", "0.7.2", "26"):
            raise PilotError("staged_bundle_version_mismatch")
        executable = bundle / "Contents" / "MacOS" / "MacInfo"
        if bundle.resolve() != bundle or executable.resolve() != executable or not executable.is_file() or not os.access(executable, os.X_OK):
            raise PilotError("invalid_staged_executable")
        # Bind the actual executable after extraction to the verified ZIP bytes.
        with zipfile.ZipFile(copy) as archive:
            binary_sha = hashlib.sha256(archive.read("MacInfo.app/Contents/MacOS/MacInfo")).hexdigest()
            info_sha = hashlib.sha256(archive.read("MacInfo.app/Contents/Info.plist")).hexdigest()
        if file_hash(executable) != binary_sha or file_hash(info) != info_sha:
            raise PilotError("staged_bundle_differs_from_archive")
        return Target(str(bundle), str(executable), executable_sha256=binary_sha, info_sha256=info_sha)
    except (OSError, ValueError, zipfile.BadZipFile, plistlib.InvalidFileException) as e:
        raise PilotError("archive_validation_failed") from e

def describe_artifact(host, cases, release):
    lab = host["model"] == "Mac17,9" and host["os_version"].split(".")[0] == "27"
    case = cases["m5-native-27"] if lab else {"environment_id": "custom"}
    facts = {"os": host["os_version"] + " (" + host["os_build"] + ")",
             "model": host["model"], "hardware_model": host["model"],
             "backend": "native", "source_tag": release["tag"], "source_commit": release["source_commit"],
             "app_version": release["tag"].removeprefix("v"), "app_build": str(release["build"])}
    return case, facts

def begin(root, journal, cases, release, mode):
    """Prepare a fresh private staging directory. Never launch before verifying."""
    if mode not in ("assisted", "automated"):
        raise ValueError("Invalid pilot mode.")
    host = host_info()
    case, facts = describe_artifact(host, cases, release)
    sha, size = release["sha256"][ARTIFACT], release["sizes"][ARTIFACT]
    run = journal.create(case, "modern", ARTIFACT, sha, "physical", facts)
    directory = journal.path(run["id"]).parent
    started = time.monotonic()
    recorder = Recorder(directory / "native-pilot.json", mode, run["id"], host,
                        {"artifact": ARTIFACT, "sha256": sha, "expected_architecture": "ARM64"})
    try:
        # Store stages outside public imports/exports, within a private per-run area.
        area = directory / "native-work"
        area.mkdir(mode=0o700)
        target = stage(area, root / "release" / ARTIFACT, sha, size)
        recorder.observe("archive_and_stage_verified", bundle=target.bundle, executable=target.executable,
                         executable_sha256=target.executable_sha256)
        journal.mark(run, "prepare", "passed", "Pinned archive SHA-256, ZIP and isolated bundle verified.",
                     source="automatic")
    except (PilotError, KeyboardInterrupt) as error:
        status = error.status if isinstance(error, PilotError) else "interrupted"
        why = error.reason if isinstance(error, PilotError) else "operator_interrupted"
        if status != "interrupted":
            journal.mark(run, "prepare", "blocked", why, source="automatic")
        journal.pause(run)
        recorder.observe("preflight_stopped", source="operator" if status=="interrupted" else "automatic", reason=why)
        recorder.finish(status, time.monotonic() - started)
        raise PilotError(why, status) from error
    return run, target, recorder, started

def with_interrupts(callback):
    """Convert Ctrl-C/SIGTERM into a bounded cooperative stop while owning an app."""
    interrupted = False
    def stop(_signum, _frame):
        nonlocal interrupted
        interrupted = True
    sigint = signal.signal(signal.SIGINT, stop)
    try:
        sigterm = signal.signal(signal.SIGTERM, stop)
        try:
            return callback(lambda: interrupted)
        finally:
            signal.signal(signal.SIGTERM, sigterm)
    finally:
        signal.signal(signal.SIGINT, sigint)
