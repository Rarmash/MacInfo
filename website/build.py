#!/usr/bin/env python3
"""Build a dependency-free static site from the repository's published evidence."""
import argparse
import datetime as dt
import html
import re
import shutil
import struct
import urllib.error
import urllib.request
import json
from pathlib import Path
from urllib.parse import urlparse

import qa_results

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GH = "https://github.com/Rarmash/MacInfo"
SITE = "https://rarmash.github.io/MacInfo/"
API = "https://api.github.com/repos/Rarmash/MacInfo/releases?per_page=30"
PAGES = {"index.html": "Home", "downloads.html": "Downloads",
         "compatibility.html": "Compatibility", "gallery.html": "Gallery",
         "documentation.html": "Documentation", "help-test.html": "Help test",
         "roadmap.html": "Roadmap"}
MARKS = {"🟢": ("physical", "Physical hardware"), "🟠": ("emulator", "Emulator"),
         "🟣": ("rosetta", "Rosetta 2"), "🔵": ("ci", "Hosted CI only"),
         "🟡": ("build", "Build / static only"), "⚪": ("candidate", "Untested candidate / fallback"),
         "—": ("unsupported", "Unsupported / outside target")}
ARCH = ["68k", "PPC", "PPC64", "i386", "x86_64", "ARM64"]
ARCH_DESCRIPTIONS = ["Motorola 68k", "PowerPC", "PowerPC 64-bit", "Intel i386", "Intel x86_64", "ARM64"]
LINK = re.compile(r"\[([^\[\]\n]+)\](?:\(([^()\s]+)\)|\[([^\[\]\s]+)\])")
IMAGE = re.compile(r"^!\[([^\]]+)\]\((docs/screenshots/[a-z0-9.-]+\.png)\)$")


def e(value):
    return html.escape(str(value), quote=True)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text_file(path):
    return (ROOT / path).read_text(encoding="utf-8")


def section(text, heading):
    pattern = rf"^## {re.escape(heading)}\s*\n(.*?)(?=^## |\Z)"
    matches = re.findall(pattern, text, flags=re.MULTILINE | re.DOTALL)
    require(len(matches) == 1, f"Expected one Markdown section: {heading}")
    return matches[0].strip()


def table(text):
    lines = re.findall(r"^\|.*\|\s*$", text, flags=re.MULTILINE)
    rows = [[cell.strip() for cell in line.strip()[1:-1].split("|")] for line in lines]
    require(len(rows) >= 3 and all(len(row) == len(rows[0]) for row in rows), "Markdown table shape changed")
    require(all(re.fullmatch(r":?-{3,}:?", cell) for cell in rows[1]), "Invalid Markdown table separator")
    return rows[0], rows[2:]


def repo_url(path):
    file, sep, frag = path.partition("#")
    require(not file.startswith("/") and (ROOT / file).resolve().is_relative_to(ROOT)
            and (ROOT / file).exists(), f"Unknown repository path: {path}")
    mode = "tree" if (ROOT / file).is_dir() else "blob"
    return f"{GH}/{mode}/master/{file}{sep}{frag}"


def href(link):
    if link == "#screenshots":
        return "gallery.html"
    if link.startswith("https://"):
        return link
    return repo_url(link)


def inline(text, refs=None):
    """Render the tiny Markdown subset needed by the curated tables and notes."""
    refs = refs or {}
    pos, fragments = 0, []
    def basic(value):
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(value))
    for m in LINK.finditer(text):
        label, url, key = m.groups()
        fragments.extend([basic(text[pos:m.start()]), f'<a href="{e(href(url or refs[key]))}">{e(label)}</a>'])
        pos = m.end()
    return "".join(fragments) + basic(text[pos:])


def btn(label, url, primary=False):
    return f'<a class="button{" primary" if primary else ""}" href="{e(url)}">{e(label)}</a>'


def intro(eyebrow, title, copy):
    return f'<header class="page-intro"><p class="eyebrow">{e(eyebrow)}</p><h1>{e(title)}</h1><p class="lede">{e(copy)}</p></header>'


