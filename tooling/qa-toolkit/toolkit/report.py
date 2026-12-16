"""Public schema 2. Read legacy journals in place; export only allowlisted metadata."""
import csv
import json
import re
import uuid
from pathlib import Path
from .journal import AXES,SHA,axes,outcome,write_json

ARCH_ALIASES={
    "68k":"68k","m68k":"68k","ppc":"PPC","powerpc":"PPC","ppc64":"PPC64","powerpc64":"PPC64",
    "i386":"i386","x86_64":"x86_64","arm64":"ARM64","aarch64":"ARM64",
}
MODEL_ID=re.compile(r"(?:Mac(?:Book(?:Air|Pro)?|mini|Pro|Studio)?|iMac(?:Pro)?|PowerMac|PowerBook|iBook|Xserve)[1-9][0-9]?,[1-9][0-9]{0,2}")
CLASSIC_MODELS=frozenset((
    "Macintosh 128K","Macintosh 512K","Macintosh 512Ke","Macintosh Plus","Macintosh SE","Macintosh SE/30",
    "Macintosh Classic","Macintosh Classic II","Macintosh II","Macintosh IIx","Macintosh IIfx",
    "Macintosh LC","Macintosh LC II","Macintosh LC III","Quadra 700","Quadra 800",
    "Power Macintosh 6100","Power Macintosh 7100","Power Macintosh 8100","Power Mac G3","Power Mac G4","Power Mac G5",
))
FIELDS=("execution_arch","selected_payload","hardware_model")
COLUMNS=("run","scenario","profile","artifact","artifact_sha256","os","version","app_build","source_commit",
         "provider",*FIELDS,"outcome","retest_of","missing_or_changed_evidence",*(a+"_status" for a in AXES))

def allowed_field(key,value,profiles):
    if not isinstance(value,str):
        return ""
    value=value.strip()
    if key=="execution_arch":
        return ARCH_ALIASES.get(value.lower(),"")
    if key=="selected_payload":
        return value if re.fullmatch(r"[a-z0-9-]{1,40}",value) and value in profiles else ""
    if key=="hardware_model":
        return value if MODEL_ID.fullmatch(value) or value in CLASSIC_MODELS else ""
    return ""

def public_field_path(journal,run):
    p=journal.path(run["id"]).with_name("public-fields.json")
    if p.resolve()!=p:
        raise ValueError("Ссылка вместо файла публичных полей не поддерживается.")
    return p

def public_fields(journal,run,profiles):
    facts=run["facts"]
    previous={"execution_arch":facts.get("execution_arch",facts.get("arch")),
              "selected_payload":facts.get("selected_payload"),"hardware_model":facts.get("hardware_model",facts.get("model"))}
    p=public_field_path(journal,run)
    if p.exists():
        override=json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(override,dict) or not override.keys()<=set(FIELDS):
            raise ValueError("Неверный формат локальных публичных полей.")
        previous.update(override)
    return {f:allowed_field(f,previous.get(f),profiles) for f in FIELDS}

def save_public_fields(journal,run,values,profiles):
    # The source run and attachments are never edited.
    journal.read(run["id"])
    if not values.keys()<=set(FIELDS) or any(v and not allowed_field(k,v,profiles) for k,v in values.items()):
        raise ValueError("Некорректное публичное поле.")
    current=public_fields(journal,run,profiles)
    current.update({k:allowed_field(k,v,profiles) for k,v in values.items()})
    write_json(public_field_path(journal,run),current)

def export(journal,dest,cases,profiles,artifacts):
    runs=journal.list()
    run_ids={r["id"] for r in runs}
    rows=[]
    for run in runs:
        key=run["case"]["environment_id"]
        expect=artifacts.get(run["artifact"])
        facts=run["facts"]
        candidate=run["artifact"]=="local-candidate" and bool(facts.get("candidate"))
        os=facts.get("os","")
        os=os if re.fullmatch(r"(?:macOS |Mac OS X |Mac OS |System )?[0-9]{1,2}(?:\.[0-9]{1,3}){0,3}(?: \([0-9]{1,3}[A-Z][0-9]{1,6}[a-z]?\))?",os) else ""
        version=facts.get("app_version","")
        build=facts.get("app_build","")
        commit=facts.get("source_commit","")
        sha=run.get("artifact_sha256")
        fields=public_fields(journal,run,profiles)
        if run["steps"]["finder"]["status"]!="passed":
            fields["selected_payload"]=""
        rows.append({"run":run["id"],"scenario":key if key in cases else "custom",
                     "profile":run["profile"] if run["profile"] in profiles else "custom",
                     "artifact":run["artifact"] if expect or candidate else "custom",
                     "artifact_sha256":sha if isinstance(sha,str) and SHA.fullmatch(sha) and (sha==expect or candidate) else "",
                     "os":os,
                     "version":version if re.fullmatch(r"[0-9]+(\.[0-9]+){1,3}(?:-(?:alpha|beta|rc|preview|dev)[.-]?[0-9]{0,8})?",version) else "",
                     "app_build":build if re.fullmatch(r"[0-9]{1,8}",build) else "",
                     "source_commit":commit if re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}",commit) else "",
                     "provider":run["mode"],**fields,"outcome":outcome(run),
                     "retest_of":run["retest_of"] if run["retest_of"] in run_ids else "",
                     "missing_or_changed_evidence":len(journal.verify_evidence(run)),
                     **{a+"_status":status for a,status in axes(run).items()}})
    dest=Path(dest)/("report-"+uuid.uuid4().hex[:8])
    dest.mkdir(parents=True,exist_ok=False,mode=0o700)
    write_json(dest/"report.json",{"schema":2,"runs":rows})
    with (dest/"matrix.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=COLUMNS); w.writeheader(); w.writerows(rows)

    pairs=(("Run","run"),("Scenario","scenario"),("Profile","profile"),("OS","os"),("App version","version"),
           ("App build","app_build"),("Environment","provider"),("Execution architecture","execution_arch"),
           ("Selected payload","selected_payload"),("Hardware model","hardware_model"),("Overall status","outcome"),
           ("Build status","build_status"),("Static status","static_status"),("Launch status","launch_status"),
           ("Functional status","functional_status"),("Stability status","stability_status"),("Physical status","physical_status"),
           ("Missing or changed evidence","missing_or_changed_evidence"))
    lines=["# MacInfo QA: run summary","",
           "Operator-reported observations, not a compatibility guarantee. Private notes, paths and attachments are excluded.",
           "A blank field means not recorded or not safe to export. `partially_tested` means some checks passed and applicable checks remain untested.",
           "", "| "+" | ".join(x[0] for x in pairs)+" |", "|"+"|".join("---" for _ in pairs)+"|"]
    for row in rows:
        lines.append("| "+" | ".join(str(row[k]) for _,k in pairs)+" |")
    (dest/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    return dest
