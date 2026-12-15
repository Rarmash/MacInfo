"""Model catalog rendering. All product evidence is explicit, never inferred."""
import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from string import Template
from urllib.parse import urlencode, urlsplit

HERE = Path(__file__).resolve().parent
REPO = "https://github.com/Rarmash/MacInfo"
ARCHES = {"68k", "PPC", "PPC64", "i386", "x86_64", "ARM64"}
STATUSES = {
    "physical": ("Verified on physical hardware", "physical"),
    "emulator": ("Verified in emulator", "emulator"),
    "rosetta": ("Rosetta 2", "rosetta"),
    "ci": ("Hosted CI", "ci"),
    "build": ("Build verified", "build"),
    "untested": ("Untested", "candidate"),
    "known-issue": ("Known issues", "build"),
    "unsupported": ("Unsupported", "unsupported"),
}
OS_FIELDS = dict(shipped="Documented shipping / bundled OS", minimum="Official minimum",
                 maximum="Official ceiling recorded", latest_listed="Apple-listed OS or requirements-based eligibility (not a final ceiling)")
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MODEL_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9]*\d+,\d+")
OS = re.compile(r"\b(Mac OS X|OS X|macOS|Mac OS|System(?: Software)?)\s+(\d+(?:\.\d+){0,2})\b", re.I)
REFERENCE = re.compile(r"\[([^\[\]]+)\]\[([a-z0-9-]+)\]")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def e(text):
    return html.escape(str(text), quote=True)


def safe_url(url):
    if not isinstance(url, str) or any(c.isspace() for c in url):
        return False
    parsed = urlsplit(url)
    return (parsed.scheme == "https" and bool(parsed.hostname) and parsed.username is None
            and parsed.password is None and parsed.port in (None, 443))


def nonempty(value):
    return isinstance(value, str) and bool(value.strip()) and not any(ord(c) < 32 for c in value)


def load_records(folder, key):
    files = sorted((HERE / "data" / folder).glob("*.json"))
    need(files, f"No {folder} data")
    records = []
    for path in files:
        doc = json.loads(path.read_text(encoding="utf-8"))
        need(set(doc) == {"schema_version", key} and type(doc["schema_version"]) is int
             and doc["schema_version"] == 1 and isinstance(doc[key], list), f"Invalid schema: {path.name}")
        records.extend(doc[key])
    return records