def page(filename, body, description, image, base):
    nav = "".join(f'<a href="{url}"{(" aria-current=\"page\"" if url == filename else "")}>{label}</a>'
                  for url, label in PAGES.items())
    url = base + ("" if filename == "index.html" else filename)
    name = "MacInfo • Every generation of Macintosh" if filename == "index.html" else PAGES[filename] + " • MacInfo"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <meta name="description" content="{e(description)}">
  <title>{e(name)}</title>
  <link rel="canonical" href="{e(url)}">
  <link rel="icon" type="image/svg+xml" href="assets/favicon.svg">
  <link rel="stylesheet" href="assets/style.css">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="MacInfo">
  <meta property="og:title" content="{e(name)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{e(url)}">
  <meta property="og:image" content="{e(base + 'screenshots/' + image)}">
  <script defer src="assets/site.js"></script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <div class="topbar"><header class="shell site-header">
    <a class="brand" href="index.html"><img src="assets/favicon.svg" alt="" width="31" height="31">MacInfo</a>
    <nav aria-label="Main navigation">{nav}</nav>
  </header></div>
  <main id="main" class="shell" tabindex="-1">{body}</main>
  <footer class="shell site-footer"><strong>MacInfo</strong><span>Open source · <a href="{GH}/blob/master/LICENSE">MIT License</a></span><a href="{GH}">GitHub repository</a></footer>
</body>
</html>
"""


def guide_data(guide):
    refs = dict(re.findall(r"^\[([a-z0-9-]+)\]: (https://[^\s]+)$", guide, re.M))
    classic_header, classic = table(section(guide, "2. System 1–7 and Classic Mac OS 8–9"))
    modern_header, modern = table(section(guide, "3. Mac OS X and macOS"))
    require(classic_header == ["Operating system / hardware", "Architecture", "Start with"]
            and modern_header == ["OS version"] + ARCH[1:], "Download Guide columns changed")
    meta = re.search(r"^\*\*Version (\S+) \(build (\d+)\) · ([^*]+)\*\*$", guide, re.M)
    require(meta is not None, "Download Guide release header missing")
    version, build, label = meta.groups()
    tag = refs["release"].removeprefix(GH + "/releases/tag/")
    require(tag == f"v{version}", "Guide version and release tag disagree")
    for key in ["universal", "install", "checksums", "license", "compact", "fat", "68k", "ppc", "mfs", "hfs", "manifest"]:
        require(refs[key].startswith(f"{GH}/releases/download/{tag}/"), f"Unexpected download target: {key}")
    require(len({key for row in classic + modern for cell in row for _, _, key in LINK.findall(cell)}
                - {"mfs", "hfs"}) >= 1, "Profile references missing")
    return refs, (classic_header, classic), (modern_header, modern), (tag, build, label)


def data_release(raw, tag):
    require(isinstance(raw, list), "GitHub Releases response must be an array")
    candidates = []
    for item in raw:
        if not isinstance(item, dict) or item.get("draft") is not False:
            continue
        version, url, published = (item.get(k) for k in ("tag_name", "html_url", "published_at"))
        if not (isinstance(version, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]{0,80}", version)
                and url == GH + "/releases/tag/" + version and isinstance(published, str)):
            continue
        try:
            date = dt.datetime.fromisoformat(published.replace("Z", "+00:00"))
            require(date.tzinfo is not None, "Release date must have a timezone")
        except ValueError:
            continue
        candidates.append((date, item))
    guide = next((item for _, item in candidates if item["tag_name"] == tag), None)
    latest = max(candidates, key=lambda pair: pair[0])[1] if candidates else None
    return latest, guide


def fetch_release_data():
    request = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                                      "User-Agent": "MacInfo-website-builder"})
    with urllib.request.urlopen(request, timeout=7) as response:
        return json.load(response)


def download_table(heading, identifier, data, refs):
    header, rows = data
    cells = "".join(f'<th scope="col">{e(title)}</th>' for title in header)
    output = [f'<div class="table-wrap" tabindex="0" role="region" aria-label="{heading}"><table><caption>{heading}</caption><thead><tr>{cells}</tr></thead><tbody>']
    for i, row in enumerate(rows):
        cols = ""
        for j, value in enumerate(row[1:], start=1):
            keys = {key for _, _, key in LINK.findall(value)}
            status = ("Experimental" if identifier == "classic" else
                      "Stable" if "modern" in keys else "Preview") if keys else ""
            cols += f'<td data-arch="{e(header[j])}" data-package-status="{status}">{inline(value, refs)}</td>'
        output.append(f'<tr id="{identifier}-{i}"><th scope="row">{e(row[0])}</th>{cols}</tr>')
    return "".join(output) + "</tbody></table></div>"


def downloads(guide, refs, classic, modern, version, latest, guide_release, cached):
    tag, build, label = version
    verified_assets = latest is not None
    latest = latest or cached
    latest_url = latest["html_url"] if latest else refs["release"]
    latest_tag = latest["tag_name"] if latest else tag
    latest_state = ("Pre-release" if latest["prerelease"] else "Release") if latest else label
    latest_date = latest["published_at"][:10] if latest else ""
    latest_date_html = (f' · <time datetime="{e(latest_date)}">{e(latest_date)}</time>'
                        if latest_date else "")
    if guide_release:
        published_assets = {a["browser_download_url"] for a in guide_release.get("assets", [])}
        missing = [v for v in refs.values() if "/releases/download/" in v and v not in published_assets]
        require(not missing, "A Download Guide asset is missing from its tagged release: " + ", ".join(missing))
    elif verified_assets:
        require(False, "Guide's tagged public release was not found in the release inventory")
    options = "".join(f'<optgroup label="{title}">' + "".join(
        f'<option value="{ident}-{i}">{e(row[0])}</option>' for i, row in enumerate(data[1]))
        + "</optgroup>" for title, ident, data in
        [("Classic", "classic", classic), ("Mac OS X / macOS", "macos", modern)])
    arch_options = "".join(f'<option value="{a}">{label}</option>' for a, label in zip(ARCH, ARCH_DESCRIPTIONS))
    return f"""{intro("Get MacInfo", "Download MacInfo", "Start with Standalone Modern on current macOS. Historic packages and individual profiles are available below.")}
