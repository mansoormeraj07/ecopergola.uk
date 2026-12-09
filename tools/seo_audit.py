"""Free on-page SEO audit of the built site in public/ (run after src/build.py).

Checks every indexable page for: title length (30-60), meta description
length (70-160), exactly one H1, heading levels that skip, images without
alt, broken internal links, missing canonical, and pages missing from the
sitemap. Prints one line per issue and exits 1 if any issue is found.
"""
import os, re, sys, html

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public")
SITE = "https://ecopergola.uk"


def pages():
    for dp, _, fs in os.walk(ROOT):
        for f in fs:
            if f == "index.html":
                p = os.path.join(dp, f)
                url = "/" + os.path.relpath(dp, ROOT).replace(os.sep, "/") + "/"
                yield ("/" if url == "/./" else url), open(p, encoding="utf-8").read()


def exists(path):
    path = path.split("#")[0].split("?")[0]
    if not path.startswith("/") or path.startswith("//"):
        return True
    fp = os.path.join(ROOT, path.lstrip("/"))
    return os.path.isfile(fp) or os.path.isfile(os.path.join(fp, "index.html"))


def main():
    sitemap = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    issues = []
    for url, h in sorted(pages()):
        if re.search(r'name="robots" content="[^"]*noindex', h):
            continue
        add = lambda kind, info="": issues.append(f"{kind:<22} {url} {info}")
        t = re.search(r"<title>(.*?)</title>", h, re.S)
        t = html.unescape(t.group(1).strip()) if t else ""
        if not 30 <= len(t) <= 60:
            add("title-length", f"{len(t)}: {t}")
        d = re.search(r'name="description" content="(.*?)"', h)
        d = html.unescape(d.group(1)) if d else ""
        if not 70 <= len(d) <= 160:
            add("meta-desc-length", f"{len(d)}")
        lv = [int(x) for x in re.findall(r"<h([1-6])[\s>]", h)]
        if lv.count(1) != 1:
            add("h1-count", str(lv.count(1)))
        if any(b > a + 1 for a, b in zip(lv, lv[1:])):
            add("heading-skip", "".join(f"h{x}" for x in lv))
        miss = [m for m in re.findall(r"<img\b[^>]*>", h) if not re.search(r'\balt="[^"]+"', m)]
        if miss:
            add("img-missing-alt", str(len(miss)))
        if 'rel="canonical"' not in h:
            add("missing-canonical")
        for link in set(re.findall(r'href="(/[^"]*)"', h)):
            if not exists(link):
                add("broken-internal-link", link)
        if f"<loc>{SITE}{url}</loc>" not in sitemap:
            add("not-in-sitemap")
    print("\n".join(issues) if issues else "No issues found.")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