def catalog():
    records = load_records("models", "models")
    data = {}
    seen = set()
    required = {"id", "name", "family", "year", "architecture", "identifiers", "model_numbers", "cpu",
                "clock", "factory_ram", "official_os", "notes", "sources"}
    for m in records:
        need(set(m) == required, "Unknown or missing model fields")
        key = m["id"]
        need(isinstance(key, str) and len(key) <= 90 and ID.fullmatch(key) and key not in data, f"Bad or duplicate ID: {key}")
        need(nonempty(m["name"]) and nonempty(m["family"]) and "lisa" not in m["name"].casefold(), f"Bad model name: {key}")
        need(type(m["year"]) is int and 1984 <= m["year"] <= 2100 and m["architecture"] in ARCHES, f"Bad year or architecture: {key}")
        need(isinstance(m["identifiers"], list) and all(isinstance(s, str) and MODEL_IDENTIFIER.fullmatch(s) for s in m["identifiers"])
             and len(set(m["identifiers"])) == len(m["identifiers"]), f"Invalid Model Identifier: {key}")
        need(isinstance(m["model_numbers"], list) and all(nonempty(s) for s in m["model_numbers"]), f"Bad model numbers: {key}")
        need(set(m["official_os"]) == set(OS_FIELDS), f"Bad OS fields: {key}")
        for value in [m["cpu"], m["clock"], m["factory_ram"], m["notes"], *m["official_os"].values()]:
            need(value is None or nonempty(value), f"Missing or invalid facts: {key}")
        need(isinstance(m["sources"], list) and len(m["sources"]) >= 1 and all(safe_url(s) for s in m["sources"]), f"Bad source URLs: {key}")
        identity = (m["name"].casefold(), m["year"], m["architecture"])
        need(identity not in seen, f"Likely duplicate model record: {key}")
        seen.add(identity)
        data[key] = m
    observations = defaultdict(list)
    evidence_ids, evidence_keys = set(), set()
    fields = {"id", "model", "os", "architecture", "version", "build", "profile", "status", "scope", "source", "configuration"}
    for row in load_records("compatibility", "evidence"):
        need(set(row) == fields, "Unknown or missing evidence fields")
        key = row["id"]
        need(isinstance(key, str) and ID.fullmatch(key) and key not in evidence_ids, f"Bad or duplicate evidence ID: {key}")
        evidence_ids.add(key)
        need(row["model"] in data and row["architecture"] in ARCHES and row["status"] in set(STATUSES)-{"untested"}
             and row["profile"] in {"classic-early-68k","classic-68k","classic-fat","classic-ppc","legacy-cheetah",
                  "legacy-puma","legacy-jaguar","legacy-panther","legacy-tiger","legacy-leopard","legacy-snow-leopard",
                  "legacy-lion","legacy-intel","big-sur","modern"}
             and type(row["build"]) is int and row["build"] >= 1 and re.fullmatch(r"\d+\.\d+\.\d+", row["version"])
             and all(nonempty(row[k]) for k in ("os","configuration","scope")) and safe_url(row["source"]), f"Incomplete evidence: {key}")
        need(row["source"].startswith(REPO + "/") or row["source"].startswith(REPO + "#"),
             f"Evidence must be previously accepted MacInfo documentation: {key}")
        identity=(row["model"],row["os"],row["architecture"],row["build"],row["profile"],row["status"],row["configuration"])
        need(identity not in evidence_keys, f"Duplicate evidence: {key}")
        evidence_keys.add(identity)
        observations[row["model"]].append(row)
    return sorted(records, key=lambda x: (x["year"], x["family"], x["name"], x["id"])), observations


def os_versions(text):
    """Recognize only explicit OS numbers. Keep Classic and OS X namespaces separate."""
    for match in OS.finditer(text or ""):
        family, raw = match.groups()
        key = "classic" if family.casefold() in {"mac os","system","system software"} else "osx"
        yield key, tuple(int(n) for n in raw.split("."))


def os_bucket(key, v):
    if key == "classic":
        return f"classic-{v[0]}"
    return f"osx-{v[0]}-{v[1]}" if v[0] == 10 and len(v) > 1 else f"osx-{v[0]}"


def bucket_label(key):
    era, major, *minor = key.split("-")
    if era == "classic":
        return ("System " if int(major)<=7 else "Mac OS ") + major
    if major == "10":
        return "Mac OS X / OS X / macOS 10." + minor[0]
    return "macOS " + major


def classic_os8_eligible(model):
    # Apple Technical Note TN1102 requires a 68040 or PowerPC for Mac OS 8.
    # Do not silently nominate 68030-and-earlier configurations.
    return bool(re.search(r"\b68(?:LC)?040\b", model["cpu"] or "", re.I))