<section class="section" aria-labelledby="standalone-modern">
  <article class="card"><p class="eyebrow">Stable · standalone</p><h2 id="standalone-modern">Standalone Modern</h2>
  <p class="actions">{btn(f"Download Standalone Modern ({tag})", refs["modern"], True)}</p>
  <p><strong>Release Status:</strong> Standalone Modern is Stable in MacInfo {e(tag)} (build {e(build)}). The other OS X/macOS standalone profiles are Preview. Classic and Historical Universal are Experimental.</p>
  <p><strong>Build Targets:</strong> ARM64 and x86_64; macOS 12.0 minimum. Monterey and native Intel are technical targets, not verified support claims.</p>
  <p><strong>Runtime Evidence:</strong> The build 27 Standalone Modern ZIP passed a first-launch and manual smoke check on one physical Apple M5 Pro Mac, natively on ARM64. <a href="compatibility.html">See the evidence</a>.</p>
  <p><strong>Known Limitations:</strong> The app is ad-hoc signed, without Developer ID or Apple notarization. Monterey and native Intel remain unverified.</p>
  <p><a href="{repo_url("DOWNLOAD-GUIDE.md#5-install-and-launch")}">First launch and Gatekeeper</a> · <a href="#install">Verify your download</a></p></article>
</section>
<aside class="notice" id="release-summary" data-guide-tag="{e(tag)}">
  <p class="eyebrow">Latest published release</p>
  <p><strong id="release-version">{e(latest_tag)}</strong> · <span id="release-state">{e(latest_state)}{latest_date_html}</span></p>
  <p><a id="release-link" href="{e(latest_url)}">Full release notes</a></p>
  <p id="release-snapshot" class="muted" aria-live="polite">The links on this page are pinned to {e(tag)} (build {e(build)}).</p>
