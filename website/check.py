#!/usr/bin/env python3
"""Check the generated site shape, hyperlinks and original image bytes."""
import sys
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import build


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
    assert {p.name for p in out.glob("*.html")} == set(build.PAGES)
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
    for target in remote_links:
        url = urlparse(target)
        assert url.netloc == "github.com" and url.path.startswith("/Rarmash/MacInfo"), target
    assert (out / ".nojekyll").is_file()
    print(f"Checked {len(pages)} pages, {len(local_links)} local targets, {len(remote_links)} GitHub links, "
          f"{len(rows)} evidence rows and {len(screenshots)} byte-identical originals.")


if __name__ == "__main__":
    main()