def routes(model, evidence, guide_classic, guide_modern):
    """Route only documented endpoints through the existing Download Guide's cells.

    A row identifies an OS, not a launch result. Never fill gaps between endpoints.
    Do not treat generic 10.0–10.3 family names as final-patch evidence.
    """
    arch = model["architecture"]
    idx = {"PPC":1,"PPC64":2,"i386":3,"x86_64":4,"ARM64":5}
    output = {}
    for value in [*model["official_os"].values(), *(x["os"] for x in evidence if x["status"] in {"physical", "emulator"})]:
        for family,v in os_versions(value):
            if family == "classic":
                major, minor, patch = (v + (0,0))[:3]
                if arch == "68k" and model["id"] in {"macintosh-128k","macintosh-512k"}:
                    n = 0 if major in {1,2} else None
                elif arch == "68k":
                    n = 1 if 3 <= major <= 6 else 2 if major == 7 and (minor,patch) <= (6,1) else 4 if major == 8 and minor <= 1 and classic_os8_eligible(model) else None
                elif arch == "PPC":
                    n = 3 if major == 7 and (1,2) <= (minor,patch) <= (6,1) else 5 if major in {8,9} else None
                else:
                    n = None
                if n is not None:
                    label, _, cell = guide_classic[1][n]
                    # Some rows include an exception for certain models. Do not copy its link into every card.
                    picks = REFERENCE.findall(cell.split(";")[0])
                    output[(family,v,arch)] = (value,picks,f"downloads.html#classic-{n}",label)
            elif arch in idx:
                n=None
                major, minor, patch = (v+(0,0))[:3]
                slice_arch=arch
                if major==10:
                    if minor in range(4) and len(v)==3 and patch=={0:4,1:5,2:8,3:9}[minor]:
                        n=minor
                    elif minor==4:
                        slice_arch={"PPC64":"PPC","x86_64":"i386"}.get(arch,arch)
                        if slice_arch=="PPC" or (slice_arch=="i386" and len(v)==3 and patch>=4): n=4
                    elif minor==5: n=5
                    elif minor==6: n=6
                    elif 7<=minor<=12: n=7
                    elif minor in (13,14): n=8
                    elif minor==15: n=9
                elif major==11: n=10
                elif 12<=major<=15: n=11
                elif major==26: n=12
                elif major==27: n=13
                if n is not None:
                    row=guide_modern[1][n]
                    picks=REFERENCE.findall(row[idx[slice_arch]])
                    if picks:
                        prose=row[idx[slice_arch]].split("]")[-1].strip()
                        output[(family,v,slice_arch)] = (value,picks,f"downloads.html#macos-{n}",
                                                          f"{slice_arch}"+(f" {prose}" if prose else ""))
    return list(output.values())


# Each choice represents a distinct rule already present in the Download Guide.
# The displayed version bands preserve the guide's floors; an arbitrary OS,
# architecture or model configuration is never treated as a build match.
PICKER_SYSTEMS = (
    ("system-1-2", "System 1–2 (original 64 KiB ROM Macintosh)", "System 1.0"),
    ("system-3-6", "System 3–6 (compatible later 68k Macintosh)", "System 3.0"),
    ("system-7-68k", "System 7.0–7.6.1 (68k)", "System 7.0"),
    ("system-7-ppc", "System 7.1.2–7.6.1 (PowerPC)", "System 7.1.2"),
    ("mac-os-8-68k", "Mac OS 8.0–8.1 (68k)", "Mac OS 8.0"),
    ("mac-os-8-9-ppc", "Mac OS 8–9 (PowerPC)", "Mac OS 8.0"),
    ("cheetah", "Mac OS X 10.0.4 Cheetah", "Mac OS X 10.0.4"),
    ("puma", "Mac OS X 10.1.5 Puma", "Mac OS X 10.1.5"),
    ("jaguar", "Mac OS X 10.2.8 Jaguar", "Mac OS X 10.2.8"),
    ("panther", "Mac OS X 10.3.9 Panther", "Mac OS X 10.3.9"),
    ("tiger", "Mac OS X 10.4.x Tiger", "Mac OS X 10.4.4"),
    ("leopard", "Mac OS X 10.5.x Leopard", "Mac OS X 10.5.0"),
    ("snow-leopard", "Mac OS X 10.6.x Snow Leopard", "Mac OS X 10.6.0"),
    ("lion-sierra", "OS X / macOS 10.7–10.12 (Lion through Sierra)", "OS X 10.7.0"),
    ("high-sierra-mojave", "macOS 10.13–10.14 (High Sierra or Mojave)", "macOS 10.13.0"),
    ("catalina", "macOS 10.15.x Catalina", "macOS 10.15.0"),
    ("big-sur", "macOS 11.x Big Sur", "macOS 11.0"),
    ("monterey-sequoia", "macOS 12–15 (Monterey through Sequoia)", "macOS 12.0"),
    ("tahoe", "macOS 26 Tahoe", "macOS 26.0"),
    ("golden-gate", "macOS 27 Golden Gate", "macOS 27.0"),
)