</aside>
<section class="section" aria-labelledby="main-packages">
<div class="heading-row"><h2 id="main-packages">Experimental downloads · {e(tag)}</h2><a href="#choose">Need help choosing?</a></div>
<div class="feature-grid download-grid">
  <article class="card"><p class="eyebrow">OS X / macOS · Experimental</p><h3>MacInfo Historical Universal</h3>
  <p>One unsigned app with five loader architectures and 11 native OS X/macOS builds. Packaging was checked, but historical Finder launch is not confirmed. It does not run on Classic Mac OS.</p>
  <p class="actions">{btn("Download Historical Universal ZIP", refs["universal"], True)}</p>
  <p class="muted">For a more predictable starting point, <a href="#choose">choose a standalone build</a>.</p></article>
  <article class="card"><p class="eyebrow">Classic Mac OS · 68k / PowerPC · Experimental</p><h3>MacInfo Classic Fat</h3>
  <p>One Classic application for compatible later 68k and PowerPC Macs. Use the 800 KiB transfer image only on systems that can mount HFS. PowerPC requires compatible CFM.</p>
  <p class="actions">{btn("Download Classic Fat HFS", refs["hfs"], True)}</p>
  <p class="muted"><a href="{e(refs["fat"])}">Classic Fat ZIP</a> (MacBinary)</p></article>
  <article class="card"><p class="eyebrow">Original Macintosh · 68k · Experimental</p><h3>MacInfo Compact</h3>
  <p>For early System Software on the Macintosh 128K and 512K. Use the 400 KiB MFS transfer image, or decode the MacBinary archive with both forks intact.</p>
  <p class="actions">{btn("Download Compact MFS", refs["mfs"], True)}</p>
  <p class="muted"><a href="{e(refs["compact"])}">Compact ZIP</a> (MacBinary)</p></article>
</div>
<p class="muted">The disk images are transfer disks, not boot disks. <a href="#install">Installation and checksums</a> · <a href="compatibility.html">Compatibility evidence</a></p>
</section>
<section class="section" id="choose"><h2>Choose a build</h2>
<p>Find the exact OS in About This Mac or About This Macintosh. Use the Mac’s processor architecture, not the architecture of a translated process. The chooser suggests a published {e(tag)} build by its technical target, not by verified support.</p>
<form id="build-chooser" class="chooser" hidden>
<label>Operating system / hardware<select id="choose-os" required><option value="">Choose an OS or range</option>{options}</select></label>
<label>Processor architecture<select id="choose-arch" required><option value="">Choose an architecture</option>{arch_options}</select></label>
<button class="button primary" type="submit">Find build</button>
<p id="choose-result" class="chooser-result" aria-live="polite"></p>
</form>
<p><a href="{repo_url("DOWNLOAD-GUIDE.md")}">Read the complete Download Guide</a> · <a href="compatibility.html">Check the evidence</a></p>
</section>
<section class="section" id="advanced-downloads"><h2>Advanced Downloads</h2>
<p>Find all 15 standalone profiles from {e(tag)} by OS and architecture. Standalone Modern is Stable; other OS X/macOS profiles are Preview; Classic profiles are Experimental. The chooser matches technical targets, not verified configurations.</p>
<details><summary>Show standalone profiles</summary>
{download_table("System Software and Classic Mac OS", "classic", classic, refs)}
{download_table("Mac OS X, OS X and macOS", "macos", modern, refs)}
<p class="muted">{inline(section(guide, "3. Mac OS X and macOS").split("**32-bit Intel fallback:**", 1)[1].split("Examples:", 1)[0].strip(), refs)}</p>
</details>
</section>
<section class="section feature-grid" id="install">
 <article class="card"><h2>Install &amp; transfer</h2><p>On OS X/macOS, extract the ZIP without losing app permissions and open the app in Finder. For Classic, mount a transfer image as a second disk after booting, or decode the MacBinary archive with both forks and Finder metadata intact.</p>
 <p>For long Clipboard exports on System 1.0 or 1.1, use a writable copy of the startup disk. Do not disable system-wide security protections to open a download.</p><a href="{e(refs["install"])}">Full installation instructions (TXT)</a></article>
 <article class="card"><h2>Verify your download</h2><p>Compare the downloaded file with its SHA-256 entry. A checksum checks integrity; it is not a publisher signature.</p><p><a href="{e(refs["checksums"])}">SHA256SUMS.txt</a> · <a href="{e(refs["license"])}">MIT License</a> · <a href="{e(refs["manifest"])}">Artifact manifest</a></p></article>
