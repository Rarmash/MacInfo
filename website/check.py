#!/usr/bin/env python3
"""Check the generated site shape, hyperlinks and original image bytes."""
import sys
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import build
import explorer
from urllib.parse import parse_qs


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.h1, self.lang, self.og = [], set(), 0, None, {}
        self.option_values, self.build_choices, self.build_profiles = [], [], {}

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        if "id" in info:
            assert info["id"] not in self.ids, ("duplicate ID", info["id"])
            self.ids.add(info["id"])
        if tag == "option" and "value" in info:
            self.option_values.append(info["value"])
        if "data-build-choice" in info:
            self.build_choices.append(info["data-build-choice"])
        if tag == "a" and "data-profile" in info:
            self.build_profiles.setdefault(info["data-profile"], set()).add(info["href"])
        if tag == "h1":
            self.h1 += 1
        if tag == "html":
            self.lang = info.get("lang")
        if tag in {"a", "link", "img", "script"} and info.get("rel") != "canonical":
            self.links += [info[k] for k in ("href", "src") if k in info]
        if tag == "img":
            assert "alt" in info
        if tag == "meta" and info.get("property", "").startswith("og:"):
            self.og[info["property"]] = info["content"]


def main():
    out = Path(sys.argv[1]).resolve()
    models, evidence = explorer.catalog()
    assert {p.name for p in out.glob("*.html")} == set(build.PAGES) | {explorer.page_link(m) for m in models}
    pages = {}
    local_links, remote_links = set(), set()
    for path in out.glob("*.html"):
        data = path.read_text(encoding="utf-8")
        page = Page()
        page.feed(data)
        assert page.lang == "en" and page.h1 == 1 and {"og:title", "og:description", "og:url", "og:image"} <= page.og.keys(), path
        assert 'aria-current="page"' in data and "#main" in page.links
        pages[path.name] = page
        for link in page.links:
            url = urlparse(link)
            if url.scheme:
                assert url.scheme == "https", link
                remote_links.add(link)
                continue
            assert not url.netloc and not url.path.startswith("/"), link
            candidate = (path.parent / (url.path or path.name)).resolve()
            assert candidate.is_relative_to(out) and candidate.is_file(), (path, link)
            local_links.add((candidate, url.fragment))
    for target, fragment in local_links:
        if fragment:
            assert target.name in pages and fragment in pages[target.name].ids, (target, fragment)
    readme = build.text_file("README.md")
    _, rows = build.table(build.section(readme, "Testing Matrix"))
    matrix = (out / "compatibility.html").read_text(encoding="utf-8")
    assert matrix.count("<tr data-epoch=") == len(rows)
    assert matrix.count("<td data-matrix-arch=") == len(rows) * len(build.ARCH)
    assert re.search(r'data-status="physical ci"', matrix), "Mixed evidence lost"
    screenshots, _ = build.read_gallery(readme)
    for _, original, _, _, _ in screenshots:
        assert (out / "screenshots" / original.name).read_bytes() == original.read_bytes()
        assert "screenshots/" + original.name in pages["gallery.html"].links
    scoped_sources = {url for model in models for url in model["sources"]}
    scoped_sources.update(row["source"] for rows in evidence.values() for row in rows)
    for target in remote_links:
        url = urlparse(target)
        assert target in scoped_sources or (url.netloc == "github.com" and url.path.startswith("/Rarmash/MacInfo")), target
    assert (out / "explorer.html").read_text(encoding="utf-8").count(" data-model ") == len(models)
    refs, classic, modern, _ = build.guide_data(build.text_file("DOWNLOAD-GUIDE.md"))
    for model in models:
        filename=explorer.page_link(model)
        generated=pages[filename]
        choices=list(explorer.picker_routes(model, classic, modern))
        choice_keys=[row[0] for row in choices]
        assert choice_keys and len(set(choice_keys)) == len(choice_keys), filename
        assert generated.option_values == ["", *choice_keys, "server", "other"], filename
        assert generated.build_choices == choice_keys and "model-installed-os" in generated.ids, filename
        profile_keys={key for _,_,picks,_,_ in choices for _,key in picks}
        if model["architecture"] == "ARM64" and "modern" in profile_keys:
            profile_keys.add("universal")
        assert generated.build_profiles == {key:{refs[key]} for key in profile_keys}, filename
        if model["architecture"] == "68k": assert not ({"ppc","modern","universal","leopard"} & profile_keys), filename
        if model["architecture"] == "ARM64": assert not (profile_keys-{"big","modern","universal"}), filename
        if model["architecture"] == "i386": assert not (profile_keys-{"tiger","leopard","snow"}), filename
        if model["id"] in {"macintosh-128k","macintosh-512k"}:
            assert profile_keys == {"mfs","compact"}, filename
        if model["id"] == "macintosh-plus":
            assert choice_keys == ["system-3-6","system-7-68k"], filename
            assert "documented ceiling: System 7.5.5" in (out / filename).read_text(encoding="utf-8")
        if model["id"] == "macintosh-512ke": assert choice_keys == ["system-3-6"], filename
        if model["id"] == "quadra-700": assert choice_keys == ["system-7-68k","mac-os-8-68k"], filename
        if model["id"] == "mac-mini-early-2006-duo":
            assert "10.4.4–10.4.11 Tiger (Intel)" in (out / filename).read_text(encoding="utf-8")
        if model["id"] == "macbook-neo-2026":
            assert choice_keys == ["tahoe","golden-gate"] and profile_keys == {"modern","universal"}, filename
        assert filename in pages["explorer.html"].links
        assert explorer.form_url(model) in pages[filename].links
        query=parse_qs(urlparse(explorer.form_url(model)).query)
        assert set(query) == {"template", "macintosh-model", "processor-architecture"}
        assert query["macintosh-model"][0].startswith(model["name"])
    arm_page=(out / "model-macbook-pro-14-m5-mac17-9.html").read_text(encoding="utf-8")
    nearby=(out / "model-macbook-pro-14-m5-mac17-7.html").read_text(encoding="utf-8")
    assert "Verified on physical hardware" in arm_page and "Rosetta 2" in arm_page
    assert "Verified on physical hardware" not in nearby and "No model-specific MacInfo evidence" in nearby
    oldest=(out / "model-macintosh-128k.html").read_text(encoding="utf-8")
    assert "Compact MFS" in oldest and "Classic Fat HFS disk" not in oldest
    assert (out / ".nojekyll").is_file()
    print(f"Checked {len(pages)} pages, {len(local_links)} local targets, {len(remote_links)} external links, "
          f"{len(rows)} matrix rows, {len(models)} model permalinks and {len(screenshots)} byte-identical originals.")


if __name__ == "__main__":
    main()