# Inclusive guide-band ends. A release family such as 10.5.x ends with
# an unbounded patch; no undocumented last point release is assumed.
PICKER_UPPER = {
    "system-1-2": (2,), "system-3-6": (6,), "system-7-68k": (7,6,1),
    "system-7-ppc": (7,6,1), "mac-os-8-68k": (8,1),
    "mac-os-8-9-ppc": (9,), "tiger": (10,4), "leopard": (10,5),
    "snow-leopard": (10,6), "lion-sierra": (10,12),
    "high-sierra-mojave": (10,14), "catalina": (10,15), "big-sur": (11,),
    "monterey-sequoia": (15,), "tahoe": (26,), "golden-gate": (27,),
}


def version_edge(version, upper=False):
    return (version + ((999 if upper else 0),)*3)[:3]


def picker_bounds(model, key, version, label):
    family, floor = next(os_versions(version))
    arch = model["architecture"]
    if key == "tiger" and arch in {"PPC","PPC64"}:
        floor=(10,4)
    elif key == "system-3-6":
        floor=(3,)
    lo=version_edge(floor)
    hi=version_edge(PICKER_UPPER.get(key,floor), upper=True)
    for field in ("minimum","maximum"):
        text=model["official_os"][field]
        same=[v for lane,v in os_versions(text) if lane==family]
        if len(same)!=1:
            continue
        bound=version_edge(same[0],upper=field=="maximum")
        if field=="maximum":
            if bound < lo: return None
            if bound < hi: label += f" · documented ceiling: {text}"
        else:
            if bound > hi: return None
            if bound > lo: label += f" · documented floor: {text}"
    return label



def picker_routes(model, classic, modern):
    """Use the same routing as documented OS endpoints, with no new claims of support."""
    arch = model["architecture"]
    # Fixed lower bounds here only suppress plainly inapplicable macOS families
    # for the Neo. Apple documents Tahoe at introduction and lists Tahoe and
    # Golden Gate explicitly; the first supported patch is not assumed.
    for key, label, version in PICKER_SYSTEMS:
        if model["id"] == "macbook-neo-2026" and key not in {"tahoe", "golden-gate"}:
            continue
        if key in {"system-7-68k", "mac-os-8-68k"} and arch != "68k":
            continue
        if key in {"system-7-ppc", "mac-os-8-9-ppc"} and arch != "PPC":
            continue
        if key == "tiger" and arch in {"i386", "x86_64"}:
            label = "Mac OS X 10.4.4–10.4.11 Tiger (Intel)"
        label = picker_bounds(model,key,version,label)
        if label is None:
            continue
        candidate = dict(model, official_os={"selection": version})
        matches = routes(candidate, (), classic, modern)
        if matches:
            _, picks, target, caveat = matches[0]
            yield key, label, picks, target, caveat


def render_choices(model, refs, classic, modern):
    choices = list(picker_routes(model, classic, modern))
    need(choices, f"No conditional guide routes for {model['id']}")
    options = "".join(f'<option value="{e(key)}">{e(label)}</option>' for key,label,*_ in choices)
    items = []
    for key, label, picks, target, caveat in choices:
        links = " · ".join(f'<a href="{e(refs[asset])}" data-profile="{e(asset)}">{e(name)}</a>' for name,asset in picks)
        alternative = ""
        if model["architecture"] == "ARM64" and any(asset == "modern" for _,asset in picks):
            alternative = (f' <a href="{e(refs["universal"])}" data-profile="universal">Universal ZIP</a>'
                           ' is an experimental, unsigned alternative. Prefer Modern.')
        items.append(f'<li data-build-choice="{e(key)}"><strong>{e(label)}</strong> '
                     f'<span data-build-result>→ {links}. <a href="{e(target)}">Guide rule</a> ({e(caveat)}).{alternative}</span></li>')
    return f"""
<form id="model-build-picker" class="chooser" hidden>
<label>Installed operating system<select id="model-installed-os">
<option value="">Choose the version running on your Mac</option>{options}
<option value="server">A historical Mac OS X Server release</option>
<option value="other">My OS is unknown or not listed</option>
</select></label>
<p id="model-build-result" class="chooser-result" aria-live="polite"></p>
</form>
<details id="model-build-options"><summary>Browse build choices without the picker</summary>
<ul class="notes">{''.join(items)}</ul></details>"""