</section>"""


def render_matrix(readme):
    source = section(readme, "Testing Matrix")
    header, rows = table(source)
    require(header == ["Target OS"] + ARCH, "Testing Matrix columns changed")
    require(len({r[0] for r in rows}) == len(rows), "Testing Matrix OS labels must be unique")
    def epoch(label):
        if label.startswith("System") or re.match(r"Mac OS [89]\b", label):
            return "classic"
        return "osx" if re.search(r"\b10\.\d+", label) else "macos"
    def display(value):
        def mark(m):
            code, label = MARKS[m[0]]
            return f'<span class="status {code}" title="{e(label)}"><span class="sr-only">{e(label)}: </span></span>'
        pattern = "|".join(re.escape(s) for s in MARKS if s != "—")
        if value == "—":
            return '<span class="dash" aria-hidden="true">—</span><span class="sr-only">Unsupported / outside target</span>'
        require(value[0] in MARKS and value[0] != "—", f"Unknown matrix status: {value}")
        return re.sub(pattern, mark, e(value))
    row_html = []
    for os_name, *values in rows:
        tds = "".join(f'<td data-matrix-arch="{arch}" data-status="{" ".join(code for mark,(code,_) in MARKS.items() if mark in value and (mark != "—" or value == "—"))}">{display(value)}</td>'
                      for arch, value in zip(ARCH, values))
        row_html.append(f'<tr data-epoch="{epoch(os_name)}"><th scope="row">{e(os_name)}</th>{tds}</tr>')
    legend = "".join(f'<li><span class="status {code}" aria-hidden="true"></span>{e(label)}</li>' for code, label in MARKS.values())
    arch_options = "".join(f'<option value="{a}">{e(label)}</option>' for a,label in zip(ARCH, ARCH_DESCRIPTIONS))
    status_options = "".join(f'<option value="{code}">{e(label)}</option>' for code,label in MARKS.values())
    preamble = source.split("Columns describe the ", 1)[1].split("| Target OS", 1)[0].strip()
    caveats = source.split("**Evidence boundaries**", 1)[1].split("</details>", 1)[0].strip()
    notes = "".join("<li>" + inline(" ".join(part.split())) + "</li>" for part in caveats.removeprefix("- ").split("\n- "))
    cols = "".join(f'<th scope="col" data-matrix-arch="{a}"><abbr title="{e(label)}">{e(a)}</abbr></th>' for a, label in zip(ARCH, ARCH_DESCRIPTIONS))
    return f"""{intro("Target vs. evidence", "Compatibility", "See what was built, what actually launched, and what still needs testing. A supported build target is not a runtime guarantee.")}
