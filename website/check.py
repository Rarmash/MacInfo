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

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        if "id" in info:
            assert info["id"] not in self.ids, ("duplicate ID", info["id"])
            self.ids.add(info["id"])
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
    for model in models:
        filename=explorer.page_link(model)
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