def page_link(model):
    return f'model-{model["id"]}.html'


def source_link(url):
    domain=urlsplit(url).hostname
    label={"support.apple.com":"Apple Support","www.apple.com":"Apple Newsroom",
           "macdat.net":"Archived Apple documentation · MacDat",
           "mirrors.apple2.org.za":"Historical archive · Apple II Mirror"}.get(domain,domain)
    return f'<a href="{e(url)}">{e(label)} <small>({e(urlsplit(url).path.rsplit("/", 1)[-1] or "source")})</small></a>'


def badge(key):
    title, color=STATUSES[key]
    return f'<span class="evidence-badge"><span aria-hidden="true" class="status {color}"></span>{e(title)}</span>'


def form_url(model):
    opts={"template":"hardware-test.yml"}
    identifier="/".join(model["identifiers"])
    opts["macintosh-model"]=model["name"]+(f" ({identifier})" if identifier else "")
    opts["processor-architecture"]=", ".join(x for x in (model["cpu"],model["architecture"]) if x)
    return f"{REPO}/issues/new?{urlencode(opts)}"


def card(model, evidence, refs, classic, modern, identifier_counts):
    os_facts=''.join(f'<dt>{e(label)}</dt><dd>{e(model["official_os"][key] or "Not documented here")}</dd>'
                     for key,label in OS_FIELDS.items())
    facts={"Family":model["family"],"Release year":model["year"],"Model Identifier":", ".join(model["identifiers"]),
           "Model number":", ".join(model["model_numbers"]),"CPU":model["cpu"],"Hardware architecture":model["architecture"],
           "CPU frequency":model["clock"],"Factory RAM configurations":model["factory_ram"]}
    specs=''.join(f'<dt>{e(key)}</dt><dd>{e(value or "Not documented here")}</dd>' for key,value in facts.items())
    shared=any(identifier_counts[i]>1 for i in model["identifiers"])
    limits=''.join(f'<p class="muted">{e(note)}</p>' for note in [
        model["notes"],
        "Apple reused at least one Model Identifier for multiple entries. Check the revision and configuration as well." if shared else None,
        "Grouped hardware configurations share one documented launch family; coverage of each chip, option and board revision is not implied."
        if len(model["identifiers"])>1 else None] if note)
    related=routes(model,evidence,classic,modern)
    route_html=[]
    for os_name,picks,target,caveat in related:
        links=" · ".join(f'<a href="{e(refs[key])}">{e(label)}</a>' for label,key in picks)
        route_html.append(f'<li><strong>{e(os_name)}</strong>: {links}. <a href="{e(target)}">Guide rule</a> ({e(caveat)}).</li>')
    downloads=('<h3>Documented or previously observed OS examples</h3><ul class="notes">'
               +''.join(route_html)+'</ul>' if route_html else
                '<p class="muted">No exact model OS endpoint in the catalog maps to a guide rule. Use the installed-OS picker above.</p>')
    if model["architecture"] == "ARM64" and any(asset == "modern" for _,picks,_,_ in related for _,asset in picks):
        downloads += (f'<p><a href="{e(refs["universal"])}">Universal ZIP</a> is an experimental, unsigned '
                      'alternative on the listed macOS versions. Start with Modern.</p>')
    record_html=[]
    for entry in evidence:
        record_html.append(f'<li id="{e(entry["id"])}">{badge(entry["status"])}<p><strong>{e(entry["os"])}</strong> · {e(entry["architecture"])} program · '
                           f'{e(entry["profile"])} · MacInfo {e(entry["version"])} (build {entry["build"]})</p>'
                           f'<p>{e(entry["configuration"])}. {e(entry["scope"])} <a href="{e(entry["source"])}">Source</a></p></li>')
    observations=('<ul class="evidence-list">'+''.join(record_html)+'</ul>' if record_html else
                  f'<p>{badge("untested")} No model-specific MacInfo evidence has been recorded.</p>')
    return Template((HERE/"templates/model.html").read_text(encoding="utf-8")).substitute(
        name=e(model["name"]), subtitle=e(f'{model["family"]} · {model["year"]} · {model["architecture"]}'),
        specs=specs, os_facts=os_facts, limits=limits, downloads=downloads,
        picker=render_choices(model,refs,classic,modern), observations=observations,
        test_url=e(form_url(model)), sources=''.join(f'<li>{source_link(url)}</li>' for url in model["sources"]))