<p><a href="{repo_url("docs/compatibility/matrix.md")}">Detailed Compatibility Matrix</a></p>
<ul class="legend" aria-label="Evidence legend">{legend}</ul>
<p>{inline("Columns describe the " + " ".join(preamble.split()))}</p>
<form id="matrix-filters" class="chooser" hidden>
<label>Architecture<select id="matrix-arch"><option value="">All architectures</option>{arch_options}</select></label>
<label>OS era<select id="matrix-era"><option value="">All eras</option><option value="classic">System Software / Classic</option><option value="osx">Mac OS X / OS X / macOS 10.x</option><option value="macos">macOS 11 and later</option></select></label>
<label>Evidence<select id="matrix-status"><option value="">All evidence</option>{status_options}</select></label>
</form>
<p id="matrix-count" role="status">{len(rows)} OS versions</p>
<div class="table-wrap matrix" tabindex="0" role="region" aria-label="Testing evidence by OS and architecture"><table id="evidence">
<caption>Testing evidence by OS and application architecture</caption>
<thead><tr><th scope="col">Target OS</th>{cols}</tr></thead><tbody>{''.join(row_html)}</tbody>
</table></div>
<section class="section"><h2>Evidence boundaries</h2><ul class="notes">{notes}</ul></section>""", len(rows)


def read_gallery(src):
    source = section(src, "Screenshots")
    shots = []
    context = ""
    for line in source.splitlines():
        if line.startswith("**") and line.endswith("**") and " · " in line:
            context = line[2:-2]
        match = IMAGE.fullmatch(line)
        if match:
            alt, path = match.groups()
            p = ROOT / path
            with p.open("rb") as f:
                require(f.read(16) == bytes.fromhex("89504e470d0a1a0a0000000d49484452"), "Not a canonical PNG: " + path)
                width, height = struct.unpack(">II", f.read(8))
            require(bool(context), f"Screenshot caption missing: {path}")
            shots.append((alt, p, context, width, height))
    require(len({s[1] for s in shots}) == len(shots) and {s[1] for s in shots} == set((ROOT / "docs/screenshots").glob("*.png")),
            "The README gallery and screenshot files differ")
    return shots, " ".join(source.split("\n\n")[0].split())


def fig(shot, eager=False, caption=True):
    alt, p, context, w, h = shot
    url = "screenshots/" + p.name
    classic = "Mini vMac" in context
    return f'<figure class="frame{" classic" if classic else ""}"><a href="{e(url)}" {"aria-label=" + repr(e("Open original: " + alt))}><img src="{e(url)}" alt="{e(alt)}" width="{w}" height="{h}" {"loading=\"eager\"" if eager else "loading=\"lazy\""} decoding="async"></a>{("<figcaption>" + e(context) + "</figcaption>") if caption else ""}</figure>'


def gallery(shots, description):
    groups = []
    for shot in shots:
        if not groups or groups[-1][0][2] != shot[2]:
            groups.append([])
        groups[-1].append(shot)
    cards = []
    for group in groups:
        alt, _, label, _, _ = group[0]
        name = label.split(" · ", 1)[0]
        if "Legacy" in alt:
            name = "Legacy AppKit"
        if "Modern" in alt:
            name = "Modern SwiftUI"
        extra = (f'<details><summary>More views from this configuration</summary><div class="extra-shots">{"".join(fig(s) for s in group[1:])}</div></details>'
                 if len(group) > 1 else "")
        cards.append(f'<article class="card gallery-card"><h2>{e(name)}</h2>{fig(group[0])}{extra}</article>')
    return intro("Real captures", "Gallery", description) + '<p>Legacy AppKit was captured on Apple Silicon via Rosetta 2, not on a historical Intel release. Click any image to open its untouched original.</p><div class="gallery-grid section">' + "".join(cards) + "</div>"


def home(shots, count, profile_count, impl_count):
    stats = [("1984–2026", "Target history"), (len(ARCH), "Architecture targets"), (profile_count, "Standalone profiles"),
             (impl_count, "Native implementations"), (count, "OS versions in the matrix"), ("MIT", "License")]
    stat_html = "".join(f"<div><dt>{e(label)}</dt><dd>{e(value)}</dd></div>" for value, label in stats)
    story = [
        ("1984", "Original Macintosh", shots[0]),
        ("Classic", "Classic Toolbox", next(s for s in shots if "Classic 68k Overview" in s[0])),
        ("OS X", "Legacy AppKit", next(s for s in shots if "Legacy AppKit Overview" in s[0])),
        ("Today", "Modern SwiftUI", next(s for s in shots if "Modern SwiftUI Overview" in s[0])),
    ]
    cards = "".join(f'<article class="card"><p class="eyebrow">{e(era)}</p><h3>{e(label)}</h3>{fig(s)}</article>' for era,label,s in story)
    return f"""<section class="hero">
<div class="hero-copy"><p class="eyebrow"><span class="preview-dot"></span> MacInfo 1.0 · Open source</p>
<h1>One utility.<br>Every generation<br class="hero-break"> of Macintosh.</h1>
<p class="lede">MacInfo is a native, open-source utility for inspecting hardware and system information, from the original Macintosh to Apple Silicon.</p>
<p class="actions">{btn("Download Standalone Modern", "downloads.html#standalone-modern", True)}{btn("View on GitHub", GH)}</p>
<p class="muted">One release includes Stable Modern and the Preview and Experimental packages. Technical targets are not a list of tested Macs. <a href="compatibility.html">See the evidence.</a></p>
</div><div class="hero-visual">
<div class="hero-modern">{fig(story[-1][2], True, False)}</div>
<div class="hero-classic">{fig(story[0][2], True, False)}</div>
<p class="visual-caption">1984 Macintosh in Mini vMac <span>→</span> Native Apple Silicon</p>
</div></section>
<dl class="stats">{stat_html}</dl>
<section class="section"><div class="heading-row"><div><p class="eyebrow">One project, native to each era</p><h2>See MacInfo in action</h2></div><a href="gallery.html">Full gallery →</a></div>
<div class="gallery-grid">{cards}</div></section>
<section class="callout section"><div><p class="eyebrow">Help close the gaps</p><h2>Have an older Mac?</h2><p>A successful launch is useful. A failed one is, too.</p></div>{btn("Help test MacInfo", "help-test.html", True)}</section>"""


def documentation():
    links = [
        ("Download Guide", "Choose an asset for your OS and architecture.", "DOWNLOAD-GUIDE.md"),
        ("Compatibility Matrix", "Exact configurations, evidence and gaps.", "docs/compatibility/matrix.md"),
        ("Build Guide", "Toolchains, profiles and build commands.", "docs/build.md"),
        ("Architecture", "The code and packaging across different eras.", "ARCHITECTURE.md"),
        ("System Information Specification", "What MacInfo reports and how it represents missing data.", "docs/specification/system-information.md"),
        ("Project Charter", "Scope, guiding principles and commitments.", "CHARTER.md"),
        ("Roadmap", "The project phases and the route to 1.0.", "ROADMAP.md"),
        ("Historical research and phase reports", "Implementation records and reproducible evidence.", "docs/phases"),
        ("Contributing", "Report a bug, share test evidence, or propose a correction.", "CONTRIBUTING.md"),
        ("MIT License", "Terms for the project’s code and resources.", "LICENSE"),
    ]
    cards = "".join(f'<article class="card"><h2><a href="{e(repo_url(path))}">{e(label)}</a></h2><p>{e(copy)}</p></article>'
                    for label, copy, path in links)
    return intro("Source of truth", "Documentation", "The project documents live in the repository. These links always take you to the current source.") + f'<div class="feature-grid section">{cards}</div>'


def help_test():
    form = GH + "/issues/new?template=hardware-test.yml"
    require((ROOT / ".github/ISSUE_TEMPLATE/hardware-test.yml").is_file(), "Hardware report form not found")
    return intro("Community testing", "Help test MacInfo", "Have a physical Macintosh? A short report helps separate what can be built from what actually works on real hardware.") + f"""
