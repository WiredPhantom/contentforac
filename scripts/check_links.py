#!/usr/bin/env python3
"""Check every local link in the repo's pages.

Scans all tracked .html / .css / .js / .md files for href=, src=, srcset=,
poster=, data-src= and CSS url(...) references, resolves the relative ones
against the file's own folder and reports the ones whose target file does not
exist. External links (http:, https:, mailto:, data:, ...) and pure #anchors
are skipped. Archive/ (old copies kept for reference) and generator templates
(scripts/**/*_template.html, whose links are relative to the page they produce)
are not checked. Exam-page sources in Notes/modern-*/ are resolved against the
page they build in Pages/modern-*/ (same relative path; Notes/microbiology likewise), because that is where
their links end up. A link to a folder counts as fine when the folder exists
(python3 -m http.server shows a listing).

Usage:  python3 scripts/check_links.py            # list broken links, exit 1 if any
        python3 scripts/check_links.py --all      # also print the count per file
"""
import pathlib
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = pathlib.Path(__file__).resolve().parents[1]

ATTR = re.compile(r"""(?:href|src|poster|data-src)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
SRCSET = re.compile(r"""srcset\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
CSSURL = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^)'"\s]+))\s*\)""", re.I)
MDLINK = re.compile(r"""\]\(([^)\s]+)\)""")


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [ROOT / p for p in out.decode("utf-8").split("\0") if p]


def refs(path, text):
    suf = path.suffix.lower()
    found = []
    if suf in (".html", ".htm", ".js"):
        found += [a or b for a, b in ATTR.findall(text)]
        for a, b in SRCSET.findall(text):
            found += [part.strip().split()[0] for part in (a or b).split(",") if part.strip()]
    if suf in (".html", ".htm", ".css"):
        found += [a or b or c for a, b, c in CSSURL.findall(text)]
    if suf == ".md":
        found += MDLINK.findall(text)
    return found


def local_target(src, ref):
    ref = ref.strip()
    if not ref or ref.startswith(("#", "data:", "javascript:", "mailto:", "tel:", "about:", "blob:", "{", "$")):
        return None
    if "${" in ref or "{{" in ref or "' +" in ref or "\" +" in ref:
        return None  # built in JS at runtime
    u = urlsplit(ref)
    if u.scheme or u.netloc:
        return None
    p = unquote(u.path)
    if not p:
        return None
    if p.startswith("/"):
        return ROOT / p.lstrip("/")
    return (built_page(src).parent / p).resolve()


def built_page(src):
    """Notes/modern-x/.../page.md builds Pages/modern-x/.../page.html."""
    rel = src.relative_to(ROOT).parts
    if src.suffix.lower() == ".md" and len(rel) > 2 and rel[0] == "Notes" and (rel[1].startswith("modern-") or rel[1] == "microbiology"):
        return ROOT.joinpath("Pages", *rel[1:]).with_suffix(".html")
    return src


def main(argv):
    files = [p for p in tracked() if p.suffix.lower() in (".html", ".htm", ".css", ".js", ".md") and p.exists()]
    files = [p for p in files if not p.relative_to(ROOT).as_posix().startswith("Archive/")
             and not (p.relative_to(ROOT).parts[0] == "scripts" and p.name.endswith("_template.html"))]
    broken, total = [], 0
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        n = 0
        for r in refs(f, text):
            t = local_target(f, r)
            if t is None:
                continue
            n += 1
            ok = t.exists()
            if not ok:
                broken.append((f.relative_to(ROOT).as_posix(), r))
        total += n
        if "--all" in argv and n:
            print("%5d  %s" % (n, f.relative_to(ROOT).as_posix()))
    for f, r in broken:
        print("BROKEN  %s  ->  %s" % (f, r))
    print("%d files, %d local links, %d broken" % (len(files), total, len(broken)))
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
