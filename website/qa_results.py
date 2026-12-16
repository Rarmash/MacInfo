"""Offline, approval-gated intake for public MacInfo QA Toolkit reports."""
import argparse
import fcntl
import hashlib
import html
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/compatibility/qa"
MATRIX = ROOT / "docs/compatibility/matrix.md"
LEDGER = "accepted-runs.json"
BEGIN = "<!-- BEGIN ACCEPTED QA TOOLKIT RUNS -->"
END = "<!-- END ACCEPTED QA TOOLKIT RUNS -->"
AXES = ("build", "static", "launch", "functional", "stability", "physical")
STATUSES = ("passed", "failed", "blocked", "untested", "na")
PENDING = ("interrupted", "in_progress")
OUTCOMES = (*STATUSES, "partially_tested", *PENDING)
PROVIDERS = {"physical": "Physical hardware", "virtual": "Virtual machine",
             "emulator": "Emulator", "translated": "Rosetta 2"}
FIELDS = frozenset(("run", "scenario", "profile", "artifact", "artifact_sha256", "os",
                    "version", "app_build", "source_commit", "provider", "execution_arch",
                    "selected_payload", "hardware_model", "outcome", "retest_of",
                    "missing_or_changed_evidence", *(a + "_status" for a in AXES)))
PROFILES = frozenset((
    "classic-early-68k", "classic-68k", "classic-ppc", "classic-fat", "legacy-cheetah",
    "legacy-puma", "legacy-jaguar", "legacy-panther", "legacy-tiger", "legacy-leopard",
    "legacy-snow-leopard", "legacy-lion", "legacy-intel", "big-sur", "modern",
))
PROFILE_ARCHES = {
    "classic-early-68k": ("68k",), "classic-68k": ("68k",),
    "classic-ppc": ("PPC",), "classic-fat": ("68k", "PPC"),
    "legacy-cheetah": ("PPC",), "legacy-puma": ("PPC",),
    "legacy-jaguar": ("PPC",), "legacy-panther": ("PPC",),
    "legacy-tiger": ("PPC", "i386"), "legacy-leopard": ("PPC", "PPC64", "i386", "x86_64"),
    "legacy-snow-leopard": ("i386", "x86_64"), "legacy-lion": ("x86_64",),
    "legacy-intel": ("x86_64",), "big-sur": ("x86_64", "ARM64"), "modern": ("x86_64", "ARM64"),
}
CLASSIC_MODELS = frozenset((
    "Macintosh 128K", "Macintosh 512K", "Macintosh 512Ke", "Macintosh Plus", "Macintosh SE", "Macintosh SE/30",
    "Macintosh Classic", "Macintosh Classic II", "Macintosh II", "Macintosh IIx", "Macintosh IIfx",
    "Macintosh LC", "Macintosh LC II", "Macintosh LC III", "Quadra 700", "Quadra 800",
    "Power Macintosh 6100", "Power Macintosh 7100", "Power Macintosh 8100", "Power Mac G3", "Power Mac G4", "Power Mac G5",
))
RUN_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}")
SHA = re.compile(r"[a-f0-9]{64}")
TAG = re.compile(r"v[0-9]+(?:\.[0-9]+){1,3}(?:-(?:alpha|beta|rc|preview|dev)[.-]?[0-9]{0,8})?")
OS = re.compile(r"(?:(macOS|Mac OS X|OS X|Mac OS|System Software|System) )?([0-9]{1,2}(?:\.[0-9]{1,3}){0,3})(?: \([0-9]{1,3}[A-Z][0-9]{1,6}[a-z]?\))?")
ARCHES = frozenset(a for values in PROFILE_ARCHES.values() for a in values)
# Exact family IDs only; do not infer CPU from a model identifier pattern.
MODERN_APPLE_SILICON_MODELS = frozenset(("Mac17,9", "Macmini9,1", "Mac14,8"))
MODERN_INTEL_MODELS = frozenset(("MacPro7,1", "Macmini8,1", "MacBookPro16,1", "MacBookPro16,4"))
PPC_MODELS = frozenset(n for n in CLASSIC_MODELS if n.startswith(("Power Mac", "Power Macintosh")))
MODEL = re.compile(r"(?:Mac(?:Book(?:Air|Pro)?|mini|Pro|Studio)?|iMac(?:Pro)?|PowerMac|PowerBook|iBook|Xserve)[1-9][0-9]?,[1-9][0-9]{0,2}")
MAX_REPORT = 2 * 1024**2
MAX_RUNS = 2_000
MAX_LEDGER = 32 * 1024**2