<section class="callout"><div><h2>Hardware Compatibility Report</h2><p>We welcome successful and unsuccessful results. If the app does not open, skip the in-app checks.</p></div>{btn("Open the report form", form, True)}</section>
<section class="section feature-grid"><article class="card"><h2>What to check</h2><ol class="notes"><li>Pick a build on the <a href="downloads.html">Downloads page</a>.</li><li>Try opening MacInfo from Finder. Note the OS and MacInfo version and profile.</li><li>If it opens, compare a few readings, try refresh and export, then note what happened.</li></ol></article>
<article class="card"><h2>Keep it public-safe</h2><p>Share the model, not the serial number. Screenshots are optional. Remove account names, private paths, device IDs and other personal data before posting, and do not attach ROMs or system disks.</p></article></section>
<p>Have a setup question or want to share your experience? Visit <a href="{GH}/discussions">GitHub Discussions</a>.</p>"""


def roadmap(refs):
    stages = [
        ("01", "Modern macOS", "Native SwiftUI and macOS back deployment.", repo_url("docs/phases/phase-2.3.md")),
        ("02", "Historical Intel", "AppKit for earlier Intel releases.", repo_url("docs/phases/phase-3.3.md")),
        ("03", "PowerPC Mac OS X", "PPC and PPC64 build research.", repo_url("docs/phases/phase-4.4.md")),
        ("04", "Classic Mac OS", "Toolbox profiles for 68k and PowerPC.", repo_url("docs/phases/phase-5.3.md")),
        ("05", "Original Macintosh", "A Compact build for the first generation, with its own transfer disk.", repo_url("docs/phases/phase-6.2.md")),
        ("06", "Universal packaging", "One experimental OS X/macOS app, with Classic packages kept separate.", repo_url("docs/phases/phase-7.2.md")),
        ("07", "Public Preview", "Published builds and an invitation to report real-world results.", refs["preview"]),
        ("1.0", "Unified project release", "Standalone Modern is Stable; Preview and Experimental packages are available in the same release.", repo_url("ROADMAP.md#macinfo-10")),
        ("1.x", "Broader compatibility evidence", "Grow coverage with community reports. Comprehensive Phase 8 remains planned, not started, and is not required for MacInfo 1.0.", repo_url("docs/compatibility/phase-8-qa.md")),
    ]
    return intro("From first launch to 1.0", "Roadmap", "MacInfo 1.0 includes all profiles. Historical validation continues separately from the release.") + '<ol class="timeline">' + "".join(
        f'<li><span>{e(n)}</span><div><h2><a href="{e(url)}">{e(title)}</a></h2><p>{e(copy)}</p></div></li>'
        for n,title,copy,url in stages) + f'</ol><p><a href="{repo_url("ROADMAP.md")}">Full project roadmap</a></p>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "dist")
    parser.add_argument("--release-json", type=Path, help="GitHub List releases response, for reproducible builds")
    parser.add_argument("--online", action="store_true", help="Fetch public release metadata, including pre-releases")
    parser.add_argument("--base-url", default=SITE, help="Canonical/OG origin and optional subpath; navigation stays relative")
    args = parser.parse_args()
    require(not (args.release_json and args.online), "Choose --release-json or --online")
    parsed = urlparse(args.base_url)
    require(parsed.scheme == "https" and bool(parsed.netloc) and not (parsed.query or parsed.fragment or parsed.username),
            "Use an HTTPS canonical base URL")
    base = args.base_url.rstrip("/") + "/"
    out = args.out.resolve()
    require(out != ROOT and not ROOT.is_relative_to(out)
            and (not out.is_relative_to(ROOT) or out == HERE / "dist"), "Use website/dist or a build directory outside the source tree")
    require(not out.exists() or not any(out.iterdir()), "Output must be absent or empty; not overwriting existing files")
    readme = text_file("README.md")
    guide = text_file("DOWNLOAD-GUIDE.md")
    refs, classic, modern, version = guide_data(guide)
    release_data = []
    if args.release_json:
        release_data = json.loads(args.release_json.read_text(encoding="utf-8"))
    elif args.online:
        try:
            release_data = fetch_release_data()
        except (urllib.error.URLError, TimeoutError, ValueError):
            print("Release API unavailable; using tagged Download Guide links.")
    latest, guide_release = data_release(release_data, version[0])
    cache = json.loads((HERE / "release-cache.json").read_text(encoding="utf-8"))
    _, cached = data_release([dict(cache, draft=False)], version[0])
    shots, gallery_note = read_gallery(readme)
    matrix, os_count = render_matrix(readme)
    accepted_runs = qa_results.accepted()
    detailed = text_file("docs/compatibility/matrix.md")
    require(qa_results.render_matrix(detailed, accepted_runs) == detailed,
            "Accepted QA Markdown is stale; run python3 website/qa_results.py render.")
    matrix = f"""<aside class="notice"><p><strong>Verified Configurations:</strong> Build 27 Standalone Modern passed a first-launch and manual smoke test on one physical Apple M5 Pro Mac (native ARM64). Archived evidence is version-specific; the table below is not a claim that every Mac or OS pictured has been tested with build 27. <a href="{repo_url("docs/compatibility/matrix.md#macinfo-100-release-evidence")}">Read the full evidence and limits.</a></p></aside>""" + matrix
    matrix += qa_results.html_section(accepted_runs)
    profile_count = len({key for rows in (classic[1], modern[1]) for row in rows for cell in row
                         for _, _, key in LINK.findall(cell)} - {"mfs", "hfs"})
    impl_count = len(("Classic Toolbox", "Legacy AppKit", "Modern SwiftUI"))
    og_image = next(s[1].name for s in shots if "Modern SwiftUI Overview" in s[0])
    content = {
        "index.html": (home(shots, os_count, profile_count, impl_count), "MacInfo is a native, open-source hardware and system inspector targeting Macintosh computers from 1984 to Apple Silicon."),
        "downloads.html": (downloads(guide, refs, classic, modern, version, latest, guide_release, cached), "Find the right MacInfo build for your Mac, including Classic transfer disks and the experimental Universal app."),
        "compatibility.html": (matrix, "Explore MacInfo’s documented compatibility evidence across operating systems and architectures."),
        "gallery.html": (gallery(shots, gallery_note), "See original MacInfo screenshots from Mini vMac to native Apple Silicon."),
        "documentation.html": (documentation(), "Read the MacInfo download, build, and system information guides from the source repository."),
        "help-test.html": (help_test(), "Help test MacInfo on physical Macintosh hardware and share a compatibility report."),
        "roadmap.html": (roadmap(refs), "Follow MacInfo’s development from modern macOS through Classic and toward version 1.0."),
    }
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(HERE / "static", out / "assets")
    (out / "screenshots").mkdir()
    for _, path, _, _, _ in shots:
        shutil.copyfile(path, out / "screenshots" / path.name)
    (out / ".nojekyll").touch()
    for filename, (body, description) in content.items():
        (out / filename).write_text(page(filename, body, description, og_image, base), encoding="utf-8")
    print(f"Built {len(content)} pages, {os_count} OS rows, {profile_count} standalone profiles, {len(shots)} original screenshots.")


if __name__ == "__main__":
    main()