def listing(models, evidence):
    decades=defaultdict(list)
    all_os=set()
    status_ids=set()
    for model in models:
        ev=evidence[model["id"]]
        keys={os_bucket(k,v) for f in [*model["official_os"].values(),*(x["os"] for x in ev)] for k,v in os_versions(f)}
        statuses={x["status"] for x in ev} or {"untested"}
        status_ids.update(statuses)
        all_os.update(keys)
        decade=(model["year"]//10)*10
        search=" ".join([model["name"],model["family"],*model["identifiers"],*model["model_numbers"],model["cpu"] or ""])
        statuses_html=" ".join(badge(s) for s in STATUSES if s in statuses)
        decades[decade].append(f'<li class="catalog-card card" data-model data-family="{e(model["family"])}" data-year="{model["year"]}" '
                               f'data-arch="{e(model["architecture"])}" data-os="{e(" ".join(sorted(keys)))}" '
                               f'data-evidence="{e(" ".join(sorted(statuses)))}" data-search="{e(search)}">'
                               f'<p class="eyebrow">{e(model["family"])} · {model["year"]}</p>'
                               f'<h3><a href="{page_link(model)}">{e(model["name"])}</a></h3>'
                               f'<p>{e(model["architecture"])}{(" · " + e(", ".join(model["identifiers"]))) if model["identifiers"] else ""}</p>'
                               f'<div class="catalog-badges">{statuses_html}</div></li>')
    def options(values):
        return ''.join(f'<option value="{e(value)}">{e(label)}</option>' for value,label in values)
    filters = [
        ("catalog-family","Family",{(x["family"],x["family"]) for x in models}),
        ("catalog-year","Release year",{(x["year"],x["year"]) for x in models}),
        ("catalog-arch","Hardware architecture",{(x["architecture"],x["architecture"]) for x in models}),
        ("catalog-os","Documented OS",{(key,bucket_label(key)) for key in all_os}),
        ("catalog-evidence","MacInfo evidence",{(key,label) for key,(label,_) in STATUSES.items()}),
    ]
    selectors=''
    for id_,label,values in filters:
        ordered=sorted(values,key=(lambda pair: tuple([pair[0].split("-")[0],*(int(n) for n in pair[0].split("-")[1:])]))
                       if id_=="catalog-os" else (lambda pair:pair[1]))
        selectors+=f'<label>{e(label)}<select id="{id_}"><option value="">All</option>{options(ordered)}</select></label>'
    return Template((HERE/"templates/explorer.html").read_text(encoding="utf-8")).substitute(
        filters=selectors, count=len(models), families=len({m["family"] for m in models}),
        architecture_count=len({m["architecture"] for m in models}),
        decade_nav=''.join(f'<a href="#decade-{decade}">{decade}s</a>' for decade in sorted(decades)),
        decades=''.join(f'<section class="section" id="decade-{decade}" data-decade><h2>{decade}s</h2>'
                        f'<ul class="catalog-grid">{"".join(rows)}</ul></section>' for decade,rows in sorted(decades.items())),
        legend=" ".join(badge(key) for key in STATUSES))


def pages(refs, classic, modern):
    models, evidence=catalog()
    identifiers=Counter(i for m in models for i in m["identifiers"])
    all_pages={page_link(m):(card(m,evidence[m["id"]],refs,classic,modern,identifiers),
                            f'MacInfo compatibility evidence and sourced specifications for {m["name"]}.') for m in models}
    all_pages["explorer.html"]=(listing(models,evidence),"Browse sourced Macintosh model and revision records and see what was actually tested by MacInfo.")
    return all_pages