class QAError(ValueError):
    """Validation or approval failure; never interpolate unvalidated report contents."""

def require(condition, message):
    if not condition:
        raise QAError(message)

def bytes_read(path, limit):
    # No symlink traversal for trust files, ledger, or explicitly selected report.
    # Resolve the absolute parent without normalizing away a symlink.
    path = Path(path).absolute()
    require(path.resolve() == path and path.is_file(), "Expected an ordinary file without symlinks.")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), "Expected an ordinary file.")
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, "Input exceeds the size limit.")
    return raw

def json_read(path, limit):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "Duplicate JSON key.")
            result[key] = value
        return result
    def invalid_constant(_):
        raise QAError("Invalid JSON number.")
    raw = bytes_read(path, limit)
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=pairs, parse_constant=invalid_constant)
    except QAError:
        raise
    except (ValueError, RecursionError):
        raise QAError("Malformed UTF-8 JSON.") from None

def exact_keys(value, keys):
    return isinstance(value, dict) and value.keys() == set(keys)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(run):
    return json.dumps(run, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")

def token(run):
    return run["run"] + "=" + digest(canonical(run))

def artifact_profiles(filename, tag, build):
    policy_prefix = "MacInfo-" + tag[1:] + "-"
    if not filename.startswith(policy_prefix):
        return frozenset()
    suffix = filename.removeprefix(policy_prefix).removeprefix("build" + build + "-")
    if suffix == "universal.zip":
        return frozenset(p for p in PROFILES if not p.startswith("classic-"))
    aliases = {"modern-universal.zip": "modern", "classic-early-68k-400k.dsk": "classic-early-68k",
               "classic-fat-800k.dsk": "classic-fat"}
    profile = aliases.get(suffix) or (suffix[:-4] if suffix.endswith(".zip") else "")
    return frozenset((profile,)) if profile in PROFILES else frozenset()

def trust(data):
    entries = json_read(data / "releases.json", 128 * 1024)
    scenarios = json_read(data / "scenarios.json", 128 * 1024)
    require(isinstance(scenarios, dict) and bool(scenarios), "Invalid trusted scenario policy.")
    for key, rule in scenarios.items():
        require(re.fullmatch(r"[a-z0-9_./-]{1,80}", key) and key != "custom" and
                exact_keys(rule, ("providers", "arch", "profiles", "os_versions", "models")) and
                isinstance(rule["arch"], str) and rule["arch"] in ARCHES and
                all(isinstance(rule[x], list) and all(isinstance(v, str) for v in rule[x])
                    for x in ("providers", "profiles", "os_versions", "models")) and
                bool(rule["providers"]) and set(rule["providers"]) <= PROVIDERS.keys() and
                bool(rule["profiles"]) and set(rule["profiles"]) <= PROFILES and
                all(re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,3}(?:\.\*)?", v) for v in rule["os_versions"]) and
                all(MODEL.fullmatch(v) or v in CLASSIC_MODELS for v in rule["models"]),
                "Invalid trusted scenario policy.")
    require(isinstance(entries, dict) and bool(entries), "No trusted release manifests.")
    releases = {}
    for tag, meta in entries.items():
        require(TAG.fullmatch(tag) and exact_keys(meta, ("manifest_sha256", "source_commit", "build")) and
                isinstance(meta["build"], str) and re.fullmatch(r"[0-9]{1,8}", meta["build"]) and
                isinstance(meta["manifest_sha256"], str) and SHA.fullmatch(meta["manifest_sha256"]) and
                isinstance(meta["source_commit"], str) and re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", meta["source_commit"]),
                "Invalid trusted release entry.")
        raw = bytes_read(data / (tag + "-SHA256SUMS.txt"), 512 * 1024)
        require(digest(raw) == meta["manifest_sha256"], "Pinned release checksum manifest has changed.")
        files = {}
        for line in raw.splitlines():
            match = re.fullmatch(rb"([a-f0-9]{64}) [ *]([A-Za-z0-9._+-]{1,120})", line)
            require(match, "Malformed trusted checksum manifest.")
            sha, asset = (x.decode("ascii") for x in match.groups())
            require(asset not in files, "Duplicate asset in trusted checksum manifest.")
            files[asset] = sha
        require(bool(files), "Empty trusted checksum manifest.")
        releases[tag] = (meta, files)
    return releases, scenarios

def version_matches(observed, permitted):
    if permitted.endswith(".*"):
        prefix = permitted[:-2]
        return observed == prefix or observed.startswith(prefix + ".")
    def version_tuple(value):
        return tuple(int(part) for part in (value + ".0.0.0").split(".")[:4])
    return version_tuple(observed) == version_tuple(permitted)

def consistent_configuration(row, scenarios):
    rule = scenarios.get(row["scenario"])
    provider, arch = row["provider"], row["execution_arch"]
    model = row["hardware_model"]
    profile = row["profile"]
    observed_payload = row["selected_payload"]

    if rule:
        require(provider in rule["providers"] and profile in rule["profiles"] and
                (not arch or arch == rule["arch"]) and
                (not model or not rule["models"] or model in rule["models"]),
                "Provider, profile, execution architecture, or model contradicts the selected scenario.")
    # An unexpected Universal route can be useful failure evidence, but is
    # never accepted as a positive/partial result. No payload is inferred.
    if observed_payload and observed_payload != profile:
        require(row["functional_status"] == "failed" and row["outcome"] == "failed",
                "An unexpected selected payload must be recorded as a functional failure.")
    # The Rosetta provider constrains the process without inventing a missing
    # public execution_arch field.
    effective_arch = arch or ("x86_64" if provider == "translated" else rule["arch"] if rule else "")
    require(not effective_arch or effective_arch in PROFILE_ARCHES[observed_payload or profile],
            "Effective execution architecture cannot load this payload.")
    if model in CLASSIC_MODELS:
        if model in PPC_MODELS:
            possible = ("PPC", "PPC64") if model == "Power Mac G5" else ("PPC",)
        else:
            possible = ("68k",)
        require(provider in ("physical", "emulator") and
                (not effective_arch or effective_arch in possible) and
                bool(set(possible).intersection(PROFILE_ARCHES[observed_payload or profile])),
                "The reported classic machine cannot match this execution environment.")
    if model in MODERN_APPLE_SILICON_MODELS:
        possible = ("x86_64",) if provider == "translated" else ("ARM64",)
        require(provider in ("physical", "translated") and
                (not effective_arch or effective_arch in possible) and
                bool(set(possible).intersection(PROFILE_ARCHES[observed_payload or profile])),
                "The reported Apple Silicon hardware does not match this execution environment.")
        require(row["scenario"] != "m1-big-sur" or model == "Macmini9,1",
                "The known hardware model cannot be used for the M1 scenario.")
    if model in MODERN_INTEL_MODELS:
        possible = ("i386", "x86_64")
        require(provider != "translated" and (not effective_arch or effective_arch in possible) and
                bool(set(possible).intersection(PROFILE_ARCHES[observed_payload or profile])),
                "The reported Intel hardware does not match this execution environment.")

    if row["os"]:
        brand, version = OS.fullmatch(row["os"]).groups()
        classic = profile.startswith("classic-")
        require((classic and int(version.split(".")[0]) < 10 and brand in (None, "Mac OS", "System", "System Software"))
                or (not classic and int(version.split(".")[0]) >= 10 and brand in (None, "macOS", "Mac OS X", "OS X")),
                "OS family contradicts the reported product profile.")
        require(not rule or not rule["os_versions"] or
                any(version_matches(version, v) for v in rule["os_versions"]),
                "OS version does not match the selected scenario.")


def validate(row, release_map, scenarios):
    require(exact_keys(row, FIELDS), "Run schema requires exactly the allowlisted public fields.")
    require(all(isinstance(row[k], str) for k in FIELDS - {"missing_or_changed_evidence"}),
            "Run metadata fields must be strings.")
    require(RUN_ID.fullmatch(row["run"]) and
            (row["retest_of"] == "" or (RUN_ID.fullmatch(row["retest_of"]) and row["retest_of"] != row["run"])),
            "Invalid run identifier or retest reference.")
    require(type(row["missing_or_changed_evidence"]) is int and 0 <= row["missing_or_changed_evidence"] <= 100_000,
            "Invalid evidence count.")
    tag = "v" + row["version"]
    require(tag in release_map, "Unrecognized published version; review its official manifest before importing.")
    meta, manifest = release_map[tag]
    require(row["artifact"] in manifest and SHA.fullmatch(row["artifact_sha256"]) and
            row["artifact_sha256"] == manifest[row["artifact"]] and
            row["source_commit"] == meta["source_commit"] and row["app_build"] == meta["build"],
            "Artifact, checksum, build or source commit does not match the pinned official release.")
    profiles = artifact_profiles(row["artifact"], tag, meta["build"])
    require(row["profile"] in profiles and (not row["selected_payload"] or row["selected_payload"] in profiles),
            "Profile or selected payload is not in this published artifact.")
    require((row["scenario"] in scenarios or row["scenario"] == "custom") and row["provider"] in PROVIDERS and
            (not row["execution_arch"] or row["execution_arch"] in
             PROFILE_ARCHES[row["selected_payload"] or row["profile"]]) and
            (row["provider"] != "translated" or row["execution_arch"] in ("x86_64", "")) and
            (not row["os"] or OS.fullmatch(row["os"])) and
            (not row["hardware_model"] or MODEL.fullmatch(row["hardware_model"]) or row["hardware_model"] in CLASSIC_MODELS),
            "Unsupported environment metadata; only structured public values are accepted.")
    statuses = {row[a + "_status"] for a in AXES}
    require(statuses <= set(STATUSES) and row["outcome"] in OUTCOMES and
            (row["provider"] == "physical" or row["physical_status"] == "na") and
            (not row["selected_payload"] or row["launch_status"] == "passed"),
            "Invalid check status for this environment.")
    applicable = statuses - {"na"}
    state = row["outcome"]
    # Partial credit can come from an individual successful step inside an
    # aggregate axis still marked untested. Public reports omit step details.
    if state not in PENDING:
        expected = ("failed",) if "failed" in applicable else ("blocked",) if "blocked" in applicable else \
            (("partially_tested",) if "passed" in applicable else ("untested", "partially_tested")) if "untested" in applicable else \
            ("passed",) if "passed" in applicable else ("na",)
        require(state in expected, "Overall status contradicts the supplied check statuses.")
    consistent_configuration(row, scenarios)
    return row

def records(document, expected_schema, trusted, limit):
    require(exact_keys(document, ("schema", "runs")), "Expected only schema and runs in the document.")
    require(type(document["schema"]) is int, "Schema version must be an integer.")
    if expected_schema == 2 and document["schema"] == 1:
        raise QAError("Public schema 1 lost the app build; re-export the original journal with QA Toolkit 1.1 or later.")
    require(document["schema"] == expected_schema, "Unsupported schema version.")
    runs = document["runs"]
    require(isinstance(runs, list) and len(runs) <= limit, "Unsupported run count.")
    validated = [validate(run, *trusted) for run in runs]
    if expected_schema == 1:
        require(all(run["outcome"] not in PENDING for run in validated), "Accepted ledger cannot contain unfinished runs.")
    return validated

def index(runs, ledger=False):
    found = {}
    for run in runs:
        ident = run["run"]
        if ident in found:
            require(not ledger and found[ident] == run, "Conflicting run ID: " + ident)
        found[ident] = run
    return found

def accepted(data=DATA):
    runs = records(json_read(data / LEDGER, MAX_LEDGER), 1, trust(data), MAX_RUNS * 10)
    index(runs, ledger=True)
    return runs

def plan(path, data):
    trusted = trust(data)
    old = records(json_read(data / LEDGER, MAX_LEDGER), 1, trusted, MAX_RUNS * 10)
    known = index(old, ledger=True)
    incoming = index(records(json_read(path, MAX_REPORT), 2, trusted, MAX_RUNS))
    new, duplicates = [], []
    for ident, run in incoming.items():
        if ident in known:
            require(known[ident] == run, "Conflicting run ID: " + ident)
            duplicates.append(ident)
        elif run["outcome"] not in PENDING:
            new.append(run)
    return old, incoming, new, duplicates

def atomic(path, content):
    path = Path(path).absolute()
    require(path.resolve() == path, "Refusing to write through a symlink.")
    fd, filename = tempfile.mkstemp(prefix=".qa-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            if path.exists():
                os.fchmod(stream.fileno(), path.stat().st_mode & 0o777)
            os.fsync(stream.fileno())
        os.replace(filename, path)
    finally:
        Path(filename).unlink(missing_ok=True)

def apply(path, approvals, data=DATA):
    require(bool(approvals) and len(set(approvals)) == len(approvals), "Provide a unique approval token per selected run.")
    # Lock the directory itself; no lock file, and no changing inode on ledger replacement.
    require(data.absolute().resolve() == data.absolute(), "Invalid evidence directory.")
    fd = os.open(data, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        old, incoming, new, _ = plan(path, data)
        possible = {token(run) for run in incoming.values() if run["outcome"] not in PENDING}
        require(set(approvals) <= possible, "Approval does not match the canonical contents of this report.")
        selected = [run for run in new if token(run) in approvals]
        if selected:
            appended = old + selected
            raw = (json.dumps({"schema": 1, "runs": appended}, ensure_ascii=True, indent=2) + "\n").encode()
            require(len(appended) <= MAX_RUNS * 10 and len(raw) <= MAX_LEDGER, "Accepted ledger exceeds its limits.")
            atomic(data / LEDGER, raw)
        return len(selected)
    finally:
        os.close(fd)

HEADERS = ("Run", "Version / build", "Profile", "OS", "Hardware model", "Environment",
           "Execution architecture", "Selected payload", "Overall", "Build", "Static", "Launch",
           "Functional", "Stability", "Physical")

def display(run):
    yield from (run["run"], run["version"] + " / " + run["app_build"], run["profile"], run["os"],
                run["hardware_model"], PROVIDERS[run["provider"]], run["execution_arch"], run["selected_payload"],
                run["outcome"])
    yield from (run[a + "_status"] for a in AXES)

NOTE = ("Owner-approved operator reports. These observations apply only to the OS, artifact and "
        "execution environment recorded for each run. They do not change the support matrix above.")

def md_block(runs):
    intro = "## Accepted QA Toolkit runs\n\n" + NOTE + "\n\n"
    if not runs:
        return intro + "No Toolkit reports have been accepted into this ledger yet."
    lines = ["| " + " | ".join(HEADERS) + " |", "| " + " | ".join("---" for _ in HEADERS) + " |"]
    for row in runs:
        lines.append("| " + " | ".join(display(row)) + " |")
    return intro + "\n".join(lines)

def render_matrix(original, runs):
    require(original.count(BEGIN) == original.count(END) == 1, "Expected exactly one managed block in the matrix.")
    before, _, middle = original.partition(BEGIN)
    _, marker, after = middle.partition(END)
    require(marker == END and END not in before, "Invalid managed block order.")
    return before + BEGIN + "\n\n" + md_block(runs) + "\n\n" + END + after

def html_section(runs):
    if not runs:
        return ""
    esc = html.escape
    headers = "".join("<th scope=\"col\">" + esc(cell) + "</th>" for cell in HEADERS)
    body = []
    for row in runs:
        first, *rest = display(row)
        body.append(f'<tr><th scope="row">{esc(first)}</th>' + "".join("<td>" + esc(v) + "</td>" for v in rest) + "</tr>")
    return ('<section class="section" id="qa-toolkit-runs"><h2>Accepted QA Toolkit runs</h2>'
            f'<p>{esc(NOTE)}</p><details><summary>Show recorded runs ({len(runs)})</summary>'
            '<div class="table-wrap" tabindex="0" role="region" aria-label="Accepted QA Toolkit runs">'
            '<table><caption>Run-specific test evidence</caption><thead><tr>' + headers +
            "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div></details></section>")

def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    actions.add_parser("preview", help="Validate and show candidates; never write files.").add_argument("report", type=Path)
    cmd = actions.add_parser("apply", help="Save only records explicitly approved by content token.")
    cmd.add_argument("report", type=Path)
    cmd.add_argument("--accept", action="append", required=True, metavar="RUN=SHA256")
    cmd = actions.add_parser("render", help="Generate the managed Markdown block from accepted records.")
    cmd.add_argument("--check", action="store_true", help="Check without writing.")
    args = cli.parse_args(argv)
    try:
        if args.action == "preview":
            _, incoming, new, duplicates = plan(args.report, DATA)
            pending = [r for r in incoming.values() if r["outcome"] in PENDING]
            print(json.dumps({"new": [{"approval": token(r), "record": r} for r in new],
                              "unfinished_preview_only": pending, "unchanged": duplicates}, indent=2))
        elif args.action == "apply":
            print(f"Accepted {apply(args.report, args.accept, DATA)} new run(s). No commits or publication performed.")
        else:
            original = bytes_read(MATRIX, MAX_LEDGER).decode("utf-8")
            generated = render_matrix(original, accepted(DATA))
            if original != generated:
                require(not args.check, "Generated matrix is stale; run render and review the diff.")
                atomic(MATRIX, generated.encode("utf-8"))
        return 0
    except (QAError, OSError, UnicodeError, RuntimeError) as err:
        print(str(err) if isinstance(err, QAError) else "Cannot safely read or write QA files.", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
